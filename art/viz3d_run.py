"""Cloud half of viz3d: python viz3d_run.py <base (png+json)> <loop.mp4> <audio clip> <out.mp4>"""
import sys,os,re,json,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
base,loop,prev,out=sys.argv[1:5]; J=json.load(open(base+'.json')); kick,snare=np.array(J['kick']),np.array(J['snare']); sec,bar,bars,rgb,m,BY,T0,LEN,W,H,FPS,tall=[J[k] for k in ('sec','bar','bars','rgb','m','BY','T0','LEN','W','H','FPS','tall')]; rgb=tuple(rgb)
ly=Image.open(base+'.png').convert('RGBA'); FN=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fonts','Inter-400.ttf')
# loop frames in memory, at 4 % more than the output so the push never shows an edge
w2,h2=int(W*1.04)//2*2,int(H*1.04)//2*2
raw=subprocess.run(['ffmpeg','-v','error','-i',loop,'-vf',f'scale={w2}:{h2}:flags=lanczos','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE,check=True).stdout; F=np.frombuffer(raw,np.uint8).reshape(-1,h2,w2,3); N=len(F)
L=np.asarray(ly).astype(np.float32); LA=L[...,3:]/255; LC=L[...,:3]*LA
font=ImageFont.truetype(FN,27 if not tall else 34); rng=np.random.default_rng(3); G=[(rng.normal(0,3.2,(H,W,1))).astype(np.float32) for _ in range(6)]
hot=lambda t:next((bool(re.search(r'hook|drop|chorus|final',l,re.I)) for x,y,l in sec if x<=t<y),False)
def env(t,arr,d):
    i=np.searchsorted(arr,t,'right')-1; return float(np.exp(-(t-arr[i])/d)) if i>=0 else 0.
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-t',str(LEN),'-i',prev,'-map','0:v','-map','1:a','-c:v','libx264','-preset','medium','-crf','16','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','320k','-movflags','+faststart','-shortest',out],stdin=subprocess.PIPE)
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
