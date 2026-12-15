"""The room recording, faster: its baseline, its checks and its times
(docs/rooms/ROOM_SPEED_HANDOFF.md). Nothing here may change what is heard, so every step is
held against outputs saved before the first edit.

    uv run python scripts/rooms/room_speed.py save              # the baseline (before any edit)
    uv run python scripts/rooms/room_speed.py takes NAME        # play the parts again -> NAME/takes
    uv run python scripts/rooms/room_speed.py small NAME        # the small scene's responses
    uv run python scripts/rooms/room_speed.py serenade NAME     # the Serenade's responses
    uv run python scripts/rooms/room_speed.py record NAME       # the recording, old and new

-> reports/rooms/speed/: `baseline/` (the Serenade's takes, its two scenes' responses as the
cache held them, the small scene's), `<NAME>/` (a run's outputs and `times.json`), and
`listen/` (the recording old against new, both at -20 LUFS).

The scenes: the Serenade's (scripts/rooms/serenade.py: five players' four channels, three
pairs, in the detailed room and the basic one) and a small one (the first violin alone, the
middle pair). A run never reads or writes the responses' cache (cache/rooms/responses/ keeps
the newest 24 files: a study must not push a recording's out), and never touches
reports/rooms/serenade/.
"""

from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path

import numpy as np
import serenade as piece
import soundfile as sf

from tutti.core.common import FS, LUFS_TARGET, REPO
from tutti.rooms import ensemble as en
from tutti.rooms import measures
from tutti.rooms import scene as sc

OUT = REPO / "reports" / "rooms" / "speed"
BASE = OUT / "baseline"
ROOMS = piece.ROOMS  # detailed (the field), basic
SMALL_PART = "vn1"
OCTAVES_HZ = (63.0, 125.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0, 16000.0)


def stamp(t0: float):
    lines = []

    def log(line: str) -> None:
        lines.append((time.perf_counter() - t0, line))
        print(f"[{time.perf_counter() - t0:7.1f} s] {line}", flush=True)

    return log, lines


def steps(lines: list) -> dict[str, float]:
    """Each step's time from a render's log: its first line to its `done` line."""
    first, out = {}, {}
    for t, line in lines:
        name = line.split(":")[0]
        if line.split(":", 1)[-1].strip().startswith("done in"):
            if name in first:
                out[name] = round(t - first.pop(name), 2)
            continue
        head = name.rsplit(" ", 1)[0]  # "traced field 3/5" -> "traced field"
        first.setdefault(head, t)
    return out


# ---- the scenes ---------------------------------------------------------------------------


def laid(folder: Path) -> dict[str, np.ndarray]:
    """A folder's takes at their places in the score's time (`ensemble.takes` without
    playing anything)."""
    starts = json.loads((folder / "starts.json").read_text(encoding="utf-8"))
    out = {}
    for part in piece.PARTS:
        x, fs = sf.read(folder / f"{part}_wxyz.wav", dtype="float64")
        assert fs == FS and x.shape[1] == 4, (fs, x.shape)
        out[part] = (starts[part], x.T)
    first = min(t for t, _ in out.values())
    n = max(int(round((t - first) * FS)) + x.shape[1] for t, x in out.values())
    placed = {}
    for part, (t, x) in out.items():
        k = int(round((t - first) * FS))
        placed[part] = np.pad(x, ((0, 0), (k, n - k - x.shape[1])))
    return placed


def serenade_scene(room: str, placed: dict | None = None) -> sc.Scene:
    """The Serenade's scene (silent players when no takes are given: the responses and their
    key depend on the places alone)."""
    if placed is None:
        placed = {p: np.zeros((4, 8)) for p in piece.PARTS}
    return sc.Scene(
        f"serenade_{room}",
        {"preset": piece.ROOM},
        en.sources(placed, piece.PARTS, piece.SEATS),
        piece.mics(),
        ism_s=piece.ISM_S,
        field=ROOMS[room],
    )


