"""Low Orbit: the beat grid is three orbits of 16 beads, a moon is the playhead, the planet is liquid chrome.
blender -b -P orbit.py -- data.json outprefix WxH samples t0 f0 f1 [step]  (frames count from t0)"""
import bpy,sys,json,math,random,bisect,os
from mathutils import Vector,Matrix
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
A=sys.argv[sys.argv.index('--')+1:]; J=json.load(open(A[0])); OUT=A[1]; W,H=map(int,A[2].split('x')); SPP=int(A[3]); T0=float(A[4]); F0,F1=int(A[5]),int(A[6]); ST=int(A[7]) if len(A)>7 else 1
BAR=J['bar']; FPS=J['fps']; pi=math.pi
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; S.render.engine='CYCLES'; c=S.cycles; c.samples=SPP; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.use_adaptive_sampling=True; c.adaptive_threshold=.04; c.max_bounces=6; c.glossy_bounces=5; c.caustics_refractive=c.caustics_reflective=False; c.sample_clamp_indirect=5; c.seed=1
S.render.resolution_x,S.render.resolution_y=W,H; S.view_settings.view_transform='Khronos PBR Neutral'; S.render.image_settings.file_format='PNG'; S.render.use_persistent_data=True
def hexc(h): v=[int(h[i:i+2],16)/255 for i in(1,3,5)]; return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in v)+(1,)
def lerp(a,b,t): return tuple(p+(q-p)*t for p,q in zip(a,b))
def mat(col,metal=0,rough=.2,coat=0,emit=0,ecol=None):
    m=bpy.data.materials.new('m'); m.use_nodes=True; I=m.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value=hexc(col); I['Metallic'].default_value=metal; I['Roughness'].default_value=rough; I['Coat Weight'].default_value=coat; I['Emission Color'].default_value=hexc(ecol or col); I['Emission Strength'].default_value=emit; return m
def I(m,n): return m.node_tree.nodes['Principled BSDF'].inputs[n]
def ramp(r,st):
    e=r.color_ramp.elements
    while len(e)>1: e.remove(e[0])
    e[0].position=st[0][0]; e[0].color=hexc(st[0][1])
    for p,q in st[1:]: x=e.new(p); x.color=hexc(q)
col=S.collection.objects
def sm(o):
    for p in o.data.polygons: p.use_smooth=True
    return o
