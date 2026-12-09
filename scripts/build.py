#!/usr/bin/env python3
"""Builds hero/about/stack/id-dashboard/tracker/connect SVGs + README.md from progress/progress.json.
Pure stdlib. Run: python scripts/build.py   (TODAY=2026-12-10 python scripts/build.py to preview a date)"""
import base64, datetime as dt, hashlib, json, math, os, textwrap
from pathlib import Path
from xml.dom import minidom

ROOT = Path(__file__).resolve().parent.parent
FD = ROOT / "scripts" / "fonts"
ICON = json.load(open(ROOT / "scripts" / "icons.json"))
DATA = json.load(open(ROOT / "progress" / "progress.json"))
U = DATA["user"]
START = dt.date.fromisoformat(DATA["start"]); END = dt.date.fromisoformat(DATA["end"])
TOTAL = (END - START).days + 1
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
TODAY = dt.date.fromisoformat(os.environ["TODAY"]) if os.environ.get("TODAY") else dt.datetime.now(IST).date()
APPS_START = dt.date.fromisoformat(DATA["apps_start"])
SPR = [(x["n"], dt.date.fromisoformat(x["start"]), x["days"]) for x in DATA["sprints"]]
SPRINT_END = dt.date.fromisoformat(DATA["sprint_end"]); TPD = DATA.get("tasks_per_day", 7)
def sprint_of(d):
    for n, s0, k in SPR:
        if s0 <= d < s0 + dt.timedelta(days=k): return n
    return None
DSA_BY = {}
for e in DATA["dsa_solved"]: DSA_BY[e["date"]] = DSA_BY.get(e["date"], 0) + 1
for k, v in DATA.get("dsa_counts", {}).items(): DSA_BY[k] = max(DSA_BY.get(k, 0), v)
def sprint_solved(n): return sum(v for k, v in DSA_BY.items() if sprint_of(dt.date.fromisoformat(k)) == n)
BG, CARD, RED, EMBER, MOON, DIM, INK = "#0b0b10", "#12121a", "#e11d2e", "#ff6a3d", "#d7dbe6", "#7b8093", "#f2f3f8"
BUCKETS = [("Arrays, hashing, pointers", 12), ("Window, stack, search", 12), ("Lists, trees, BFS/DFS", 14),
           ("Heaps, intervals, greedy", 12), ("Graphs, union-find", 14), ("Backtracking, tries", 12), ("Dynamic programming", 24)]

# ---------- progress maths ----------
def week_of(d): return (d - dt.date(2026, 12, 7)).days // 7 + 1
def day_no(d): return (d - START).days + 1

def blocks_for(d):
    k = str(day_no(d))
    if k in DATA["days"]: return DATA["days"][k]["title"], DATA["days"][k]["blocks"]
    w = DATA["weeks"][min(max(week_of(d), 1), 12) - 1]; wd = d.weekday()
    if d <= SPRINT_END:
        b = [["dsa", f"DSA sprint {sprint_of(d)}, day {day_no(d)} (1.5 to 2 h)"], ["spring", "Spring Boot, 4 h: " + w["focus"]], ["core", w["core"] + " (1 to 2 h)"]]
        if d >= APPS_START: b.append(["apps", "Applications: 5 tailored"])
        return w["focus"], b
    if wd == 5: b = [["dsa", "Timed DSA set: 3 problems, 90 min"], ["main", "System design drill, applications, referrals"], ["core", "Oral quiz: 5 topics aloud"]]; t = "Timed set and design drill"
    elif wd == 6: b = [["main", "Review the mistakes log"], ["extra", "Plan next week, then rest"]]; t = "Review and rest"
    else:
        b = [["dsa", "DSA: " + w["dsa"] + ", 2 problems"], ["main", w["focus"]], ["core", w["core"]]]; t = w["focus"]
        if d >= APPS_START: b.append(["apps", "Applications: 5 tailored"])
    return t, b

def done_keys(d): return set(DATA["done"].get(d.isoformat(), []))
def state(d):
    _, b = blocks_for(d); keys = {x[0] for x in b}; k = len(keys & done_keys(d))
    if k == len(keys): return "done"
    if d == TODAY: return "today"
    if d > TODAY: return "future"
    return "part" if k else "miss"
def streak():
    d = TODAY if done_keys(TODAY) else TODAY - dt.timedelta(days=1); n = 0
    while d >= START and done_keys(d): n += 1; d -= dt.timedelta(days=1)
    return n
N_DAY = min(max(day_no(TODAY), 0), TOTAL)
SOLVED = sum(DSA_BY.values()); STREAK = streak()
def sprint_days_done(n):
    s0, k = next((a, b) for m, a, b in SPR if m == n)
    return sum(1 for i in range(k) if "dsa" in done_keys(s0 + dt.timedelta(days=i)))
ALLDAYS = [START + dt.timedelta(days=i) for i in range(TOTAL)]
BLK_TOTAL = sum(len(blocks_for(d)[1]) for d in ALLDAYS if d <= TODAY) or 1
BLK_DONE = sum(len({x[0] for x in blocks_for(d)[1]} & done_keys(d)) for d in ALLDAYS if d <= TODAY)
def pct(a, b): return 0 if b == 0 else round(100 * a / b)
today_t, today_b = blocks_for(TODAY) if START <= TODAY <= END else ("Starts " + START.strftime("%b %d").replace(" 0", " "), [])
today_done = len({x[0] for x in today_b} & done_keys(TODAY))
PHASE = DATA["weeks"][min(max(week_of(TODAY), 1), 12) - 1]["phase"]
WEEK_N = min(max(week_of(TODAY), 1), 12)

# ---------- svg kit ----------
def font_css():
    def f(n, fam, w):
        b = base64.b64encode((FD / n).read_bytes()).decode()
        return f"@font-face{{font-family:'{fam}';font-weight:{w};src:url(data:font/woff2;base64,{b}) format('woff2')}}"
    return f("cinzel-700.woff2", "Cinzel", 700) + f("jbm-400.woff2", "JBM", 400) + f("jbm-700.woff2", "JBM", 700)
FONTCSS = font_css()

def asset(name):
    p = ROOT / "assets" / name
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode() if p.exists() else None

