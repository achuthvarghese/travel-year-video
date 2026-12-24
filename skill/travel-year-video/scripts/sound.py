"""Sound effects made from scratch, timed to the picture."""
import math,wave,numpy as np
from scipy.signal import butter,sosfilt
import openings
SR=48000;rn=np.random.default_rng(7)
def env(n,a,d): t=np.arange(n)/SR;return np.minimum(1,t/max(a,1e-4))*np.exp(-np.maximum(0,t-a)/d)
def _f(x,f,b): return sosfilt(butter(2,f,b,fs=SR,output="sos"),x)
lp=lambda x,f:_f(x,f,"low");hp=lambda x,f:_f(x,f,"high");bp=lambda x,a,b:_f(x,[a,b],"band")
def sweep(d,f0,f1,q=.35):
    n=int(d*SR);x=rn.normal(0,1,n);y=np.zeros(n);l=b=0.;k=2*np.sin(np.pi*np.minimum(f0*(f1/f0)**np.linspace(0,1,n),7000)/SR)
    for i in range(n): h=x[i]-l-q*b;b+=k[i]*h;l+=k[i]*b;y[i]=b
    return y/np.abs(y).max()
def saw(f): return 2*((np.cumsum(f)/SR)%1)-1
def bump(n,c=.45,w=.28): u=np.linspace(0,1,n);return np.exp(-((u-c)/w)**2)*np.minimum(1,(1-u)*12)*np.minimum(1,u*25)
def kick(d=.32,a=190,b=62): n=int(d*SR);t=np.arange(n)/SR;return np.tanh(2.2*np.sin(2*np.pi*np.cumsum(b+(a-b)*np.exp(-t*32))/SR))*.8*env(n,.002,d*.25)
def pluck(f,d=.35): n=int(d*SR);t=np.arange(n)/SR;return (np.sin(2*np.pi*f*t)+.45*np.sin(2*np.pi*3.93*f*t)*np.exp(-t*40))*env(n,.002,.085)
def bell(f,d=1.1): n=int(d*SR);t=np.arange(n)/SR;return sum(a*np.sin(2*np.pi*f*m*t)*np.exp(-t*k) for m,a,k in((1,1,4),(2,.45,6),(3.01,.22,9)))*np.minimum(1,t/.004)
class Mix:
    def __init__(s,d): s.b=np.zeros((int(d*SR)+SR,2))
    def add(s,t,x,g=1.,p0=0.,p1=None):
        i=max(0,int(t*SR));p=np.linspace(p0,p0 if p1 is None else p1,len(x));a=(p+1)*math.pi/4;e=min(len(s.b),i+len(x));m=e-i
        if m>0: s.b[i:e,0]+=(x*g*np.cos(a))[:m]*1.2;s.b[i:e,1]+=(x*g*np.sin(a))[:m]*1.2
def reveal(M,t): y=sweep(.6,4200,260,.32);M.add(t+.02,y*bump(len(y),.42,.3),.90);M.add(t+.32,kick(.45,140,52),.45)
def word(M,k,t,B,n):
    M.add(t,kick(),.5)
    if k in("drive","slam","wave"):
        y=sweep(.42,*((500,2600) if k=="drive" else (300,1500) if k=="wave" else (1800,500)));M.add(t,y*bump(len(y)),.70,-1,1)
    if k=="drive": m=int(.42*SR);u=np.linspace(0,1,m);f=62+95*u**.8;x=np.tanh(2.2*(saw(f)+.6*saw(f*2.01)+.25*rn.normal(0,1,m)));M.add(t,lp(x,1500)*bump(m,.45,.38),.42,-.9,.8)
    if k=="slam": M.add(t+.30*B,kick(.3,230,70),.7)
    if k=="ride": m=int(.44*SR);u=np.linspace(0,1,m);ph=np.cumsum(38+34*np.abs(np.sin(u*math.pi*2))**.7+26*u)/SR;x=np.exp(-(ph%1)*7)+.75*np.exp(-((ph+.38)%1)*8);x=np.tanh(3*hp(x*(1+.5*rn.normal(0,1,m)),50));M.add(t,lp(x,2300)*np.minimum(1,u*18)*np.minimum(1,(1-u)*9),.62,-.7,.5)
    if k=="fly": y=sweep(.46,350,5200,.30);M.add(t,y*bump(len(y),.55,.34),.95,-.6,.9)
    if k=="climb":
        for j in range(n): M.add(t+.45*j/n*B+.03,pluck((588,660,784,880,1046,1174,1318)[j%7]),.5,-.5+j/n)
    if k=="repeat":
        for j in range(5): m=int(.11*SR);u=np.arange(m)/SR;M.add(t+j*B/7,sum(np.sin(2*np.pi*q*u) for q in(220,277.18,329.63,440))*env(m,.002,.045)/4,.85*(1-.1*j),(-1)**j*.55)
