"""Field-note picture: Delta Cephei with Zeta and Epsilon Cephei on several nights, same scale, orientation and stretch.
Each night: up to NF of its clearest frames (from the cep_phot.py table), green channel, resampled onto one north-up,
east-left tangent plane (affine fitted per frame to the catalogue stars near Delta), averaged, sky median taken off and
divided by the flux of the steady comparison stars, so only Delta differs. No per-night stretch.
usage (muppet, astro venv, in the work dir): cep_crops.py OUT.png DIR/NIGHT.csv=Caption ... [--labels]"""
import sys, os, csv, glob, warnings, numpy as np, datetime as dt; warnings.filterwarnings("ignore")
from concurrent.futures import ProcessPoolExecutor
from astropy.io import fits; from scipy.ndimage import map_coordinates, gaussian_filter; from PIL import Image, ImageDraw, ImageFont
B = "/mnt/bigstore/astro-data/astrocam-frames"; DEL = 110991; NF = 40; AS = 30.0; N = 420           # output px arcsec, half-field 1.75 deg
STEADY = {109492: 3.39, 109857: 4.18, 112724: 3.50, 109556: 5.05, 110538: 4.42}; RA0, DE0 = np.radians([335.0, 57.9])
cat = {int(r[0]): (np.radians(float(r[1])), np.radians(float(r[2]))) for r in (l.split("\t") for l in open("hip-cep.tsv")) if r[0].strip().isdigit()}
def tan(ra, de):
    c = np.sin(DE0) * np.sin(de) + np.cos(DE0) * np.cos(de) * np.cos(ra - RA0)
    return np.degrees(np.cos(de) * np.sin(ra - RA0) / c), np.degrees((np.cos(DE0) * np.sin(de) - np.sin(DE0) * np.cos(de) * np.cos(ra - RA0)) / c)
XI = {h: tan(*v) for h, v in cat.items()}
gy, gx = np.mgrid[0:N, 0:N]; X = -(gx - N / 2 + .5) * AS / 3600; E = (N / 2 - .5 - gy) * AS / 3600    # east left, north up
def one(job):
    path, st = job
    with fits.open(path) as h: d = h[1].data
    im = d[0::2, 1::2].astype(np.float32) + d[1::2, 0::2]
    a = np.array([[1, *XI[h], x, y] for h, x, y, *_ in st if np.hypot(*XI[h]) < 9]); M = np.linalg.lstsq(a[:, :3], a[:, 3:], rcond=None)[0]
    r = np.hypot(*(a[:, 3:] - a[:, :3] @ M).T); k = r < 3 * np.median(r) + .3; M = np.linalg.lstsq(a[k, :3], a[k, 3:], rcond=None)[0]
    px = M[0] + X[..., None] * M[1] + E[..., None] * M[2]; o = map_coordinates(im, [px[..., 1], px[..., 0]], order=1, cval=np.nan)
    return o - np.nanmedian(o)
def night(f):
    n = os.path.basename(f)[:-4]; fr = {}
    for r in csv.DictReader(open(f)): fr.setdefault(r["utc"], []).append((int(r["hip"]), float(r["x"]), float(r["y"]), float(r["f5"]), float(r["exp"])))
    T = {t: sum(s[3] for s in v if s[0] in STEADY) for t, v in fr.items() if {DEL, 109492, 109857} <= {s[0] for s in v}}
    paths = {}
    for p in glob.glob(f"{B}/{n}/[0-2][0-9]/*.fits.fz"): paths[int(os.path.basename(p).split(".")[0]) / 1000] = p
    ks = np.array(sorted(paths)); best = sorted(T, key=T.get, reverse=True)[:NF]; jobs = []
    for t in best:
        s = dt.datetime.fromisoformat(t + "+00:00").timestamp() - fr[t][0][4] / 2; jobs.append((paths[ks[np.abs(ks - s).argmin()]], fr[t]))
    return n, jobs, fr[best[0]][0][4]
