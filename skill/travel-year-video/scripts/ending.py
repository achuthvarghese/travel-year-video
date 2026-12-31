"""Five closing cards. All use the same totals; pick with ending.style in config.json."""
import math,cv2,numpy as np
from draw import *
from openings import globe,put,DK
import cairocffi as C
def stats(s):
    c=s.c;mi=c["units"]=="mi";S=c["stats"];return dict(km=S["km"]*(.621371 if mi else 1),unit="MILES" if mi else "KILOMETRES",u=c["units"],n=S["places"],cc=S["countries"],t3=S["third"],ccl="COUNTRIES" if len(S["countries"])!=1 else "COUNTRY")
def soft(s): return tuple(q*.6+.4*w for q,w in zip(s.ac,(1,.92,.75)))
def backdrop(s,blur=9,dark=.42):
    S=s.__dict__.setdefault("_bd",{});k=(blur,dark,s.c.get("look"))
    if k not in S:
        v=View(s.fin[0],s.fin[1],math.exp(s.fin[2]),0,7,cy=.46);K=Cv(s.look(v.bg(s.sc,s.L),7,dark),s.sc)
        for o in s.G:
            if o["k"]=="trip": line(K.c,v.pr(o["Q"][::4]),(*s.ac,.9),5)
        S[k]=cv2.GaussianBlur(K.done(),(0,0),blur*s.sc)
    return S[k].copy()
def heads(s,c,t,y=205):
    E=s.c["ending"]
    for q,(l,col) in enumerate(((E["line1"],(1,1,1)),(E["line2"],soft(s)))):
        if l: text(c,l.upper(),540,y+107*q,min(92,fitsz(c,l.upper(),900)*.96),(*col,ease((t-.1-.5*q)/.35)),"Anton",bold=0,sp=3,sh=.4)
def trio(s,c,k,a,y,z=84):
    D=stats(s)
    for x,n,l in((230,D["n"],"PLACES"),(540,len(D["cc"]),D["ccl"]),(850,D["t3"]["value"],D["t3"]["label"].upper())): text(c,f"{n*k:.0f}",x,y,z,(1,1,1,a),"Inter Display");text(c,l,x,y+42,min(24,fitsz(c,l,235,"Inter")*.9),(1,1,1,.75*a),sp=1)
def flags_row(s,c,t,y,names=True):
    cc=s.c["stats"]["countries"];rows=[cc] if len(cc)<=5 else [cc[:6],cc[6:12]];q=0
    for r,row in enumerate(rows):
        st=min(250,900/max(1,len(row)));w=112 if len(rows)==1 else 84;yy=y+(0 if len(rows)==1 else 84*r-22)
        for i,k in enumerate(row):
            b=eo((t-.10*q)/.35);q+=1
            if b<=0: continue
            X=540+(i-(len(row)-1)/2)*st;flag(c,s.cache,k,X,yy,w*(.6+.4*b),b)
            if len(rows)==1 and names: nm=getattr(s,"names",{}).get(k,k);text(c,nm,X,yy+78,min(29,fitsz(c,nm,st*.92,"Inter")),(1,1,1,b))
def days(s):
    if not hasattr(s,"_kd"):
        n=int(round((s.y1-s.y0)/86400));s._kd=np.array([max(0,s.km(s.y0+86400*(d+1))-s.km(s.y0+86400*d)) for d in range(n)]);f=lambda q:s.km(q["t1"])-s.km(q["t0"]);s._big=[((q["t0"]-s.y0)/86400,(q["t1"]-s.y0)/86400,(q.get("short") or q["title"]).upper()) for q in sorted([q for q in s.c["trips"] if q["show"]!=False],key=lambda q:-f(q))[:4 if s.multi else 2] if f(q)>.04*s.c["stats"]["km"]]
    return s._kd,s._big
