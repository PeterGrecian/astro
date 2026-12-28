---
id: 2026-10-21-astrocam-rings-not-the-glass
title: "Investigation underway: astrocam images show rings of unknown origin"
instrument: astrocam
date: 2026-10-21
night: 2026-10-20
camera: astrocam
taken: [2026-10-09, 2026-10-20]
position: last
tags: [astrocam, interference, newtons-rings, flat-field, ir-filter, glow-model, derotation]
source:
  merged: "takes in 2026-10-10-astrocam-rings (Newton's rings on astrocam, the glass cover shows itself), removed from the logbook 2026-12-28 at Peter's ask"
  first_frames: astrocam, night 2026-10-09; 61 clean dark frames spread through the night
  first_map: astrocam-frames/2026-10-09/derot-sky-residual.npy (median of glow-subtracted frames, each divided by its sky level), built by `derot-sky residual` (astro c2f56bb)
  first_model: astrocam-frames/2026-10-09/skyglow-cammodel.json (f 1683.9 binned px, lens axis (1155.9, 639.3))
  first_method: sensor column offsets removed, 3 px smoothing, ring centre found by maximising the contrast of the profile averaged around it; scratch/fringes/rings.py, fig.py
  frames: astrocam, nights 2026-10-09 (glass on), 2026-10-17 (glass off, sensor board refitted), 2026-10-20 (glass off, repointed); 61 clean dark frames per night
  maps: "`derot-sky residual --stat clipped` per Bayer colour (`--channel R/G/B/G1/G2/sum`), a 3-sigma clipped mean of glow-subtracted frames each divided by its sky level (astro bin/derot-sky)"
  fit: "`camera-rings centre` (split-half profile agreement, grid then local refine) and `camera-rings colour` (astro bin/camera-rings); all angles through the 10-09 camera model (same lens)"
figures:
  - src: astro/notes/figs/2026-10-10-astrocam-rings/rings.png
    taken: 2026-10-09
    field: "75° × 42° (left panel, the whole frame)"
    caption: >
      Left: the part of astrocam's 10-09 sky that stays fixed to the camera
      while the stars turn, as a percentage of the sky's brightness. Houses
      and the frame edge are masked dark grey. Right: the same, averaged in
      circles around the ring centre.
  - src: astro/notes/figs/2026-10-21-astrocam-rings-not-the-glass/glass.png
    field: "75° × 42° per panel (the whole frame)"
    caption: >
      The part of the sky that stays fixed to the camera, band-passed so only
      ring-sized structure is left, plus or minus 0.6% of the sky's
      brightness. Left: with the glass on. Middle and right: after it came
      off. The red cross is the fitted ring centre. Houses, trees and the frame
      edge are masked black.
  - src: astro/notes/figs/2026-10-21-astrocam-rings-not-the-glass/colour.png
    taken: 2026-10-09
    field: "0-36° from the ring centre"
    caption: >
      The 10-09 rings in each colour, averaged in circles around the centre.
      Red and blue have about half as many rings as green over the same
      angles, and three to four times the strength. Note the different
      vertical scales.
---

Peter on 10-10: *"the glass cover for the camera is very thin and flat. probably the cause of the newton's rings."* And on 10-20, watching that night's video: *"shows fringes despite glass cover removed."*

So the rings are not the glass, and what makes them is still open.

## How the rings turned up

The deep de-rotated sweep for 10-09 turns every frame so the stars stay put
and averages the night. Once the sky-glow model was fixed, the background was
flat enough to stretch hard, and it showed five or six concentric rings
around the pole, steady all night, plus faint vertical stripes.

Rings around the pole are what de-rotation does to anything fixed to the
camera: a blemish at some distance from the pole is swept round a circle of
that radius. So the rings said only that something was camera-fixed, not
what. Taking the median of 61 clear frames in the camera's own frame (the
stars move between them and drop out) showed the real pattern directly:
rings in the camera, centred somewhere else entirely.

## What the pattern is

- **Centre** at pixel (973, 850) on the binned frame, 9.4 degrees from the
  lens axis. It is not the pole (697, 475) and not the lens axis
  (1156, 639), so it is neither the sky nor the lens.
