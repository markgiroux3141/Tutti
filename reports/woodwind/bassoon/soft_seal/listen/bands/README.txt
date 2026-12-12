Is the top the problem range? (scripts/woodwind/bassoon_band_listen.py)
seal = d150_f0.3 (the soft seal). -20 LUFS per clip unless noted.

<note>_bands.wav: for each band, low to high: bare ff, TinySOL ff, seal pp, TinySOL pp, each band at its clip's -20 LUFS gain (as loud as it sits inside the note). Bands (Hz): 0-500, 500-1000, 1000-2000, 2000-4000, 4000-8000, 8000-24000
<note>_below2k.wav: bare ff, TinySOL ff, seal pp, TinySOL pp, everything above 2 kHz removed.
<note>_topswap.wav: ff: bare as rendered, bare with its top (> 1.4 kHz) set to TinySOL's share, TinySOL ff; then pp: the same with the seal's pp.

Each band's share of its note (dB re the clip's power):
note clip        |      0-500   500-1000  1000-2000  2000-4000  4000-8000 8000-24000
C2   bare pp     |       -3.0       -4.2      -12.8      -20.0      -15.4      -15.8
C2   bare ff     |       -3.1       -4.3      -10.0      -20.2      -20.9      -25.0
C2   seal pp     |       -1.9       -4.9      -17.0      -26.1      -26.1      -22.4
C2   seal ff     |       -2.9       -4.0      -12.4      -21.9      -25.1      -26.5
C2   TinySOL pp  |       -2.3       -4.1      -23.2      -35.5      -51.6      -49.3
C2   TinySOL ff  |       -3.2       -3.5      -12.7      -23.1      -44.8      -45.3

E2   bare pp     |       -4.5       -5.0      -13.7      -23.2      -19.7      -19.3
E2   bare ff     |       -2.3       -8.1      -12.3      -21.3      -22.3      -26.7
E2   seal pp     |       -3.2       -4.7      -20.3      -27.5      -26.5      -22.4
E2   seal ff     |       -2.4       -7.3      -13.9      -22.6      -27.1      -27.6
E2   TinySOL pp  |       -2.9       -4.2      -26.3      -47.2      -59.5      -59.8
E2   TinySOL ff  |       -3.6       -3.3      -19.7      -31.2      -53.0      -55.7

G2   bare pp     |       -2.2       -7.5      -11.7      -20.5      -14.9      -11.5
G2   bare ff     |       -1.8       -5.5      -13.7      -22.4      -21.5      -20.9
G2   seal pp     |       -1.3      -11.0      -26.5      -31.8      -25.5      -18.5
G2   seal ff     |       -1.1       -8.8      -19.3      -24.0      -26.2      -20.7
G2   TinySOL pp  |       -3.6       -4.2      -28.2      -46.2      -59.4      -58.2
G2   TinySOL ff  |       -3.9       -4.1      -16.1      -30.1      -45.2      -49.7

C3   bare pp     |       -3.6       -7.7       -8.3      -17.0      -12.4       -9.0
C3   bare ff     |       -4.4       -3.2      -10.1      -18.2      -20.0      -22.6
C3   seal pp     |       -3.8      -11.2      -12.4      -15.6       -8.9       -5.6
C3   seal ff     |       -4.9       -2.5      -11.8      -18.7      -23.2      -19.8
C3   TinySOL pp  |       -0.4      -10.7      -25.9      -45.7      -53.4      -53.7
C3   TinySOL ff  |       -2.8       -5.0       -8.4      -31.3      -39.6      -43.1


The WAVs were deleted on 2026-12-10: the user listens to whole notes (../README.txt, one file per clip in ../<note>/).
