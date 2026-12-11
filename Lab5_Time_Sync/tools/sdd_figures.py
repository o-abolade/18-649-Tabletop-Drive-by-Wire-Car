"""Generate the SVG figures for the final System Design Document.

    python Lab5_Time_Sync/tools/sdd_figures.py

Writes Doc/assets/sdd/*.svg: system architecture, software architecture,
zone state chart and the S1-S7 sequence diagrams. Plain SVG, no
dependencies, so the figures can be regenerated when the design changes.
"""
import pathlib
from html import escape

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "Doc" / "assets" / "sdd"

NAVY, INK, GREY, LIGHT = "#17365d", "#1d2733", "#6b7b8c", "#eef2f6"
BLUE, GREEN, ORANGE, RED, PURPLE = "#1f5fa8", "#2e7d32", "#c26a00", "#b3261e", "#6a3d9a"
FONT = 'font-family="Segoe UI, Calibri, Arial, sans-serif"'


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.parts = w, h, []

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=13, color=INK, anchor="start", weight="normal", italic=False):
        lines = s if isinstance(s, list) else [s]
        style = ' font-style="italic"' if italic else ""
        for i, line in enumerate(lines):
            self.add(f'<text x="{x}" y="{y + i * size * 1.25:.1f}" font-size="{size}" fill="{color}" '
                     f'text-anchor="{anchor}" font-weight="{weight}"{style}>{escape(line)}</text>')

    def box(self, x, y, w, h, fill="#fff", stroke=NAVY, rx=6, sw=1.4, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def line(self, x1, y1, x2, y2, color=INK, sw=1.4, dash=None, arrow=False, arrow_start=False):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        m = f' marker-end="url(#a{color[1:]})"' if arrow else ""
        ms = f' marker-start="url(#s{color[1:]})"' if arrow_start else ""
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
                 f'stroke-width="{sw}"{d}{m}{ms}/>')

    def path(self, d, color=INK, sw=1.4, arrow=True, dash=None):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        m = f' marker-end="url(#a{color[1:]})"' if arrow else ""
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}"{da}{m}/>')

    def save(self, name):
        marks = ""
        for c in (INK, NAVY, GREY, BLUE, GREEN, ORANGE, RED, PURPLE):
            marks += (f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
                      f'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
                      f'<marker id="s{c[1:]}" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="7" '
                      f'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
               f'width="{self.w}" height="{self.h}" {FONT}><defs>{marks}</defs>'
               f'<rect width="100%" height="100%" fill="#fff"/>{"".join(self.parts)}</svg>')
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / name).write_text(svg, encoding="utf-8")
        print("wrote", OUT / name)