def esc(s): return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def svg(p, w, h, title, body):
    defs = f"""<defs><style>{FONTCSS}
.d{{font-family:'Cinzel',serif;font-weight:700}}.m{{font-family:'JBM',monospace;font-weight:400}}.b{{font-family:'JBM',monospace;font-weight:700}}
@keyframes {p}rise{{from{{opacity:0;transform:translateY(12px)}}to{{opacity:1;transform:none}}}}
.{p}in{{animation:{p}rise .9s ease both}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<linearGradient id="{p}acc" x1="0" x2="1"><stop offset="0" stop-color="{RED}"/><stop offset=".55" stop-color="{EMBER}"/><stop offset="1" stop-color="{MOON}"/></linearGradient>
<linearGradient id="{p}hair" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{RED}" stop-opacity=".9"/><stop offset=".5" stop-color="#ffffff" stop-opacity=".08"/><stop offset="1" stop-color="{MOON}" stop-opacity=".55"/></linearGradient>
<radialGradient id="{p}eye"><stop offset="0" stop-color="#ff4b57"/><stop offset=".7" stop-color="{RED}"/><stop offset="1" stop-color="#7a0f1a"/></radialGradient>
<radialGradient id="{p}halo"><stop offset="0" stop-color="{RED}" stop-opacity=".55"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>
<pattern id="{p}dot" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="1.5" cy="1.5" r=".8" fill="#fff" opacity=".07"/></pattern>
<path id="{p}tm" d="M-0.9,-0.45 A1,1 0 0 1 0.98,-0.2 Q1.9,0.2 2.0,1.0 Q1.0,0.55 0.3,0.95 A1,1 0 0 1 -0.9,-0.45 Z"/>
<path id="{p}crow" d="M-6,2 C-2,-3 8,-3 14,1 L21,0 L15,3.5 C9,7 -2,7 -6,2Z"/>
</defs>"""
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(title)}"><title>{esc(title)}</title>{defs}<rect width="{w}" height="{h}" fill="{BG}"/>{body}</svg>'

