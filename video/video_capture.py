
import cv2
import threading
import time
from queue import Queue, Empty
import yaml
from pathlib import Path
from typing import Optional, List, Dict


class VideoCapture:
    def __init__(self, source, name="Video"):
        self.source = source
        self.name = name
        self.cap = None
        self.frame = None
        self.running = False
        self.thread = None
        self.frame_queue = Queue(maxsize=2)
        self.fps = 0
        self.last_frame_time = time.time()

    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()
        time.sleep(0.5)
        print(f"[Video] {self.name} 已启动: {self.source}")

    def _capture_loop(self):
        self.cap = cv2.VideoCapture(self.source)
        if not self.cap.isOpened():
            print(f"[Video] 无法打开摄像头: {self.source}")
            self.running = False
            return
        while self.running:
            ret, frame = self.cap.read()
            if ret:
                try:
                    self.frame_queue.get_nowait()
                except Empty:
                    pass
                self.frame_queue.put(frame)
                self.frame = frame
                self._update_fps()
            else:
                print(f"[Video] {self.name} 读取帧失败，尝试重新连接...")
                time.sleep(1)
                self.cap.release()
                self.cap = cv2.VideoCapture(self.source)
        if self.cap:
            self.cap.release()
        print(f"[Video] {self.name} 已停止")

    def _update_fps(self):
        now = time.time()
        delta = now - self.last_frame_time
        self.last_frame_time = now
        self.fps = 1.0 / delta if delta > 0 else 0

    def get_frame(self):
        return self.frame

    def is_running(self):
        return self.running

    def stop(self):
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2)


class MultiVideoCapture:
    def __init__(self, config_path="config/settings.yaml"):
        self.config = self._load_config(config_path)
        self.captures: Dict[str, VideoCapture] = {}

    def _load_config(self, config_path):
        config_path = Path(config_path)
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        return {}

    def add_source(self, name: str, url):
        if name not in self.captures:
            cap = VideoCapture(url, name)
            self.captures[name] = cap
            return cap
        return self.captures[name]

    def start_all(self):
        for cap in self.captures.values():
            cap.start()

    def stop_all(self):
        for cap in self.captures.values():
            cap.stop()

    def get_frames(self) -> Dict[str, Optional[object]]:
        return {name: cap.get_frame() for name, cap in self.captures.items()}

    def get_capture(self, name: str) -> Optional[VideoCapture]:
        return self.captures.get(name)


def test_video_capture():
    print("=== 测试视频采集模块 ===")
    cap = VideoCapture(0, "测试摄像头")
    cap.start()
    
    try:
        time.sleep(1)
        while True:
            frame = cap.get_frame()
            if frame is not None:
                cv2.putText(frame, f"FPS: {cap.fps:.1f}", (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.imshow("Video Capture Test", frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
            time.sleep(0.01)
    except KeyboardInterrupt:
        print("\n用户中断")
    finally:
        cap.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    test_video_capture()
