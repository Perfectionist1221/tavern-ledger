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

亚服（日志里的登录区域是 KR、TW 或 AP）：服务器收到代发的复位后不回复位，上面的办法要等十几秒 Ping 不通才断。
所以亚服先在本机这头直接复位（见 reset_via_utun）：临时建一个虚拟网卡（utun，VPN 软件把包交给系统用的那种），
从它送进一个"戳"的包让系统回一个确认包、从中读出序号，再送进一个序号对得上的复位包，炉石当场收到"连接被重置"。
送进的包只在本机内部，不发往网络；虚拟网卡用完即删，不改任何系统设置。没成就退回上面的办法。美服不走这一步。

只用标准库，兼容系统自带的 Python 3.9。输出一行结果；退出码 0 成功，1 没有可切断的连接或没有断成，2 用法或权限，3 防火墙失败。
"""
import atexit
import ipaddress
import os
import re
import select
import signal
import socket
import stat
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
ASIA = ("KR", "TW", "AP")
REGION_RE = re.compile(r"\bRegion: ([A-Z]{2})\b")
TCPDUMP = "/usr/sbin/tcpdump"
IFCONFIG = "/sbin/ifconfig"
ROUTE = "/sbin/route"
UTUN_CONTROL = "com.apple.net.utun_control"
UTUN_ADDRS = ("169.254.199.1", "169.254.199.2")   # 虚拟网卡两端的地址（链路本地，只为让系统在它上面收 IPv4）
SYSPROTO_CONTROL = 2
UTUN_OPT_IFNAME = 2
IFACE_RE = re.compile(r"^\s*interface:\s*([a-z]+[0-9]+)\s*$", re.M)
ACK_RE = re.compile(rb"\back (\d+)")
STALE_STAMPS = (1, 1 + 2 ** 31)
REGION_LINES = 200       # 登录区域写在 Hearthstone.log 开头几十行里，只认这个范围里的第一处
UTUN_ROUNDS = 3          # 读序号、送复位、看断没断，最多这么多轮
UTUN_READ = 0.4          # 每轮等本机回包的最长秒数
UTUN_SETTLE = 0.15       # 每轮送进复位包后等连接消失的最长秒数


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


def _read_regular(path, limit):
    """读一个普通文件的开头 limit 字节。符号链接、命名管道等一律不读（root 运行，不能被它们卡住或引走）。"""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return None
        return os.read(fd, limit)
    except OSError:
        return None
    finally:
        os.close(fd)


def session_region(log_dir):
    """这次启动登录的区域（Hearthstone.log 开头写着 "Region: KR" 之类），读不到则 None。
    区域只决定亚服先试哪种办法；要动的始终是 locate() 核对过的那一条连接。"""
    data = _read_regular(log_dir / "Hearthstone.log", MAX_LOG_BYTES)
    if data is None:
        return None
    for line in data.decode("utf-8", "replace").splitlines()[:REGION_LINES]:
        m = REGION_RE.search(line)
        if m:
            return m.group(1)
    return None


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


def _packet(src, sport, dst, dport, seq, flags, stamp=None):
    """一个完整的、不带数据的 IPv4 TCP 包，IP 和 TCP 校验和都算好（虚拟网卡不替我们算）。

    stamp：带上这个 TCP 时间戳值。连接用了时间戳时，不带时间戳的普通包会被系统直接丢掉、不作回应；
    时间戳过期的包则按规矩丢掉并回一个确认包，正好用来读序号。"""
    opts = b"\x01\x01\x08\x0a" + struct.pack("!II", stamp & 0xFFFFFFFF, 0) if stamp is not None else b""
    s, d = socket.inet_aton(src), socket.inet_aton(dst)
    tcp = struct.pack("!HHIIBBHHH", sport, dport, seq & 0xFFFFFFFF, 0, (5 + len(opts) // 4) << 4, flags,
                      1024 if flags & 0x10 else 0, 0, 0) + opts
    tcp = tcp[:16] + struct.pack("!H", _checksum(s + d + struct.pack("!BBH", 0, socket.IPPROTO_TCP, len(tcp)) + tcp)) + tcp[18:]
    ip = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(tcp), 0, 0x4000, 64, socket.IPPROTO_TCP, 0, s, d)
    return ip[:10] + struct.pack("!H", _checksum(ip)) + ip[12:] + tcp


class _Lines:
    """按行读管道，带超时。"""

    def __init__(self, fd):
        self.fd, self.buf = fd, b""

    def next(self, deadline):
        while b"\n" not in self.buf:
            left = deadline - time.monotonic()
            if left <= 0 or not select.select([self.fd], [], [], left)[0]:
                return None
            chunk = os.read(self.fd, 4096)
            if not chunk:
                return None
            self.buf += chunk
        line, self.buf = self.buf.split(b"\n", 1)
        return line


def latest_ack(lines, deadline):
    """等到本机发出的下一个包，返回它的确认号；随后已经到了的包也读掉，取最新的一个。没等到则 None。"""
    ack = None
    while True:
        line = lines.next(deadline if ack is None else time.monotonic() + 0.02)
        if line is None:
            return ack
        m = ACK_RE.search(line)
        if m:
            ack = int(m.group(1))


class Utun:
    """一个临时的虚拟网卡：往里写的包，系统当作从网上收到的包处理。关掉套接字，网卡就没了。"""

    def __init__(self):
        self.sock = None

    def open(self):
        try:
            sock = socket.socket(socket.AF_SYSTEM, socket.SOCK_DGRAM, SYSPROTO_CONTROL)
            sock.connect(UTUN_CONTROL)
            name = sock.getsockopt(SYSPROTO_CONTROL, UTUN_OPT_IFNAME, 32).rstrip(b"\0").decode()
        except (OSError, AttributeError, UnicodeDecodeError):
            return False
        self.sock = sock
        if not re.fullmatch(r"utun[0-9]+", name):
            return False
        code, _, _ = run([IFCONFIG, name, "inet", UTUN_ADDRS[0], UTUN_ADDRS[1], "up"])
        return code == 0

    def send(self, pkt):
        try:
            return self.sock.send(struct.pack("!I", socket.AF_INET) + pkt) > 0
        except OSError:
            return False

    def close(self):
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None


def _still_listed(conn, pid):
    """这条连接还在不在；lsof 没跑成（超时等）则 None，不能当成已断开。"""
    code, out, _ = run([LSOF, "-nP", "-a", "-p", str(pid), "-iTCP", "-sTCP:ESTABLISHED", "-Fn"])
    if code not in (0, 1):     # 1 是"没有符合条件的连接"
        return None
    for line in out.splitlines():
        m = CONN_RE.match(line.strip())
        if m and (m.group(1), int(m.group(2)), m.group(3), int(m.group(4))) == conn:
            return True
    return False


def reset_via_utun(conn, pid):
    """亚服用：从虚拟网卡送进复位包，在本机这头直接关掉这条连接。断开了返回 True。

    只抓本机这条连接发出的包头（不抓内容）。系统收到复位包时，只有序号正好等于它最后发出的确认号才断开；
    本机发出的包里的确认号就是它。每轮：送进两个时间戳过期的"戳"包让系统回一个确认包，读出确认号，
    送进序号相同的复位包，稍等看连接还在不在。连接在读号和复位之间往前走了，这轮复位只会被当成可疑包、
    换来一个确认包，下一轮按新号再来；序号不对的复位不会断开任何连接。"""
    lip, lport, rip, rport = conn
    _, out, _ = run([ROUTE, "-n", "get", rip])
    m = IFACE_RE.search(out)
    if m is None:
        return False
    utun = Utun()
    proc = None
    try:
        if not utun.open():
            return False
        expr = "tcp and src host %s and src port %d and dst host %s and dst port %d" % (lip, lport, rip, rport)
        try:
            proc = subprocess.Popen([TCPDUMP, "-i", m.group(1), "-p", "-n", "-S", "-l", "-s", "96", expr],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={})
        except Exception:  # noqa: BLE001
            return False
        if _Lines(proc.stderr.fileno()).next(time.monotonic() + 2.0) is None:   # 等它打印 listening on
            return False
        lines = _Lines(proc.stdout.fileno())
        for _ in range(UTUN_ROUNDS):
            # 时间戳按 32 位环形比较，不知道连接当前的值，就送两个相隔半圈的：总有一个算"过期"
            for stamp in STALE_STAMPS:
                utun.send(_packet(rip, rport, lip, lport, struct.unpack("!I", os.urandom(4))[0], 0x10, stamp=stamp))
            ack = latest_ack(lines, time.monotonic() + UTUN_READ)
            if ack is None:
                continue
            utun.send(_packet(rip, rport, lip, lport, ack, 0x04))
            deadline = time.monotonic() + UTUN_SETTLE
            while time.monotonic() < deadline:
                if _still_listed(conn, pid) is False:
                    return True
                time.sleep(0.03)
        return False
    finally:
        if proc is not None:
            proc.kill()
            proc.wait()
        utun.close()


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
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(3))  # 让 finally 与 atexit 有机会撤规则、结束抓包
    signal.signal(signal.SIGHUP, lambda *_: sys.exit(3))
    log_dir = newest_log_dir()
    if log_dir is not None and session_region(log_dir) in ASIA:
        try:
            done = reset_via_utun(conn, pid)
        except Exception:  # noqa: BLE001  出了意外就走原来的办法
            done = False
        if done:
            print("已拔线，等待重连")
            return 0
    fw = Firewall()
    atexit.register(fw.cleanup)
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