def card(p, x, y, w, h, r=16):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{CARD}"/><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="url(#{p}dot)"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="none" stroke="url(#{p}hair)" stroke-width="1.2"/>')

def eye(p, cx, cy, r, spin=14):
    t = "".join(f'<use href="#{p}tm" transform="rotate({a}) translate(0,{-r*.5:.1f}) scale({r*.2:.2f})" fill="#07070b"/>' for a in (0, 120, 240))
    return (f'<g transform="translate({cx},{cy})"><circle r="{r*1.35:.1f}" fill="url(#{p}halo)"/><circle r="{r}" fill="url(#{p}eye)"/>'
            f'<circle r="{r*.8:.1f}" fill="none" stroke="#12020a" stroke-width="{r*.05:.1f}"/><g><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="{spin}s" repeatCount="indefinite"/>{t}</g>'
            f'<circle r="{r*.2:.1f}" fill="#07070b"/><circle cx="{-r*.3:.1f}" cy="{-r*.35:.1f}" r="{r*.07:.1f}" fill="#fff" opacity=".5"/></g>')

def crow(p, x, y, s=1.0, dur=14, delay=0, fly=0, flip=False):
    wu = "M0,0 C-4,-12 -14,-16 -22,-14 C-14,-10 -8,-6 -4,2Z"; wd = "M0,0 C-4,6 -14,10 -22,12 C-14,6 -8,4 -4,2Z"
    move = (f'<animateTransform attributeName="transform" type="translate" values="0 0;{fly} -14;{fly*2} 0" dur="{dur}s" begin="{-delay}s" repeatCount="indefinite"/>' if fly else "")
    return (f'<g transform="translate({x},{y}) scale({-s if flip else s},{s})"><g>{move}<use href="#{p}crow" fill="#05050a" stroke="{MOON}" stroke-opacity=".6" stroke-width=".7"/>'
            f'<path d="{wu}" fill="#05050a" stroke="{MOON}" stroke-opacity=".6" stroke-width=".7"><animate attributeName="d" values="{wu};{wd};{wu}" dur=".9s" repeatCount="indefinite"/></path></g></g>')

def cloud(x, y, s, dur, dx, delay=0):
    cs = [(0, 0, 14), (17, -7, 12), (32, 1, 13), (14, 9, 11), (-12, 8, 9)]
    o = "".join(f'<circle cx="{a}" cy="{b}" r="{r+2.2}" fill="#f4f1ee"/>' for a, b, r in cs)
    i = "".join(f'<circle cx="{a}" cy="{b}" r="{r}" fill="#b5121f"/>' for a, b, r in cs)
    return (f'<g transform="translate({x},{y}) scale({s})"><animateTransform attributeName="transform" type="translate" additive="sum" values="0 0;{dx} 0;0 0" dur="{dur}s" begin="{-delay}s" repeatCount="indefinite"/>{o}{i}</g>')

def icon(name, cx, cy, s=1.0, color=MOON):
    return f'<path d="{ICON[name]}" transform="translate({cx-12*s:.1f} {cy-12*s:.1f}) scale({s})" fill="{color}"/>'

def count(x, y, val, size, fill, delay=0.5, dur=1.5, anchor="start", cls="b"):
    T = delay + dur; out = ""
    for i, f in enumerate((0, .4, .75)):
        a, bb = delay + dur * i / 3, delay + dur * (i + 1) / 3
        out += (f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" opacity="0">{round(val*f)}'
                f'<animate attributeName="opacity" values="0;0;1;0;0" keyTimes="0;{a/T:.3f};{a/T+.001:.3f};{bb/T:.3f};1" dur="{T}s" begin="0s" fill="freeze"/></text>')
    out += (f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" fill="{fill}" text-anchor="{anchor}">{val}'
            f'<animate attributeName="opacity" values="0;0;1;1" keyTimes="0;{(T-dur/3)/T:.3f};{(T-dur/3)/T+.001:.3f};1" dur="{T}s" begin="0s" fill="freeze"/></text>')
    return out

def typed(x, y, text, size, fill, w, start, end, T=6, cls="m"):
    cid = "c" + hashlib.md5(f"{x}{y}{text}".encode()).hexdigest()[:6]
    return (f'<clipPath id="{cid}"><rect x="{x}" y="{y-size}" width="{w}" height="{size*1.5}"><animate attributeName="width" values="0;0;{w};{w}" keyTimes="0;{start/T:.3f};{end/T:.3f};1" dur="{T}s" begin="0s" fill="freeze"/></rect></clipPath>'
            f'<text x="{x}" y="{y}" xml:space="preserve" class="{cls}" font-size="{size}" fill="{fill}" clip-path="url(#{cid})">{esc(text)}</text>')

# ---------- hero ----------
def hero():
    p = "h_"; W, H = 900, 380; b = card(p, 4, 4, W - 8, H - 8, 20)
    b += f'<g class="{p}in"><rect x="40" y="34" width="232" height="28" rx="14" fill="none" stroke="{RED}" stroke-opacity=".7"/><circle cx="58" cy="48" r="4" fill="{RED}"><animate attributeName="r" values="3;6;3" dur="1.6s" repeatCount="indefinite"/><animate attributeName="opacity" values="1;.35;1" dur="1.6s" repeatCount="indefinite"/></circle><text x="72" y="52" class="m" font-size="12" fill="{MOON}">open to SDE-1 and FDE roles</text></g>'
    b += typed(40, 98, "Hi there, I'm", 15, DIM, 200, 0.5, 1.6, T=3)
    b += (f'<clipPath id="{p}nm"><rect x="38" y="118" width="520" height="84"><animate attributeName="y" values="190;190;118;118" keyTimes="0;.15;.5;1" dur="2.2s" begin="0s" fill="freeze"/>'
          f'<animate attributeName="height" values="0;0;84;84" keyTimes="0;.15;.5;1" dur="2.2s" begin="0s" fill="freeze"/></rect></clipPath>')
    b += f'<text x="40" y="168" class="d" font-size="52" fill="url(#{p}acc)" clip-path="url(#{p}nm)">{esc(U["name"])}</text>'
    roles = ["Java and Spring Boot backends", "Kubernetes, Kafka, distributed systems", "Heading for forward deployed work"]
    for i, r in enumerate(roles):
        kt = [0, i / 3, i / 3 + .04, (i + 1) / 3 - .04, (i + 1) / 3, 1]; vals = "0;0;1;1;0;0"
        base = "1" if i == 0 else "0"
        if i == 0: kt = [0, .04, .29, .33, .34, 1]; vals = "1;1;1;1;0;0"
        if i == 2: kt = [0, .667, .707, .96, 1]; vals = "0;0;1;1;0"
        b += (f'<text x="42" y="206" class="b" font-size="18" fill="{MOON}" opacity="{base}">{r}<animate attributeName="opacity" values="{vals}" keyTimes="{";".join(f"{k:.3f}" for k in kt)}" dur="9s" begin="0s" repeatCount="indefinite"/></text>')
    for i, ln in enumerate(textwrap.wrap("Training every day for the forward deployed loop: DSA, Spring Boot depth, Kubernetes debugging and one customer-style project. Progress is public, below.", 58)):
        b += f'<text x="42" y="{242+i*20}" class="m {p}in" font-size="12.5" fill="{DIM}">{esc(ln)}</text>'
    meta = [("pin", U["location"]), ("cap", U["school"]), ("day", f"Day {N_DAY} of {TOTAL}" if N_DAY else "Starts Dec 9")]
    x = 42
    for k, t in meta:
        ic = {"pin": '<path d="M7 1.5a4.5 4.5 0 0 0-4.5 4.5C2.5 9.5 7 14 7 14s4.5-4.500 4.500-8A4.500 4.500 0 0 0 7 1.500z" fill="none" stroke="%s" stroke-width="1.3"/><circle cx="7" cy="6" r="1.5" fill="%s"/>',
              "cap": '<path d="M1 5.500 7 2.500l6 3-6 3zM3.500 7.500v3c1 1.200 6 1.200 7 0v-3" fill="none" stroke="%s" stroke-width="1.300"/><circle cx="7" cy="6" r="0" fill="%s"/>',
              "day": '<circle cx="7" cy="7" r="5.500" fill="none" stroke="%s" stroke-width="1.300"/><path d="M7 3.800V7l2.200 1.400" fill="none" stroke="%s" stroke-width="1.300"/>'}[k] % (RED, RED)
        b += f'<g transform="translate({x},296)">{ic}<text x="20" y="11.500" class="m" font-size="12" fill="{MOON}">{esc(t)}</text></g>'
        x += 34 + len(t) * 7.2
    # viewfinder
    vx, vy, vw, vh = 560, 36, 312, 304
    b += (f'<defs><radialGradient id="{p}fade"><stop offset=".55" stop-color="#fff"/><stop offset="1" stop-color="#000"/></radialGradient><mask id="{p}mk"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="url(#{p}fade)"/></mask></defs>')
    b += f'<g mask="url(#{p}mk)"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" fill="#0f0a14"/><circle cx="{vx+226}" cy="{vy+82}" r="34" fill="{MOON}" opacity=".92"/><circle cx="{vx+238}" cy="{vy+74}" r="30" fill="#0f0a14"/>'
    b += cloud(vx + 30, vy + 70, .9, 11, 22) + cloud(vx + 190, vy + 238, 1.15, 14, -26, 3) + cloud(vx + 70, vy + 250, .7, 9, 18, 5)
    b += eye(p, vx + vw // 2, vy + vh // 2 + 6, 78, 16)
    b += crow(p, vx + 40, vy + 150, 1.5, 7, 0, 30) + crow(p, vx + 250, vy + 190, 1.1, 9, 2, -24, True) + crow(p, vx + 120, vy + 40, .9, 6, 3, 22) + '</g>'
    for dx, dy, sx, sy in ((0, 0, 1, 1), (vw, 0, -1, 1), (0, vh, 1, -1), (vw, vh, -1, -1)):
        b += (f'<path d="M{vx+dx+sx*2},{vy+dy+sy*26} L{vx+dx+sx*2},{vy+dy+sy*2} L{vx+dx+sx*26},{vy+dy+sy*2}" fill="none" stroke="{MOON}" stroke-width="2" stroke-dasharray="52" stroke-dashoffset="0"><animate attributeName="stroke-dashoffset" values="52;52;0;0" keyTimes="0;.05;.35;1" dur="2s" begin="0s" fill="freeze"/></path>')
    b += f'<circle cx="{vx+22}" cy="{vy+24}" r="5" fill="{RED}"><animate attributeName="opacity" values="1;0;1" dur="1.2s" repeatCount="indefinite"/></circle><text x="{vx+34}" y="{vy+28}" class="b" font-size="11" fill="{MOON}">REC</text>'
    b += f'<text x="{vx+vw-12}" y="{vy+28}" class="m" font-size="11" fill="{DIM}" text-anchor="end">day_{N_DAY:02d}.log</text>'
    b += f'<rect x="{vx+20}" y="{vy+vh-22}" width="{vw-40}" height="3" rx="1.5" fill="#ffffff" opacity=".12"/><rect x="{vx+20}" y="{vy+vh-22}" width="{vw-40}" height="3" rx="1.5" fill="{RED}"><animate attributeName="width" values="0;{vw-40};{vw-40}" keyTimes="0;.85;1" dur="4s" repeatCount="indefinite"/></rect>'
    return svg(p, W, H, f"{U['name']}: backend engineer, animated profile hero", b)

# ---------- about / life ----------
def about():
    p = "a_"; W, H = 900, 380; b = card(p, 4, 4, 436, 372) + card(p, 460, 4, 436, 372)
    b += f'<circle cx="28" cy="26" r="4.500" fill="#ff5f57"/><circle cx="44" cy="26" r="4.500" fill="#febc2e"/><circle cx="60" cy="26" r="4.500" fill="#28c840"/>'
    b += f'<rect x="80" y="14" width="336" height="24" rx="12" fill="#ffffff" opacity=".07"/><text x="96" y="30" class="m" font-size="11" fill="{DIM}">github.com/{U["handle"]}/mission.java</text><rect x="400" y="20" width="1.500" height="12" fill="{RED}"><animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>'
    lines = [("class Mission {", MOON), ('  goal  = "Forward Deployed Engineer";', EMBER), ('  stack = Java 21, Spring Boot, K8s;', MOON), (f'  day   = {N_DAY} / {TOTAL};', EMBER), ("}", MOON)]
    for i, (t, c) in enumerate(lines): b += typed(28, 70 + i * 21, t, 12.5, c, 400, 0.4 + i * 0.7, 1.0 + i * 0.7, T=5)
    rows = [("openjdk", "Backend depth", "Spring Boot, JPA, security, tests"), ("apachekafka", "Distributed systems", "Outbox, CQRS, circuit breakers"), ("kubernetes", "Shipping to prod", "Voltrix and ReviewerTwo are live")]
    for i, (ic, t, s) in enumerate(rows):
        y = 200 + i * 54
        b += f'<g class="{p}in" style="animation-delay:{.4+i*.2}s"><rect x="24" y="{y}" width="46" height="46" rx="12" fill="#1b1b26" stroke="{RED}" stroke-opacity=".5"/>{icon(ic, 47, y+23, 1.05)}<text x="84" y="{y+20}" class="b" font-size="13.5" fill="{INK}">{t}</text><text x="84" y="{y+38}" class="m" font-size="11.5" fill="{DIM}">{s}</text></g>'
    slides = [("DSA", "Pattern first", "Arrays today. Two pointers, hashing and Kadane next. Every problem solved aloud, with time and space."),
              ("BUILD", "Spring Boot, properly", "Auto-configuration, proxies, JPA and N+1, then security, Kafka and observability."),
              ("DRILL", "Break it on purpose", "Six Kubernetes failures, each with a symptom, a command and a one-line fix."),
              ("SHIP", "Build for a customer", "ClearLedger: a messy CSV plus a rate-limited API, with a runbook and a demo video.")]
    T = 16; sx = 484
    for i in range(4):
        wbar = 90; x0 = sx + i * 98
        b += f'<rect x="{x0}" y="22" width="{wbar}" height="4" rx="2" fill="#fff" opacity=".12"/><rect x="{x0}" y="22" width="{wbar}" height="4" rx="2" fill="{RED}"><animate attributeName="width" values="0;0;{wbar};{wbar}" keyTimes="0;{i*4/T:.3f};{(i+1)*4/T-.001:.3f};1" dur="{T}s" begin="0s" repeatCount="indefinite"/></rect>'
    for i, (tag, ttl, cap) in enumerate(slides):
        s0, s1 = i * 4 / T, (i + 1) * 4 / T; eps = .03
        kt = [0, max(s0 - eps, 0), s0 + .01, s1 - .01, min(s1 + eps, 1), 1]; kt = sorted(set(round(k, 3) for k in kt))
        def mk(vs):  # build value list matching kt length
            return vs
        if i == 0: kt = [0, .02, s1 - .01, s1 + .03, 1]; vo = "1;1;1;0;0"; vx = "0 0;0 0;0 0;-30 0;-30 0"
        else: kt = [0, s0 - .03, s0 + .01, s1 - .01, min(s1 + .03, 1), 1]; vo = "0;0;1;1;0;0"; vx = "30 0;30 0;0 0;0 0;-30 0;-30 0"
        if i == 3: kt = [0, s0 - .03, s0 + .01, 1]; vo = "0;0;1;1"; vx = "30 0;30 0;0 0;0 0"
        kts = ";".join(f"{k:.3f}" for k in kt)
        body = f'<text x="{sx}" y="76" class="b" font-size="11" fill="{RED}">{tag}</text><text x="{sx}" y="112" class="d" font-size="24" fill="{INK}">{ttl}</text>'
        for j, ln in enumerate(textwrap.wrap(cap, 38)): body += f'<text x="{sx}" y="{142+j*20}" class="m" font-size="12.500" fill="{MOON}">{esc(ln)}</text>'
        body += f'<g transform="translate({sx+330},84)">{eye(p, 0, 0, 22, 18+i*3) if i==0 else icon(["","spring","kubernetes","docker"][i] if i!=1 else "springboot", 0, 0, 1.5, MOON)}</g>'
        b += f'<g opacity="{1 if i==0 else 0}">{body}<animate attributeName="opacity" values="{vo}" keyTimes="{kts}" dur="{T}s" begin="0s" repeatCount="indefinite"/><animateTransform attributeName="transform" type="translate" values="{vx}" keyTimes="{kts}" dur="{T}s" begin="0s" repeatCount="indefinite"/></g>'
    rings = [("Today", pct(today_done, max(len(today_b), 1))), ("Block log", pct(BLK_DONE, BLK_TOTAL)), ("Roadmap", pct(N_DAY, TOTAL))]
    for i, (lab, v) in enumerate(rings):
        cx = 540 + i * 130; r = 30; c = 2 * math.pi * r; off = c * (1 - v / 100)
        b += (f'<g transform="translate({cx},296)"><circle r="{r}" fill="none" stroke="#fff" stroke-opacity=".1" stroke-width="7"/><circle r="{r}" fill="none" stroke="url(#{p}acc)" stroke-width="7" stroke-linecap="round" stroke-dasharray="{c:.1f}" stroke-dashoffset="{off:.1f}" transform="rotate(-90)">'
              f'<animate attributeName="stroke-dashoffset" values="{c:.1f};{c:.1f};{off:.1f};{off:.1f}" keyTimes="0;.05;.4;1" dur="8s" begin="0s" repeatCount="indefinite"/></circle><text y="5" class="b" font-size="14" fill="{INK}" text-anchor="middle">{v}%</text><text y="52" class="m" font-size="11" fill="{DIM}" text-anchor="middle">{lab}</text></g>')
    return svg(p, W, H, "What I am training for, and a rotating carousel of this week's focus", b)

# ---------- stack ----------
def pts(cx, cy, rx, ry, tilt, phase, n=60):
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)); o = []
    for i in range(n + 1):
        a = phase + 2 * math.pi * i / n; x, y = rx * math.cos(a), ry * math.sin(a); o.append((cx + x * c - y * s, cy + x * s + y * c))
    return o
