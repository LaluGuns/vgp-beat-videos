"""Edit of one beat video, picture only, 1080p: logo, blocks in song order, house lettering, calls to action, bloom, grain.
python final.py <art dir> <slug> <clips dir> <logo.mp4> <out.mp4> wide|tall [workers]
Audio is added later on the laptop (mux.py)."""
import sys,os,json,subprocess,math,numpy as np
from multiprocessing import Process
from PIL import Image,ImageDraw,ImageFont,ImageFilter
ART,SLUG,CD,LOGO,OUT,MODE=sys.argv[1:7]; NW=int(sys.argv[7]) if len(sys.argv)>7 else 4
sys.path.insert(0,ART+'/logo'); import vgfont as V
J=json.load(open(f'{ART}/series/data/{SLUG}.json')); PL=json.load(open(f'{ART}/series/data/{SLUG}.plan.json')); MARK=json.load(open(ART+'/logo/mark.json'))['mark']; BAR=J['bar']; BLK=J.get('blk',4); TB=min(2.05*BAR,4.6); LU=BAR/2 if BAR>2.9 else BAR; FPS=24; tall=MODE=='tall'; w,h=(1080,1920) if tall else (1920,1080); u=h/720 if not tall else w/720
CR,BK=(255,248,236),(12,10,14)
hx=lambda s:tuple(int(s[i:i+2],16) for i in(1,3,5))
ACC,BRIGHT={'red-laser':('#ff3a22',0),'tablecloth':('#e3170d',1),'steel-toe':('#fff8ec',1),'late-checkout':('#ffd98a',0),'second-helping':('#c81c0a',1),'taxi-rank':('#ffd21f',1),'fridge-light':('#6affc0',0),'harmattan':('#1638d8',1),'flint-winter':('#d0101c',1),'back-burner':('#7fd0ff',0),'zinc-fence':('#ffc60a',1),'spare-chair':('#c00f18',1),'kitchen-table':('#1437c8',1),'low-orbit':('#ff6a1f',0)}.get(SLUG) or (J['look']['acc'],J['look'].get('bright',0)); ACC=hx(ACC)
FG=BK if BRIGHT else CR; lum=lambda c:.3*c[0]+.59*c[1]+.11*c[2]; on=lambda c:BK if lum(c)>120 else CR
I4=lambda s:ImageFont.truetype(ART+'/fonts/Inter-400.ttf',int(s*u)); m=int((40 if not tall else 44)*u); ease=lambda x:1-(1-max(0.,min(1.,x)))**4
TITLE=J.get('name') or J['words'].replace('|','' if SLUG in('harmattan','tablecloth') else ' '); INFO=f"{(J['bpm'] if abs(J['bpm']*2-round(J['bpm']*2))<1e-6 else round(J['bpm'])):g} BPM  {J['key'].upper()}"
sec=J['sec']; hooks=[s for s in sec if s[2]=='Hook']; end=sec[-1]
if tall: T0=PL['tall'][0]['t0']; D=len(PL['tall'])*BLK*BAR; CTA=[['lease',T0+TB+.5 if D<22 else T0+.34*D,T0+.70*D],['sub',T0+.74*D,T0+D+1]]
else:
    T0=0; D=end[1]; CTA=[['sub',2*LU+1.6,2*LU+6.4],['lease',hooks[0][0]+(BLK+.6)*BAR,hooks[0][0]+(BLK+.6)*BAR+6.4],['end',end[0]+.9,end[1]+9]]
    if len(hooks)>1: CTA.append(['lease',hooks[-1][0]+(BLK+.6)*BAR,hooks[-1][0]+(BLK+.6)*BAR+6.4])
    if len(hooks)>2: CTA.append(['sub',hooks[1][0]+(BLK+.6)*BAR,hooks[1][0]+(BLK+.6)*BAR+5])
