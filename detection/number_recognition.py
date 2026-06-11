import cv2
import numpy as np
import yaml
from pathlib import Path
from typing import List, Dict, Optional

try:
    import easyocr
    EASYOCR_AVAILABLE = True
except ImportError:
    print("[Warning] 未安装easyocr库，将使用模拟模式")
    EASYOCR_AVAILABLE = False


class NumberRecognizer:
    def __init__(self, confidence_threshold=0.2, max_numbers=5, skip_frames=2, resize_scale=0.7):
        self.confidence_threshold = confidence_threshold
        self.max_numbers = max_numbers
        self.skip_frames = skip_frames
        self.resize_scale = resize_scale
        self.frame_count = 0
        self.last_results = []
        self.reader = None
        self.target_numbers = {'0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '九'}
        
        if EASYOCR_AVAILABLE:
            try:
                self.reader = easyocr.Reader(['en', 'ch_sim'], gpu=True)
                self.use_simulated = False
                print("[Number] 使用EasyOCR进行真实数字识别")
                print(f"[Number] 跳帧数: {skip_frames}, 缩放比例: {resize_scale}")
            except Exception as e:
                print(f"[Number] 初始化EasyOCR失败，将使用模拟模式: {e}")
                self.use_simulated = True
        else:
            self.use_simulated = True
            print("[Number] 使用数字识别（模拟模式）")

    @classmethod
    def from_config(cls, config_path="config/settings.yaml"):
        config = cls._load_config(config_path)
        num_config = config.get('number_recognition', {})
        return cls(
            confidence_threshold=num_config.get('confidence_threshold', 0.2),
            max_numbers=num_config.get('max_numbers', 5),
            skip_frames=num_config.get('skip_frames', 2),
            resize_scale=num_config.get('resize_scale', 0.7)
        )

    @staticmethod
    def _load_config(config_path):
        config_path = Path(config_path)
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        return {}

    def recognize(self, frame):
        if self.use_simulated:
            return self._simulate_recognition(frame)
        
        if self.reader is None:
            return []
        
        self.frame_count += 1
        if self.frame_count % (self.skip_frames + 1) != 0:
            return self.last_results
        
        return self._ocr_recognition(frame)

    def _ocr_recognition(self, frame):
        small_frame = cv2.resize(frame, None, fx=self.resize_scale, fy=self.resize_scale)
        h, w = small_frame.shape[:2]
        
        # 尝试正向识别
        numbers = self._parse_ocr_results(self.reader.readtext(small_frame))
        if numbers:
            self.last_results = numbers
            return numbers
        
        # 正向无结果，尝试逆时针旋转 90 度
        rotated_ccw = cv2.rotate(small_frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
        numbers = self._parse_ocr_results(self.reader.readtext(rotated_ccw),
                                          rotation='ccw', frame_w=w, frame_h=h)
        if numbers:
            self.last_results = numbers
            return numbers
        
        # 再尝试顺时针旋转 90 度
        rotated_cw = cv2.rotate(small_frame, cv2.ROTATE_90_CLOCKWISE)
        numbers = self._parse_ocr_results(self.reader.readtext(rotated_cw),
                                          rotation='cw', frame_w=w, frame_h=h)
        if numbers:
            self.last_results = numbers
            return numbers
        
        self.last_results = []
        return []

    def _parse_ocr_results(self, raw_results, rotation=None, frame_w=0, frame_h=0):
        """解析 EasyOCR 结果，可选旋转坐标转换"""
        numbers = []
        
        for bbox, text, confidence in raw_results:
            text = text.strip()
            if text not in self.target_numbers or confidence < self.confidence_threshold:
                continue
            
            # bbox 坐标在 OCR 输入帧空间，先转换回 small_frame 空间
            x1_r, y1_r = bbox[0][0], bbox[0][1]
            x2_r, y2_r = bbox[2][0], bbox[2][1]
            
            if rotation == 'ccw':
                # 逆时针 90°: (x_r, y_r) → (frame_h - y_r, x_r)
                x1, y1 = frame_h - y1_r, x1_r
                x2, y2 = frame_h - y2_r, x2_r
            elif rotation == 'cw':
                # 顺时针 90°: (x_r, y_r) → (y_r, frame_w - x_r)
                x1, y1 = y1_r, frame_w - x1_r
                x2, y2 = y2_r, frame_w - x2_r
            else:
                x1, y1 = x1_r, y1_r
                x2, y2 = x2_r, y2_r
            
            # 转换回原始帧空间
            x1 = int(x1 / self.resize_scale)
            y1 = int(y1 / self.resize_scale)
            x2 = int(x2 / self.resize_scale)
            y2 = int(y2 / self.resize_scale)
            
            numbers.append({
                'bbox': (x1, y1, x2, y2),
                'center': ((x1 + x2) / 2, (y1 + y2) / 2),
                'number': text,
                'confidence': confidence
            })
        
        if len(numbers) > self.max_numbers:
            numbers = sorted(numbers, key=lambda n: n['confidence'], reverse=True)[:self.max_numbers]
        return numbers

    def _simulate_recognition(self, frame):
        import random
        numbers = []
        h, w = frame.shape[:2]

        num_count = random.randint(0, 2)
        for i in range(num_count):
            x1 = random.randint(100, w - 300)
            y1 = random.randint(100, h - 300)
            x2 = x1 + random.randint(80, 150)
            y2 = y1 + random.randint(100, 180)

            number = random.choice(['1', '2', '3'])

            numbers.append({
                'bbox': (x1, y1, x2, y2),
                'center': ((x1 + x2) / 2, (y1 + y2) / 2),
                'number': number,
                'confidence': random.uniform(0.6, 0.99)
            })
        return numbers


def test_number_recognition():
    print("=== 测试数字识别模块 ===")

    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from video import VideoCapture

    cap = VideoCapture(0, "测试摄像头")
    cap.start()

    try:
        recognizer = NumberRecognizer()

        while True:
            frame = cap.get_frame()
            if frame is not None:
                numbers = recognizer.recognize(frame)

                display = frame.copy()
                for num in numbers:
                    x1, y1, x2, y2 = [int(x) for x in num['bbox']]
                    color = (0, 255, 0)
                    cv2.rectangle(display, (x1, y1), (x2, y2), color, 3)
                    cv2.putText(display, f"数字{num['number']} ({num['confidence']:.2f})",
                                (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)

                cv2.imshow("Number Recognition Test", display)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    except KeyboardInterrupt:
        print("\n用户中断")
    finally:
        cap.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    test_number_recognition()
