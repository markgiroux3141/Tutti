"""The low end against two hornists, with the low register's embouchure adopted: B1 to F4 held
at mf through the even player (the config as written), each tone's harmonics re its own power
in 300-1500 Hz, ours less Iowa's and less the Philharmonia hornist's, pooled by the harmonic's
frequency in third octaves; beside it the one-width fit's own numbers (tone_scan_iowa_mf.json,
tone_scan_phil_mf.json). Writes reports/brass/horn/notes/tone_scan_adopted_mf.json."""

import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))
N = ROOT / "reports" / "brass" / "horn" / "notes"
PHIL = ROOT / "real instrument samples" / "Philharmonia french horn" / "french horn"
NAMES = ("C", "Cs", "D", "Ds", "E", "F", "Fs", "G", "Gs", "A", "As", "B")
NOTES = tuple(range(35, 66))
NH = 24


def job(m):
    from tutti.brass import horn_player as hp
    from tutti.brass.brass import FS_SIM, hz
    from tutti.brass.trumpet_player import LineNote
    from tutti.core import reference as ref

    hp.lab.use_lip("horn")
    sim = hp.play([LineNote(m, 0.2, 1.4, False, 0.5)], "normal", hp.PLAIN, 1, seconds=1.9)
    y = np.asarray(sim["radiated"])[int(0.7 * FS_SIM) : int(1.5 * FS_SIM)]
    t = ref.tone(y, FS_SIM, hz(m))
    return m, float(t.f0_hz), [float(v) for v in t.harmonics_db[:NH]]


def norm(f0, h):
    h = np.array(h, float)
    f = f0 * np.arange(1, h.size + 1)
    mid = (f >= 300) & (f <= 1500)
    return f, h - 10 * np.log10(np.sum(10 ** (h[mid] / 10)))


def phil_tone(m):
    import soundfile as sf

    from tutti.brass.brass import hz
    from tutti.core import reference as ref

    name = f"{NAMES[m % 12]}{m // 12 - 1}"
    for dur in ("15", "1"):
        f = PHIL / f"french-horn_{name}_{dur}_mezzo-forte_normal.mp3"
        if f.exists():
            break
    else:
        return None
    x, fs = sf.read(f)
    x = x.mean(axis=1) if x.ndim > 1 else x
    n = int(0.02 * fs)
    env = np.sqrt(np.convolve(x * x, np.ones(n) / n, "same"))
    on = np.flatnonzero(env > env.max() * 10 ** (-12 / 20))
    a, b = on[0], on[-1]
    a, b = a + int(0.25 * (b - a)), b - int(0.2 * (b - a))
    if b - a < 0.3 * fs:
        return None
    t = ref.tone(x[a:b], float(fs), hz(m))
    return None if abs(1200 * math.log2(t.f0_hz / hz(m))) > 70 else t


def bins(pts):
    edges = 50 * 2 ** (np.arange(0, 22) / 3)
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:], strict=True):
        q = [p for p in pts if lo <= p["hz"] < hi]
        if not q:
            continue
        d = [p["d"] for p in q]
        d1 = [p["d"] for p in q if p["h"] == 1]
        rows.append({"lo_hz": round(float(lo)), "hi_hz": round(float(hi)), "n": len(q),
                     "median_db": round(float(np.median(d)), 1),
                     "h1_db": round(float(np.median(d1)), 1) if d1 else None})  # fmt: skip
    return rows


if __name__ == "__main__":
    from tutti.brass import horn_lab as lab

    lab.use_lip("horn")
    iowa = lab.iowa("mf")
    with ProcessPoolExecutor(14) as ex:
        ours = {m: (f0, h) for m, f0, h in ex.map(job, NOTES)}
    out = {"ours": {str(m): {"f0_hz": ours[m][0], "h_db": ours[m][1]} for m in NOTES}}
    for who, tone_of in (("iowa", iowa.get), ("phil", phil_tone)):
        pts = []
        for m in NOTES:
            t = tone_of(m)
            if t is None:
                continue
            fo, ho = norm(*ours[m])
            _fi, hi = norm(float(t.f0_hz), list(t.harmonics_db[:NH]))
            for k in range(min(ho.size, hi.size)):
                if fo[k] < 6000:
                    pts.append({"midi": m, "h": k + 1, "hz": round(float(fo[k]), 1),
                                "d": round(float(ho[k] - hi[k]), 1)})  # fmt: skip
        out[who] = bins(pts)
        old = json.loads((N / f"tone_scan_{who}_mf.json").read_text(encoding="utf-8"))["bins"]
        key = "median_db" if who == "iowa" else "ours_phil_db"
        was = {r["lo_hz"]: r for r in old}
        print(f"ours - {who} at mf by the harmonic's frequency: adopted (one width), and the "
              "fundamentals alone")  # fmt: skip
        for r in out[who]:
            if r["lo_hz"] > 520:
                break
            w = was.get(r["lo_hz"], {})
            print(f"  {r['lo_hz']:4d}-{r['hi_hz']:4d} Hz: {r['median_db']:+6.1f} "
                  f"({w.get(key)}) | h1 {r['h1_db']} ({w.get('h1_db')}) n {r['n']}")  # fmt: skip
    # each note's fundamental re its strongest harmonic, ours and Iowa's
    print("the fundamental re the strongest harmonic at mf, ours / Iowa's / the Philharmonia's")
    for m in range(35, 56):
        h = np.array(ours[m][1])
        row = [round(float(h[0] - h.max()))]
        for tone_of in (iowa.get, phil_tone):
            t = tone_of(m)
            h1 = None if t is None else float(t.harmonics_db[0] - max(t.harmonics_db[:NH]))
            row.append(None if h1 is None else round(h1))
        print(f"  {m}: {row}")
        out.setdefault("h1_re_strongest", {})[str(m)] = row
    (N / "tone_scan_adopted_mf.json").write_text(json.dumps(out, indent=1), encoding="utf-8",
                                                 newline="\n")  # fmt: skip
