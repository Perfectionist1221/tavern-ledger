#!/usr/bin/python3 -I
"""一键拔线：用系统自带防火墙（pf）切断炉石连对局服务器的那一条连接，随后立刻放开。

由 tools/install_unplug.sh 装到 /usr/local/libexec/bgpanel-unplug（归 root 所有），
并配一条只允许免密码运行这一个文件的授权规则。浮层外壳的快捷键调用它。

安全约束（这个文件会以管理员身份免密码运行）：
  - 不接受任何参数，不读环境变量，不读任何由调用者指定的路径；
  - 只针对"炉石进程里、与日志中对局服务器地址完全一致、且唯一"的那一条连接；
  - 为了让空闲的连接也能立刻断开，会给本机这条连接发一个只在本机内部走的空包（见 nudge），不向服务器发任何东西；
  - 规则最多保留 MAX_HOLD 秒，连接一断就撤；任何退出路径都会撤掉规则并恢复防火墙原来的开关状态。
所以即使被别的程序调用，最坏结果也只是炉石的对局连接断一次。

只用标准库，兼容系统自带的 Python 3.9。输出一行结果；退出码 0 成功，1 没有可切断的连接或没有断成，2 用法或权限，3 防火墙失败。
"""
import atexit
import ipaddress
import os
import re
import signal
import socket
import struct
import subprocess
import sys
import time
from pathlib import Path

LOGS_ROOT = Path("/Applications/Hearthstone/Logs")
ANCHOR = "com.apple/bgpanel_unplug"
LABEL = "bgpanel_unplug"
PFCTL = "/sbin/pfctl"
LSOF = "/usr/sbin/lsof"
PGREP = "/usr/bin/pgrep"
MAX_HOLD = 20.0         # 规则最长保留秒数（连接一断就撤，通常不到 1 秒）
MAX_LOG_BYTES = 1 << 20  # 只读日志末尾这么多字节
ENDPOINT_RE = re.compile(r"GotoGameServe\(\) - address= ?(\d{1,3}(?:\.\d{1,3}){3}):(\d{1,5}),")
CONN_RE = re.compile(r"^n(\d{1,3}(?:\.\d{1,3}){3}):(\d{1,5})->(\d{1,3}(?:\.\d{1,3}){3}):(\d{1,5})$")
TUN_NET = ipaddress.ip_network("198.18.0.0/15")


def run(args, stdin=None, timeout=5):
    """运行系统命令，返回 (退出码, 标准输出, 标准错误)；永不抛异常。"""
    try:
        p = subprocess.run(args, input=stdin, capture_output=True, text=True, timeout=timeout, env={})
        return p.returncode, p.stdout, p.stderr
    except Exception as exc:  # noqa: BLE001
        return -1, "", str(exc)


def newest_log_dir():
    try:
        dirs = [d for d in LOGS_ROOT.iterdir() if d.is_dir() and (d / "GameNetLogger.log").is_file()]
    except OSError:
        return None
    return max(dirs, key=lambda d: d.stat().st_mtime) if dirs else None


