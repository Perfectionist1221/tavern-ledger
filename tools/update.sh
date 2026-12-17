#!/bin/bash
# Update bgpanel to the newest version of the branch this checkout follows, and rebuild what is built
# from source. Run it with the panel closed, then start the panel again.
set -euo pipefail
cd "$(dirname "$0")/.."

if ! git rev-parse --abbrev-ref --symbolic-full-name '@{u}' >/dev/null 2>&1; then
    echo "当前分支没有对应的远端分支，无法更新。" >&2
    exit 1
fi
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    echo "本地有未提交的改动，先处理它们（提交、或用 git stash 暂存）再更新：" >&2
    git status --short --untracked-files=no >&2
    exit 1
fi

before=$(git rev-parse HEAD)
echo "正在获取更新…"
git pull --ff-only
after=$(git rev-parse HEAD)
if [ "$before" = "$after" ]; then
    echo "已经是最新版本。"
    exit 0
fi
echo "更新了这些内容："
git log --format='  · %s' "$before..$after"

# Rebuild only what the update touched.
changed=$(git diff --name-only "$before" "$after")
if echo "$changed" | grep -q '^bgpanel/shell/'; then
    echo "正在重新构建浮层外壳…"
    bash bgpanel/shell/build.sh
fi
if echo "$changed" | grep -q '^simsidecar/'; then
    echo "正在重新构建胜率模拟程序（可能要几分钟）…"
    bash simsidecar/build.sh
fi
if echo "$changed" | grep -q '^tools/bgpanel_unplug.py\|^tools/install_unplug.sh'; then
    echo "拔线功能有更新：装过它的话，重新运行 tools/install_unplug.sh 才生效（要管理员权限）；只打美服的可以不管，打亚服时面板会提示。"
fi
echo "更新完成，请重新启动插件。"
