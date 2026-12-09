#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
# 纯判断逻辑单独编成一个静态模块，Panel 和自测程序都链接它。
swiftc -O -parse-as-library -module-name OverlayVisibility -emit-module -emit-module-path build/OverlayVisibility.swiftmodule \
  -c OverlayVisibility.swift -o build/OverlayVisibility.o
swiftc -O Panel.swift build/OverlayVisibility.o -I build -o build/Panel -framework AppKit -framework WebKit -framework Carbon
# 自测程序：build/OverlayVisibilityTests
swiftc -O OverlayVisibilityTests.swift build/OverlayVisibility.o -I build -o build/OverlayVisibilityTests
