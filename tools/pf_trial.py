#!/usr/bin/env python3
"""拔线试验：用系统自带防火墙（pf）只切断炉石连对局服务器的那一条连接。

这是一次性的试验脚本，用来确认这条路在本机通不通，不是正式功能。
只用标准库，兼容系统自带的 Python 3.9。

  python3 pf_trial.py --check     只检查能否认出那条连接，不需要管理员权限，不改任何设置
  sudo python3 pf_trial.py        倒计时后切断一次，并记录客户端是否自动重连

做的事情（都只针对"本机地址:端口 到 对局服务器地址:端口"这一条连接）：
  1. 从 GameNetLogger.log 读出本局对局服务器的地址和端口；
  2. 在炉石进程的连接里找到与之完全一致、且唯一的一条；
  3. 在 com.apple/bgpanel_trial 锚点下加两条只匹配这条连接的规则，清掉它的连接状态；
  4. 连接一消失（或到达最长等待时间）立刻撤掉规则，恢复防火墙原来的开关状态；
  5. 观察日志 25 秒，报告是否出现"重连"和"已连接"。
"""
import argparse
import atexit
import ipaddress
import os
import pwd
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

LOGS_ROOT = Path("/Applications/Hearthstone/Logs")
ANCHOR = "com.apple/bgpanel_trial"
LABEL = "bgpanel_trial"
PFCTL = "/sbin/pfctl"
LSOF = "/usr/sbin/lsof"
PGREP = "/usr/bin/pgrep"
ENDPOINT_RE = re.compile(r"GotoGameServe\(\) - address= ?(\d{1,3}(?:\.\d{1,3}){3}):(\d{1,5}),.*reconnecting=(True|False)")
CONN_RE = re.compile(r"^n(\d{1,3}(?:\.\d{1,3}){3}):(\d{1,5})->(\d{1,3}(?:\.\d{1,3}){3}):(\d{1,5})$")
TUN_NET = ipaddress.ip_network("198.18.0.0/15")

_report_lines = []
_t0 = None


def say(text=""):
    stamp = "" if _t0 is None else "[%+7.2f 秒] " % (time.monotonic() - _t0)
    line = stamp + text
    print(line, flush=True)
    _report_lines.append(time.strftime("%H:%M:%S ") + line)


