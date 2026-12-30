---
id: 2026-12-28-delta-cephei
title: "Music of the Spheres is real: stars actually resonate with sound"
subtitle: "Delta Cephei, the classic Cepheid variable, measured in Surbiton."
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
  - src: astro/notes/figs/2026-12-28-delta-cephei/wide.png
    taken: [2026-08-06]
    field: "68° × 42°, 10° scale bar drawn in"
    caption: >
      Where Delta Cephei sits in the sky: the whole astrocam picture, 21
      one-minute frames from 00:20 to 00:40 on 7 August, lined up on the stars
      and added together, and matched to the star catalogue. The camera looks
      north, up at the pole: the tree is on the left, the roof's eaves are at
      the top right, and the zenith is just off the top.
      Delta (orange) is in Cepheus, with Zeta and Epsilon just beside it; the
      orange square is the 3.5° field of the first picture. Polaris and the
      celestial pole are left of centre, and Cassiopeia's W is below Delta.
      The 10° bar is measured from stars near Delta: this wide lens squeezes
      the sky towards the edges, so the bar holds only near Delta.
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
      The same nights in the order they happened, with the fitted cycle drawn
      through them.
---

Delta Cephei changes from about half as bright as its neighbour Zeta Cephei
to the same as it. Our best fit is for a period of **5.365 days** (5d 8hr
46min) with an uncertainty of about 0.005 days (7 min). The published value
is 5.36621 days, so we are very close.

## The archetypal Cepheid variable

In 1784 John Goodricke, in York, UK, first noticed the variability, and this
star gives its name to the Cepheids. The slower a Cepheid expands and contracts, the more light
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

## Stars resonate with sound

Delta Cephei does not flicker. The whole star expands and contracts, from
about 41 to 45 times the radius of the Sun and back, every 5.37 days: its
surface moves nearly three million kilometres out and in. It does this because
it is resonating with sound, as an organ pipe does. The brightness we measured
is the outward sign of a standing sound wave inside it.

That is a large movement: from smallest to largest, the radius changes by
about a tenth. A plucked bass string swings sideways by perhaps a hundredth
of its length, and even a loud organ pipe moves its air back and forth by a
fraction of a millimetre in a pipe a metre or two long, a few
hundred-thousandths of its length. By the standard of instruments the sound
in Delta is extraordinarily loud, which matters for its shape (below). It is
sound in the strict sense, a longitudinal wave: the gas moves in and out
along the same line the wave travels, between centre and surface, as the air
does in an organ pipe. A string's wave is transverse: the string moves
sideways, across the direction the wave runs along it.

As a note, one cycle in 5.366 days is a frequency of about 2.2 millionths of a
hertz: 23 octaves below the lowest sound we can hear, and nearly 27 below
middle C. Pythagoras's Music of the Spheres was a harmony of the planets'
orbits that nobody could actually hear. The stars really do sound, far too low
and too far away to hear, but the note can be timed from a back garden.

### Bigger is lower

Every musician knows the rule. The double bass is lower than the violin, the
longest organ pipes are the deepest, and the piccolo is the highest instrument
in the orchestra because it is the smallest. A pipe sounds the note whose wave
fits it. In a pipe closed at one end, sound runs to the open end and back
twice in each cycle, so the period is four times the time sound takes to
travel the pipe's length.

How long would an organ pipe have to be to play Delta's note? Sound in air
goes 343 metres a second, so in 5.37 days it travels about 159,000
kilometres. A quarter of that is 39,800 km: a pipe closed at one end that
would reach almost exactly once round the Earth.

The star is that kind of pipe. Its centre cannot move, like the closed end,
and its surface is free, like the open one, so its slowest note, the
fundamental, lasts about four times as long as sound takes to get from the
centre to the surface. Leavitt's rule follows: the Cepheids that give out the
most light are the largest, so they are the slowest, as the biggest pipes are
the lowest. There is a twist, which comes below: in a star what matters is not
size but density, and behind density, gravity.

