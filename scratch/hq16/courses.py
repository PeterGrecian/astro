"""Find brick courses in a daytime HQ16 still: tile the image, take the column-mean of the
vertical gradient in each tile, FFT it, and report tiles with a strong periodic peak
(period 4-80 px). The period in full-res pixels, with the plate scale (19.9"/photosite,
epoch 1 solve) and a course height, gives distance. Args: image.jpg [course_mm=76]"""
import sys, numpy as np
from PIL import Image
im = np.asarray(Image.open(sys.argv[1]).convert("L"), float)
course = float(sys.argv[2]) if len(sys.argv) > 2 else 76.0
H, W = im.shape; T = 256; res = []
for y0 in range(0, H - T + 1, T // 2):
    for x0 in range(0, W - T + 1, T // 2):
        t = im[y0:y0+T, x0:x0+T]
        if t.std() < 4: continue
        prof = np.diff(t.mean(1)); prof -= prof.mean()
        sp = np.abs(np.fft.rfft(prof * np.hanning(len(prof)), 4096)) ** 2
        f = np.fft.rfftfreq(4096)
        ok = (f > 1/80) & (f < 1/4)
        k = np.argmax(sp * ok); snr = sp[k] / np.median(sp[ok])
        res.append((snr, x0, y0, 1 / f[k], t.std()))
res.sort(reverse=True)
scale = 19.9 / 206265  # rad per photosite
for snr, x0, y0, per, sd in res[:12]:
    d = course / 1000 / (per * scale)
    print(f"tile x {x0:4d}-{x0+T:4d} y {y0:4d}-{y0+T:4d}  period {per:5.1f} px  snr {snr:6.1f}  -> {d:5.1f} m at {course:.0f} mm/course")