def last_endpoint(netlog):
    """日志里最后一次进入对局服务器的 (地址, 端口)。没有或不合法则 None。"""
    try:
        with open(netlog, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            fh.seek(max(0, fh.tell() - MAX_LOG_BYTES))
            text = fh.read().decode("utf-8", "replace")
    except OSError:
        return None
    found = None
    for m in ENDPOINT_RE.finditer(text):
        found = (m.group(1), int(m.group(2)))
    if found is None:
        return None
    try:
        addr = ipaddress.IPv4Address(found[0])
    except ValueError:
        return None
    if not 1 <= found[1] <= 65535 or not addr.is_global:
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
    """找出要切断的那条连接。返回 (连接, 炉石进程号) 或 (None, 原因)。"""
    log_dir = newest_log_dir()
    if log_dir is None:
        return None, "没有找到炉石的日志"
    endpoint = last_endpoint(log_dir / "GameNetLogger.log")
    if endpoint is None:
        return None, "还没有进入对局"
    pid = hearthstone_pid()
    if pid is None:
        return None, "炉石没有在运行"
    matches = [c for c in connections(pid) if (c[2], c[3]) == endpoint]
    if len(matches) != 1:
        return None, "没有找到对局连接（对局可能已结束）"
    conn = matches[0]
    try:
        local = ipaddress.IPv4Address(conn[0])
        ipaddress.IPv4Address(conn[2])
    except ValueError:
        return None, "连接地址格式不对"
    if local in TUN_NET:
        return None, "代理的 TUN 模式开着，防火墙规则对它不生效"
    return conn, pid


def rules_for(conn):
    lip, lport, rip, rport = conn
    return (
        'block return-rst out quick inet proto tcp from %s port = %d to %s port = %d flags A/A label "%s"\n'
        'block return-rst in quick on ! lo0 inet proto tcp from %s port = %d to %s port = %d label "%s"\n'
        % (lip, lport, rip, rport, LABEL, rip, rport, lip, lport, LABEL)
    )


def _checksum(data):
    if len(data) % 2:
        data += b"\0"
    total = sum(struct.unpack("!%dH" % (len(data) // 2), data))
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return ~total & 0xFFFF


def nudge(conn):
    """让这条空闲的连接自己发一个包，好让规则有东西可拦。

    规则只在连接上有数据经过时才起作用，而战斗动画期间客户端和服务器好几秒都不说话。这里以对局服务器
    的名义给本机这条连接发一个序号对不上的空包（只在本机内部走回环，不出网卡，也到不了服务器）。系统
    收到后会按 TCP 的规矩回一个确认包，这个确认包往外走时被上面的规则拦下并回以复位，连接当场断开。
    发不出去也不要紧：规则还挂着，等连接自己有数据时照样会断。成功发出返回 True。"""
    lip, lport, rip, rport = conn
    try:
        src, dst = socket.inet_aton(rip), socket.inet_aton(lip)
        seq = struct.unpack("!I", os.urandom(4))[0]
        tcp = struct.pack("!HHIIBBHHH", rport, lport, seq, 0, 5 << 4, 0x10, 1024, 0, 0)   # 只带 ACK 标志
        pseudo = src + dst + struct.pack("!BBH", 0, socket.IPPROTO_TCP, len(tcp))
        tcp = tcp[:16] + struct.pack("!H", _checksum(pseudo + tcp)) + tcp[18:]
        # macOS 的原始套接字要求 IP 头里的总长度和分片偏移用本机字节序，校验和由系统填。
        ip = (struct.pack("!BB", 0x45, 0) + struct.pack("=H", 20 + len(tcp)) + struct.pack("!H", 0)
              + struct.pack("=H", 0) + struct.pack("!BBH", 64, socket.IPPROTO_TCP, 0) + src + dst)
        sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_RAW)
        try:
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_HDRINCL, 1)
            sock.sendto(ip + tcp, (lip, 0))
        finally:
            sock.close()
        return True
    except Exception:  # noqa: BLE001
        return False


class Firewall:
    """加规则与撤规则。cleanup 可重复调用，任何退出路径都会执行。"""

    def __init__(self):
        self.token = None
        self.loaded = False

    def engage(self, conn):
        _, out, err = run([PFCTL, "-E"])
        m = re.search(r"Token\s*:\s*(\d+)", out + err)
        if not m:
            return False
        self.token = m.group(1)
        self.loaded = True  # 即使下面加载失败也要尝试清空
        code, _, _ = run([PFCTL, "-a", ANCHOR, "-f", "-"], stdin=rules_for(conn))
        if code != 0:
            return False
        _, out, _ = run([PFCTL, "-a", ANCHOR, "-s", "rules"])
        return LABEL in out

    def hits(self):
        """两条规则命中的包数之和；读不到则为 None。规则只在这条连接有数据往来时才起作用：
        战斗动画期间客户端和服务器可能好几秒都不说话，这时规则挂着也断不了。"""
        _, out, _ = run([PFCTL, "-a", ANCHOR, "-s", "labels"])
        total, seen = 0, False
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 3 and parts[0] == LABEL and parts[2].isdigit():
                total += int(parts[2])
                seen = True
        return total if seen else None

    def kill_state(self, conn):
        run([PFCTL, "-k", conn[0], "-k", conn[2]])

    def cleanup(self):
        if self.loaded:
            run([PFCTL, "-a", ANCHOR, "-F", "rules"])
            self.loaded = False
        if self.token is not None:
            run([PFCTL, "-X", self.token])
            self.token = None


def main(argv):
    if len(argv) > 1:
        print("不接受参数")
        return 2
    if os.geteuid() != 0:
        print("需要管理员权限（请先运行安装脚本）")
        return 2
    conn, info = locate()
    if conn is None:
        print(info)
        return 1
    pid = info
    fw = Firewall()
    atexit.register(fw.cleanup)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(3))  # 让 finally 与 atexit 有机会撤规则
    signal.signal(signal.SIGHUP, lambda *_: sys.exit(3))
    start = time.monotonic()
    gone = False
    hits = None
    nudged = 0
    try:
        if not fw.engage(conn):
            print("防火墙规则没有生效")
            return 3
        rounds = 0
        while time.monotonic() - start < MAX_HOLD:
            if rounds < 3:
                fw.kill_state(conn)
            if rounds in (0, 6, 20, 60):   # 立刻戳一下；没断就在约 0.3、1、3 秒时再戳
                nudged += nudge(conn)
            rounds += 1
            if conn not in connections(pid):
                gone = True
                break
            time.sleep(0.05)
        hits = fw.hits()
    finally:
        fw.cleanup()
    if gone:
        print("已拔线，等待重连")
        return 0
    # 规则挂满了时间，连接还在：这段时间里它没有数据往来（或规则没有拦到），没有断成。
    print("没有断开：%d 秒内这条连接%s%s" % (MAX_HOLD, "没有数据往来" if not hits else "还在（拦到 %d 个包）" % hits,
                                       "" if nudged else "，也没能主动触发"))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