# ---------------------------------------------------------------- architecture
def architecture():
    s = Svg(1000, 520)
    # Off-vehicle
    s.box(20, 20, 250, 78, fill=LIGHT)
    s.text(145, 44, "Laptop", 14, NAVY, "middle", "bold")
    s.text(145, 64, ["Logitech wheel + pedals (USB)", "proxy_gui.py, 20 ms updates"], 12, INK, "middle")
    s.box(730, 20, 250, 78, fill=LIGHT, dash="5 3")
    s.text(855, 44, "Cloud node (extra credit)", 14, NAVY, "middle", "bold")
    s.text(855, 64, ["Azure VM: Redis + FastAPI GUI", "HTTPS; Redis loopback only"], 12, INK, "middle")

    # Nodes
    nodes = [
        (40, "N1 Cockpit", "Raspberry Pi 4, Linux", ["cockpit.c (SCHED_FIFO 80)", "wheel/pedal mapping",
                                                     "CTRL, BLINK, HB_N1", "Raft node, time sync (PPS)",
                                                     "never relays; LEDs DEG_A/B, ERR"]),
        (370, "N2 Steering (front)", "Nucleo-F401RE, Zephyr", ["servo 1000-2000 µs", "FL / FR blinkers",
                                                              "FORCE (dummy), HB_N2", "Raft node, relay if routed",
                                                              "B1 button, IWDG, LEDs DEG_A/B, ERR"]),
        (700, "N3 Drivetrain (rear)", "Nucleo-F401RE, Zephyr", ["L298N: 2 motors, PWM + DIR", "2 encoders, PID 10 ms",
                                                               "RL / RR blinkers, HB_N3", "Raft node, relay if routed",
                                                               "B1 button, IWDG, LEDs DEG_A/B, ERR"]),
    ]
    for x, title, sub, items in nodes:
        s.box(x, 140, 260, 170)
        s.text(x + 130, 162, title, 15, NAVY, "middle", "bold")
        s.text(x + 130, 180, sub, 12, GREY, "middle")
        s.text(x + 14, 202, ["• " + i for i in items], 12)
        # two CAN modules
        for k, (lab, col) in enumerate((("CAN A module", BLUE), ("CAN B module", PURPLE))):
            mx = x + 10 + k * 125
            s.box(mx, 322, 115, 40, fill="#fff", stroke=col, rx=4)
            s.text(mx + 57, 338, lab, 11, col, "middle", "bold")
            s.text(mx + 57, 354, "MCP2515 + HVD230", 10, GREY, "middle")

    s.path("M 145 98 L 145 138", BLUE)
    s.text(152, 122, "UDP :8000 (Ethernet)", 11, BLUE)
    s.path("M 300 158 C 600 120, 700 90, 728 70", GREY, dash="5 3")
    s.text(470, 118, "uplink: SSH tunnel, committed Raft log (non-real-time)", 11, GREY)

    # Buses
    for k, (name, y, col) in enumerate((("CAN A  500 kbit/s", 420, BLUE), ("CAN B  500 kbit/s", 470, PURPLE))):
        s.line(40, y, 960, y, col, 4)
        s.box(14, y - 10, 26, 20, fill="#fff", stroke=col, rx=2)
        s.text(27, y + 4, "120", 9, col, "middle")
        s.box(960, y - 10, 26, 20, fill="#fff", stroke=col, rx=2)
        s.text(973, y + 4, "120", 9, col, "middle")
        s.text(500, y - 7, name, 12, col, "middle", "bold")
        for x in (40, 370, 700):
            mx = x + 10 + k * 125 + 57
            s.line(mx, 362, mx, y, col, 1.6)
            s.box(mx - 7, y - 32, 14, 10, fill="#fff", stroke=col, rx=1)
    s.text(500, 508, "Linear bus N1 - N2 - N3 per bus; 120 Ω from the P1 pad of the N1 and N3 modules; "
           "a CANH/CANL jumper pair per tap for fault injection", 11, GREY, "middle")
    s.save("architecture.svg")


