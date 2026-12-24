"""Two cover images. Text stays inside the middle 3:4 area that Instagram's grid shows."""
import math,cv2,numpy as np
from draw import *
from openings import words,DK,OW
import cairocffi as C
def make(v,d):
    ac=v.ac;c_=v.c;S=c_["stats"];L=[g for g in v.G if g["k"]=="trip" and not g.get("air")]
    g=max(L,key=lambda g:len(g["lb"])*10+g["d"]);Q=g["Q"];a,b=Q.min(0),Q.max(0);m=(a+b)/2;w=max((b-a)[0]/.80,(b-a)[1]/.42,.006);vw=View(m[0],m[1],w,0,48,cy=.33);im=v.look(vw.bg(1,v.L),50);K=Cv(im,1);c=K.c
    q=C.LinearGradient(0,740,0,1130);q.add_color_stop_rgba(0,.035,.04,.055,0);q.add_color_stop_rgba(1,.035,.04,.055,.90);c.set_source(q);c.rectangle(0,740,W,1180);c.fill();q=vw.pr(Q);line(c,q,(0,0,0,.45),26);line(c,q,(*ac,1),15);line(c,q,(1,1,1,.7),4);used=[]
    for o in sorted(g["lb"],key=lambda o:-len(o[0])):
        X,Y=vw.pr(v.wxy([(o[2],o[3])]))[0]
        if 60<X<1020 and 430<Y<900 and all(abs(X-x)>190 or abs(Y-y)>95 for x,y in used) and len(used)<6: used.append((X,Y));v.pin(c,X,Y,o[0],1)
    l1,l2=c_["opening"]["line1"].upper(),c_["opening"]["line2"].upper();s1=min(fitsz(c,l1,800),470);h1=capH(c,s1);s2=min(fitsz(c,l2,800),260);h2=capH(c,s2);y=975+(150-0 if h1+h2<420 else 0);text(c,l1,540,y+h1,s1,(*ac,1),"Anton",bold=0,sh=.4);text(c,l2,540,y+h1+38+h2,s2,(1,1,1,1),"Anton",bold=0,sh=.4)
    mi=c_["units"]=="mi";n=len(S["countries"]);z=f"{S['km']*(.621371 if mi else 1):,.0f} {c_['units']}   ·   {n} {'countries' if n!=1 else 'country'}   ·   {S['places']} places";text(c,z,540,min(1650,y+h1+h2+130),min(40,fitsz(c,z,900,'Inter')),(1,1,1,.92));cv2.imwrite(d+"/cover-map.jpg",K.done(),[1,96])
    lum=.3*ac[0]+.59*ac[1]+.11*ac[2];fg=DK if lum>.45 else OW;K=Cv(flat(ac,1),1);c=K.c;R=words(c_)[:6] or [l1];gp=24;rh=(1100-gp*len(R))/len(R);rh=min(rh,300);y=420+(1100-(rh+gp)*len(R))/2
    for i,w_ in enumerate(R):
        c.save();c.select_font_face("Anton",0,0);c.set_font_size(300);e=c.text_extents(w_);c.translate(90,y);c.scale(900/e[2],rh/e[3]);c.move_to(-e[0],-e[1]);c.set_source_rgba(*fg,1)
        if i==len(R)-1 and len(R)>1: c.text_path(w_);c.restore();c.set_line_width(6);c.stroke()
        else: c.show_text(w_);c.restore()
        c.new_path();y+=rh+gp
    rr(c,90,y+10,900,118,.1);c.set_source_rgba(*fg,1);c.fill();t=f"{l1} {l2}";text(c,t,540,y+101,min(88,fitsz(c,t,760)),(*ac,1),"Anton",bold=0,sp=7);plane(c,905,316,-.12,1.6,fg);line(c,[(95+800*u,333-14*u-46*math.sin(u*math.pi)) for u in np.linspace(0,.92,40)],(*fg,.85),7,[4,20]);cv2.imwrite(d+"/cover-words.jpg",K.done(),[1,96]);print("wrote",d+"/cover-map.jpg and cover-words.jpg")
