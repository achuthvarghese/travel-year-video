"""Read a Google Maps Timeline export, find homes, trips, flights and stops, write config.json."""
import json,math,re,zipfile,collections,os
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
import numpy as np

def hv(a,b):
    a,b=np.radians(np.asarray(a,float).reshape(-1,2)),np.radians(np.asarray(b,float).reshape(-1,2))
    x=np.sin((b[:,0]-a[:,0])/2)**2+np.cos(a[:,0])*np.cos(b[:,0])*np.sin((b[:,1]-a[:,1])/2)**2
    return 12742*np.arcsin(np.sqrt(np.clip(x,0,1)))
def d1(a,b): return float(hv([a],[b])[0])

# ---------- reading: iPhone export, Android export, older Takeout files
def _t(s): return datetime.fromisoformat(s.replace("Z","+00:00")).timestamp()
def _ll(s):
    if isinstance(s,dict):
        if "latLng" in s: return _ll(s["latLng"])
        for a,b in(("latitudeE7","longitudeE7"),("latE7","lngE7")):
            if a in s: return s[a]/1e7,s[b]/1e7
        return None
    n=re.findall(r"-?\d+\.?\d*",s or "")
    return (float(n[0]),float(n[1])) if len(n)>=2 else None
def _segments(S,o):
    for s in S:
        try:
            a=_t(s["startTime"]);b=_t(s["endTime"])
        except Exception: continue
        for p in s.get("timelinePath",[]):
            t=_t(p["time"]) if "time" in p else a+60*float(p.get("durationMinutesOffsetFromStartTime",0))
            o.append((t,_ll(p["point"]),1))
        if "visit" in s:
            q=_ll(s["visit"]["topCandidate"].get("placeLocation"));o+=[(a,q,0),(b,q,0)];VIS.append((a,b,q))
        if "activity" in s:
            o+=[(a,_ll(s["activity"].get("start")),0),(b,_ll(s["activity"].get("end")),0)]
def _parse(d,o):
    if isinstance(d,list): _segments(d,o)
    elif "semanticSegments" in d: _segments(d["semanticSegments"],o)
    elif "timelineObjects" in d:
        for x in d["timelineObjects"]:
            y=x.get("placeVisit") or x.get("activitySegment") or {};du=y.get("duration",{})
            if "startTimestamp" not in du: continue
            a,b=_t(du["startTimestamp"]),_t(du["endTimestamp"])
            if "placeVisit" in x: q=_ll(y.get("location",{}));o+=[(a,q,0),(b,q,0)];VIS.append((a,b,q))
            else:
                o+=[(a,_ll(y.get("startLocation",{})),0),(b,_ll(y.get("endLocation",{})),0)]
    elif "locations" in d:
        for x in d["locations"]:
            q=_ll(x)
            if q and x.get("accuracy",0)<2000: o.append((_t(x["timestamp"]) if "timestamp" in x else int(x["timestampMs"])/1000,q,1))
VIS=[]
def load(path):
    """rows of time, lat, lon. Recorded path points lead; visit/activity points only fill gaps, as mixing both inflates distance"""
    o=[];VIS.clear()
    if path.lower().endswith(".zip"):
        z=zipfile.ZipFile(path)
        for n in z.namelist():
            if n.endswith(".json"):
                try: _parse(json.loads(z.read(n)),o)
                except Exception: pass
    else: _parse(json.load(open(path,encoding="utf-8")),o)
    o=[(t,*q,k) for t,q,k in o if q and abs(q[0])<85 and not(q[0]==0 and q[1]==0)]
    if not o: return np.zeros((0,3))
    A=np.array(sorted(set(o)));P=A[A[:,3]==1];Q=A[A[:,3]==0]
    if len(P)>20 and len(Q):
        i=np.searchsorted(P[:,0],Q[:,0]);dt=np.minimum(np.abs(Q[:,0]-P[np.clip(i-1,0,len(P)-1),0]),np.abs(P[np.clip(i,0,len(P)-1),0]-Q[:,0]));A=np.vstack([P,Q[dt>45*60]]);A=A[np.argsort(A[:,0],kind="stable")]
    return A[:,:3]
def clean(T):
    """drop single points that jump far away and straight back"""
    if len(T)<3: return T
    k=np.ones(len(T),bool);a=hv(T[:-2,1:],T[1:-1,1:]);b=hv(T[1:-1,1:],T[2:,1:]);c=hv(T[:-2,1:],T[2:,1:]);dt=(T[2:,0]-T[:-2,0])/3600
    k[1:-1]=~((a>40)&(b>40)&(c<.35*np.minimum(a,b))&((a+b)/np.maximum(dt,.01)>500))
    return T[k]
