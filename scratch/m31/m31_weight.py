"""Does structure in an M31 render follow the stack's coverage (weight) map?
Over exactly m31_crop.py's crop (camera-model centre + nu And shift, half, --up) it writes
  PREFIX-overlay.png  the --clean render with the combined weight's level boundaries drawn on it
  PREFIX-wmap.png     the combined weight as grey, with the same boundaries
  PREFIX-bg.png       the star-free background (stars and the M31 disc masked, smoothed), hard stretch
  PREFIX-night-N.png  each night's own frame-count weight (w / its max), grey, 0.2 and 0.5 contours
and prints the background per combined-weight level, and per night against its own weight, both in
the render's sd units. Per-night layers use m31_combine.py's integer FFT shift only, not its affine
(<= ~3 px across the crop), so their contours are good to a few px.
usage: m31_weight.py STACKDIR CAMMODEL REF_ISO PREFIX [--half 110] [--up 6] [--nights REFSTACK OTHER...]"""
import sys, os, datetime as dt, numpy as np
from astropy.io import fits
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, zoom, median_filter, binary_dilation, binary_erosion, shift as ndshift
sys.path.insert(0, os.path.expanduser("~/astro"))
from astro.skyglow import CameraModel
a = sys.argv[1:]
def opt(k, dflt):
    if k in a: i = a.index(k); v = a[i + 1]; del a[i:i + 2]; return v
    return dflt
half, up = int(opt("--half", 110)), int(opt("--up", 6))
nights = []
if "--nights" in a: i = a.index("--nights"); nights = a[i + 1:]; del a[i:]
d, cmf, ref, pre = a[:4]
LAT, LON = np.radians(51.395), -0.292
t = dt.datetime.fromisoformat(ref)
def enu(ra, de):                                   # as m31_crop.py
    ra, de = np.radians(ra), np.radians(de)
    jd = t.timestamp() / 86400 + 2440587.5
    H = np.radians((280.46061837 + 360.98564736629 * (jd - 2451545)) % 360) + np.radians(LON) - ra
    return np.array([-np.cos(de) * np.sin(H), np.sin(de) * np.cos(LAT) - np.cos(de) * np.cos(H) * np.sin(LAT),
                     np.sin(de) * np.sin(LAT) + np.cos(de) * np.cos(H) * np.cos(LAT)])
def load(p):
    h = fits.open(f"{p}/derot-sky.fits"); im = np.asarray(h[0].data, float); im = im.sum(0) if im.ndim == 3 else im
    return im, (np.asarray(h[1].data, float) if len(h) > 1 else np.ones_like(im))
m = CameraModel(cmf)
img, wt = load(d)
cx, cy = (float(v) for v in m.project(enu(10.6847, 41.2687)))
nx, ny = (float(v) for v in m.project(enu(12.453, 41.079)))
R = 25; sub = gaussian_filter(np.nan_to_num(img), 1.5)[int(ny) - R:int(ny) + R + 1, int(nx) - R:int(nx) + R + 1]
j, i = np.unravel_index(np.argmax(sub), sub.shape); DX, DY = i - R, j - R
cx, cy = cx + DX, cy + DY
x0, y0 = int(cx) - half, int(cy) - half
x1, y1 = min(x0 + 2 * half, img.shape[1]), min(y0 + 2 * half, img.shape[0]); x0, y0 = max(x0, 0), max(y0, 0)
print(f"crop x{x0}-{x1} y{y0}-{y1}, nu And shift ({DX:+d},{DY:+d}), M31 at ({cx:.0f},{cy:.0f})")
c = img[y0:y1, x0:x1]; w = wt[y0:y1, x0:x1]; WMAX = np.nanmax(wt); good = w > 0.2 * WMAX
c = np.where(good, c, np.nan)
bg = np.nanmedian(c); sd = 1.4826 * np.nanmedian(np.abs(c - bg))
s = np.nan_to_num(np.clip(np.arcsinh((c - bg) / (2 * sd)) / np.arcsinh(60), 0, 1), nan=0)
render = np.clip(gaussian_filter(zoom(s, up, order=3), 0.5 * up), 0, 1)
# masks: stars (high-pass > 3 sd, dilated) and the M31 disc (catalogue ellipse x1.25 on the sky)
pa, A, B = np.radians(35), 1.25 * 95 / 60, 1.25 * 30 / 60
poly = []
for th in np.linspace(0, 2 * np.pi, 120):
    al, ac = A * np.cos(th), B * np.sin(th); dn = al * np.cos(pa) - ac * np.sin(pa); de_ = al * np.sin(pa) + ac * np.cos(pa)
    x, y = (float(v) for v in m.project(enu(10.6847 + de_ / np.cos(np.radians(41.2687)), 41.2687 + dn)))
    poly.append((x + DX - x0, y + DY - y0))
