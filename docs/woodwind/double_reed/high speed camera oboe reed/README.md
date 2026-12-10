# An oboe reed vibrating: stroboscopic frames

Screenshots (by the user, 2026-12-10) of web: https://www.youtube.com/watch?v=jHvx8EJQFd0. The video's
description: "This film was obtained by videostroboscopy, with the equipment employed in voice
examination. The oboe was 'sucked' from the other extreme, only with the left-hand part. The reed
vibrated properly, producing a G#4. A full vibration cycle of an oboe reed, consisting of 6 sequential
photograms, as would be seen from inside the mouth, while playing a G#4, at 415 Hz. The complete cycle
takes about 2.1 milliseconds. Filmed by otorhinolaryngologist Dr. Marcos André Sarvat ... and this
researcher, Leonardo Fuks."

What that means for reading the frames:

- **No lips touched the reed.** It was driven by suction at the bore's end. Its shape is the reed's own,
  not an embouchure's.
- **Stroboscopy samples many cycles at a sliding phase**, so the video's six photograms are phases of an
  averaged cycle. The video blends them, and the screenshots here are not one per photogram (below).
- **The camera views from the mouth's side**, with the reed tilted ~5.5-6 deg in the image (the same in
  every frame: the mounting, not motion).
- **Not equidistant.** The user took a screenshot "where I thought the image changed" and cropped each
  by eye, so the frames carry no timing and their scale and position differ. The analysis levels and
  scales each frame on its own corners, which removes the cropping; it reads shapes, not a waveform.

First look (2026-12-10, before tracing). With the tilt removed:

- The slit runs above the corner-to-corner line on the left and below it on the right, bending into
  the corners: the user's "mouth with the left corner bent down and the right corner bent up". It is
  there in the closed frame too, so at least part of it is built into the reed (the blades offset or
  twisted against each other).
- The opening is lopsided: frames 2-5 open first and widest on the left half, and the corners stay
  shut.

`traces.json` holds the hand traces made with `scripts/woodwind/reed_trace_tool.py`: per frame, the
upper and lower blades' outer and inner edges and the corners, in each image's own pixels.