# world: banded purple / peach so the chrome has something to say
w=bpy.data.worlds.new('W'); S.world=w; w.use_nodes=True; nt=w.node_tree; bgn=nt.nodes['Background']; tc=nt.nodes.new('ShaderNodeTexCoord'); wm=nt.nodes.new('ShaderNodeMapping'); nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=.75; nz.inputs['Detail'].default_value=1.5; nz.inputs['Distortion'].default_value=.4; r=nt.nodes.new('ShaderNodeValToRGB'); ramp(r,[(0,'#050212'),(.4,'#1c0c55'),(.5,'#b79bff'),(.55,'#0a0424'),(.66,'#ffd2b0'),(.72,'#0a0424'),(1,'#000000')])
nt.links.new(tc.outputs['Generated'],wm.inputs[0]); nt.links.new(wm.outputs[0],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],r.inputs[0]); nt.links.new(r.outputs[0],bgn.inputs[0])
# backdrop follows the camera
bpy.ops.mesh.primitive_plane_add(size=60); bd=bpy.context.active_object; m=bpy.data.materials.new('bd'); m.use_nodes=True; n=m.node_tree.nodes; K=m.node_tree.links; n.clear(); out=n.new('ShaderNodeOutputMaterial'); em=n.new('ShaderNodeEmission'); t_=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.055,.055,.055); K.new(t_.outputs['Object'],mp.inputs[0]); n1=n.new('ShaderNodeTexNoise'); n1.noise_dimensions='4D'; n1.inputs['Scale'].default_value=1.5; n1.inputs['Detail'].default_value=.6; n1.inputs['Distortion'].default_value=.9; K.new(mp.outputs[0],n1.inputs['Vector']); rr=n.new('ShaderNodeValToRGB'); ramp(rr,[(0,'#020106'),(.44,'#060316'),(.54,'#1d0b5c'),(.60,'#5a35c9'),(.635,'#ff9a6a'),(.665,'#3c1b96'),(.74,'#080318'),(1,'#020106')]); K.new(n1.outputs['Fac'],rr.inputs[0]); K.new(rr.outputs[0],em.inputs[0]); K.new(em.outputs[0],out.inputs[0]); bd.data.materials.append(m); bd.visible_diffuse=False; bd.visible_glossy=False; bd.visible_shadow=False
# planet
G=bpy.data.objects.new('G',None); col.link(G)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6,radius=1.0); pl=sm(bpy.context.active_object); pl.data.materials.append(mat('#f4f4f6',1,.035)); tx=bpy.data.textures.new('t','CLOUDS'); tx.noise_scale=.95; tx.noise_depth=1; te=bpy.data.objects.new('TE',None); col.link(te); dm=pl.modifiers.new('d','DISPLACE'); dm.texture=tx; dm.texture_coords='OBJECT'; dm.texture_coords_object=te; dm.mid_level=.5; ss=pl.modifiers.new('s','SUBSURF'); ss.levels=ss.render_levels=1
# orbits
RAD=[1.72,2.28,2.8]; SZ=[.150,.135,.082]; COL=['#ff5a1f','#ffd9b8','#9d7bff']; LN=['kick','snare','hats']; rings=[];beads=[]
um=bpy.data.meshes.new('u'); 
bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,radius=1); u0=sm(bpy.context.active_object); um=u0.data; bpy.data.objects.remove(u0)
def ball(mm,par=G): d=um.copy(); d.materials.append(mm); o=bpy.data.objects.new('b',d); col.link(o); o.parent=par; return o
for k in range(3):
    bpy.ops.mesh.primitive_torus_add(major_radius=1,minor_radius=.0105/RAD[k]*1.15,major_segments=220,minor_segments=14); o=sm(bpy.context.active_object); o.data.materials.append(mat('#efe9ff',1,.12)); o.parent=G; rings.append(o); beads.append([])
    for s in range(16): mm=mat(COL[k],0,.22,1); b=ball(mm); beads[k].append((b,mm))
import body
jk=mat('#0c0b10',0,.36,.35); nt2=jk.node_tree; tn=nt2.nodes.new('ShaderNodeTexNoise'); tn.inputs['Scale'].default_value=26; tn.inputs['Detail'].default_value=5; bp=nt2.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.18; bp.inputs['Distance'].default_value=.03; nt2.links.new(tn.outputs['Fac'],bp.inputs['Height']); nt2.links.new(bp.outputs[0],nt2.nodes['Principled BSDF'].inputs['Normal'])
BD=bpy.data.objects.new('BD',None); col.link(BD)
for o in body.build(jk,mat('#d8d8de',1,.2),mat('#050507',0,.7)): o.parent=BD
moon=ball(mat('#ff6a24',0,.25,1,1.5)); mm_tr=[ball(mat('#ff7a3c',0,.4,0,1.2)) for _ in range(14)]
bpy.ops.mesh.primitive_cylinder_add(radius=.0085,depth=1,rotation=(0,pi/2,0)); nd=bpy.context.active_object; bpy.ops.object.transform_apply(rotation=True); nd.data.materials.append(mat('#ffb08a',0,.4,0,3.0)); nd.parent=G
shock=[]
for _ in range(2): bpy.ops.mesh.primitive_torus_add(major_radius=1,minor_radius=.0028,major_segments=220,minor_segments=10); o=bpy.context.active_object; o.data.materials.append(mat('#ffffff',0,.5,0,2)); o.parent=G; shock.append(o)
random.seed(4); dust=mat('#cfc2ff',0,.5,0,.9)
for _ in range(170):
    o=bpy.data.objects.new('d',um); d=Vector((random.uniform(-9,9),random.uniform(-5,9),random.uniform(-5,5)))
    if math.hypot(d.x,d.y,d.z)<3.4: continue
    o=ball(dust,None); o.location=d; o.scale=(random.uniform(.008,.024),)*3
