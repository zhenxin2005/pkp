"""
摄像头 FPS 测试 —— 不依赖 GUI，纯测采集速度
"""
import cv2
import time

def test_camera_fps(source=0, duration=5):
    print(f"打开摄像头: {source}")
    cap = cv2.VideoCapture(source)
    
    if not cap.isOpened():
        print("❌ 无法打开摄像头")
        return
    
    # 读取实际分辨率
    w = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    h = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    fps = cap.get(cv2.CAP_PROP_FPS)
    print(f"摄像头参数: {int(w)}×{int(h)}, 标称 {fps:.1f} FPS")
    print(f"开始采集 {duration} 秒...")
    print()
    
    # 预热几帧
    for _ in range(10):
        cap.read()
    
    # 计时采集
    frame_count = 0
    start = time.time()
    
    while time.time() - start < duration:
        ret, frame = cap.read()
        if ret:
            frame_count += 1
    
    elapsed = time.time() - start
    actual_fps = frame_count / elapsed
    
    print(f"采集帧数: {frame_count}")
    print(f"耗时:     {elapsed:.2f} 秒")
    print(f"实际 FPS: {actual_fps:.1f}")
    print()
    
    if actual_fps >= 25:
        print("✅ 结论：摄像头采集正常，硬件没问题")
        print("   卡顿原因在 PyQt GUI 渲染层")
    elif actual_fps >= 15:
        print("⚠️  结论：FPS 偏低，可能是摄像头驱动或 USB 带宽限制")
    else:
        print("❌ 结论：FPS 严重不足，摄像头或驱动有问题")
    
    cap.release()


if __name__ == "__main__":
    import sys
    source = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    duration = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    test_camera_fps(source, duration)
