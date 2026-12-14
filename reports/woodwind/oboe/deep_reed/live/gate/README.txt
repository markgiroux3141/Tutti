The oboe's deep reed on the tube ds-c4 (oboe_shell_live.py listen); every file at -20 LUFS.

The tone gate (2026-12-13): one note tongued three times, soft / medium / loud, three ways:
  dyn_<note>.wav        the deep reed
  dyn_<note>_today.wav  today's oboe (the lumped reed)
  dyn_<note>_iowa.wav   the Iowa oboist's pp, mf, ff (the recordings' own levels between dynamics)
Listen to the held tone, not the starts (the deep reed's starts are known to be rough: a peak 8-13 dB
over the note on D4-A5). The question: on which notes, if any, is the deep reed's held tone nearer the
player than today's oboe is? C4 is the note where the reed's closing was measured (closing.json's first
measure is misled by today's opening spike; the reading is in LEDGER O-170).

dyn_C4.wav: 3 of 3 notes on pitch (15 c, 0.8 of the frames), start peak 0.1 x rms; C4t:+1c/1.00 C4t:-6c/1.00 C4t:-14c/1.00; note changes' click measure median -3 dB, worst -2 dB; 68 s
dyn_C4_today.wav: the same phrase on today's oboe (the lumped reed, its own player); note changes' click measure median -21 dB, worst -17 dB
dyn_D4.wav: 3 of 3 notes on pitch (15 c, 0.8 of the frames), start peak 0.0 x rms; D4t:-1c/1.00 D4t:+3c/1.00 D4t:+0c/1.00; note changes' click measure median 8 dB, worst 12 dB; 68 s
dyn_D4_today.wav: the same phrase on today's oboe (the lumped reed, its own player); note changes' click measure median -14 dB, worst -10 dB
dyn_A4.wav: 3 of 3 notes on pitch (15 c, 0.8 of the frames), start peak 0.3 x rms; A4t:-7c/1.00 A4t:-0c/1.00 A4t:-6c/1.00; note changes' click measure median 13 dB, worst 14 dB; 68 s
dyn_A4_today.wav: the same phrase on today's oboe (the lumped reed, its own player); note changes' click measure median 2 dB, worst 11 dB
dyn_E5.wav: 3 of 3 notes on pitch (15 c, 0.8 of the frames), start peak 0.4 x rms; E5t:+2c/1.00 E5t:-0c/1.00 E5t:-0c/1.00; note changes' click measure median 5 dB, worst 12 dB; 68 s
dyn_E5_today.wav: the same phrase on today's oboe (the lumped reed, its own player); note changes' click measure median -21 dB, worst -18 dB
dyn_A5.wav: 3 of 3 notes on pitch (15 c, 0.8 of the frames), start peak 0.9 x rms; A5t:+2c/1.00 A5t:+7c/1.00 A5t:-1c/1.00; note changes' click measure median 12 dB, worst 12 dB; 68 s
dyn_A5_today.wav: the same phrase on today's oboe (the lumped reed, its own player); note changes' click measure median 8 dB, worst 13 dB
