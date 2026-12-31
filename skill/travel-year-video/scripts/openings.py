"""Animated openings. Each has a length in frames, a hand-over frame in the journey, and a draw function."""
import math,numpy as np
from draw import *
import cairocffi as C
DK=(.055,.06,.085);OW=(.97,.95,.91);REVEAL=15
KIND={}
for k,v in dict(drive="DRIVE ROAD RUN RACE TRAIN ROADTRIP",ride="RIDE CYCLE BIKE PEDAL",fly="FLY FLIGHT SOAR",climb="CLIMB HIKE TREK SUMMIT",wave="SAIL SWIM SURF DIVE CRUISE FLOAT",repeat="REPEAT AGAIN ENCORE").items():
    for w in v.split(): KIND[w]=k
kind=lambda w:KIND.get(w.upper().strip(".! "),"slam")
def plan(cfg):
    """(frames in the opening, journey frame that follows it)"""
    st=cfg["opening"]["style"]
    if st=="words": return len(words(cfg))*bf(cfg)+25+REVEAL,62
    if st=="board": return 68+22,62
    return 0,0
def words(cfg): return [w.upper().strip(".! ") for w in cfg["opening"]["words"] if w.strip()][:6]
def bf(cfg): return 10 if cfg["length"]<45 else 12
class Words:
    def __init__(s,v): s.v=v;s.w=words(v.c);s.B=bf(v.c);s.n=plan(v.c)[0];s.S=len(s.w)*s.B
    def frame(s,i):
        v=s.v;DK,OW=v.tones;GD=v.pop;lum=.3*GD[0]+.59*GD[1]+.11*GD[2];on=DK if lum>.45 else OW
        if i<s.S:
            j=i//s.B;t=(i-j*s.B)/s.B;tt=i/30;w_=s.w[j];kd=kind(w_);bg,fg=((DK,GD),(GD,on),(OW,DK),(DK,OW))[j%4]
            if kd=="repeat": bg,fg=GD,on
            K=Cv(flat(bg,v.sc),v.sc);c=K.c;sz=min(fitsz(c,w_,900 if kd=="ride" else 960),760);w=chars(c,w_,sz);X0=540-sum(w)/2;X=X0;h=capH(c,sz);base=960+h/2;c.set_source_rgba(*fg,1);getattr(s,"_"+kd)(c,w_,w,X0,base,h,sz,t,tt,fg,GD);return K.done()
        t=(i-s.S)/30;T1=25/30;im=flat(DK,v.sc) if t<T1-.001 else v.frame(47+i-s.S-25);K=Cv(im,v.sc);split(K.c,v.c["opening"]["line1"].upper(),v.c["opening"]["line2"].upper(),GD,t,ei((t-T1)/.45)*1900 if t>T1 else 0,DK,OW);return K.done()
    def _put(s,c,w_,X,y,sz,fg): c.select_font_face("Anton",0,0);c.set_font_size(sz);c.set_source_rgba(*fg,1);c.move_to(X,y);c.show_text(w_);c.new_path()
    def _drive(s,c,w_,w,X,y,h,sz,t,tt,fg,GD):
        q=eo((t+.12)/.55);dx=-1500*(1-q)+60*max(0,t-.45);sk=.55*(1-q)
        for k in range(9): yl=540+k*108;l=300+((k*173)%400);xx=((k*331+tt*4200)%2000)-600;line(c,[(xx,yl),(xx+l,yl)],(*fg,.30),10)
        c.save();c.transform(C.Matrix(1,0,-sk,1,dx+sk*1000,0));s._put(c,w_,X,y,sz,fg);c.restore()
    def _ride(s,c,w_,w,X,y,h,sz,t,tt,fg,GD):
        q=eo(t/.5);dx=-1250*(1-q)+50*max(0,t-.5);wh=-.20*math.sin(math.pi*min(1,max(0,(t-.12)/.62)));R=min(104,h*.42);gy=y+R+90;xa,xb=X+R+20,X+sum(w)-R-20;line(c,[(0,gy),(W,gy)],(*fg,1),9)
        for k in range(8): xx=((k*190-tt*2600)%1500)-200;line(c,[(xx,gy+44),(xx+95,gy+44)],(*fg,1),9)
        c.save();c.translate(xa+dx,gy-R);c.rotate(wh);c.translate(-xa,-(gy-R));s._put(c,w_,X,gy-R*2-26,sz,fg)
        for x in(xa,xb):
            c.save();c.translate(x,gy-R);c.set_source_rgba(*fg,1);c.set_line_width(R*.25);c.arc(0,0,R*.87,0,7);c.stroke();c.rotate(dx/R+tt*16);c.set_line_width(8)
            for u in range(4): c.rotate(math.pi/4);c.move_to(-R*.8,0);c.line_to(R*.8,0);c.stroke()
            c.arc(0,0,R*.2,0,7);c.fill();c.restore()
        c.restore()
    def _fly(s,c,w_,w,X,y,h,sz,t,tt,fg,GD):
        for k,ch in enumerate(w_):
            q=back((t-.30*k/len(w_))/.6,1.4);c.save();c.translate(X+w[k]/2,y+40+950*(1-q)-60*max(0,t-.5));c.rotate(.5*(1-q));s._put(c,ch,-w[k]/2,0,sz,fg);c.restore();X+=w[k]
        ex=60+900*eo((t-.1)/.8);top=y-h-90;yp=top-150*eo((t-.1)/.8);line(c,[(60+(ex-60)*u,yp+(top+100-yp)*(1-u)**2) for u in np.linspace(0,1,24)],(*fg,.8),7,[4,20]);plane(c,ex,yp,-.18,2.2,fg)
    def _climb(s,c,w_,w,X,y,h,sz,t,tt,fg,GD):
        n=len(w_);st=min(120,560/n)
        for k,ch in enumerate(w_):
            q=back((t-.45*k/n+.02)/.40,1.6);yy=y+st*(n-1)/2-k*st;c.save();c.rectangle(0,0,W,yy+14);c.clip();s._put(c,ch,X,yy+(1-q)*(h+140),sz,fg);c.restore();c.new_path()
            if q>.02: c.set_source_rgba(*GD,1);c.rectangle(X,yy+14,w[k]*min(1,q)+2,14);c.fill()
            X+=w[k]
    def _wave(s,c,w_,w,X,y,h,sz,t,tt,fg,GD):
        for k,ch in enumerate(w_): q=eo((t+.05-.05*k)/.5);s._put(c,ch,X-900*(1-q),y+34*math.sin(tt*9-k*.9),sz,fg);X+=w[k]
        for r in range(3): line(c,[(x,y+110+r*62+26*math.sin(x/95+tt*(9-r)+r)) for x in range(-20,1110,18)],(*(GD if r==0 and GD!=fg else fg),1-.28*r),12)
    def _repeat(s,c,w_,w,X,y,h,sz,t,tt,fg,GD):
        for k in range(1+2*min(4,int(t*7+.3))):
            yy=y+(k+1)//2*(1 if k%2 else -1)*(h+34)
            if k==0: s._put(c,w_,X,yy,sz,fg)
            else: c.select_font_face("Anton",0,0);c.set_font_size(sz);c.set_line_width(5);c.set_source_rgba(*fg,.8);c.move_to(X,yy);c.text_path(w_);c.stroke()
    def _slam(s,c,w_,w,X,y,h,sz,t,tt,fg,GD):
        z=1+1.6*(1-eo((t+.06)/.32))+.05*t;r=.10*(1-eo(t/.4));sh=10*max(0,1-abs(t-.36)/.10);c.save();c.translate(540+sh*math.sin(tt*190),960);c.rotate(r);c.scale(z,z);s._put(c,w_,-sum(w)/2,h/2,sz,fg);c.restore();q=eo((t-.32)/.4)
        if q>0:
            for d in(-1,1): line(c,[(540,960+d*(h/2+70)),(540-d*430*q,960+d*(h/2+70))],(*(GD if GD!=fg else fg),1),14);line(c,[(540,960+d*(h/2+70)),(540+d*430*q,960+d*(h/2+70))],(*(GD if GD!=fg else fg),1),14)
