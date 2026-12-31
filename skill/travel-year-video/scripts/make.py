#!/usr/bin/env python3
"""Travel year video.
  make.py check                                   is everything reachable?
  make.py analyze FILE --year Y --tz Area/City    find trips -> config.json
  make.py analyze FILE --all --tz Area/City       the complete history in one video
  make.py plan                                    what the video will contain, no drawing
  make.py samples openings|looks|prints|weather|endings  every choice side by side, from this person's own trips
  make.py still                                   contact sheet of the whole video
  make.py preview                                 540x960 video
  make.py final                                   1080x1920 video (only after the person confirms)
  make.py cover                                   two cover images
Add --dir WORKDIR to keep several projects apart (default ./travel-video)."""
import argparse,json,os,subprocess,sys,time
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
def deps():
    import importlib.util as u
    miss=[p for m,p in(("numpy","numpy"),("cv2","opencv-python-headless"),("scipy","scipy"),("cairocffi","cairocffi"),("cairosvg","cairosvg"),("reverse_geocoder","reverse_geocoder")) if u.find_spec(m) is None]
    if miss: subprocess.run([sys.executable,"-m","pip","install","-q","--break-system-packages",*miss],check=True)
def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);p.add_argument("cmd",choices="check analyze plan samples still preview final cover _part".split());p.add_argument("file",nargs="?");p.add_argument("--year",type=int);p.add_argument("--tz");p.add_argument("--dir",default="travel-video");p.add_argument("--away",type=float,default=60);p.add_argument("--all",action="store_true",help="complete history instead of one year");p.add_argument("--range");p.add_argument("--sc",type=float);a=p.parse_args();deps()
    d=os.path.abspath(a.dir);cache=d+"/cache";os.makedirs(cache+"/tiles",exist_ok=True);os.makedirs(cache+"/layers",exist_ok=True);cp=d+"/config.json"
    import draw,maps,weather
    if a.cmd=="check":
        draw.ensure_assets(cache);ok=True
        try: ok=maps.tile(cache,"bm",3,5,3) is not None;print("map imagery:","ok" if ok else "FAILED")
        except maps.Blocked as e: print(e)
        _,m=weather.fetch(cache,[(51.5,-0.1)],"2025-01-01","2025-12-31");print("weather:",m or "ok");print("flags:","ok" if draw.countries(cache) else "missing (codes will be shown)");return
    if a.cmd=="analyze":
        import core
        if not a.tz or not(a.year or a.all): sys.exit("analyze needs --tz, and --year or --all")
        draw.ensure_assets(cache);c=core.analyze(a.file,a.year,a.tz,a.away,draw.countries(cache),cache,a.all);json.dump(c,open(cp,"w"),indent=1,ensure_ascii=False);S=c["stats"];print(f"wrote {cp}\nhome: "+" and ".join(f"{b['name']} ({b['nights']} nights)" for b in c["bases"])+f"\ntotals: {S['km']:,} km, {S['places']} places, countries {S['countries']}, layover only {S['layover_only']}, {S['third']}\ndata: {c['about']}")
        for t in c["trips"]:
            print(f"#{t['id']} {t['title']} | {t['start']} to {t['end']} | {t['far_km']} km away")
            for o in t["stops"]: print(f"     {o['date']} {o['name']}, {o['area']}, {o['cc']} ({o['lat']}, {o['lon']}) {o['hours']}h"+(" LAYOVER" if o["layover"] else ""))
            for f in t["flights"]: print(f"     flight {f['date']} {f['from']} -> {f['to']} ({f['to_lat']}, {f['to_lon']})")
        return
    c=json.load(open(cp));import video,openings
    sc=a.sc or {"still":.25,"samples":.5,"preview":.5,"plan":.1}.get(a.cmd,1.0);v=video.Video(c,cache,sc,need_maps=a.cmd!="plan");v.names=draw.countries(cache);op=openings.make(v);n0,J=openings.plan(c);tot=n0+v.NB-J
    def fr(i):
        if i<n0: return op.frame(i)
        im=v.frame(i-n0+J);return op.over(im,i) if n0==0 else im
    if a.cmd in("plan","still"):
        print(f"length {tot/30:.1f} s, pace x{v.pace:.2f}");print("trips without their own title (still drawn on the map):",", ".join(v.dropped) or "none")
        for g in v.G: print(f"  {(n0-J)/30+g['s']:5.1f}s {g['d']:.1f}s ",("between trips" if g["k"]=="lapse" else ("flight " if g.get("air") else "")+g["ch"]+": "+", ".join(o[0] for o in g["lb"])))
        if v.wmsg: print(v.wmsg)
    if a.cmd=="plan": return
    if a.cmd=="_part":
        import cv2;i0,i1,out=a.range.split(",");i0,i1=int(i0),int(i1);w,h=int(draw.W*sc),int(draw.H*sc);hq=sc>=1;q=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r","30","-i","-","-vf","scale=out_color_matrix=bt709:out_range=tv,format=yuv420p","-c:v","libx264","-crf","17" if hq else "23","-preset","faster" if hq else "veryfast","-profile:v","high","-g","60","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-video_track_timescale","15360",out+".tmp.mp4"],stdin=subprocess.PIPE)
        for i in range(i0,i1): q.stdin.write(cv2.cvtColor(fr(i),cv2.COLOR_BGR2RGB).tobytes())
        q.stdin.close();assert q.wait()==0;os.rename(out+".tmp.mp4",out);return
    import cv2,numpy as np
    if a.cmd=="still":
        N_=50 if tot<2000 else 120;X=[int(x) for x in np.linspace(3,tot-2,N_)];o=[cv2.resize(fr(i),(180,320),interpolation=cv2.INTER_AREA) for i in X];cv2.imwrite(d+"/sheet.jpg",np.vstack([np.hstack(o[k:k+10]) for k in range(0,N_,10)]));print("wrote",d+"/sheet.jpg");return
    if a.cmd=="samples": import samples;samples.make(v,a.file or "openings",d);return
    if a.cmd=="cover": import cover;cover.make(v,d);return
    t=time.time();n=max(1,min(4,os.cpu_count() or 2));e=[round(tot*k/n) for k in range(n+1)];fs=[f"{d}/part{k}.mp4" for k in range(n)];ps=[subprocess.Popen([sys.executable,os.path.abspath(__file__),"_part","--dir",d,"--sc",str(sc),"--range",f"{e[k]},{e[k+1]},{fs[k]}"],stdout=subprocess.DEVNULL) for k in range(n)];import sound;au=sound.track(v,op,J,tot/30,d+"/sound.wav")
    if any(q.wait() for q in ps): sys.exit("a render part failed; run again without closing the session")
    open(d+"/list.txt","w").write("".join(f"file '{f}'\n" for f in fs));out=f"{d}/{a.cmd}.mp4";subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",d+"/list.txt",*(["-i",au,"-map","0:v","-map","1:a","-c:a","aac","-b:a","320k"] if au else []),"-c:v","copy","-movflags","+faststart",out],check=True);[os.remove(f) for f in fs]
    print(f"wrote {out} ({tot/30:.1f} s, {os.path.getsize(out)/1e6:.0f} MB, took {time.time()-t:.0f} s)")
    if v.wmsg: print(v.wmsg)
if __name__=="__main__": main()
