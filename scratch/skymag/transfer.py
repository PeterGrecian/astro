#!/usr/bin/env python3
"""Same-sky transfers: pair frames in time on clear dark frames, compare sky above black."""
import csv,glob,os,numpy as np
from astropy.io import fits
R='/mnt/bigstore/astro-data/';A=R+'astrocam-frames/';E=R+'eclipticam-frames/night/'
def rd(f):
    o=[]
    for r in csv.DictReader(open(f)):
        try:
            if r.get('cover') not in (None,'','open'): continue
            if int(r['iso_utc'][11:13]) not in (22,23,0,1,2,3,4): continue
            o.append((int(r['epoch_ms']),float(r['mean']),float(r.get('exptime') or 60),r.get('filename','')))
        except Exception: pass
    return o
print('astrocam / v3w, sky above black at 60 s equivalent (mag = 2.5log10 ratio)')
for n in ['2026-09-21','2026-09-30','2026-10-05','2026-10-07','2026-10-09','2026-10-10','2026-10-11','2026-10-13','2026-10-17','2026-10-20','2026-10-21','2026-10-27']:
    try: a=rd(A+n+'/brightness.csv');e=rd(E+n+'/brightness.csv')
    except Exception as x: print(n,'missing');continue
    if not a or not e: print(n,'empty');continue
    et=np.array([x[0] for x in e]);em=np.array([x[1] for x in e])
    p=[]
    for t,m,x,_ in a:
        i=np.argmin(abs(et-t))
        if abs(et[i]-t)<40000 and m>64 and em[i]>64: p.append(((m-64)*60/x,em[i]-64))
    p=np.array(p)
    if len(p)<20: print(n,'few',len(p));continue
    q=p[p[:,1]<=np.percentile(p[:,1],25)]
    print(n,'n',len(q),'exp',a[0][2],'astro %.1f v3w %.1f ratio %.3f IQR %.3f..%.3f  mag %.2f'%(np.median(q[:,0]),np.median(q[:,1]),np.median(q[:,0]/q[:,1]),*np.percentile(q[:,0]/q[:,1],[25,75]),2.5*np.log10(np.median(q[:,0]/q[:,1]))))
print('hq16 / v3w')
for n in ['2026-10-14','2026-10-20','2026-10-21','2026-10-27','2026-10-30']:
    fs=sorted(glob.glob(E+n+'/hq16/0[0-4]/*.fits.fz'))[::20]
    if not fs: print(n,'no hq16');continue
    e=rd(E+n+'/brightness.csv');et=np.array([x[0] for x in e]);em=np.array([x[1] for x in e])
    o=[]
    for f in fs[:25]:
        t=int(os.path.basename(f).split('.')[0]);i=np.argmin(abs(et-t))
        if abs(et[i]-t)>60000: continue
        with fits.open(f) as h:
            hd=[x for x in h if x.data is not None][0];d=hd.data;ex=float(hd.header.get('EXPTIME',60))
        o.append((np.mean(d[::4,::4])-256,em[i]-64,ex,np.median(d[::4,::4]),d.max()))
    o=np.array(o)
    if not len(o): continue
    print(n,'n',len(o),'exp',o[0,2],'hq16 mean-256 %.1f median %.0f max %.0f v3w %.2f ratio %.2f IQR %.2f..%.2f'%(np.median(o[:,0]),np.median(o[:,3]),o[:,4].max(),np.median(o[:,1]),np.median(o[:,0]/o[:,1]),*np.percentile(o[:,0]/o[:,1],[25,75])))
print('canon / astrocam')
for n in sorted(os.path.basename(x) for x in glob.glob(R+'canon-frames/2026-08-*'))[-8:]:
    try: c=rd(R+'canon-frames/'+n+'/brightness.csv');a=rd(A+n+'/brightness.csv')
    except Exception: print(n,'missing');continue
    if len(c)<10 or len(a)<10: print(n,'few');continue
    at=np.array([x[0] for x in a]);am=np.array([x[1] for x in a]);p=[]
    for t,m,x,_ in c:
        i=np.argmin(abs(at-t))
        if abs(at[i]-t)<60000 and am[i]>64:p.append((m-2048,(am[i]-64)*60/a[i][2]))
    p=np.array(p)
    if len(p)<5: print(n,'few pairs');continue
    q=p[p[:,1]<=np.percentile(p[:,1],25)]
    print(n,'n',len(q),'canon-2048 %.0f astro60 %.1f ratio %.1f stops %.2f'%(np.median(q[:,0]),np.median(q[:,1]),np.median(q[:,0]/q[:,1]),np.log2(np.median(q[:,0]))))