def wheel(s,t):
    K=Cv(backdrop(s),s.sc);c=K.c;kd,big=days(s);n=len(kd);g_=soft(s);cx,cy,r0=540,(850 if s.multi else 800),262;f=eo(t/2.6);D=stats(s);last=(s.T[-1,0]-s.y0)/86400;heads(s,c,t)
    for d in range(n):
        p=d/n
        if p>f or d>last: continue
        a=2*math.pi*p-math.pi/2;g=eo((f-p)*6);L=(6+165*min(1,(kd[d]/5000)**.42))*g if kd[d]>1 else 5;hot=any(x<=d+1 and d<=y for x,y,_ in big);c.set_source_rgba(*((*s.ac,1) if hot else (1,1,1,.62)));c.set_line_width(3.6 if n<400 else max(1.5,1500/n));c.set_line_cap(C.LINE_CAP_ROUND);c.move_to(cx+r0*math.cos(a),cy+r0*math.sin(a));c.line_to(cx+(r0+L)*math.cos(a),cy+(r0+L)*math.sin(a));c.stroke()
    if s.multi:
        from datetime import datetime
        A=datetime.fromtimestamp(s.y0,s.Z).year;Z_=datetime.fromtimestamp(s.y1-1,s.Z).year;al=ease(t/.5)
        for yr in range(A,Z_+1):
            p,q=[(max(s.y0,min(s.y1,datetime(z,1,1,tzinfo=s.Z).timestamp()))-s.y0)/(s.y1-s.y0) for z in(yr,yr+1)];a=2*math.pi*p-math.pi/2;c.set_source_rgba(1,1,1,.8*al);c.set_line_width(4);c.move_to(cx+(r0-34)*math.cos(a),cy+(r0-34)*math.sin(a));c.line_to(cx+(r0-6)*math.cos(a),cy+(r0-6)*math.sin(a));c.stroke();a=math.pi*(p+q)-math.pi/2;text(c,str(yr),cx+(r0-52)*math.cos(a),cy+(r0-52)*math.sin(a)+10,30,(1,1,1,.8*al))
    else:
      for m,l in enumerate(("JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC")): a=2*math.pi*(m+.5)/12-math.pi/2;text(c,l,cx+(r0-32)*math.cos(a),cy+(r0-32)*math.sin(a)+8,21,(1,1,1,.6*ease(t/.5)))
    for q,(x,y,l) in enumerate(big): a=2*math.pi*((x+y)/2/n)-math.pi/2;c.select_font_face("Anton",0,0);z=min(44,fitsz(c,l,250));c.set_font_size(z);w=c.text_extents(l)[4]+4*len(l);X=min(max(cx+(r0+212)*math.cos(a),w/2+24),W-w/2-24);text(c,l,X,cy+(r0+225)*math.sin(a)+16+(50 if abs(math.cos(a))>.5 and not s.multi else 0),z,(*g_,ease((t-1.2-.5*q)/.3)),"Anton",bold=0,sp=2,sh=.5)
    k=eo((t-.3)/2.3);z=f"{D['km']*k:,.0f}";text(c,z,cx,cy+28,min(112,fitsz(c,f"{D['km']:,.0f}",330 if s.multi else 400)),(*g_,1),"Anton",bold=0);text(c,D["unit"],cx,cy+74,24,(1,1,1,.85),sp=6);trio(s,c,k,ease((t-1.5)/.4),1375);flags_row(s,c,t-1.9,1512);return K.done()