def run(args, stdin=None, timeout=5):
    """运行系统命令，返回 (退出码, 标准输出, 标准错误)；永不抛异常。"""
    try:
        p = subprocess.run(args, input=stdin, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except Exception as exc:  # noqa: BLE001
        return -1, "", str(exc)


def newest_log_dir():
    try:
        dirs = [d for d in LOGS_ROOT.iterdir() if d.is_dir() and (d / "GameNetLogger.log").exists()]
    except OSError:
        return None
    return max(dirs, key=lambda d: d.stat().st_mtime) if dirs else None


def last_endpoint(netlog):
    """日志里最后一次进入对局服务器的 (地址, 端口)。没有则 None。"""
    found = None
    try:
        with open(netlog, "r", errors="replace") as fh:
            for line in fh:
                m = ENDPOINT_RE.search(line)
                if m:
                    found = (m.group(1), int(m.group(2)))
    except OSError:
        return None
    return found


def hearthstone_pid():
    code, out, _ = run([PGREP, "-x", "Hearthstone"])
    pids = [int(x) for x in out.split() if x.isdigit()]
    return pids[0] if code == 0 and len(pids) == 1 else None


def connections(pid):
    """炉石进程当前已建立的 IPv4 TCP 连接：[(本机地址, 本机端口, 远端地址, 远端端口)]。"""
    _, out, _ = run([LSOF, "-nP", "-a", "-p", str(pid), "-iTCP", "-sTCP:ESTABLISHED", "-Fn"])
    result = []
    for line in out.splitlines():
        m = CONN_RE.match(line.strip())
        if m:
            result.append((m.group(1), int(m.group(2)), m.group(3), int(m.group(4))))
    return result


def locate():
    """找出要切断的那条连接。返回 (连接, 日志目录) 或 (None, 原因)。"""
    log_dir = newest_log_dir()
    if log_dir is None:
        return None, "没有找到炉石的日志目录"
    endpoint = last_endpoint(log_dir / "GameNetLogger.log")
    if endpoint is None:
        return None, "日志里还没有对局服务器的地址（要先进入一局对局）"
    pid = hearthstone_pid()
    if pid is None:
        return None, "没有找到正在运行的炉石（或找到了不止一个）"
    conns = connections(pid)
    matches = [c for c in conns if (c[2], c[3]) == endpoint]
    if len(matches) != 1:
        return None, "炉石当前有 %d 条连接，其中与对局服务器 %s:%d 一致的有 %d 条（必须恰好 1 条；对局可能已结束）" % (
            len(conns), endpoint[0], endpoint[1], len(matches))
    conn = matches[0]
    try:
        local = ipaddress.ip_address(conn[0])
        ipaddress.ip_address(conn[2])
    except ValueError:
        return None, "连接地址格式不对"
    if local in TUN_NET:
        return None, "本机地址 %s 属于代理软件的虚拟网段，说明代理的 TUN 模式开着，防火墙规则对它不生效，不执行" % conn[0]
    return conn, log_dir


def rules_for(conn):
    lip, lport, rip, rport = conn
    return (
        'block return-rst out quick inet proto tcp from %s port = %d to %s port = %d flags A/A label "%s"\n'
        'block return-rst in quick inet proto tcp from %s port = %d to %s port = %d label "%s"\n'
        % (lip, lport, rip, rport, LABEL, rip, rport, lip, lport, LABEL)
    )


class Firewall:
    """加规则与撤规则。cleanup 可重复调用，任何退出路径都会执行。"""

    def __init__(self):
        self.token = None
        self.loaded = False

    def engage(self, conn):
        code, out, err = run([PFCTL, "-E"])
        m = re.search(r"Token\s*:\s*(\d+)", out + err)
        if not m:
            say("无法启用防火墙：" + (err.strip() or out.strip()))
            return False
        self.token = m.group(1)
        self.loaded = True  # 即使下面加载失败也要尝试清空
        code, _, err = run([PFCTL, "-a", ANCHOR, "-f", "-"], stdin=rules_for(conn))
        if code != 0:
            say("规则加载失败：" + err.strip())
            return False
        _, out, _ = run([PFCTL, "-a", ANCHOR, "-s", "rules"])
        if LABEL not in out:
            say("规则没有生效（锚点里看不到）")
            return False
        return True

    def kill_state(self, conn):
        run([PFCTL, "-k", conn[0], "-k", conn[2]])

    def hits(self):
        """两条规则各自命中的包数，如 [3, 0]；读不到则为空列表。"""
        _, out, _ = run([PFCTL, "-a", ANCHOR, "-s", "labels"])
        counts = []
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 3 and parts[0] == LABEL and parts[2].isdigit():
                counts.append(int(parts[2]))
        return counts

    def cleanup(self):
        if self.loaded:
            run([PFCTL, "-a", ANCHOR, "-F", "rules"])
            self.loaded = False
        if self.token is not None:
            run([PFCTL, "-X", self.token])
            self.token = None


def watch_log(path, offset, seconds, pid, endpoint):
    """观察 GameNetLogger.log 的新增内容，返回 (是否看到断开, 是否看到重连, 是否看到已连接)。"""
    saw = {"disconnect": False, "reconnect": False, "connected": False, "socket": False}
    deadline = time.monotonic() + seconds
    buf = ""
    while time.monotonic() < deadline:
        try:
            with open(path, "r", errors="replace") as fh:
                fh.seek(offset)
                chunk = fh.read()
                offset = fh.tell()
        except OSError:
            chunk = ""
        buf += chunk
        while "\n" in buf:
            line, buf = buf.split("\n", 1)
            if "DisconnectFromGameServer" in line or "OnGameServerDisconnectEvent" in line:
                saw["disconnect"] = True
                say("日志：" + line.split(" ", 2)[-1][:150])
            elif "GotoGameServe() - address" in line:
                if "reconnecting=True" in line:
                    saw["reconnect"] = True
                say("日志：" + re.sub(r"client=\d+, spectateKey=\S+ ", "", line.split(" ", 2)[-1])[:150])
            elif "Connected to game server with error code" in line:
                saw["connected"] = True
                say("日志：" + line.split(" ", 2)[-1][:150])
        if not saw["socket"] and any((c[2], c[3]) == endpoint for c in connections(pid)):
            saw["socket"] = True
            say("炉石已重新建立到对局服务器的连接")
        if saw["connected"] and saw["socket"]:
            break
        time.sleep(0.2)
    return saw


def count_in_delta(path, offset, needle):
    try:
        with open(path, "rb") as fh:
            fh.seek(offset)
            return fh.read().count(needle)
    except OSError:
        return -1


def one_trial(args):
    global _t0
    _t0 = None
    conn, info = locate()
    if conn is None:
        say("不执行：" + info)
        return
    log_dir = info
    netlog = log_dir / "GameNetLogger.log"
    powerlog = log_dir / "Power.log"
    pid = hearthstone_pid()
    endpoint = (conn[2], conn[3])
    say("目标连接：本机 %s:%d 到对局服务器 %s:%d" % conn)
    for left in range(int(args.delay), 0, -1):
        print("  %d 秒后拔线，请切回游戏…" % left, flush=True)
        time.sleep(1)
    # 倒计时期间连接可能已经变了，重新确认一次
    again, _ = locate()
    if again != conn:
        say("不执行：倒计时期间连接发生了变化")
        return
    net_offset = netlog.stat().st_size
    power_offset = powerlog.stat().st_size if powerlog.exists() else 0

    fw = Firewall()
    atexit.register(fw.cleanup)
    _t0 = time.monotonic()
    gone_at = None
    try:
        if not fw.engage(conn):
            return
        say("规则已生效，清除连接状态")
        deadline = _t0 + args.max_wait
        rounds = 0
        while time.monotonic() < deadline:
            if rounds < 3:
                fw.kill_state(conn)
            rounds += 1
            if conn not in connections(pid):
                gone_at = time.monotonic() - _t0
                break
            time.sleep(0.05)
        hits = fw.hits()
    finally:
        fw.cleanup()
    say("规则已撤掉。规则命中包数（出站，入站）：%s" % (hits or "读不到"))
    if gone_at is None:
        say("原连接在 %.1f 秒内没有消失（之后是否延迟断开见下面的日志）" % args.max_wait)
    else:
        say("原连接在 %.2f 秒时消失" % gone_at)

    saw = watch_log(netlog, net_offset, args.observe, pid, endpoint)
    still_running = hearthstone_pid() == pid
    creates = count_in_delta(powerlog, power_offset, b"CREATE_GAME")
    say()
    say("—— 结果 ——")
    say("原连接被切断：%s" % ("是" if gone_at is not None or saw["disconnect"] else "否"))
    say("客户端发起重连：%s" % ("是" if saw["reconnect"] else "否"))
    say("重连成功：%s" % ("是" if saw["connected"] and saw["socket"] else "否"))
    say("炉石仍在运行：%s" % ("是" if still_running else "否"))
    say("重连后日志里新出现的开局记录条数：%s" % ("读不到" if creates < 0 else creates))
    say("请再告诉我你在游戏里看到了什么：有没有跳过战斗动画、有没有退回主菜单、有没有卡在“正在重新连接”。")


def save_report():
    user = os.environ.get("SUDO_USER") or pwd.getpwuid(os.getuid()).pw_name
    try:
        info = pwd.getpwnam(user)
        target = Path(info.pw_dir) / "Library/Application Support/bgpanel/pf-trial.log"
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "a") as fh:
            fh.write("\n===== %s =====\n" % time.strftime("%Y-%m-%d %H:%M:%S"))
            fh.write("\n".join(_report_lines) + "\n")
        os.chown(target, info.pw_uid, info.pw_gid)
        print("\n记录已保存到 " + str(target))
    except OSError as exc:
        print("\n记录保存失败：%s" % exc)


