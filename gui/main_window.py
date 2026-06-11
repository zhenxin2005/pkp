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
from detection import YoloDetector
from core import NumberProcessor
from voice import TTSEngine


_LOG_FILE = Path(__file__).resolve().parent.parent / "logs" / "diagnostic.log"
_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)


def _init_log():
    with open(_LOG_FILE, "w", encoding="utf-8") as f:
        f.write(f"=== PKP 诊断日志 {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n")


def _log(msg):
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
        self.detector = YoloDetector.from_config()
        self.processor = NumberProcessor()
        self.running = False
        self.last_display_time = 0
        self.display_fps = 15
        self.display_width = 640
        self._last_emitted_results = []

    def run(self):
        self.running = True
        self.cap = VideoCapture(self.video_source, "主摄像头")
        self.cap.start()
        _log("[状态] 主循环启动（YOLO 模式）")

        while self.running:
            frame = self.cap.get_frame()
            if frame is None:
                self.msleep(10)
                continue

            now = time.time()

            # YOLO 同步推理（<5ms/帧）
            groups = self.detector.detect_and_cluster(frame)
            all_dets = [d for g in groups for d in g]

            # 限帧推送画面
            interval = 1.0 / self.display_fps
            if now - self.last_display_time >= interval:
                display_frame = self._draw_detections(frame, groups)
                h, w = display_frame.shape[:2]
                if w > self.display_width:
                    scale = self.display_width / w
                    new_h = int(h * scale)
                    display_frame = cv2.resize(display_frame, (self.display_width, new_h))
                self.frame_ready.emit(display_frame)
                self.last_display_time = now

            # 结果变化时推送分组数据
            changed = self._results_changed(all_dets)
            if changed:
                nums = [d['number'] for d in all_dets]
                _log(f"[信号] 检测结果变化: {nums} -> 发射信号 (共{len(groups)}组)")
                self._last_emitted_results = all_dets
                self.detections_ready.emit(groups)

            self.msleep(5)
        _log("[状态] 主循环结束")

    def _results_changed(self, results):
        if len(results) != len(self._last_emitted_results):
            return True
        for a, b in zip(results, self._last_emitted_results):
            if a['number'] != b['number']:
                return True
        return False

    def _draw_detections(self, frame, groups):
        """绘制检测框，不同组用不同颜色区分"""
        display = frame.copy()
        colors = [(0, 255, 0), (255, 128, 0), (0, 128, 255), (255, 0, 128),
                  (128, 255, 0), (128, 0, 255), (0, 255, 128), (255, 255, 0)]
        for gi, group in enumerate(groups):
            color = colors[gi % len(colors)]
            for d in group:
                x1, y1, x2, y2 = [int(x) for x in d['bbox']]
                cv2.rectangle(display, (x1, y1), (x2, y2), color, 2)
                cv2.putText(display, f"{d['number']} ({d['confidence']:.2f})",
                            (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            # 标注组号
            if group:
                cx = int(sum(d['center'][0] for d in group) / len(group))
                cy = int(sum(d['center'][1] for d in group) / len(group))
                cv2.putText(display, f"G{gi+1}", (cx - 15, cy - 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 3)
        return display

    def stop(self):
        self.running = False
        if self.cap:
            self.cap.stop()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("扑克牌监控语音播报系统 (YOLO)")
        self.setGeometry(100, 100, 1280, 720)

        self.tts = TTSEngine.from_config()
        self.tts.start()

        self.processing_thread = None
        self._init_ui()

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # 视频显示区域
        self.video_label = QLabel()
        self.video_label.setMinimumSize(640, 480)
        self.video_label.setStyleSheet("background-color: #1a1a2e; border: 1px solid #333;")
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setText("点击「启动」开始监控")
        self.video_label.setStyleSheet("color: #666; font-size: 18px; background-color: #1a1a2e;")
        layout.addWidget(self.video_label)

        # 状态栏
        status_layout = QHBoxLayout()
        self.status_label = QLabel("已停止")
        self.status_label.setStyleSheet("color: #e74c3c; font-weight: bold; font-size: 14px;")
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()

        self.start_btn = QPushButton("启动")
        self.start_btn.clicked.connect(self._on_start)
        status_layout.addWidget(self.start_btn)

        self.stop_btn = QPushButton("停止")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._on_stop)
        status_layout.addWidget(self.stop_btn)
        layout.addLayout(status_layout)

        # 控制区域
        control_group = QGroupBox("控制")
        control_layout = QHBoxLayout(control_group)

        self.tts_enabled = QCheckBox("语音播报")
        self.tts_enabled.setChecked(True)
        control_layout.addWidget(self.tts_enabled)

        control_layout.addWidget(QLabel("播报间隔:"))
        self.cooldown_slider = QSlider(Qt.Orientation.Horizontal)
        self.cooldown_slider.setRange(1, 30)
        self.cooldown_slider.setValue(5)
        self.cooldown_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.cooldown_slider.setTickInterval(5)
        self.cooldown_label = QLabel("0.5秒")
        self.cooldown_slider.valueChanged.connect(self._on_cooldown_changed)
        control_layout.addWidget(self.cooldown_slider)
        control_layout.addWidget(self.cooldown_label)
        layout.addWidget(control_group)

        # 检测结果表格
        table_group = QGroupBox("检测结果")
        table_layout = QVBoxLayout(table_group)
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(3)
        self.results_table.setHorizontalHeaderLabels(["组", "数字", "置信度"])
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table_layout.addWidget(self.results_table)
        layout.addWidget(table_group)

        # 日志
        log_group = QGroupBox("日志")
        log_layout = QVBoxLayout(log_group)
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        log_layout.addWidget(self.log_text)
        layout.addWidget(log_group)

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
        self.log("系统已启动（YOLO 模式）")

    def _on_stop(self):
        self.log("正在停止系统...")
        self.stop_btn.setEnabled(False)
        self.start_btn.setEnabled(True)

        if self.processing_thread:
            self.processing_thread.stop()
            self.processing_thread.wait(2000)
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

    def _update_detections(self, groups):
        """接收分组检测结果，更新表格和播报"""
        # 摊平用于日志
        all_dets = [d for g in groups for d in g]
        nums = [d['number'] for d in all_dets]
        _log(f"[GUI] 收到检测结果: {nums} ({len(groups)}组)")

        # 更新表格（显示所有检测，标注组别）
        self.results_table.setRowCount(0)
        idx = 0
        for gi, group in enumerate(groups):
            for d in group:
                self.results_table.insertRow(idx)
                self.results_table.setItem(idx, 0, QTableWidgetItem(f"组{gi+1}"))
                self.results_table.setItem(idx, 1, QTableWidgetItem(f"{d['number']}"))
                self.results_table.setItem(idx, 2, QTableWidgetItem(f"{d['confidence']:.2f}"))
                idx += 1

        # TTS：按组播报
        if self.tts_enabled.isChecked():
            for gi, group in enumerate(groups):
                nums = [d['number'] for d in group]
                # 组合同一组的数字，如 "1 2 3"
                combined = " ".join(nums)
                _log(f"[GUI] -> 组{gi+1} TTS: '{combined}'")
                self.tts.speak(combined)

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
