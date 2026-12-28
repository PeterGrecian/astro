---
id: 2026-12-28-delta-cephei
title: "Variation in brightness of the classic Cepheid variable star – Delta Cephei"
subtitle: Measured in Surbiton.
instrument: astrocam
date: 2026-12-28
night: 2026-08-10
camera: astrocam-v3
taken: [2026-08-01, 2026-10-21]
tags: [delta-cephei, cepheid, variable-star, photometry, astrocam, quests]
source:
  frames: "astrocam v3, epochs 2, 3 and 5. Frames while Delta Cephei was in view and the Sun below -12 deg: one every 2 min in Aug-Sep (59.9 s), more densely in Oct (59.9 s, then 14.9 s from 10-09). 61 nights gave a brightness, 49 passed the quality cut"
  method: "scratch/delta-cep: cep_phot.py (green channel, aperture photometry of Delta and its Hipparcos neighbours) -> cep_flux.py (nightly mean flux against 18-33 steady neighbours, with colour and position terms) -> cep_robust.py (Fourier fit, 1.5-15 d searched, catalogue period not used). Cut: bootstrap error < 0.08 mag and neighbour scatter < 0.15 mag, set without looking at the fit"
  result: "P = 5.365 +- 0.005 d with 3 harmonics (rms 0.031 mag), 5.363 +- 0.006 with 2; jackknife errors. GCVS 5.366208. Next-best separate period fits 3x worse. Maximum 3 +- 0.6 h after the GCVS ephemeris (6 h with 2 harmonics). V 3.30-4.09 against GCVS 3.48-4.37"
  render: "crops: cep_crops.py, up to 40 clearest frames a night, north up, one brightness scale set by Zeta and Epsilon Cephei. charts: cep_figs.py. Nightly values: scratch/delta-cep/nightly-2026-08-to-10.csv"
figures:
  - src: astro/notes/figs/2026-12-28-delta-cephei/pair.png
    taken: [2026-08-06, 2026-08-10]
    field: "3.5° × 3.5° each, 1° scale bar drawn in"
    caption: >
      Delta Cephei near its brightest on 6 August and near its faintest on 10
      August. Zeta and Epsilon Cephei do not change, and both pictures are
      set to the same brightness by them. It is just about possible to see that
      Delta is brighter in the left picture than in the right one, taken 4 days
      later. It is easier to see that on the left it is similar to Zeta,
      and on the right not as bright as it. Each picture is 40 one-minute frames added together.
  - src: astro/notes/figs/2026-12-28-delta-cephei/fold.png
    taken: [2026-08-01, 2026-10-21]
    nights: 49
    caption: >
      Every night's brightness, with each 5.365-day cycle laid on top of the
      last. The rise is quick and the fade is slow. Hollow points are nights
      too noisy to use, mostly cloud.
  - src: astro/notes/figs/2026-12-28-delta-cephei/nights.png
    taken: [2026-08-01, 2026-10-21]
    nights: 49
    caption: >
      The same nights in the order they happened, with the fitted beat drawn
      through them.
---

Delta Cephei changes from about half as bright as its neighbour Zeta Cephei
to the same as it. Our best fit is for a period of **5.365 days** (5d 8hr
46min) with an uncertainty of about 0.005 days (7 min). The published value
is 5.36621 days, so we are very close.

## The archetypal Cepheid variable

In 1784 John Goodricke, in York, UK, first noticed the variability, and this
star gives its name to the Cepheids. The slower a Cepheid beats, the more light
it really gives out, so timing one tells you how far away it is. Henrietta
Leavitt found that rule at Harvard College Observatory in 1912, from Cepheids
in the Small Magellanic Cloud, and in 1923 Edwin Hubble used it to show that
Andromeda is a galaxy far outside our own. Our Cepheid, Delta, is about 890
light years away. Andromeda is about 2.5 million, nearly 3,000 times further,
so only the brightest Cepheids can be seen there, which vary more slowly: the
first one Hubble found takes 31 days.

A ballpark calculation: distance ≈ √(period in days) × 10^(magnitude ÷ 5) ×
62 light years. For Delta, with our own average brightness of magnitude 3.74,
that gives about 800 light years, 10% short because we measure it a little
too bright.