def track(v,op,J,D,fn):
    lvl=v.c["sounds"]
    if lvl=="off": return None
    M=Mix(D);off=(op.n-J)/30;st=v.c["opening"]["style"]
    if st=="words":
        B=op.B/30
        for j,w in enumerate(op.w): word(M,openings.kind(w),j*B,B,len(w))
        S=op.S/30;y=sweep(.22,700,6500,.3);M.add(S-.22,y*np.linspace(0,1,len(y))**2,.42);n=int(1.2*SR);t=np.arange(n)/SR;M.add(S,np.tanh(2.5*np.sin(2*np.pi*np.cumsum(48+110*np.exp(-t*14))/SR))*env(n,.002,.26),.85);M.add(S,lp(rn.normal(0,1,SR//2),3200)*env(SR//2,.001,.09),.45)
        for q,p in((110,-.3),(164.81,.3),(277.18,.6),(329.63,0)): M.add(S,lp(saw(np.full(n,q))+saw(np.full(n,q*1.004)),1900)*env(n,.004,.26),.10,p)
        y=sweep(.34,900,3800);M.add(S+.14,y*bump(len(y),.5,.26),.8,-1,.6);M.add(S+.38,kick(.2,170,60),.7);reveal(M,S+25/30)
    elif st=="board":
        cl=[]
        for _ in range(14): n=int(.03*SR);x=bp(rn.normal(0,1,n),rn.uniform(1400,2200),rn.uniform(4200,6500))*env(n,.0006,rn.uniform(.003,.006));cl.append(x/np.abs(x).max())
        for t,k,r,l in op.flips(): M.add(t+rn.uniform(0,.006),cl[rn.integers(14)],(.46 if l else .27)*rn.uniform(.6,1.2),(k-4)/5)
        M.add(1.78,bell(659.25),.27,-.25);M.add(1.98,bell(987.77),.27,.25);M.add(1.78,kick(.3,170,60),.32);reveal(M,68/30)
        for k in range(54): M.add(68/30+rn.uniform(0,.35),cl[rn.integers(14)],.4,rn.uniform(-.8,.8))
    elif st in("globe","numbers","route"):
        T1=dict(globe=1.6,numbers=1.53,route=2.0)[st]
        if st=="route":
            for k in range(4): y=sweep(.36,500,1500);M.add(.43*k,y*bump(len(y)),.5,-.7+.4*k,-.3+.4*k);M.add(.43*k+.05,pluck((587,659,784,880)[k]),.45,-.5+.3*k)
        else:
            for k in range(4): M.add((.30+.13*k) if st=="globe" else (.30+.08*k),kick(.25,210,64),.6,-.5+.33*k)
            y=sweep(.55,350,1700);M.add(.02,y*bump(len(y)),.55,-1,.2)
        reveal(M,T1)
    g0=1.0 if lvl=="light" else 1.9
    def soft(d,a,b,g,t,p0,p1): y=sweep(d,a,b,.45);M.add(t+off,y*bump(len(y),.45,.30),g*g0,p0,p1)
    for g in v.G:
        s,d=g["s"],g["d"]
        if g["k"]=="lapse": soft(max(.35,d*.9),500,1500,.085,s,-.5,.5)
        elif g.get("air"): e=1 if g["Q"][-1,0]>g["Q"][0,0] else -1;soft(d+.15,260,2600,.22,s-.05,-.7*e,.7*e)
        else:
            n=max(1,round(d))
            for q in range(n): soft(min(1.4,d/n*1.25),380,1300 if q%2==0 else 1050,.11,s+q*d/n,-.5+q%2,.5-q%2)
        if lvl=="full" and g["k"]=="trip":
            k=np.array([v.prog(g,s+x)*(g["n"]-1) for x in np.linspace(0,d,300)])
            for u,j in enumerate(g["ix"]): M.add(off+s+min(d-.06,max(.1,d*np.searchsorted(k,j-4)/300)),pluck((523.25,587.33,659.25,783.99,880)[u%5],.45),.35,(u%3-1)*.35)
    f=1.2 if v.c["length"]<45 else 1;R=v.I0/30+off;soft(1.0,300,2400,.40,v.END-.15,0,0);M.add(R+.02,kick(.35,150,58),.5)
    es=v.c["ending"].get("style","wheel");B=.95 if v.c["length"]<45 else 1.12
    if es=="beats":
        for k in range(4): M.add(R+B*k,kick(.3,200,58),.7);y=sweep(.3,1500,500);M.add(R+B*k,y*bump(len(y),.3),.35)
    if es=="ticket": y=sweep(.6,500,2200);M.add(R,y*bump(len(y)),.4,.6,0);M.add(R+1.75/f,kick(.25,240,70),.9)
    for k in range(0,358 if es in("wheel","globe","bars") else 0,7): u=1-(1-min(1,k/365))**(1/3);M.add(R+2.6*u/f,pluck(1760+k*1.6,.09),.09,math.sin(2*math.pi*k/365)*.6)
    for q in range(min(6,len(v.c["stats"]["countries"]))): M.add(R+(1.95+.10*q)/f,pluck((587,659,784,880,1046,1174)[q],.4),.3,-.45+.18*q)
    for q,p in((196,0),(293.66,-.4),(392,.4),(493.88,-.2),(587.33,.2)): n=int(1.2*SR);t=np.arange(n)/SR;M.add(R+2.72/f,(np.sin(2*np.pi*q*t)+.25*np.sin(4*np.pi*q*t))*np.minimum(1,t/.02)*np.exp(-t*2.4),.16,p)
    y=np.tanh(M.b[:int(D*SR)]*1.1);y*=.72/max(1e-6,np.abs(y).max());n=int(.35*SR);y[-n:]*=np.linspace(1,0,n)[:,None]
    with wave.open(fn,"wb") as w: w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((np.clip(y,-1,1)*32767).astype("<i2").tobytes())
    return fn
