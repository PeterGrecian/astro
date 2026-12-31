"""HQ16 detrans rate/angle + field_solve predicted from a cammodel json. args: model.json ..."""
import json,sys,os,numpy as np
sys.path.insert(0,os.path.expanduser("~/astro"))
from astro.skyglow import CameraModel
W,H=2028,1520; lat=np.radians(51.3948); om=2*np.pi/86164.09
# axis to the north celestial pole in ENU; sky turns clockwise about it seen from inside => rotate by -om*t
P=np.array([0,np.cos(lat),np.sin(lat)])
def rot(V,a):
    c,s=np.cos(a),np.sin(a); return V*c+np.cross(P,V)*s+np.outer(V@P,P)*(1-c)
for f in sys.argv[1:]:
    m=CameraModel(json.load(open(f)))
    gx,gy=np.meshgrid(np.linspace(200,W-200,9),np.linspace(150,H-150,7)); gx,gy=gx.ravel(),gy.ravel()
    V=m.unproject(gx,gy).reshape(-1,3)
    x0,y0=m.project(rot(V,om*300)); x1,y1=m.project(rot(V,-om*300))
    dx,dy=x1-x0,y1-y0; v=np.hypot(dx,dy)/600; ang=np.degrees(np.arctan2(dy,dx))
    mx,my=np.median(dx),np.median(dy); vv=np.hypot(mx,my)/600
    print(os.path.basename(f),f"v {vv:.4f} px/s  v_frac {vv/W:.4e}  angle {np.degrees(np.arctan2(my,mx)):.1f}  spread v {v.min():.3f}-{v.max():.3f} ang {ang.min():.1f}..{ang.max():.1f}")