### Sustained or struck

Instruments come in two families. A plucked bass string or a struck bell
rings: it gets one blow, sounds, and dies away. A blown pipe, a whistle, a
flute or a bowed violin takes a steady supply instead, a breath or a bow drawn
at constant speed, and turns it into a steady note for as long as the supply
lasts.

The second family is the strange one, because nothing in a steady stream of
air has a pitch. Three things together make the note:

- **Resonance.** The pipe or string has a natural cycle of its own, and answers hugely to anything that pushes in step with it.
- **Instability, through delay.** The push is set by the motion itself, but arrives late. In a flue pipe the jet of air across the mouth is deflected by the sound in the pipe, and takes a moment to carry that deflection to the sharp edge, so it lands on one side or the other in step with the pipe. A violin string sticks to the bow and is dragged along, then slips back, once in every cycle. With the right delay the push always adds energy, so a tiny disturbance grows a little on every cycle and the instrument starts to sound from nothing.
- **Non-linearity.** The growth cannot go on for ever. The push stops growing in proportion to the motion, the note settles at a fixed loudness, and its waveform is no longer a pure sine wave.

The howl when a microphone gets too near its loudspeaker is the same thing:
it grows out of silence and settles at one loud pitch set by the loop.

A Cepheid belongs in the sustained family. Its steady supply is the heat
flowing out from its core, and it keeps sounding, cycle after cycle, for
anything from ten thousand to millions of years, depending on the stage of
its life. The Sun is in the other family. It resonates with sound too, with
cycles of about five minutes, but its oscillations are tiny and are struck at
random by the boiling of its outer layers, like a bell in hail. Timing those,
helioseismology, is how the inside of the Sun has been mapped.

### The air spring

Sound is possible at all because a gas is springy. Put a finger over the end
of a bicycle pump and push: the air pushes back harder the further you squeeze
it, and springs back when you let go. Halve the volume quickly and the
pressure goes up not twice but about two and a half times, because squeezing
also heats the air, which is why a pump gets warm.

A spring and a mass make an oscillator. Squeeze a pocket of air and its
raised pressure pushes it back out. Its own mass carries it past where it
started, so it ends up stretched, its pressure falls, and the air around
pushes it back in. Sound is this, handed on from pocket to pocket. Its speed
is the square root of stiffness over inertia: c = √(γP/ρ), where P is the
pressure, ρ the density, and γ how much more steeply the pressure rises than
in simple proportion, because of the heating: 1.4 for air.

A pendulum is the same pattern with gravity as the spring. Its period,
2π√(L/g), depends on its length L and on gravity g, not on how heavy it is.

### Down to molecules

Pressure is molecules hitting the walls. In the air in a room they move at
about 500 metres a second, and the pressure is a third of the density times
the average of their speed squared: P = ⅓ρ⟨v²⟩. Squeeze the gas and two
things happen. The same molecules hit a smaller area, so each piece of wall is
hit more often. And a wall moving inwards sends each molecule back faster than
it arrived, as a bat sends a ball back harder, so the gas heats up. That
second effect is the γ: the springiness of air comes straight from molecules
bouncing.

Sound is the molecules passing a push on to their neighbours, so it cannot
outrun them. Putting P = ⅓ρ⟨v²⟩ into c = √(γP/ρ) gives c = √(γ/3) times the
molecules' typical (root mean square) speed: about two thirds of it, 343
metres a second against 500. The speed of sound is really a molecular speed.

Notice what has dropped out: the density. Thick or thin, a gas at the same
temperature carries sound at the same speed, because its molecules move at
the same speed. What matters is the temperature, and how heavy the particles
are. In helium, whose atoms are light, sound goes nearly three times faster,
which is why helium makes a voice sound squeaky: the pipe of the throat and
mouth resonates higher.

