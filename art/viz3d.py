"""Beat video from a Blender loop: the object turns once every N bars, the kick pushes the frame, the type sits still.
python viz3d.py <pack dir> <loop.mp4> <preview.mp3> <scene in compose.C> <out.mp4> [wide|tall] [start] [seconds]"""
import sys,os,re,subprocess,numpy as np,librosa,soundfile as sf
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','_tools','art3d')); import compose as C
pack,loop,prev,scene,out=sys.argv[1:6]; tall=len(sys.argv)>6 and sys.argv[6]=='tall'; T0=float(sys.argv[7]) if len(sys.argv)>7 else 0; LEN=float(sys.argv[8]) if len(sys.argv)>8 else 0
W,H=(1080,1920) if tall else (1920,1080); FPS=24 if not os.environ.get('FPS') else int(os.environ['FPS'])
info=open(os.path.join(pack,'Info.txt'),encoding='utf-8').read(); bpm=float(re.search(r'BPM:\s*([\d.]+)',info).group(1)); bpb=3 if re.search(r'\b3/4\b',info[:900]) else 4; bar=60/bpm*bpb
ts=lambda s:int(s.split(':')[0])*60+float(s.split(':')[1])
sec=[]
for a,b,l in re.findall(r'^\s*(\d+:\d+\.\d+)\s*-\s*(\d+:\d+\.\d+)\s+(.+?)\s+\d+\s+bars\b',info,re.M): sec.append((ts(a),ts(b),re.sub(r'\s*\d+$','',re.split(r':|\s\(',l)[0].strip()).capitalize()))
dur=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',prev])); LEN=min(LEN or dur,dur-T0)
def on(word,avoid=None):
    d=os.path.join(pack,'Stems'); f=next((x for x in sorted(os.listdir(d)) if word in x.lower() and x.lower().endswith('.wav') and not(avoid and avoid in x.lower())),None)
    if not f: return np.array([])
    y,sr=sf.read(os.path.join(d,f),always_2d=True); y=y.mean(1).astype('float32'); env=librosa.onset.onset_strength(y=y,sr=sr,hop_length=256); t=librosa.onset.onset_detect(onset_envelope=env,sr=sr,hop_length=256,units='time'); r=librosa.feature.rms(y=y,hop_length=256)[0]; pk=r.max(); return np.array([x for x in t if r[int(x*sr/256):int(x*sr/256)+8].max()>pk*.05])