- **About seven bright rings** out to 33 degrees from the centre, closing
  up as they go out: the first bright ring is 10.5 degrees out, the next
  ones about 5, then 4 degrees apart.
- **Faint**: about plus or minus 0.3% of the sky's brightness near the
  centre, up to about 0.8% at the edge. Invisible in any one frame; it took a
  whole night and a hard stretch to see.
- The vertical stripes are a separate thing: small offsets between sensor
  columns.

## The first idea: a thin air gap under the glass

This was the explanation on 10-10. It is withdrawn: the rings outlived the
glass (below).

The camera is focused on the stars, so the cover glass in front of it is
completely out of focus. Each pixel looks through the cover in one
direction. Some light bounces twice inside a thin layer of the cover before
going on, and when it rejoins the light that went straight through, the two
interfere. Whether they add or cancel depends on the angle the light crosses
the layer at, so equal angles give equal brightness: rings, centred on the
direction square to the layer. Physicists call these fringes of equal
inclination; Newton's rings are their cousin, from the same thin layer of
air between two pieces of glass.

That reading makes three checkable claims:

1. **The cover is tilted about 9.4 degrees to the lens.** The ring centre is
   where the cover's surface is square on, and it sits 9.4 degrees from the
   lens axis, towards the bottom left of the frame.
2. **The layer is about 10 micrometres thick, which is air, not glass.**
   About six and a half rings from the centre to 33 degrees needs a layer
   about 11 micrometres thick if it is air. Even very thin cover glass is
   ten or more times thicker, and would crowd dozens of rings into the same
   space, finer than sky light can show. The
   layer doing this is the air gap under the cover: Newton's rings in the
   literal sense.
3. **It is faint for a reason.** Each glass surface reflects about 4% of the
   light, so the two-bounce light is weak to begin with, and sky light
   mixes many colours whose rings fall in different places and mostly blur
   each other out. About 1% left over is the right size.

One thing does not fit a perfectly even gap: the rings close up more slowly
than an even layer predicts, and they are squeezed towards the top right.
The gap is probably a slight wedge or bow, as you would expect for a thin
cover held at its edges.

## Why it matters

At 1% it is far below anything you would see in a picture, but it is the
same size as the faint structure the deep sweeps are after, and it is a
pattern a flat field would need to carry for any careful brightness
measurement. It may not hold still: it can change with temperature, and
10-09 had a lens moving during the night, which left a trace of the rings at
the right edge after correction.

The pipeline now builds this map every night and subtracts it before
de-rotation (astro c2f56bb). On 10-09 the rings and stripes are gone.

## The glass came off, and the rings stayed

The same median-of-the-night map, built for the nights after Peter took the
glass off on 10-17, still shows the rings at the same strength: about 0.3% of
the sky, as on 10-09. The centre barely moved:

| night | what changed | ring centre (binned px) | from the lens axis |
|---|---|---|---|
| 10-09 | glass on | (973, 849) | 9.4° |
| 10-17 | glass off, sensor board refitted | (940, 914) | 11.7° |
| 10-20 | glass off, camera repointed | (987, 867) | 9.5° |

Three things changed between those nights: the glass, the sensor board
(it fell off its circuit board on 10-17 and was put back), and the
pointing. The rings ignored all three. Rings that stay fixed in the camera
while the camera is repointed, and outlast a part being removed, live in
what is left: the camera module itself, its lens and the filter in front of
the sensor.

## Two things it is not

**Not a counting artefact.** The raw frames count light in whole steps, and
on a dark night the sky is only 30 to 80 steps above the camera's zero. A
median of whole numbers sticks to whole numbers, and that alone would draw
contour lines of the sky's smooth fall-off: rings. Swapping the median for
an average that still throws out stars left the rings in place. The median
was only exaggerating them a little in blue.

**Not the pixel grid.** Each 2×2 cell of the sensor has two green
photosites at different positions. Their two maps agree almost perfectly
(correlation 0.97), so the rings are not a beat between some fine pattern
and the grid.

