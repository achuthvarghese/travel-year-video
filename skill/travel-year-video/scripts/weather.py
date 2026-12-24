"""Daily weather for each stop (Open-Meteo archive). Asks for the whole year at a rounded spot, so travel dates are not sent."""
import json,os,time,urllib.request,urllib.error
from datetime import date
F="temperature_2m_max,precipitation_sum,weather_code"
def fetch(c,pts,year,last):
    f=f"{c}/weather.json";W=json.load(open(f)) if os.path.exists(f) else {};key=lambda p:f"{round(p[0],1)},{round(p[1],1)}"
    need=[k for k in dict.fromkeys(map(key,pts)) if k not in W];msg=None;lim="WEATHER_LIMIT: the free weather service is busy or its daily limit is used up; try later, or go on without weather"
    if need and time.time()-W.get("_limited",0)<1800: return {p:W.get(key(p)) for p in map(tuple,pts)},lim   # do not keep asking a busy service
    for i in range(0,len(need),4):
        q=need[i:i+4];u="https://archive-api.open-meteo.com/v1/archive?latitude=%s&longitude=%s&start_date=%d-01-01&end_date=%s&daily=%s&timezone=auto"%(",".join(k.split(",")[0] for k in q),",".join(k.split(",")[1] for k in q),year,last,F)
        for a in range(2):
            try:
                r=json.load(urllib.request.urlopen(u,timeout=60));r=r if isinstance(r,list) else [r]
                for k,x in zip(q,r): W[k]=x["daily"]
                msg=None;break
            except urllib.error.HTTPError as e:
                msg=lim if e.code==429 else "WEATHER_BLOCKED: archive-api.open-meteo.com is not reachable; the user must allow this domain"
                if e.code!=429: break
                if a==0: time.sleep(62)
                else: W["_limited"]=time.time();json.dump(W,open(f,"w"))
            except Exception as e: msg=f"WEATHER_BLOCKED: {e}";break
        if msg: break
        json.dump(W,open(f,"w"));time.sleep(3)
    return {p:W.get(key(p)) for p in map(tuple,pts)},msg
def on(d,ds):
    if not d: return None
    i=d["time"].index(ds) if ds in d["time"] else len(d["time"])-1;t=d["temperature_2m_max"][i]
    return None if t is None else (t,d["precipitation_sum"][i] or 0,d["weather_code"][i] or 0)
def week(d,k):
    if not d: return None
    n=len(d["time"]);k=max(3,min(n-4,int(k)));s=slice(k-3,k+4);t=[x for x in d["temperature_2m_max"][s] if x is not None]
    if not t: return None
    m=sum(x or 0 for x in d["precipitation_sum"][s])/7;return sum(t)/len(t),(m if m>=1.5 else 0),sorted(x or 0 for x in d["weather_code"][s])[3]
def words(mm,code): return ("Heavy rain" if mm>=20 else "Rain" if mm>=2 else "Light rain") if mm>=.5 and not 70<code<78 and code not in(85,86) else "Snow" if mm>=.5 else "Sunny" if code<=1 else "Partly cloudy" if code==2 else "Cloudy"
def season(cc,la,m):
    if cc=="IN" and la<31.5: return "Winter" if m in(12,1,2) else "Summer" if m<6 else "Monsoon" if m<10 else "Post-monsoon"
    if abs(la)<23.5: return ""
    return ("Winter","Spring","Summer","Autumn")[((m%12)//3+(2 if la<0 else 0))%4]
