"""Drawing helpers: camera, lines, text, icons, flags."""
import math,os,json,subprocess,glob,cv2,numpy as np,cairocffi as C
W,H=1080,1920
def ease(t): t=min(1,max(0,t));return t*t*(3-2*t)
def back(t,k=1.9): t=min(1,max(0,t))-1;return 1+(k+1)*t**3+k*t**2
def ei(t): t=min(1,max(0,t));return t**3
def eo(t): return 1-(1-min(1,max(0,t)))**3
def gauss(K,s):
    K=np.asarray(K,float);r=int(3*s);g=np.exp(-.5*(np.arange(-r,r+1)/s)**2);g/=g.sum()
    return np.stack([np.convolve(np.pad(K[:,i],r,"edge"),g,"valid") for i in range(K.shape[1])],1)
class View:
    def __init__(s,x,y,w,rot=0,tilt=0,cy=.46,f=1900):
        k=W/w;c,n=math.cos(rot),math.sin(rot);a=math.radians(tilt)
        A=np.array([[k,0,-x*k],[0,k,-y*k],[0,0,1.]]);R=np.array([[c,-n,0],[n,c,0],[0,0,1.]]);P=np.array([[f,0,0],[0,f*math.cos(a),0],[0,-math.sin(a),f]])
        s.M=np.array([[1,0,W/2],[0,1,H*cy],[0,0,1.]])@P@R@A;s.x,s.y,s.w,s.f=x,y,w,f
    def pr(s,q):
        q=np.asarray(q,float).reshape(-1,2);r=np.c_[q,np.ones(len(q))]@s.M.T;d=r[:,2];o=r[:,:2]/np.where(np.abs(d)<1e-6,1e-6,d)[:,None];o[d<.25*s.f]=np.nan;return o
    def bg(s,sc,layers):
        o=np.empty((int(H*sc),int(W*sc),3),np.uint8);o[:]=(214,200,184);D=np.diag([sc,sc,1.])
        for L in layers:
            if s.w>L.maxw or (not L.wrap and (L.box[2]<s.x-2.6*s.w or L.box[0]>s.x+2.6*s.w or L.box[3]<s.y-6*s.w or L.box[1]>s.y+3*s.w)): continue
            px=W*sc/(s.w*L.n);l=min(len(L.p)-1,max(0,int(math.floor(math.log2(1/px)+.35)) if px<1 else 0));k=2**l
            for off in((-1,0,1) if L.wrap else (0,)):
                I=np.array([[k/L.n,0,L.x0/L.n+off],[0,k/L.n,L.y0/L.n],[0,0,1.]]);cv2.warpPerspective(np.asarray(L.p[l]),D@s.M@I,(o.shape[1],o.shape[0]),dst=o,flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_TRANSPARENT)
        return o
class Cv:
    def __init__(s,im,sc):
        s.a=cv2.cvtColor(im,cv2.COLOR_BGR2BGRA);h,w=im.shape[:2];s.sf=C.ImageSurface.create_for_data(memoryview(s.a.reshape(-1)),C.FORMAT_ARGB32,w,h,w*4);s.c=C.Context(s.sf);s.c.scale(sc,sc)
    def done(s): s.sf.flush();return s.a[...,:3]
def flat(col,sc): o=np.empty((int(H*sc),int(W*sc),3),np.uint8);o[:]=[int(255*x) for x in col[::-1]];return o
def line(c,q,col,w,dash=None):
    c.set_source_rgba(*col);c.set_line_width(w);c.set_line_join(C.LINE_JOIN_ROUND);c.set_line_cap(C.LINE_CAP_ROUND);c.set_dash(dash or []);up=1;c.new_path()
    for x,y in q:
        if not(-6000<x<7000 and -6000<y<8000): up=1;continue
        (c.move_to if up else c.line_to)(x,y);up=0
    c.stroke();c.set_dash([]);c.new_path()
def text(c,s,x,y,sz,col,font="Inter",bold=1,al=.5,sh=0,sp=0):
    c.select_font_face(font,0,1 if bold else 0);c.set_font_size(sz);adv=[c.text_extents(ch)[4]+sp for ch in s] if sp else None;w=sum(adv) if sp else c.text_extents(s)[4];x0=x-w*al
    def put(dy):
        if sp:
            X=x0
            for ch,a in zip(s,adv): c.move_to(X,y+dy);c.show_text(ch);X+=a
        else: c.move_to(x0,y+dy);c.show_text(s)
    if sh: c.set_source_rgba(0,0,0,sh*(col[3] if len(col)>3 else 1));put(3)
    c.set_source_rgba(*(col if len(col)>3 else (*col,1)));put(0);c.new_path();return w
def fitsz(c,s,w,font="Anton"): c.select_font_face(font,0,0);c.set_font_size(100);return 100*w/max(1,c.text_extents(s)[4])
def capH(c,sz): c.select_font_face("Anton",0,0);c.set_font_size(sz);return -c.text_extents("H")[1]
def chars(c,s,sz): c.select_font_face("Anton",0,0);c.set_font_size(sz);return [c.text_extents(ch)[4] for ch in s]
def rr(c,x,y,w,h,r):
    c.new_sub_path();c.arc(x+w-r,y+r,r,-math.pi/2,0);c.arc(x+w-r,y+h-r,r,0,math.pi/2);c.arc(x+r,y+h-r,r,math.pi/2,math.pi);c.arc(x+r,y+r,r,math.pi,1.5*math.pi);c.close_path()