Delta Cephei is a really good example. It is a star which is always above the horizon: once a day,
passing below the pole due north, it is still about 20 degrees above the
northern horizon, and at its highest, on the other side of the pole, it passes
about 7 degrees from overhead. It never sets because it is only 31.5 degrees
from the pole, and the pole stands 51.4 degrees up in Surbiton. It is easy to
see by eye, and it has steady stars close by to compare it with.

## How it was measured

astrocam points near the pole all night, so the star was already in months of
frames waiting to be examined. It is about 31 degrees from Polaris and has a
brightness of magnitude 3.5 to 4.4, which is moderately bright. For each night we measured its green light (for lowest noise)
against its steady neighbours, from August to October. Of 61 nights, 49 were
good enough. Then we tried every period from 1.5 to 15 days to see which made
the nights line up.

## What shows, and what does not

- **The period**, to about seven minutes in five days. No other period comes
  close: the next best fits three times worse.
- **The shape**: up in about a day and a half, down in nearly four.
- **The brightness is a little off.** We make it 0.2 to 0.3 magnitudes
  brighter than the catalogue, and the swing slightly small: 0.79
  magnitudes from brightest to faintest, against the catalogue's 0.89.
- **The peak comes about three hours later** than the catalogue predicts.
  I'll figure out why this is at some stage.
- **The colour changes too, and we have not looked yet.** A Cepheid is hotter,
  and so bluer, when it is brightest: Delta's surface goes from about 6,800
  kelvin at its brightest to about 5,500 at its faintest. The camera records
  red, green and blue, so the same frames could show it.

## What makes it pulse

A layer of helium a little below the surface, part way through losing its
last electron, drives the pulse.
Squeezed gas normally gets hotter and lets light through more easily. In
this layer the energy of the squeeze goes into pulling electrons off instead,
so the gas gets denser without getting much hotter, and dense, cool gas
blocks more light: the helium ions still holding one electron absorb it, and
so do the freed electrons (bare helium nuclei let it through). Heat from
below is trapped, the pressure builds, and the layer pushes the star's outer
parts outward. As they expand, the electrons are recaptured, the layer turns
clearer, the trapped heat escapes, and the outer parts fall back in to be
squeezed again. It is complicated in detail, but that is the gist: heat
trapped and released once every 5.4 days. Arthur Eddington, at Cambridge,
proposed the idea in 1926, and Sergei Zhevakin, in Moscow, found in 1953
that the helium layer is what does it. How such ions absorb light at the
temperatures and pressures inside a star is very difficult to measure on
Earth, so it is mostly calculated; the few laboratory checks (iron, at
the Sandia Z machine in 2015) came out higher than the calculations.

## A history of the astrophysics

Turning the rule into distances needs Cepheids whose distance is known some
other way, and for a long time there were almost none. They are all too far
away for their parallax (the small shift against more distant stars as the
Earth goes round the Sun) to be measured. The first calibration, by Ejnar
Hertzsprung at Potsdam in 1913, was statistical instead. The Sun's motion
through the galaxy makes nearby stars seem to drift the other way, nearer
ones faster; one star's drift is lost in its own motion, but averaged over
13 Cepheids it gave their mean distance. It put the Small Magellanic Cloud
about six times too close (nobody yet knew that dust dims the stars), but
refined by Harlow Shapley in 1918 it was enough to put Andromeda at around a
million light years in the 1920s, and
for the scale of the universe to be known roughly long before any Cepheid's
parallax was. The Hipparcos satellite measured Delta's roughly in 1997 and
the Hubble Space Telescope precisely in 2002; Gaia now has hundreds, which
pins the scale down to a few percent. This is the first
rung of the distance ladder: parallax calibrates the Cepheids, Cepheids
calibrate exploding stars in galaxies further away, and those reach across
the universe.

The make-up of the star matters too. How much of the elements heavier than
helium (astronomers call them all "metals") a Cepheid contains changes how
bright it is for its period. Hubble made Andromeda under a million light
years away. In 1952 Walter Baade found there are two kinds of Cepheid, and the
rule had been set partly with the fainter, metal-poor kind; correcting it
doubled the distance. Today's 2.5 million is still argued over, but at the
level of a few percent.
