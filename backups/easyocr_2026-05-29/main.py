
import sys
import os
from pathlib import Path

def main():
    print("=" * 60)
    print("扑克牌监控语音播报系统")
    print("=" * 60)
    
    try:
        from gui import MainWindow
        from PyQt6.QtWidgets import QApplication
        
        app = QApplication(sys.argv)
        app.setStyle("Fusion")
        
        window = MainWindow()
        window.show()
        
        sys.exit(app.exec())
        
    except ImportError as e:
        print(f"错误: 缺少必要的依赖库: {e}")
        print("\n请先安装依赖:")
        print("pip install -r requirements.txt")
        sys.exit(1)
    except Exception as e:
        print(f"系统错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
