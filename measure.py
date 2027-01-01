#!/usr/bin/env python3
"""claude: what the PlayStation reads for every control of a pad. measure.py OUTDIR API PACKAGE
Runs FES Pad View (ours) and sends each control through the host's input route, then starts a real game."""
import io, json, os, subprocess, sys, tarfile, time, tomllib, urllib.request, urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import padread
OUT, API, PKG = Path(sys.argv[1]), sys.argv[2], sys.argv[3]; OUT.mkdir(parents=True, exist_ok=True)
op = urllib.request.build_opener(urllib.request.ProxyHandler({})); T0 = time.monotonic(); table = []; bad = []
def say(**k): print(json.dumps({"t": round(time.monotonic() - T0, 2), **k}), flush=True)
def raw(path, body=None, timeout=60, empty=False):
    r = urllib.request.Request(API + path, b"" if empty else None if body is None else json.dumps(body).encode(), {} if empty else {"Content-Type": "application/json"})
    with op.open(r, timeout=timeout) as x: return x.read()
def req(*a, **k):
    try: return json.loads(raw(*a, **k))
    except urllib.error.HTTPError as e: return {"error": e.code, "body": e.read(600).decode(errors="replace")}
def cli(*a):
    p = subprocess.run([os.environ["C_FOGCAST"], "--api", API, "--json", *a], capture_output=True, text=True, timeout=300); say(cli=a, rc=p.returncode, out=(p.stdout + p.stderr)[-500:])
def kssh(c): return subprocess.run([str(Path.home() / "lander-hilq/kits/kssh"), os.environ["C_KIT"], c], capture_output=True, text=True, timeout=30).stdout
def note(name, ok, **k):
    table.append({"check": name, "ok": ok, **k}); say(check=name, ok=ok, **k); (OUT / "table.json").write_text(json.dumps(table, indent=1))
    if not ok: bad.append(name)
with tarfile.open(PKG) as t: M = tomllib.loads(t.extractfile("manifest.toml").read().decode())
ANALOG = any(i["id"] == "fes.gamepad.analog" for i in M["interfaces"])
shots = [0]
def frame(tag):
    p = OUT / f"{tag}.png"; p.write_bytes(raw("/api/v1/session/frame?source=raw&format=png", timeout=20)); return p
def once():
    shots[0] += 1
    try: return padread.read(frame(f"pad-{shots[0]:03d}"))
    except Exception as e: say(frame_error=f"{type(e).__name__}: {e}"[:200]); return None
def read():
    """Two pictures that agree, as the program may be drawing while one is taken."""
    time.sleep(.4); last = once()
    for _ in range(8):
        time.sleep(.15); now = once()
        if now and last and now[:7] == last[:7]: return now
        last = now
    return last
def send(kind, code, action, value=0, player=0):
    r = req("/api/v1/session/input/event", {"event": {"Player": player, "Device": 1, "Kind": kind, "Action": action, "Code": code, "Value": value}}); return [r] if "error" in r else []
def button(code, down, player=0): return send(1, code, 1 if down else 0, player=player)
def stick(x, y, right=False): return send(2, 202 if right else 200, 2, x) + send(2, 203 if right else 201, 2, y)
# The PlayStation's two button bytes, first byte high, 0 when held.
B = dict(Select=0x0100, L3=0x0200, R3=0x0400, Start=0x0800, Up=0x1000, Right=0x2000, Down=0x4000, Left=0x8000,
         L2=0x01, R2=0x02, L1=0x04, R1=0x08, Triangle=0x10, Circle=0x20, Cross=0x40, Square=0x80)
names = lambda v: [n for n, b in B.items() if not v & b]
def held(name, want, errors):
    got = read(); w = 0xFFFF
    for n in want: w &= ~B[n]
    note(name, bool(got) and got[2] == w and not errors, want=want, read=names(got[2]) if got else None, rows=["%04x" % v for v in got] if got else None, errors=errors[:2]); return got
def launch(title):
    g = req("/api/v1/games?q=" + urllib.request.quote(title)).get("games") or []
    if not g: note("library: " + title, False); return False
    v = req("/api/v1/session/launch", {"game_id": g[0]["id"], "target": "de25"}, timeout=400)
    note("launch: " + title, "error" not in v, state=v.get("state"), reply=json.dumps(v)[:400] if "error" in v else ""); return "error" not in v
def stop():
    req("/api/v1/session/stop", {"target": "de25"}, timeout=90)
    for _ in range(80):
        if req("/api/v1/session").get("state") == "idle": return
        time.sleep(.5)
