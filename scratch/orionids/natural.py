"""A natural-looking colour picture of one astrocam sub: glow kept, trees kept, gentle stretch, optional zoom inset.
usage: natural.py <night> <frame-id> [x0 y0 x1 y1 (full-res inset box)] [--stack=N] [--sky=0.11] [--asinh=3]   (run via bigstore-run; -> ~/tmp/orionids/<night>/natural-<id>.jpg)
No background subtraction (that is what made the harsh look): black level off, white balance on the sky's
median colour pulled most of the way to neutral, asinh stretch from a dark point just under the sky."""
import os, sys, glob, numpy as np, cv2
from astropy.io import fits
opts={k[2:]:v for k,v in (a.split("=",1) for a in sys.argv[1:] if a.startswith("--"))}; args=[a for a in sys.argv[1:] if not a.startswith("--")]
night, fid = args[0], args[1]; box=list(map(int,args[2:6])) if len(args)>=6 else None
R=f"/mnt/muppet/bigstore/astrocam-frames/{night}"; f=glob.glob(f"{R}/*/{fid}.fits.fz")[0]
out=os.path.expanduser(f"~/tmp/orionids/{night}"); os.makedirs(out,exist_ok=True)
with fits.open(f) as h: raw=h[1].data.astype(np.float32); hdr=h[1].header
black=float(hdr.get("BLACKLVL",64)); raw=np.clip(raw-black,0,None)
STACK=int(opts.get("stack",0))      # >0: mean of +/-STACK subs for sky/trees/stars, meteor pasted from its own sub
if STACK:
    from scipy import ndimage as nd
    files=sorted(glob.glob(f"{R}/[0-2][0-9]/*.fits.fz"),key=os.path.basename); i=[os.path.basename(p).split(".")[0] for p in files].index(fid)
    nb=[np.clip(fits.getdata(files[j]).astype(np.float32)-black,0,None) for j in range(i-STACK,i+STACK+1) if j!=i and 0<=j<len(files)]
    near=np.median([nb[STACK-2],nb[STACK-1],nb[STACK],nb[STACK+1]],0)       # the 4 closest subs
    d=nd.gaussian_filter(raw-near,2); sg=1.4826*np.median(np.abs(d-np.median(d)))
    lab,_=nd.label(d>4*sg); sizes=np.bincount(lab.ravel()); sizes[0]=0
    met=nd.binary_dilation(lab==np.argmax(sizes),iterations=6)              # the biggest new thing in this sub = the meteor
    meteor=np.where(met,nd.gaussian_filter(np.clip(raw-near,0,None),0.8),0)
    raw=np.mean(nb+[raw],0); raw[met]=np.mean(nb,0)[met]; raw+=meteor   # stack, meteor pixels from this sub only
    print("stack",len(nb)+1,"subs; meteor pixels",int(met.sum()))
