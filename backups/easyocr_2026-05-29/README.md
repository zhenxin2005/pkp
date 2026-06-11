# 数字识别语音播报系统

一个基于计算机视觉和人工智能的实时数字识别系统，能够通过摄像头识别数字（0-9），并通过语音播报检测结果。

## 功能特性

- 🎥 实时视频采集（支持本地摄像头和网络摄像头）
- 🔢 数字 OCR 识别（EasyOCR，目标数字 0-9）
- 🔊 中文语音播报（pyttsx3 离线合成）
- 💻 友好的图形界面（PyQt6）
- 🧩 模块化设计，各模块可独立测试
- ⚠️ 无 EasyOCR 时自动切换模拟模式，便于开发调试

## 项目结构

```
pkp/
├── main.py                    # 主程序入口
├── requirements.txt           # Python 依赖
├── check_dependencies.py      # Python 依赖检查脚本
├── check_deps.bat             # Windows 依赖检查与安装引导
├── find_python.bat            # 查找 Python 安装位置
├── config/
│   └── settings.yaml         # 配置文件
├── video/
│   ├── __init__.py
│   └── video_capture.py      # 视频采集模块（多摄像头支持）
├── detection/
│   ├── __init__.py
│   └── number_recognition.py # 数字 OCR 识别模块（EasyOCR）
├── core/
│   ├── __init__.py
│   └── number_processor.py   # 数字结果处理模块
├── voice/
│   ├── __init__.py
│   └── tts_engine.py         # 语音播报模块（pyttsx3）
├── gui/
│   ├── __init__.py
│   └── main_window.py        # PyQt6 GUI 界面
├── docs/                     # 文档目录
└── utils/                    # 工具模块
    ├── frame_utils.py        # 绘制辅助函数（已废弃）
    └── logger.py             # 日志模块
```

## 安装

### 1. 环境要求

- Python 3.8+
- Windows 10/11
- 网络摄像头或本地摄像头

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. GPU 加速（强烈推荐）

系统使用 EasyOCR 进行数字识别。CPU 推理约 500ms/帧，**启用 GPU 后可降至约 80ms/帧**（实测 RTX 3050，6 倍提速）。

EasyOCR 底层依赖 PyTorch。`pip install` 默认安装 CPU 版，需要手动替换为 CUDA 版：

```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

确认 GPU 可用：

```bash
python -c "import torch; print('CUDA:', torch.cuda.is_available())"
```

输出 `True` 即成功。支持任何 NVIDIA 显卡（需安装 CUDA 驱动），AMD/Intel 显卡暂不支持。

### 4. 无 GPU 模式（可选）

如果不想安装 GPU 依赖，系统会自动使用 CPU 推理。未安装 EasyOCR 时还会进一步降级为模拟模式运行。

```bash
pip install easyocr
```

## 使用说明

### 快速启动

```bash
python main.py
```

### 依赖检查

```bash
# 检查依赖是否安装
python check_dependencies.py

# 或使用 Windows 批处理脚本
check_deps.bat
```

### 模块测试

各个模块都有独立的测试功能：

```bash
# 测试视频采集
python video/video_capture.py

# 测试数字识别
python detection/number_recognition.py

# 测试结果处理
python core/number_processor.py

# 测试语音播报
python voice/tts_engine.py
```

## 配置说明

编辑 `config/settings.yaml` 来调整系统参数：

```yaml
video:
  sources:
    - name: "摄像头1"
      url: 0  # 本地摄像头
    - name: "网络摄像头"
      url: "rtsp://192.168.1.100:554/stream"
  frame_width: 1920
  frame_height: 1080
  fps: 30

number_recognition:
  confidence_threshold: 0.2   # OCR 置信度阈值
  max_numbers: 5              # 最大识别数字数量
  skip_frames: 2              # 跳帧数（每N帧处理一次）
  resize_scale: 0.7          # 图像缩放比例

tts:
  rate: 150
  enabled: true

gui:
  window_width: 1280
  window_height: 720
```

## 使用流程

1. 启动程序：`python main.py`
2. 点击「启动」按钮开始监控
3. 系统会自动识别摄像头画面中的数字（0-9）
4. 检测到数字后会自动语音播报，并在界面表格中显示结果

## 技术栈

- **OpenCV**: 视频采集和图像处理
- **EasyOCR**: 数字 OCR 识别
- **pyttsx3**: 离线语音合成
- **PyQt6**: 图形界面
- **NumPy**: 数值计算

## 文档

- `docs/client_requirement_doc.html` - 客户需求文档（HTML 格式）
- `docs/client_requirement_doc.md` - 客户需求文档（Markdown）
- `docs/implementation_doc.html` - 实现方案文档（HTML 格式）
- `docs/implementation_doc.md` - 实现方案文档（Markdown）
- `docs/implementation_doc_picture.html` - 图文介绍（推荐给客户看）
- `docs/development_doc.md` - 开发文档

## 开发说明

### 分模块开发

项目采用模块化设计，每个模块独立测试和开发：

1. `video/` - 视频采集模块（支持本地和网络摄像头）
2. `detection/` - 检测模块（数字 OCR 识别 + 手环检测预留）
3. `core/` - 核心业务逻辑（数字结果处理）
4. `voice/` - 语音模块（TTS 播报）
5. `gui/` - 界面模块（PyQt6）

### 添加新功能

- 添加新的检测算法：修改 `detection/` 目录下的文件
- 自定义语音播报：修改 `voice/tts_engine.py`
- 扩展界面功能：修改 `gui/main_window.py`

## 注意事项

- 确保摄像头正常工作
- 第一次运行时需要等待语音引擎初始化
- 无 EasyOCR 时系统自动使用模拟模式

## 许可证

本项目仅供学习和研究使用。
