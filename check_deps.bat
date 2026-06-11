@echo off
chcp 65001 > nul
echo ========================================
echo 数字识别系统 - 依赖检查与安装脚本
echo ========================================
echo.

echo 正在查找Python安装位置...
echo.

:: 尝试常见Python安装位置
set PYTHON_FOUND=0

if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
    echo 找到Python: %LOCALAPPDATA%\Programs\Python\Python311\python.exe
    set PYTHON_PATH=%LOCALAPPDATA%\Programs\Python\Python311
    set PYTHON_FOUND=1
)

if exist "%LOCALAPPDATA%\Programs\Python\Python310\python.exe" (
    echo 找到Python: %LOCALAPPDATA%\Programs\Python\Python310\python.exe
    set PYTHON_PATH=%LOCALAPPDATA%\Programs\Python\Python310
    set PYTHON_FOUND=1
)

if exist "%LOCALAPPDATA%\Programs\Python\Python39\python.exe" (
    echo 找到Python: %LOCALAPPDATA%\Programs\Python\Python39\python.exe
    set PYTHON_PATH=%LOCALAPPDATA%\Programs\Python\Python39
    set PYTHON_FOUND=1
)

:: 检查VS Code的Python路径
if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
    echo 找到Python: %LOCALAPPDATA%\Programs\Python\Python311\python.exe
    set PYTHON_PATH=%LOCALAPPDATA%\Programs\Python\Python311
    set PYTHON_FOUND=1
)

if %PYTHON_FOUND%==0 (
    echo.
    echo ❌ 未找到Python安装！
    echo.
    echo 请从以下网址下载并安装Python:
    echo https://www.python.org/downloads/
    echo.
    echo 安装时请勾选 "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

echo.
echo ========================================
echo 检查依赖安装状态
echo ========================================
echo.

"%PYTHON_PATH%\python.exe" -c "import cv2; print('✅ OpenCV:', cv2.__version__)" 2>nul
if errorlevel 1 (
    echo ❌ OpenCV 未安装
)

"%PYTHON_PATH%\python.exe" -c "import numpy; print('✅ NumPy:', numpy.__version__)" 2>nul
if errorlevel 1 (
    echo ❌ NumPy 未安装
)

"%PYTHON_PATH%\python.exe" -c "import yaml; print('✅ PyYAML 已安装')" 2>nul
if errorlevel 1 (
    echo ❌ PyYAML 未安装
)

"%PYTHON_PATH%\python.exe" -c "import pyttsx3; print('✅ pyttsx3 已安装')" 2>nul
if errorlevel 1 (
    echo ❌ pyttsx3 未安装
)

"%PYTHON_PATH%\python.exe" -c "from PyQt6.QtWidgets import QApplication; print('✅ PyQt6 已安装')" 2>nul
if errorlevel 1 (
    echo ❌ PyQt6 未安装
)

"%PYTHON_PATH%\python.exe" -c "import ultralytics; print('✅ Ultralytics (YOLO) 已安装')" 2>nul
if errorlevel 1 (
    echo ⚠️ Ultralytics 未安装（系统将使用模拟模式）
)

echo.
echo ========================================
echo 如需安装依赖，请运行:
echo ========================================
echo.
echo %PYTHON_PATH%\python.exe -m pip install -r requirements.txt
echo.
echo 或者手动安装:
echo %PYTHON_PATH%\python.exe -m pip install opencv-python numpy pyyaml pyttsx3 PyQt6 easyocr
echo.
echo ========================================
pause
