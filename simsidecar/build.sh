#!/bin/bash
# Build the combat odds sidecar: produces simsidecar/target/release/bgsim
set -euo pipefail
cd "$(dirname "$0")"
if command -v cargo >/dev/null 2>&1; then
    CARGO=cargo
elif [ -x "$HOME/.cargo/bin/cargo" ]; then
    CARGO="$HOME/.cargo/bin/cargo"
else
    echo "找不到 cargo：请先用 rustup 安装 Rust（https://rustup.rs），再重新运行本脚本。" >&2
    exit 1
fi
"$CARGO" build --release
echo "已构建：$(pwd)/target/release/bgsim"