# ------------------------------------------------------------ software layers
def software():
    s = Svg(1000, 470)
    cols = [(150, "N1 Cockpit (Linux, C)"), (430, "N2 Steering (Zephyr)"), (710, "N3 Drivetrain (Zephyr)")]
    s.text(20, 52, "Application", 13, NAVY, weight="bold")
    s.text(20, 132, "Zone logic", 13, NAVY, weight="bold")
    s.text(20, 205, "Lab 5 core", 13, NAVY, weight="bold")
    s.text(20, 222, "(plain C,", 11, GREY)
    s.text(20, 236, "identical)", 11, GREY)
    s.text(20, 278, "Platform glue", 13, NAVY, weight="bold")
    s.text(20, 345, "CAN link", 13, NAVY, weight="bold")
    s.text(20, 418, "Drivers", 13, NAVY, weight="bold")
    app = [
        ["UDP RX + mapping, turn-signal", "latch + self-cancel (±400),", "HZ lamp thread, uplink thread"],
        ["STEER (prio 2): CTRL → servo", "BLINK_F (3), TEST_BTN (4),", "FORCE_TX (8)"],
        ["DRIVE (2): brake/throttle → PWM", "PID (5) 10 ms, BLINK_R (3),", "TEST_BTN (4)"],
    ]
    zone = [
        ["state logic: all zones heard +", "UDP fresh ≤100 ms; HB_N1 20 ms"],
        ["zone_core: HB_TX (7), HB_MON (6)", "ERROR / NORMAL / LOCAL_FAIL, LEDs, IWDG"],
        ["zone_core: HB_TX (7), HB_MON (6)", "ERROR / NORMAL / LOCAL_FAIL, LEDs, IWDG"],
    ]
    glue = [["pi_sync: SO_TIMESTAMPNS,", "PPS thread FIFO 85, CPU 2"],
            ["raft_node: RAFT thread (4),", "gsync: INT-edge timestamps, PPS"],
            ["raft_node: RAFT thread (4),", "gsync: INT-edge timestamps, PPS"]]
    link = [["SocketCAN can0/can1 (by CS),", "send both, dedup (ID, seq), CRC-8"],
            ["can_link: CAN_TX (0) per bus,", "dedup, CRC-8; relay.c RELAY (1)"],
            ["can_link: CAN_TX (0) per bus,", "dedup, CRC-8; relay.c RELAY (1)"]]
    drv = [["mcp251x kernel driver, SPI0", "CE0 = A (INT GPIO25), CE1 = B"],
           ["Zephyr MCP2515 driver, SPI1", "RX thread K_PRIO_COOP(2)"],
           ["Zephyr MCP2515 driver, SPI1", "RX thread K_PRIO_COOP(2)"]]
    for i, (x, title) in enumerate(cols):
        s.text(x + 130, 20, title, 14, NAVY, "middle", "bold")
        s.box(x, 30, 260, 64, fill="#fff", stroke=BLUE)
        s.text(x + 10, 50, app[i], 12)
        s.box(x, 106, 260, 52, fill="#fff", stroke=RED)
        s.text(x + 10, 127, zone[i], 12)
        s.box(x, 254, 260, 48, fill="#fff", stroke=GREY)
        s.text(x + 10, 274, glue[i], 12)
        s.box(x, 322, 260, 48, fill="#fff", stroke=GREY)
        s.text(x + 10, 342, link[i], 12)
        s.box(x, 394, 260, 48, fill=LIGHT, stroke=GREY)
        s.text(x + 10, 414, drv[i], 12)
    # shared core band
    s.box(150, 170, 820, 74, fill="#f4f0fa", stroke=PURPLE, sw=1.8)
    mods = [("raft", "roles, terms, votes,", "replication, commit"),
            ("raft_log", "256-entry ring +", "snapshot"),
            ("netstate", "graph, getNetwork(),", "routing, client"),
            ("gtime", "offset + drift,", "global_gettime()"),
            ("refsync", "REF send/receive", "pairing"),
            ("can_proto", "catalog, seq,", "CRC-8 / CRC-4")]
    for k, (n, a, b) in enumerate(mods):
        x = 160 + k * 135
        s.text(x, 190, n, 13, PURPLE, weight="bold")
        s.text(x, 207, [a, b], 11)
    s.text(560, 462, "Numbers in parentheses are Zephyr thread priorities (lower = higher). "
           "The same core also runs in tests/ (38 host tests).", 11, GREY, "middle")
    s.save("software.svg")


