#!/bin/bash
# 酒馆账本（Tavern Ledger）一条命令安装。在终端里粘贴：
#
#   curl -fsSL https://raw.githubusercontent.com/Perfectionist1221/tavern-ledger/main/install.sh | bash
#
# 它会：下载预先编译好的安装包（不需要 Xcode、Rust、Python）、打开炉石的游戏日志、
# 装上"随炉石自动启动和更新"。不需要管理员权限。装在 ~/Library/Application Support/TavernLedger。
#
#   … | bash -s -- --uninstall    卸载
#   bash install.sh --update      只更新程序（自动更新用的就是它）
#
# 只支持 Apple 芯片的 Mac；Intel 的 Mac 请按 INSTALL.zh-CN.md 从源码安装。
set -euo pipefail

main() {
  local REPO_URL="https://github.com/Perfectionist1221/tavern-ledger"
  local ASSET="tavern-ledger-macos-arm64.tar.gz"
  local URL="${TAVERN_LEDGER_URL:-$REPO_URL/releases/latest/download/$ASSET}"
  local BASE="$HOME/Library/Application Support/TavernLedger"
  local APP="$BASE/app"
  local MODE="install"
  case "${1:-}" in
    --update) MODE="update" ;;
    --uninstall) MODE="uninstall" ;;
    "") ;;
    *) echo "不认识的参数：$1" >&2; return 2 ;;
  esac

  if [ "$MODE" = "uninstall" ]; then
    if [ -f "$APP/tools/install_autostart.sh" ]; then
      bash "$APP/tools/install_autostart.sh" --uninstall >/dev/null 2>&1 || true
    else
      launchctl bootout "gui/$(id -u)/com.bgpanel.launcher" >/dev/null 2>&1 || true
      rm -f "$HOME/Library/LaunchAgents/com.bgpanel.launcher.plist"
    fi
    rm -rf "$BASE"
    echo "已卸载酒馆账本。"
    echo "对局存档和缓存还留在 ~/Library/Application Support/bgpanel，不需要的话可以手动删掉。"
    return 0
  fi

  if [ "$(uname -s)" != "Darwin" ]; then
    echo "酒馆账本只支持 macOS。" >&2
    return 2
  fi
  if [ "$(uname -m)" != "arm64" ]; then
    echo "这个安装包只支持 Apple 芯片的 Mac。Intel 的 Mac 请按说明从源码安装：" >&2
    echo "  $REPO_URL/blob/main/INSTALL.zh-CN.md" >&2
    return 2
  fi

  mkdir -p "$BASE"
  local TMP
  TMP="$(mktemp -d "$BASE/.download.XXXXXX")"
  # shellcheck disable=SC2064
  trap "rm -rf '$TMP'" EXIT

  [ "$MODE" = "install" ] && echo "正在下载酒馆账本…"
  if ! curl -fL --retry 2 --connect-timeout 20 -sS -o "$TMP/$ASSET" "$URL"; then
    echo "下载失败：检查一下网络，或者稍后再试。" >&2
    return 3
  fi
  tar -xzf "$TMP/$ASSET" -C "$TMP"
  local NEW="$TMP/tavern-ledger"
  if [ ! -f "$NEW/VERSION" ] || [ ! -x "$NEW/python/bin/python3" ] || [ ! -f "$NEW/bgpanel/bgpanel/server.py" ]; then
    echo "下载到的安装包不完整，没有安装。" >&2
    return 3
  fi
  # 浏览器下载的文件会被系统打上"来自互联网"的标记；curl 不会，但保险起见去掉。
  xattr -dr com.apple.quarantine "$NEW" >/dev/null 2>&1 || true

  # 换上新版本：先把旧的挪开，换好再删。正在运行的程序不受影响，下次启动用新的。
  rm -rf "$BASE/app.old"
  [ -d "$APP" ] && mv "$APP" "$BASE/app.old"
  mv "$NEW" "$APP"
  rm -rf "$BASE/app.old"
  local VERSION
  VERSION="$(cat "$APP/VERSION")"

  if [ "$MODE" = "update" ]; then
    echo "已更新到 $VERSION"
    return 0
  fi
  echo "已安装 $VERSION"

  enable_logging
  if [ "${TAVERN_LEDGER_NO_AUTOSTART:-}" != "1" ]; then
    bash "$APP/tools/install_autostart.sh" >/dev/null
  fi

  echo
  echo "装好了。打开炉石（如果炉石正开着，先退出再打开一次），进一局酒馆战棋就能看到。"
  echo "· 以后不用再管：开炉石它自动出现，有新版本自动更新。"
  echo "· 第一次要下载卡牌数据和排行榜，对手分数要过几分钟才有。"
  echo "· 头像旁的标记对不上位置时，按 Control+Option+L 校准，方法见："
  echo "  $REPO_URL/blob/main/INSTALL.zh-CN.md"
  echo "· 卸载：curl -fsSL https://raw.githubusercontent.com/Perfectionist1221/tavern-ledger/main/install.sh | bash -s -- --uninstall"
}