def small_scene(room: str) -> sc.Scene:
    """The first violin alone and the middle pair."""
    placed = {SMALL_PART: np.zeros((4, 8))}
    parts = {SMALL_PART: piece.PARTS[SMALL_PART]}
    mics = [m for m in piece.mics() if m.name.startswith("mid")]
    return sc.Scene(
        f"small_{room}",
        {"preset": piece.ROOM},
        en.sources(placed, parts, piece.SEATS),
        mics,
        ism_s=piece.ISM_S,
        field=ROOMS[room],
    )


def cache_path(scene: sc.Scene) -> Path:
    places, patterns, seeds, _ = sc._parts(scene)
    kw = {"ism_s": scene.ism_s, "length_s": scene.tail_s, "wave": None}
    key = sc._key(scene, scene.built(), places, patterns, seeds, sc._room_mics(scene), kw)
    return sc.RESPONSES / f"{key}.npy"


def fresh(scene: sc.Scene, log=None) -> np.ndarray:
    """A scene's responses computed now (`scene.responses` without its cache), float64."""
    places, patterns, seeds, _ = sc._parts(scene)
    directivity = patterns if any(p is not None for p in patterns) else None
    return sc.room_responses(
        scene.built(), places, sc._room_mics(scene), scene.fs,
        seeds=seeds, directivity=directivity, field=scene.field, log=log,
        ism_s=scene.ism_s, length_s=scene.tail_s, wave=None,
    )[:, :, 0, :]  # fmt: skip


# ---- comparing ----------------------------------------------------------------------------


def apart_db(a: np.ndarray, b: np.ndarray) -> dict:
    """Two sets of responses (sources, mics, n) against each other: the largest difference
    re the largest sample, the whole difference's energy re the whole's, and the worst
    (source, mic) pair's, dB."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.shape != b.shape:
        return {"shapes": [list(a.shape), list(b.shape)]}
    d = a - b

    def db(x, ref):
        return float(10 * np.log10(max(x, 1e-300) / max(ref, 1e-300)))

    pair = (d**2).sum(-1) / np.maximum((b**2).sum(-1), 1e-300)
    return {
        "peak_db": round(db(np.max(np.abs(d)) ** 2, np.max(np.abs(b)) ** 2), 1),
        "energy_db": round(db((d**2).sum(), (b**2).sum()), 1),
        "worst_pair_db": round(float(10 * np.log10(max(pair.max(), 1e-300))), 1),
        "same": bool(np.array_equal(a, b)),
    }


def same_takes(a: Path, b: Path) -> dict:
    """Two folders' takes, by samples."""
    out = {}
    for part in piece.PARTS:
        for name in (f"{part}.wav", f"{part}_wxyz.wav"):
            x, _ = sf.read(a / name, dtype="float32")
            y, _ = sf.read(b / name, dtype="float32")
            out[name] = bool(x.shape == y.shape and np.array_equal(x, y))
    sa = json.loads((a / "starts.json").read_text(encoding="utf-8"))
    sb = json.loads((b / "starts.json").read_text(encoding="utf-8"))
    out["starts.json"] = sa == sb
    return out


def octave_db(x: np.ndarray) -> list[float]:
    """A file's level per octave band (both channels), dB re full scale."""
    spec = np.abs(np.fft.rfft(x, axis=0)) ** 2
    f = np.fft.rfftfreq(len(x), 1.0 / FS)
    out = []
    for c in OCTAVES_HZ:
        sel = (f >= c / np.sqrt(2)) & (f < c * np.sqrt(2))
        out.append(round(float(10 * np.log10(max(spec[sel].sum() / len(x) ** 2, 1e-300))), 2))
    return out


def room_measures(h: np.ndarray, scene: sc.Scene, rows: list) -> dict:
    """T30, EDT and C80 per band at the middle pair and the far pair: each player's omni
    channel to each of the pair's two (omni) microphones, the median over those responses."""
    names = [m.name for m in scene.mics]
    out = {}
    for pair in ("mid", "far"):
        got = {"t30_s": [], "edt_s": [], "c80_db": []}
        for k, (_, ci) in enumerate(rows):
            if ci != 0:
                continue
            for side in ("L", "R"):
                if f"{pair}_{side}" not in names:
                    continue
                m = measures.measures(h[k, names.index(f"{pair}_{side}")], scene.fs, OCTAVES_HZ)
                for key in got:
                    got[key].append(m[key])
        if got["t30_s"]:
            out[pair] = {k: np.round(np.nanmedian(v, axis=0), 3).tolist() for k, v in got.items()}
    return out


