"""
YOLOv8 扑克牌面数字检测模块
替代原有的 EasyOCR NumberRecognizer
支持检测 + 空间聚类分组
"""

import yaml
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    print("[Warning] 未安装 ultralytics，YOLO 检测不可用")
    YOLO_AVAILABLE = False

# 类别标签（与训练时 dataset.yaml 一致）
CLASS_LABELS = ['1', '2', '3', '4', '5', '6', '7',
                '八', '九', '十', 'J', 'Q', 'K']

# TTS 播报映射：某些字符需要转为中文读法
TTS_MAP = {
    '1': '1', '2': '2', '3': '3', '4': '4', '5': '5', '6': '6', '7': '7',
    '八': '八', '九': '九', '十': '十',
    'J': 'J', 'Q': 'Q', 'K': 'K',
}


class YoloDetector:
    """YOLO 数字检测器，支持单帧检测和空间聚类"""

    def __init__(self, model_path: str = "models/yolo_card.pt",
                 confidence_threshold: float = 0.5,
                 cluster_distance: int = 80):
        self.confidence_threshold = confidence_threshold
        self.cluster_distance = cluster_distance
        self.model = None
        self.last_results = []

        if YOLO_AVAILABLE:
            model_p = Path(model_path)
            if not model_p.exists():
                print(f"[YOLO] 模型不存在: {model_path}")
                self.use_simulated = True
                return
            try:
                self.model = YOLO(str(model_p))
                self.use_simulated = False
                print(f"[YOLO] 加载模型: {model_path}")
                print(f"[YOLO] 类别数: {len(CLASS_LABELS)}")
                print(f"[YOLO] 聚类距离阈值: {cluster_distance}px")
            except Exception as e:
                print(f"[YOLO] 加载失败: {e}")
                self.use_simulated = True
        else:
            self.use_simulated = True

    @classmethod
    def from_config(cls, config_path="config/settings.yaml"):
        config = cls._load_config(config_path)
        yolo_cfg = config.get('yolo_detection', {})
        return cls(
            model_path=yolo_cfg.get('model_path', 'models/yolo_card.pt'),
            confidence_threshold=yolo_cfg.get('confidence_threshold', 0.5),
            cluster_distance=yolo_cfg.get('cluster_distance', 80),
        )

    @staticmethod
    def _load_config(config_path):
        config_path = Path(config_path)
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        return {}

    def detect(self, frame) -> List[Dict]:
        """对单帧进行 YOLO 检测，返回所有检测结果"""
        if self.use_simulated or self.model is None:
            return self._simulate_detection(frame)

        results = self.model(frame, verbose=False, device=0)[0]
        detections = []

        for box in results.boxes:
            cls_id = int(box.cls[0])
            conf = float(box.conf[0])
            if conf < self.confidence_threshold:
                continue

            x1, y1, x2, y2 = map(int, box.xyxy[0])
            label = CLASS_LABELS[cls_id] if cls_id < len(CLASS_LABELS) else f"cls{cls_id}"

            detections.append({
                'bbox': (x1, y1, x2, y2),
                'center': ((x1 + x2) / 2, (y1 + y2) / 2),
                'number': label,
                'confidence': float(f"{conf:.3f}"),
                'class_id': cls_id,
            })

        self.last_results = detections
        return detections

    def cluster(self, detections: List[Dict]) -> List[List[Dict]]:
        """
        将检测结果按空间距离聚类分组。
        返回分组列表，每组内的数字按 x 坐标排序（从左到右）。
        """
        if not detections:
            return []

        groups = []
        used = set()
        sorted_dets = sorted(detections, key=lambda d: d['confidence'], reverse=True)

        for i, d in enumerate(sorted_dets):
            if i in used:
                continue
            group = [d]
            used.add(i)
            cx, cy = d['center']

            for j, other in enumerate(sorted_dets):
                if j in used:
                    continue
                ox, oy = other['center']
                dist = np.sqrt((cx - ox) ** 2 + (cy - oy) ** 2)
                if dist < self.cluster_distance:
                    group.append(other)
                    used.add(j)

            # 组内按 x 坐标排序（左到右）
            group.sort(key=lambda x: x['center'][0])
            groups.append(group)

        # 组间按平均 x 坐标排序
        groups.sort(key=lambda g: sum(d['center'][0] for d in g) / len(g))
        return groups

    def detect_and_cluster(self, frame) -> List[List[Dict]]:
        """检测 + 聚类，一步完成"""
        detections = self.detect(frame)
        return self.cluster(detections)

    def _simulate_detection(self, frame) -> List[Dict]:
        """模拟模式（无模型时回退）"""
        import random
        h, w = frame.shape[:2]
        detections = []
        n = random.randint(0, 3)
        for _ in range(n):
            x1 = random.randint(50, w - 200)
            y1 = random.randint(50, h - 200)
            x2 = x1 + random.randint(40, 80)
            y2 = y1 + random.randint(40, 80)
            label = random.choice(CLASS_LABELS)
            detections.append({
                'bbox': (x1, y1, x2, y2),
                'center': ((x1 + x2) / 2, (y1 + y2) / 2),
                'number': label,
                'confidence': round(random.uniform(0.6, 0.98), 3),
                'class_id': CLASS_LABELS.index(label),
            })
        return detections


def test_yolo_detector():
    """单元测试：用摄像头实测 YOLO 效果"""
    print("=== 测试 YOLO 检测器 ===")
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from video import VideoCapture

    detector = YoloDetector()

    cap = VideoCapture(0, "测试摄像头")
    cap.start()

    try:
        import time
        fps_counter = 0
        fps_timer = time.time()

        while True:
            frame = cap.get_frame()
            if frame is None:
                continue

            # 检测+聚类
            groups = detector.detect_and_cluster(frame)
            all_dets = [d for g in groups for d in g]

            # 统计 FPS
            fps_counter += 1
            if time.time() - fps_timer >= 1.0:
                print(f"FPS: {fps_counter}, 检测数: {len(all_dets)}, 组数: {len(groups)}")
                if groups:
                    for i, g in enumerate(groups):
                        nums = [d['number'] for d in g]
                        print(f"  组{i}: {', '.join(nums)}")
                fps_counter = 0
                fps_timer = time.time()

            # 画框
            display = frame.copy()
            colors = [(0, 255, 0), (255, 0, 0), (0, 0, 255), (255, 255, 0)]
            for gi, group in enumerate(groups):
                color = colors[gi % len(colors)]
                for d in group:
                    x1, y1, x2, y2 = d['bbox']
                    cv2.rectangle(display, (x1, y1), (x2, y2), color, 2)
                    cv2.putText(display, f"{d['number']} {d['confidence']:.2f}",
                                (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX,
                                0.6, color, 2)

            cv2.imshow("YOLO Detection", display)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    except KeyboardInterrupt:
        print("\n用户中断")
    finally:
        cap.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    import cv2
    test_yolo_detector()
