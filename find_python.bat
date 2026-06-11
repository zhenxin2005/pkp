@echo off
chcp 65001 > nul
echo ========================================
echo 查找Python安装位置
echo ========================================
echo.

echo 搜索 %LOCALAPPDATA%\Programs\Python ...
echo.

if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
    echo ✅ 找到: %LOCALAPPDATA%\Programs\Python\Python311\python.exe
    echo.
    echo 建议添加到PATH:
    echo   %LOCALAPPDATA%\Programs\Python\Python311
    echo   %LOCALAPPDATA%\Programs\Python\Python311\Scripts
)

if exist "%LOCALAPPDATA%\Programs\Python\Python310\python.exe" (
    echo ✅ 找到: %LOCALAPPDATA%\Programs\Python\Python310\python.exe
)

if exist "%LOCALAPPDATA%\Programs\Python\Python39\python.exe" (
    echo ✅ 找到: %LOCALAPPDATA%\Programs\Python\Python39\python.exe
)

echo.
echo ========================================
echo 尝试直接运行Python...
echo ========================================
echo.

if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
    echo 运行 %LOCALAPPDATA%\Programs\Python\Python311\python.exe --version
    %LOCALAPPDATA%\Programs\Python\Python311\python.exe --version
)

echo.
echo ========================================
echo 检查是否是从Microsoft Store安装的...
echo ========================================
echo.

if exist "%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe" (
    echo ⚠️ 发现 Microsoft Store Python 快捷方式
    echo    %LOCALAPPDATA%\Microsoft\WindowsApps\python.exe
    echo.
    echo 如果你不需要Microsoft Store版本的Python，可以删除这个快捷方式
    echo 或者禁用 Windows Apps执行别名:
    echo   设置 -> 应用 -> 高级应用设置 -> 应用执行别名
    echo   关闭 Python/python.exe 和 Python\python3.exe
)

echo.
pause