pm = Image.new("L", (c.shape[1], c.shape[0])); ImageDraw.Draw(pm).polygon(poly, fill=1); disc = np.asarray(pm, bool)
def skymask(cc, ok, sig):
    v = np.nan_to_num(cc); star = binary_dilation((v - median_filter(v, 9)) > 3 * sig, iterations=2)
    return ok & ~star & ~disc & np.isfinite(cc)
sky = skymask(c, good, sd)
def smooth(v, ok, sig=6):
    num = gaussian_filter(np.where(ok, v, 0.0), sig); den = gaussian_filter(ok.astype(float), sig)
    return np.where(den > 0.05, num / np.maximum(den, 1e-9), np.nan)
bgm = smooth(c, sky)
# combined weight levels
lv = np.unique(w[w > 0]); idx = np.zeros(w.shape, int)
for k, v in enumerate(lv, 1): idx[w == v] = k
COL = [(255, 59, 48), (255, 149, 0), (255, 204, 0), (52, 199, 89), (0, 122, 255), (175, 82, 222), (90, 200, 250), (255, 45, 85)]
def edges(lab, up_):
    L = np.kron(lab, np.ones((up_, up_), int)); out = []
    for k in np.unique(L):
        mk = L == k; out.append((k, mk & ~binary_erosion(mk, iterations=2, border_value=1)))
    return out
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
# per-night coverage on the crop, via m31_combine.py's crop window and integer FFT shift
CX, CY, HH = 2151, 1098, 300
def ccrop(arr): return arr[CY - HH:CY + HH, CX - HH:min(CX + HH, arr.shape[1])]
def hp(cc, ww):
    cc = np.where(ww > 0.2 * ww.max(), np.nan_to_num(cc), 0.0); return np.clip(cc - median_filter(cc, 9), 0, None)
