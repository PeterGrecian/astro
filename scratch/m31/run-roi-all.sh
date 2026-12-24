#!/bin/bash
# Roll out the local (M31-window) align to every M31 night (astro-science #1187, Peter 12-24 "go").
# Per night: catalogue from its first-pass stack (roi_stars.py), derot-sky align --roi-stars, restack with
# the night's own ref/window/gate. Pipeline nights (10-07/09/10) use the night-dir models; build nights use
# build/<n>/ (MAXR 1000 + windows.json where the star gate was used). Writes ~/tmp/m31/roi/<n>/. Resumable.
set -u
cd ~/tmp/m31; P=~/astro/.venv/bin/python; B=/mnt/bigstore/astro-data/astrocam-frames; J=${J:-3}
export DEROT_CAMERA=astrocam BIGSTORE=/mnt/bigstore/astro-data
for n in "$@"; do
  o=roi/$n; mkdir -p $o; L=$o/log; echo "=== $n $(date -u +%H:%M)" | tee -a $L
  read REF FROM TO < <($P - "$n" <<'PY'
import sys, datetime as dt
SID = 86164.0905 / 86400; n = sys.argv[1]
d = (dt.date(2026, 10, 13) - dt.date.fromisoformat(n)).days; off = dt.timedelta(seconds=d * 86400 * (1 - SID))
b = dt.datetime.fromisoformat(f"{n}T00:00:00+00:00"); f = lambda h, m: (b + dt.timedelta(hours=h, minutes=m) + off)
print(f(19, 40).strftime("%H:%M:%S"), f(19, 10).strftime("%H:%M"), f(22, 20).strftime("%H:%M"))
PY
)
  case $n in
    2026-10-07|2026-10-09|2026-10-10) CM=$B/$n/skyglow-cammodel.json; GL=$B/$n/skyglow-model.npz; FP=stack-${n:5:2}${n:8:2} ;;
    *) CM=build/$n/cammodel.json; GL=build/$n/skyglow-model.npz; FP=build/$n/stack ;;
  esac
  MAXR=1.5; WIN=""; [[ -s build/$n/windows.json ]] && { MAXR=1000; WIN="--windows build/$n/windows.json"; }
  echo "ref $REF window $FROM-$TO maxr $MAXR first-pass $FP" | tee -a $L
  [[ -s $o/stars.json ]] || $P roi_stars.py $FP $CM ${n}T$REF+00:00 $o/stars.json 300 >> $L 2>&1 || { echo "$n stars FAILED" | tee -a $L; continue; }
  [[ -s $o/align.npy ]] || $P -u roi/bin/derot-sky align $CM $n --glow $GL --roi-stars $o/stars.json --max-ratio $MAXR -j $J -o $o/align.npy >> $L 2>&1 || { echo "$n align FAILED" | tee -a $L; continue; }
  [[ -s $o/stack/derot-sky.fits ]] || $P -u roi/bin/derot-sky stack $CM $n --glow $GL --ref-utc $REF --from $FROM --to $TO $WIN --max-ratio $MAXR --align $o/align.npy -j $J -o $o/stack >> $L 2>&1 || { echo "$n stack FAILED" | tee -a $L; continue; }
  grep -E "stars within|frames aligned|frames stacked" $L | tail -3; echo "$n DONE $(date -u +%H:%M)" | tee -a $L
done
echo ALLDONE
