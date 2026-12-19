#!/bin/bash
# M31 window stacks for 10-09..10-11, same sidereal time as 10-13 19:40 ref (astro-science #1187)
cd ~/astro
for spec in "2026-10-09 19:55:44 19:26 22:36" "2026-10-10 19:51:48 19:22 22:32" "2026-10-11 19:47:52 19:18 22:28"; do
  set -- $spec; n=$1; N=/mnt/bigstore/astro-data/astrocam-frames/$n; o=~/tmp/m31/stack-${n:5:2}${n:8:2}
  mkdir -p $o; echo "=== $n ref $2 window $3-$4"
  ~/astro/.venv/bin/python -u bin/derot-sky stack $N/skyglow-cammodel.json $n --glow $N/skyglow-model.npz \
    --ref-utc $2 --from $3 --to $4 --align $N/derot-sky-align.npy -j 4 -o $o > $o/log 2>&1
  tail -2 $o/log
done
echo ALLDONE
