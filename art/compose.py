"""Editorial type over the Blender renders. python compose.py <srcdir> <outdir> [size]"""
import sys,os,numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageEnhance
W='C:/Windows/Fonts/'; H=os.path.dirname(os.path.abspath(__file__))+'/fonts/'
F=dict(sans=H+'Inter-700.ttf',sansr=H+'Inter-400.ttf',serif=H+'EBGaramond-400.ttf',serifb=H+'EBGaramond-700.ttf',mono=H+'JetBrainsMono-400.ttf',bodoni=W+'BOD_R.TTF',bodonii=W+'BOD_I.TTF',perp=W+'PERTILI.TTF',frank=W+'FRADM.TTF',frankc=W+'FRADMCN.TTF',goth=W+'GOTHICB.TTF',bahn=W+'bahnschrift.ttf',gara=W+'GARAIT.TTF',tw=W+'TCCM____.TTF')
S=1600
def ft(n,s): return ImageFont.truetype(F[n],int(s*S/1600))
def w_(t,f,tr=0): return sum(f.getlength(c) for c in t)+tr*(len(t)-1) if tr else f.getlength(t)
def txt(im,xy,t,f,col,anchor='ls',tr=0,rot=0):
    if rot:
        wd=int(w_(t,f,tr))+40; a,d=f.getmetrics(); l=Image.new('L',(wd,a+d+20),0); g=ImageDraw.Draw(l); x=10
        if tr:
            for c in t: g.text((x,a+10),c,font=f,fill=255,anchor='ls'); x+=f.getlength(c)+tr
        else: g.text((x,a+10),t,font=f,fill=255,anchor='ls')
        l=l.crop(l.getbbox()).rotate(rot,expand=True); im.paste(Image.new('RGB',l.size,col),(int(xy[0]),int(xy[1])),l); return
    g=ImageDraw.Draw(im); x,y=xy
    if tr:
        tw=w_(t,f,tr); x-= tw if anchor[0]=='r' else tw/2 if anchor[0]=='m' else 0
        for c in t: g.text((x,y),c,font=f,fill=col,anchor='l'+anchor[1]); x+=f.getlength(c)+tr
    else: g.text((x,y),t,font=f,fill=col,anchor=anchor)
def fit(t,n,width,mx=400,tr=0):
    s=mx
    while s>20 and w_(t,ft(n,s),tr*s/100*S/1600)>width*S/1600: s-=2
    return s
def rule(im,x0,y0,x1,y1,col,w=2): ImageDraw.Draw(im).line([(x0,y0),(x1,y1)],fill=col,width=max(1,int(w*S/1600)))
def grade(im,sat=1.06,con=1.04,grain=5.5,seed=1):
    im=ImageEnhance.Color(im).enhance(sat); im=ImageEnhance.Contrast(im).enhance(con); a=np.asarray(im).astype(np.float32); r=np.random.default_rng(seed); n=r.normal(0,grain,a.shape[:2]).astype(np.float32); n=gaussian_filter(n,.7*S/1600)*1.9; lum=a.mean(2)/255; a+=(n*(.45+.8*lum*(1-lum)*2))[...,None]; return Image.fromarray(np.clip(a,0,255).astype('uint8'))
k=lambda v:v*S/1600
def swiss(im,t,c):           # big grotesk title top left, spec column
    s=fit(max(t['l'],key=len),'sans',1000,230); y=80+s*.74
    for l in t['l']: txt(im,(k(76),k(y)),l,ft('sans',s),c,tr=-k(s*.045)); y+=s*.92
    f=ft('sansr',27); 
    for i,x in enumerate(('Virzy Guns',t['bpm']+' BPM',t['key'],t['g'])): txt(im,(k(76+i*372),k(1524)),x,f,c)
    rule(im,k(76),k(1478),k(1524),k(1478),c,2)
def swissr(im,t,c):
    s=fit(max(t['l'],key=len),'sans',620,200); y=80+s*.74
    for l in t['l']: f=ft('sans',s); txt(im,(k(1524)-w_(l,f,-k(s*.045)),k(y)),l,f,c,tr=-k(s*.045)); y+=s*.92
    f=ft('sansr',27)
    for i,x in enumerate((t['g'],t['key'],t['bpm']+' BPM','Virzy Guns')): txt(im,(k(1524),k(1524-i*40)),x,f,c,'rs')
def galdark(im,t,c): gallery(im,t,c,'#2b070f','#ffe3c2')
def mag(im,t,c):             # serif masthead across the bottom
    n=' '.join(t['l']); s=fit(n,'serif',1440,330); txt(im,(k(800),k(1490)),n,ft('serif',s),c,'ms'); f=ft('mono',24); txt(im,(k(80),k(104)),'VIRZY GUNS / '+t['g'].upper(),f,c,tr=k(5)); txt(im,(k(1520),k(104)),f"{t['bpm']} BPM / {t['key'].upper()}",f,c,'rs',tr=k(5))
