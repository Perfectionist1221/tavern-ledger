#!/bin/bash
# 一键拔线的一次性安装与卸载。需要管理员权限：
#   sudo bash tools/install_unplug.sh              安装
#   sudo bash tools/install_unplug.sh --uninstall  卸载
#
# 安装做两件事：
#   1. 把 bgpanel_unplug.py 复制到 /usr/local/libexec/bgpanel-unplug，归 root 所有，其他人只能读和执行；
#   2. 在 /etc/sudoers.d/bgpanel-unplug 里加一条规则：允许当前登录用户免密码、不带任何参数地运行这一个文件。
# 之后浮层的 Control+Option+D 就能直接拔线，不再问密码。
set -euo pipefail

TARGET_DIR=/usr/local/libexec
TARGET="$TARGET_DIR/bgpanel-unplug"
SUDOERS=/etc/sudoers.d/bgpanel-unplug
SOURCE="$(cd "$(dirname "$0")" && pwd)/bgpanel_unplug.py"
OLD_RELAY="$TARGET_DIR/bgpanel-relay"   # 2026-12-18 试过、没用上的本机中转；装过的话顺手清掉

remove_old_relay() {
  # 还在运行的话先结束它：只认 root 以 "python -I /usr/local/libexec/bgpanel-relay" 运行的进程
  ps -axo pid=,uid=,command= | awk '$2 == 0 && $3 ~ /[Pp]ython3?$/ && $4 == "-I" && $5 == "/usr/local/libexec/bgpanel-relay" && NF == 5 {print $1}' |
    while read -r pid; do kill -9 "$pid" 2>/dev/null || true; done
  rm -f "$OLD_RELAY" /var/run/bgpanel-relay.pid
  /sbin/pfctl -a com.apple/bgpanel_relay -F all >/dev/null 2>&1 || true
}

if [ "$(id -u)" -ne 0 ]; then
  echo "需要管理员权限：请在命令前加 sudo 再运行。" >&2
  exit 2
fi

if [ "${1:-}" = "--uninstall" ]; then
  rm -f "$SUDOERS" "$TARGET"
  remove_old_relay
  /sbin/pfctl -a com.apple/bgpanel_unplug -F rules >/dev/null 2>&1 || true
  echo "已卸载：授权规则和拔线程序都删掉了。"
  exit 0
fi

USER_NAME="${SUDO_USER:-}"
if [ -z "$USER_NAME" ] || [ "$USER_NAME" = "root" ] || ! [[ "$USER_NAME" =~ ^[A-Za-z0-9._-]+$ ]]; then
  echo "认不出是哪个用户在安装（请用 sudo 从你自己的账号运行）。" >&2
  exit 2
fi
if [ ! -f "$SOURCE" ]; then
  echo "找不到 $SOURCE" >&2
  exit 2
fi

install -d -o root -g wheel -m 755 "$TARGET_DIR"
install -o root -g wheel -m 755 "$SOURCE" "$TARGET"
remove_old_relay

# 规则先写到临时文件并用 visudo 检查，通过了才放进去；写坏的授权文件会让 sudo 整个不能用。
TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT
printf '%s ALL=(root) NOPASSWD: %s ""\n' "$USER_NAME" "$TARGET" > "$TMP"
/usr/sbin/visudo -cf "$TMP" >/dev/null
install -o root -g wheel -m 440 "$TMP" "$SUDOERS"

echo "装好了。浮层运行时按 Control+Option+D 拔线。"
echo "卸载：sudo bash $0 --uninstall"
