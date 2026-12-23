"""Core shape of the same reference stars in several stacks (astro-science #1187): second moments in a
7x7 box on the 9-px-median high-pass (m31_sharp's measure) plus axis ratio and PA, and the 11x11 version
to show the wings. usage: core_shape.py REF STACK..."""
import sys, numpy as np
from scipy.ndimage import median_filter, maximum_filter
exec(open("m31_combine.py").read().split("R, RW = load(ref)")[0].replace("out, ref, others = sys.argv[1], sys.argv[2], sys.argv[3:]", "ref, others = sys.argv[1], sys.argv[2:]"))
rh = hp(crop(load(ref)[0]), crop(load(ref)[1]))
pk = (rh == maximum_filter(rh, 15)) & (rh > np.percentile(rh, 99.8)); ys, xs = np.where(pk)
k = (ys > 12) & (ys < rh.shape[0] - 12) & (xs > 12) & (xs < rh.shape[1] - 12); ys, xs = ys[k], xs[k]
def mom(a, y, x, h):
    j = np.unravel_index(np.argmax(a[y - 2:y + 3, x - 2:x + 3]), (5, 5)); y, x = y - 2 + j[0], x - 2 + j[1]
    p = a[y - h:y + h + 1, x - h:x + h + 1].clip(0); g = np.arange(-h, h + 1); t = p.sum()
    my, mx = (p.sum(1) * g).sum() / t, (p.sum(0) * g).sum() / t; Y, X = np.meshgrid(g - my, g - mx, indexing="ij")
    A, B, C = (p * X * X).sum() / t, (p * Y * Y).sum() / t, (p * X * Y).sum() / t
    l1, l2 = np.linalg.eigvalsh([[A, C], [C, B]])[::-1]; return np.sqrt(l1), np.sqrt(max(l2, 1e-4)), 0.5 * np.arctan2(2 * C, A - B)
for d in [ref] + others:
    h_ = hp(crop(load(d)[0]), crop(load(d)[1]))
    for h in (3, 5):
        o = np.array([mom(h_, y, x, h) for y, x in zip(ys, xs)])
        pa = 0.5 * np.degrees(np.angle(np.mean(np.exp(2j * o[:, 2]) * (o[:, 0] - o[:, 1]))))
        print(f"{d:18s} box {2*h+1:2d}: n={len(o)} major {np.median(o[:,0]):.2f} minor {np.median(o[:,1]):.2f} ratio {np.median(o[:,0]/o[:,1]):.2f} PA {pa:+4.0f}")