per = []
if nights:
    r_im, r_w = load(nights[0]); rh = hp(ccrop(r_im), ccrop(r_w))
    for p in nights:
        ni, nw = load(p); ci, cw = ccrop(ni), ccrop(nw)
        if p != nights[0]:
            F = np.fft.ifft2(np.fft.fft2(rh) * np.conj(np.fft.fft2(hp(ci, cw)))).real
            jj, ii = np.unravel_index(np.argmax(F), F.shape)
            sy, sx = (jj if jj < F.shape[0] // 2 else jj - F.shape[0]), (ii if ii < F.shape[1] // 2 else ii - F.shape[1])
            ci, cw = ndshift(np.nan_to_num(ci), (sy, sx), order=0), ndshift(cw, (sy, sx), order=0)
        else: sy = sx = 0
        wmx = cw.max(); oy, ox = y0 - (CY - HH), x0 - (CX - HH)
        pc, pw = ci[oy:oy + c.shape[0], ox:ox + c.shape[1]], cw[oy:oy + c.shape[0], ox:ox + c.shape[1]] / wmx
        g = cw > 0.5 * wmx; hv = (ci - median_filter(np.nan_to_num(ci), 9))[g]; nsd = 1.4826 * np.median(np.abs(hv - np.median(hv)))
        per.append((os.path.basename(p.rstrip("/")), (sx, sy), pc, pw, nsd))
        print(f"{per[-1][0]}: shift ({sx:+d},{sy:+d}), own-weight max {wmx:.0f}, noise {nsd:.3f}")
def name_level(k):
    if not per: return ""
    sel = idx == k; return "+".join(n[0].replace("stack-", "") for n in per if (n[3][sel] > 0.2).mean() > 0.5)
legend = [f"{lv[k - 1] / WMAX:.2f} of max  {name_level(k)}" for k in range(1, len(lv) + 1)]
def save(arr01, path, labs, title):
    im = Image.fromarray((np.clip(arr01, 0, 1) * 255).astype(np.uint8)).convert("RGB"); px = im.load()
    pxa = np.array(im)
    for k, e in labs: pxa[e] = COL[(k - 1) % len(COL)]
    im = Image.fromarray(pxa); dr = ImageDraw.Draw(im)
    dr.text((12, 8), title, fill=(224, 224, 224), font=FONT)
    if labs is cl:
        for k in range(1, len(lv) + 1):
            dr.rectangle([12, 40 + 28 * k, 34, 60 + 28 * k], fill=COL[(k - 1) % len(COL)])
            dr.text((42, 38 + 28 * k), legend[k - 1], fill=(224, 224, 224), font=FONT)
    im.save(path); print("wrote", path)
cl = [(k, e) for k, e in edges(idx, up) if k > 0]
save(render, f"{pre}-overlay.png", cl, "render + combined weight boundaries (masked < 0.2 of max: black)")
save(np.kron(w / WMAX, np.ones((up, up))), f"{pre}-wmap.png", cl, "combined weight / max")
bz = (bgm - np.nanmedian(bgm[sky])) / sd
save(np.kron(np.nan_to_num(np.clip((bz + 0.6) / 1.2, 0, 1)), np.ones((up, up))), f"{pre}-bg.png", cl,
     "star-free background, black -0.6 sd .. white +0.6 sd")
print("\ncombined weight level: share of crop, sky px, background median (render sd units, vs all-sky median)")
ref_med = np.nanmedian(c[sky])
for k in range(1, len(lv) + 1):
    sel = (idx == k) & sky
    print(f"  {legend[k - 1]:34s} {np.mean(idx == k):5.1%}  {sel.sum():6d}  "
          f"{(np.nanmedian(c[sel]) - ref_med) / sd if sel.sum() > 20 else float('nan'):+.2f}")
print(f"  masked (< 0.2 max)                 {np.mean(~good):5.1%}")
yy = np.arange(c.shape[0])[:, None] + np.zeros(c.shape)
print("same, split at M31's row: above (image top) | below")
for k in range(1, len(lv) + 1):
    zs = []
    for half_ in (yy < cy - y0, yy >= cy - y0):
        sel = (idx == k) & sky & half_; zs.append((np.nanmedian(c[sel]) - ref_med) / sd if sel.sum() > 20 else float("nan"))
    print(f"  {legend[k - 1]:34s} {zs[0]:+.2f} | {zs[1]:+.2f}")
# coarse maps, 11 px cells, north-up as rendered (row 0 = top of the image): level digit, then background
G = 11; ny_, nx_ = c.shape[0] // G, c.shape[1] // G
print(f"\nmaps, {G} px cells; left: combined level (0 masked, 1..{len(lv)} as listed), right: background sd "
      "(' ' < -0.4, '.' < 0, '-' < 0.4, '+' < 0.8, '#' >= 0.8, '?' no sky); M = M31 centre")
mcx, mcy = int((cx - x0) // G), int((cy - y0) // G)
for r in range(ny_):
    L = ""; Bk = ""
    for q in range(nx_):
        blk = idx[r * G:(r + 1) * G, q * G:(q + 1) * G]; L += "M" if (r, q) == (mcy, mcx) else str(np.bincount(blk.ravel()).argmax())
        sb = sky[r * G:(r + 1) * G, q * G:(q + 1) * G]
        if sb.sum() < 10: Bk += "?"; continue
        z = (np.median(c[r * G:(r + 1) * G, q * G:(q + 1) * G][sb]) - ref_med) / sd
        Bk += "M" if (r, q) == (mcy, mcx) else " .-+#"[int(np.digitize(z, [-0.4, 0, 0.4, 0.8]))]
    print("  " + L + "   " + Bk)
for n, (sx, sy), pc, pw, nsd in per:
    nsky = skymask(pc, pw > 0.2, nsd); med = np.nanmedian(pc[nsky])   # vs the night's own sky in this crop
    lab = np.digitize(pw, [0.2, 0.4, 0.6, 0.8, 1.01])          # 1: 0.2-0.4 ... 4: 0.8-1
    print(f"\n{n}: its own weight band: share of crop, background vs its own crop sky median (own noise units)")
    for b, rng in enumerate(["0.2-0.4", "0.4-0.6", "0.6-0.8", "0.8-1.0"], 1):
        sel = nsky & (lab == b)
        print(f"  {rng}  {np.mean(lab == b):5.1%}  {(np.nanmedian(pc[sel]) - med) / nsd if sel.sum() > 20 else float('nan'):+.2f}")
    print(f"  <0.2     {np.mean(pw <= 0.2):5.1%}")
    print(f"  coarse, {G} px cells; left: own weight band (0 <0.2, 1..4 as above), right: own background "
          "vs its crop sky median, own noise (' ' < -0.4, '.' < 0, '-' < 0.4, '+' < 0.8, '#' >= 0.8, '?' no sky)")
    lb = lab * (pw > 0.2)
    for r in range(ny_):
        L = ""; Bk = ""
        for q in range(nx_):
            L += "M" if (r, q) == (mcy, mcx) else str(np.bincount(lb[r * G:(r + 1) * G, q * G:(q + 1) * G].ravel()).argmax())
            sb = nsky[r * G:(r + 1) * G, q * G:(q + 1) * G]
            if sb.sum() < 10: Bk += "?"; continue
            z = (np.median(pc[r * G:(r + 1) * G, q * G:(q + 1) * G][sb]) - med) / nsd
            Bk += "M" if (r, q) == (mcy, mcx) else " .-+#"[int(np.digitize(z, [-0.4, 0, 0.4, 0.8]))]
        print("  " + L + "   " + Bk)
    nl = [(k, e) for k, e in edges(lb, up) if k > 0]
    save(np.kron(np.clip(pw, 0, 1), np.ones((up, up))), f"{pre}-night-{n.replace('stack-', '')}.png", nl,
         f"{n}: own frame-count weight / max (bands 0.2/0.4/0.6/0.8)")
