#!/bin/bash
# 打一个预先编译好的安装包（Apple 芯片的 Mac），可选发布到 GitHub Releases。
#   bash tools/make_release.sh              只打包，产物在 dist/tavern-ledger-macos-arm64.tar.gz
#   bash tools/make_release.sh --trial      按工作区现在的样子打一个试用包（含未提交的改动）
#   bash tools/make_release.sh --publish    打包并发布为一个新的 Release（install.sh 和自动更新取的就是最新的 Release）
#
# 包里有：面板的 Python 源码和页面、编译好的浮层外壳与胜率模拟程序、一份独立版 Python、工具脚本。
# 装的人不需要 Xcode、Rust、Python。源码以仓库里同一个提交为准（GPL-3.0）。
set -euo pipefail
cd "$(dirname "$0")/.."

ASSET=tavern-ledger-macos-arm64.tar.gz
MIN_MACOS=13.0
# 独立版 Python：astral-sh/python-build-standalone 的发布文件，下载后核对校验值。
PY_RELEASE=20261208
PY_FILE="cpython-3.14.11+${PY_RELEASE}-aarch64-apple-darwin-install_only_stripped.tar.gz"
PY_SHA256=a69f847675d178c7569555ba9d5972eacbc35c537a9dae8cfe659aace7bff657
PY_URL="https://github.com/astral-sh/python-build-standalone/releases/download/${PY_RELEASE}/${PY_FILE//+/%2B}"
CACHE="$HOME/Library/Caches/tavern-ledger/python-${PY_RELEASE}"

PUBLISH=0
TRIAL=0   # --trial：按工作区现在的样子打一个试用包（含未提交的改动），不能发布
[ "${1:-}" = "--publish" ] && PUBLISH=1
[ "${1:-}" = "--trial" ] && TRIAL=1

if [ "$(uname -s)" != "Darwin" ] || [ "$(uname -m)" != "arm64" ]; then
  echo "只能在 Apple 芯片的 Mac 上打包。" >&2
  exit 2
fi
if [ "$TRIAL" = 0 ] && [ -n "$(git status --porcelain)" ]; then
  echo "工作区有未提交的改动：安装包必须对应一个提交，先提交再打包。" >&2
  exit 2
fi
if [ "$PUBLISH" = 1 ] && [ "$(git rev-parse HEAD)" != "$(git rev-parse '@{u}' 2>/dev/null || true)" ]; then
  echo "当前提交还没有推送：先推送，发布的安装包才和仓库里的源码对得上。" >&2
  exit 2
fi

TAG="v$(date +%Y%m%d)-$(git rev-parse --short HEAD)"
[ "$TRIAL" = 1 ] && TAG="$TAG-trial"

echo "编译浮层外壳（最低 macOS ${MIN_MACOS}）…"
PANEL_MIN_MACOS="$MIN_MACOS" bash bgpanel/shell/build.sh
echo "编译胜率模拟程序…"
bash simsidecar/build.sh >/dev/null

mkdir -p "$CACHE"
if [ ! -f "$CACHE/$PY_FILE" ]; then
  echo "下载独立版 Python…"
  curl -fsSL -o "$CACHE/$PY_FILE.part" "$PY_URL"
  mv "$CACHE/$PY_FILE.part" "$CACHE/$PY_FILE"
fi
echo "$PY_SHA256  $CACHE/$PY_FILE" | shasum -a 256 -c - >/dev/null || { echo "独立版 Python 的校验值不对，不打包。" >&2; exit 3; }

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
STAGE="$WORK/tavern-ledger"
mkdir -p "$STAGE"
if [ "$TRIAL" = 1 ]; then
  git ls-files -co --exclude-standard -z | tar --null -T - -cf - | tar -x -C "$STAGE"
else
  git archive HEAD | tar -x -C "$STAGE"
fi
# 运行用不到的：引擎源码与测试（源码在仓库里）、面板的测试。
rm -rf "$STAGE/simsidecar/vendor" "$STAGE/simsidecar/src" "$STAGE/simsidecar/tests" \
       "$STAGE/simsidecar/Cargo.toml" "$STAGE/simsidecar/Cargo.lock" "$STAGE/bgpanel/tests" "$STAGE/docs"
mkdir -p "$STAGE/bgpanel/shell/build" "$STAGE/simsidecar/target/release"
cp bgpanel/shell/build/Panel "$STAGE/bgpanel/shell/build/Panel"
cp simsidecar/target/release/bgsim "$STAGE/simsidecar/target/release/bgsim"
tar -xzf "$CACHE/$PY_FILE" -C "$STAGE"
# 独立版 Python 里用不到的大块头。
PYLIB="$STAGE/python/lib/python3.14"
rm -rf "$PYLIB/test" "$PYLIB/idlelib" "$PYLIB/tkinter" "$PYLIB/turtledemo" "$PYLIB/ensurepip" \
       "$PYLIB/site-packages/pip" "$PYLIB/site-packages"/pip-*.dist-info "$STAGE/python/share"
find "$STAGE/python" -name "__pycache__" -type d -prune -exec rm -rf {} +
echo "$TAG" > "$STAGE/VERSION"

# 装好的东西能不能跑：用包里的 Python 导入面板，问一下模拟程序和外壳。
( cd "$STAGE/bgpanel" && "$STAGE/python/bin/python3" -I -c "import sys; sys.path.insert(0, '.'); import bgpanel.server, bgpanel.cardwatch; assert bgpanel.server.SIM_BINARY.exists() and bgpanel.server.SHELL_BINARY.exists() and bgpanel.cardwatch.SNAPSHOT_PATH.exists()" )

mkdir -p dist
tar -czf "dist/$ASSET" -C "$WORK" tavern-ledger
SIZE=$(du -h "dist/$ASSET" | cut -f1)
echo "已打包：dist/$ASSET（$SIZE），版本 $TAG"

if [ "$PUBLISH" = 1 ]; then
  gh release create "$TAG" "dist/$ASSET" --title "$TAG" \
    --notes "预先编译好的安装包（Apple 芯片的 Mac，macOS ${MIN_MACOS} 及以上）。安装方法见 INSTALL.zh-CN.md。对应提交 $(git rev-parse --short HEAD)。"
  echo "已发布：$TAG"
fi
