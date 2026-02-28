#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════╗
║          🌧️  MATRIX RAIN + SYSTEM MONITOR  🌧️               ║
║                  바로 실행 가능한 터미널 아트                      ║
╚══════════════════════════════════════════════════════════════╝

실행 방법:
    python matrix_monitor.py

종료: Ctrl+C
"""

import os
import sys
import time
import random
import threading
import platform
import shutil
from datetime import datetime

# ─── 의존성 자동 설치 ────────────────────────────────────────────
def install_and_import(package, import_name=None):
    import importlib
    import_name = import_name or package
    try:
        return importlib.import_module(import_name)
    except ImportError:
        print(f"📦 {package} 설치 중...")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", package, "-q"])
        return importlib.import_module(import_name)

psutil = install_and_import("psutil")

# ─── ANSI 색상 코드 ──────────────────────────────────────────────
class Color:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"

    # Matrix 초록색 계열
    G_BRIGHT  = "\033[97;42m"   # 흰배경 (헤드)
    G_LIGHT   = "\033[92m"      # 밝은 초록
    G_MID     = "\033[32m"      # 중간 초록
    G_DARK    = "\033[2;32m"    # 어두운 초록

    # UI 색상
    CYAN      = "\033[96m"
    YELLOW    = "\033[93m"
    RED       = "\033[91m"
    MAGENTA   = "\033[95m"
    WHITE     = "\033[97m"
    BLUE      = "\033[94m"
    ORANGE    = "\033[38;5;208m"

    # 배경
    BG_BLACK  = "\033[40m"
    BG_DARK   = "\033[48;5;232m"

def hide_cursor(): print("\033[?25l", end="", flush=True)
def show_cursor(): print("\033[?25h", end="", flush=True)
def clear_screen(): print("\033[2J\033[H", end="", flush=True)
def goto(x, y): print(f"\033[{y};{x}H", end="", flush=True)
def save_pos(): print("\033[s", end="", flush=True)
def restore_pos(): print("\033[u", end="", flush=True)

# ─── Matrix 문자 세트 ────────────────────────────────────────────
MATRIX_CHARS = (
    "ｦｧｨｩｪｫｬｭｮｯｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ"
    "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "αβγδεζηθλμξπσφψω∑∏∫∞≈≠≤≥"
    "01"  # 이진수 강조
)

# ─── 빗방울 (Column) 클래스 ──────────────────────────────────────
class RainDrop:
    def __init__(self, col, height):
        self.col    = col
        self.height = height
        self.reset()

    def reset(self):
        self.length = random.randint(6, 25)
        self.speed  = random.uniform(0.04, 0.18)
        self.pos    = random.uniform(-self.length, 0)
        self.chars  = [random.choice(MATRIX_CHARS) for _ in range(self.length)]
        self.timer  = 0
        self.active = True

    def update(self, dt):
        self.timer += dt
        if self.timer >= self.speed:
            self.timer = 0
            self.pos  += 1
            # 맨 위 문자 가끔 변경 (글리치 효과)
            if random.random() < 0.15:
                idx = random.randint(0, self.length - 1)
                self.chars[idx] = random.choice(MATRIX_CHARS)
            if self.pos - self.length > self.height:
                self.active = False

    def render_lines(self):
        """(y, char, color_code) 리스트 반환"""
        result = []
        head = int(self.pos)
        for i in range(self.length):
            y = head - (self.length - 1 - i)
            if 0 <= y < self.height:
                c = self.chars[i]
                if i == self.length - 1:
                    color = Color.G_BRIGHT   # 헤드: 흰/밝음
                elif i >= self.length - 3:
                    color = Color.G_LIGHT    # 상단: 밝은 초록
                elif i >= self.length - 8:
                    color = Color.G_MID      # 중간
                else:
                    color = Color.G_DARK     # 꼬리: 어두움
                result.append((y, c, color))
        return result

# ─── 시스템 정보 수집 ────────────────────────────────────────────
class SystemInfo:
    def __init__(self):
        self.cpu     = 0.0
        self.mem     = 0.0
        self.mem_gb  = (0.0, 0.0)   # used, total
        self.disk    = 0.0
        self.net_up  = 0.0
        self.net_dn  = 0.0
        self.temps   = {}
        self._prev_net = psutil.net_io_counters()
        self._prev_t   = time.time()
        self.cpu_hist  = [0.0] * 30
        self.platform  = platform.system()
        self.hostname  = platform.node()
        self.python_v  = platform.python_version()
        self.cpu_name  = platform.processor() or "Unknown CPU"

    def update(self):
        self.cpu = psutil.cpu_percent(interval=None)
        self.cpu_hist.append(self.cpu)
        self.cpu_hist.pop(0)

        m = psutil.virtual_memory()
        self.mem    = m.percent
        self.mem_gb = (m.used / 1e9, m.total / 1e9)

        d = psutil.disk_usage('/')
        self.disk = d.percent

        cur_net = psutil.net_io_counters()
        now     = time.time()
        dt      = now - self._prev_t
        if dt > 0:
            self.net_up = (cur_net.bytes_sent - self._prev_net.bytes_sent) / dt / 1024
            self.net_dn = (cur_net.bytes_recv - self._prev_net.bytes_recv) / dt / 1024
        self._prev_net = cur_net
        self._prev_t   = now

        try:
            t = psutil.sensors_temperatures()
            if t:
                key = next(iter(t))
                self.temps = {key: t[key][0].current}
        except Exception:
            self.temps = {}

# ─── 진행 바 생성 ────────────────────────────────────────────────
def make_bar(pct, width=20):
    filled = int(width * pct / 100)
    bar    = "█" * filled + "░" * (width - filled)
    if pct >= 80:   color = Color.RED
    elif pct >= 50: color = Color.YELLOW
    else:           color = Color.G_LIGHT
    return f"{color}{bar}{Color.RESET}"

def make_spark(hist, width=28, height=4):
    """미니 스파크라인 (ASCII art)"""
    if not hist: return []
    mn, mx = 0, max(max(hist), 1)
    lines  = []
    for row in range(height, 0, -1):
        threshold = mn + (mx - mn) * row / height
        line = ""
        for v in hist[-width:]:
            if v >= threshold:
                line += f"{Color.G_LIGHT}▓{Color.RESET}"
            elif v >= threshold * 0.6:
                line += f"{Color.G_DARK}░{Color.RESET}"
            else:
                line += " "
        lines.append(line)
    return lines

# ─── 메인 렌더러 ─────────────────────────────────────────────────
class MatrixMonitor:
    def __init__(self):
        self.running  = True
        self.sysinfo  = SystemInfo()
        self.lock     = threading.Lock()
        sz            = shutil.get_terminal_size((120, 40))
        self.W        = sz.columns
        self.H        = sz.lines - 1
        self.drops    = []
        self._init_drops()
        # 배경 버퍼 (지우기용)
        self._screen  = [[' '] * self.W for _ in range(self.H)]

    def _init_drops(self):
        # 컬럼마다 1~2개의 빗방울
        for col in range(0, self.W, 2):
            num = random.randint(1, 2)
            for _ in range(num):
                d = RainDrop(col, self.H)
                # 시작 위치 분산
                d.pos = random.uniform(-d.length, self.H)
                self.drops.append(d)

    def _sys_update_loop(self):
        while self.running:
            self.sysinfo.update()
            time.sleep(1.0)

    def _draw_panel(self):
        """오른쪽 하단에 시스템 정보 패널 렌더링"""
        si   = self.sysinfo
        pw   = 38          # 패널 너비
        ph   = 18          # 패널 높이
        px   = self.W - pw - 1
        py   = self.H - ph - 1

        now  = datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
        spark = make_spark(si.cpu_hist, width=pw - 4, height=3)

        def P(row, text):
            goto(px, py + row)
            # 뒤 배경 지우고 쓰기
            print(f"{Color.BG_DARK}{text:<{pw}}{Color.RESET}", end="", flush=False)

        border_top = f"{Color.CYAN}╔{'═'*(pw-2)}╗{Color.RESET}"
        border_bot = f"{Color.CYAN}╚{'═'*(pw-2)}╝{Color.RESET}"
        sep        = f"{Color.CYAN}╠{'═'*(pw-2)}╣{Color.RESET}"

        def row(content):
            return f"{Color.CYAN}║{Color.RESET}{content}{Color.CYAN}║{Color.RESET}"

        goto(px, py);     print(border_top, end="", flush=False)

        goto(px, py+1)
        title = f" {Color.G_LIGHT}⬡  SYSTEM MONITOR{Color.RESET}"
        print(f"{Color.CYAN}║{Color.RESET}{title:<{pw + 9}}{Color.CYAN}║{Color.RESET}", end="", flush=False)

        goto(px, py+2)
        print(f"{Color.CYAN}║{Color.RESET} {Color.DIM}{now}{Color.RESET} {Color.CYAN}║{Color.RESET}", end="", flush=False)

        goto(px, py+3);   print(sep, end="", flush=False)

        # CPU
        goto(px, py+4)
        bar = make_bar(si.cpu, 16)
        line = f" {Color.YELLOW}CPU{Color.RESET}  {bar} {Color.WHITE}{si.cpu:5.1f}%{Color.RESET}"
        print(f"{Color.CYAN}║{Color.RESET}{line:<{pw+20}}{Color.CYAN}║{Color.RESET}", end="", flush=False)

        # 스파크라인
        for i, sl in enumerate(spark):
            goto(px, py + 5 + i)
            print(f"{Color.CYAN}║{Color.RESET} {sl} {Color.CYAN}║{Color.RESET}", end="", flush=False)

        goto(px, py+8);   print(sep, end="", flush=False)

        # MEM
        goto(px, py+9)
        bar = make_bar(si.mem, 16)
        line = f" {Color.BLUE}MEM{Color.RESET}  {bar} {Color.WHITE}{si.mem:5.1f}%{Color.RESET}"
        print(f"{Color.CYAN}║{Color.RESET}{line:<{pw+20}}{Color.CYAN}║{Color.RESET}", end="", flush=False)

        goto(px, py+10)
        used, total = si.mem_gb
        mem_detail = f"     {Color.DIM}{used:.1f} GB / {total:.1f} GB{Color.RESET}"
        print(f"{Color.CYAN}║{Color.RESET}{mem_detail:<{pw+10}}{Color.CYAN}║{Color.RESET}", end="", flush=False)

        goto(px, py+11);  print(sep, end="", flush=False)

        # DISK
        goto(px, py+12)
        bar = make_bar(si.disk, 16)
        line = f" {Color.MAGENTA}DSK{Color.RESET}  {bar} {Color.WHITE}{si.disk:5.1f}%{Color.RESET}"
        print(f"{Color.CYAN}║{Color.RESET}{line:<{pw+20}}{Color.CYAN}║{Color.RESET}", end="", flush=False)

        goto(px, py+13);  print(sep, end="", flush=False)

        # NET
        goto(px, py+14)
        net_line = f" {Color.ORANGE}NET{Color.RESET}  {Color.G_LIGHT}↑{Color.RESET}{si.net_up:6.1f} KB/s  {Color.CYAN}↓{Color.RESET}{si.net_dn:6.1f} KB/s"
        print(f"{Color.CYAN}║{Color.RESET}{net_line:<{pw+30}}{Color.CYAN}║{Color.RESET}", end="", flush=False)

        goto(px, py+15);  print(sep, end="", flush=False)

        # 플랫폼
        goto(px, py+16)
        py_line = f" {Color.DIM}Python {si.python_v}  {si.platform}{Color.RESET}"
        print(f"{Color.CYAN}║{Color.RESET}{py_line:<{pw+8}}{Color.CYAN}║{Color.RESET}", end="", flush=False)

        goto(px, py+17);  print(border_bot, end="", flush=False)

    def run(self):
        hide_cursor()
        clear_screen()

        # 시스템 정보 스레드
        t = threading.Thread(target=self._sys_update_loop, daemon=True)
        t.start()

        # 초기 화면 검정으로
        print(Color.BG_BLACK, end="")

        prev_time = time.time()
        frame     = 0

        try:
            while self.running:
                now = time.time()
                dt  = now - prev_time
                prev_time = now

                # 버퍼 초기화 (이전 프레임 지우기)
                new_screen = [[' '] * self.W for _ in range(self.H)]

                # 빗방울 업데이트 & 렌더 수집
                cells = {}  # (x,y) -> (char, color)
                dead  = []
                for d in self.drops:
                    d.update(dt)
                    if not d.active:
                        dead.append(d)
                    else:
                        for (y, ch, col) in d.render_lines():
                            if 0 <= d.col < self.W and 0 <= y < self.H:
                                cells[(d.col, y)] = (ch, col)

                # 죽은 빗방울 재생
                for d in dead:
                    d.reset()

                # 변경된 셀만 출력
                for (x, y), (ch, col) in cells.items():
                    if new_screen[y][x] != ch:
                        new_screen[y][x] = ch
                        goto(x + 1, y + 1)
                        print(f"{col}{ch}{Color.RESET}", end="", flush=False)

                # 이전 프레임에 있었지만 현재 없는 셀 지우기
                for y in range(self.H):
                    for x in range(0, self.W, 2):
                        if self._screen[y][x] != ' ' and new_screen[y][x] == ' ':
                            goto(x + 1, y + 1)
                            print(" ", end="", flush=False)

                self._screen = new_screen

                # 시스템 패널 (매 3프레임마다)
                if frame % 3 == 0:
                    self._draw_panel()

                # 상단 타이틀
                if frame % 10 == 0:
                    title = " ⬡  M A T R I X   R A I N   +   S Y S T E M   M O N I T O R  ⬡ "
                    cx    = max(0, (self.W - len(title)) // 2)
                    goto(cx, 1)
                    print(f"{Color.BOLD}{Color.G_LIGHT}{title}{Color.RESET}", end="", flush=False)
                    goto(1, 2)
                    sub = "[ Ctrl+C to exit ]"
                    cx2 = max(0, (self.W - len(sub)) // 2)
                    goto(cx2, 2)
                    print(f"{Color.DIM}{sub}{Color.RESET}", end="", flush=False)

                sys.stdout.flush()

                frame += 1
                # ~24 FPS 목표
                elapsed = time.time() - now
                sleep   = max(0, 0.042 - elapsed)
                time.sleep(sleep)

        except KeyboardInterrupt:
            pass
        finally:
            self.running = False
            show_cursor()
            clear_screen()
            goto(1, 1)
            print(f"\n{Color.G_LIGHT}👾  Matrix Monitor 종료됨. 안녕히 가세요!{Color.RESET}\n")


# ─── 진입점 ──────────────────────────────────────────────────────
if __name__ == "__main__":
    # Windows 콘솔 UTF-8 설정
    if platform.system() == "Windows":
        os.system("chcp 65001 > nul 2>&1")
        os.system("cls")

    print(f"""
{Color.G_LIGHT}
    ╔══════════════════════════════════════════════════╗
    ║     🌧️  MATRIX RAIN + SYSTEM MONITOR  🌧️          ║
    ║                                                  ║
    ║   • Matrix 스타일 빗방울 애니메이션               ║
    ║   • CPU / Memory / Disk / Network 실시간 모니터  ║
    ║   • CPU 히스토리 스파크라인 그래프                ║
    ║                                                  ║
    ║           종료: Ctrl+C                           ║
    ╚══════════════════════════════════════════════════╝
{Color.RESET}""")

    time.sleep(1.5)

    app = MatrixMonitor()
    app.run()
