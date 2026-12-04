# Tutti

Orchestral instruments simulated from their physics and played by modelled players: a
clarinet's reed on its measured bore, an oboe's double reed, a flute's air jet, a trumpet's and
a tuba's lips and valves, a violin's bow on its strings and body, and a singing voice (parked).
Each is played by a player whose timing, breath, bow and vibrato rules were measured on real
recordings, so a score comes out as a performance rather than a sequence of samples.

Python is the research and the reference. Each engine moves to Rust once its sound settles,
checked against its Python reference (`crates/`, exposed to Python as `tutti_engines`).

- Layout and conventions: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Plans per family: [docs/README.md](docs/README.md)
- Where this came from: [docs/port/PORT_MANIFEST.md](docs/port/PORT_MANIFEST.md). The
  instruments moved here from
  [VST Experiments](https://github.com/markgiroux3141/VST-Experiments) at `afe9c421`. That repo
  keeps the circuits, rooms, microphones and preamps they will be recorded through later.

```sh
uv sync                     # builds the Rust engines too (needs cargo)
uv run pytest tests/woodwind/test_clarinet.py
uv run python scripts/woodwind/clarinet_mozart_k622.py --help
```
