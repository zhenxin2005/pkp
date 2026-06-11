
import sys
import time
import cv2
import numpy as np
import threading
from pathlib import Path
from typing import Optional

try:
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QLabel, QPushButton, QTextEdit, QSplitter, QGroupBox, QTableWidget,
        QTableWidgetItem, QHeaderView, QCheckBox, QSpinBox, QFormLayout, QSlider
    )
    from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread
    from PyQt6.QtGui import QImage, QPixmap, QColor, QFont
except ImportError:
    print("[Warning] 未安装PyQt6，GUI功能将不可用")


from video import VideoCapture
from detection import NumberRecognizer
from core import NumberProcessor
from voice import TTSEngine


_LOG_FILE = Path(__file__).resolve().parent.parent / "logs" / "diagnostic.log"
_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)


def _init_log():
    """清空旧日志并写入文件头"""
    with open(_LOG_FILE, "w", encoding="utf-8") as f:
        f.write(f"=== PKP 诊断日志 {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n")


def _log(msg):
    """带时间戳的统一日志，同时输出到终端和文件"""
    t = time.strftime("%H:%M:%S.") + f"{time.time() % 1:.3f}"[2:5]
    line = f"[{t}] {msg}"
    print(line)
    with open(_LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


class ProcessingThread(QThread):
    frame_ready = pyqtSignal(np.ndarray)
    detections_ready = pyqtSignal(list)

    def __init__(self, video_source=0):
        super().__init__()
        self.video_source = video_source
        self.cap = None
        # 从 config/settings.yaml 读取 OCR 参数
        self.number_recognizer = NumberRecognizer.from_config()
        self.processor = NumberProcessor()
        self.running = False
        self.last_display_time = 0
        self.display_fps = 15        # GUI 刷新帧率
        self.display_width = 640     # 显示画面宽度（等比缩放）

        # 异步 OCR：画面推送和识别完全解耦
        self._ocr_lock = threading.Lock()
        self._ocr_frame = None
        self._ocr_results = []
        self._last_emitted_results = []  # 去重：只在结果变化时推送

    def run(self):
        self.running = True
        self.cap = VideoCapture(self.video_source, "主摄像头")
        self.cap.start()

        # 启动独立 OCR 线程
        ocr_thread = threading.Thread(target=self._ocr_worker, daemon=True)
        ocr_thread.start()

        _log("[状态] 主循环启动")
        while self.running:
            frame = self.cap.get_frame()
            if frame is None:
                self.msleep(10)
                continue

            now = time.time()

            # 提交帧给 OCR 线程（非阻塞，拍快照）
            self._submit_ocr_frame(frame)

            # 取最新 OCR 结果
            with self._ocr_lock:
                results = list(self._ocr_results)

            # 限帧推送画面（不等待 OCR）
            interval = 1.0 / self.display_fps
            if now - self.last_display_time >= interval:
                display_frame = self._draw_detections(frame, results)
                h, w = display_frame.shape[:2]
                if w > self.display_width:
                    scale = self.display_width / w
                    new_h = int(h * scale)
                    display_frame = cv2.resize(display_frame, (self.display_width, new_h))
                self.frame_ready.emit(display_frame)
                self.last_display_time = now

            # 比较检测结果，只在变化时推送
            changed = self._results_changed(results)
            if changed:
                _log(f"[信号] 检测结果变化: {[r['number'] for r in results]} -> 发射信号")
                self._last_emitted_results = results
                self.detections_ready.emit(results)
            self.msleep(5)
        _log("[状态] 主循环结束")

    def _results_changed(self, results):
        """比较当前结果与上次推送的结果是否不同"""
        if len(results) != len(self._last_emitted_results):
            return True
        for a, b in zip(results, self._last_emitted_results):
            if a['number'] != b['number']:
                return True
        return False

    def _submit_ocr_frame(self, frame):
        """提交最新帧给 OCR 线程（始终覆盖旧帧，确保处理的是最新画面）"""
        with self._ocr_lock:
            self._ocr_frame = frame.copy()

    def _ocr_worker(self):
        """独立 OCR 线程，慢速处理不影响画面"""
        _log("[状态] OCR 工作线程启动")
        ocr_count = 0
        while self.running:
            with self._ocr_lock:
                frame = self._ocr_frame
                self._ocr_frame = None

            if frame is not None:
                ocr_count += 1
                t0 = time.time()
                try:
                    numbers = self.number_recognizer.recognize(frame)
                    results = self.processor.process(numbers)
                    elapsed = time.time() - t0
                    nums = [r['number'] for r in results]
                    _log(f"[OCR] #{ocr_count} 耗时={elapsed:.2f}s 检测到={nums}")
                    with self._ocr_lock:
                        self._ocr_results = results
                except Exception as e:
                    _log(f"[OCR] #{ocr_count} 异常: {e}")

            time.sleep(0.05)
        _log("[状态] OCR 工作线程退出")

    def stop(self):
        self.running = False
        if self.cap:
            self.cap.stop()
        self.wait()

    def _draw_detections(self, frame, results):
        display = frame.copy()

        for res in results:
            x1, y1, x2, y2 = [int(x) for x in res['bbox']]
            color = (0, 255, 0)
            cv2.rectangle(display, (x1, y1), (x2, y2), color, 3)
            cv2.putText(display, f"数字{res['number']}", (x1, y1-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)

        return display


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("扑克牌监控语音播报系统")
        self.setGeometry(100, 100, 1280, 720)

        self.tts = TTSEngine()
        self.tts.start()
        self.processing_thread = None

        self._init_ui()

    def _init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(splitter)

        left_panel = self._create_video_panel()
        right_panel = self._create_control_panel()

        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)

    def _create_video_panel(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        self.video_label = QLabel()
        self.video_label.setMinimumSize(640, 480)
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setStyleSheet("background-color: #2c3e50; border: 2px solid #34495e;")
        layout.addWidget(self.video_label)

        return widget

    def _create_control_panel(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        status_group = QGroupBox("系统状态")
        status_layout = QVBoxLayout(status_group)
        self.status_label = QLabel("等待启动...")
        self.status_label.setStyleSheet("color: #7f8c8d; font-weight: bold;")
        status_layout.addWidget(self.status_label)
        layout.addWidget(status_group)

        control_group = QGroupBox("控制")
        control_layout = QVBoxLayout(control_group)

        self.start_btn = QPushButton("启动")
        self.start_btn.clicked.connect(self._on_start)
        self.start_btn.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold; padding: 10px;")
        control_layout.addWidget(self.start_btn)

        self.stop_btn = QPushButton("停止")
        self.stop_btn.clicked.connect(self._on_stop)
        self.stop_btn.setEnabled(False)
        self.stop_btn.setStyleSheet("background-color: #e74c3c; color: white; font-weight: bold; padding: 10px;")
        control_layout.addWidget(self.stop_btn)

        self.tts_enabled = QCheckBox("启用语音播报")
        self.tts_enabled.setChecked(True)
        control_layout.addWidget(self.tts_enabled)

        cooldown_layout = QHBoxLayout()
        cooldown_layout.addWidget(QLabel("播报间隔:"))
        self.cooldown_slider = QSlider(Qt.Orientation.Horizontal)
        self.cooldown_slider.setMinimum(1)
        self.cooldown_slider.setMaximum(30)
        self.cooldown_slider.setValue(3)
        self.cooldown_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.cooldown_slider.setTickInterval(5)
        self.cooldown_label = QLabel("0.3秒")
        self.cooldown_slider.valueChanged.connect(self._on_cooldown_changed)
        cooldown_layout.addWidget(self.cooldown_slider)
        cooldown_layout.addWidget(self.cooldown_label)
        control_layout.addLayout(cooldown_layout)

        layout.addWidget(control_group)

        table_group = QGroupBox("检测结果")
        table_layout = QVBoxLayout(table_group)
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(2)
        self.results_table.setHorizontalHeaderLabels(["数字", "置信度"])
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table_layout.addWidget(self.results_table)
        layout.addWidget(table_group)

        log_group = QGroupBox("日志")
        log_layout = QVBoxLayout(log_group)
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        log_layout.addWidget(self.log_text)
        layout.addWidget(log_group)

        return widget

    def _on_start(self):
        _log("[状态] 用户点击「启动」")
        self.log("正在启动系统...")
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)

        self.processing_thread = ProcessingThread(video_source=0)
        self.processing_thread.frame_ready.connect(self._update_frame)
        self.processing_thread.detections_ready.connect(self._update_detections)
        self.processing_thread.start()

        self.status_label.setText("运行中")
        self.status_label.setStyleSheet("color: #27ae60; font-weight: bold;")
        self.log("系统已启动")

    def _on_stop(self):
        self.log("正在停止系统...")
        self.stop_btn.setEnabled(False)
        self.start_btn.setEnabled(True)

        if self.processing_thread:
            self.processing_thread.stop()
            self.processing_thread = None

        self.status_label.setText("已停止")
        self.status_label.setStyleSheet("color: #e74c3c; font-weight: bold;")
        self.log("系统已停止")

    def _update_frame(self, frame):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        q_img = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
        
        pixmap = QPixmap.fromImage(q_img)
        scaled_pixmap = pixmap.scaled(
            self.video_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.video_label.setPixmap(scaled_pixmap)

    def _update_detections(self, results):
        nums = [r['number'] for r in results]
        _log(f"[GUI] _update_detections 收到信号, 数字={nums}")
        self.results_table.setRowCount(0)

        for idx, res in enumerate(results):
            self.results_table.insertRow(idx)
            self.results_table.setItem(idx, 0, QTableWidgetItem(f"数字{res['number']}"))
            self.results_table.setItem(idx, 1, QTableWidgetItem(f"{res['confidence']:.2f}"))

            if self.tts_enabled.isChecked():
                _log(f"[GUI] -> 调用 TTS announce_number('{res['number']}')")
                self.tts.announce_number(res['number'])

    def log(self, message):
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}")

    def _on_cooldown_changed(self, value):
        cooldown = value / 10.0
        self.cooldown_label.setText(f"{cooldown:.1f}秒")
        self.tts.set_cooldown(cooldown)
        self.log(f"播报间隔已调整为 {cooldown:.1f} 秒")

    def closeEvent(self, event):
        self._on_stop()
        self.tts.stop()
        event.accept()


def main():
    _init_log()
    _log("[状态] 程序启动")
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    window = MainWindow()
    window.show()
    
    _log("[状态] GUI 事件循环开始")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
