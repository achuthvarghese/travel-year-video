"""Roads, rivers, lakes and towns for the 'trail' look (Natural Earth, public domain). Downloaded once into the cache."""
import json,math,os,subprocess
import numpy as np,cv2
U="https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
SRC=dict(town="ne_10m_urban_areas",river="ne_10m_rivers_lake_centerlines_scale_rank",lake="ne_10m_lakes",road="ne_10m_roads")
def parts(g):
    k,c=g["type"],g["coordinates"]
    return {"LineString":lambda:[c],"MultiLineString":lambda:c,"Polygon":lambda:[c[0]],"MultiPolygon":lambda:[p[0] for p in c]}.get(k,lambda:[])()
def load(cache,src=None):
    """returns {kind:[world-coordinate arrays, boxes, rank]} or {} when the download is not possible"""
    f=f"{cache}/streets.npz"
    if not os.path.exists(f):
        o={}
        for k,n in SRC.items():
            p=f"{src or cache}/{n}.geojson"
            if not os.path.exists(p): subprocess.run(["curl","-sSfL","-m","300","-o",p,U+n+".geojson"],capture_output=True)
            try: F=json.load(open(p))["features"]
            except Exception: return {}
            P,R=[],[]
            for q in F:
                pr=q["properties"]
                if not q["geometry"] or (k=="road" and pr.get("featurecla")=="Ferry"): continue
                for a in parts(q["geometry"]):
                    a=np.array(a,float)[:,:2]
                    if len(a)>1: P.append(np.c_[(a[:,0]+180)/360,(1-np.arcsinh(np.tan(np.radians(np.clip(a[:,1],-84,84))))/math.pi)/2]);R.append((0 if "Major" in str(pr.get("type")) else 1) if k=="road" else pr.get("scalerank") or 0)
            o[k+"_v"]=np.vstack(P);o[k+"_n"]=np.array([len(x) for x in P]);o[k+"_r"]=np.array(R)
            if not src: os.remove(p)
        np.savez_compressed(f,**o)
    z=np.load(f);o={}
    for k in SRC:
        v,n=z[k+"_v"],z[k+"_n"];e=np.cumsum(n);s=e-n;o[k]=(v,s,e,np.c_[np.minimum.reduceat(v,s),np.maximum.reduceat(v,s)],z[k+"_r"])
    return o
def paint(im,v,D,sc,w):
    """draw the vector map under the routes; w is the map width in world units"""
    if not D: return im
    H,W=im.shape[:2];box=(v.x-2.2*v.w,v.y-4.5*v.w,v.x+2.2*v.w,v.y+2*v.w);near=min(1,max(0,(.075-w)/.045))
    def pick(k,keep=None):
        V,s,e,B,R=D[k];m=(B[:,2]>box[0])&(B[:,0]<box[2])&(B[:,3]>box[1])&(B[:,1]<box[3])
        if keep is not None: m&=keep(R)
        for a in np.where(m)[0]:
            q=v.pr(V[s[a]:e[a]])*sc;ok=np.isfinite(q[:,0])&(np.abs(q)<9000).all(1)
            if ok.sum()>1: yield (q[ok]*16).astype(np.int32),bool(ok.all())
    if near<=0: return im
    ov=im.copy()
    for q,full in pick("town"):
        if full: cv2.fillPoly(ov,[q],(205,214,222),cv2.LINE_AA,4)
    for q,full in pick("lake"):
        if full: cv2.fillPoly(ov,[q],(232,205,164),cv2.LINE_AA,4)
    t=lambda x:max(1,round(x*sc))
    cv2.polylines(ov,[q for q,_ in pick("river")],False,(232,205,164),t(4),cv2.LINE_AA,4)
    A=[q for q,_ in pick("road",lambda R:R==1)] if w<.05 else [];M=[q for q,_ in pick("road",lambda R:R==0)]
    cv2.polylines(ov,A,False,(255,255,255),t(5),cv2.LINE_AA,4);cv2.polylines(ov,M,False,(120,180,228),t(9),cv2.LINE_AA,4);cv2.polylines(ov,M,False,(175,226,255),t(5),cv2.LINE_AA,4)
    yy=np.clip((np.linspace(0,1,H)[:,None,None]-.05)/.25,0,1).astype(np.float32)*near   # fade into the haze
    return np.clip(im+(ov.astype(np.float32)-im)*yy,0,255).astype(np.uint8)