def flights(T):
    """indexes i where the step i -> i+1 was flown"""
    d=hv(T[:-1,1:],T[1:,1:]);h=np.maximum((T[1:,0]-T[:-1,0])/3600,1/60)
    return np.where(((d>150)&(d/h>170))|((d>450)&(h<40)))[0]

# ---------- names
_RG=None
def geo(pts):
    global _RG
    import reverse_geocoder as rg
    return rg.search([tuple(map(float,p)) for p in pts],mode=1)
def tidy(n): return re.sub(r"(-shi|-ku|-si)$","",re.sub(r"\s*\(.*?\)","",n.split(" / ")[0]).strip())
class Borders:
    """country from real border shapes (Natural Earth), because the nearest listed town can be across a border"""
    def __init__(s,cache):
        s.ok=False
        try:
            t=json.load(open(cache+"/a/borders.json"));num={q[2]:q[0] for q in json.load(open(cache+"/a/codes.json"))};k,o=t["transform"]["scale"],t["transform"]["translate"]
            arcs=[np.cumsum(np.array(a,float),0)*k+o for a in t["arcs"]];s.p=[]
            for g in t["objects"]["countries"]["geometries"]:
                if "arcs" not in g: continue
                cc=num.get(str(g.get("id","")).zfill(3))
                for poly in(g["arcs"] if g["type"]=="MultiPolygon" else [g["arcs"]]):
                    r=np.vstack([(arcs[i] if i>=0 else arcs[~i][::-1])[(0 if j==0 else 1):] for j,i in enumerate(poly[0])])
                    if np.abs(np.diff(r[:,0])).max()>180 or np.ptp(r[:,0])>300: r=r.copy();r[r[:,0]<0,0]+=360   # outline crosses the date line
                    s.p.append((cc,r.min(0),r.max(0),r))
            s.ok=True
        except Exception as e: s.err=repr(e)
    def cc(s,la,lo,default):
        if not s.ok: return default
        for c,a,b,r in s.p:
            if lo<0 and b[0]>180 and a[0]>0 and lo+360<=b[0]+1: lo=lo+360
            elif lo>180 and b[0]<=180: lo-=360
            if c and a[0]<=lo<=b[0] and a[1]<=la<=b[1]:
                x,y=r[:,0],r[:,1];x2,y2=np.roll(x,-1),np.roll(y,-1);m=(y>la)!=(y2>la)
                if (np.sum(lo<(x2-x)[m]*(la-y[m])/(y2-y)[m]+x[m])%2): return c
        return default
def day_(t,Z): return datetime.fromtimestamp(t,Z).replace(hour=0,minute=0,second=0,microsecond=0)
def clusters(P,W,r):
    c=[]
    for p,w in zip(P,W):
        for q in c:
            if d1(p,q[0])<r:
                n=q[1]+w;q[0]=((q[0][0]*q[1]+p[0]*w)/n,(q[0][1]*q[1]+p[1]*w)/n);q[1]=n;break
        else: c.append([tuple(p),w])
    return sorted(c,key=lambda q:-q[1])

