"""Turn config.json into animation legs, camera path and frames."""
import json,math,os,bisect
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
import numpy as np,cv2
from core import load,clean,flights,hv
from draw import *
import draw,maps,weather
FPS=30

def hexc(h): h=h.lstrip("#");return tuple(int(h[i:i+2],16)/255 for i in(0,2,4))
class Video:
    def __init__(s,cfg,cache,sc=.5,need_maps=True):
        s.c=cfg;s.cache=cache;s.sc=sc;s.Z=ZoneInfo(cfg["tz"]);s.set_look(cfg.get("look","satellite"));y=cfg["year"]
        for d in("tiles","layers"): os.makedirs(f"{cache}/{d}",exist_ok=True)
        draw.ensure_assets(cache);s.y0=datetime(y,1,1,tzinfo=s.Z).timestamp();s.y1=datetime(y+1,1,1,tzinfo=s.Z).timestamp()
        T=clean(load(cfg["file"]));T=T[(T[:,0]>=s.y0)&(T[:,0]<s.y1)];s.F=set(np.round(T[flights(T),0],1).tolist())
        s.hx=(cfg["bases"][0]["lon"]+180)/360;th=[T[0]]
        for q in T[1:]:
            if hv(th[-1][1:],q[1:])[0]>=1 or round(q[0],1) in s.F or round(th[-1][0],1) in s.F: th.append(q)
        th=np.array(th);k=np.r_[0,np.cumsum(hv(th[:-1,1:],th[1:,1:]))];s.kt=th[:,0];s.kv=k*cfg["stats"]["km"]/max(k[-1],1)
        keep=np.ones(len(T),bool)
        for h in cfg["hide"]: keep&=hv(T[:,1:],np.repeat([h],len(T),0))>cfg["hide_km"]
        keep|=np.isin(np.round(T[:,0],1),list(s.F));s.T=T[keep];s.TX=s.wxy(s.T[:,1:]);s.brk=np.r_[True,hv(s.T[:-1,1:],s.T[1:,1:])>25]
        s.legs();s.camera()
        s.wx={};s.wmsg=None
        if cfg["weather"]:
            P=[(b["lat"],b["lon"]) for b in cfg["bases"]]+[(o[2],o[3]) for g in s.G if g["k"]=="trip" for o in g["lb"]]
            last=min(datetime(y,12,31).date(),(datetime.now().date()-timedelta(days=6)));s.wx,s.wmsg=weather.fetch(cache,P,y,last.isoformat())
        if need_maps: s.load_maps()
    def set_look(s,name):
        """satellite: natural colours. neon: dark map, glowing line. vintage: paper map, red dashed line"""
        s.c["look"]=name;s.ac=hexc(s.c["accent"]);s.ink,s.shade=(1,1,1),(.04,.04,.05)
        if name=="vintage": s.ac=hexc(s.c["accent"]) if s.c["accent"].upper()!="#FFBD2E" else (.76,.15,.11);s.ink,s.shade=(.20,.13,.08),(.90,.83,.70)
    # ---- geometry
    def wxy(s,p):
        p=np.asarray(p,float).reshape(-1,2);x=(p[:,1]+180)/360;x=x-np.round(x-s.hx);return np.c_[x,(1-np.arcsinh(np.tan(np.radians(p[:,0])))/math.pi)/2]
    def km(s,t): return float(np.interp(t,s.kt,s.kv))
    def smooth(s,w):
        """light curve through sparse points so gaps bend instead of kinking"""
        q=[w[0]]
        for x in w[1:]:
            if np.linalg.norm(x-q[-1])>2.5e-5: q.append(x)
        q=np.array(q)
        if len(q)<3: return np.vstack([w[0],w[-1]]) if len(q)<2 else q
        e=np.vstack([2*q[0]-q[1],q,2*q[-1]-q[-2]]);o=[]
        for i in range(1,len(e)-2):
            a,b,c,d=e[i-1:i+3];L=np.linalg.norm(c-b);m1=(c-a)/(np.linalg.norm(b-a)+L+1e-12)*L;m2=(d-b)/(np.linalg.norm(d-c)+L+1e-12)*L;n=max(1,min(24,int(L/5.5e-5)));t=np.arange(n)[:,None]/n
            o.append((2*t**3-3*t**2+1)*b+(t**3-2*t**2+t)*m1+(3*t**2-2*t**3)*c+(t**3-t**2)*m2)
        return np.vstack(o+[q[-1:]])
    def legs(s):
        c=s.c;bp=np.array([(b["lat"],b["lon"]) for b in c["bases"]]);sel=[t for t in c["trips"] if t["show"] in(True,"auto")];s.dropped=[]
        import openings;n0,j0=openings.plan(c);budget=c["length"]-.5-n0/FPS+j0/FPS-2.1-.4-(3.3 if c["length"]<45 else 4.6)
        while True:
            G=s._build(sel,bp);tot=sum(g["d"] for g in G);k=budget/tot;auto=[t for t in sel if t["show"]=="auto"]
            if k>=.78 or not auto: break
            t=min(auto,key=lambda t:(t["t1"]-t["t0"])/86400+t["far_km"]/250);sel=[x for x in sel if x is not t];s.dropped.append(t["title"])
        k=min(k,1.45);t=2.1
        for g in G: g["d"]*=k;g["s"]=t;t+=g["d"];g["e"]=t
        s.G=G;s.END=t;s.pace=k;s.TL=.40;s.NB=int(round((t+s.TL+(3.3 if c["length"]<45 else 4.6))*FPS));s.I0=int(round((t+s.TL)*FPS))
        for g in G:
            if g["k"]=="lapse": s._lapse(g)
            else: s._path(g)
    def _build(s,sel,bp):
        G=[];T=s.T;cur=s.y0;last=T[-1,0];fd=lambda d:(lambda q:f"{q.day} {q.strftime('%b').upper()}")(datetime.strptime(d,"%Y-%m-%d"));home=lambda p:s.c["bases"][int(np.argmin(hv(np.repeat([p],len(bp),0),bp)))]
        flip=0
        for t in sel:
            if t["t0"]-cur>1.5*86400: G.append(dict(k="lapse",a=cur,b=t["t0"],d=.62+min(.75,(t["t0"]-cur)/86400/80)));cur=t["t0"]
            i0,i1=np.searchsorted(T[:,0],[t["t0"]-1,t["t1"]+1]);P=T[i0:i1];n0=len(G);st=[o for o in t["stops"] if o["show"] and not o["layover"]]
            fl=[k for k in range(len(P)-1) if round(P[k,0],1) in s.F];ed=[-1]+fl+[len(P)-1];title=t["title"].upper()
            for n in range(len(ed)-1):
                a,b=ed[n]+1,ed[n+1];q=P[a:b+1]
                if n==0 and len(q): q=np.vstack([[q[0,0],home(q[0,1:])["lat"],home(q[0,1:])["lon"]],q])
                if n==len(ed)-2 and len(q): q=np.vstack([q,[q[-1,0],home(q[-1,1:])["lat"],home(q[-1,1:])["lon"]]])
                S=[o for o in st if len(q) and q[0,0]-5400<=o["t"]<=q[-1,0]+5400 and o["t"]>=(P[ed[n],0] if n else 0)]
                L=hv(q[:-1,1:],q[1:,1:]).sum() if len(q)>1 else 0
                if S and L>12:
                    w=s.wxy(q[:,1:]);bx=np.ptp(w,axis=0);nw=max(bx[0]/.62,bx[1]/.72);follow=len(S)>=3 or (len(S)==2 and nw>.02);S=[o for k,o in enumerate(S) if k==0 or o["name"]!=S[k-1]["name"]];follow=follow and len(S)>=2;lb=[(o["name"],fd(o["date"]),o["lat"],o["lon"],o["cc"],o["date"]) for o in S]
                    if follow:
                        c=s.wxy([(o["lat"],o["lon"]) for o in S]);ds=np.linalg.norm(np.diff(c,axis=0),axis=1);w_=float(np.clip(2.7*np.median(ds) if len(ds) else nw,.0036,.022));G.append(dict(k="trip",w=w_,d=1.0+.50*len(S),br=None,ti=52,pts=w,lb=lb,b=q[-1,0],ch=title))
                    else: flip+=1;G.append(dict(k="trip",w=float(np.clip(nw,.0044,.04)),d=1.0+.28*(len(S)-1),br=(10,0,-12,6)[flip%4],ti=50,pts=w,lb=lb,b=q[-1,0],ch=title))
                if n<len(ed)-2 and b+1<len(P):
                    f0,f1=P[b],P[b+1];A,Bq=s.wxy([f0[1:],f1[1:]]);dv=Bq-A;Ln=float(np.linalg.norm(dv));N=np.array([dv[1],-dv[0]]);N=N if N[1]<0 else -N;u=np.linspace(0,1,80)[:,None]
                    fr=next((f for f in t["flights"] if abs(f["t1"]-f1[0])<4000),None);nm=fr["to"] if fr else home(f1[1:])["name"];hm=float(hv([f1[1:]],[[home(f1[1:])["lat"],home(f1[1:])["lon"]]])[0])<s.c["away_km"]
                    if hm: nm=home(f1[1:])["name"]
                    br=0 if dv[1]>0 else float(np.clip(math.degrees(math.atan2(dv[0],-dv[1])),-28,28));dt=datetime.fromtimestamp(f1[0],s.Z)
                    G.append(dict(k="trip",air=1,w=float(np.clip(.52*Ln+.022,.028,.30)),d=.80+min(.35,Ln*1.6),br=br,ti=42 if Ln<.10 else 30 if Ln<.2 else 20,pts=A+dv*u+N*.12*4*u*(1-u),lb=[(nm,f"{dt.day} {dt.strftime('%b').upper()}",f1[1],f1[2],fr["to_cc"] if fr else "",dt.strftime("%Y-%m-%d"))],b=f1[0],ch="HOMEWARD" if hm else title))
            for g in G[n0:]: g["a"]=cur;g["b"]=max(cur+60,g["b"]);cur=g["b"]
            if len(G)>n0: G[-1]["b"]=cur=max(cur,t["t1"])
        if last-cur>1.5*86400: G.append(dict(k="lapse",a=cur,b=last+1,d=.62+min(.75,(last-cur)/86400/80)))
        elif G: G[-1]["b"]=last+1
        return G
    def _lapse(s,g):
        i0,i1=np.searchsorted(s.T[:,0],[g["a"],g["b"]]);i1=max(i1,i0+2);i0=min(i0,len(s.T)-2);i1=min(i1,len(s.T));g["i"]=(i0,i1);d=np.r_[0,np.minimum(hv(s.T[i0:i1-1,1:],s.T[i0+1:i1,1:]),30)] if i1-i0>1 else np.zeros(1);c=np.cumsum(d+.05);g["cu"]=c/c[-1]
    def _path(s,g):
        q=g["pts"] if g.get("air") else s.smooth(g["pts"]);u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];n=max(500,95*len(g["lb"]));f=np.linspace(0,u[-1],n);Q=np.stack([np.interp(f,u,q[:,k]) for k in(0,1)],1);g["Q"],g["n"]=Q,n;g["S"]=gauss(Q,16 if g["br"] is None else 22);ix=[];lo=0
        for k,o in enumerate(g["lb"]):
            d=np.linalg.norm(Q-s.wxy([(o[2],o[3])]),axis=1);d[:lo]=9;m=len(g["lb"])
            if m>2 and k<m-1: d[min(n,lo+max(120,int(1.9*n/m))):]=9
            if g.get("air"): j=n-1
            else: j=lo+int(np.argmin(d[lo:]))
            ix.append(j);lo=j
        g["ix"]=ix;g["loop"]=np.linalg.norm(Q[0]-Q[-1])<.35*max(np.ptp(Q,axis=0).max(),1e-9)
    @staticmethod
    def prog(g,t): r=min(1,max(0,(t-g["s"])/g["d"]));return (.10 if g["br"] is None else .12)*r+(.90 if g["br"] is None else .88)*ease(r)
    def idx(s,g,t): i0,i1=g["i"];return min(len(s.T)-1,i0+int(np.searchsorted(g["cu"],min(1,max(0,(t-g["s"])/g["d"])))))
    def at(s,t): return next((g for g in s.G if t<g["e"]),None)
    def camera(s):
        LX=np.vstack([s.TX[g["i"][0]:g["i"][1]] for g in s.G if g["k"]=="lapse"] or [s.wxy([(b["lat"],b["lon"]) for b in s.c["bases"]])]);B=s.wxy([(b["lat"],b["lon"]) for b in s.c["bases"]]);lim=max(.012,1.6*np.ptp(B,axis=0).max());LX=np.vstack([LX[np.linalg.norm(LX-B.mean(0),axis=1)<lim],B])
        a,b=np.percentile(LX,2,axis=0),np.percentile(LX,98,axis=0);d=np.maximum(b-a,np.ptp(B,axis=0));s.hw=float(np.clip(max(d[0]/.50,d[1]/.52),.0062,.05));s.home=(np.minimum(a,B.min(0))+np.maximum(b,B.max(0)))/2+np.array([0,.10*s.hw])
        Y=np.vstack([s.TX]+[g["Q"] for g in s.G if g["k"]=="trip"]);a,b=Y.min(0),Y.max(0);w=min(.52,max(s.hw*2.2,(b-a)[0]/.78,(b-a)[1]/(.42*H/W)));y=float(np.clip((a+b)[1]/2,.90*w+.01,.99-1.05*w)) if 1.95*w<.98 else .47;s.fin=[(a+b)[0]/2,y,math.log(w)]   # never look past the edge of the world
        KF=[];last=0
        for i in range(s.NB+4):
            t=i/FPS
            if t<.9: KF.append([*(s.home+[0,-.01]),math.log(max(.085,3*s.hw)),0,36]);continue
            if t>=s.END+.32: KF.append([*s.fin,360*round(last/360),7]);continue
            g=s.at(t) or s.G[-1]
            if g["k"]=="lapse": x,y=s.home;br=-14;w,ti=s.hw,44
            else:
                q=s.prog(g,t)*(g["n"]-1);h=np.array([np.interp(q,np.arange(g["n"]),g["S"][:,j]) for j in(0,1)]);m=(g["Q"].min(0)+g["Q"].max(0))/2;al=1 if g["br"] is None else .45 if g["loop"] else .62
                x,y=al*h+(1-al)*m;br=g["br"];w,ti=g["w"],g["ti"]
                if br is None:
                    if "ang" not in g: d=np.gradient(g["S"],axis=0);A=np.degrees(gauss(np.unwrap(np.arctan2(d[:,0],-d[:,1]))[:,None],.05*g["n"])[:,0]);g["ang"]=np.clip(.40*(A-A.mean()),-55,55)
                    br=np.interp(q,np.arange(g["n"]),g["ang"])
            last=br;KF.append([x,y,math.log(w),br,ti])
        f=1 if s.pace<1.05 else 1.35;K=np.array(KF);s.KF=np.c_[gauss(K[:,:2],6.5*f),gauss(K[:,2:3],7*f),gauss(K[:,3:4],15*f),gauss(K[:,4:],9*f)]
    # ---- maps
    def boxes(s):
        R=[]
        for g in s.G+[None]:
            if g is None or g["k"]=="lapse":
                if any(r[0]=="home" for r in R): continue
                R.append(("home",s.hw,s.home-[s.hw*.5]*2,s.home+[s.hw*.5]*2,None))
            elif not g.get("air"): R.append(("leg",g["w"],g["Q"].min(0),g["Q"].max(0),g["Q"]))
        return R
    def load_maps(s,log=print):
        c=s.cache;w=lambda k,f:maps.cached(c,k,f);L=[maps.Layer(*(lambda f,x,y:(f,4,x,y))(*w("bm4",lambda:maps.flat(c,4,0,.0,1,1))),9,True)]
        ky=lambda *a:"_".join(str(int(round(v*65536))) for v in a)
        def add(z,x0,y0,x1,y1,mw,k): 
            f,a,b=w(f"{k}{z}_{ky(x0,y0,x1,y1)}",lambda:maps.flat(c,z,x0,y0,x1,y1));L.append(maps.Layer(f,z,a,b,mw))
        # flights and wide shots
        A=[g for g in s.G if g.get("air")]
        P=np.vstack([g["Q"] for g in A]+[s.home[None]]);m=max([g["w"] for g in A] or [.09]);x0,y0=P.min(0)-[m*.9,m*1.6];x1,y1=P.max(0)+[m*.9,m*1.1];z=6
        while (x1-x0)*(y1-y0)*4**z>2200: z-=1
        add(z,x0,max(0,y0),x1,min(1,y1),.45,"wide");boxes=s.boxes()
        for _,wd,a,b,q in boxes:
            z=8
            x0,y0=a-[wd*1.3,wd*2.6];x1,y1=b+[wd*1.3,wd*1.2]
            while (x1-x0)*(y1-y0)*4**z>900: z-=1
            add(z,x0,max(0,y0),x1,min(1,y1),max(.09,wd*1.5),"base")
        for n,(_,wd,a,b,q) in enumerate(sorted(boxes,key=lambda r:-r[1])):
            z=int(np.clip(math.ceil(math.log2(1080/256/wd)-.15),7,10));x0,y0=a-[wd*1.0,wd*1.7];x1,y1=b+[wd*1.0,wd*.9]
            while max(x1-x0,y1-y0)*256*2**z>10500: z-=1
            if z<8: continue
            qq=q[::12] if q is not None else None;near=(lambda x,y,qq=qq,wd=wd:np.any((np.abs(qq[:,0]-x)<wd*.95)&(qq[:,1]-y<wd*1.7)&(y-qq[:,1]<wd*.85))) if qq is not None else None
            k=f"rel{z}_{ky(x0,y0,x1,y1)}";f,X,Y=w(k,lambda:maps.relief(c,z,(x0,max(0,y0),x1,min(1,y1)),near));L.append(maps.Layer(f,z,X,Y,wd*3.2));log(f"map {n+1}/{len(boxes)}",flush=True)
        s.L=L
    # ---- weather and labels
    def now(s,t):
        g=s.at(t)
        if g is None or t<s.G[0]["s"]: return None
        if g["k"]=="lapse":
            tt=s.T[s.idx(g,t),0];q=[weather.week(s.wx.get((b["lat"],b["lon"])),(tt-s.y0)/86400) for b in s.c["bases"]];q=[x for x in q if x];b=s.c["bases"][0];m=datetime.fromtimestamp(tt,s.Z).month
            return g,tt,(sum(x[0] for x in q)/len(q),sum(x[1] for x in q)/len(q),max(x[2] for x in q)) if q else None,weather.season(b["cc"],b["lat"],m),0
        k=int(s.prog(g,t)*(g["n"]-1));ix=g["ix"];m=max([a for a,j in enumerate(ix) if k>=j-25],default=0) if g["br"] is None else next((a for a,j in enumerate(ix) if j>=k-30),len(ix)-1);o=g["lb"][m]
        return g,g["a"]+(g["b"]-g["a"])*s.prog(g,t),weather.on(s.wx.get((o[2],o[3])),o[5]),weather.season(o[4],o[2],int(o[5][5:7])),m
    # ---- one frame of the journey
    def poly(s,im,v,i0,i1,col,w):
        if i1-i0<2: return
        q=v.pr(s.TX[i0:i1])*s.sc;ok=np.isfinite(q[:,0])&(np.abs(q[:,0]-W*s.sc/2)<W*s.sc)&(q[:,1]>-200)&(q[:,1]<H*s.sc+300);b=s.brk[i0:i1]|~ok|np.r_[True,~ok[:-1]];st=np.where(b)[0];en=np.r_[st[1:],len(q)];L=[(q[a:e]*16).astype(np.int32) for a,e in zip(st,en) if e-a>1 and ok[a]]
        if L: cv2.polylines(im,L,False,col,max(1,round(w*s.sc)),cv2.LINE_AA,4)
    def look(s,im,ti,dark=1.):
        yy=np.linspace(0,1,im.shape[0])[:,None,None];fog=np.clip(1-yy/.30,0,1)**1.3*.9*min(1,ti/50);im=im.astype(np.float32)/255;n=s.c.get("look")
        if n=="neon":
            sea=np.clip((im[...,:1]-im[...,2:]-.03)/.12,0,1);g=(im@np.array([.05,.45,.5],np.float32))[...,None]**1.2;im=(g*np.array([.62,.40,.34],np.float32)*1.15+np.array([.085,.05,.04],np.float32))*(1-.62*sea);hz=np.array([.16,.10,.08],np.float32)
        elif n=="vintage":
            sea=np.clip((im[...,:1]-im[...,2:]-.024)/.10,0,1);g=im.mean(2,keepdims=True);h=np.clip(g-cv2.GaussianBlur(g,(0,0),max(1,26*s.sc))[...,None],-.2,.2);im=(np.array([.69,.83,.91],np.float32)+h*1.3-(1-np.clip(g*2.4,0,1))*np.array([.18,.12,.10],np.float32))*(1-sea)+(np.array([.73,.77,.70],np.float32)+h*.25)*sea;hz=np.array([.76,.88,.95],np.float32)
        else: im=np.clip((im-.07)*1.22,0,1)**.80*np.array([.97,1.0,1.04],np.float32);hz=np.array([.90,.83,.76],np.float32)
        return np.clip((im*(1-fog)+hz*fog)*255*dark,0,255).astype(np.uint8)
    def route(s,c,q,col):
        n=s.c.get("look")
        if n=="neon":
            for w,a in((44,.10),(28,.16),(17,.30)): line(c,q,(*col,a),w)
            line(c,q,(*[x*.35+.65 for x in col],1),7)
        elif n=="vintage": line(c,q,(*col,.95),10,[24,17])
        else: line(c,q,(0,0,0,.4),20);line(c,q,(*col,1),12);line(c,q,(*[min(1,x*.4+.6) for x in col],1),4)
    def pin(s,c,X,Y,nm,a,wx=None):
        if wx and s.ws()=="pins":
            z=min(1.12,max(.74,Y/1000));h=150*z*a;c.set_source_rgba(1,1,1,.9*a);c.set_line_width(4*z);c.move_to(X,Y);c.line_to(X,Y-h);c.stroke();c.arc(X,Y,9*z,0,7);c.fill();c.select_font_face("Inter Display",0,1);c.set_font_size(48*z);w1=c.text_extents(nm)[4]+42*z;tx=s.deg(wx[0]);w=w1+c.text_extents(tx)[4]+112*z;hh=74*z;x=min(max(14,X-w/2),W-14-w);y=Y-h-hh;c.push_group();rr(c,x,y,w,hh,16*z);c.save();c.clip();c.set_source_rgba(1,1,1,.97);c.paint();c.rectangle(x+w1,y,w,hh);c.set_source_rgba(.08,.09,.13,1);c.fill();c.restore();c.new_path();text(c,nm,x+w1/2,y+53*z,48*z,(.1,.1,.12,1),"Inter Display");icon(c,x+w1+46*z,y+hh/2+(3*z if wx[1]>=.5 or wx[2]>1 else 0),wx[1],wx[2],s.t,.66*z);text(c,tx,x+w1+84*z,y+53*z,47*z,(1,1,1,1),"Inter Display",al=0);c.pop_group_to_source();c.paint_with_alpha(a);return
        z=min(1.2,max(.62,Y/1000));h=150*z*a;c.set_source_rgba(1,1,1,.9*a);c.set_line_width(4*z);c.move_to(X,Y);c.line_to(X,Y-h);c.stroke();c.arc(X,Y,9*z,0,7);c.fill();c.select_font_face("Inter Display",0,1);c.set_font_size(46*z);tw=c.text_extents(nm)[4]+44*z;x=min(max(X,tw/2+14),W-tw/2-14)
        rr(c,x-tw/2,Y-h-68*z,tw,68*z,14*z);c.set_source_rgba(1,1,1,.96*a);c.fill();text(c,nm,x,Y-h-19*z,46*z,(.1,.1,.12,a),"Inter Display")
    def frame(s,i):
        if i>=s.I0:
            import ending;b=ending.draw(s,int((i-s.I0)*(1.2 if s.c["length"]<45 and s.c["ending"].get("style","wheel")!="beats" else 1)));a=ease((i-s.I0)/10)
            return b if a>=1 else cv2.addWeighted(b,a,s.journey(i),1-a,0)
        return s.journey(i)
    def journey(s,i):
        t=s.t=i/FPS;x,y,lw,br,ti=s.KF[min(i,len(s.KF)-1)];w=math.exp(lw);v=View(x,y,w,-math.radians(br),ti,cy=.56-.10*ease((t-s.END)/1.2));im=s.look(v.bg(s.sc,s.L),ti)
        fin=ease((t-s.END)/.7);g=s.at(t);on=t>=s.G[0]["s"];g0=g or s.G[-1];ac=s.ac;acb=tuple(int(255*q) for q in ac[::-1]);iN=np.searchsorted(s.T[:,0],g0["b"] if g is None else g["a"])
        if on:
            if g and g["k"]=="lapse": iN=s.idx(g,t)
            ov=im.copy();s.poly(ov,v,0,iN,acb,6);im=cv2.addWeighted(ov,.62,im,.38,0)
            if g and g["k"]=="lapse": s.poly(im,v,max(g["i"][0],s.idx(g,t-.38)),iN,(235,250,255) if s.c["look"]!="vintage" else (28,38,120),10)
        K=Cv(im,s.sc);c=K.c;hd=None;hi=tuple(min(1,q*.4+.6) for q in ac)
        for o in s.G:
            if o["k"]=="trip" and o["e"]<=t and (o.get("air") or w>.03 or t-o["e"]<4): line(c,v.pr(o["Q"][::4]),(*ac,.75),5)
        if g and on:
            if g["k"]=="trip":
                Q=g["Q"];n=g["n"];r=s.prog(g,t)*(n-1);k=int(r);q=v.pr(Q);hd=v.pr([[np.interp(r,np.arange(n),Q[:,j]) for j in(0,1)]])[0];line(c,q[k:],(*s.ink,.38),5,[2,14]);qq=np.vstack([q[:k+1],hd]);s.route(c,qq,ac);ix=g["ix"];F=g["br"] is None
                for u,(o,j) in enumerate(zip(g["lb"],ix)):
                    X,Y=v.pr(s.wxy([(o[2],o[3])]))[0]
                    if not np.isfinite(X) or not(-40<X<W+40) or not((560 if s.ws()=="card" and X<760 else 400)<Y<1330): continue
                    if F: a=ease((k-max(j-75,ix[u-1]+10 if u else -99))/22)*(1-(ease((k-j-1)/9) if u<len(ix)-1 else 0))
                    else:
                        a=ease((t-g["s"])/.25)*(1-(ease((k-j-10)/25) if len(ix)>1 and u<len(ix)-1 else 0))
                        if u: a*=ease((k-ix[u-1]-15)/30)
                        a*=1-ease((t-g["e"]+.15)/.15)
                    if a>0: s.pin(c,X,Y,o[0],a,weather.on(s.wx.get((o[2],o[3])),o[5]))
            else:
                hd=v.pr(s.TX[iN:iN+1])[0];a=min(ease((t-g["s"]-.05)/.2),ease((g["e"]-t)/.15))
                for b in s.c["bases"]:
                    X,Y=v.pr(s.wxy([(b["lat"],b["lon"])]))[0]
                    if a>0 and np.isfinite(X) and 400<Y<1330: s.pin(c,X,Y,b["name"],a,weather.week(s.wx.get((b["lat"],b["lon"])),(s.T[iN if iN<len(s.T) else -1,0]-s.y0)/86400))
            if np.isfinite(hd[0]):
                for r_,cl in((30,(*ac,.35)),(17,(1,1,1,1)),(10,(*[q*.9 for q in ac],1))): c.set_source_rgba(*cl);c.arc(*hd,r_,0,7);c.fill()
        import cairocffi as C
        L=C.LinearGradient(0,1180,0,1480);L.add_color_stop_rgba(0,*s.shade,0);L.add_color_stop_rgba(1,*s.shade,(.72 if s.ink[0]>.5 else .90)*(1-.6*fin));c.set_source(L);c.rectangle(0,1180,W,740);c.fill();L=C.LinearGradient(0,0,0,420);L.add_color_stop_rgba(0,*s.shade,.55);L.add_color_stop_rgba(1,*s.shade,0);c.set_source(L);c.rectangle(0,0,W,420);c.fill()
        if on:
            nw=s.now(t);tt=nw[1] if nw else s.T[-1,0];fr=(tt-s.y0)/(s.y1-s.y0);a=ease((t-s.G[0]["s"])/.3)*(1-fin);x0,ww=90,W-180;c.set_source_rgba(*s.ink,.28*a);rr(c,x0,212,ww,6,3);c.fill();c.set_source_rgba(*ac,a);rr(c,x0,212,max(6,ww*fr),6,3);c.fill();c.arc(x0+ww*fr,215,10,0,7);c.fill()
            for m,l in enumerate("JFMAMJJASOND"): text(c,l,x0+ww*(m+.5)/12,188,32,(*s.ink,a*(1 if m==min(11,int(fr*12)) else .62)),sh=.4*s.ink[0])
            if nw: s.hud(c,t,*nw)
            if s.c.get("handle") and nw: text(c,s.c["handle"],W/2,1700,32,(*s.ink,.8))
        return K.done()
    def hud(s,c,t,g,tt,wx,sea,m):
        B=s.c["bases"]
        if g["k"]=="lapse":
            d=datetime.fromtimestamp(tt,s.Z);n=sum(r<=tt for r in s.c["runs"]);tot=len(s.c["runs"]);two=len(B)>1;top=f"{d.day} {d.strftime('%b').upper()}  ·  "+(f"TRIP {n} OF {tot}" if two and n and tot>5 else "AROUND HOME");ttl=" – ".join(b["name"] for b in B[:2]).upper()
        else: o=g["lb"][m];top=f"{g['ch']}  ·  {o[1]}";ttl=o[0].upper()
        dk=s.ink[0]>.5;I=s.ink;ac=tuple(q*.55+.45*w for q,w in zip(s.ac,(1,.92,.75))) if dk else s.ac;ws=s.ws();text(c,top,70,1395,min(40,fitsz(c,top,900,"Inter")*.95),(*ac,1),al=0,sp=2);sz=min(150,fitsz(c,ttl,940));text(c,ttl,66,1540,sz,(*I,1),"Anton",bold=0,al=0,sh=.4 if dk else 0)
        k=s.km(tt);mi=s.c["units"]=="mi";x=70;y=1602;z=34 if ws=="line" else 42;x+=text(c,f"{k*(.621371 if mi else 1):,.0f} {s.c['units']} so far",x,y,z,(*I,.88),bold=0,al=0)
        if not wx: return
        tx=s.deg(wx[0]);cd=weather.words(wx[1],wx[2])
        if ws=="line":
            def dot(x): c.set_source_rgba(*I,.5);c.arc(x+21,y-12,4.5,0,7);c.fill();return x+42
            x=dot(x)
            if not dk: rr(c,x-6,y-42,62,54,14);c.set_source_rgba(.20,.13,.08,.85);c.fill()
            icon(c,x+24,y-13+(3 if wx[1]>=.5 or wx[2]>1 else 0),wx[1],wx[2],t,.55);x+=66;x+=text(c,f"{tx} {cd}",x,y,z,(*I,1),al=0)
            if sea: x=dot(x);text(c,sea,x,y,z,(*ac,1),bold=0,al=0)
        if ws=="card":
            c.select_font_face("Inter Display",0,1);c.set_font_size(66);w1=c.text_extents(tx)[4];c.select_font_face("Inter",0,1);c.set_font_size(34);w=120+w1+28+max(c.text_extents(cd)[4],c.text_extents(sea)[4]*.9)+34;rr(c,66,262,w,104,26);c.set_source_rgba(.05,.06,.09,.72);c.fill_preserve();c.set_source_rgba(1,1,1,.22);c.set_line_width(2);c.stroke();icon(c,126,314,wx[1],wx[2],t);text(c,tx,186,338,66,(1,1,1,1),"Inter Display",al=0);text(c,cd,186+w1+28,306 if sea else 326,34,(1,1,1,1),al=0);text(c,sea,186+w1+28,346,30,(1,.80,.35,1),bold=0,al=0)
    def ws(s): q=s.c["weather"];return "line" if q is True else "off" if not q else q
    def deg(s,t): return f"{round(t*1.8+32 if s.c['temperature']=='F' else t)}°".replace("-","−")
