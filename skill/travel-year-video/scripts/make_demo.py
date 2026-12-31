#!/usr/bin/env python3
"""Invented travellers for trying the skill without anyone's real data.  make_demo.py lisbon|auckland OUT.json [2026 or 2024-2026]"""
import json,sys,random,math
from datetime import datetime,timedelta,timezone
who,out=sys.argv[1],sys.argv[2];YS=[int(x) for x in (sys.argv[3] if len(sys.argv)>3 else "2026").split("-")];R=random.Random(4)
D=dict(lisbon=dict(home=(38.722,-9.139),off=0,trips=[(2,13,3,[("d",41.150,-8.610),("d",41.545,-8.427)]),(4,3,4,[("d",37.017,-7.935),("d",37.102,-8.673),("d",37.008,-8.940)]),(5,9,14,[("f",35.550,139.780),("d",35.690,139.700),("d",35.360,138.760),("d",35.011,135.768),("d",34.686,135.805),("d",34.385,132.455),("d",34.690,135.500),("f",38.774,-9.134)]),(7,17,3,[("d",40.417,-3.704)]),(8,8,10,[("f",63.985,-22.605),("d",64.147,-21.942),("d",63.419,-19.006),("d",64.048,-16.179),("d",65.265,-14.395),("d",65.683,-18.100),("d",64.900,-23.250),("f",38.774,-9.134)]),(10,23,3,[("d",40.284,-7.504)])]),
 auckland=dict(home=(-36.852,174.763),off=12,trips=[(1,20,5,[("d",-38.137,176.250),("d",-38.686,176.070)]),(4,10,12,[("f",33.942,-118.408),("d",34.052,-118.244),("d",35.370,-120.850),("d",36.600,-121.890),("d",37.775,-122.419),("d",37.746,-119.593),("f",-37.008,174.785)]),(9,4,9,[("f",-43.489,172.532),("d",-43.532,172.636),("d",-44.004,170.477),("d",-45.031,168.662),("d",-44.672,167.925),("f",-37.008,174.785)])]))[who]
tz=timezone(timedelta(hours=D["off"]));S=[];h=D["home"];iso=lambda t:t.isoformat(timespec="milliseconds");g=lambda a:f"{a[0]:.6f}°, {a[1]:.6f}°"
def path(a,b,t,hrs):
    n=max(3,int(hrs*8));w=.05*math.hypot(a[0]-b[0],a[1]-b[1]);P=[]
    for i in range(n+1): u=i/n;o=w*math.sin(math.pi*u)*math.sin(5*u+a[0]);P.append(dict(point=g((a[0]+(b[0]-a[0])*u+o,a[1]+(b[1]-a[1])*u-o)),time=iso(t+timedelta(hours=hrs*u))))
    S.append(dict(startTime=iso(t),endTime=iso(t+timedelta(hours=hrs)),timelinePath=P));return t+timedelta(hours=hrs)
def stay(p,t,hrs): S.append(dict(startTime=iso(t),endTime=iso(t+timedelta(hours=hrs)),visit=dict(hierarchyLevel=0,topCandidate=dict(placeLocation=dict(latLng=g(p))))));S.append(dict(startTime=iso(t),endTime=iso(t+timedelta(hours=hrs)),timelinePath=[dict(point=g(p),time=iso(t+timedelta(hours=hrs*u))) for u in(0,.5,1)]));return t+timedelta(hours=hrs)
km=lambda a,b:111*math.hypot(a[0]-b[0],(a[1]-b[1]+180)%360-180 if 0 else (((a[1]-b[1]+180)%360)-180)*math.cos(math.radians(a[0])))
# earlier years get only some of the trips
for Y in range(YS[0],YS[-1]+1):
    t=datetime(Y,1,1,0,tzinfo=tz);T=sorted(D["trips"] if Y==YS[-1] else [(m,d+(YS[-1]-Y)*3,*z) for k,(m,d,*z) in enumerate(D["trips"]) if k%2==Y%2]);end=datetime(Y,12,20,tzinfo=tz)
    while t<end:
        if T and t>=datetime(Y,T[0][0],T[0][1],tzinfo=tz):
            _,_,nd,L=T.pop(0);p=h;t+=timedelta(hours=8);rest=nd*24/len(L)
            for k,(m,la,lo) in enumerate(L):
                q=(la,lo);d=km(p,q)
                if m=="f":
                    if k==0 or k==len(L)-1: t+=timedelta(hours=1)
                    t+=timedelta(hours=d/800+.6)
                    if k==0: t=stay(q,t,1)
                else: t=path(p,q,t,max(.6,d/70));t=stay(q,t,max(5,rest-d/70))
                p=q
            t=path(p,h,t,max(.5,km(p,h)/75));t=t.replace(hour=0,minute=0,second=0)+timedelta(days=1);continue
        t=stay(h,t,8.5);q=(h[0]+R.uniform(-.09,.09)*.6,h[1]+R.uniform(.02,.12));t=path(h,q,t,.6);t=stay(q,t,8);t=path(q,h,t,.7);t=t.replace(hour=0,minute=0,second=0,microsecond=0)+timedelta(days=1)
json.dump(dict(semanticSegments=S),open(out,"w"));print("wrote",out)