def gallery(im,t,c,paper='#f3efe6',ink='#141414'):
    o=Image.new('RGB',im.size,paper); m=k(96); w=int(im.width-2*m); h=int(k(1210)); cr=im.resize((w,w),Image.LANCZOS).crop((0,int((w-h)/2),w,int((w-h)/2)+h)); o.paste(cr,(int(m),int(m))); n=' '.join(t['l']); txt(o,(m,k(1438)),n,ft('serif',fit(n,'serif',900,134)),ink); f=ft('sansr',26); 
    for i,x in enumerate((t['g'],f"{t['bpm']} BPM, {t['key']}",'Virzy Guns')): txt(o,(im.width-m,k(1392+i*38)),x,f,ink,'rs')
    im.paste(o)
def spine(im,t,c):           # title up the left edge
    n=' '.join(t['l']).upper(); s=fit(n,'frankc',1380,250); f=ft('frankc',s); wd=w_(n,f); txt(im,(k(64),k(1600-76)-wd+k(6)),n,f,c,rot=90); g=ft('mono',24); txt(im,(k(1524),k(104)),'VIRZY GUNS',g,c,'rs',tr=k(5)); txt(im,(k(1524),k(1524)),f"{t['bpm']} / {t['key'].upper()}",g,c,'rs',tr=k(5))
def deco(im,t,c):            # didone, centred, two sizes
    n=t['l']; y=250
    if len(n)>1: txt(im,(k(800),k(206)),n[0],ft('bodonii',fit(n[0],'bodonii',520,150)),c,'ms'); s=fit(n[1],'bodoni',1180,290); txt(im,(k(800),k(206+s*.82)),n[1],ft('bodoni',s),c,'ms')
    else: s=fit(n[0],'bodoni',1240,300); txt(im,(k(800),k(120+s*.7)),n[0],ft('bodoni',s),c,'ms')
    f=ft('sansr',25); txt(im,(k(800),k(1524)),f"Virzy Guns     {t['bpm']} BPM     {t['key']}     {t['g']}",f,c,'ms')
def corner(im,t,c):          # quiet: four corners
    n=t['l']; s=104
    for i,l in enumerate(n): txt(im,(k(76),k(150+i*104)),l,ft('goth',s),c,tr=-k(3))
    f=ft('goth',29); txt(im,(k(1524),k(104)),'Virzy Guns',f,c,'rs'); txt(im,(k(76),k(1524)),t['g'],f,c); txt(im,(k(1524),k(1524)),f"{t['bpm']} BPM  {t['key']}",f,c,'rs')
C={
'red_laser':(['Red','Laser'],'126','D minor','Rage',swissr,'#ffffff'),
'low_orbit':(['Low Orbit'],'135','G minor','Trap',mag,'#f4ecff'),
'tablecloth':(['Tablecloth'],'128','A# minor','Chill rap',deco,'#c4101c'),
'steel_toe':(['Steel','Toe'],'162','F# minor','Hard trap',swiss,'#0d0d0d'),
'late_checkout':(['Late','Checkout'],'110','G# minor','R&B',galdark,'#ffe3c2'),
'second_helping':(['Second Helping'],'140','C minor','Chill rap',gallery,'#000000'),
'taxi_rank':(['Taxi Rank'],'113','G# minor','Amapiano',gallery,'#000000'),
'fridge_light':(['Fridge','Light'],'138','C# minor','Chill rap',corner,'#c9ffe6'),
'harmattan':(['Harmattan'],'91','D# minor','Afrobeats',mag,'#14206e'),
'flint_winter':(['Flint','Winter'],'146','G# minor','Sad guitar',corner,'#c20d18'),
'back_burner':(['Back','Burner'],'136','G# minor','Chill rap',corner,'#dfe7ff'),
'zinc_fence':(['Zinc Fence'],'102','F minor','Dancehall',spine,'#ffd02a'),
'spare_chair':(['Spare Chair'],'140','G minor','Chill rap',gallery,'#000000'),
'kitchen_table':(['Kitchen','Table'],'134','D# minor','Chill rap',corner,'#0c3b2b'),
'basement_lights':(['Basement Lights'],'150','D# minor','Deep house',mag,'#ffffff'),
'cold_harbour':(['Cold Harbour'],'144','C minor','UK drill',spine,'#f7efe4'),
}
if __name__=='__main__':
    src,out=sys.argv[1],sys.argv[2]; S=int(sys.argv[3]) if len(sys.argv)>3 else 1600; os.makedirs(out,exist_ok=True); T=430; sh=Image.new('RGB',(T*4,T*4),(28,28,28)); i=0
    for n,(l,b,ky,g,fn,c) in C.items():
        p=f'{src}/{n}.png'
        if not os.path.exists(p): i+=1; continue
        im=grade(Image.open(p).convert('RGB').resize((S,S),Image.LANCZOS),seed=i); fn(im,dict(l=l,bpm=b,key=ky,g=g),c); im.save(f"{out}/{n.replace('_','-')}.jpg",quality=94,subsampling=0); sh.paste(im.resize((T-8,T-8),Image.LANCZOS),(i%4*T,i//4*T)); i+=1
    sh.save(out+'/_sheet.jpg',quality=90)