def tr(points): return ";".join(f"{x:.1f} {y:.1f}" for x, y in points)
def stack():
    p = "s_"; W, H = 900, 420; cx, cy = 270, 210; b = card(p, 4, 4, W - 8, H - 8, 20)
    orbits = [(215, 80, -18, 28, [("openjdk", 0), ("springboot", .42), ("kubernetes", .72)]), (160, 62, 22, 20, [("apachekafka", .1), ("postgresql", .35), ("redis", .62), ("docker", .88)]), (112, 48, 62, 14, [("terraform", .2), ("react", .55), ("typescript", .85)])]
    for rx, ry, t, dur, _ in orbits:
        b += f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" transform="rotate({t} {cx} {cy})" fill="none" stroke="{RED}" stroke-opacity=".28" stroke-dasharray="3 6"/>'
    b += f'<circle cx="{cx}" cy="{cy}" r="40" fill="url(#{p}halo)"/>' + eye(p, cx, cy, 26, 10)
    for oi, (rx, ry, t, dur, items) in enumerate(orbits):
        for name, ph in items:
            P = pts(cx, cy, rx, ry, t, ph * 2 * math.pi); x0, y0 = P[0]; s = 1.0 if name != "openjdk" else 1.15
            g = f'<circle r="19" fill="#17171f" stroke="{RED}" stroke-opacity=".6"/>{icon(name, 0, 0, s * .8)}'
            if name == "openjdk":
                for mi, (mn, mr, md, ma) in enumerate((("python", 30, 3.2, 0), ("github", 30, 3.2, math.pi))):
                    M = pts(0, 0, mr, mr * .8, 0, ma); g += f'<g transform="translate({M[0][0]:.1f} {M[0][1]:.1f})"><animateTransform attributeName="transform" type="translate" values="{tr(M)}" dur="{md}s" repeatCount="indefinite"/><circle r="10" fill="#17171f" stroke="{MOON}" stroke-opacity=".5"/>{icon(mn, 0, 0, .5)}</g>'
            b += f'<g transform="translate({x0:.1f} {y0:.1f})"><animateTransform attributeName="transform" type="translate" values="{tr(P)}" dur="{dur+oi*4}s" repeatCount="indefinite"/>{g}</g>'
    groups = [("Backend", ["Java 21", "Spring Boot", "Spring AI", "JPA", "Security 6"]), ("Data and messaging", ["PostgreSQL", "Redis", "Kafka", "pgvector"]),
              ("Cloud and DevOps", ["Docker", "Kubernetes", "AWS", "GitHub Actions"]), ("Learning now", ["DSA", "System design", "LLD", "Helm", "Terraform"])]
    y = 40; k = 0
    for gname, chips in groups:
        b += f'<text x="540" y="{y}" class="b" font-size="12" fill="{MOON}">{gname}</text>'; x = 540; y += 12
        for c in chips:
            w = len(c) * 7 + 20
            if x + w > 876: x = 540; y += 32
            st = 0.04 + k * 0.045; k += 1
            b += (f'<rect x="{x}" y="{y}" width="{w}" height="24" rx="12" fill="#1a1a24" stroke="{RED}" stroke-opacity=".45"><animate attributeName="stroke-opacity" values=".45;.45;1;.45;.45" keyTimes="0;{st:.3f};{st+.015:.3f};{st+.06:.3f};1" dur="12s" begin="0s" repeatCount="indefinite"/></rect>'
                  f'<text x="{x+10}" y="{y+16}" class="m" font-size="11.500" fill="{INK}">{c}</text>')
            x += w + 8
        y += 52
    return svg(p, W, H, "Tech stack orbiting a glowing core, with grouped chips", b)

