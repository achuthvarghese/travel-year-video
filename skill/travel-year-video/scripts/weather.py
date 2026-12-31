"""Daily weather for each stop (Open-Meteo archive). Asks for whole years or half-years at a rounded spot, so travel dates are not sent."""
import json,os,time,urllib.request,urllib.error
from datetime import date,timedelta
F="temperature_2m_max,precipitation_sum,weather_code"
LIM="WEATHER_LIMIT: the free weather service is busy or its daily limit is used up; try later, or go on without weather. What was already downloaded is kept"
key=lambda p:f"{round(p[0],1)},{round(p[1],1)}"
P=date.fromisoformat
def blocks(start,last,days):
    """one year: the whole year. A longer history: only the half-years that hold a stop, or the service's daily limit is gone at once"""
    if days is None or int(last[:4])==int(start[:4]): return [(start,last)]
    H=[(f"{y}-{m}",f"{y}-{n}") for y in range(int(start[:4]),int(last[:4])+1) for m,n in(("01-01","06-30"),("07-01","12-31"))]
    return [(a,min(b,last)) for a,b in H if a<=last and any(a<=x<=b for x in days)]
def merge(o,n):
    """join two series; days in between that were never asked for stay empty"""
    K=F.split(",");m={}
    for d in(o,n):
        for i,t in enumerate(d["time"]):
            if d[K[0]][i] is not None or t not in m: m[t]=[d[k][i] for k in K]
    a=P(min(m));T=[(a+timedelta(days=i)).isoformat() for i in range((P(max(m))-a).days+1)];z=[m.get(t,[None]*3) for t in T]
    return dict(time=T,**{k:[x[j] for x in z] for j,k in enumerate(K)})
def fetch(c,pts,start,last,days=None):
    """days: {point: [dates]} for a history longer than a year; None asks for the whole range"""
    f=f"{c}/weather.json";W=json.load(open(f)) if os.path.exists(f) else {};J={};msg=None;D={}
    for p in map(tuple,pts): D.setdefault(key(p),[]).extend((days or {}).get(p) or [])
    for k,x in D.items():
        h=W.get(k);have={t for t,v in zip(h["time"],h["temperature_2m_max"]) if v is not None} if h else set()
        if h and days is None: continue
        for a,b in blocks(start,last,x if days is not None else None):
            if a not in have: J.setdefault((a,b),[]).append(k)
    done=lambda m:({p:W.get(key(p)) for p in map(tuple,pts)},m)
    if J and time.time()-W.get("_limited",0)<1800: return done(LIM)   # do not keep asking a busy service
    for (a,b),ks in sorted(J.items(),reverse=True):
        for i in range(0,len(ks),4):
            q=ks[i:i+4];u="https://archive-api.open-meteo.com/v1/archive?latitude=%s&longitude=%s&start_date=%s&end_date=%s&daily=%s&timezone=auto"%(",".join(k.split(",")[0] for k in q),",".join(k.split(",")[1] for k in q),a,b,F)
            for go in range(2):
                try:
                    r=json.load(urllib.request.urlopen(u,timeout=60));r=r if isinstance(r,list) else [r]
                    for k,x in zip(q,r): W[k]=merge(W[k],x["daily"]) if k in W else x["daily"]
                    msg=None;break
                except urllib.error.HTTPError as e:
                    msg=LIM if e.code==429 else "WEATHER_BLOCKED: archive-api.open-meteo.com is not reachable; the user must allow this domain"
                    if e.code!=429: break
                    if go==0 and b"aily" not in e.read(): time.sleep(62)   # a short pause helps with the per-minute limit, not with the daily one
                    else: W["_limited"]=time.time();json.dump(W,open(f,"w"));break
                except Exception as e: msg=f"WEATHER_BLOCKED: {e}";break
            if msg: return done(msg)
            json.dump(W,open(f,"w"));time.sleep(max(3,len(q)*((P(b)-P(a)).days+1)/14/8))   # long ranges count as many requests, so go slowly
    return done(None)
def _i(d,ds):
    """position of a date; days newer than the archive use its last day, days before it have none"""
    T=d["time"];return None if ds<T[0] else min(len(T)-1,(date.fromisoformat(ds)-date.fromisoformat(T[0])).days)
def on(d,ds):
    i=_i(d,ds) if d else None
    if i is None or d["temperature_2m_max"][i] is None: return None
    return d["temperature_2m_max"][i],d["precipitation_sum"][i] or 0,d["weather_code"][i] or 0
def week(d,ds):
    k=_i(d,ds) if d else None
    if k is None: return None
    n=len(d["time"]);k=max(3,min(n-4,k));s=slice(k-3,k+4);t=[x for x in d["temperature_2m_max"][s] if x is not None]
    if not t: return None
    m=sum(x or 0 for x in d["precipitation_sum"][s])/7;return sum(t)/len(t),(m if m>=1.5 else 0),sorted(x or 0 for x in d["weather_code"][s])[3]
def words(mm,code): return ("Heavy rain" if mm>=20 else "Rain" if mm>=2 else "Light rain") if mm>=.5 and not 70<code<78 and code not in(85,86) else "Snow" if mm>=.5 else "Sunny" if code<=1 else "Partly cloudy" if code==2 else "Cloudy"
def season(cc,la,m):
    if cc=="IN" and la<31.5: return "Winter" if m in(12,1,2) else "Summer" if m<6 else "Monsoon" if m<10 else "Post-monsoon"
    if abs(la)<23.5: return ""
    return ("Winter","Spring","Summer","Autumn")[((m%12)//3+(2 if la<0 else 0))%4]