# 打开炉石的游戏日志：只补上缺的，不动已有的设置。
enable_logging() {
  local DIR="$HOME/Library/Preferences/Blizzard/Hearthstone"
  local CFG="$DIR/log.config"
  mkdir -p "$DIR"
  touch "$CFG"
  local section verbose added=0
  for section in Power LoadingScreen Gameplay; do
    if ! grep -q "^\[$section\]" "$CFG"; then
      verbose=False
      [ "$section" = "Power" ] && verbose=True
      # 文件末尾没有换行时先补一个
      [ -s "$CFG" ] && [ -n "$(tail -c 1 "$CFG")" ] && echo >> "$CFG"
      [ -s "$CFG" ] && echo >> "$CFG"
      printf '[%s]\nLogLevel=1\nFilePrinting=True\nConsolePrinting=False\nScreenPrinting=False\nVerbose=%s\n' \
        "$section" "$verbose" >> "$CFG"
      added=1
    fi
  done
  [ "$added" = 1 ] && echo "已打开炉石的游戏日志。"
  # [Power] 一段本来就有、但不是详细模式：不替别人改，说一声。
  if ! awk '/^\[/{p=($0=="[Power]")} p&&/^Verbose=True/{f=1} END{exit !f}' "$CFG"; then
    echo "注意：log.config 里 [Power] 一段的 Verbose 不是 True，胜率和阵容会不全。请把它改成 Verbose=True。"
  fi

  # 取消单个日志文件的大小上限，否则一局打到一半日志就停了。
  local HS="${TAVERN_LEDGER_HS_DIR:-/Applications/Hearthstone}"
  local CLIENT="$HS/client.config"
  if [ ! -d "$HS" ]; then
    echo "注意：没有在 /Applications/Hearthstone 找到炉石。装好炉石后请运行下面这一行，否则日志写到一半会停："
    echo "  printf '[Log]\\nFileSizeLimit.Int=-1\\n' > <炉石所在的文件夹>/client.config"
  elif [ ! -f "$CLIENT" ]; then
    printf '[Log]\nFileSizeLimit.Int=-1\n' > "$CLIENT"
    echo "已取消日志文件的大小上限。"
  elif ! grep -q "^FileSizeLimit.Int" "$CLIENT"; then
    if grep -q "^\[Log\]" "$CLIENT"; then
      echo "注意：$CLIENT 里已有 [Log] 一段但没有大小上限的设置。请在 [Log] 下面加一行 FileSizeLimit.Int=-1。"
    else
      [ -s "$CLIENT" ] && [ -n "$(tail -c 1 "$CLIENT")" ] && echo >> "$CLIENT"
      printf '[Log]\nFileSizeLimit.Int=-1\n' >> "$CLIENT"
      echo "已取消日志文件的大小上限。"
    fi
  fi
}

main "$@"
