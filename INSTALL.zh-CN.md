# 酒馆账本 安装说明

## 安装：一条命令

打开"终端"（在启动台里搜"终端"），把下面这一行粘贴进去，按回车：

```bash
curl -fsSL https://raw.githubusercontent.com/Perfectionist1221/tavern-ledger/main/install.sh | bash
```

等一两分钟，看到"装好了"就行。然后打开炉石（炉石正开着的话，先退出再打开一次），进一局酒馆战棋，左侧排行栏的头像旁应该出现本数小旗。

**以后不用再开终端**：打开炉石，插件自动出现；有新版本，它自己更新；关闭炉石，它自己退出。

这条命令做了三件事，都不需要管理员权限：

- 下载编译好的程序，放在 `~/Library/Application Support/TavernLedger`。不需要另装 Xcode、Python 或 Rust。
- 打开炉石的游戏日志（插件只读这些日志）。只补上缺的设置，不改你已有的。
- 装上一个登录项，让插件随炉石启动和更新。

要求：

- **Apple 芯片的 Mac**（M1 及以后），macOS 13 或更新。Intel 的 Mac 见下面的"从源码安装"。
- 炉石全屏运行，单显示器。
- 炉石装在默认位置 `/Applications/Hearthstone`。装在别处的话，命令跑完会提示你多做一步。

第一次启动要下载卡牌数据和排行榜，排行榜要几分钟才下完，这期间对手分数显示不出来，属于正常。

装完接着看下面的"校准位置"：头像的位置因屏幕而异，多半要调一次。

## 从源码安装

Intel 的 Mac，或者想自己改代码的人用这种装法。全部在终端里完成，大约 15 分钟，其中大半是等编译。已经用上面那条命令装好的人跳过这一节。

### 第 1 步：装工具

Xcode 命令行工具（编译浮层外壳用，里面也带 git）：

```bash
xcode-select --install
```

Python 3.12 或更新的版本。系统自带的 Python 太旧，要另装。用 Homebrew 的话：

```bash
brew install python
```

装完确认版本不低于 3.12：

```bash
python3 --version
```

Rust（只有胜率功能需要；不装的话其余功能照常，只是没有胜率条）：

```bash
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
```

### 第 2 步：下载

选一个以后不会移动的位置。装好自动启动之后，移动或删除这个文件夹会让它失效。

```bash
cd ~/Documents
```

```bash
git clone https://github.com/Perfectionist1221/tavern-ledger.git
```

```bash
cd tavern-ledger
```

后面的命令都在这个文件夹里运行。

### 第 3 步：打开游戏日志

插件只读炉石写在本机的日志文件，所以要先让炉石把日志写出来。先完全退出炉石和战网客户端，再做下面两件事。

**3.1 日志开关。** 文件是 `~/Library/Preferences/Blizzard/Hearthstone/log.config`。如果这个文件已经存在（比如你用过别的插件），不要覆盖，手动确认里面有下面三段、并且 `Power` 一段的 `Verbose` 是 `True` 即可。文件不存在的话，用这条命令创建：

```bash
mkdir -p ~/Library/Preferences/Blizzard/Hearthstone && cat > ~/Library/Preferences/Blizzard/Hearthstone/log.config <<'EOF'
[Power]
LogLevel=1
FilePrinting=True
ConsolePrinting=False
ScreenPrinting=False
Verbose=True

[LoadingScreen]
LogLevel=1
FilePrinting=True
ConsolePrinting=False
ScreenPrinting=False
Verbose=False

[Gameplay]
LogLevel=1
FilePrinting=True
ConsolePrinting=False
ScreenPrinting=False
Verbose=False
EOF
```

**3.2 取消日志大小上限。** 不做这一步，日志写到一定大小就停，一局打到一半插件就没数据了。文件是 `/Applications/Hearthstone/client.config`，内容只有两行：

```bash
printf '[Log]\nFileSizeLimit.Int=-1\n' > /Applications/Hearthstone/client.config
```

如果炉石没有装在 `/Applications/Hearthstone`，把路径换成你的安装位置。

### 第 4 步：编译

浮层外壳，几秒：

```bash
bash bgpanel/shell/build.sh
```

胜率模拟程序，第一次要几分钟（没装 Rust 就跳过这条）：

```bash
bash simsidecar/build.sh
```

### 第 5 步：装上自动启动

不需要管理员权限，只运行这一次：

```bash
bash tools/install_autostart.sh
```