# full-res demosaic (RGGB); 10-bit data -> 16-bit for cv2
rgb=cv2.cvtColor(np.clip(raw*64,0,65535).astype(np.uint16),cv2.COLOR_BayerRG2RGB).astype(np.float32)/64
sky=np.median(rgb[::8,::8].reshape(-1,3),0)                      # city sky colour
g=sky[1]/sky; gain=g*np.array([1.0,1.0,0.97])                   # sky to neutral, a hair warm
rgb*=gain[None,None,:]
# flatten glow gradient + per-channel vignetting: a smooth 2D polynomial per channel fitted to SKY pixels only
# (night's sky mask, stars clipped), so nothing small-scale is touched and the trees get no halo.
sys.path.insert(0,os.path.expanduser("~/astro")); from astro.skyglow import GlowModel
G=GlowModel(f"{R}/skyglow-model.npz"); H,W=raw.shape
skym=cv2.resize(G.sky_mask((H//2,W//2),erode=1).astype(np.uint8),(W,H),interpolation=cv2.INTER_NEAREST).astype(bool)
st=16; yy,xx=np.mgrid[0:H:st,0:W:st]; u,v=xx/W*2-1,yy/H*2-1
A=np.stack([u**i*v**j for i in range(5) for j in range(5-i)],-1).reshape(-1,15)
small_rgb=cv2.resize(rgb,(W//st,H//st),interpolation=cv2.INTER_AREA)[:yy.shape[0],:yy.shape[1]].reshape(-1,3)
ok=skym[::st,::st][:yy.shape[0],:yy.shape[1]].ravel()
FLAT=0.85; uu,vv=np.meshgrid(np.linspace(-1,1,W),np.linspace(-1,1,H))
for c in range(3):
    y=small_rgb[:,c]; k=ok.copy()
    for _ in range(3):
        co=np.linalg.lstsq(A[k],y[k],rcond=None)[0]; r=y-A@co; k=ok&(np.abs(r)<2.5*np.std(r[k]))
    surf=sum(co[n]*uu**i*vv**j for n,(i,j) in enumerate((i,j) for i in range(5) for j in range(5-i)))
    rgb[:,:,c]-=FLAT*(surf-np.median(surf[skym])).astype(np.float32)
sky=np.median(rgb[skym][::64],0); rgb*=(sky.mean()/sky)[None,None,:]      # re-neutralise after flattening
# colour-noise only: blur chroma, keep luminance nearly untouched
L=rgb.mean(2); skyL=np.median(L[skym][::16]); hi=np.percentile(L[::4,::4],99.97)
SKY_OUT=float(opts.get("sky",0.11)); a=float(opts.get("asinh",3.0))
def curve(v,lo): return np.arcsinh(a*np.clip((v-lo)/(hi-lo),0,None))/np.arcsinh(a)
lo0,lo1=0.0,skyL                                   # dark point chosen so the sky lands at SKY_OUT: dark grey, trees darker
for _ in range(40):
    lo=(lo0+lo1)/2; (lo0,lo1)=(lo,lo1) if curve(skyL,lo)>SKY_OUT else (lo0,lo)
img=np.clip(curve(rgb,lo),0,1)
lum=img.mean(2,keepdims=True); img=np.clip(lum+0.9*(img-lum),0,1)  # a touch of saturation back
img8=(img*255+0.5).astype(np.uint8)[:,:,::-1]                       # BGR for cv2
ycc=cv2.cvtColor(img8,cv2.COLOR_BGR2YCrCb); ycc[:,:,0]=cv2.GaussianBlur(ycc[:,:,0],(0,0),0.7)
for c in (1,2): ycc[:,:,c]=cv2.GaussianBlur(ycc[:,:,c],(0,0),4)
img8=cv2.cvtColor(ycc,cv2.COLOR_YCrCb2BGR)
base=f"{out}/natural-{fid}"+(f"-stack{2*STACK+1}" if STACK else "")
cv2.imwrite(base+".jpg",img8,[cv2.IMWRITE_JPEG_QUALITY,93])
small=cv2.resize(img8,(1920,1080),interpolation=cv2.INTER_AREA)
if box:
    x0,y0,x1,y1=box; crop=img8[y0:y1,x0:x1]
    s=min(760/crop.shape[1],560/crop.shape[0]); crop=cv2.resize(crop,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4 if s>1 else cv2.INTER_AREA)
    q=1920/W; cv2.rectangle(small,(int(x0*q),int(y0*q)),(int(x1*q),int(y1*q)),(200,200,200),1)
    H,W=crop.shape[:2]; X,Y=small.shape[1]-W-16,small.shape[0]-H-16
    small[Y-2:Y+H+2,X-2:X+W+2]=200; small[Y:Y+H,X:X+W]=crop
    cv2.imwrite(base+"-crop.jpg",img8[y0:y1,x0:x1],[cv2.IMWRITE_JPEG_QUALITY,95])
t=hdr.get("DATE-OBS","")[:19].replace("T"," ")
cv2.putText(small,f"astrocam  {t} UTC  "+(f"{(2*STACK+1)*15/60:.1f} min stack, meteor from its 15 s frame" if STACK else "15 s"),(16,small.shape[0]-16),cv2.FONT_HERSHEY_SIMPLEX,0.7,(170,170,170),1,cv2.LINE_AA)
cv2.imwrite(base+"-share.jpg",small,[cv2.IMWRITE_JPEG_QUALITY,92])
print("sky rgb",np.round(sky,1),"gain",np.round(gain,2),"->",base+"-share.jpg")
