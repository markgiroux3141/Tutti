"""The join's listening set: each phrase through the player on the one-width fit (``_before``)
and on the adopted fit (``_adopted``), dry and in the plate, each phrase's files at one
loudness.

    python join_listen.py render [before adopted]   -> reports/brass/horn/lowlip/join/work/
    python join_listen.py build                     -> .../lowlip/join/listen/, join/listen.json
"""

# ruff: noqa: I001 (join_lib puts scripts/brass on the path: it is imported first)
import json
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

import join_lib as jl
import numpy as np

import horn_notes as hn  # noqa: E402
import horn_phrases as ph  # noqa: E402
from tutti.brass import horn_player as hp  # noqa: E402

R = jl.ROOT / "reports" / "brass" / "horn" / "lowlip" / "join"
WORK, OUT = R / "work", R / "listen"
WHAT = {
    "join_steps": "every semitone G#2 to G3 and back, tongued, mf",
    "join_steps_soft": "the same at p",
    "join_steps_loud": "the same at f",
    "join_steps_slur": "the same slurred, mf",
    "join_scale": "the B flat scale F2 to A#3 and back, tongued, mf",
    "join_scale_slur": "the same slurred",
    "join_arp_slur": "lip slurs across the join: A#2 F3 A#3 F3 A#2, then F2 C3 F3 C3 F2",
    "low_line": "an invented low line, slurred pairs and long notes, mf",
}
FITS = {"before": "narrow", "adopted": "adopted"}
SAY = {
    "before": "one width for every note; the slur rules of 2026-12-16 on",
    "adopted": "the low register's embouchure; the slur rules of 2026-12-16 on",
}


def _job(args):
    tag, name = args
    jl.use(FITS[tag])
    line = ph.PHRASES[name]
    habits = hp.Habits()
    sim = hp.play(line, "normal", habits, 1)
    info = hn.write(f"{name}_{tag}", sim["radiated"], out=WORK)
    info["notes"] = ph.screen(sim, hp.tp.timed(line, habits, 1))
    return info


def render(tags) -> None:
    jl.lab.ready(hp.geo_of("normal"), hp.rad_of("normal"), workers=4)
    jobs = [(t, p) for t in tags for p in WHAT]
    with ProcessPoolExecutor(min(14, len(jobs))) as ex:
        infos = list(ex.map(_job, jobs))
    f = R / "work.json"
    try:
        old = json.loads(f.read_text(encoding="utf-8"))
    except FileNotFoundError:
        old = []
    new = {i["take"] for i in infos}
    f.write_text(json.dumps([i for i in old if i["take"] not in new] + infos, indent=1,
                            default=float), encoding="utf-8", newline="\n")  # fmt: skip
    for i in infos:
        bad = [r for r in i["notes"] if not r["speaks"] or abs(r["cents"]) > 40
               or (r["cyc_sd_db"] > 0.5 and not r.get("short")) or r["alt_db"] > 0.5]  # fmt: skip
        print(f"{i['take']}: {i['seconds']} s, {len(i['notes'])} notes, {len(bad)} flagged "
              f"{bad}", flush=True)  # fmt: skip
        print("   cents", [None if r["cents"] is None else round(r["cents"]) for r in i["notes"]])


def lufs(path) -> float:
    import pyloudnorm
    import soundfile as sf

    x, fs = sf.read(path)
    return float(pyloudnorm.Meter(fs).integrated_loudness(x))


def build() -> None:
    import soundfile as sf

    if OUT.exists() and any(OUT.glob("*.wav")):
        raise SystemExit(f"{OUT} has files: a set that may have been heard is not written over")
    OUT.mkdir(parents=True, exist_ok=True)
    work = json.loads((R / "work.json").read_text(encoding="utf-8"))
    screen = []
    for name, what in WHAT.items():
        for plate in ("", "_plate"):
            files = {}
            for tag in FITS:
                files[tag] = OUT / f"{name}_{tag}{plate}.wav"
                shutil.copy2(WORK / f"{name}_{tag}{plate}.wav", files[tag])
            ls = {t: lufs(f) for t, f in files.items()}
            low = min(ls.values())
            lowered = {}
            for t, f in files.items():
                if ls[t] - low > 0.1:
                    x, fs = sf.read(f)
                    sf.write(f, x * 10 ** (-(ls[t] - low) / 20), fs, subtype=sf.info(f).subtype)
                    lowered[t] = round(ls[t] - low, 2)
            ls = {t: lufs(f) for t, f in files.items()}
            peak = max(float(np.abs(sf.read(f)[0]).max()) for f in files.values())
            print(f"{name}{plate}: " + ", ".join(f"{t} {v:.2f} LUFS" for t, v in ls.items())
                  + f" | peak {peak:.3f} | lowered {lowered or 'none'}")  # fmt: skip
            if not plate:
                for t, f in files.items():
                    notes = [i for i in work if i["take"] == f"{name}_{t}"][-1]["notes"]
                    screen.append({"take": f.stem, "what": f"{what} ({SAY[t]})",
                                   "lufs": round(ls[t], 2), "lowered_db": lowered.get(t),
                                   "notes": notes})  # fmt: skip
    (R / "listen.json").write_text(json.dumps(screen, indent=1, default=float), encoding="utf-8",
                                   newline="\n")  # fmt: skip
    print("wrote", len(list(OUT.glob("*.wav"))), "files")


if __name__ == "__main__":
    if sys.argv[1] == "render":
        render(sys.argv[2:] or list(FITS))
    else:
        build()