def flux(im, h):
    x = N / 2 - .5 - XI[h][0] * 3600 / AS; y = N / 2 - .5 - XI[h][1] * 3600 / AS; R = np.hypot(gx - x, gy - y)
    return ((im - np.median(im[(R > 40) & (R < 60)])) * (R < 20)).sum()
if __name__ == "__main__":
    labels = "--labels" in sys.argv; av = [a for a in sys.argv[2:] if a[:2] != "--"]; tiles = []
    with ProcessPoolExecutor(4) as ex:
        for a in av:
            f, cap = a.split("=", 1); n, jobs, exp = night(f); im = np.nanmean(list(ex.map(one, jobs)), 0)
            z = flux(im, 109492) * 10 ** (.4 * 3.39); e = flux(im, 109857) * 10 ** (.4 * 4.18); d = flux(im, DEL); s = np.sqrt(z * e)
            print(n, len(jobs), "frames of", exp, "s; crop V", round(-2.5 * np.log10(d / s), 2), "zeta/eps consistency", round(-2.5 * np.log10(z / e), 2)); tiles.append((im / s, cap))
    top = max(np.nanmax(gaussian_filter(t, 1.0)) for t, _ in tiles) * .45; U = 2; F = lambda k: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", k)
    C = min(3, len(tiles)); S = N * U; H = S + 84; W = Image.new("RGB", (C * S + 12 * (C - 1), H * -(-len(tiles) // C)), (0, 0, 0)); dr = ImageDraw.Draw(W)
    for i, (t, cap) in enumerate(tiles):
        g = gaussian_filter(np.nan_to_num(t), 1.2); sd = 1.4826 * np.median(np.abs(g - np.median(g))); v = np.clip(np.arcsinh((g + sd) / (top / 25)) / np.arcsinh(25), 0, 1)
        x0 = i % C * (S + 12); y0 = i // C * H; W.paste(Image.fromarray((v * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC).convert("RGB"), (x0, y0))
        dr.text((x0 + 10, y0 + S + 12), cap, fill="#E0E0E0", font=F(36))
        if labels or i == 0:
            # as on dc_wide_fig.py's picture: ringed, name to the right; sizes are its 44/52 px scaled to this width (Peter 2027-01-02)
            for h, nm, ring, ink, k, bold in ((DEL, "Delta Cephei", "#FF9500", "#FF9500", 38, "-Bold"), (109492, "Zeta", "#007AFF", "#E0E0E0", 32, ""), (109857, "Epsilon", "#007AFF", "#E0E0E0", 32, "")):
                # the affine fit leaves the wide lens's distortion in, so a star sits up to ~15 tile px off its catalogue place: ring the star itself
                xc = N / 2 - .5 - XI[h][0] * 3600 / AS; yc = N / 2 - .5 - XI[h][1] * 3600 / AS; near = np.hypot(gx - xc, gy - yc) < 25
                py, px = np.unravel_index(np.argmax(np.where(near, gaussian_filter(np.nan_to_num(t), 2), -np.inf)), t.shape); c_ = np.hypot(gx - px, gy - py) < 8
                wt = np.where(c_, np.clip(np.nan_to_num(t), 0, None), 0); x = ((wt * gx).sum() / wt.sum() + .5) * U; y = ((wt * gy).sum() / wt.sum() + .5) * U
                print(f"  {cap}: {nm} at {x:.1f},{y:.1f} of {S}, {x - xc * U:+.0f},{y - yc * U:+.0f} from the catalogue place")
                R = 34; dr.ellipse([x0 + x - R, y0 + y - R, x0 + x + R, y0 + y + R], outline=ring, width=3)
                dr.text((x0 + x + R + 10, y0 + y), nm, fill=ink, font=ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{bold}.ttf", k), anchor="lm")
        L = 3600 / AS * U; dr.line([x0 + 24, y0 + S - 26, x0 + 24 + L, y0 + S - 26], fill="#E0E0E0", width=4); dr.text((x0 + 24 + L / 2, y0 + S - 34), "1°", fill="#E0E0E0", font=F(28), anchor="ms")
    W.save(sys.argv[1]); print(W.size)
