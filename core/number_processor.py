import yaml
from pathlib import Path
from typing import List, Dict


class NumberProcessor:
    def __init__(self):
        self.last_numbers = []

    @classmethod
    def from_config(cls, config_path="config/settings.yaml"):
        return cls()

    @staticmethod
    def _load_config(config_path):
        config_path = Path(config_path)
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        return {}

    def process(self, numbers: List[Dict]) -> List[Dict]:
        results = []
        
        for num in numbers:
            results.append({
                'number': num['number'],
                'confidence': num['confidence'],
                'bbox': num['bbox'],
                'center': num['center']
            })
        
        self.last_numbers = results
        return results


def test_processor():
    print("=== 测试数字处理模块 ===")
    
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from video import VideoCapture
    from detection import NumberRecognizer
    
    cap = VideoCapture(0, "测试摄像头")
    cap.start()
    
    try:
        recognizer = NumberRecognizer()
        processor = NumberProcessor()
        
        while True:
            frame = cap.get_frame()
            if frame is not None:
                numbers = recognizer.recognize(frame)
                results = processor.process(numbers)
                
                display = frame.copy()
                
                for res in results:
                    x1, y1, x2, y2 = [int(x) for x in res['bbox']]
                    color = (0, 255, 0)
                    cv2.rectangle(display, (x1, y1), (x2, y2), color, 3)
                    cv2.putText(display, f"数字{res['number']}", (x1, y1-10),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
                
                cv2.imshow("Number Processor Test", display)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    except KeyboardInterrupt:
        print("\n用户中断")
    finally:
        cap.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    import cv2
    test_processor()