# ----------------------------------------------------------------- state chart
def states():
    s = Svg(1000, 480)
    # power-up
    s.add(f'<circle cx="40" cy="95" r="9" fill="{INK}"/>')
    s.line(49, 95, 98, 95, INK, arrow=True)
    s.text(30, 125, "power on", 11, GREY)

    def st(x, y, w, h, name, col, lines):
        s.box(x, y, w, h, fill="#fff", stroke=col, rx=14, sw=2)
        s.text(x + w / 2, y + 22, name, 15, col, "middle", "bold")
        s.line(x, y + 31, x + w, y + 31, col, 1)
        s.text(x + 10, y + 50, lines, 11.5)

    st(100, 40, 280, 120, "ERROR (0)", RED,
       ["motor off, dynamic brake", "hazards 2 Hz (4 Hz in failure mode)", "N2 keeps tracking CTRL steering",
        "HB still sent; ERR LED on"])
    st(620, 40, 280, 120, "NORMAL (1)", GREEN,
       ["follow CTRL: PWM / brake / servo", "turn signals on global time",
        "HB every 20 ms; ERR LED off", "bus loss only lights DEG_x"])
    st(360, 260, 280, 120, "LOCAL_FAIL (2)", ORANGE,
       ["entered within 10 ms (meas. 20 µs)", "brake + hazards; N2 holds its angle",
        "HB stopped on both buses", "FAULT 0x020 sent (reason 1)"])
    # ERROR -> NORMAL
    s.path("M 380 70 L 618 70", GREEN)
    s.text(500, 50, "every zone heard on ≥1 bus AND", 11.5, GREEN, "middle")
    s.text(500, 64, "valid CTRL ≤100 ms old (Pi: UDP fresh)", 11.5, GREEN, "middle")
    # NORMAL -> ERROR
    s.path("M 618 130 L 382 130", RED)
    s.text(500, 182, "a zone silent on both buses 60 ms, FAULT received,", 11.5, RED, "middle")
    s.text(500, 196, "CTRL stale >100 ms or out of range, or isolated", 11.5, RED, "middle")
    # -> LOCAL_FAIL
    s.path("M 700 160 C 700 240, 680 300, 642 315", ORANGE)
    s.path("M 200 160 C 200 230, 280 300, 358 300", ORANGE)
    s.text(710, 215, "test button,", 11.5, ORANGE)
    s.text(710, 229, "first edge", 11.5, ORANGE)
    s.text(240, 205, "test button,", 11.5, ORANGE)
    s.text(240, 219, "first edge", 11.5, ORANGE)
    # restore
    s.path("M 360 350 C 230 350, 160 260, 165 162", INK, dash="5 3")
    s.text(40, 300, ["double press ≤500 ms:", "state re-evaluated at once", "(NORMAL if conditions hold)"], 11, INK)
    # orthogonal regions
    s.box(690, 300, 295, 168, fill=LIGHT, stroke=GREY, rx=8, dash="4 3")
    s.text(700, 320, "Concurrent regions (do not change the state)", 12, NAVY, weight="bold")
    s.text(700, 340, ["Per bus: OK → DEGRADED after 60 ms with no",
                      "other zone heard; back on first frame (DEG_x)",
                      "Raft role: FOLLOWER ↔ CANDIDATE → LEADER",
                      "(leader = time master, sends REF every 20 ms)",
                      "Failure mode: COCKPIT_ERROR committed",
                      "→ hazards 4 Hz until COCKPIT_OK"], 11.2)
    s.save("state_chart.svg")


# ----------------------------------------------------------- sequence diagrams
def seq(name, lifelines, steps, note=None, w=1000):
    """steps: (kind, a, b, text, color[, side_note]).
    kind 'msg' a->b arrow; 'self' action on a; 'span' note across a..b; 'ret' dashed a->b."""
    row = 27
    top = 58
    h = top + 16 + row * len(steps) + (24 if note else 6)
    s = Svg(w, h)
    n = len(lifelines)
    left, right = 90, w - 230
    xs = [left + i * (right - left) / (n - 1) for i in range(n)]
    for x, lab in zip(xs, lifelines):
        s.box(x - 78, 8, 156, 34, fill=LIGHT, stroke=NAVY, rx=5)
        s.text(x, 30, lab, 12.5, NAVY, "middle", "bold")
        s.line(x, 42, x, h - (24 if note else 6), GREY, 1, dash="4 3")
    y = top
    for st in steps:
        kind, a, b, txt, col = st[:5]
        side = st[5] if len(st) > 5 else None
        xa, xb = xs[a], xs[b]
        if kind in ("msg", "ret"):
            s.line(xa, y + 8, xb + (-3 if xb > xa else 3), y + 8, col, 1.6,
                   dash="6 3" if kind == "ret" else None, arrow=True)
            s.text((xa + xb) / 2, y + 3, txt, 11.5, col, "middle")
        elif kind == "self":
            tw = 7.0 * len(txt) + 16
            x0 = min(max(xa - tw / 2, 6), right + 40 - tw)
            s.box(x0, y - 6, tw, 22, fill="#fff", stroke=col, rx=4, sw=1.1)
            s.text(x0 + tw / 2, y + 9, txt, 11.5, col, "middle")
        elif kind == "span":
            x0, x1 = min(xa, xb) - 70, max(xa, xb) + 70
            s.box(x0, y - 6, x1 - x0, 22, fill="#fff8e6", stroke=col, rx=4, sw=1.1)
            s.text((x0 + x1) / 2, y + 9, txt, 11.5, col, "middle")
        if side:
            s.text(right + 84, y + 9, side, 11, RED, weight="bold")
        y += row
    if note:
        s.text(12, h - 8, note, 11, GREY, italic=True)
    s.save(name)


