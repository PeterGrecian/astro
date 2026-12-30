#!/usr/bin/env python3
"""Sky surface brightness from stars and the sky around them, frame by frame.
mu = V - 2.5 log10((S/A)/F): F star flux summed over photosites, S local sky above
black per photosite, A arcsec^2 per photosite at that spot (from the camera model).
Vignetting cancels because star and sky are measured in the same place."""
import sys,csv,json,os
import numpy as np
from astropy.io import fits
from astropy.time import Time
from astropy.coordinates import SkyCoord,AltAz,EarthLocation
import astropy.units as u
sys.path.insert(0,os.path.expanduser('~/astro'))
from astro.skyglow import CameraModel
R='/mnt/bigstore/astro-data/'
hip=np.load(os.path.expanduser('~/astro/scratch/saturn-walk/hip75-allsky.npy'))
hip=hip[(hip[:,2]>2)&(hip[:,2]<5.6)]
all_h=np.load(os.path.expanduser('~/astro/scratch/saturn-walk/hip75-allsky.npy'))
loc=EarthLocation(lat=51.3948*u.deg,lon=-0.2923*u.deg,height=30*u.m)
def run(label,model,csvf,black,half,hours=(22,23,0,1,2,3),nf=8):
    cm=CameraModel(model)
    rows=[r for r in csv.DictReader(open(csvf)) if r.get('filename') and (not r.get('cover') or r['cover']=='open')]
    rows=[r for r in rows if int(r['iso_utc'][11:13]) in hours]
    rows.sort(key=lambda r:float(r['mean'])); dark=rows[:max(nf*3,len(rows)//5)]
    dark=sorted(dark,key=lambda r:int(r['epoch_ms']))[::max(1,len(dark)//nf)][:nf]
    out=[];stops=[]
    for r in dark:
        f=r['filename'].replace('/home/peter/',R)
        if not os.path.exists(f): continue
        with fits.open(f) as h:
            hd=[x for x in h if x.data is not None][0]; d=hd.data.astype(float); exp=float(hd.header.get('EXPTIME',r.get('exptime') or 60))
        H,W=d.shape; t=Time(int(r['epoch_ms'])/1000,format='unix')+exp/2*u.s
        aa=SkyCoord(hip[:,0]*u.deg,hip[:,1]*u.deg).transform_to(AltAz(obstime=t,location=loc))
        keep=aa.alt.deg>30
        az,alt=np.radians(aa.az.deg[keep]),np.radians(aa.alt.deg[keep]); V=hip[keep,2]
        v=np.stack([np.sin(az)*np.cos(alt),np.cos(az)*np.cos(alt),np.sin(alt)],-1)
        x,y=cm.project(v); x,y=x*2,y*2
        stops.append(np.log2((float(r['mean'])-black)*60/exp))
        for i in range(len(V)):
            xi,yi=int(round(x[i])),int(round(y[i])); o=half+14
            if not(o<xi<W-o and o<yi<H-o): continue
            xi&=~1; yi&=~1
            P=d[yi-o:yi+o,xi-o:xi+o]; n=2*o
            yy,xx=np.mgrid[:n,:n]; inner=(abs(yy-o)<half)&(abs(xx-o)<half)
            bg=np.zeros_like(P)
            for a in (0,1):
                for b in (0,1):
                    m=((yy%2==a)&(xx%2==b)); bg[m]=np.median(P[m&~inner])
            F=(P-bg)[inner].sum(); S=bg[~inner].mean()-black
            if P.max()>=0.95*d.max() or F<=0 or S<=0: continue
            # other Hipparcos stars inside the box spoil it
            e=1e-3; 
            c=SkyCoord(az=aa.az[keep][i],alt=aa.alt[keep][i],frame=AltAz(obstime=t,location=loc))
            def u_(a,b): return np.array([np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)])
            p0=cm.project(u_(az[i],alt[i])); p1=cm.project(u_(az[i]+e/np.cos(alt[i]),alt[i])); p2=cm.project(u_(az[i],alt[i]+e))
            J=abs((p1[0]-p0[0])*(p2[1]-p0[1])-(p1[1]-p0[1])*(p2[0]-p0[0]))/(e*e)*4  # photosites per rad^2
            A=(206265**2)/J
            out.append((V[i],F,S,A,V[i]-2.5*np.log10((S/A)/F),y[i]/H,exp))
    a=np.array(out)
    if not len(a): print(label,'no stars'); return
    print(f"{label}: frames {len(stops)} stars {len(a)} exp {a[0,6]:.1f} stops(60s) {np.median(stops):.2f}  mu med {np.median(a[:,4]):.2f} IQR {np.percentile(a[:,4],25):.2f}..{np.percentile(a[:,4],75):.2f}  bright V<4.5 {np.median(a[a[:,0]<4.5,4]):.2f} n={int((a[:,0]<4.5).sum())}  top half {np.median(a[a[:,5]<.5,4]):.2f}  arcsec/ps {np.median(np.sqrt(a[:,3])):.1f} skyADU {np.median(a[:,2]):.1f}")
A=R+'astrocam-frames/';E=R+'eclipticam-frames/night/'
run('astrocam 09-21 CONTROL (18.1)',os.path.expanduser('~/astro/astrocam/cammodel-2026-09-22.json'),A+'2026-09-21/brightness.csv',64,20)
run('astrocam 10-07',A+'2026-10-07/skyglow-cammodel-night.json',A+'2026-10-07/brightness.csv',64,20)
vm=os.path.expanduser('~/astro/eclipticam-v3w/cammodel-2026-10-07.json')
for n in ('2026-10-07','2026-10-09'):
    run('v3w '+n,vm,E+n+'/brightness.csv',64,14)
