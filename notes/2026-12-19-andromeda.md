---
id: 2026-12-19-andromeda
title: Andromeda, caught on the edge of a camera aimed at the pole
instrument: astrocam
date: 2026-12-19
night: 2026-10-13
camera: astrocam-v3
taken: [2026-10-07, 2026-10-13]
tags: [m31, andromeda, galaxy, astrocam, derotation, stacking, quests]
source:
  frames: "astrocam v3, epoch 3 (pointing alt 59 az 25), in M31's evening pass through the field. Four-night version adds 2026-10-07: 184 frames of 59.9 s, 19:34-22:44 UTC (1398 frames, ~8.1 h). Three nights, frames of 14.9 s: 2026-10-09 286 frames 19:26-22:36 UTC; 2026-10-10 375 frames 19:22-22:32 (clouded after ~21:10); 2026-10-13 553 frames 19:10-22:20. 1214 frames, about 5.0 h"
  stack: "each night de-rotated onto the sky at one sidereal time (10-13 19:40 UTC) by derot-sky stack --align, registered to <=3 px, put on a common flux scale from field stars and inverse-variance combined (astro-science #1187, scratch/m31/m31_combine.py). Before combining, each night's large-scale sky is levelled: a sigma-clipped quadratic, fitted outside an 80 px disc round M31 over all of that night's coverage (weight > 0.2 of its max), is subtracted (--flatten --flat-w 0.2, 2026-12-27). Without it, the bright band above the galaxy in the first version was the strip that only 10-13 and 10-10 covered: an edge of the coverage, not sky (astro-deliverables, 2026-12-21)"
  render: "scratch/m31/m31_crop.py STACK CAMMODEL 2026-10-13T19:40:00+00:00 OUT 110 --up 6 --clean (labelled twin: --note-labels), stacks muppet ~/tmp/m31/stack-3nw and stack-4nw, camera model astrocam-frames/2026-10-13/skyglow-cammodel.json: 6x cubic resample then a Gaussian of half an input pixel, asinh stretch; 1 degree scale bar measured off the camera model at M31's position (1.46 arcmin per pixel here)"
  geometry: "M31 lies 33-37 deg off-axis, about 150 px in from the right-hand edge of the frame; the camera model is ~0.3 deg off at that edge, corrected on nu And's star (+11 px)"
figures:
  - src: astro/notes/figs/2026-12-19-andromeda/m31-3n.png
    taken: [2026-10-09, 2026-10-13]
    nights: 3
    field: "about 5.4° × 5.4°, 1° scale bar drawn in"
    caption: >
      The Andromeda galaxy, M31, from three October nights (9, 10 and 13
      October): 1214 frames of 15 seconds, 5.0 hours of exposure, each turned
      to the same moment of the sky and added. The bright, elongated glow is
      the inner part of the galaxy's disc, tilted almost edge-on to us. It
      sat right at the edge of the camera's view, so this is a small corner
      of a much wider picture, enlarged six times.
  - src: astro/notes/figs/2026-12-19-andromeda/m31-4n.png
    taken: [2026-10-07, 2026-10-13]
    nights: 4
    field: "about 5.4° × 5.4°, 1° scale bar drawn in"
    caption: >
      The same with a fourth night added, 7 October: 184 frames of 60
      seconds on top of the three nights' 1214 frames of 15 seconds, 1398
      frames and 8.1 hours of exposure in all. The nights were put on one
      brightness scale from the stars around the galaxy, which is what lets
      one-minute and 15 second frames be added together.
  - src: astro/notes/figs/2026-12-19-andromeda/m31-3n-labelled.png
    taken: [2026-10-09, 2026-10-13]
    nights: 3
    field: "about 5.4° × 5.4°, 1° scale bar drawn in"
    caption: >
      The three-night picture, labelled (5.0 hours of exposure). The ellipse
      is the galaxy's full extent in the catalogue, 190 by 60 arcminutes, so
      it reaches well beyond the glow that shows here. The circles mark its
      two companion galaxies, M32 and M110, neither of which shows, and the
      star nu Andromedae, which was used to put the labels in the right
      place.
---

Peter, on seeing it: *"most definitely a galaxy."*

## What it is

The Andromeda galaxy is the nearest big galaxy to our own: a spiral of a
few hundred billion stars, about 2.5 million light years away. Its light
set out before there were people. It was on the [quest
list](/astro/notes/2026-10-11-quests) from 6 December, and this is the
first time any of the cameras has caught it.

## A camera pointed the other way

astrocam is aimed at the pole, not at Andromeda. On autumn evenings, while
it was pointed as it was from late August to mid October, M31 crossed the
very edge of its view for about three hours a night, 33 to 37 degrees from
the middle of the picture. That is where the lens is at its worst and
the camera's own model of its geometry is least sure; it was about a third
of a degree out there, and was put right on a nearby star, nu Andromedae.
No camera sees M31 now.

So these pictures are a small corner, cut from near the edge of the
night stacks, each night turned to the same moment of the sky so the galaxy
stays put, then put on one brightness scale using the stars around it, and
added: three nights of 15 second frames, and the same with a night of
one-minute frames added.

## What shows, and what does not

- **The inner disc**: a bright, elongated glow, tilted the way the
  catalogue says the galaxy lies, reaching about 0.8 degrees either side of
  the centre, a little over three Moon-widths end to end.
- **Not the whole galaxy.** On a dark country sky, with long exposures, M31's
  faint outer disc stretches about 3 degrees. From a London suburb, at
  1.5 arcminutes a pixel, only the bright middle comes through.
- **Not its companions.** M32 is lost in the glow of the core, and M110 is
  too faint.

## What next

Stacking more of these nights would barely help. At this pixel size each
pixel already holds several faint stars, the same floor that stopped the
[Milky Way stack](/astro/notes/2026-10-13-milky-way) going deeper. The
galaxy's structure needs a longer lens: the HQ camera with its 16 mm lens,
on a hinge that can tilt it up to Andromeda.