def analyze(path,year,tz,away=60,country_names=None,cache=None,whole=False):
    """one year, or the complete history when whole=True"""
    BD=Borders(cache or "");Z=ZoneInfo(tz);A=clean(load(path))
    if not len(A): raise SystemExit("NO_LOCATION_DATA: this file holds no places or routes. See references/getting-the-file.md")
    if whole: year=year or 2000   # replaced below by the last year in the file
    y0=datetime(year,1,1,tzinfo=Z).timestamp();y1=datetime(year+1,1,1,tzinfo=Z).timestamp()
    if whole: a_,b_=day_(A[0,0],Z),day_(A[-1,0],Z);y0,y1=a_.timestamp(),(b_+timedelta(days=1)).timestamp();year=b_.year;first=a_.year
    years=collections.Counter(datetime.fromtimestamp(t,Z).year for t in A[:,0]);T=A[(A[:,0]>=y0)&(A[:,0]<y1)]
    if len(T)<50: raise SystemExit(f"NOT_ENOUGH_DATA for {year}. Points per year in this file: {dict(years)}")
    day=lambda t:datetime.fromtimestamp(t,Z)
    # nights -> home bases
    nights=[]
    for k in range(int((T[-1,0]-y0)/86400)+1):
        t=y0+k*86400+3*3600;i=np.searchsorted(T[:,0],t)-1
        if i>=0 and t-T[i,0]<14*3600: nights.append(tuple(T[i,1:]))
    big=clusters(nights,[1]*len(nights),20);tot=max(1,sum(c[1] for c in big))
    B=[c for c in big if c[1]>=.12*tot][:2] or big[:1]
    zones=[list(map(lambda v:round(v,4),c[0])) for c in clusters(nights,[1]*len(nights),.6) if c[1]>=5]
    # places with a lot of time spent (work, family) are private too
    dw=[(tuple(a[1:]),(b[0]-a[0])/3600) for a,b in zip(T[:-1],T[1:]) if 60<b[0]-a[0]<20*3600 and d1(a[1:],b[1:])<.3]
    zones+=[list(map(lambda v:round(v,4),c[0])) for c in clusters([x for x,_ in dw],[w for _,w in dw],.5) if c[1]>60]
    z2=[]
    for z in zones:
        if all(d1(z,q)>.5 for q in z2): z2.append(z)
    G=geo([c[0] for c in B]);bases=[dict(name=tidy(g["name"]),lat=float(g["lat"]),lon=float(g["lon"]),cc=g["cc"],nights=c[1]) for g,c in zip(G,B)];bp=[c[0] for c in B]
    D=np.stack([hv(T[:,1:],np.repeat([b],len(T),0)) for b in bp],1);near=D.min(1)<away;who=D.argmin(1)
    # spells away from every base
    sp=[];i=0
    while i<len(T):
        if near[i]: i+=1;continue
        j=i
        while j+1<len(T) and not near[j+1]: j+=1
        sp.append((i,j));i=j+1
    # passing briefly near home does not end a trip
    m=[]
    for a,b in sp:
        if m and T[a,0]-T[m[-1][1],0]<2.5*3600 and (D[m[-1][0]:m[-1][1]+1].min(1).max()>=away*1.25 or D[a:b+1].min(1).max()>=away*1.25) and not(len(bp)>1 and near[max(0,a-1)] and who[max(0,m[-1][0]-1)]!=who[max(0,a-1)] and (T[m[-1][1],0]-T[m[-1][0],0])<16*3600 and D[m[-1][0]:m[-1][1]+1].min(1).max()<d1(*bp[:2])*.6): m[-1]=(m[-1][0],b)
        else: m.append((a,b))
    sp=m;runs=[];trips=[];F=set(flights(T).tolist())
    cn=country_names or {}
    for a,b in sp:
        i0,i1=max(0,a-1),min(len(T)-1,b+1);h=(T[i1,0]-T[i0,0])/3600
        if len(bp)>1 and near[i0] and near[i1] and who[i0]!=who[i1] and h<16: runs.append(T[i1,0]);continue
        far=D[a:b+1].min(1).max()
        if far<away*1.1 or (h<2 and far<120): continue
        # stops: stretches spent within 10 km of one point
        st=[];c=[T[a,1:].copy(),T[a,0],T[a,0]]
        for q in T[a+1:b+1]:
            if d1(c[0],q[1:])<10: c[2]=q[0]
            else: st.append(c);c=[q[1:].copy(),q[0],q[0]]
        st.append(c)
        # the export's own visit records catch stays where few path points were stored
        for va,vb,q in VIS:
            if q and va>=T[a,0]-60 and vb<=T[b,0]+60 and min(d1(q,x) for x in bp)>=away*.8: st.append([np.array(q),va,vb])
        st.sort(key=lambda x:x[1]);mn=2.2 if h>22 else .7;S=[x for x in st if (x[2]-x[1])/3600>=mn]
        if not S: S=[max(st,key=lambda x:D[np.searchsorted(T[:,0],x[1]),:].min())]
        # every night away counts as a stop, even with few recorded points
        for k in range(int((T[a,0]-y0)/86400),int((T[b,0]-y0)/86400)+2):
            tn=y0+k*86400+3*3600;i=np.searchsorted(T[:,0],tn)-1
            if a<=i<=b and tn-T[i,0]<14*3600 and i not in F: S.append([T[i,1:].copy(),T[i,0],max(T[i,0]+6*3600,tn)])
        S.sort(key=lambda x:x[1])
        # join stays at the same spot so repeated short records count together
        J=[]
        for x in S:
            if J and d1(J[-1][0],x[0])<12 and x[1]-J[-1][2]<20*3600: J[-1][2]=max(J[-1][2],x[2])
            else: J.append(list(x))
        S=J;gs=geo([x[0] for x in S]);out=[]
        for x,g in zip(S,gs):
            i=int(np.searchsorted(T[:,0],x[1]));j=int(np.searchsorted(T[:,0],x[2],"right"))-1;hrs=(x[2]-x[1])/3600
            fl=any(k in F for k in range(max(0,i-6),i+1)) and any(k in F for k in range(max(0,j-1),min(len(T),j+6)))
            if out and (out[-1]["name"]==tidy(g["name"]) or any(d1((o["lat"],o["lon"]),x[0])<12 for o in out)): continue
            noon=x[1] if hrs<8 else x[1]
            out.append(dict(name=tidy(g["name"]),area=g["admin1"],cc=BD.cc(x[0][0],x[0][1],g["cc"]),lat=round(float(x[0][0]),4),lon=round(float(x[0][1]),4),date=day(noon).strftime("%Y-%m-%d"),t=x[1],hours=round(hrs,1),layover=bool(fl and hrs<10),show=True))
        if len(out)>(18 if whole else 12):
            keep=sorted(out,key=lambda o:-min(o["hours"],14))[:18 if whole else 12]
            for o in out:o["show"]=o in keep
        ccs=[c for c in dict.fromkeys(o["cc"] for o in out if not o["layover"])];home={b["cc"] for b in bases};fo=[c for c in ccs if c not in home]
        if fo: title=" + ".join(cn.get(c,c) for c in fo) if len(fo)<3 else f"{len(fo)} countries"
        else:
            ar=[x for x in dict.fromkeys(o["area"] for o in out)];title=out[0]["name"] if len(out)==1 else (ar[0] if len(ar)==1 else out[int(np.argmax([o["hours"] for o in out]))]["name"])
        fk=[k for k in sorted(F) if i0<=k<i1];fe=[T[k+e,1:] for k in fk for e in(0,1)];fg=geo(fe) if fe else []
        fly=[dict(t0=float(T[k,0]),t1=float(T[k+1,0]),**{"from":tidy(fg[2*n]["name"]),"to":tidy(fg[2*n+1]["name"])},to_lat=round(float(T[k+1,1]),3),to_lon=round(float(T[k+1,2]),3),to_cc=BD.cc(*T[k+1,1:],fg[2*n+1]["cc"]),date=day(T[k+1,0]).strftime("%Y-%m-%d")) for n,k in enumerate(fk)]
        trips.append(dict(id=len(trips)+1,title=title,start=day(T[i0,0]).strftime("%Y-%m-%d %H:%M"),end=day(T[i1,0]).strftime("%Y-%m-%d %H:%M"),t0=float(T[i0,0]),t1=float(T[i1,0]),far_km=int(far),flights=fly,show="auto",stops=out))
    # numbers
    th=[T[0]]
    for q in T[1:]:
        if d1(th[-1][1:],q[1:])>=1: th.append(q)
    km=float(hv(np.array(th)[:-1,1:],np.array(th)[1:,1:]).sum())
    vis=[tuple(a[1:]) for a,b in zip(T[:-1],T[1:]) if d1(a[1:],b[1:])<.4 and 600<b[0]-a[0]]
    places=len({(g["name"],g["cc"]) for g in geo(vis)}) if vis else 0
    lay_all=[f["to_cc"] for t in trips for f in t["flights"]]
    cc=list(dict.fromkeys([b["cc"] for b in bases]+[o["cc"] for t in trips for o in t["stops"] if not o["layover"]]))
    lay=[c for c in dict.fromkeys([o["cc"] for t in trips for o in t["stops"]]+lay_all) if c not in cc]
    days={day(t).date() for t in T[:,0]};last=day(T[-1,0]);miss=(last.date()-day(y0).date()).days+1-len(days)
    away_days=sum(max(1,round((t["t1"]-t["t0"])/86400)) for t in trips);bigs=sum((t["t1"]-t["t0"])>5*86400 for t in trips)
    third=dict(value=len(runs),label=f"{bases[0]['name']}–{bases[1]['name']} trips") if len(bases)>1 and len(runs)>5 else dict(value=int(away_days),label="Days away")
    names=[o["name"].upper() for t in sorted(trips,key=lambda t:-t["far_km"]) for o in t["stops"] if o["show"]]
    label=f"{first}–{year}" if whole and first!=year else str(year)
    return dict(file=os.path.abspath(path),year=year,**(dict(range=[y0,y1]) if whole else {}),tz=tz,length=30,units="km",temperature="C",accent="#FFBD2E",
        opening=dict(style="words",words=["Drive","Fly","Explore","Repeat"],line1=label,line2="In motion",board=[n for n in dict.fromkeys(names) if len(n)<=9][:12]),
        ending=dict(style="wheel",line1=f"{len(trips)} trips.",line2=f"{bigs} big escapes." if bigs>1 else "One big year."),
        look="satellite",sounds="light",weather="line",hide_km=3.5,away_km=away,hide=z2,bases=bases,runs=runs,trips=trips,
        stats=dict(km=int(round(km,-2)),places=places,countries=cc,layover_only=lay,third=third),
        about=dict(points=len(T),missing_days=max(0,miss),last_day=last.strftime("%Y-%m-%d"),points_per_year=dict(years)))