def attach():
    s = req("/api/v1/session/input"); say(input=s)
    if not s.get("ready"): say(attach=req("/api/v1/session/input/attach", empty=True))
try:
    cli("core-install", PKG); cli("scan")
    if launch("FES Pad View"):
        got = None
        for _ in range(30):
            time.sleep(2); got = once()
            if got: break
        note("program runs", bool(got), rows=["%04x" % v for v in got] if got else None); attach(); time.sleep(1)
        a = read(); time.sleep(1); b = read(); note("counter moves", bool(a and b) and a[7] != b[7]); ident = a[1] if a else None; say(pad_id="%04x" % (ident or 0))
        if b:
            held("at rest", [], [])
            pads = [("pad bottom", 104, "Cross"), ("pad right", 105, "Circle"), ("pad left", 109, "Square"), ("pad top", 110, "Triangle"), ("D-pad up", 100, "Up"), ("D-pad down", 101, "Down"),
                    ("D-pad left", 102, "Left"), ("D-pad right", 103, "Right"), ("Start", 106, "Start"), ("Select", 107, "Select"), ("L", 111, "L1"), ("R", 112, "R1")]
            if ANALOG: pads += [("L2", 113, "L2"), ("R2", 114, "R2"), ("L3", 115, "L3"), ("R3", 116, "R3")]
            for n, c, w in pads: held(f"{n} reads {w}", [w], button(c, True)); held(f"{n} let go", [], button(c, False))
            e = button(104, True) + button(109, True); held("bottom and left together", ["Cross", "Square"], e); button(104, False); button(109, False)
            if ANALOG:
                F = 32767; digital = ident is not None and ident >> 8 == 0x41
                moves = [("right", F, 0, "Right"), ("left", -F, 0, "Left"), ("up", 0, -F, "Up"), ("down", 0, F, "Down")]
                def sticks(mode):
                    for n, x, y, w in moves:
                        e = stick(x, y); g = held(f"{mode}: left stick {n}", [w] if mode == "digital" else [], e)
                        if mode == "analog" and g: lx, ly = g[4] >> 8, g[4] & 255; note(f"analog: left stick {n} value", {"right": lx > 240, "left": lx < 16, "up": ly < 16, "down": ly > 240}[n], lx=lx, ly=ly)
                    stick(0, 0)
                    if mode == "digital":
                        e = stick(F, 0) + button(102, True); held("digital: D-pad left wins over stick right", ["Left"], e); button(102, False); stick(0, 0)
                        held("digital: stick a third right", [], stick(11000, 0)); stick(0, 0)
                    else:
                        for n, x, y, _ in moves:
                            g = held(f"analog: right stick {n}", [], stick(x, y, right=True))
                            if g: rx, ry = g[3] >> 8, g[3] & 255; note(f"analog: right stick {n} value", {"right": rx > 240, "left": rx < 16, "up": ry < 16, "down": ry > 240}[n], rx=rx, ry=ry)
                        stick(0, 0, right=True); held("analog: centred", [], [])
                sticks("digital" if digital else "analog")
                # The core switches the DualShock's mode on L3+R3 and Up, or Down.
                for c in (115, 116, 100 if digital else 101): button(c, True); time.sleep(.3)
                time.sleep(1)
                for c in (100, 101, 115, 116): button(c, False)
                time.sleep(1); g = read(); now = g[1] >> 8 if g else 0; note("L3, R3 and D-pad switch the pad's mode", now == (0x73 if digital else 0x41), before="%04x" % ident, after="%02x" % now)
                if now in (0x41, 0x73): sticks("digital" if now == 0x41 else "analog")
            e = button(104, True, player=1); g = read(); note("pad 2 bottom reads Cross on port 2 only", bool(g) and g[6] == 0xFFFF & ~B["Cross"] and g[2] == 0xFFFF, rows=["%04x" % v for v in g] if g else None, errors=e[:1]); button(104, False, player=1)
        stop(); time.sleep(4)
    if launch("Point Blank"):
        seen = set()
        for i in range(8):
            time.sleep(6); p = frame(f"game-{i}"); d, w, h = padread.rgb(p)
            if max(d) > 60: seen.add(hash(d))
            if i == 4: attach(); button(106, True); time.sleep(.2); button(106, False)
        note("a real game draws a moving picture", len(seen) >= 3, different=len(seen)); stop()
except Exception as e: note("script", False, error=f"{type(e).__name__}: {e}"[:500])
finally:
    (OUT / "messages.txt").write_text(kssh("tail -n 300 /run/fogcast/software/supervisor.log")); stop()
say(done=True, checks=len(table), failed=bad); sys.exit(1 if bad else 0)