def split(c,a,b,GD,t,op,DK=DK,OW=OW):
    s1=min(fitsz(c,a,980),560);h1=capH(c,s1);s2=min(fitsz(c,b,980),420) if b else 10;h2=capH(c,s2) if b else 0;g=46 if b else 0;top=960-(h1+g+h2)/2;y1=top+h1;y2=y1+g+h2;cut=y1+g/2
    for hf in(0,1):
        c.save();c.rectangle(0,-3000 if hf==0 else cut+op,W,cut+3000-op if hf==0 else 4000);c.clip();c.translate(0,-op if hf==0 else op);c.set_source_rgba(*DK,1);c.rectangle(0,0,W,H);c.fill();c.set_line_width(4);y=top-46;L=[]
        for k in range(4):
            tx,sz,hh=((b,s2,h2) if k%2==0 and b else (a,s1,h1));L.append((tx,sz,y,1 if k%2 else -1));y-=hh+46
        y=y2+46
        for k in range(4):
            tx,sz,hh=((a,s1,h1) if k%2==0 or not b else (b,s2,h2));y+=hh;L.append((tx,sz,y,1 if k%2==0 else -1));y+=46
        for k,(tx,sz,yy,d) in enumerate(L):
            q=eo((t-.03*(k%4))/.45);x=50+d*(1300*(1-q)+150*t);c.select_font_face("Anton",0,0);c.set_font_size(sz);wd=c.text_extents(tx)[4]+70;c.set_source_rgba(1,1,1,.26)
            for u in range(-2,3): c.move_to(x+u*wd,yy);c.text_path(tx)
            c.stroke()
        if hf==0: z=1+.4*(1-eo(t/.26));c.save();c.translate(540,(top+y1)/2);c.scale(z,z);text(c,a,0,h1/2,s1,(*GD,1),"Anton",bold=0);c.restore()
        elif b:
            q=back((t-.20)/.40,1.2);m=max(0,1-(t-.20)/.45) if t>.2 else 1;dx=-1300*(1-q);sk=.5*m
            for e in range(3,-1,-1): c.save();c.transform(C.Matrix(1,0,-sk,1,dx-e*70*m+sk*(y2-h2/2),0));text(c,b,540,y2,s2,(*((1,1,1) if e==0 else GD),1 if e==0 else .30),"Anton",bold=0);c.restore()
        c.restore()
