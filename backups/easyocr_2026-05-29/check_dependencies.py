#!/usr/bin/env python3
"""
依赖检查脚本
运行此脚本检查所有依赖是否已安装
"""

import sys


def check_dependency(module_name, import_name=None, package_name=None):
    import_name = import_name or module_name
    package_name = package_name or module_name

    try:
        module = __import__(import_name)
        version = getattr(module, '__version__', '未知版本')
        print(f"✅ {module_name}: {version}")
        return True
    except ImportError:
        print(f"❌ {module_name}: 未安装 (需要: pip install {package_name})")
        return False


def main():
    print("=" * 60)
    print("扑克牌监控系统 - 依赖检查")
    print("=" * 60)
    print()

    dependencies = [
        ('OpenCV', 'cv2', 'opencv-python'),
        ('NumPy', 'numpy', 'numpy'),
        ('PyYAML', 'yaml', 'pyyaml'),
        ('pyttsx3', 'pyttsx3', 'pyttsx3'),
        ('PyQt6', 'PyQt6', 'PyQt6'),
        ('PyTorch', 'torch', 'torch'),
    ]

    print("核心依赖:")
    print("-" * 60)
    all_ok = True
    for name, import_name, package_name in dependencies:
        if not check_dependency(name, import_name, package_name):
            all_ok = False

    print()
    print("GPU 加速检测:")
    print("-" * 60)
    try:
        import torch
        if torch.cuda.is_available():
            print(f"  ✅ GPU: {torch.cuda.get_device_name(0)} (CUDA {torch.version.cuda})")
        else:
            print("  ❌ CUDA 不可用（使用 CPU 模式，速度较慢）")
            print("     如需 GPU 加速，安装 CUDA 版 PyTorch:")
            print("       pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118")
    except ImportError:
        print("  ⚠️  torch 未安装（使用 CPU 模式，速度较慢）")

    print()
    print("=" * 60)

    if all_ok:
        print("✅ 所有依赖已安装完成！可以运行程序了。")
        print()
        print("启动程序:")
        print("  python main.py")
    else:
        print("❌ 部分依赖未安装，请先安装缺失的依赖。")
        print()
        print("安装命令:")
        print("  pip install -r requirements.txt")
        print()
        print("或者单独安装:")
        print("  pip install opencv-python numpy pyyaml pyttsx3 PyQt6 torch")

    print("=" * 60)

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