def earth(s,t):
    import openings
    b=s.c["bases"][0];Y=np.vstack([g["Q"] for g in s.G if g["k"]=="trip"] or [s.home[None]]);far=(Y.min(0)+Y.max(0))/2;lon=far[0]*360-180;lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*far[1]))));r=eo(t/2.2);rad,cx,cy=430*(.75+.25*r),540,740;im=flat((.024,.035,.063),s.sc);h,w=im.shape[:2];yv,xv=np.mgrid[0:h,0:w].astype(np.float32);d=np.hypot(xv/s.sc-cx,yv/s.sc-cy)/rad;im=np.clip(im+(np.exp(-np.clip(d-1,0,9)*9)*.55)[...,None]*np.array([210,120,45]),0,255).astype(np.uint8);G=globe(s,cx,cy,rad,lat*.8*r+10*(1-r),lon-70*(1-r)-3*t);im=put(im,G);R=G[3];K=Cv(im,s.sc);c=K.c;rn=np.random.default_rng(5)
    for _ in range(220):
        x,y,q,al=rn.uniform(0,W),rn.uniform(0,H),rn.uniform(.8,2.4),rn.uniform(.2,.9)
        if math.hypot(x-cx,y-cy)>rad*1.12: c.set_source_rgba(1,1,1,al);c.arc(x,y,q,0,7);c.fill()
    def pj(Q,lift=0):
        lo=np.radians(Q[:,0]*360-180);la=np.arctan(np.sinh(math.pi*(1-2*Q[:,1])));p=np.c_[np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)]*(1.003+np.asarray(lift)).reshape(-1,1);u=p@R.T;o=np.c_[cx+u[:,0]*rad,cy-u[:,1]*rad];o[(u[:,2]<0)&(u[:,0]**2+u[:,1]**2<1)]=1e6;return o
    m=0
    for g in s.G:
        if g["k"]!="trip": continue
        Q=g["Q"][::4] if not g.get("air") else g["Q"][::9];f=ease((t-.7-.10*m)/.8);m+=1
        if f<=0: continue
        u=np.linspace(0,1,len(Q));L=np.linalg.norm(Q[-1]-Q[0]);z=pj(Q,min(.16,L*.9)*4*u*(1-u) if g.get("air") else np.zeros(len(Q)))[:max(2,int(len(Q)*f))];line(c,z,(*s.ac,.28),14);line(c,z,(*soft(s),1),5)
    D=stats(s);k=eo((t-.7)/1.9);a=ease((t-.4)/.5);heads(s,c,t,170);text(c,f"{D['km']*k:,.0f}",540,1375,min(190,fitsz(c,f"{D['km']:,.0f}",800)),(*soft(s),a),"Anton",bold=0);text(c,D["unit"],540,1432,32,(1,1,1,.85*a),sp=10);trio(s,c,k,a,1530,64);return K.done()