AB=" ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
class Board:
    RW,CL=6,9;ST=(0.0,.62,1.15)
    def __init__(s,v):
        s.v=v;s.n=90;import unicodedata
        cl=lambda w:"".join(ch for ch in unicodedata.normalize("NFKD",w.upper()) if ch in AB)[:9]
        P=[cl(x) for x in v.c["opening"].get("board",[])];P=[x for x in P if x] or ["ANYWHERE"];P=(P*12)[:12];s.bs=[[""]*6,P[:6],P[6:12],["","",cl(v.c["opening"]["line1"]).center(9),cl(v.c["opening"]["line2"]).center(9),"",""]]
    ch=lambda s,q,r,k:s.bs[q][r].ljust(s.CL)[k]
    def flips(s): return [(s.ST[q]+.028*k+.035*r+.055*(m+.5),k,r,m==4) for r in range(s.RW) for k in range(s.CL) for q in range(3) if s.ch(q,r,k)!=s.ch(q+1,r,k) for m in range(5)]
    def frame(s,i):
        v=s.v;t=i/30;op=(i-68)/30;GD=v.pop;K=Cv(flat((.035,.037,.045),v.sc) if op<0 else v.frame(40+i-68),v.sc);c=K.c;cw,hh,gx,gy=104,150,10,22;x0=540-(s.CL*(cw+gx)-gx)/2;y0=960-(s.RW*(hh+gy)-gy)/2
        if op<.02: text(c,"DEPARTURES",x0,y0-60,60,(*GD,1),"Inter Display",al=0,sp=4);text(c,str(v.c["year"]),x0+s.CL*(cw+gx)-gx,y0-60,60,(1,1,1,.55),"Inter Display",al=1)
        for r in range(s.RW):
            for k in range(s.CL):
                dl=.028*k+.035*r;a,b,f=" "," ",1.
                for q in range(3):
                    u_=t-s.ST[q]-dl
                    if u_<0: break
                    A,B=s.ch(q,r,k),s.ch(q+1,r,k);n=5 if A!=B else 0;u=u_/.055
                    if u>=n: a=b=B;f=1.
                    else: m=int(u);sq=[A]+[AB[(r*7+k*11+q*5+z*13)%len(AB)] for z in range(n-1)]+[B];a,b,f=sq[m],sq[m+1],u-m
                sc=1.
                if op>0:
                    sc=1-ease((op-.045*math.hypot(k-4,(r-2.5)*1.3))/.22)
                    if sc<=0: continue
                hot=t>s.ST[2]+dl+.3 and r==2;c.save();c.translate(x0+k*(cw+gx)+cw/2,y0+r*(hh+gy)+hh/2);c.scale(1,sc)
                def half(z,top,sy=1.):
                    c.save();c.scale(1,sy);c.rectangle(-cw/2-1,-hh/2 if top else 1.5,cw+2,hh/2-1.5);c.clip();rr(c,-cw/2,-hh/2,cw,hh,14);c.set_source_rgba(*(GD if hot else (.125,.13,.155) if top else (.155,.16,.19)),1);c.fill()
                    if z!=" ": text(c,z,0,43,118,(*(DK if hot else (1,1,1)),1),"Inter Display")
                    c.restore()
                half(b,1);half(a,0)
                if f<1: half(a,1,1-2*f) if f<.5 else half(b,0,2*f-1)
                c.restore()
        return K.done()
