import cv2, easyocr, time, numpy as np
import torch

print("CUDA:", torch.cuda.is_available())
if torch.cuda.is_available():
    print("GPU:", torch.cuda.get_device_name(0))

print("初始化 EasyOCR...")
reader = easyocr.Reader(['en'], gpu=True)

# 创建测试帧（模拟实际画面）
frame = np.zeros((480, 640, 3), dtype=np.uint8)
cv2.putText(frame, "5", (280, 300), cv2.FONT_HERSHEY_SIMPLEX, 8, (255, 255, 255), 10)

print("预热...")
reader.readtext(frame)

print("连续 10 帧测试...")
start = time.time()
for i in range(10):
    results = reader.readtext(frame)
    elapsed = time.time() - start
    print(f"  第{i+1}帧: {results}, 累计 {elapsed:.2f}s")

avg = (time.time() - start) / 10 * 1000
print(f"10帧总计: {time.time()-start:.2f}s, 平均: {avg:.0f}ms/帧")