def main():
    ap = argparse.ArgumentParser(description="拔线试验（系统防火墙，只切对局服务器那一条连接）")
    ap.add_argument("--check", action="store_true", help="只检查能否认出连接，不改任何设置")
    ap.add_argument("--delay", type=float, default=10, help="拔线前的倒计时秒数（默认 10）")
    ap.add_argument("--max-wait", type=float, default=3.0, help="规则最长保留秒数（0.5 到 5，默认 3）")
    ap.add_argument("--observe", type=float, default=25, help="拔线后观察日志的秒数（默认 25）")
    args = ap.parse_args()
    args.max_wait = min(5.0, max(0.5, args.max_wait))

    if args.check:
        conn, info = locate()
        if conn is None:
            print("没有可切断的连接：" + info)
            return 1
        print("找到了：本机 %s:%d 到对局服务器 %s:%d" % conn)
        print("将要加的规则（现在没有加）：\n" + rules_for(conn))
        return 0

    if os.geteuid() != 0:
        print("需要管理员权限：请在命令前加 sudo 再运行。")
        return 2
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))  # 让 finally 与 atexit 有机会撤规则
    try:
        while True:
            one_trial(args)
            answer = input("\n按回车再试一次（会重新倒计时），输入 q 回车退出：").strip().lower()
            if answer == "q":
                break
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        # 保险：无论如何把锚点清空
        run([PFCTL, "-a", ANCHOR, "-F", "rules"])
        save_report()
    return 0


if __name__ == "__main__":
    sys.exit(main())
