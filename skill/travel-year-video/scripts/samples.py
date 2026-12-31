"""Labelled samples of every choice, drawn from the person's own data: a picture sheet, plus a short clip for things that move."""
import subprocess,copy,os,cv2,numpy as np
from draw import *
import openings,sound
OPT=dict(openings=[("words","Action words"),("globe","Earth as the zero"),("numbers","Map inside the numbers"),("route","Route draws the year"),("board","Departure board"),("title","Simple title")],
 prints=[("print","Green + red"),("print-navy","Navy + orange"),("print-pink","Pink + navy"),("print-marigold","Marigold + maroon"),("print-news","Newspaper + red"),("print-violet","Violet + red"),("print-night","Night + yellow")],
 looks=[("satellite","Satellite"),("neon","Neon night"),("vintage","Vintage paper"),("noir","Black and white"),("sunset","Sunset"),("monsoon","Monsoon"),("blueprint","Blueprint"),("clean","Clean white"),("print","Print dots"),("trail","Route map"),("heat","Heatmap"),("flyover","Satellite flyover")],
 weather=[("line","In the distance line"),("card","Card at the top"),("pins","On the place labels"),("off","No weather")],
 endings=[("wheel","Year wheel"),("globe","Globe"),("beats","One number at a time"),("ticket","Travel pass"),("bars","Trip by trip")])
def tag(im,l,n,sc):
    K=Cv(im,sc);c=K.c;c.select_font_face("Inter",0,1);c.set_font_size(34);w=c.text_extents(n)[4]+118;rr(c,540-w/2,1770,w,74,37);c.set_source_rgba(0,0,0,.78);c.fill();c.set_source_rgba(1,.74,.18,1);c.arc(540-w/2+38,1807,27,0,7);c.fill();text(c,l,540-w/2+38,1819,34,(.05,.05,.08),"Inter Display");text(c,n,540-w/2+80,1819,34,(1,1,1),al=0);return K.done()
def make(v,what,d):
    L=OPT[what];sc=v.sc;P=[];clips=[];keep=copy.deepcopy(v.c)
    big=max([g for g in v.G if g["k"]=="trip" and not g.get("air")] or v.G,key=lambda g:(what=="weather" and any(v.wx.get((o[2],o[3])) for o in g["lb"][:1+len(g["lb"])//2]) if g["k"]=="trip" else 0,g["d"]));mid=int((big["s"]+.42*big["d"])*30)
    if what=="weather" and big["k"]=="trip":   # a moment when a label with a temperature is on screen
        u=next((k for k,o in enumerate(big["lb"]) if v.wx.get((o[2],o[3])) and big["ix"][k]>15),None)
        if u is not None: mid=next(i for i in range(int(big["s"]*30),int(big["e"]*30)+1) if v.prog(big,i/30)*(big["n"]-1)>=big["ix"][u]-6 or i>=int(big["e"]*30))
    for k,(st,nm) in enumerate(L):
        l="ABCDEFGHIJKLMNOP"[k];c=v.c
        if what=="openings":
            c["opening"]["style"]=st;op=openings.make(v);n,J=openings.plan(c);tot=n+48 if n else 100;fr=(lambda i,op=op,n=n,J=J:op.frame(i) if i<n else v.frame(i-n+J)) if n else (lambda i,op=op:op.over(v.frame(i),i));P+=[tag(fr(i).copy(),l,nm,sc) for i in((int(n*.30),int(n*.66)) if n else (30,75))];clips.append((fr,tot,l,nm,op,J))
        elif what=="endings": c["ending"]["style"]=st;import ending;fr=lambda i:ending.draw(v,i);P.append(tag(fr(100).copy(),l,nm,sc));clips.append((fr,112,l,nm,None,0));keepst=st
        elif what in("looks","prints"): v.set_look(st);P.append(tag(v.frame(mid).copy(),l,nm,sc))
        else: c["weather"]=st;P.append(tag(v.frame(mid).copy(),l,nm,sc))
    n=len(P);cols=4 if n>4 else n if n<4 else 2;rows=-(-n//cols);P+=[np.zeros_like(P[0])]*(cols*rows-n);sh=np.vstack([np.hstack(P[r*cols:(r+1)*cols]) for r in range(rows)]);sh=cv2.resize(sh,None,fx=.75,fy=.75,interpolation=cv2.INTER_AREA) if cols==4 else sh;cv2.imwrite(f"{d}/samples-{what}.jpg",sh,[1,90]);print("wrote",f"{d}/samples-{what}.jpg")
    if clips:
        w,h=int(W*sc),int(H*sc);out=f"{d}/samples-{what}.mp4";q=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r","30","-i","-","-c:v","libx264","-crf","23","-preset","veryfast","-pix_fmt","yuv420p","-movflags","+faststart",out],stdin=subprocess.PIPE)
        for (st,_),(fr,tot,l,nm,op,J) in zip(L,clips):
            v.c["opening" if what=="openings" else "ending"]["style"]=st
            for i in range(tot): q.stdin.write(cv2.cvtColor(tag(fr(i).copy(),l,nm,sc),cv2.COLOR_BGR2RGB).tobytes())
        q.stdin.close();q.wait();print("wrote",out)
    v.c.clear();v.c.update(keep);v.set_look(keep.get("look","satellite"))