# ---------- id badge + dashboard ----------
def idbadge():
    p = "i_"; W, H = 900, 440; b = card(p, 4, 4, W - 8, H - 8, 20)
    ax = 160; por = asset("portrait.png")
    swing = "14;-10;7;-4;2;-1;0"; kt = "0;.14;.28;.42;.58;.74;1"
    badge = f'<rect x="{ax-7}" y="-4" width="14" height="70" fill="#1f1f2b"/><text transform="translate({ax+3.5} 62) rotate(-90)" class="m" font-size="7" fill="{DIM}">BACKEND . FDE TRACK . BACKEND . FDE TRACK .</text>'
    badge += f'<rect x="{ax-16}" y="62" width="32" height="18" rx="5" fill="#8b90a0"/><rect x="{ax-10}" y="68" width="20" height="6" rx="3" fill="#2b2e38"/>'
    badge += f'<rect x="{ax-100}" y="80" width="200" height="300" rx="16" fill="#15151e" stroke="url(#{p}hair)" stroke-width="1.5"/><rect x="{ax-100}" y="80" width="200" height="46" rx="16" fill="{RED}"/><rect x="{ax-100}" y="108" width="200" height="18" fill="{RED}"/>'
    badge += f'<text x="{ax}" y="109" class="d" font-size="15" fill="#fff" text-anchor="middle">SHASHANK 07</text>'
    badge += f'<rect x="{ax-47}" y="138" width="94" height="94" rx="14" fill="#0e0e15" stroke="{MOON}" stroke-opacity=".3"/>'
    badge += (f'<clipPath id="{p}pc"><rect x="{ax-45}" y="140" width="90" height="90" rx="12"/></clipPath><image href="{por}" x="{ax-45}" y="140" width="90" height="90" preserveAspectRatio="xMidYMid slice" clip-path="url(#{p}pc)"/>' if por else eye(p, ax, 185, 34, 12))
    badge += f'<rect x="{ax-47}" y="138" width="94" height="94" rx="14" fill="none" stroke="{EMBER}" stroke-width="2.500" stroke-dasharray="36 330"><animate attributeName="stroke-dashoffset" values="0;-366" dur="3s" repeatCount="indefinite"/></rect>'
    badge += f'<text x="{ax}" y="262" class="d" font-size="15" fill="{INK}" text-anchor="middle">{esc(U["name"])}</text><text x="{ax}" y="280" class="m" font-size="10.500" fill="{DIM}" text-anchor="middle">{esc(U["role"]).upper()} . FDE TRACK</text>'
    badge += f'<rect x="{ax-84}" y="296" width="30" height="24" rx="5" fill="#d9b25a"/><path d="M{ax-84} 308h30M{ax-69} 296v24" stroke="#8a6a1f" stroke-width="1"/>'
    h = int(hashlib.md5(U["handle"].encode()).hexdigest(), 16); x = ax - 40
    for i in range(38):
        w = 1 + (h >> i) % 3; badge += f'<rect x="{x}" y="326" width="{w}" height="34" fill="{MOON}" opacity=".85"/>'; x += w + 1.4
    badge += f'<clipPath id="{p}cc"><rect x="{ax-100}" y="80" width="200" height="300" rx="16"/></clipPath><g clip-path="url(#{p}cc)"><rect x="{ax-140}" y="60" width="60" height="340" fill="#fff" opacity=".12" transform="skewX(-18)"><animate attributeName="x" values="-300;-300;120;120" keyTimes="0;.3;.7;1" dur="5s" begin="0s" repeatCount="indefinite"/></rect></g>'
    sw = ";".join(f"{a} {ax} 0" for a in swing.split(";"))
    b += (f'<g><animateTransform attributeName="transform" type="translate" values="0 -330;0 0;0 0" keyTimes="0;.12;1" dur="6s" begin="0s" fill="freeze"/>'
          f'<g><animateTransform attributeName="transform" type="rotate" values="{sw}" keyTimes="{kt}" dur="4.5s" begin="0.6s" fill="freeze"/>{badge}</g></g>')
    # dashboard
    dx = 330; tiles = [("Day", N_DAY, f"of {TOTAL}"), ("Streak", STREAK, "day" if STREAK == 1 else "days"), ("DSA solved", SOLVED, "problems"), ("Applications", DATA["apps"], "sent")]
    for i, (lab, v, sub) in enumerate(tiles):
        x = dx + i * 140
        b += f'<rect x="{x}" y="24" width="128" height="84" rx="14" fill="#17171f" stroke="url(#{p}hair)"/><text x="{x+14}" y="46" class="m" font-size="11" fill="{DIM}">{lab}</text>{count(x+14, 86, v, 34, INK, 0.5+i*.2, 1.2)}<text x="{x+14+len(str(v))*21+6}" y="86" class="m" font-size="11" fill="{DIM}">{sub}</text>'
    b += f'<rect x="{dx}" y="124" width="{W-dx-24}" height="214" rx="14" fill="#17171f" stroke="url(#{p}hair)"/><text x="{dx+16}" y="148" class="b" font-size="12.500" fill="{MOON}">DSA solved vs planned, by sprint</text>'
    bw = W - dx - 24 - 32 - 110 - 40
    for i, (n, s0, k) in enumerate(SPR):
        y = 166 + i * 34; tg = k * TPD; v = sprint_solved(n); fw = min(bw * v / tg, bw)
        b += f'<text x="{dx+16}" y="{y+11}" class="m" font-size="11" fill="{MOON}">Sprint {n}</text><text x="{dx+16}" y="{y+25}" class="m" font-size="9.500" fill="{DIM}">{s0.strftime("%b %d").replace(" 0"," ")} . {k} day{"s" if k>1 else ""}</text><rect x="{dx+110}" y="{y}" width="{bw}" height="12" rx="6" fill="#fff" opacity=".07"/>'
        b += f'<rect x="{dx+110}" y="{y}" width="{fw:.1f}" height="12" rx="6" fill="{RED}"><animate attributeName="width" values="0;0;{fw:.1f}" keyTimes="0;.05;1" dur="1.6s" begin="0s" fill="freeze"/></rect><text x="{dx+110+bw+8}" y="{y+11}" class="b" font-size="11" fill="{INK}">{v}/{tg}</text>'
    b += f'<rect x="{dx}" y="354" width="{W-dx-24}" height="62" rx="14" fill="#17171f" stroke="url(#{p}hair)"/><circle cx="{dx+24}" cy="385" r="5" fill="{RED}"><animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></circle>'
    b += f'<text x="{dx+40}" y="381" class="b" font-size="11" fill="{DIM}">NOW . Sprint {sprint_of(TODAY) or "-"}, week {WEEK_N}</text><text x="{dx+40}" y="400" class="m" font-size="13" fill="{INK}">{esc(today_t)}</text>'
    return svg(p, W, H, "ID badge and live stats dashboard", b)