class Title:
    """no separate opening: the title sits over the first two seconds of map"""
    n=0
    def __init__(s,v): s.v=v
    def over(s,im,i):
        t=i/30;a=ease((t+.2)/.3)*(1-ease((t-1.65)/.4))
        if a<=0: return im
        K=Cv(im,s.v.sc);o=s.v.c["opening"];text(K.c,o["line1"].upper(),540,820,min(330,fitsz(K.c,o["line1"].upper(),960)),(1,1,1,a),"Anton",bold=0,sh=.4);text(K.c,o["line2"],540,915,62,(1,1,1,a),bold=0,sh=.5);return K.done()
def make(v): return dict(words=Words,board=Board).get(v.c["opening"]["style"],Title)(v)

# ================= three more openings =================
def globe(v,cx,cy,rad,la0,lo0,shade=1.):
    """Earth as a ball, from the same NASA map"""
    L=v.L[0];em=np.asarray(L.p[0]);n=em.shape[1];sc=v.sc;hw,hh=int(W*sc),int(H*sc);la,lo=math.radians(la0),math.radians(lo0);f=np.array([math.cos(la)*math.cos(lo),math.cos(la)*math.sin(lo),math.sin(la)]);e=np.array([-math.sin(lo),math.cos(lo),0]);R=np.stack([e,np.cross(f,e),f]).astype(np.float32)
    x0,x1=max(0,int((cx-rad)*sc)-2),min(hw,int((cx+rad)*sc)+3);y0,y1=max(0,int((cy-rad)*sc)-2),min(hh,int((cy+rad)*sc)+3)
    if x1<=x0 or y1<=y0: return None
    import cv2
    yv,xv=np.mgrid[y0:y1,x0:x1].astype(np.float32);X=(xv/sc-cx)/rad;Y=-(yv/sc-cy)/rad;d2=X*X+Y*Y;Z=np.sqrt(np.clip(1-d2,0,1));p=np.stack([X,Y,Z],-1)@R;a=np.arcsin(np.clip(p[...,2],-.996,.996));o=np.arctan2(p[...,1],p[...,0])
    g=cv2.remap(em,((o/math.pi+1)/2*n).astype(np.float32),((1-np.arcsinh(np.tan(a))/math.pi)/2*n-L.y0).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32);g=np.clip((g/255-.05)*1.2,0,1)**.8*255
    sh=(np.clip(.35+.95*(X*-.35+Y*.35+Z*.87),0,1.12)*shade+(1-shade))[...,None];return (y0,y1,x0,x1),np.clip(g*sh,0,255),np.clip((1-np.sqrt(d2))*rad*sc+.5,0,1)[...,None],R