def beats(s,t):
    D=stats(s);T=[g for g in s.G if g["k"]=="trip" and not g.get("air")];big=max(T,key=lambda g:g["d"]) if T else None;turn=D["km"]*(1.609344 if D["u"]=="mi" else 1)/40075;L=[(D["km"],D["unit"],f"{turn:.1f} times around the Earth" if turn>=1 else f"{turn*100:.0f}% of the way around the Earth",(s.fin[0],s.fin[1],math.exp(s.fin[2]),0,15)),(len(D["cc"]),D["ccl"],None,(*(big["S"][big["n"]//2] if big else s.home),(big["w"] if big else s.hw)*2.4,-10,50)),(D["n"],"PLACES",f"{s.c['ending']['line1']} {s.c['ending']['line2']}",(*(T[-1]["S"][T[-1]["n"]//2] if T else s.home),(T[-1]["w"] if T else s.hw)*2,14,50)),(D["t3"]["value"],D["t3"]["label"].upper(),"in one year",(*s.home,s.hw,-20,46))]
    B=.95 if s.c["length"]<45 else 1.12;j=min(3,int(t/B));u=t-B*j;n,l,sub,(x,y,w,b,ti)=L[j];K=Cv(s.look(View(x,y,w*(1.12-.07*u),-math.radians(b+5*u),ti).bg(s.sc,s.L),ti,.45),s.sc);c=K.c;e=eo(u/.25);z=1+.25*(1-e);S=f"{n*eo(u/.55):,.0f}";c.save();c.translate(540,880);c.scale(z,z);text(c,S,0,0,min(430,fitsz(c,f"{n:,.0f}",900)),(1,1,1,e),"Anton",bold=0,sh=.5);c.restore();text(c,l,540,990,min(70,fitsz(c,l,860)),(*soft(s),ease((u-.1)/.2)),"Anton",bold=0,sp=5,sh=.4)
    if sub: text(c,sub,540,1075,min(42,fitsz(c,sub,900,"Inter")),(1,1,1,ease((u-.2)/.25)),bold=0,sh=.5)
    else: flags_row(s,c,u-.2,1110)
    for q in range(4):
        rr(c,90+q*230,212,210,7,3);c.set_source_rgba(1,1,1,.3);c.fill();f=1 if q<j else min(1,u/B) if q==j else 0
        if f: rr(c,90+q*230,212,max(7,210*f),7,3);c.set_source_rgba(1,1,1,1);c.fill()
    return K.done()
def ticket(s,t):
    from core import d1
    I=(.10,.12,.17);D=stats(s);K=Cv(backdrop(s,7,.62),s.sc);c=K.c;e=eo(t/.6);y=300+1500*(1-e);x,w,h=100,880,1130;b=s.c["bases"][0];st=[o for q in s.c["trips"] for o in q["stops"] if not o["layover"]];far=max(st,key=lambda o:d1((b["lat"],b["lon"]),(o["lat"],o["lon"])))["name"].upper() if st else "ANYWHERE";c.save();c.translate(540,y+h/2);c.rotate(-.035*e+.10*(1-e));c.translate(-540,-y-h/2)
    for d in range(5): rr(c,x+4*d-8,y+14+5*d,w,h,44);c.set_source_rgba(0,0,0,.10);c.fill()
    cut=y+790;c.save();rr(c,x,y,w,h,44);c.clip();c.rectangle(-500,-500,3000,4000);c.new_sub_path();c.arc(x,cut,34,0,2*math.pi);c.new_sub_path();c.arc(x+w,cut,34,0,2*math.pi);c.set_fill_rule(C.FILL_RULE_EVEN_ODD);c.clip();c.set_source_rgba(.985,.975,.95,1);c.paint();c.rectangle(x,y,w,150);c.set_source_rgba(*s.ac,1);c.fill();c.restore();c.set_fill_rule(C.FILL_RULE_WINDING)
    hi=I if .3*s.ac[0]+.59*s.ac[1]+.11*s.ac[2]>.45 else (1,1,1);text(c,f"MY {s.c['year']}",x+50,y+103,80,hi,"Anton",bold=0,al=0,sp=3);text(c,"TRAVEL PASS",x+w-50,y+92,34,hi,al=1,sp=4);lb=lambda q,X,Y,al=0:text(c,q,X,Y,min(24,fitsz(c,q,220,"Inter")*.88),(*I,.55),al=al,sp=2);lb("FROM",x+50,y+215);lb("FARTHEST",x+w-50,y+215,1);n1=b["name"].upper();text(c,n1,x+48,y+330,min(120,fitsz(c,n1,300)),I,"Anton",bold=0,al=0);text(c,far,x+w-48,y+330,min(120,fitsz(c,far,300)),I,"Anton",bold=0,al=1);f=ease((t-.5)/1.0);line(c,[(x+375,y+285),(x+505,y+285)],(*I,.35),4,[3,12]);plane(c,x+385+110*f,y+285,0,1.05,tuple(q*.9 for q in s.ac));k=eo((t-.4)/1.4);lb("DISTANCE",x+50,y+425);text(c,f"{D['km']*k:,.0f} {D['u']}",x+48,y+535,108,I,"Anton",bold=0,al=0)
    for X,l,n in((50,"PLACES",D["n"]),(320,D["ccl"],len(D["cc"])),(610,D["t3"]["label"].upper(),D["t3"]["value"])): lb(l,x+X,y+630);text(c,f"{n*k:.0f}",x+X,y+710,72,I,"Inter Display",al=0)
    line(c,[(x+55,cut),(x+w-55,cut)],(*I,.35),4,[2,14]);r=np.random.default_rng(26);X=x+50
    while X<x+w-60: bw=r.choice([4,4,7,11]);c.set_source_rgba(*I,1);c.rectangle(X,cut+60,min(bw,x+w-50-X),170);c.fill();X+=bw+r.choice([5,5,8,12])
    z=f"{s.c['ending']['line1']} {s.c['ending']['line2']}".upper();text(c,z,540,cut+290,min(32,fitsz(c,z,700,"Inter")),(*I,.8),sp=2);a=ease((t-1.7)/.15)
    if a>0: z=.82+1.2*(1-a);c.translate(x+w-175,y+490);c.rotate(-.22);c.scale(z,z);q=(.80,.13,.13,.85*a);c.set_line_width(8);rr(c,-160,-58,320,116,18);c.set_source_rgba(*q);c.stroke();text(c,"COMPLETED",0,20,50,q,"Anton",bold=0,sp=3)
    c.restore();return K.done()
def bars(s,t):
    K=Cv(backdrop(s,9,.36),s.sc);c=K.c;D=stats(s);f=D["km"]/max(1,s.c["stats"]["km"]);R=[];tr=sorted([q for q in s.c["trips"] if q["show"]!=False],key=lambda q:-(s.km(q["t1"])-s.km(q["t0"])));fd=lambda x:f"{int(x[8:10])} {['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][int(x[5:7])-1]}"
    for q in tr[:5]: a,b=fd(q["start"]),fd(q["end"]);R.append((q["title"],a if a==b else f"{a} – {b}",round((s.km(q["t1"])-s.km(q["t0"]))*f,-1)))
    R.append(("Everything else","daily life and smaller trips",round(D["km"]-sum(r[2] for r in R))));R.sort(key=lambda r:-r[2]);text(c,"WHERE THE DISTANCE WENT",90,330,min(104,fitsz(c,"WHERE THE DISTANCE WENT",900)),(1,1,1,ease(t/.35)),"Anton",bold=0,al=0);tot=0
    for j,(n,d,k_) in enumerate(R):
        u=(t-.25-.22*j)/.6
        if u<=0: continue
        a=ease(u*2);k=eo(u);y=455+142*j;tot+=k_*k;text(c,n,90,y,min(46,fitsz(c,n,600,"Inter Display")),(1,1,1,a),"Inter Display",al=0);text(c,f"{k_*k:,.0f} {D['u']}",990,y,46,(*soft(s),a),"Inter Display",al=1);rr(c,90,y+22,900,14,7);c.set_source_rgba(1,1,1,.14*a);c.fill();rr(c,90,y+22,max(14,900*k_/max(1,R[0][2])*k),14,7);c.set_source_rgba(*s.ac,a);c.fill();text(c,d,90,y+72,26,(1,1,1,.6*a),bold=0,al=0)
    a=ease((t-.4)/.4);c.set_source_rgba(1,1,1,.4*a);c.rectangle(90,1318,900,3);c.fill();text(c,"TOTAL",90,1440,60,(1,1,1,a),"Anton",bold=0,al=0,sp=3);text(c,f"{tot:,.0f} {D['u']}",990,1450,130,(*soft(s),a),"Anton",bold=0,al=1);z=f"{D['n']} places   ·   {len(D['cc'])} {D['ccl'].lower()}   ·   {D['t3']['value']} {D['t3']['label']}";text(c,z,540,1550,min(35,fitsz(c,z,900,"Inter")),(1,1,1,.85*ease((t-2)/.4)));return K.done()
STYLES=dict(wheel=wheel,globe=earth,beats=beats,ticket=ticket,bars=bars)
def draw(s,i):
    im=STYLES.get(s.c["ending"].get("style","wheel"),wheel)(s,i/30);h=s.c.get("handle")
    if h: K=Cv(im,s.sc);text(K.c,h,540,1700,34,(1,1,1,.85*ease((i-30)/12)),sh=.5);im=K.done()
    return im
