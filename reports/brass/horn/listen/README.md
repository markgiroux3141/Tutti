# The horn as it is: the listening takes kept at the merge

At the merge of the branch `french-horn` into main (2026-12-16) the user asked for "a subset of
our wav files. Only ones that represent the current instrument"; the rest went with the
worktree. Each take below was checked against the code as merged: played again, it is the same
samples. Every take is at -20 LUFS (`horn_notes.write`), dry and `_plate`, the player with its
random part, seed 1, the horn's own lips on the double horn.

| Files | What | From |
|---|---|---|
| `<phrase>_normal`: call, fanfare, fifth_line, melody, slur_call, soft_top, soft_top_slur, swell_f4, terraced_f4, top_line | the normal hand | the heard `fside/normal/listen/` `_normal_double` takes ("double and wide sound good"); `call` from the first set's phrases, rendered at the merge |
| `<phrase>_normal`: under_e2, under_e2_soft, under_e2_loud, under_e2_slur, low_loud | the low register (B1 to B2 on the wide lips) | the heard `lowlip/listen/` `_lips_wide` takes |
| `<phrase>_normal`: join_steps, join_steps_soft, join_steps_loud, join_steps_slur, join_scale, join_scale_slur, join_arp_slur, low_line | across the low register's join | the heard `lowlip/join/listen/` `_adopted` takes ("this sounds pretty good. Let's commit this") |
| `<phrase>_stopped`: call, fanfare, melody, slur_call, swell_f4, terraced_f4 | the stopped horn on the double horn | rendered at the merge. The heard `fside/listen/` `_stopped_fside` takes ("f side sounds good") were played before the player's 12-16 rules; five of the six differ from today's take (pitch within about 2 c), so today's takes are kept. `swell_f4` is the heard take's samples |

What is not kept: every A / B partner (the trumpet's lip, the B flat side, one width), the
first and second sets (`notes/listen/`, `player/listen/`, the trumpet's lip), the trial lips,
the work folders, and the Philharmonia hornist's reference copies (in `real instrument
samples/Philharmonia french horn/`). The screens of the heard sets (their `listen.json`) are
in the tree beside where the sets were.