def put(im,G):
    if G is None: return im
    (y0,y1,x0,x1),g,a,_=G;im[y0:y1,x0:x1]=(im[y0:y1,x0:x1]*(1-a)+g*a).astype(np.uint8);return im
def rise(c,s,x,y,sz,col,t,sp=0,d=.022):
    c.select_font_face("Inter Display",0,1);sz=min(sz,sz*940/max(1,(lambda:(c.set_font_size(sz),c.text_extents(s)[4]+sp*len(s))[1])()));c.set_font_size(sz);w=[c.text_extents(ch)[4]+sp for ch in s];X=x-(sum(w)-sp)/2;c.save();c.rectangle(0,y-sz,W,sz*1.28);c.clip()
    for k,ch in enumerate(s): q=eo((t-d*k)/.32);c.move_to(X,y+(1-q)*sz*1.3);c.set_source_rgba(*col,1);c.show_text(ch);c.new_path();X+=w[k]
    c.restore()
class Globe:
    """the Earth rolls in as the zero of the year, then the camera dives into it"""
    n=78
    def __init__(s,v): s.v=v
    def frame(s,i):
        import cv2
        v=s.v;t=i/30;sc=v.sc;GD=v.pop;fg=DK if .3*GD[0]+.59*GD[1]+.11*GD[2]>.45 else OW;Y=str(v.c["year"]);z0=Y.index("0") if "0" in Y else 1;T1=1.6;cy,sz=880,400;b=v.c["bases"][0]
        z=1 if t<T1 else math.exp(2.62*ei((t-T1)/.75));K=Cv(flat(GD,sc),sc);c=K.c;h=capH(c,sz);R0=h/2*1.03;wd=chars(c,Y,sz);wd[z0]=2*R0;tot=sum(wd)+66;x=540-tot/2;pos=[]
        for k in range(4): pos.append(x);x+=wd[k]+22
        gx,gy=pos[z0]+R0,cy-h/2;mv=eo((t-T1)/.6) if t>T1 else 0;fx,fy=gx+(540-gx)*mv,gy+(H*.56-gy)*mv
        for k,ch in enumerate(Y):
            if k==z0: continue
            q=back((t-.02-.13*k)/.42);c.select_font_face("Anton",0,0);c.set_font_size(sz*z);c.move_to(fx+(pos[k]-gx)*z,fy+(cy-(1-q)*1150-gy)*z);c.set_source_rgba(*fg,1);c.show_text(ch);c.new_path()
        if t<T1+.3: c.save();c.translate(fx,fy);c.scale(z,z);c.translate(-gx,-gy);rise(c,v.c["opening"]["line2"].upper(),540,cy+150,60,fg,t-.75 if t<T1 else .9-6*(t-T1),9);c.restore()
        im=K.done().copy();q=back((t-.05)/.6,1.3);X=-300+(gx+300)*min(1.04,q) if t<.75 else fx;f=eo(t/2.0);im=put(im,globe(v,X,fy,R0*z,b["lat"]*f,b["lon"]-327*(1-f),1-.9*ei((t-T1)/.7)))
        if i>=71: a=ease((i-70)/7);im=cv2.addWeighted(v.frame(32+i-71),a,im,1-a,0)
        return im