# ---------- tracker ----------
def tracker():
    p = "t_"; W, H = 900, 640; b = card(p, 4, 4, W - 8, H - 8, 20)
    b += f'<text x="32" y="48" class="d" font-size="26" fill="url(#{p}acc)">The road to FDE</text><text x="32" y="70" class="m" font-size="12" fill="{DIM}">Day {N_DAY} of {TOTAL} . Week {WEEK_N} . {esc(PHASE)} . streak {STREAK}</text>'
    pw = 490; b += f'<rect x="32" y="82" width="{pw}" height="6" rx="3" fill="#fff" opacity=".1"/><rect x="32" y="82" width="{pw*N_DAY/TOTAL:.1f}" height="6" rx="3" fill="url(#{p}acc)"/>'
    cs = 21; gx = 80; gy = 108
    for i, dn in enumerate("MTWTFSS"): b += f'<text x="{gx+i*cs*1.14+cs/2}" y="{gy-6}" class="m" font-size="9.500" fill="{DIM}" text-anchor="middle">{dn}</text>'
    for w in range(12):
        y = gy + w * 29; b += f'<text x="32" y="{y+15}" class="b" font-size="10.500" fill="{MOON}">W{w+1}</text>'
        monday = dt.date(2026, 12, 7) + dt.timedelta(days=7 * w)
        for i in range(7):
            d = monday + dt.timedelta(days=i)
            if d < START or d > END: continue
            x = gx + i * cs * 1.14; st = state(d); cxm, cym = x + cs / 2, y + cs / 2
            if st == "done": b += f'<rect x="{x}" y="{y}" width="{cs}" height="{cs}" rx="6" fill="{RED}"/><circle cx="{cxm}" cy="{cym}" r="3" fill="#07070b"/>'
            elif st == "part": b += f'<rect x="{x}" y="{y}" width="{cs}" height="{cs}" rx="6" fill="#2a1216" stroke="{RED}"/><rect x="{x}" y="{y+cs/2}" width="{cs}" height="{cs/2}" rx="5" fill="{RED}" opacity=".75"/>'
            elif st == "miss": b += f'<rect x="{x}" y="{y}" width="{cs}" height="{cs}" rx="6" fill="none" stroke="{DIM}" stroke-dasharray="3 3"/>'
            elif st == "today": b += f'<rect x="{x}" y="{y}" width="{cs}" height="{cs}" rx="6" fill="#2a1216" stroke="{EMBER}" stroke-width="2"><animate attributeName="stroke-opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></rect>{eye(p, cxm, cym, 6.5, 6)}'
            else: b += f'<rect x="{x}" y="{y}" width="{cs}" height="{cs}" rx="6" fill="#1a1a24"/>'
            if any(c[0] == d.isoformat() for c in DATA["checkpoints"]): b += f'<path d="M{x+cs-7},{y} l7,0 l0,7z" fill="{EMBER}"/>'
        b += f'<text x="{gx+7*cs*1.14+10}" y="{y+15}" class="m" font-size="10.500" fill="{DIM}">{esc(DATA["weeks"][w]["focus"][:48])}</text>'
    px = 580; b += f'<rect x="{px}" y="28" width="{W-px-24}" height="316" rx="14" fill="#17171f" stroke="url(#{p}hair)"/><text x="{px+16}" y="52" class="b" font-size="11" fill="{RED}">TODAY . {TODAY.strftime("%a %b %d").replace(" 0"," ")}</text>'
    for j, ln in enumerate(textwrap.wrap(today_t, 24)[:2]): b += f'<text x="{px+16}" y="{76+j*22}" class="d" font-size="17" fill="{INK}">{esc(ln)}</text>'
    dk = done_keys(TODAY); y = 124
    for key, txt in today_b[:7]:
        ok = key in dk; mark = f'<circle cx="{px+24}" cy="{y-4}" r="7" fill="{RED if ok else "none"}" stroke="{RED if ok else DIM}"/>' + (f'<path d="M{px+20},{y-4} l3,3 l5,-6" fill="none" stroke="#07070b" stroke-width="2"/>' if ok else "")
        ln = textwrap.wrap(txt, 31)
        b += mark + "".join(f'<text x="{px+40}" y="{y+k*14}" class="m" font-size="11" fill="{MOON if ok else INK}" {"opacity=\".6\"" if ok else ""}>{esc(t)}</text>' for k, t in enumerate(ln[:3]))
        y += 14 * len(ln[:3]) + 14
    pw5 = (W - 64 - 40) / 5
    for i, (n, s0, k) in enumerate(SPR):
        x = 32 + i * (pw5 + 10); y = 466; dd = sprint_days_done(n); cur = sprint_of(TODAY) == n; e0 = s0 + dt.timedelta(days=k - 1)
        rng = s0.strftime("%b %d").replace(" 0", " ") + ("-" + str(e0.day) if k > 1 else "")
        b += (f'<rect x="{x:.1f}" y="{y}" width="{pw5:.1f}" height="60" rx="12" fill="#17171f" stroke="{EMBER if cur else RED}" stroke-opacity="{1 if cur else .35}" stroke-width="{1.6 if cur else 1}"/>'
              f'<text x="{x+14:.1f}" y="{y+22}" class="b" font-size="12" fill="{INK}">Sprint {n}</text><text x="{x+pw5-14:.1f}" y="{y+22}" class="m" font-size="10" fill="{DIM}" text-anchor="end">{rng}</text>'
              f'<text x="{x+14:.1f}" y="{y+40}" class="m" font-size="11" fill="{MOON}">{dd}/{k} days</text><rect x="{x+14:.1f}" y="{y+47}" width="{pw5-28:.1f}" height="4" rx="2" fill="#fff" opacity=".1"/><rect x="{x+14:.1f}" y="{y+47}" width="{(pw5-28)*dd/k:.1f}" height="4" rx="2" fill="{RED}"/>')
    nxt = next(((d, t) for d, t in DATA["checkpoints"] if dt.date.fromisoformat(d) >= TODAY), None)
    b += f'<rect x="32" y="538" width="{W-64}" height="70" rx="14" fill="#17171f" stroke="url(#{p}hair)"/>'
    leg = [("done", RED), ("part", "#2a1216"), ("miss", DIM), ("future", "#1a1a24")]
    b += f'<text x="52" y="564" class="b" font-size="11" fill="{DIM}">NEXT CHECKPOINT</text><text x="52" y="586" class="m" font-size="13" fill="{INK}">{esc(dt.date.fromisoformat(nxt[0]).strftime("%b %d").replace(" 0"," ") + ": " + nxt[1]) if nxt else "All checkpoints passed"}</text>'
    b += f'<text x="{W-52}" y="564" class="m" font-size="10.500" fill="{DIM}" text-anchor="end">filled = all blocks done . dashed = missed . orange corner = checkpoint</text><text x="{W-52}" y="586" class="m" font-size="12" fill="{MOON}" text-anchor="end">{BLK_DONE} of {BLK_TOTAL} blocks done so far</text>'
    return svg(p, W, H, f"Roadmap tracker: day {N_DAY} of {TOTAL}", b)

