"""NASA satellite tiles (GIBS) -> map layers with terrain relief, cached on disk."""
import os,math,time,urllib.request,urllib.error
import cv2,numpy as np
from concurrent.futures import ThreadPoolExecutor
B="https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/"
SRC=dict(bm=("BlueMarble_ShadedRelief_Bathymetry/default/GoogleMapsCompatible_Level8/%d/%d/%d.jpeg",8),rl=("ASTER_GDEM_Greyscale_Shaded_Relief/default/GoogleMapsCompatible_Level12/%d/%d/%d.jpg",12))
class Blocked(Exception): pass
def tile(c,kind,z,x,y):
    n=2**z;x%=n;f=f"{c}/tiles/{kind}_{z}_{y}_{x}"
    if y<0 or y>=n: return None
    if os.path.exists(f):
        b=open(f,"rb").read();return b or None
    for k in range(4):
        try: b=urllib.request.urlopen(B+SRC[kind][0]%(z,y,x),timeout=30).read();open(f,"wb").write(b);return b
        except urllib.error.HTTPError as e:
            if e.code in(400,404): open(f,"wb").close();return None
            if e.code==403: raise Blocked("MAP_BLOCKED: gibs.earthdata.nasa.gov is not reachable (403). The user must allow this domain.")
        except urllib.error.URLError as e:
            if "403" in str(e): raise Blocked("MAP_BLOCKED: gibs.earthdata.nasa.gov is not reachable. The user must allow this domain.")
        time.sleep(1+k)
    return None
def mosaic(c,kind,z,x0,y0,x1,y1,want=None):
    """box in world units (0..1, x may run past the edges)"""
    n=2**z;X0,Y0=math.floor(x0*n),max(0,math.floor(y0*n));X1,Y1=math.floor(x1*n-1e-9),min(n-1,math.floor(y1*n-1e-9))
    js=[(x,y) for y in range(Y0,Y1+1) for x in range(X0,X1+1) if want is None or want((x+.5)/n,(y+.5)/n)]
    im=np.zeros(((Y1-Y0+1)*256,(X1-X0+1)*256,3) if kind=="bm" else ((Y1-Y0+1)*256,(X1-X0+1)*256),np.uint8);ok=np.zeros((Y1-Y0+1,X1-X0+1),np.float32)
    with ThreadPoolExecutor(16) as p: R=list(p.map(lambda j:tile(c,kind,z,*j),js))
    for (x,y),b in zip(js,R):
        t=cv2.imdecode(np.frombuffer(b,np.uint8),1 if kind=="bm" else 0) if b else None
        if t is not None: im[(y-Y0)*256:(y-Y0+1)*256,(x-X0)*256:(x-X0+1)*256]=t;ok[y-Y0,x-X0]=1
    return im,X0*256,Y0*256,ok
class Layer:
    def __init__(s,f,z,x0,y0,maxw,wrap=False):
        s.n=256*2**z;s.x0,s.y0,s.maxw,s.wrap=x0,y0,maxw,wrap;k=0;s.p=[]
        while os.path.exists(f"{f}.{k}.npy"): s.p.append(np.load(f"{f}.{k}.npy",mmap_mode="r"));k+=1
        h,w=s.p[0].shape[:2];s.box=(x0/s.n,y0/s.n,(x0+w)/s.n,(y0+h)/s.n)
def pyramid(f,im):
    k=0
    while True:
        np.save(f"{f}.{k}.npy",im);k+=1
        if min(im.shape[:2])<=400: break
        im=cv2.pyrDown(im)
def cached(c,key,make):
    f=f"{c}/layers/{key}";m=f+".txt"
    if not os.path.exists(m):
        im,x0,y0=make();pyramid(f,im);open(m,"w").write(f"{x0} {y0}")
    return f,*map(int,open(m).read().split())
def flat(c,z,x0,y0,x1,y1): im,a,b,_=mosaic(c,"bm",z,x0,y0,x1,y1);return im,a,b
def relief(c,z,box,near):
    """satellite colour x fine terrain shading; only tiles close to the route are fetched"""
    r,rx,ry,ok=mosaic(c,"rl",z,*box,want=near);n=256*2**z;zb=min(8,z);k=2**(z-zb);H0,W0=r.shape
    b,bx,by,_=mosaic(c,"bm",zb,rx/n,ry/n,(rx+W0)/n,(ry+H0)/n)
    a=cv2.GaussianBlur(cv2.resize(cv2.erode(np.pad(ok,1),np.ones((3,3)))[1:-1,1:-1] if min(ok.shape)>6 else ok,(W0,H0),interpolation=cv2.INTER_NEAREST),(0,0),70)
    e=np.minimum(np.minimum(np.arange(W0),np.arange(W0)[::-1])[None],np.minimum(np.arange(H0),np.arange(H0)[::-1])[:,None]);out=np.empty((H0,W0,3),np.uint8)
    water=cv2.morphologyEx((np.abs(r.astype(np.int16)-88)<3).astype(np.uint8),cv2.MORPH_OPEN,np.ones((7,7),np.uint8))
    for y in range(0,H0,512):
        s=slice(y,min(H0,y+512));h=s.stop-y;M=np.array([[1/k,0,rx/k-bx+.5/k-.5],[0,1/k,(ry+y)/k-by+.5/k-.5]])
        col=cv2.warpAffine(b,M,(W0,h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        f=np.clip((r[s]/142.)**.75,.5,1.45).astype(np.float32);f[(water[s]>0)|(r[s]==0)]=1;f=1+(f-1)*a[s]*np.clip(e[s]/300,0,1).astype(np.float32);out[s]=np.clip(col*f[...,None],0,255)
    return out,rx,ry
