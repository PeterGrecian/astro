#!/bin/bash
# Local (M31-window) per-frame alignment test on 10-13 (astro-science #1187): catalogue from the first-pass
# stack, derot-sky align --roi-stars (translation only), restack, compare elongation. Writes ~/tmp/m31/roi/.
set -eu
cd ~/tmp/m31; P=~/astro/.venv/bin/python; N=/mnt/bigstore/astro-data/astrocam-frames/2026-10-13
export DEROT_CAMERA=astrocam BIGSTORE=/mnt/bigstore/astro-data
mkdir -p roi/bin; ln -sfn ~/astro/astro roi/astro; cp derot-sky-roi roi/bin/derot-sky
$P roi_stars.py stack-1013 $N/skyglow-cammodel.json 2026-10-13T19:40:00+00:00 roi/stars-1013.json 300
$P -u roi/bin/derot-sky align $N/skyglow-cammodel.json 2026-10-13 --glow $N/skyglow-model.npz --roi-stars roi/stars-1013.json -j 3 -o roi/align-1013.npy
$P -u roi/bin/derot-sky stack $N/skyglow-cammodel.json 2026-10-13 --glow $N/skyglow-model.npz --ref-utc 19:40:00 --from 19:10 --to 22:20 --align roi/align-1013.npy -j 3 -o roi/stack-1013
$P elong.py stack-1013 roi/stack-1013
echo ROIDONE