### Where gravity comes in

That leaves a puzzle. Delta Cephei is about 43 times the Sun's radius and
about five times its mass, so its average density is about 0.09 kilograms per
cubic metre: less than a tenth of the air in a room, which is 1.2. (The Sun's
is 1,410, denser than water.) Yet sound crosses it at well over a hundred
kilometres a second.

The answer is that a star is a ball of gas holding itself up. Its gas has to
be hot enough for its pressure to carry its own weight, so gravity sets the
temperature, and with it the speed of the particles. Deep inside, at millions
of degrees, the atoms are broken into bare nuclei and electrons, and the
nuclei move at a speed v where v² is roughly GM/R, with G the gravitational
constant, M the star's mass and R its radius. For Delta that comes to about
150 kilometres a second, and sound, as in air, goes at about the particles'
speed.

So the time sound takes to cross the star, R/v, is about √(R³/GM). Written
in terms of density this goes as 1/√(Gρ): **the period of a star's sound
depends only on its average density.** August Ritter worked this out in 1879.
The thinner the star, the lower its note. Scaled to the density of the Sun,
Delta's note would last about an hour, and one model of the Sun gives its own
slowest note, which it has never been seen to play, as 58 minutes. Delta,
thinner than air, takes five days.

Here the pendulum comes back. With 2π in front, √(R³/GM) is the period of a
pendulum as long as the star's radius, swinging in the star's own surface
gravity, and also the time to orbit just above its surface: about 14 days for
Delta, the same family as its 5.37. A Cepheid is a sound wave, with pressure
for its spring, but gravity sets how stiff that spring is, so its pitch is
set the way a pendulum's is.

Leavitt's rule, at the bottom, is this: the Cepheids that give out the most
light are the largest and the most thinly spread, so they sound the lowest
notes.

### What keeps it sounding

Left to itself a star would not hold a note: any sound in it would die away,
like a struck bell. Something has to push in step, with a delay, as the jet
does in the pipe. Harlow Shapley argued in 1914 that Cepheids pulsate, rather
than being pairs of stars eclipsing each other. Arthur Eddington, at
Cambridge, proposed in 1926 a mechanism involving the opacity of ions near the
surface and heat building up deeper in the star, and in 1941 suggested
hydrogen ions. Sergei Zhevakin, in Gorky (now Nizhny Novgorod), found in 1953
that it is helium ions.

The layer that does it lies below the surface, at around 40,000 degrees,
where helium is losing its second electron. At the level of particles, when
this layer is squeezed the work goes into stripping electrons rather than
speeding the particles up. Two things follow. The spring goes soft there: γ
falls towards 1. And the gas becomes more opaque, so the heat flowing out from
below is held back and stored. As the layer expands again the electrons
rejoin, and the stored heat comes out late, pushing outwards while the star is
already moving out. That is the delay that turns a steady flow of heat into a
sustained note, like the jet reaching the edge at the right moment. A Cepheid
is a heat engine run on its own starlight.

It works only in a narrow band of surface temperatures, the instability strip.
In a hotter star the helium layer lies too near the surface, in too little
gas to drive anything. In a cooler one the boiling of the outer layers
(convection) carries the heat past it and damps the note. Stars become
Cepheids while they cross this band as they age; outside it they shine
steadily.

### The non-linearity, in our own data

A pure tone would give a symmetrical light curve, a sine wave. Ours is not:
Delta brightens in about a day and a half and fades over nearly four. It is
still playing one note. What the lopsidedness changes is the note's timbre.

Any shape that repeats exactly, however odd, is a sum of sine waves at whole
multiples of its frequency, its harmonics, so they are always in tune. Which
harmonics depends on the shape. If the second half of each cycle is the first
half turned upside down, as in a square or a triangle wave, only the odd ones
appear: a clarinet's low notes come close to that. A lopsided cycle, quick up
and slow down, needs the even ones too. A perfect sawtooth, the shape a bowed
violin string makes (dragged slowly along with the bow, then slipping back
fast), has every harmonic, the second at half the strength of the
fundamental, the third at a third, and so on.