def plane(c,x,y,r,k,fg):
    c.save();c.translate(x,y);c.rotate(r);c.scale(k,k);c.move_to(34,0)
    for q in((22,-6),(8,-6),(-10,-34),(-18,-34),(-8,-6),(-24,-5),(-32,-15),(-38,-15),(-33,0),(-38,15),(-32,15),(-24,5),(-8,6),(-18,34),(-10,34),(8,6),(22,6)): c.line_to(*q)
    c.close_path();c.set_source_rgba(*fg,1);c.fill();c.restore()
def icon(c,x,y,mm,code,s,k=1.):
    c.save();c.translate(x,y);c.scale(k,k);snow=70<code<78 or code in(85,86);wet=mm>=.5
    if not wet and code<=1:
        c.set_source_rgba(1,.80,.25,1);c.arc(0,0,21,0,7);c.fill();c.set_line_width(6);c.set_line_cap(C.LINE_CAP_ROUND)
        for q in range(8): a=q*math.pi/4+s*.6;c.move_to(31*math.cos(a),31*math.sin(a));c.line_to(41*math.cos(a),41*math.sin(a));c.stroke()
    else:
        if not wet and code==2: c.set_source_rgba(1,.80,.25,1);c.arc(24,-24,20,0,7);c.fill()
        c.set_source_rgba(1,1,1,1)
        for dx,dy,q in((-19,-6,17),(3,-16,23),(23,-5,16)): c.arc(dx,dy,q,0,7);c.fill()
        rr(c,-36,-8,75,20,10);c.fill()
        if wet:
            c.set_source_rgba(*((1,1,1,1) if snow else (.40,.75,1,1)));c.set_line_width(6);c.set_line_cap(C.LINE_CAP_ROUND)
            for q in range(2 if mm<2.5 else 3 if mm<10 else 4):
                f=(s*2+q*.37)%1;X=-24+q*17;c.move_to(X,20+12*f);c.line_to(*((X,20.5+12*f) if snow else (X-5,33+12*f)));c.stroke()
    c.restore();c.new_path()
# ---------- fonts and flags are fetched once from npm if this machine lacks them
def ensure_assets(cache):
    os.makedirs(cache+"/a",exist_ok=True);fam=subprocess.run(["fc-list",":","family"],capture_output=True,text=True).stdout
    def npm(p): subprocess.run(f"cd {cache}/a && npm pack {p} --silent && for f in *.tgz; do mkdir -p x && tar xzf $f -C x && rm $f; done",shell=True,check=False,capture_output=True)
    if "Anton" not in fam or "Inter Display" not in fam:
        for p in("@expo-google-fonts/anton","@expo-google-fonts/inter"): npm(p);os.system(f"mkdir -p ~/.fonts && find {cache}/a/x -name '*.ttf' -exec cp {{}} ~/.fonts/ \\; && rm -rf {cache}/a/x")
        os.system("fc-cache -f >/dev/null 2>&1")
    _borders(cache)
    if not os.path.exists(cache+"/a/flags/country.json"): npm("flag-icons");os.system(f"mkdir -p {cache}/a/flags && cp {cache}/a/x/package/flags/4x3/*.svg {cache}/a/x/package/country.json {cache}/a/flags/ 2>/dev/null; rm -rf {cache}/a/x")
def _borders(cache):
    if os.path.exists(cache+"/a/codes.json"): return
    subprocess.run(f"cd {cache}/a && npm pack world-atlas i18n-iso-countries --silent && for f in *.tgz; do mkdir -p x && tar xzf $f -C x && rm $f; done; cp x/package/countries-10m.json borders.json; cp x/package/codes.json codes.json; rm -rf x",shell=True,check=False,capture_output=True)
def countries(cache):
    try: return {**{x["code"].upper():x["name"] for x in json.load(open(cache+"/a/flags/country.json"))},"US":"United States","GB":"United Kingdom","AE":"UAE","KR":"South Korea"}
    except Exception: return {}
_fl={}
def flag(c,cache,cc,x,y,w,a=1):
    """x,y = centre"""
    if cc not in _fl:
        try:
            import cairosvg,io;_fl[cc]=C.ImageSurface.create_from_png(io.BytesIO(cairosvg.svg2png(url=f"{cache}/a/flags/{cc.lower()}.svg",output_width=320)))
        except Exception: _fl[cc]=None
    h=w*.72;s=_fl[cc];c.save();rr(c,x-w/2,y-h/2,w,h,9);c.clip()
    if s: c.translate(x-w/2,y-h/2);c.scale(w/s.get_width(),h/s.get_height());c.set_source_surface(s,0,0);c.paint_with_alpha(a)
    else: c.set_source_rgba(.3,.33,.4,a);c.paint();text(c,cc,x,y+w*.12,w*.34,(1,1,1,a))
    c.restore();c.new_path();rr(c,x-w/2,y-h/2,w,h,9);c.set_source_rgba(1,1,1,.7*a);c.set_line_width(3);c.stroke()
