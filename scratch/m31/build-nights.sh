#!/bin/bash
# Build glow model, refined camera model, alignment table and the M31-window derot stack for
# clear epoch-3 nights (astro-science #1187). Mirrors publish-night-cam's steps; writes ONLY under
# ~/tmp/m31/build/<night>/ so the pipeline's night dirs are untouched. Resumable: skips what exists.
set -u
cd ~/astro; PY=~/astro/.venv/bin/python; export DEROT_CAMERA=astrocam BIGSTORE=/mnt/bigstore/astro-data
SEEDS=(/mnt/bigstore/astro-data/astrocam-frames/2026-10-07/skyglow-cammodel.json ~/astro/astrocam/cammodel-2026-09-22.json)
J=${J:-3}
# MAXR: glow-fit gate (1.5 default). It reads moonlight as cloud (10-05: a flat 2.4 all window), so the
# moonlit nights run with MAXR=1000 and a star-count gate instead: <night>/windows.json from m31_windows.py.
MAXR=${MAXR:-1.5}
for n in "$@"; do
  o=~/tmp/m31/build/$n; mkdir -p $o; L=$o/log; echo "=== $n $(date -u +%H:%M)" | tee -a $L
  read REF FROM TO < <($PY - "$n" <<'PY'
import sys, datetime as dt
SID = 86164.0905 / 86400; n = sys.argv[1]
d = (dt.date(2026, 10, 13) - dt.date.fromisoformat(n)).days; off = dt.timedelta(seconds=d * 86400 * (1 - SID))
b = dt.datetime.fromisoformat(f"{n}T00:00:00+00:00")
f = lambda h, m: (b + dt.timedelta(hours=h, minutes=m) + off)
print(f(19, 40).strftime("%H:%M:%S"), f(19, 10).strftime("%H:%M"), f(22, 20).strftime("%H:%M"))
PY
)
  echo "ref $REF window $FROM-$TO" | tee -a $L
  [[ -s $o/skyglow-cube.npz ]] || $PY bin/skyglow-model cube astrocam $n -o $o/skyglow-cube.npz -j $J >> $L 2>&1 || { echo "$n cube FAILED" | tee -a $L; continue; }
  [[ -s $o/skyglow-model.npz ]] || $PY bin/skyglow-model fit $o/skyglow-cube.npz -o $o/skyglow-model.npz >> $L 2>&1 || { echo "$n glow fit FAILED" | tee -a $L; continue; }
  if [[ ! -s $o/cammodel.json ]]; then
    for seed in "${SEEDS[@]}"; do for t in 22:00:00 21:00:00 23:00:00 00:00:00 20:30:00; do
      $PY bin/derot-sky refine $seed $n $t --glow $o/skyglow-model.npz -o $o/cammodel.try >> $L 2>&1 \
        && $PY -c "import json,sys; p=json.load(open('$o/cammodel.try')); sys.exit(not (p['refine_n']>=50 and p['refine_median_px']<1.5))" \
        && mv $o/cammodel.try $o/cammodel.json && break 2
    done; done
    [[ -s $o/cammodel.json ]] || { echo "$n refine FAILED" | tee -a $L; continue; }
  fi
  [[ -s $o/align.npy ]] || $PY bin/derot-sky align $o/cammodel.json $n --glow $o/skyglow-model.npz --max-ratio $MAXR -j $J -o $o/align.npy >> $L 2>&1 || echo "$n align FAILED, stacking unaligned" | tee -a $L
  WIN=""; [[ -s $o/windows.json ]] && WIN="--windows $o/windows.json"
  AL=""; [[ -s $o/align.npy ]] && AL="--align $o/align.npy"
  [[ -s $o/stack/derot-sky.fits ]] || $PY -u bin/derot-sky stack $o/cammodel.json $n --glow $o/skyglow-model.npz --ref-utc $REF --from $FROM --to $TO $WIN --max-ratio $MAXR $AL -j $J -o $o/stack >> $L 2>&1 || { echo "$n stack FAILED" | tee -a $L; continue; }
  grep -E "frames stacked|noise sigma" $L | tail -2; echo "$n DONE $(date -u +%H:%M)" | tee -a $L
done
echo ALLDONE