看到"已安装"就好了。现在打开炉石，进一局酒馆战棋，左侧排行栏的头像旁应该出现本数小旗。

第一次启动要下载卡牌数据和排行榜，排行榜要几分钟才下完，这期间对手分数显示不出来，属于正常。

## 校准位置

头像的位置是按别人的屏幕调的，你的屏幕分辨率不同时小旗会对不上头像。

- 在对局里按 **Control+Option+L** 进入校准模式，屏幕上会画出各个头像的感应框。
- 位置在 `~/Library/Application Support/bgpanel/layout.json` 里调整，每一项是占屏幕宽或高的比例（0 到 1 之间）。改完保存，几秒后浮层会自己按新位置重画，不用重启。

对不上又调不好的话，可以在 GitHub 上提一个 issue，附一张校准模式的截图（先把其他玩家的昵称遮住）。

## 日常使用

| 操作 | 方法 |
|---|---|
| 看某个对手的详细信息 | 鼠标悬停在排行栏的头像上 |
| 隐藏或显示整个浮层 | Control+Option+B |
| 校准模式 | Control+Option+L |
| 展开或收起阵容表 | 点屏幕右边的"阵容"标签，或按 Control+Option+C |

插件会随炉石自动启动和退出，不需要手动开关。

## 更新

不用管。每次打开炉石时，插件会先检查有没有新版本，有就自动更新再启动，更新后右上角会弹一条系统通知。

- 用一条命令装的：更新是重新下载一份编译好的程序，十几秒。
- 从源码装的：只改了界面时几秒就好；改了胜率模拟要重新编译，插件会晚几分钟出现。如果你自己改过仓库里的文件，自动更新会跳过，不会覆盖你的改动。
- 没有网络或更新失败时，会用现有版本照常启动。

## 出问题时

日志在 `~/Library/Logs/bgpanel/` 里：

- `launcher.log`：什么时候发现炉石启动、有没有更新、有没有启动插件。
- `panel.log`：插件自己的输出。

常见情况：

| 现象 | 多半是 |
|---|---|
| 开了炉石，对局里什么都没有 | 装完没有重启炉石；或者游戏日志没开对（见"从源码安装"第 3 步里的两个文件） |
| 一局打到一半浮层不动了 | 日志文件的大小上限没取消（"从源码安装"第 3.2 步） |
| 小旗和头像对不上 | 需要校准，见"校准位置" |
| 没有胜率条 | 从源码装的：没装 Rust 或没编译胜率程序，见第 4 步 |
| 没有对手分数 | 排行榜还没下完；或者还没和这个对手打过（对手的名字要到第一次交手时日志里才有） |

## 卸载

用一条命令装的，再粘贴一行：

```bash
curl -fsSL https://raw.githubusercontent.com/Perfectionist1221/tavern-ledger/main/install.sh | bash -s -- --uninstall
```

从源码装的，先停止自动启动，再删掉仓库文件夹：

```bash
bash tools/install_autostart.sh --uninstall
```

对局存档和日志在 `~/Library/Application Support/bgpanel` 和 `~/Library/Logs/bgpanel`，不需要的话手动删掉。两个游戏日志配置文件可以留着，不影响游戏。

## 它做什么，不做什么

- 只读炉石写在本机的日志文件，不读游戏内存，不向游戏发送任何操作。
- 不把对手的昵称或任何对局内容发给第三方。联网只有这几件事：下载卡牌数据和卡图、下载公开的英雄统计、整份下载暴雪公开的排行榜（昵称在本机匹配）、向本仓库查有没有新版本。
- 这是个人做的非官方工具，和暴雪没有关系。使用任何第三方工具都有被判定违规的可能，风险自己承担。

## 可选：一键拔线

仓库里另有一个拔线功能（短暂切断炉石的网络，用来跳过战斗动画），默认没有装。它需要管理员权限，而且比只读日志的功能更容易被判定为违规，装之前想清楚。

用一条命令装的插件，再粘贴两行。先装系统的命令行工具（会弹窗，点"安装"，等几分钟）：

```bash
xcode-select --install
```

再装拔线（会问电脑的开机密码），装完重启一次炉石：

```bash
sudo bash ~/Library/Application\ Support/TavernLedger/app/tools/install_unplug.sh
```

从源码装的，在仓库里运行 `sudo bash tools/install_unplug.sh`。脚本做了什么，见它文件开头的说明。
