"""Glow-subtract astrocam subs with the night's skyglow-model (2x2-binned grey), plus the neighbour-median difference.
usage: deglow.py <night> <frame-id> [<frame-id>...]   (run via bigstore-run; writes ~/tmp/orionids/<night>/deglow/)"""
import os, sys, glob, numpy as np
from astropy.io import fits
sys.path.insert(0, os.path.expanduser("~/astro"))
from astro.skyglow import GlowModel
night, ids = sys.argv[1], sys.argv[2:]
R=f"/mnt/muppet/bigstore/astrocam-frames/{night}"; out=os.path.expanduser(f"~/tmp/orionids/{night}/deglow"); os.makedirs(out,exist_ok=True)
files=sorted(glob.glob(f"{R}/[0-2][0-9]/*.fits.fz"),key=os.path.basename); idx={os.path.basename(f).split(".")[0]:i for i,f in enumerate(files)}
G=GlowModel(f"{R}/skyglow-model.npz")
def binned(i):
    with fits.open(files[i]) as h: a=h[1].data.astype(np.float32); hdr=h[1].header
    return a.reshape(a.shape[0]//2,2,a.shape[1]//2,2).sum((1,3)), hdr
from scipy import ndimage as nd
def clean(g):
    # 1) fixed quad-Bayer checker: period-2 mean pattern of the high-passed frame
    hp=g-nd.median_filter(g,7); lo,hi=np.percentile(hp,[2,98]); ok=(hp>lo)&(hp<hi)
    for i in range(2):
        for j in range(2):
            v=hp[i::2,j::2]; g[i::2,j::2]-=np.median(v[ok[i::2,j::2]])
    # 2) row then column banding: median of each line over unmasked sky (stars clipped), minus its smooth trend
    hp=g-nd.median_filter(g,(1,31)) if False else g-nd.uniform_filter(nd.median_filter(g,9),61)
    m=np.abs(hp-np.median(hp))<3*1.4826*np.median(np.abs(hp-np.median(hp)))
    for ax in (1,0):
        v=np.where(m,hp,np.nan); prof=np.nanmedian(v,axis=ax); prof=np.nan_to_num(prof-nd.median_filter(np.nan_to_num(prof),31))
        g-=prof[:,None] if ax==1 else prof[None,:]; hp-=prof[:,None] if ax==1 else prof[None,:]
    return g
done={}
def deglow(i):
    if i not in done:
        a,hdr=binned(i); g,amp,rms,lev=G.subtract(a,return_fit=True); g=clean(g); done[i]=(g,hdr)
        print(os.path.basename(files[i]),hdr.get("DATE-OBS"),"amp",np.round(amp,2),"sky rms",round(rms,2),"level",round(lev,1))
    return done[i]
for n in ids:
    i=idx[n]
    for j in (i-1,i,i+1):
        g,hdr=deglow(j); tag="" if j==i else ("-prev" if j<i else "-next")
        h=fits.Header(); h["DATE-OBS"]=hdr.get("DATE-OBS"); h["COMMENT"]="2x2-binned grey sum minus skyglow-model glow; pixel = full-res/2"
        fits.writeto(f"{out}/{n}{tag}-deglow.fits",g.astype(np.float32),h,overwrite=True)
    nb=[deglow(j)[0] for j in (i-2,i-1,i+1,i+2) if 0<=j<len(files)]
    fits.writeto(f"{out}/{n}-diff.fits",(deglow(i)[0]-np.median(nb,0)).astype(np.float32),overwrite=True)
print(out)