IG=os.environ.get('IG')=='1'   # the Instagram story cut: other words, and the top line below Instagram's own bar
N=int(D*FPS); LB=1.7777777777777777   # bar length the logo was rendered for
def source(i):
    """output frame -> (file, frame in file, song time, bare)"""
    t=T0+i/FPS
    if tall: k=min(len(PL['tall'])-1,int((t-T0+1e-6)//(BLK*BAR))); return f'{CD}/t{k:02d}.mp4',round((t-PL['tall'][k]['t0'])*FPS),t,0
    if t<2*LU-1e-6: s=t/LU*LB if t<LU else LB+(t-LU); return LOGO,round(s*FPS),t,1
    o=next((o for o in reversed(PL['order']) if o['t']<=t+1e-6)); return f"{CD}/w{o['clip']:02d}.mp4",round((t-o['t'])*FPS),t,0
vw=lambda t,size:V.outline(t)[1]*size
def slab(L,x,y,W_,H_,col,k=1):
    """slanted block, x y = lower left"""
    s=.16*H_; b=Image.new('L',(int((W_+s+8))*2,int(H_+8)*2),0); ImageDraw.Draw(b).polygon([(8,(H_+4)*2),((W_*k)*2+8,(H_+4)*2),((W_*k+s)*2+8,8),(s*2+8,8)],fill=255); b=b.resize((b.width//2,b.height//2),Image.LANCZOS); L.paste(Image.new('RGBA',b.size,col+(255,)),(int(x-4),int(y-H_-4)),b)
def line(L,t,x,y,size,col,k,font=None,box=None):
    """a line rising out of its own baseline; box = slanted label behind it that wipes in first"""
    if k<=0: return
    tw=vw(t,size) if font is None else font.getlength(t)
    if box: slab(L,x-size*.36,y+size*.34,tw+size*.72,size*1.68,box,min(1,k*1.35))
    hh=int(size*1.34)+6; W_=int(tw+size*.6)+8; b=Image.new('RGBA',(W_,hh),(0,0,0,0)); off=(1-k)*size*1.25
    if font is None: V.draw(b,t,(size*.14,hh-size*.24+off),size,col+(255,))
    else: ImageDraw.Draw(b).text((size*.14,hh-size*.34+off),t,font=font,fill=col+(255,),anchor='ls')
    L.alpha_composite(b,(int(x-size*.14),int(y-hh+size*.24)))
def button(L,t,x,y,size,k,press,done):
    if k<=0: return
    c=(BK if BRIGHT and lum(ACC)>200 else ACC) if not done else (CR if not BRIGHT or lum(ACC)<=200 else CR); W_=vw(t,size)+size*1.5; H_=size*2.05; s=.16*H_; z=k*(1-.07*press); cx,cy=x+W_/2,y-H_/2; P=[(-W_/2-s/2,H_/2),(W_/2-s/2,H_/2),(W_/2+s/2,-H_/2),(-W_/2+s/2,-H_/2)]
    b=Image.new('RGBA',(int(W_+s+40),int(H_+40)),(0,0,0,0)); q=(b.width/2,b.height/2); big=Image.new('L',(b.width*3,b.height*3),0); ImageDraw.Draw(big).polygon([((q[0]+a*z)*3,(q[1]+e*z)*3) for a,e in P],fill=255); b.paste(Image.new('RGBA',b.size,c+(255,)),(0,0),big.resize(b.size,Image.LANCZOS)); V.draw(b,t,(q[0],q[1]+size*.5*z),size*z,on(c)+(255,),'ms'); L.alpha_composite(b,(int(cx-b.width/2),int(cy-b.height/2)))
def mark(L,x,y,wd,col):
    xs=[q[0] for q in MARK]; ys=[q[1] for q in MARK]; k=wd/(max(xs)-min(xs)); b=Image.new('L',(int(wd*4)+8,int((max(ys)-min(ys))*k*4)+8),0); ImageDraw.Draw(b).polygon([((a-min(xs))*k*4+4,(max(ys)-c)*k*4+4) for a,c in MARK],fill=255); b=b.resize((b.width//4,b.height//4),Image.LANCZOS); L.paste(Image.new('RGBA',b.size,col+(255,)),(int(x),int(y)),b)
def shade(cx,cy,rx,ry):
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32); return (np.clip(1-np.sqrt(((xx-cx)/rx)**2+((yy-cy)/ry)**2),0,1)**.8*.72)[...,None]
def section(t): return next((s for s in sec if s[0]<=t<s[1]),sec[-1])
def frame_at(t):
    f,n,_,_=source(min(N-1,max(0,int((t-T0)*FPS)))); b=subprocess.run(['ffmpeg','-v','error','-ss',f'{max(0,n/FPS-.001):.4f}','-i',f,'-frames:v','1','-vf',f'scale={w//4}:{h//4}','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
    return np.frombuffer(b,np.uint8).reshape(h//4,w//4).astype(np.float32) if len(b)==(w//4)*(h//4) else None
def busy(F,x0,y0,x1,y1):   # how much of the picture sits in this box: edges, on a quarter-size frame
    x0,y0,x1,y1=[max(0,int(v/4)) for v in(x0,y0,x1,y1)]; g=0
    for f in F:
        q=f[y0:y1,x0:x1]
        if q.size>4: g+=float(np.abs(np.diff(q,axis=0)).mean()+np.abs(np.diff(q,axis=1)).mean())
    return g
PLACE=[]   # per call to action: (x, y) of its block, put where the 3D picture is emptiest
for k_,a_,b_ in CTA:
    F=[x for x in(frame_at(a_+(b_-a_)*r) for r in(.15,.35,.55,.75,.92)) if x is not None]
    if k_=='lease':
        z_=50*u if not tall else 54*u; bw=max(vw('LEASE THIS BEAT',z_),vw('FROM $29',z_))+40*u; up_=180*u if tall else 170*u
        C_=[(m,int(h*.755)),(m,int(h*(.36 if IG else .30))),(m,int(h*.52))] if tall else [(m,h-m),(w-m-bw,h-m)]
        sc=[busy(F,x,y-up_,x+bw,y+30*u)*(1 if i==0 else .97) for i,(x,y) in enumerate(C_)]
    elif k_=='sub':
        bw=w*.7 if tall else w*.36; up_=150*u if tall else 120*u
        C_=[(None,int(h*.755)),(None,int(h*(.36 if IG else .30)))] if tall else [(w-m,h-m),(m,h-m)]
        sc=[busy(F,((w-bw)/2 if tall else (x-bw if x>w/2 else x)),y-up_,((w+bw)/2 if tall else (x if x>w/2 else x+bw)),y+40*u)*(1 if i==0 else .97) for i,(x,y) in enumerate(C_)]
    else: C_=[None]; sc=[0]
    PLACE.append(C_[int(np.argmin(sc))] if F else C_[0])
def hud(t,SH):
    L=Image.new('RGBA',(w,h),(0,0,0,0)); dk=None; act=next((c for c in CTA if c[1]<=t<c[2]),None); s=section(t); title_on=s[2]=='Hook' and t-s[0]<TB; box=BK if BRIGHT else None; tc=CR if BRIGHT else FG; ab=ACC if BRIGHT else None; at=on(ACC) if BRIGHT else ACC
    top=m if not tall else int((.138 if IG else .085)*h); ka=ease((t-s[0]-TB)/.4) if IG and s[2]=='Hook' else 1; T_=Image.new('RGBA',(w,h),(0,0,0,0)); mark(T_,m,top,62*u,FG); V.draw(T_,INFO,(w-m,top+18*u),16*u,FG+(255,),'rs')   # the story cut: only after the 3D title has left
    if ka>0: T_.putalpha(T_.getchannel('A').point(lambda v:int(v*ka))); L.alpha_composite(T_)
    if act:
        k,a,b=act; q=lambda i:ease((t-a-.09*i)/.42)*(1-ease((t-b+.36-.04*i)/.34) if k!='end' else 1)
        if not BRIGHT: dk=(SH[CTA.index(act)],min(1,(t-a)/.4)*(min(1,(b-t)/.35) if k!='end' else 1))
        if k=='lease':
            x,y=PLACE[CTA.index(act)]; z=50*u if not tall else 54*u; g=14*u if BRIGHT else 0
            line(L,'LEASE THIS BEAT',x+g,y-(112*u if not tall else 124*u)-g*2.4,z,tc,q(0),None,box); line(L,'FROM $29',x+g*.2,y-44*u-g,z,at,q(1),None,ab); line(L,'Link in bio' if (IG or tall) else 'BeatStars link in the description',x+g*.2,y+(g*.2),21*u if not tall else 25*u,tc,q(2),I4(21 if not tall else 25),box)
        elif k=='sub':
            sz=32*u if not tall else 44*u; SB='FOLLOW' if IG else 'SUBSCRIBE'; W_=vw(SB,sz)+sz*1.5; pr=math.exp(-((t-a-1.5)/.09)**2); dn=t-a>1.5; px_,y=PLACE[CTA.index(act)]; x=(w-W_)/2 if tall else (px_-W_-10*u if px_>w/2 else px_); f=I4(21 if not tall else 25); s_='More beats and production tips' if IG else 'More beats on this channel'; button(L,SB,x,y,sz,q(0),pr,dn); fw=f.getlength(s_); line(L,s_,((w-m-fw-(4*u if not BRIGHT else 14*u)) if px_>w/2 else px_) if not tall else (w-fw)/2,y-(82*u if not tall else 112*u),21*u if not tall else 25*u,tc,q(1),f,box)
        else:
            x=w*.56; y=h*.30; z=62*u; line(L,'LEASE',x,y,z,FG,q(1)); line(L,'THIS BEAT',x,y+78*u,z,FG,q(2)); line(L,'FROM $29',x,y+156*u,z,ACC,q(3)); line(L,'WAV and stems available on BeatStars.',x,y+206*u,22*u,FG,q(4),I4(22)); line(L,'Link in the description.',x,y+237*u,22*u,FG,q(5),I4(22)); button(L,'SUBSCRIBE',x+4*u,y+330*u,30*u,q(6),math.exp(-((t-a-2.6)/.09)**2),t-a>2.6)
    if not tall and not title_on and not(act and act[0] in('lease','end')): line(L,TITLE,m+(8*u if BRIGHT else 0),h-m-(6*u if BRIGHT else 0),26*u,tc,1,None,box)
    return np.asarray(L).astype(np.float32),dk
def work(a0,a1,out):
    SH={}
    if not BRIGHT:
        for i_,(k_,a_,b_) in enumerate(CTA):
            px_,py_=PLACE[i_] or (0,0)
            if k_=='lease': SH[i_]=shade((0 if px_<w/2 else w),py_-(0 if not tall else 60*u),w*(.62 if not tall else 1.1),h*(.62 if not tall else .4))
            elif k_=='sub': SH[i_]=shade((w/2 if tall else (w if px_>w/2 else 0)),py_-(0 if not tall else 50*u),w*(.5 if not tall else .9),h*(.5 if not tall else .3))
            else: SH[i_]=shade(w,h*.5,w*.62,h*1.1)
    rng=np.random.default_rng(1); G=[rng.normal(0,1.5,(h,w,1)).astype(np.float32) for _ in range(5)]
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','19','-preset','medium','-maxrate','16M','-bufsize','32M','-threads','1','-g','48','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709:out_range=tv',out],stdin=subprocess.PIPE)
    cur=None;r=None;pos=-1;img=None; k=.28 if BRIGHT else 1
    for i in range(a0,a1):
        f,n,t,bare=source(i)
        if f!=cur or n<pos:
            if r: r.kill(); r.stdout.close()
            cur=f; pos=n-1; r=subprocess.Popen(['ffmpeg','-v','error','-ss',f'{max(0,n/FPS-.001):.4f}','-i',f,'-vf',f'scale={w}:{h}:flags=lanczos','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
        while pos<n:
            b=r.stdout.read(w*h*3)
            if len(b)<w*h*3: pos=n; break   # clip is a frame short: hold
            img=b; pos+=1
        a=np.frombuffer(img,np.uint8).reshape(h,w,3).astype(np.float32); hi=np.clip(a-(190 if not bare else 165),0,None)*1.5; s=Image.fromarray(np.clip(hi,0,255).astype('uint8')).resize((w//4,h//4),Image.BILINEAR); kk=1 if bare else k
        g=sum(np.asarray(s.filter(ImageFilter.GaussianBlur(q*u)).resize((w,h),Image.BILINEAR)).astype(np.float32)*c for q,c in((2.2,.36),(8,.30),(24,.28 if bare else .18)))*kk; a=255-(255-a)*(255-np.clip(g,0,255))/255
        if bare:
            dt=t-LU
            if 0<=dt<.15: a=a+np.array([255,206,158],np.float32)*(.5*math.exp(-dt/.04))
            if 2*LU-t<.2: a=a*max(0,(2*LU-t)/.2)
        else:
            if not tall and t-2*LU<.25: a=a*min(1,(t-2*LU+1/FPS)/.25)
            L,dk=hud(t,SH)
            if dk: a=a*(1-dk[0]*dk[1])
            A=L[...,3:]/255; a=a*(1-A)+L[...,:3]*A
        p.stdin.write(np.clip(a+G[i%5],0,255).astype('uint8').tobytes())
    p.stdin.close(); p.wait()
if __name__=='__main__':
    if os.environ.get('FRAMES'):   # test: write single frames
        for i in map(int,os.environ['FRAMES'].split()): work(i,i+1,f'{OUT}_{i}.mp4'); subprocess.run(['ffmpeg','-v','error','-y','-i',f'{OUT}_{i}.mp4','-frames:v','1',f'{OUT}_{i}.png'])
        sys.exit()
    c=[N*i//NW for i in range(NW+1)]; P=[Process(target=work,args=(c[i],c[i+1],f'{OUT}.p{i}.mp4')) for i in range(NW)]; [p.start() for p in P]; [p.join() for p in P]
    open(OUT+'.txt','w').write(''.join(f"file '{os.path.abspath(OUT)}.p{i}.mp4'\n" for i in range(NW))); subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',OUT+'.txt','-c','copy','-movflags','+faststart',OUT],check=True); print(OUT,N,'frames')
