#!/bin/bash
# leave one night out of the local-align combine ("g:NIGHT" = put its whole-plate stack back instead)
P=~/astro/.venv/bin/python; x=$1; S=""
for n in 2026-10-07 2026-10-09 2026-10-10 2026-08-22 2026-08-23 2026-09-08 2026-09-11 2026-09-15 2026-09-20 2026-09-21 2026-09-24 2026-10-01 2026-10-03 2026-10-04 2026-10-05; do
  if [ "$x" = "g:$n" ]; then S="$S build/$n/stack"; elif [ "$x" != "$n" ]; then S="$S roi/$n/stack"; fi; done
o=loo/${x/:/_}; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
c=$($P m31_combine.py $o roi/2026-10-13/stack $S --flatten 2>/dev/null | tail -1 | grep -o "noise [0-9.]*")
b=$($P m31_measure.py $o astrocam-1013.json 2026-10-13T19:40:00+00:00 2>/dev/null | grep -o "spread.*")
echo "without/with $x: combined $c  background $b"