# ---- the commands -------------------------------------------------------------------------


def save() -> None:
    """The baseline: the Serenade's takes and its two scenes' responses out of the cache."""
    BASE.mkdir(parents=True, exist_ok=True)
    takes = piece.OUT / "takes"
    (BASE / "takes").mkdir(exist_ok=True)
    for f in sorted(takes.iterdir()):
        if not (BASE / "takes" / f.name).exists():
            shutil.copy2(f, BASE / "takes" / f.name)
    for f in ("serenade_mid_detailed.wav", "render.json"):
        if not (BASE / f).exists():
            shutil.copy2(piece.OUT / f, BASE / f)
    note = {"takes": sorted(f.name for f in (BASE / "takes").iterdir()), "responses": {}}
    for room in ROOMS:
        path = cache_path(serenade_scene(room))
        to = BASE / f"serenade_{room}.npz"
        if not path.exists() and not to.exists():
            raise SystemExit(f"the Serenade's {room} responses are not in the cache: {path.name}")
        if not to.exists():
            np.savez(to, h=np.load(path))
        h = np.load(to)["h"]
        note["responses"][room] = {"key": path.stem, "shape": list(h.shape), "dtype": str(h.dtype)}
        print(f"{room}: {path.name} -> {to.name} {h.shape} {h.dtype}")
    (BASE / "baseline.json").write_text(
        json.dumps(note, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


def takes(name: str, jobs: int | None) -> None:
    """Play the five parts again into `<name>/takes` and hold them against the baseline's."""
    folder = OUT / name / "takes"
    t0 = time.perf_counter()
    log, lines = stamp(t0)
    kw = {} if jobs is None else {"jobs": jobs}
    en.takes(piece.SCORE, piece.PARTS, folder, fresh=True, log=log, **kw)
    seconds = time.perf_counter() - t0
    same = same_takes(folder, BASE / "takes")
    result = {"seconds": round(seconds, 1), "jobs": jobs, "same_as_baseline": same}
    result["log"] = [line for _, line in lines]
    _times(name, "takes", result)
    print(json.dumps({k: v for k, v in result.items() if k != "log"}, indent=2))


def responses(name: str, which: str, rooms: list[str], baseline: bool) -> None:
    """A scene's responses computed now, timed step by step, held against the baseline's (or
    saved as it: the small scene has none in the cache)."""
    for room in rooms:
        scene = small_scene(room) if which == "small" else serenade_scene(room)
        t0 = time.perf_counter()
        log, lines = stamp(t0)
        h = fresh(scene, log)
        seconds = time.perf_counter() - t0
        result = {"seconds": round(seconds, 1), "steps": steps(lines), "shape": list(h.shape)}
        to = BASE / f"{which}_{room}.npz"
        if baseline:
            if to.exists():  # the old code again: is the baseline its own to the bit?
                base = np.load(to)["h"]
                result["against_baseline"] = apart_db(h.astype(base.dtype), base)
            else:
                np.savez(to, h=h)
                result["saved"] = to.name
        else:
            base = np.load(to)["h"]
            as_kept = h.astype(base.dtype)  # the cache keeps float32
            result["against_baseline"] = apart_db(as_kept, base)
            (OUT / name).mkdir(parents=True, exist_ok=True)
            np.savez(OUT / name / f"{which}_{room}.npz", h=as_kept)
        _times(name, f"{which}_{room}", result)
        print(json.dumps(result, indent=2))


def record(name: str) -> None:
    """The recording (`serenade_mid_detailed`) from `<name>`'s responses beside the
    baseline's: the files old and new at -20 LUFS, each player's level at each microphone,
    the room's measures and the files' octave bands, old against new."""
    import pyloudnorm

    placed = laid(BASE / "takes")
    listen = OUT / "listen"
    listen.mkdir(parents=True, exist_ok=True)
    result = {}
    for room, pair in (("detailed", "mid"),):
        scene = serenade_scene(room, placed)
        _, _, _, rows = sc._parts(scene)
        names = [m.name for m in scene.mics]
        sides = {}
        for side, path in (("old", BASE), ("new", OUT / name)):
            h = np.load(path / f"serenade_{room}.npz")["h"]
            n = max(s.signal.shape[1] for s in scene.sources) + h.shape[-1]
            p = np.zeros((len(scene.sources), len(scene.mics), n))
            for k, (si, ci) in enumerate(rows):
                for mi in range(len(scene.mics)):
                    p[si, mi] += sc._fftconv(scene.sources[si].signal[ci], h[k, mi], n)
            idx = [names.index(f"{pair}_L"), names.index(f"{pair}_R")]
            mix = sc.stereo(p[:, idx].sum(0), [scene.mics[i] for i in idx])
            lufs = pyloudnorm.Meter(FS).integrated_loudness(mix)
            g = 10.0 ** ((LUFS_TARGET - lufs) / 20.0)
            file = listen / f"serenade_{pair}_{room}_{side}.wav"
            sf.write(file, (g * mix).astype(np.float32), FS, subtype="FLOAT")
            sides[side] = {
                "mix": g * mix,
                "gain_db": round(float(20 * np.log10(g)), 3),
                "levels": {
                    m.name: {
                        s.name: round(sc.level_db_spl(p[si, mi]), 2)
                        for si, s in enumerate(scene.sources)
                    }
                    for mi, m in enumerate(scene.mics)
                },
                "octaves_db": octave_db(g * mix),
                "measures": room_measures(h, scene, rows),
            }
        old, new = sides["old"], sides["new"]
        d = new["mix"] - old["mix"]
        levels = [
            new["levels"][m][s] - old["levels"][m][s]
            for m in old["levels"]
            for s in old["levels"][m]
        ]
        gap = {}
        for p_ in old["measures"]:
            gap[p_] = {
                k: np.round(
                    np.array(new["measures"][p_][k]) - np.array(old["measures"][p_][k]), 3
                ).tolist()
                for k in old["measures"][p_]
            }
        result[f"{pair}_{room}"] = {
            "difference_re_file_db": round(
                float(10 * np.log10(max((d**2).sum(), 1e-300) / (old["mix"] ** 2).sum())), 1
            ),
            "gain_db": [old["gain_db"], new["gain_db"]],
            "levels_largest_change_db": round(float(np.max(np.abs(levels))), 3),
            "octaves_db": {"hz": list(OCTAVES_HZ), "old": old["octaves_db"]},
            "octaves_change_db": np.round(
                np.array(new["octaves_db"]) - np.array(old["octaves_db"]), 3
            ).tolist(),
            "measures_old": old["measures"],
            "measures_change": gap,
        }
        # the baseline's file is the recording itself, to the sample
        kept, _ = sf.read(BASE / f"serenade_{pair}_{room}.wav", dtype="float32")
        again, _ = sf.read(listen / f"serenade_{pair}_{room}_old.wav", dtype="float32")
        result[f"{pair}_{room}"]["old_is_the_recording"] = bool(
            kept.shape == again.shape and np.array_equal(kept, again)
        )
    _times(name, "record", result)
    print(json.dumps(result, indent=2))


def _times(name: str, key: str, result: dict) -> None:
    path = OUT / name / "times.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    data[key] = result
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("save", "takes", "small", "serenade", "record"))
    ap.add_argument("name", nargs="?", default="run")
    ap.add_argument("--jobs", type=int, default=None, help="takes: parts side by side")
    ap.add_argument("--rooms", default="detailed,basic")
    ap.add_argument("--baseline", action="store_true", help="small: save it as the baseline")
    args = ap.parse_args()
    rooms = args.rooms.split(",")
    if args.what == "save":
        save()
    elif args.what == "takes":
        takes(args.name, args.jobs)
    elif args.what in ("small", "serenade"):
        responses(args.name, args.what, rooms, args.baseline)
    else:
        record(args.name)


if __name__ == "__main__":
    main()
