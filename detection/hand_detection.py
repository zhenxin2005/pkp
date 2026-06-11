
import cv2
import numpy as np
import yaml
from pathlib import Path
from typing import List, Dict, Tuple


class HandDetector:
    def __init__(self, color_range=None, min_area=100, max_hands=5):
        self.color_range = color_range or ((35, 100, 100), (77, 255, 255))
        self.lower = np.array(self.color_range[0], dtype=np.uint8)
        self.upper = np.array(self.color_range[1], dtype=np.uint8)
        self.min_area = min_area
        self.max_hands = max_hands
        self.hand_id_counter = 1
        self.last_hands = []

    @classmethod
    def from_config(cls, config_path="config/settings.yaml"):
        config = cls._load_config(config_path)
        hand_config = config.get('hand_detection', {})
        lower = hand_config.get('color_range', {}).get('lower', [35, 100, 100])
        upper = hand_config.get('color_range', {}).get('upper', [77, 255, 255])
        min_area = hand_config.get('min_area', 100)
        max_hands = hand_config.get('max_hands', 5)
        return cls((tuple(lower), tuple(upper)), min_area, max_hands)

    @staticmethod
    def _load_config(config_path):
        config_path = Path(config_path)
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        return {}

    def detect(self, frame):
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.lower, self.upper)
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        hands = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area > self.min_area:
                x, y, w, h = cv2.boundingRect(cnt)
                center = (x + w // 2, y + h // 2)
                hand_id = self._assign_hand_id(center)
                hands.append({
                    'bbox': (x, y, w, h),
                    'center': center,
                    'id': hand_id,
                    'area': area
                })

        if len(hands) > self.max_hands:
            hands = sorted(hands, key=lambda h: h['area'], reverse=True)[:self.max_hands]

        self.last_hands = hands
        return hands

    def _assign_hand_id(self, center):
        if not self.last_hands:
            hand_id = self.hand_id_counter
            self.hand_id_counter += 1
            return hand_id

        min_dist = float('inf')
        best_id = None

        for hand in self.last_hands:
            dist = np.linalg.norm(np.array(hand['center']) - np.array(center))
            if dist < min_dist and dist < 100:
                min_dist = dist
                best_id = hand['id']

        if best_id is not None:
            return best_id
        else:
            hand_id = self.hand_id_counter
            self.hand_id_counter += 1
            return hand_id

    def reset_ids(self):
        self.hand_id_counter = 1
        self.last_hands = []


def test_hand_detection():
    print("=== 测试手环检测模块 ===")

    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from video import VideoCapture

    cap = VideoCapture(0, "测试摄像头")
    cap.start()

    try:
        while True:
            frame = cap.get_frame()
            if frame is not None:
                detector = HandDetector()
                hands = detector.detect(frame)
                
                display = frame.copy()
                for hand in hands:
                    x, y, w, h = hand['bbox']
                    cv2.rectangle(display, (x, y), (x+w, y+h), (0, 255, 0), 3)
                    cv2.putText(display, f"Hand {hand['id']}", (x, y-10),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    cv2.circle(display, hand['center'], 5, (0, 0, 255), -1)
                
                cv2.imshow("Hand Detection Test", display)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    except KeyboardInterrupt:
        print("\n用户中断")
    finally:
        cap.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    test_hand_detection()