def area(l,s,p,cc):
    d=bpy.data.lights.new('A','AREA'); d.energy=p; d.size=s; d.color=hexc(cc)[:3]; o=bpy.data.objects.new('A',d); col.link(o); o.location=l; o.rotation_euler=(-Vector(l)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return o
area((-3.6,-6,3.5),1.6,240,'#e4dcff'); area((5.5,3.2,-.6),2.2,1500,'#ff6a1f'); area((-5.5,3.4,0),2.2,900,'#6a3cff'); area((0,4,6),3,320,'#8f6bff'); area((3.2,-5,-3.2),1.2,90,'#ff9a5a')
cd=bpy.data.cameras.new('C'); cam=bpy.data.objects.new('C',cd); col.link(cam); S.camera=cam; cd.lens=46; cd.sensor_fit='HORIZONTAL' if W>=H else 'VERTICAL'
TT_=[]; tmat=mat('#fff3df',.15,.24,.5); tmat.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=hexc('#ff7a3c'); TP=bpy.data.objects.new('TP',None); col.link(TP)
def build_title(size):
    w0,w1=J['title']
    for k_,W_ in enumerate((w0,w1)):
        for i_,g in enumerate(W_['g']):
            c_=bpy.data.curves.new('T','CURVE'); c_.dimensions='2D'; c_.fill_mode='BOTH'; c_.extrude=.17; c_.bevel_depth=.028; c_.bevel_resolution=3; c_.offset=-.028
            for P_ in g['o']:
                q=c_.splines.new('POLY'); q.points.add(len(P_)-1); q.use_cyclic_u=True
                for i,(a_,b_) in enumerate(P_): q.points[i].co=(a_,b_-.5,0,1)
            o=bpy.data.objects.new('T',c_); col.link(o); c_.materials.append(tmat); o.rotation_euler=(pi/2,0,0); o.scale=(size,)*3; o.parent=TP; gap=1.14
            x=(-gap-W_['w']*size/2+g['x']*size) if k_==0 else (gap+W_['w']*size/2+g['x']*size); TT_.append((o,x,i_+(0 if k_==0 else len(w0['g']))))
build_title(.94 if W>=H else .72)
if W<H:
    k=0; NEW=[]; sz_=min(1.5,4.75/max(x['w'] for x in J['title']))
    for wi,W_ in enumerate(J['title']):
        for g in W_['g']: o,_,i=TT_[k]; o.scale=(sz_,)*3; o['dz']=1.75+sz_*(.5 if wi else 1.78); NEW.append((o,g['x']*sz_,i)); k+=1
    TT_=NEW
tl=bpy.data.lights.new('TL','AREA'); tl.size=8; tl.size_y=1.2; tl.shape='RECTANGLE'; tl.energy=0; tlo=bpy.data.objects.new('TL',tl); col.link(tlo); tlo.parent=TP; tlo.location=(0,-4.2,4.2); tlo.rotation_euler=(math.radians(44),0,0); tlo.visible_camera=False
EV={k:J['lanes'][k] for k in LN}; TT={k:[e[0] for e in EV[k]] for k in LN}; ARM={k:{} for k in LN}
for k in LN:
    for t,s,b,v,_ in EV[k]: ARM[k].setdefault(b,set()).add(s)
ss_=lambda x:(lambda y:y*y*(3-2*y))(max(0,min(1,x)))
ease=lambda x:1-(1-max(0,min(1,x)))**3
def back(x): x=max(0,min(1,x)); return 1+2.2*(x-1)**3+1.2*(x-1)**2
def openness(t):   # orbits fold into the planet when the drums leave, burst out on the hook
    v=.0
    for a,b,n in J['sec']:
        if a<=t<b or (b==J['sec'][-1][1] and t>=a):
            if n=='Hook': v=.36+.64*back((t-a)/.55)
            elif n=='Intro': v=.36+.5*ease((t-a)/6)
            else: p=ease((t-a)/1.4); pull=ease((t-(b-1.0))/1.0) if n in('Build','Break') else 0; v=1-.5*p-.14*pull if a>0 and n!='Outro' else 1-.6*p
            if n=='Build': v=.86-.36*ease((t-a)/1.4)-.14*pull
    return v
def hook(t):
    for a,b,n in J['sec']:
        if n=='Hook' and a<=t<b+.8: return min(ease((t-a)/.12),1-ease((t-b)/.8)), t-a
    return 0,99
SHOTS={'Intro':['side','wide'],'Build':['macro','side'],'Hook':['wide','low','macro','top','side','wide','low','macro'],'Break':['macro','side'],'Outro':['wide','wide']}
def shot(t):   # a cut every 4 bars
    for a,b,n in J['sec']:
        if a<=t<b or b==J['sec'][-1][1]: L=SHOTS[n]; x=(t-a+1e-4)/(4*BAR); return L[int(x)%len(L)],x%1
def last(k,t): i=bisect.bisect_right(TT[k],t+1e-3)-1; return t-TT[k][i] if i>=0 else 99
def frame(fr):
    t=T0+fr/FPS; op=openness(t); hk,since=hook(t); bar=int((t+1e-3)//BAR); ph=(t/BAR)%1; kt=last('kick',t) if hk>0 or t<14.3 else 99; st_=last('snare',t); ke=math.exp(-kt/.13); se=math.exp(-st_/.16); sub=J['sub'][min(len(J['sub'])-1,int(t*24))]
    te.location=(t*.21,t*.13,t*.17); dm.strength=.10+.16*sub+.10*ke*hk; q=.96+.05*ke*(.4+.6*hk); pl.scale=(q,)*3
    nod=ke*hk; br=math.sin(t*2*pi/(2*BAR)); G.location=(.03*math.sin(t*.9),-.05*nod,-.075*nod+.012*br); BD.location=(0,0,-.03*nod+.02*br); BD.scale=(1+.006*br,1+.012*br,1); BD.rotation_euler=(math.radians(-.8*nod),0,math.radians(1.6*math.sin(t*.5)))
    G.rotation_euler=(math.radians(5*math.sin(t*.33)),math.radians(-9+5*math.sin(t*.27+1)),0)
    th=lambda s:-pi/2-2*pi*s/16
    for k in range(3):
        R=RAD[k]*(.46+.54*op) if k else RAD[k]*(.62+.38*op); rings[k].scale=(R,R,R); cur=ARM[LN[k]].get(bar,set()) if hk>.05 or k==0 and t<14.2 else set(); prv=ARM[LN[k]].get(bar-1,set()); mixb=min(1,(ph*BAR)/.10); hits={}
        i=bisect.bisect_right(TT[LN[k]],t+1e-3)-1
        while i>=0 and t-TT[LN[k]][i]<1.2: e=EV[LN[k]][i]; hits[e[1]]=max(hits.get(e[1],0),math.exp(-(t-e[0])/.17)*(.55+.45*e[3])); i-=1
        for s,(b,mm) in enumerate(beads[k]):
            on=(s in cur)*mixb+(s in prv and hk>.05)*(1-mixb); h=hits.get(s,0); a=th(s); b.location=(R*math.cos(a),R*math.sin(a),0); z=SZ[k]*(.36+.64*on)*(1+.75*h)*(.7+.3*op); b.scale=(z,)*3; I(mm,'Base Color').default_value=lerp(hexc('#2a2148'),hexc(COL[k]),on); I(mm,'Metallic').default_value=.9*(1-on); I(mm,'Emission Strength').default_value=.10*on+1.25*h
    a=th(ph*16); Ro=3.12*(.46+.54*op); Ri=1.18; moon.location=(Ro*math.cos(a),Ro*math.sin(a),0); moon.scale=(.13+.03*ke,)*3; nd.location=((Ro+Ri)/2*math.cos(a),(Ro+Ri)/2*math.sin(a),0); nd.rotation_euler=(0,0,a); nd.scale=(Ro-Ri,1,1)
    for q_,o in enumerate(mm_tr): aa=a+.055*(q_+1.6); o.location=(Ro*math.cos(aa),Ro*math.sin(aa),0); o.scale=(.052*(1-q_/14)**1.3+.002,)*3
    for q_,o in enumerate(shock):
        dt=st_ if q_==0 else since; D=.75 if q_==0 else 1.1; x=dt/D; vis=0<=x<1 and hk>0; o.hide_render=not vis
        if vis: rr_=1.1+(3.4 if q_==0 else 7)*ease(x); o.scale=(rr_,rr_,rr_*.9); I(o.data.materials[0],'Emission Strength').default_value=1.6*(1-x)**2.5
    sh_,u=shot(t); wob=.010*se*hk; push=.018*ke*hk; tall=W<H
    if sh_=='wide': az=math.radians(-20+u*15); el=math.radians(13+u*4); D=12.4-1.5*u; look=Vector((0,0,-.95+(2.2 if tall else 0))); p=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))*D*(1.52 if tall else 1)+Vector((0,0,-.9)); ln=46; fs=.9; foc=D-.9
    elif sh_=='low': p=Vector((-2.7+1.3*u,-6.2+.5*u,-2.75+.35*u))*(1.15 if tall else 1); look=Vector((.15,0,-.42)); ln=34; fs=.45; foc=p.length-1.0
    elif sh_=='top': D=12.4-1.2*u; p=Vector((.4,-5.2+1.2*u,D*(1.5 if tall else 1))); look=Vector((0,-.1,-.2)); ln=46; fs=1.2; foc=p.length-.6
    elif sh_=='side': az=math.radians(52-16*u); D=7.6; p=Vector((math.sin(az)*D,-math.cos(az)*D,2.1)); look=Vector((-.2,0,-.75)); ln=42; fs=.5; foc=D-.9
    else: p=Vector((2.35-1.0*u,-3.7-.2*u,.75-.35*u))*(1.35 if tall else 1); look=Vector((.12,0,-.02)); ln=38; fs=.34; foc=p.length-1.15
    cam.location=p*(1-push)+Vector((wob*math.sin(t*90),0,wob*math.cos(t*77))); f=(look-cam.location).normalized(); cam.rotation_euler=f.to_track_quat('-Z','Y').to_euler(); cam.rotation_euler.rotate_axis('Z',math.radians((16*u-8) if sh_=='top' else 2.5*math.sin(t*.21)-(0 if sh_=='low' else 0))); cd.lens=ln; cd.dof.use_dof=True; cd.dof.focus_distance=foc; cd.dof.aperture_fstop=fs
    sec_=next((n_ for a_,b_,n_ in J['sec'] if a_<=t<b_),'Outro'); cd.shift_x=(.21 if W>=H else 0) if sec_=='Outro' else 0
    tv=hk>0 and sec_=='Hook' and since<2.05*BAR; tl.energy=900 if tv else 0
    TP.rotation_euler=(0,0,math.atan2(cam.location.x,-cam.location.y)); ta_=TP.rotation_euler.z; TP.location=(-.34*math.cos(ta_),-.34*math.sin(ta_),.05) if W>=H else (0,0,.05)
    for o,x,i in TT_:
        o.hide_render=not tv
        if tv: d_=since-.018*i; e=ease(d_/.30); out_=ss_((since-1.78*BAR-.02*i)/(.27*BAR)); o.location=(x*(1+.02*since),2.5+(1-e)*7+out_*16,out_*1.5-(1-e)*.6+o.get('dz',0)); o.rotation_euler=(pi/2+(1-e)*.5,0,0)
    if tv: I(tmat,'Emission Strength').default_value=1.6*math.exp(-since/.28)+.42+.16*ke
    bd.location=look+f*(13 if sh_!='top' else 9); bd.rotation_euler=(-f).to_track_quat('Z','Y').to_euler(); n1.inputs['W'].default_value=t*.045; em.inputs[1].default_value=(.5+.42*hk)+.12*se*hk+1.3*math.exp(-since/.2)*hk; bgn.inputs[1].default_value=1.0+.55*hk+.35*se*hk; wm.inputs['Rotation'].default_value=(t*.05,t*.03,t*.08)
for fr in range(F0,F1+1,ST): frame(fr); S.render.filepath=f'{OUT}{fr:05d}.png'; bpy.ops.render.render(write_still=True); print('FR',fr,flush=True)
