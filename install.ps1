# Dumped It! One-Liner Installer for Windows PowerShell
# https://github.com/zaryif/dumped-it

Write-Host "🚀 Installing Dumped It! Date-Organized File Dumper..." -ForegroundColor Green

$InstallDir = "$HOME\.local\bin"
$ConfigDir = "$HOME\AppData\Roaming\dumped-it"

if (!(Test-Path -Path $InstallDir)) {
    New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
}
if (!(Test-Path -Path $ConfigDir)) {
    New-Item -ItemType Directory -Path $ConfigDir -Force | Out-Null
}

$ScriptUrl = "https://raw.githubusercontent.com/zaryif/dumped-it/main/dumped_it.py"
$ConfigUrl = "https://raw.githubusercontent.com/zaryif/dumped-it/main/config.json"

$ScriptPath = "$InstallDir\dumped-it.py"
$BatchPath = "$InstallDir\dumped-it.cmd"
$ConfigPath = "$ConfigDir\config.json"

Invoke-WebRequest -Uri $ScriptUrl -OutFile $ScriptPath
if (!(Test-Path -Path $ConfigPath)) {
    Invoke-WebRequest -Uri $ConfigUrl -OutFile $ConfigPath
}

# Create wrapper batch file
"@echo off`r`npython `"$ScriptPath`" %*" | Out-File -FilePath $BatchPath -Encoding ascii

# Add Startup Shortcut for Windows Startup Folder
$StartupFolder = [Environment]::GetFolderPath('Startup')
$ShortcutPath = "$StartupFolder\DumpedIt.lnk"
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = "python.exe"
$Shortcut.Arguments = "`"$ScriptPath`" --daemon"
$Shortcut.WindowStyle = 7 # Minimized
$Shortcut.Description = "Dumped It! Background Service"
$Shortcut.Save()

Write-Host "✅ Added Dumped It! to Windows Startup folder!" -ForegroundColor Cyan
Write-Host "🎉 Dumped It! installed successfully!" -ForegroundColor Green
Write-Host "Run 'dumped-it --help' from PowerShell or CMD to check usage." -ForegroundColor Yellow