def sequences():
    seq("s1_throttle.svg", ["Proxy (laptop)", "N1 Cockpit", "N3 Drivetrain", "L298N + encoders"], [
        ("msg", 0, 1, "UDP wheel state (every 20 ms)", BLUE),
        ("self", 1, 1, "pedal raw → throttle 0-100 %, CRC-8", INK),
        ("msg", 1, 2, "CTRL 0x010 on A and B (same seq)", BLUE, "t = 0 at UDP_RX"),
        ("self", 2, 2, "CAN_RX: first copy kept, duplicate dropped; CRC + range", INK),
        ("self", 2, 2, "DRIVE: duty = 55 % + 45 % × throttle (+ PID trim)", INK),
        ("msg", 2, 3, "PWM duty change", BLUE, "≤2 ms; meas. 626 µs"),
        ("ret", 3, 2, "encoder edges (both wheels)", GREY),
        ("self", 2, 2, "PID every 10 ms: Kp 0.15, Ki 0.04, trim ±40 %", INK),
    ], "Not NORMAL (or CTRL older than 100 ms): PWM off and dynamic brake.")
    seq("s2_brake.svg", ["Proxy (laptop)", "N1 Cockpit", "N3 Drivetrain", "L298N"], [
        ("msg", 0, 1, "UDP brake pedal", BLUE),
        ("self", 1, 1, "brake 0-100 % into CTRL b4", INK),
        ("msg", 1, 2, "CTRL 0x010 on A and B (lowest ID: wins arbitration)", BLUE, "t = 0 at UDP_RX"),
        ("self", 2, 2, "DRIVE: brake ≥5 % overrides throttle; PID reset", INK),
        ("msg", 2, 3, "PWM off, dynamic brake (DIR)", RED, "≤2 ms; meas. 940 µs"),
        ("span", 1, 2, "N3 off A and N1 off B: N2 relays CTRL from A to B (1 copy)", ORANGE, "relayed: 1.1 ms"),
    ], "ERROR and LOCAL_FAIL apply the same braking output.")
    seq("s3_steering.svg", ["Proxy (laptop)", "N1 Cockpit", "N2 Steering", "Servo"], [
        ("msg", 0, 1, "UDP wheel position", GREEN),
        ("self", 1, 1, "raw ±32768 → steer −1000…+1000 (monotonic)", INK),
        ("msg", 1, 2, "CTRL 0x010 on A and B", GREEN, "t = 0 at UDP_RX"),
        ("self", 2, 2, "STEER: pulse = 1500 + 0.5 × steer µs", INK),
        ("msg", 2, 3, "pulse at next 20 ms period", GREEN, "≤50 ms; RTA 13.1 ms"),
        ("ret", 2, 1, "FORCE 0x300 every 50 ms (dummy counter)", GREY),
    ], "N2 keeps tracking in system ERROR; it holds its angle when it is itself failed or isolated.")
    seq("s4_blinkers.svg", ["Proxy (laptop)", "N1 Cockpit", "N2 front (FL/FR)", "N3 rear (RL/RR)"], [
        ("msg", 0, 1, "UDP left/right button", ORANGE),
        ("self", 1, 1, "latch side; start = global now + 50 ms", INK),
        ("msg", 1, 2, "BLINK 0x200 (side, start)", ORANGE, "start ≤100 ms"),
        ("msg", 1, 3, "BLINK 0x200 (same frame, both buses)", ORANGE),
        ("span", 2, 3, "lamp on while ⌊(global − start) / 500 ms⌋ is even", INK, "FL−RL 0 µs, FR−RR 1 µs"),
        ("self", 1, 1, "wheel past ±400, then back: cancel", INK),
        ("msg", 1, 3, "BLINK off", ORANGE),
    ], "Not NORMAL: hazards at 2 Hz (4 Hz in failure mode), phase anchored to global time on every node.")
    seq("s5_self_test.svg", ["N3 test button", "N3 Drivetrain", "N2 Steering", "N1 Cockpit"], [
        ("msg", 0, 1, "B1 press (first edge, 50 ms debounce)", RED),
        ("self", 1, 1, "LOCAL_FAIL: brake, hazards, HB_N3 stops", RED, "≤10 ms; meas. 20 µs"),
        ("msg", 1, 2, "FAULT 0x020 (N3, reason 1)", RED),
        ("msg", 1, 3, "FAULT 0x020 (same frame)", RED),
        ("span", 2, 3, "ERROR: hazards; N2 keeps steering", RED, "≤100 ms; meas. 1.1 ms"),
        ("span", 2, 3, "backup: no HB_N3 on both buses for 60 ms → ERROR", GREY),
        ("msg", 0, 1, "double press within 500 ms", GREEN),
        ("msg", 1, 3, "HB_N3 resumes", GREEN),
        ("span", 2, 3, "all zones heard, CTRL fresh → NORMAL", GREEN, "≤500 ms; passed, not timed"),
    ])
    seq("s6_can_fault.svg", ["Jumpers", "N3 Drivetrain", "N2 Steering", "N1 Cockpit (leader)"], [
        ("msg", 0, 1, "pull N3's bus A jumpers", ORANGE),
        ("self", 1, 1, "no other zone on A for 60 ms → DEG_A on", ORANGE, "meas. 68.6 ms"),
        ("msg", 1, 3, "EVENT CANLINK_drivetrain_A_DOWN (via B)", PURPLE),
        ("msg", 3, 1, "APPEND (A and B); ACKs from N2, N3 → commit", PURPLE),
        ("span", 1, 3, "every node: getNetwork() → routing table (still NORMAL)", INK, "no switchover"),
        ("span", 1, 2, "if N1 is also off B: N2 relays N1's frames A → B", ORANGE),
        ("msg", 0, 1, "jumpers restored", GREEN),
        ("self", 1, 1, "first frame on A → DEG_A off; CANLINK_UP committed", GREEN, "≤100 ms; meas. 14.8 ms"),
    ], "Off both buses: the others enter ERROR in 68.4 ms and the isolated node in 53.6 ms (limit 100 ms).")
    seq("s7_cockpit_failover.svg", ["N1 Cockpit (leader)", "N2 Steering", "N3 Drivetrain", "Lamps FL / RL"], [
        ("self", 0, 0, "powered off: REF, HB_N1, CTRL stop", RED),
        ("span", 1, 2, "no REF for 60 ms + jitter: pre-vote, then vote", PURPLE),
        ("ret", 1, 2, "VOTE granted → N3 leader (term + 1), time master", PURPLE),
        ("span", 1, 2, "NODE_cockpit_DOWN, COCKPIT_ERROR committed", RED, "153 ms after takeover"),
        ("msg", 2, 3, "hazards 4 Hz on global time (both zones)", ORANGE, "FL−RL 0.74 µs"),
        ("self", 0, 0, "back on: follower, replays held entries", GREEN),
        ("span", 0, 2, "NODE_cockpit_UP, COCKPIT_OK committed → 2 Hz, NORMAL", GREEN),
    ], "All three logs stayed identical (same entry at the same index) in every hardware run.")


if __name__ == "__main__":
    architecture()
    software()
    states()
    sequences()
