import torch
print("CUDA:", torch.cuda.is_available())
if torch.cuda.is_available():
    print("GPU:", torch.cuda.get_device_name(0))

import easyocr
print("初始化 EasyOCR...")
reader = easyocr.Reader(['en'], gpu=True)
# 检查模型是否在 GPU 上
det_device = next(reader.detector.parameters()).device
rec_device = next(reader.recognizer.parameters()).device
print("检测模型设备:", det_device)
print("识别模型设备:", rec_device)
print("均在 GPU:", det_device.type == 'cuda' and rec_device.type == 'cuda')
