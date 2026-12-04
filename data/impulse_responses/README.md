# Impulse responses

- `emt140_t2.5_96000.npy`: an EMT 140 plate's response, 2.5 s decay at 500 Hz, 96 kHz, float64.
  Rendered in VST Experiments from its modal plate model (the component `EMT140@1`,
  `varimu/devices/plate.py`, the decays digitized from the EMT 140 TS brochure) by
  `scripts/drum_study.py`, which cached it as `cache/drums/emt140_t2.5_96000.npy` (copied
  byte for byte at afe9c421). `tutti.core.common.plate_response` resamples it to the sketches'
  48 kHz and energy-normalizes it; every `<take>_plate.wav` is the dry take through it at
  `PLATE_WET` (0.3). It is a listening aid, not part of any instrument: when the room and the
  orchestral mic chains are ported (docs/port/ORCHESTRA_REPO_PLAN.md OS2-OS3) it is replaced
  by recordings through them.