## The colour test, and why it rules out a thin gap

This was the decisive test: interference in a thin
flat layer sets each ring where the light's path difference is a whole
number of wavelengths, so red rings should sit a little further out than
green, and blue a little further in, by around 10%.

That is not what the colours do (second figure). Green has six rings
between 11 and 34 degrees. Red has three over the same range and blue
four, so their rings are about twice as far apart, and they are three to
four times stronger: red 2.1%, blue 1.6%, green 0.55% of the sky. A 10%
shift with wavelength cannot double the spacing, and nothing about a thin
gap makes the outer colours stronger. So it is not a thin air gap.

Nor is it the lens's anti-reflection coating. Those coatings are a quarter
of a wavelength thick, about a ten-thousandth of a millimetre. Across 33
degrees, a layer that thin changes the light's path by far less than one
wavelength, so it cannot make even a single ring: at most a gentle change
of colour from the middle to the edge.

## What it probably is

The camera has an infrared-cut filter just in front of the sensor. It is
made the same way as a coating, but with dozens of layers rather than one,
and it lets through a band of colours rather than all of them. Two
properties of such filters fit what we see:

- **Their transmission ripples across the band**, a little more here and a
  little less there, and the ripple is largest near the edges of the band,
  where it cuts off red at one end and violet at the other. Red and blue
  sit near those edges and green sits in the middle, which matches red and
  blue having the strong rings and green the weak ones.
- **The ripple slides with the angle the light arrives at.** Light at a
  steeper angle sees the pattern shifted towards blue. So each direction
  into the camera sees a slightly different slice of the ripple, and equal
  angles see equal brightness: rings, centred where light meets the filter
  square on. In each colour the spacing follows that colour's share of the
  ripple, not its wavelength, which is why red and blue can share a spacing
  that green does not.

This is still a hypothesis. It explains the strength order and why the
spacing does not follow wavelength. It does not yet explain the exact
spacings, which need the filter's actual transmission curve, and that
curve is not published. A narrowband test would settle it: through a
narrow coloured filter, ripple rings should shift or fade as the band
moves, in a way a lens effect would not.

## What changes

- **Removing the glass did not fix it, and no change of window or cover
  will.** Only a different camera module would, and the IMX477 HQ cameras
  bought on 10-09 have a separate filter of their own, so they are worth
  checking the same way.
- **Software stays the fix.** The pipeline already subtracts a per-night
  ring map. It should now be built per colour, because red and blue carry
  rings that green does not, and a single map made from all four
  photosites under-corrects both. Build it with the clipped average, not
  the median, on these dark nights.
- The pattern described above, its centre and strength, still stands. The
  thin-gap reading does not: the tilted cover and the 10-micrometre air gap
  are withdrawn.

## Where it stands (December 2026)

This is an investigation in progress. What is settled:

- The rings are **fixed to the camera**, centred about 9 to 12 degrees from
  the lens axis, and the same through three changes of glass, sensor
  board and pointing.
- They are **faint**: about 0.3% of the sky in green, 2.1% in red and 1.6%
  in blue. No single frame shows them; a whole night does.
- They are **not** the cover glass, a thin air gap, the lens coating, the
  pixel grid, or an artefact of taking the median.
- In a stacked picture they show up as **circles round Polaris**, because
  turning the frames about the pole sweeps anything fixed to the camera
  into circles about it. That is not where they are centred.

What is still open:

- **The cause.** The infrared-cut filter's ripple fits the colours, but it is a
  hypothesis: the filter's curve is not published, and the narrowband
  test has not been done.
- **They drift within a night.** Maps made every 70 minutes on 10-09
  showed the rings moving, which a filter fixed in the camera does not
  obviously explain.
- **Whether the HQ cameras have them too.** HQ16 has its own, separate
  filter, so the same test there says whether it is this module or this
  kind of filter.

What comes next: a rolling two-hour ring map, built per colour with the
clipped average. It shows how the rings move through the night, and it is
also the correction the stacks need.

A separate ring, from a dried water spot on the lens after the wet nights of
late October, appears elsewhere in the frame from 10-25. It is unrelated
to these.