class Numbers:
    """giant digits slam in as windows onto the map, then we fly through one"""
    n=69
    def __init__(s,v): s.v=v
    def frame(s,i):
        v=s.v;t=i/30;sc=v.sc;T1=46/30;Y=str(v.c["year"])
        if i<47: im=v.look(View(v.fin[0],v.fin[1]+.02,max(.06,min(.12,math.exp(v.fin[2])*.6))*(1-.10*min(t,1.5)),-math.radians(-14+8*t),40,cy=.5).bg(sc,v.L),10)
        else: im=v.frame(18+i-47)
        K=Cv(im,sc);c=K.c;z=1 if t<T1 else math.exp(4.6*ei((t-T1)/.75));sz=905;h=capH(c,sz);y1,y2=900,1020+h;w=chars(c,Y,sz);k_=min(1,1020/max(w[0]+w[1],w[2]+w[3]));r1,r2=540-(w[0]+w[1])/2,540-(w[2]+w[3])/2;P=[(r1,y1),(r1+w[0],y1),(r2,y2),(r2+w[2],y2)];fr=[(-1100,0),(0,-1500),(0,1500),(1100,0)];ax,ay=r1+w[0]+w[1]*.20,y1-h*.5;mv=eo((t-T1)/.7) if t>T1 else 0;tx,ty=ax+(540-ax)*mv,ay+(1000-ay)*mv
        c.push_group();c.set_source_rgba(*OW,1);c.paint();c.set_operator(C.OPERATOR_DEST_OUT);c.set_source_rgba(0,0,0,1)
        for k,(d,(X,Yy),(dx,dy)) in enumerate(zip(Y,P,fr)): q=1-back((t-.08*k)/.5,1.2);c.select_font_face("Anton",0,0);c.set_font_size(sz*z);c.move_to(tx+(X+dx*q-ax)*z,ty+(Yy+dy*q-ay)*z);c.show_text(d);c.new_path()
        c.set_operator(C.OPERATOR_OVER)
        if t<T1+.3: c.save();c.translate(tx,ty);c.scale(z,z);c.translate(-ax,-ay);rise(c,v.c["opening"]["line2"].upper(),540,981,58,DK,t-.6,11);c.restore()
        c.pop_group_to_source();c.paint();return K.done()
def _ell(cx,cy,a,b,t0,t1,n=40): t=np.radians(np.linspace(t0,t1,n));return [(cx+a*math.cos(q),cy+b*math.sin(q)) for q in t]
def _digit(d,x,y,w,h):
    p=lambda *q:[(x+w*a,y+h*b) for a,b in q]
    g={"0":_ell(x+w/2,y+h/2,w/2,h/2,-90,270,70),"1":p((.15,.2),(.55,0),(.55,1)),"2":_ell(x+w/2,y+h*.27,w/2,h*.27,-165,38)+p((.42,.68),(0,1),(1,1)),"3":_ell(x+w*.45,y+h*.25,w*.45,h*.25,-160,90)+_ell(x+w*.45,y+h*.74,w*.52,h*.26,-90,160),"4":p((.70,1),(.70,0),(0,.70),(1,.70)),"5":p((.95,0),(.12,0),(.06,.44))+_ell(x+w*.45,y+h*.68,w*.53,h*.32,-125,150),"6":p((.80,0),(.42,.22),(.08,.55))+_ell(x+w/2,y+h*.71,w/2,h*.29,-180,-538,60),"7":p((0,0),(1,0),(.35,1)),"8":_ell(x+w/2,y+h*.25,w*.42,h*.25,90,-270)+_ell(x+w/2,y+h*.75,w/2,h*.25,-90,270),"9":_ell(x+w/2,y+h*.29,w/2,h*.29,0,-358,60)+p((1,.45),(.62,1))}[d]
    g=np.array(g);u=np.r_[0,np.cumsum(np.hypot(*np.diff(g,axis=0).T))];t=np.linspace(0,u[-1],160);return np.c_[np.interp(t,u,g[:,0]),np.interp(t,u,g[:,1])]