kick,snare=on('kick'),on('snare','ghost')
if not len(snare): snare=on('clap')
lines,_,_,genre,_,col=C.C[scene]; key=re.search(r'Key:\s*([A-G][#b]?\s*\w+)',info).group(1)
col={'tablecloth':'#c4101c'}.get(scene,col)
# loop frames in memory, at 4 % more than the output so the push never shows an edge
w2,h2=int(W*1.04)//2*2,int(H*1.04)//2*2
raw=subprocess.run(['ffmpeg','-v','error','-i',loop,'-vf',f'scale={w2}:{h2}:flags=lanczos','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE,check=True).stdout; F=np.frombuffer(raw,np.uint8).reshape(-1,h2,w2,3); N=len(F)
bars=4 if bar<2.4 else 2
# ---- still type layer
ly=Image.new('RGBA',(W,H),(0,0,0,0)); g=ImageDraw.Draw(ly); rgb=tuple(int(col[i:i+2],16) for i in(1,3,5)); a=rgb+(255,); m=64 if not tall else 72
fam={'mag':'serif','gallery':'serif','galdark':'serif','deco':'bodoni','swiss':'sans','swissr':'sans','spine':'frankc','corner':'goth'}[C.C[scene][4].__name__]; tr=-.04 if fam=='sans' else -.01
def T(xy,t,n,s,an='ls',k=0,c=a):
    f=ImageFont.truetype(C.F[n],s); x,y=xy; wd=sum(f.getlength(q) for q in t)+k*(len(t)-1)
    if an[0]=='r': x-=wd
    for q in t: g.text((x,y),q,font=f,fill=c,anchor='ls'); x+=f.getlength(q)+k
    return wd
name=' '.join(lines)
if tall:
    s=300
    while max(ImageFont.truetype(C.F[fam],s).getlength(l)*(1+tr) for l in name.split())>W-2*m: s-=4
    s=min(s,250); y=330
    for l in name.split(): T((m,y),l,fam,s,k=s*tr); y+=int(s*.88)
    T((m,H-400),f'{bpm:g} BPM',fam if fam!='bodoni' else 'sansr',40); T((m,H-350),key,fam if fam!='bodoni' else 'sansr',40); BY=H-300
else:
    s=230
    while ImageFont.truetype(C.F[fam],s).getlength(name)*(1+tr)>W*.62: s-=4
    T((m-s*.04,H-136),name,fam,s,k=s*tr); T((m,m+22),'Virzy Guns','sansr',27); T((W-m,m+22),f'{genre}     {bpm:g} BPM     {key}','sansr',27,'rs'); BY=H-64
L=np.asarray(ly).astype(np.float32); LA=L[...,3:]/255; LC=L[...,:3]*LA
font=ImageFont.truetype(C.F['sansr'],27 if not tall else 34); rng=np.random.default_rng(3); G=[(rng.normal(0,3.2,(H,W,1))).astype(np.float32) for _ in range(6)]
hot=lambda t:next((bool(re.search(r'hook|drop|chorus|final',l,re.I)) for x,y,l in sec if x<=t<y),False)
def env(t,arr,d):
    i=np.searchsorted(arr,t,'right')-1; return float(np.exp(-(t-arr[i])/d)) if i>=0 else 0.
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-ss',str(T0),'-t',str(LEN),'-i',prev,'-map','0:v','-map','1:a','-c:v','libx264','-preset','medium','-crf','16','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','320k','-movflags','+faststart','-shortest',out],stdin=subprocess.PIPE)
lv=0.
for n in range(int(LEN*FPS)):
    t=T0+n/FPS; ph=(t/(bars*bar))%1*N; i=int(ph); fr=ph-i; A=F[i%N]; B=F[(i+1)%N]
    z=1.04-.022*env(t,kick,.11)            # crop size: the kick pushes in
    cw,ch=min(w2,int(W*z)),min(h2,int(H*z)); x=(w2-cw)//2; y=(h2-ch)//2
    im=A[y:y+ch,x:x+cw]
    if .25<fr<.75 and N/(bars*bar)<FPS*1.02: im=((A[y:y+ch,x:x+cw].astype(np.uint16)+B[y:y+ch,x:x+cw])>>1).astype(np.uint8)
    im=np.asarray(Image.fromarray(im).resize((W,H),Image.BILINEAR)).astype(np.float32)
    lv+=((1. if hot(t) else .80)-lv)*.12; im=im*(lv+.07*env(t,snare,.12))+G[n%6]
    im=im*(1-LA)+LC
    o=Image.fromarray(np.clip(im,0,255).astype(np.uint8)); d=ImageDraw.Draw(o); x0,x1=m,W-m; mid=tuple(int(v*.45+q*.55) for v,q in zip(rgb,(im[BY,m:W-m].mean(0))))
    if sec:
        E=sec[-1][1]; pos=lambda q:x0+(x1-x0)*min(1,q/E)
        for s0,s1,l in sec:
            q0,q1=pos(s0)+3,pos(s1)-3; d.rectangle((q0,BY,q1,BY+3),fill=mid)
            if t>s0: d.rectangle((q0,BY,min(q1,max(q0,pos(t))),BY+3),fill=rgb)
        l=next((l for s0,s1,l in sec if s0<=t<s1),None)
        if l and not tall: d.text((x1,BY-26),l,font=font,fill=rgb,anchor='rs')
        elif l: d.text((x1,BY-50),l,font=font,fill=rgb,anchor='rs')
    p.stdin.write(o.tobytes())
p.stdin.close(); p.wait(); print(out,round(LEN,1),'s',N,'loop frames',len(kick),'kicks',len(sec),'sections')
