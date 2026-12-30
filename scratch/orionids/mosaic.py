"""Where is the 'mosaic' in a deglowed binned frame? periodic power (2D FFT peaks), mean by (y mod p, x mod p), and steps at 24-px block edges."""
import sys, numpy as np
from astropy.io import fits
from scipy import ndimage as nd
a=fits.getdata(sys.argv[1]).astype(np.float64); H,W=a.shape
r=a-nd.median_filter(a,9); r=np.clip(r,*np.percentile(r,[1,99]))
for p in (2,4,8,24,48):
    m=np.array([[r[i::p,j::p].mean() for j in range(p)] for i in range(p)])
    print(f"period {p:2d}: pattern p-p {np.ptp(m):.3f}  rms {m.std():.3f}  (pixel rms {r.std():.3f})")
F=np.abs(np.fft.rfft2(r-r.mean()))**2; F[0,0]=0
fy=np.fft.fftfreq(H); fx=np.fft.rfftfreq(W)
F2=nd.maximum_filter(F,5); pk=np.argwhere((F==F2)&(F>50*np.median(F)))
pk=sorted(pk,key=lambda q:-F[q[0],q[1]])[:12]
for q in pk: print(f"  peak  period y {1/fy[q[0]] if fy[q[0]] else np.inf:8.1f}  x {1/fx[q[1]] if fx[q[1]] else np.inf:8.1f}  power x{F[q[0],q[1]]/np.median(F):.0f} median")
# large-scale blockiness: column/row mean profiles of the smooth residual
s=nd.uniform_filter(a,15); rowm=np.median(a,1); colm=np.median(a,0)
for nm,v in (("rows",rowm),("cols",colm)):
    d=np.abs(np.diff(v)); k=np.argsort(d)[-6:][::-1]; print(f"{nm}: biggest steps at",[(int(i),round(float(d[i]),2)) for i in k],"median step",round(float(np.median(d)),3))