class Route:
    """the travel line draws the year like a road, dropping pins on the way"""
    n=75
    def __init__(s,v):
        s.v=v;s.D=[_digit(d,x,640,195,400) for d,x in zip(str(v.c["year"]),(78,321,564,807))];nm=[o[0] for g in v.G if g["k"]=="trip" for o in g["lb"][:1]];nm=[x for x in dict.fromkeys(nm) if len(x)<13];s.nm=([v.c["bases"][0]["name"]]+[x for x in nm if x!=v.c["bases"][0]["name"]]+["Home"]*4)[:4]
    def frame(s,i):
        v=s.v;t=i/30;T1=2.0;GD=v.pop;D=s.D;m=min(t,T1);im=v.look(View(*v.home,max(.075,2*v.hw)*(1-.10*m),-math.radians(-10+4*m),44,cy=.52).bg(v.sc,v.L),44,.60) if i<60 else v.frame(47+i-60);K=Cv(im,v.sc);c=K.c;z=math.exp(2.3*ei((t-T1)/.5)) if t>T1 else 1;hx,hy=D[3][-1];c.push_group();c.translate(hx+(540-hx)*(1-1/z),hy+(1000-hy)*(1-1/z));c.scale(z,z);c.translate(-hx,-hy);G=[];u=0
        for k in range(4):
            G.append((1,D[k],u,u+.34));u+=.34
            if k<3: a,b=D[k][-1],D[k+1][0];q=np.linspace(0,1,40)[:,None];G.append((0,a+(b-a)*q-np.array([0,150])*4*q*(1-q),u,u+.09));u+=.09
        hd=None
        for ty,p,a,b in G:
            if t<a: break
            q=p[:max(2,int(len(p)*min(1,(t-a)/(b-a))))]
            if ty: line(c,q,(0,0,0,.45),50);line(c,q,(*GD,1),34);line(c,q,(1,1,1,.7),5,[26,26])
            else: line(c,q,(1,1,1,.45),5,[2,15])
            hd=q[-1]
        for k in range(4):
            a=G[2*k][2]
            if t<a: continue
            q=back((t-a-.03)/.28);X,Y=D[k][0];c.set_source_rgba(1,1,1,1);c.arc(X,Y,max(.1,13*q),0,7);c.fill()
            if q>.05: c.save();c.translate(X,Y-22);c.scale(q,q);c.select_font_face("Inter Display",0,1);c.set_font_size(34);w=c.text_extents(s.nm[k])[4]+34;ox=max(0,w/2+28-X)-max(0,X+w/2+28-W);c.set_source_rgba(1,1,1,.97);rr(c,ox-w/2,-70,w,56,13);c.fill();text(c,s.nm[k],ox,-30,34,(.1,.1,.12,1),"Inter Display");c.restore()
        if hd is not None: c.set_source_rgba(1,1,1,1);c.arc(*hd,30,0,7);c.fill();c.set_source_rgba(*[q*.85 for q in GD],1);c.arc(*hd,18,0,7);c.fill()
        if t<T1+.3: rise(c,v.c["opening"]["line2"].upper(),540,1195,62,(1,1,1),t-1.35,8)
        c.pop_group_to_source();c.paint_with_alpha(max(0,1-ease((t-T1-.1)/.35)));return K.done()
STYLES=dict(words=Words,board=Board,globe=Globe,numbers=Numbers,route=Route,title=Title);HAND=dict(globe=39,numbers=40,route=62)
def plan(cfg):
    st=cfg["opening"]["style"]
    if st=="words": return len(words(cfg))*bf(cfg)+25+REVEAL,62
    if st=="board": return 90,62
    return (STYLES[st].n,HAND[st]) if st in HAND else (0,0)
def make(v): return STYLES.get(v.c["opening"]["style"],Title)(v)
