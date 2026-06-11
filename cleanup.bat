@echo off
cd /d "C:\Users\zhenx\Documents\trae_projects\pkp"
git ls-files --cached | findstr /b /l /c:"%%SystemDrive%%" > %TEMP%\git_remove.txt
for /f "tokens=* delims=" %%a in (%TEMP%\git_remove.txt) do (
    echo Removing %%a
    git rm --cached "%%a" >> nul 2>&1
)
echo Done
