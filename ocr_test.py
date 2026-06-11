"""
数字 OCR 独立测试 —— 拍照一张 → 识别 → 输出结果
用法: python ocr_test.py
"""
import cv2
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from detection import NumberRecognizer

def main():
    print("=" * 50)
    print("数字 OCR 独立测试")
    print("=" * 50)

    # 初始化识别器
    print("\n[1] 初始化 EasyOCR...")
    t0 = time.time()
    recognizer = NumberRecognizer(skip_frames=0, resize_scale=1.0, confidence_threshold=0.1)
    print(f"    耗时: {time.time() - t0:.1f}s")
    print(f"    模式: {'EasyOCR 真实识别' if not recognizer.use_simulated else '⚠️  模拟模式（未装 easyocr）'}")
    print(f"    目标数字: {recognizer.target_numbers}")

    # 拍照
    print("\n[2] 打开摄像头拍照...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("    ❌ 无法打开摄像头")
        return

    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"    分辨率: {w}×{h}")

    # 跳过前几帧让摄像头稳定
    for _ in range(10):
        cap.read()
    
    ret, frame = cap.read()
    cap.release()

    if not ret:
        print("    ❌ 拍照失败")
        return

    # 保存原图
    save_path = "ocr_test_frame.jpg"
    cv2.imwrite(save_path, frame)
    print(f"    已保存: {save_path} ({w}×{h})")

    # 识别
    print("\n[3] 开始识别...")
    t0 = time.time()
    results = recognizer.recognize(frame)
    elapsed = time.time() - t0

    print(f"    耗时: {elapsed:.1f}s")
    print(f"    检测到 {len(results)} 个数字:")
    print()

    if results:
        for r in results:
            print(f"    数字: {r['number']}  |  置信度: {r['confidence']:.3f}  |  位置: {r['bbox']}")
    else:
        print("    ⚠️  未检测到任何数字")
        print()
        print("    可能原因:")
        print("    1. 摄像头画面中没有清晰的数字 0-9")
        print("    2. 光线不足或数字太小")
        print("    3. 查看保存的图片 ocr_test_frame.jpg 确认画面内容")
        print("    4. 如果终端没显示 'EasyOCR 真实识别'，说明在模拟模式")

    print()
    print("=" * 50)
    print(f"图片已保存为 ocr_test_frame.jpg，你可以打开看看")
    print("摄像头是否拍到了清晰的数字")

if __name__ == "__main__":
    main()