# ---------- connect ----------
def connect():
    p = "c_"; W, H = 900, 240; b = card(p, 4, 4, W - 8, H - 8, 20); pt = asset("pointing.png")
    if pt: b += f'<image href="{pt}" x="24" y="14" width="200" height="212" preserveAspectRatio="xMidYMid meet"/>'
    else:
        b += f'<circle cx="124" cy="92" r="58" fill="{MOON}" opacity=".92"/><circle cx="142" cy="80" r="52" fill="{CARD}"/><circle cx="124" cy="92" r="58" fill="none"/>'
        b += crow(p, 78, 96, 3.8, 7, 0, 16) + crow(p, 196, 190, 1.8, 9, 3, -18, True) + cloud(150, 38, .7, 10, 14, 2) + cloud(40, 190, .8, 12, 18, 4)
    b += f'<text x="236" y="96" class="d" font-size="22" fill="{INK}">Say hello</text><text x="236" y="120" class="m" font-size="12" fill="{DIM}">Open to SDE-1 and forward deployed roles.</text>'
    links = [("github", f"github.com/{U['handle']}", "github"), ("in", U["linkedin"], None), ("gmail", U["email"], "gmail"), ("leetcode", U["leetcode"], "leetcode")]
    for i, (k, t, ic) in enumerate(links):
        x = 408 + (i % 2) * 248; y = 36 + (i // 2) * 92
        glyph = icon(ic, x + 28, y + 32, 1.0) if ic else f'<text x="{x+28}" y="{y+39}" class="b" font-size="19" fill="{MOON}" text-anchor="middle">in</text>'
        sz = 11 if len(t) < 22 else 9
        b += f'<g><rect x="{x}" y="{y}" width="236" height="64" rx="14" fill="#17171f" stroke="url(#{p}hair)"/>{glyph}<text x="{x+54}" y="{y+37}" class="m" font-size="{sz}" fill="{INK}">{esc(t)}</text>'
        b += f'<path d="M{x+218} {y+26} l7 6 l-7 6" fill="none" stroke="{RED}" stroke-width="2" stroke-linecap="round"><animateTransform attributeName="transform" type="translate" values="0 0;4 0;0 0" dur="1.6s" begin="{-i*.3}s" repeatCount="indefinite"/></path></g>'
    return svg(p, W, H, "Connect: GitHub, LinkedIn, email and LeetCode", b)

# ---------- readme ----------
def readme(v):
    def im(n, alt): return f'<p align="center"><img src="{n}?v={v[n]}" alt="{alt}" width="100%"/></p>'
    today_list = "\n".join(f'- [{"x" if k in done_keys(TODAY) else " "}] {t}' for k, t in today_b) or "- Starts Wed Dec 9"
    return f"""<div align="center">

{im("hero.svg", "Shashank M N, backend engineer")}

</div>

{im("about-life.svg", "Mission and weekly focus")}
{im("stack.svg", "Tech stack orbit")}
{im("id-dashboard.svg", "ID badge and stats dashboard")}

## The road to FDE, in public

I am following an 82-day plan (Dec 9, 2026 to Feb 28, 2027) to land a forward deployed engineer role. Every day until the DSA sprints finish on Jan 6: 1.5 to 2 hours of DSA, 4 hours of Spring Boot, 1 to 2 hours of DBMS and core CS. Then Kubernetes debugging, one customer-style project and interviews. This board rebuilds itself from [`progress/progress.json`](progress/progress.json).

{im("tracker.svg", "Roadmap tracker")}

<details open>
<summary><b>Today: {esc(today_t)}</b> ({today_done} of {len(today_b)} blocks done)</summary>

{today_list}

</details>

## Projects

| Project | What it does | Stack |
| --- | --- | --- |
| [Voltrix](https://usevoltrix.xyz) | AI app builder: natural language to microservices, in production | Spring AI, pgvector, Redis, Kubernetes |
| [ReviewerTwo](https://reviewtwo.shashank07-dev.workers.dev) ([code](https://github.com/{U["handle"]}/ReviewTwo)) | Three parallel AI reviewers give a prioritised verdict on a draft paper | Java 21 virtual threads, Semantic Scholar, SSE |
| Scalable social platform | Feeds and notifications on an event-driven core | Kafka, Outbox, CQRS, Redis, Resilience4J |
| ClearLedger (building, weeks 6 to 7) | Reconciles messy retailer CSVs with a rate-limited payment API | Spring Boot, Kafka, Kubernetes |

## Contribution city

<p align="center"><img src="profile-3d-contrib/profile-night-view.svg?v=1" alt="3D contribution city" width="100%"/></p>

{im("connect.svg", "Connect")}
"""

def main():
    out = {"hero.svg": hero, "about-life.svg": about, "stack.svg": stack, "id-dashboard.svg": idbadge, "tracker.svg": tracker, "connect.svg": connect}
    v = {}
    for n, f in out.items():
        s = f(); minidom.parseString(s.encode()); (ROOT / n).write_text(s, encoding="utf-8"); v[n] = hashlib.md5(s.encode()).hexdigest()[:8]
    (ROOT / "README.md").write_text(readme(v), encoding="utf-8")
    print("built", ", ".join(out), "| day", N_DAY, "| streak", STREAK, "| solved", SOLVED)

def esc_html(s): return esc(s)
if __name__ == "__main__": main()
