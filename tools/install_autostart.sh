#!/bin/bash
# 让插件随炉石自动启动、自动更新。只需运行一次，不需要管理员权限：
#   bash tools/install_autostart.sh              安装
#   bash tools/install_autostart.sh --uninstall  卸载
#
# 安装后，登录系统时会有一个很小的后台程序（tools/bgpanel_launcher.py）一直守着：
#   炉石一启动，它先把插件更新到最新版本，再启动插件；炉石退出，它把插件关掉。
# 它是当前用户的登录项（~/Library/LaunchAgents/com.bgpanel.launcher.plist），不改系统设置。
# 日志在 ~/Library/Logs/bgpanel/。
set -euo pipefail

LABEL=com.bgpanel.launcher
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
DOMAIN="gui/$(id -u)"

if [ "${1:-}" = "--uninstall" ]; then
  launchctl bootout "$DOMAIN/$LABEL" >/dev/null 2>&1 || true
  rm -f "$PLIST"
  echo "已卸载：插件不再随炉石自动启动。"
  exit 0
fi

# The Python that will run the panel: the checkout's own environment when it has one.
if [ -x "$REPO/python/bin/python3" ]; then      # 安装包自带的
  PYTHON="$REPO/python/bin/python3"
elif [ -x "$REPO/bgpanel/.venv/bin/python" ]; then
  PYTHON="$REPO/bgpanel/.venv/bin/python"
else
  PYTHON="$(command -v python3 || true)"
fi
if [ -z "$PYTHON" ] || ! "$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)'; then
  echo "需要 Python 3.12 或更新的版本（没有找到，或版本太旧）。" >&2
  exit 2
fi

mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs/bgpanel"
xml() { printf '%s' "$1" | sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g'; }
cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>$(xml "$PYTHON")</string>
    <string>$(xml "$REPO/tools/bgpanel_launcher.py")</string>
  </array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ProcessType</key><string>Interactive</string>
  <key>LimitLoadToSessionType</key><string>Aqua</string>
  <key>StandardOutPath</key><string>$(xml "$HOME/Library/Logs/bgpanel/launcher.out")</string>
  <key>StandardErrorPath</key><string>$(xml "$HOME/Library/Logs/bgpanel/launcher.out")</string>
</dict>
</plist>
PLIST

launchctl bootout "$DOMAIN/$LABEL" >/dev/null 2>&1 || true
launchctl bootstrap "$DOMAIN" "$PLIST"
echo "已安装。以后打开炉石，插件会自动更新并启动；关闭炉石，插件自动退出。"
echo "卸载：bash tools/install_autostart.sh --uninstall"
