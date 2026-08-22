#!/usr/bin/env bash
# Dumped It! One-Liner Installer for macOS and Linux
# https://github.com/zaryif/dumped-it

set -e

echo "🚀 Installing Dumped It! Date-Organized File Dumper..."

INSTALL_DIR="$HOME/.local/bin"
CONFIG_DIR="$HOME/.config/dumped-it"
mkdir -p "$INSTALL_DIR" "$CONFIG_DIR"

SCRIPT_URL="https://raw.githubusercontent.com/zaryif/dumped-it/main/dumped_it.py"
CONFIG_URL="https://raw.githubusercontent.com/zaryif/dumped-it/main/config.json"

# Download binary script and config
if command -v curl >/dev/null 2>&1; then
    curl -sSL "$SCRIPT_URL" -o "$INSTALL_DIR/dumped-it"
    [ ! -f "$CONFIG_DIR/config.json" ] && curl -sSL "$CONFIG_URL" -o "$CONFIG_DIR/config.json"
elif command -v wget >/dev/null 2>&1; then
    wget -q "$SCRIPT_URL" -O "$INSTALL_DIR/dumped-it"
    [ ! -f "$CONFIG_DIR/config.json" ] && wget -q "$CONFIG_URL" -O "$CONFIG_DIR/config.json"
else
    echo "❌ Error: Neither curl nor wget is installed."
    exit 1
fi

chmod +x "$INSTALL_DIR/dumped-it"

# Check PATH
if [[ ":$PATH:" != *":$INSTALL_DIR:"* ]]; then
    echo "💡 Note: Add $INSTALL_DIR to your PATH in ~/.bashrc or ~/.zshrc:"
    echo "   export PATH=\"\$HOME/.local/bin:\$PATH\""
fi

# Detect OS and offer background service installation
OS_NAME="$(uname -s)"

if [ "$OS_NAME" = "Darwin" ]; path_launchd="$HOME/Library/LaunchAgents/com.zaryif.dumpedit.plist"; then
    echo "🍏 Setting up macOS launchd daemon..."
    cat <<EOF > "$HOME/Library/LaunchAgents/com.zaryif.dumpedit.plist"
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.zaryif.dumpedit</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/env</string>
        <string>python3</string>
        <string>$INSTALL_DIR/dumped-it</string>
        <string>--daemon</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
</dict>
</plist>
EOF
    launchctl unload "$HOME/Library/LaunchAgents/com.zaryif.dumpedit.plist" 2>/dev/null || true
    launchctl load "$HOME/Library/LaunchAgents/com.zaryif.dumpedit.plist"
    echo "✅ macOS launchd background service enabled!"
elif [ "$OS_NAME" = "Linux" ]; then
    echo "🐧 Setting up Linux systemd user service..."
    SYSTEMD_DIR="$HOME/.config/systemd/user"
    mkdir -p "$SYSTEMD_DIR"
    cat <<EOF > "$SYSTEMD_DIR/dumped-it.service"
[Unit]
Description=Dumped It! Date-Organized File Dumper
After=network.target

[Service]
ExecStart=/usr/bin/env python3 $INSTALL_DIR/dumped-it --daemon
Restart=always
RestartSec=5

[Install]
WantedBy=default.target
EOF
    systemctl --user daemon-reload 2>/dev/null || true
    systemctl --user enable --now dumped-it.service 2>/dev/null || true
    echo "✅ Linux systemd user service enabled!"
fi

echo ""
echo "🎉 Dumped It! installed successfully!"
echo "Run 'dumped-it --help' to customize your watch & dump folders or date format."