Our nights measure Delta's first three harmonics. Fitting the 55 nights whose
brightness is good to 0.08 magnitudes with the 5.365 day period gives:

| Harmonic | Delta, measured (mag) | Delta, relative | Sawtooth | Square wave |
|---|---|---|---|---|
| 1st (fundamental) | 0.324 ± 0.008 | 1 | 1 | 1 |
| 2nd | 0.120 ± 0.009 | 0.37 ± 0.03 | 0.50 | 0 |
| 3rd | 0.060 ± 0.009 | 0.19 ± 0.03 | 0.33 | 0.33 |

The even harmonic is clearly there, about 13 times its uncertainty: Delta's
waveform is a softened sawtooth. In sound, that is more saxophone than
clarinet. A clarinet's low notes are nearly a square wave, odd harmonics
only; a saxophone's tone is rich in even harmonics too.

In audio terms the harmonics are distortion, and engineers measure it as the
harmonics' combined size against the fundamental's: here √(0.37² + 0.19²),
about 42%. A hi-fi amplifier aims for less than a tenth of one percent, so
Delta is in the territory of an overdriven guitar amplifier. The kind matches
too: clipping that is symmetric adds odd harmonics and sounds harsh, while
lopsided distortion adds even ones, the warm sound of the old-fashioned tube
or valve amplifiers beloved of electric guitarists and hi-fi enthusiasts. Delta, with its strong second harmonic, is the warm kind. One
caution: these harmonics are of the light, not of the pressure wave itself.
Brightness depends steeply on temperature, so turning motion into light adds
a little distortion of its own; but the star's measured velocities are
lopsided too, so the distortion is in the motion as well.

Why lopsided? Not because helium is slow to get its electrons back: in gas
this hot and dense an atom loses and regains an electron in far less than a
second, so the ionisation keeps pace with the motion. The cause is loudness.
In a quiet sound wave the squeezed parts and the stretched parts travel at
the same speed. In a loud one the squeezed parts are hotter, so sound runs
faster through them, and they catch up with the stretched parts ahead: each
wave steepens at its front towards a sawtooth, and at the extreme into a
shock. In Delta's thin outer layers the wave coming up from inside grows
large, as a sea wave piles up on reaching the beach. That is much of why the
light rises sharply and falls slowly. The motion is anything but gentle: the
surface moves nearly three million kilometres in a few days, more than ten
kilometres a second, and shock waves run through the outer layers in each
cycle.

### Overtones, and Cepheids that play two notes

Those harmonics are the shape of one note. A star also has overtones of its
own, other ways to resonate, as a pipe does, and they are not in tune. In a
pipe closed at one end the first overtone has three times the frequency of
the fundamental: a clarinet overblows to a twelfth. A flute, open at both
ends, has all the whole multiples and overblows to the octave. A saxophone
has a reed like a clarinet but behaves like the flute, because its tube is a
cone, and a cone resonates like a pipe open at both ends: it too overblows to
the octave. In a Cepheid the first overtone has about 1.4 times the frequency
of the fundamental, because the density falls so steeply from centre to
surface. Delta sounds only its fundamental. Some Cepheids sound the
fundamental and the first overtone together, the overtone's period about 0.7
of the fundamental's: astronomers call them double-mode Cepheids. In
Cepheids whose cycles last about 6 to 16 days, the second overtone's period
is close to half the fundamental's, the two lock together in resonance, and
a bump appears in the light curve. Delta, at 5.37 days, is just short of that
range.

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

## A history of the astrophysics

Using Leavitt's rule, connecting brightness and period to distance, needs
Cepheids whose distance is known some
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
parallax was.

The Hipparcos satellite measured Delta's roughly in 1997 and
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
