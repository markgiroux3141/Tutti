# Questions for two experts (2026-12-08)

The blind-LLM check (`docs/blind llm insights/bassoon-pp-handoff.md`) suggested writing to the people
whose work the bassoon is built on, with one plot and one concrete question each. Drafts for the user to
send; nothing has been sent.

| File | What |
|---|---|
| `email_grothe.md` | Timo Grothe (HfM Detmold): his artificial mouth's onset at the softest embouchures; measured bassoon transfer functions above 1.4 kHz |
| `email_almeida.md` | André Almeida (UNSW): does a human pp reed beat; a known mechanism for a direct onset in conical double reeds |
| `fig1_onset.png` / `.csv` | the inverse onset: the reed pressure's swing / breath on a falling ramp, C2 F2 A#2 D3, today's lumped Grothe reed on our tube (`reports/woodwind/bassoon/pp_regime/onset.json`, variant 'base') |
| `fig2_brightness.png` / `_ff.csv` / `_pp.csv` | our radiated bands re < 500 Hz minus TinySOL / Iowa at the same note and dynamic: the deep reed's ff (22 notes, `practice/live_ff.json`) and the practising player's held pp ends that reached H0's level as whole notes (C3, C#3, D3, G3) |
| `fig3_reed_to_room.png` | ours against Grothe & Amengual Garí 2019, 40 Hz-1.4 kHz (copied from `reports/woodwind/bassoon/reed_to_room/`) |

Regenerate the figures: `uv run python scripts/woodwind/bassoon_expert_figures.py` (seconds; from results
on disk).

Before sending:
- Fill in the bracketed parts (your name and a line about yourself). The drafts carry no personal details.
- Check both addresses: Grothe's wasn't found online (HfM Detmold's staff page); Almeida's is from a 2016
  paper.
- The numbers in the emails come from: H0 (`reports/woodwind/bassoon/human/README.md`), the hand of God
  (`reports/woodwind/bassoon/pp/README.md`: the implied pp opening 0.1-0.6 S0, never shut), the onset
  (`pp_regime/README.md`, `hb/README.md` sections 1-8), the brightness (fig. 2's CSVs; `hb/README.md`
  section 10).

The answers worth most to us: whether the brightness above 1.4 kHz is passive (Grothe's question 2) and
whether a human pp reed beats (Almeida's question 1).
