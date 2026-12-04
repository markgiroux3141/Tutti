"""One-time import of the orchestral instruments from VST Experiments (the ``varimu`` repo).

Kept as the record of how every file got here (docs/port/PORT_MANIFEST.md is its output). It
copies the instruments' Python, scripts, tests, Rust engines, configs, data, docs and tracked
reports from a VST Experiments checkout into this repo's layout and rewrites what names them:

- imports (by the syntax tree): ``varimu.woodwind.trumpet`` -> ``tutti.brass.trumpet``, relative
  imports made absolute, ``varimu.invented.common`` -> ``tutti.core.common``, ...;
- dotted names and repo paths in code, docstrings and docs (one longest-match pass, so nothing
  is mapped twice), tuple paths (``"reports" / "violin"``), the depth of ``parents[k]`` for files
  that moved deeper, a script's ``ROOT / "scripts"`` to its family's folder;
- relative Markdown links, re-pointed at the moved file, or at the source commit on GitHub when
  the target stayed behind;
- the Rust engines' Python entry points (``circuitsim.flute_run`` -> ``tutti_engines.flute_run``).

Hand edits made after the import (the engines' crates and bindings, ``tutti/core/engines.py``,
``plate_response``'s data file, the constants ``bor.py`` imported) are listed in the manifest.
Re-running it overwrites those files: run it only into a fresh tree, or with ``--only`` for one
file that was missed. ``--untracked`` copies the git-ignored material (reference recordings,
caches, the chosen renders), skipping what is already there.

    uv run python tools/port_from_varimu.py --src "D:/Claude Code Projects/VST Experiments"
"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import hashlib
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
from pathlib import Path

DST = Path(__file__).resolve().parents[1]
GITHUB = "https://github.com/markgiroux3141/VST-Experiments"

# --- What moves where -------------------------------------------------------------------------

BRASS_MODULES = {
    "bell",
    "brass",
    "impedance",
    "lip_analysis",
    "lip_soft",
    "lips",
    "radiation",
    "steepen",
    "trumpet",
    "trumpet_lab",
    "trumpet_player",
    "trumpet_tension",
    "tuba",
}
CORE_MODULES = {"reference"}  # varimu/woodwind/reference.py: the reference recordings, shared

PACKAGES = {  # old package dir -> new package dir
    "varimu/woodwind": "tutti/woodwind",
    "varimu/violin": "tutti/strings/violin",
    "varimu/voice": "tutti/voice",
    "varimu/performance": "tutti/performance",
}
SINGLE_MODULES = {
    "varimu/invented/common.py": "tutti/core/common.py",
    "varimu/mics/bor.py": "tutti/acoustics/bor.py",
}
MODULE_ALIASES = {"varimu.sim.fast": "tutti.core.engines"}  # replaced, not copied

LEFT_BEHIND = {
    "scripts/oboe_room.py": "the oboe through the room engine and a KM 84 chain (needs varimu.rooms, "
    "varimu.circuit: the room port, OS3)",
}
EXTRA_SCRIPTS = ["scripts/digitize_ft1999_fig1.py"]

DOCS = {
    "woodwind": [
        "WOODWIND_PLAN.md",
        "FLUTE_PLAN.md",
        "CLARINET_DEPTH_HANDOFF.md",
        "CLARINET_DEPTH_PLAN.md",
        "CLARINET_MEASUREMENTS_PLAN.md",
        "LISTENING_PLAYER_HANDOFF.md",
        "LISTENING_PLAYER_HANDOFF_2.md",
        "OBOE_CONTACT_SWEEP_HANDOFF.md",
        "OBOE_DEPTH_HANDOFF.md",
        "OBOE_DEPTH_PLAN.md",
        "OBOE_LIPS_HANDOFF.md",
        "OBOE_RADIATION_HANDOFF.md",
        "OBOE_REED_PHYSICS_HANDOFF.md",
        "OBOE_SOURCE_HANDOFF.md",
        "DIFFERENTIABLE_TUNING_PLAN.md",
    ],
    "brass": ["BRASS_PLAN.md", "TRUMPET_PLAN.md", "TRUMPET_HANDOFF.md"],
    "strings": [
        "VIOLIN_PLAN.md",
        "VIOLIN_HANDOFF.md",
        "VIOLIN_SOFT_HANDOFF.md",
        "BOWED_STRINGS_PLAN.md",
        "HARP_PLAN.md",
    ],
    "voice": ["VOICE_PLAN.md"],
    "orchestration": ["ORCHESTRATION_PLAN.md", "SCORES_PLAN.md", "CONDUCTING_PLAN.md"],
    "port": ["ORCHESTRA_REPO_PLAN.md"],
}
DOC_DIRS = {"docs/fable": "docs/fable", "docs/orchestration_mockups": "docs/orchestration/mockups"}

DATASHEETS = [
    "almeida_2002_fig10",
    "almeida_2007",
    "almeida_2007_fig13",
    "almeida_2016",
    "almeida_2016_fig7",
    "dalmont_2003",
    "dalmont_2003_fig8",
    "matteoli_2022_be994",
    "matteoli_2022_be994_impedance",
    "vergez_2003_fig12",
    "fletcher_tarnopolsky_1999_fig1",
    "fletcher_tarnopolsky_1999",
]

RUST = {
    "crates/circuitsim/src/woodwind.rs": "crates/tutti-woodwind/src/reeds.rs",
    "crates/circuitsim/src/flute.rs": "crates/tutti-woodwind/src/flute.rs",
    "crates/circuitsim/src/brass.rs": "crates/tutti-brass/src/brass.rs",
}
RUST_TEXT_ONLY = {"crates/circuitsim/src/python.rs": "crates/tutti-py/src/lib.rs"}
ENGINE_FUNCS = ("flute_run", "single_reed_run", "double_reed_run", "brass_run", "brass_tube")

TEXT_SUFFIXES = {".py", ".md", ".rs", ".yaml", ".yml", ".toml", ".txt", ".html"}


def script_family(name: str) -> str | None:
    n = name.removeprefix("scripts/")
    if n.startswith("trumpet_diag/"):
        return "brass"
    base = n.rsplit("/", 1)[-1]
    if base.startswith(("trumpet", "tuba", "digitize_be994", "digitize_ft1999")):
        return "brass"
    if base.startswith("violin"):
        return "strings"
    if base.startswith("voice"):
        return "voice"
    return "woodwind"


def test_family(name: str) -> str:
    base = name.rsplit("/", 1)[-1]
    if base.startswith(("test_trumpet", "test_tuba", "test_bell", "test_steepen")):
        return "brass"
    if base.startswith("test_violin"):
        return "strings"
    if base.startswith("test_voice"):
        return "voice"
    if base.startswith(("test_performance", "test_articulation")):
        return "performance"
    return "woodwind"


def map_path(old: str) -> str | None:
    """A repo-relative path (``/``) in VST Experiments -> its path here, None if it stays."""
    if old in SINGLE_MODULES:
        return SINGLE_MODULES[old]
    if old in RUST:
        return RUST[old]
    if old in RUST_TEXT_ONLY:
        return RUST_TEXT_ONLY[old]
    if old in LEFT_BEHIND:
        return None
    for o, n in PACKAGES.items():
        if old == o or old.startswith(o + "/"):
            rest = old[len(o) :]
            if o == "varimu/woodwind" and rest.count("/") == 1 and rest.endswith(".py"):
                stem = rest[1:-3]
                if stem in BRASS_MODULES:
                    return f"tutti/brass{rest}"
                if stem in CORE_MODULES:
                    return f"tutti/core{rest}"
            return n + rest
    if old.startswith("scripts/") and old.endswith(".py"):
        return f"scripts/{script_family(old)}/{old.removeprefix('scripts/')}"
    if re.fullmatch(r"tests/test_\w+\.py", old):
        return f"tests/{test_family(old)}/{old.removeprefix('tests/')}"
    for fam, names in DOCS.items():
        for n in names:
            if old == f"docs/{n}":
                return f"docs/{fam}/{n}"
    for o, n in DOC_DIRS.items():
        if old == o or old.startswith(o + "/"):
            return n + old[len(o) :]
    m = re.fullmatch(r"config/woodwind/(trumpet[\w.]*)", old)
    if m:
        return f"config/brass/{m[1]}"
    if old == "config/woodwind" or old.startswith("config/woodwind/"):
        return old
    if old == "config/violin" or old.startswith("config/violin/"):
        return "config/strings/violin" + old[len("config/violin") :]
    m = re.fullmatch(r"reports/woodwind/((?:trumpet|tuba)[^/]*)(/.*)?", old)
    if m:
        return f"reports/brass/{m[1]}{m[2] or ''}"
    if old == "reports/violin" or old.startswith("reports/violin/"):
        return "reports/strings/violin" + old[len("reports/violin") :]
    if old.startswith(("reports/woodwind", "reports/voice", "data/scores")):
        return old
    m = re.fullmatch(r"cache/woodwind/((?:trumpet|tuba|bell)[^/]*)(/.*)?", old)
    if m:
        return f"cache/brass/{m[1]}{m[2] or ''}"
    if old.startswith(("cache/woodwind", "cache/voice")):
        return old
    if old == "cache/violin" or old.startswith("cache/violin/"):
        return "cache/strings/violin" + old[len("cache/violin") :]
    if old.startswith("data/datasheets/"):
        stem = old.removeprefix("data/datasheets/").split(".")[0]
        if stem in DATASHEETS:
            return old
    if old == "cache/drums/emt140_t2.5_96000.npy":
        return "data/impulse_responses/emt140_t2.5_96000.npy"
    return None


# Path prefixes rewritten in text (besides every copied file's own path). A stem entry matches
# a longer name too (reports/woodwind/trumpet -> reports/woodwind/trumpet_pieces).
TEXT_PREFIXES = (
    [
        ("varimu/woodwind/depth/", "tutti/woodwind/depth/", False),
        ("varimu/woodwind/fable/", "tutti/woodwind/fable/", False),
        ("varimu/woodwind/", "tutti/woodwind/", False),
        ("varimu/violin/", "tutti/strings/violin/", False),
        ("varimu/voice/", "tutti/voice/", False),
        ("varimu/performance/", "tutti/performance/", False),
        ("varimu/woodwind", "tutti/woodwind", False),
        ("varimu/violin", "tutti/strings/violin", False),
        ("varimu/voice", "tutti/voice", False),
        ("varimu/performance", "tutti/performance", False),
        ("reports/woodwind/trumpet", "reports/brass/trumpet", True),
        ("reports/woodwind/tuba", "reports/brass/tuba", True),
        ("reports/violin", "reports/strings/violin", False),
        ("cache/woodwind/trumpet", "cache/brass/trumpet", True),
        ("cache/woodwind/tuba", "cache/brass/tuba", True),
        ("cache/woodwind/bell", "cache/brass/bell", True),
        ("cache/violin", "cache/strings/violin", False),
        ("config/woodwind/trumpet", "config/brass/trumpet", True),
        ("config/violin", "config/strings/violin", False),
        ("scripts/trumpet_diag", "scripts/brass/trumpet_diag", False),
        ("docs/orchestration_mockups", "docs/orchestration/mockups", False),
        (
            "cache/drums/emt140_t2.5_96000.npy",
            "data/impulse_responses/emt140_t2.5_96000.npy",
            False,
        ),
    ]
    + [  # globs and stems in prose (scripts/violin_*.py, tests/test_oboe*.py)
        (f"scripts/{s}", f"scripts/{fam}/{s}", True)
        for fam, stems in {
            "brass": ["trumpet", "tuba"],
            "strings": ["violin"],
            "voice": ["voice_"],
            "woodwind": ["chalumeau", "clarinet", "oboe", "flute", "reed_", "woodwind_", "fable_"],
        }.items()
        for s in stems
    ]
    + [
        (f"tests/test_{s}", f"tests/{fam}/test_{s}", True)
        for fam, stems in {
            "brass": ["trumpet", "tuba"],
            "strings": ["violin"],
            "voice": ["voice"],
            "performance": ["performance"],
            "woodwind": ["clarinet", "oboe", "flute", "woodwind", "reed_"],
        }.items()
        for s in stems
    ]
)


def post_pass(root: Path) -> int:
    """The stem rules alone over the imported text (they were added after the first run)."""
    stems = [(o, n, s) for o, n, s in TEXT_PREFIXES if o.startswith(("scripts/", "tests/test_"))]
    alt = "|".join(re.escape(o) for o, _, _ in sorted(stems, key=lambda e: -len(e[0])))
    rx = re.compile(rf"(?<![\w/])({alt})")
    table = {o: n for o, n, _ in stems}
    n = 0
    for p in root.rglob("*"):
        if p.suffix not in TEXT_SUFFIXES or not p.is_file():
            continue
        if any(
            x in p.parts for x in ("cache", "real instrument samples", ".venv", "target", "tools")
        ):
            continue
        t = p.read_text(encoding="utf-8")
        u = rx.sub(lambda m: table[m[1]], t)
        if u != t:
            p.write_text(u, encoding="utf-8", newline="\n")
            n += 1
    return n


# --- Modules ----------------------------------------------------------------------------------


class Modules:
    def __init__(self, src: Path) -> None:
        self.src = src

    def old_file(self, mod: str) -> str | None:
        p = self.src / mod.replace(".", "/")
        if (p / "__init__.py").exists():
            return (p / "__init__.py").relative_to(self.src).as_posix()
        if p.with_suffix(".py").exists():
            return p.with_suffix(".py").relative_to(self.src).as_posix()
        return None

    def new_module(self, mod: str) -> str | None:
        if mod in MODULE_ALIASES:
            return MODULE_ALIASES[mod]
        f = self.old_file(mod)
        if f is None:
            return None
        n = map_path(f)
        if n is None or not n.endswith(".py"):
            return None
        n = n[:-3]
        n = n.removesuffix("/__init__")
        return n.replace("/", ".")

    def is_module(self, mod: str) -> bool:
        return mod in MODULE_ALIASES or self.old_file(mod) is not None


def old_dotted(rel: str) -> str | None:
    """The importable name of a package file in the old repo (None for scripts and tests)."""
    if not rel.startswith("varimu/"):
        return None
    d = rel[:-3].removesuffix("/__init__").replace("/", ".")
    return d


def rewrite_imports(text: str, rel: str, mods: Modules, warn: list[str]) -> str:
    raw = text.encode("utf-8")
    try:
        tree = ast.parse(raw)
    except SyntaxError as e:
        warn.append(f"{rel}: not parsed ({e})")
        return text
    line_starts = [0]
    for i, b in enumerate(raw):
        if b == 10:
            line_starts.append(i + 1)

    def off(line: int, col: int) -> int:
        return line_starts[line - 1] + col

    me = old_dotted(rel)
    is_pkg = rel.endswith("__init__.py")
    edits: list[tuple[int, int, bytes]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.level:
                if me is None:
                    continue
                parts = me.split(".")
                base = parts if is_pkg else parts[:-1]
                base = base[: len(base) - (node.level - 1)]
                absmod = ".".join(base + ([node.module] if node.module else []))
            else:
                absmod = node.module or ""
            if not (absmod == "varimu" or absmod.startswith("varimu.")):
                continue
            groups: dict[str, list[str]] = {}
            for a in node.names:
                sub = f"{absmod}.{a.name}"
                if (
                    a.name != "*"
                    and mods.is_module(sub)
                    and not mods.old_file(
                        absmod or "x",
                    )
                    == mods.old_file(sub)
                ):
                    new = mods.new_module(sub)
                    if new is None:
                        warn.append(f"{rel}:{node.lineno}: unmapped import {sub}")
                        continue
                    parent, leaf = new.rsplit(".", 1)
                    alias = a.asname or (a.name if leaf != a.name else None)
                    groups.setdefault(parent, []).append(leaf + (f" as {alias}" if alias else ""))
                else:
                    new = mods.new_module(absmod)
                    if new is None:
                        warn.append(f"{rel}:{node.lineno}: unmapped import {absmod}")
                        continue
                    groups.setdefault(new, []).append(
                        a.name + (f" as {a.asname}" if a.asname else "")
                    )
            if not groups:
                continue
            s, e = off(node.lineno, node.col_offset), off(node.end_lineno, node.end_col_offset)
            seg = raw[s:e].decode("utf-8")
            if len(groups) == 1:
                (parent,) = groups
                names = groups[parent]
                orig = [a.name + (f" as {a.asname}" if a.asname else "") for a in node.names]
                if names == orig:
                    new_seg = re.sub(r"^from\s+\.*[\w.]*\s+import", f"from {parent} import", seg)
                else:
                    new_seg = f"from {parent} import {', '.join(names)}"
                    if "\n" in seg:
                        warn.append(f"{rel}:{node.lineno}: multi-line import regenerated")
            else:
                indent = " " * node.col_offset
                new_seg = f"\n{indent}".join(
                    f"from {p} import {', '.join(n)}" for p, n in sorted(groups.items())
                )
                warn.append(f"{rel}:{node.lineno}: import split into {len(groups)}")
            edits.append((s, e, new_seg.encode("utf-8")))
        elif isinstance(node, ast.Import):
            changed = False
            names = []
            for a in node.names:
                if a.name.startswith("varimu."):
                    new = mods.new_module(a.name)
                    if new is None:
                        warn.append(f"{rel}:{node.lineno}: unmapped import {a.name}")
                        names.append(a.name + (f" as {a.asname}" if a.asname else ""))
                        continue
                    changed = True
                    names.append(new + (f" as {a.asname}" if a.asname else ""))
                else:
                    names.append(a.name + (f" as {a.asname}" if a.asname else ""))
            if changed:
                s, e = off(node.lineno, node.col_offset), off(node.end_lineno, node.end_col_offset)
                edits.append((s, e, f"import {', '.join(names)}".encode()))
    for s, e, b in sorted(edits, reverse=True):
        raw = raw[:s] + b + raw[e:]
    return raw.decode("utf-8")


# --- Text ------------------------------------------------------------------------------------

DOTTED = re.compile(
    r"\bvarimu\.(?:woodwind(?:\.(?:depth|fable))?(?:\.\w+)?|violin(?:\.\w+)?|voice(?:\.\w+)?"
    r"|performance(?:\.\w+)?|invented\.common|mics\.bor|sim\.fast)\b"
)


def map_dotted(text: str, mods: Modules) -> str:
    def sub(m: re.Match) -> str:
        name = m[0]
        parts = name.split(".")
        for k in range(len(parts), 1, -1):
            head = ".".join(parts[:k])
            if mods.is_module(head):
                new = mods.new_module(head)
                if new:
                    return ".".join([new, *parts[k:]])
        return name

    return DOTTED.sub(sub, text)


class PathMap:
    def __init__(self, files: dict[str, str]) -> None:
        entries: dict[str, tuple[str, bool]] = {}
        for o, n in files.items():
            if o != n:
                entries[o] = (n, False)
        for o, n, stem in TEXT_PREFIXES:
            entries.setdefault(o, (n, stem))
        keys = sorted(entries, key=len, reverse=True)
        self.entries = entries
        alt = "|".join(re.escape(k) for k in keys)
        self.re = re.compile(rf"(?<![\w])({alt})")

    def sub(self, text: str) -> str:
        def repl(m: re.Match) -> str:
            k = m[1]
            n, stem = self.entries[k]
            nxt = m.string[m.end() : m.end() + 1]
            if not stem and not k.endswith("/") and nxt and (nxt.isalnum() or nxt == "_"):
                return k  # a longer name that only starts like a mapped one
            return n

        return self.re.sub(repl, text)


TUPLE_GLOBAL = [
    (r'"(reports|cache|config)" / "violin"', r'"\1" / "strings" / "violin"'),
    (r'"reports" / "woodwind" / "((?:trumpet|tuba)\w*)"', r'"reports" / "brass" / "\1"'),
    (r'"cache" / "woodwind" / "((?:trumpet|tuba|bell)\w*)"', r'"cache" / "brass" / "\1"'),
    (r'"config" / "woodwind" / "(trumpet[\w.]*)"', r'"config" / "brass" / "\1"'),
]
TUPLE_BRASS = [
    (r'"(cache|config|reports)" / "woodwind"(?! / "sources")', r'"\1" / "brass"'),
]


def family_of(new_rel: str) -> str | None:
    m = re.match(r"(?:scripts|tests)/(\w+)/", new_rel)
    if m:
        return m[1]
    m = re.match(r"tutti/(\w+)/", new_rel)
    return m[1] if m else None


def rewrite_py(
    text: str, old_rel: str, new_rel: str, mods: Modules, pm: PathMap, warn: list[str]
) -> str:
    text = rewrite_imports(text, old_rel, mods, warn)
    text = text.replace("from tutti.core import engines as fast", "from tutti.core import engines")
    text = re.sub(r"\bfast\.check_build\(\)", "engines.check_build()", text)
    text = re.sub(r"^(\s*)import circuitsim\b", r"\1import tutti_engines", text, flags=re.M)
    text = re.sub(rf"\bcircuitsim\.({'|'.join(ENGINE_FUNCS)})\b", r"tutti_engines.\1", text)
    text = text.replace('importorskip("circuitsim")', 'importorskip("tutti_engines")')
    text = re.sub(r"\bcircuitsim's\b", "the Rust engines'", text)
    text = re.sub(r"\bno circuitsim build\b", "no tutti_engines build", text)
    text = re.sub(r"\bin circuitsim\b", "in Rust (tutti_engines)", text)
    text = map_dotted(text, mods)
    text = pm.sub(text)
    for pat, rep in TUPLE_GLOBAL:
        text = re.sub(pat, rep, text)
    fam = family_of(new_rel)
    if fam == "brass":
        for pat, rep in TUPLE_BRASS:
            text = re.sub(pat, rep, text)
    d = new_rel.count("/") - old_rel.count("/")
    if d:
        text = re.sub(
            r"(Path\(__file__\)\.resolve\(\)\.parents\[)(\d)(\])",
            lambda m: f"{m[1]}{int(m[2]) + d}{m[3]}",
            text,
        )
    if new_rel.startswith(("scripts/", "tests/")) and fam:
        # performance's tests import the flute's scripts
        home = "woodwind" if fam == "performance" else fam
        text = re.sub(
            r'/ "scripts"(?! / "(?:woodwind|brass|strings|voice)")',
            f'/ "scripts" / "{home}"',
            text,
        )
    return text


LINK = re.compile(r"(\]\()([^)\s#]+)((?:#[^)\s]*)?\))")


def fix_links(
    text: str, old_rel: str, new_rel: str, files: dict[str, str], src: Path, commit: str
) -> tuple[str, list[str]]:
    """Relative Markdown links re-pointed; returns the text with placeholders and their values."""
    held: list[str] = []
    old_dir = posixpath.dirname(old_rel)
    new_dir = posixpath.dirname(new_rel)

    def repl(m: re.Match) -> str:
        target = m[2]
        if re.match(r"^[a-z]+:", target) or target.startswith("/"):
            return m[0]
        resolved = posixpath.normpath(posixpath.join(old_dir, target))
        if resolved.startswith(".."):
            return m[0]
        new = files.get(resolved) or map_path(resolved)
        if new is None and (src / resolved).is_dir():
            new = map_path(resolved)
        if new is not None:
            value = posixpath.relpath(new, new_dir or ".")
        elif (src / resolved).exists():
            kind = "tree" if (src / resolved).is_dir() else "blob"
            value = f"{GITHUB}/{kind}/{commit}/{resolved}"
        else:
            return m[0]
        held.append(value)
        return f"{m[1]}\x00{len(held) - 1}\x00{m[3]}"

    return LINK.sub(repl, text), held


def rewrite_text(
    text: str, old_rel: str, new_rel: str, mods: Modules, pm: PathMap, files, src, commit
) -> str:
    held: list[str] = []
    if old_rel.endswith(".md"):
        text, held = fix_links(text, old_rel, new_rel, files, src, commit)
    text = map_dotted(text, mods)
    text = pm.sub(text)
    text = re.sub(rf"\bcircuitsim\.({'|'.join(ENGINE_FUNCS)})\b", r"tutti_engines.\1", text)
    for i, v in enumerate(held):
        text = text.replace(f"\x00{i}\x00", v)
    return text


# --- Collect ----------------------------------------------------------------------------------


def git_files(src: Path, *paths: str) -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z", *paths], cwd=src, capture_output=True, check=True
    ).stdout.decode("utf-8")
    return [p for p in out.split("\0") if p]


def instrument_scripts_and_tests(src: Path) -> list[str]:
    """Scripts and tests that import an instrument package, or are named after one."""
    name_re = re.compile(
        r"^(chalumeau|clarinet|oboe|flute|reed|woodwind|sound_describe|fable_(clarinet|flute|oboe|reed)"
        r"|trumpet|tuba|violin|voice|digitize_(almeida|be994|dalmont|double_reed))"
    )
    imp_re = re.compile(
        r"varimu\.(woodwind|violin|performance|voice)\b|from varimu import (woodwind|violin)"
    )
    out = []
    for rel in git_files(src, "scripts", "tests"):
        if not rel.endswith(".py"):
            continue
        base = rel.rsplit("/", 1)[-1]
        stem = base.removeprefix("test_")
        text = (src / rel).read_text(encoding="utf-8")
        if rel.startswith("scripts/trumpet_diag/") or name_re.match(stem) or imp_re.search(text):
            out.append(rel)
    out += EXTRA_SCRIPTS
    return sorted(set(out) - set(LEFT_BEHIND))


def collect(src: Path) -> dict[str, str]:
    files: dict[str, str] = {}
    for o in PACKAGES:
        for rel in git_files(src, o):
            if rel.endswith(".py"):
                files[rel] = map_path(rel)
    for o, n in SINGLE_MODULES.items():
        files[o] = n
    for rel in instrument_scripts_and_tests(src):
        files[rel] = map_path(rel)
    for o, n in RUST.items():
        files[o] = n
    for rel in git_files(src, "config/woodwind", "config/violin", "data/scores", "data/datasheets"):
        n = map_path(rel)
        if n:
            files[rel] = n
    for fam, names in DOCS.items():
        for name in names:
            files[f"docs/{name}"] = f"docs/{fam}/{name}"
    for rel in git_files(src, *DOC_DIRS):
        files[rel] = map_path(rel)
    for rel in git_files(src, "reports/woodwind", "reports/violin", "reports/voice"):
        n = map_path(rel)
        if n and not rel.endswith(".wav"):
            files[rel] = n
    files["cache/drums/emt140_t2.5_96000.npy"] = map_path("cache/drums/emt140_t2.5_96000.npy")
    missing = [o for o, n in files.items() if n is None]
    if missing:
        raise SystemExit(f"unmapped: {missing[:10]}")
    return files


# --- Untracked --------------------------------------------------------------------------------

SAMPLE_DIRS = [
    "BYU trumpet directivity",
    "Commons flute solo",
    "Commons harp techniques",
    "Commons trumpet solo",
    "Elman 1919 Meditation",
    "Hillenbrand 1995 vowels",
    "Iowa MIS Bb clarinet",
    "Iowa MIS Bb trumpet",
    "Iowa MIS flute",
    "Iowa MIS oboe",
    "Iowa MIS tuba",
    "Iowa MIS violin",
    "Iowa MIS violin pizz",
    "PHENICX-Anechoic trumpet",
    "Philharmonia flute",
    "Philharmonia oboe",
    "Philharmonia strings",
    "Philharmonia trumpet",
    "Philharmonia woodwind",
    "RWC harp",
    "TinySOL flute",
    "Trumpet",
    "UNSW flute",
    "URMP trumpet",
    "URMP_woodwinds",
    "US Army Band bugle calls",
    "VCSL concert harp",
    "VCSL folk harp",
    "good-sounds flute",
    "violin-zenodo",
]
CACHE_DIRS = [
    "cache/woodwind",
    "cache/violin",
    "cache/voice",
    "cache/sources/harp",
    "cache/sources/bowed_strings",
]


def copy_tree_skip(src_dir: Path, dst_dir: Path, rename=None) -> tuple[int, int]:
    n = b = 0
    for root, dirs, fnames in os.walk(src_dir):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in fnames:
            sp = Path(root) / f
            rel = sp.relative_to(src_dir).as_posix()
            dp = dst_dir / (rename(rel) if rename else rel)
            if dp.exists() and dp.stat().st_size == sp.stat().st_size:
                continue
            dp.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sp, dp)
            n += 1
            b += sp.stat().st_size
    return n, b


def copy_untracked(src: Path, renders: list[str]) -> None:
    for d in SAMPLE_DIRS:
        n, b = copy_tree_skip(
            src / "real instrument samples" / d, DST / "real instrument samples" / d
        )
        print(f"samples/{d}: {n} files, {b / 1e6:.0f} MB")
    for d in CACHE_DIRS:

        def rename(rel: str, d=d) -> str:
            return map_path(f"{d}/{rel}") or f"{d}/{rel}"

        n, b = copy_tree_skip(src / d, DST, rename=lambda r, d=d: rename(r))
        print(f"{d}: {n} files, {b / 1e6:.0f} MB")
    for rel in renders:
        new = map_path(rel)
        sp, dp = src / rel, DST / new
        if not dp.exists():
            dp.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sp, dp)
    print(f"renders: {len(renders)}")


# --- Main -------------------------------------------------------------------------------------


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--only", nargs="*", help="old paths (or globs) to (re)import")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--untracked", action="store_true", help="also copy samples, caches, renders")
    ap.add_argument("--untracked-only", action="store_true", help="only the git-ignored material")
    ap.add_argument(
        "--renders", type=Path, help="a text file of render paths (old repo), one a line"
    )
    a = ap.parse_args()
    src = a.src.resolve()
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=src, capture_output=True, text=True, check=True
    ).stdout.strip()
    files = collect(src)
    mods = Modules(src)
    pm = PathMap(files)
    sel = files
    if a.untracked_only:
        renders = a.renders.read_text(encoding="utf-8").split("\n") if a.renders else []
        copy_untracked(src, [r for r in renders if r.strip()])
        return
    if a.only:
        sel = {o: n for o, n in files.items() if any(fnmatch.fnmatch(o, g) for g in a.only)}
    warn: list[str] = []
    rows = []
    for old, new in sorted(sel.items()):
        sp, dp = src / old, DST / new
        suffix = sp.suffix.lower()
        if suffix in TEXT_SUFFIXES:
            text = sp.read_text(encoding="utf-8")
            if suffix == ".py":
                out = rewrite_py(text, old, new, mods, pm, warn)
            else:
                out = rewrite_text(text, old, new, mods, pm, files, src, commit)
            data = out.encode("utf-8")
        else:
            data = sp.read_bytes()
        rows.append(
            {"old": old, "new": new, "sha256_old": sha(sp), "rewritten": data != sp.read_bytes()}
        )
        if a.dry_run:
            continue
        dp.parent.mkdir(parents=True, exist_ok=True)
        dp.write_bytes(data)
    if not a.dry_run and not a.only:
        man = DST / "docs" / "port" / "port_files.json"
        man.parent.mkdir(parents=True, exist_ok=True)
        man.write_text(
            json.dumps(
                {"source": GITHUB, "commit": commit, "files": rows, "left_behind": LEFT_BEHIND},
                indent=1,
            ),
            encoding="utf-8",
        )
    for w in warn:
        print("warn:", w, file=sys.stderr)
    print(f"{len(rows)} files ({sum(r['rewritten'] for r in rows)} rewritten) from {commit[:8]}")
    if a.untracked:
        renders = a.renders.read_text(encoding="utf-8").split("\n") if a.renders else []
        copy_untracked(src, [r for r in renders if r.strip()])


if __name__ == "__main__":
    main()
