#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
# PANEL_MIN_MACOS=13.0 之类：让编出来的程序能在更旧的系统上运行（发布安装包时用）；不设则按本机系统。
TARGET=()
if [ -n "${PANEL_MIN_MACOS:-}" ]; then
  TARGET=(-target "$(uname -m)-apple-macos${PANEL_MIN_MACOS}")
fi
# 纯判断逻辑单独编成一个静态模块，Panel 和自测程序都链接它。
swiftc ${TARGET[@]+"${TARGET[@]}"} -O -parse-as-library -module-name OverlayVisibility -emit-module -emit-module-path build/OverlayVisibility.swiftmodule \
  -c OverlayVisibility.swift -o build/OverlayVisibility.o
swiftc ${TARGET[@]+"${TARGET[@]}"} -O Panel.swift build/OverlayVisibility.o -I build -o build/Panel -framework AppKit -framework WebKit -framework Carbon
# 自测程序：build/OverlayVisibilityTests
swiftc ${TARGET[@]+"${TARGET[@]}"} -O OverlayVisibilityTests.swift build/OverlayVisibility.o -I build -o build/OverlayVisibilityTests
