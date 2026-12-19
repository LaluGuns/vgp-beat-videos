"""Object head series: one figure in a puffer jacket, the head is the object from the beat's cover, the beat grid is built around it.
blender -b -P series.py -- data/<slug>.json outprefix WxH samples t0 f0 f1 [step]      (frames count from t0)
blender -b -P series.py -- data/<slug>.json bake          (cloth heads: run the simulation once, keep the vertices)"""
import bpy,sys,json,math,random,bisect,os,struct,re
from mathutils import Vector,Matrix
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import body
A=sys.argv[sys.argv.index('--')+1:]; J=json.load(open(A[0])); SLUG=J['slug']; BAKE=A[1]=='bake'
OUT=A[1]; W,H=map(int,(A[2] if not BAKE else '64x64').split('x')); SPP=int(A[3]) if not BAKE else 1; T0=float(A[4]) if not BAKE else 0; F0,F1=(int(A[5]),int(A[6])) if not BAKE else (0,-1); ST=int(A[7]) if len(A)>7 else 1
NS=J.get('steps',16); BLK=J.get('blk',4); BAR=J['bar']; TB=min(2.05*BAR,4.6); FPS=J['fps']; pi=math.pi; R_=math.radians
# ---- heads come from the cover scenes
src=open(os.path.join(HERE,'scenes.py'),encoding='utf8').read(); k0=src.index('\ndef cold_harbour'); src=src[:k0+1+re.search(r'\n(?=[^\s#])',src[k0+1:]).start()]
keep=sys.argv; sys.argv=['x','--',SLUG.replace('-','_'),'x','64','8']; Z={}; exec(compile(src,'scenes','exec'),Z); sys.argv=keep; Z['reset']()
S=bpy.context.scene; Z['S']=S; col=S.collection.objects
def cfg(**k): return k
DARK=lambda a,b,c,d:[(0,'#020106'),(.44,a),(.54,b),(.60,c),(.635,d),(.665,b),(.74,a),(1,'#020106')]
CC={
'red-laser':cfg(head='red_laser',h=3.2,z=.66,gap=.85,grid='desk',bead='cube',jk='#0b0a0c',cols=['#ff2a12','#ffffff','#ff7a6a'],idle='#3a0d10',bg=DARK('#0a0203','#3d060a','#b3121a','#ffb8a8'),lt=['#ffe2dc','#ff2a12','#ff0a2a','#ff5a3a','#ff9a8a'],title='#ffffff'),
'tablecloth':cfg(head='cloth',h=2.55,z=.02,gap=1.3,grid='orbit',bead='coin',jk='#b5121b',cols=['#e3170d','#ffffff','#1c1c20'],idle='#b9d6e8',bg=['#cfeaf8','#7dbce0','#4a94c4'],lt=['#fff3df','#ffffff','#bfe2ff','#ffffff','#ffd9c4'],title='#d3141c',fg=1),
'steel-toe':cfg(head='steel_toe',h=2.9,z=.1,grid='halo',bead='ball',jk='#0a0a0c',cols=['#0b0b0e','#ffffff','#ffd0a8'],idle='#c93a08',bg=['#ff7a3a','#ff4a0c','#c22a00'],lt=['#fff1e0','#ffb070','#ffffff','#ff8a3a','#ffffff'],title='#0c0b0e',fg=1,ink=1),
'late-checkout':cfg(head='late_checkout',h=3.2,z=.72,roll=-31,gap=.95,grid='halo',bead='coin',jk='#3a0512',cols=['#f0b950','#ffd9c8','#b3364c'],idle='#4a0d1c',bg=['#8a1230','#4a0718','#1c0208'],lt=['#ffe2c4','#ffb060','#ff3b5c','#fff0dc','#ff8a6a'],title='#ffd98a',metal=1),
'second-helping':cfg(head='second_helping',h=3.4,z=.62,gap=1.35,grid='orbit',bead='ball',jk='#1f5a34',cols=['#d3210c','#fff4dc','#2f8f3a'],idle='#e0a80a',bg=['#ffe06a','#ffc40c','#e09a00'],lt=['#fff6e6','#ffffff','#ffe9a0','#ffffff','#ffb060'],title='#d3210c',fg=1),
'taxi-rank':cfg(head='taxi',h=1.75,z=-.12,gap=1.5,grid='desk',bead='cube',jk='#e8430c',cols=['#ffd21f','#fffaf0','#1a1420'],idle='#c42450',bg=['#ff8aa8','#ff3f73','#c81a50'],lt=['#fff0dc','#ffd27a','#ffffff','#ffd0e0','#ffb060'],title='#fffaf0',fg=1),
'fridge-light':cfg(head='fridge_light',h=2.75,z=.3,gap=1.45,grid='desk',bead='cube',jk='#10181c',cols=['#b6ffdb','#ffffff','#3affa8'],idle='#0d2a26',bg=DARK('#020807','#062a28','#0e6a58','#b6ffdb'),lt=['#dffff0','#2affa0','#2d6bff','#a8ffd6','#60ffc0'],title='#dcfff0',inner='#b6ffdb',yaw=-30),
'harmattan':cfg(head='cloth',h=2.2,z=-.10,over=1,grid='halo',bead='ball',jk='#8a5a24',cols=['#1236e0','#fff4dc','#d3461a'],idle='#c98a34',bg=['#ffe9bf','#f0b65c','#cf7f22'],lt=['#ffdfae','#ffb050','#fff0d0','#ffe2b0','#ff9a50'],title='#1230b8',fg=1,sun='#fff6e0'),
'flint-winter':cfg(head='flint_winter',h=3.3,z=.55,grid='helix',bead='ball',jk='#b9d2e6',cols=['#e0101c','#ffffff','#2d78c8'],idle='#a9cbe6',bg=['#ffffff','#cfe4f5','#86b4dc'],lt=['#ffffff','#9fd0ff','#ffffff','#dff0ff','#ffd9d0'],title='#d0101c',fg=1),
'back-burner':cfg(head='back_burner',h=3.1,z=.2,grid='halo',bead='ball',jk='#0c0d12',cols=['#2a5aff','#bfe9ff','#ff6a1a'],idle='#101a44',bg=DARK('#020308','#06103a','#1438c0','#8fe3ff'),lt=['#c9d8ff','#2a5aff','#1030ff','#8fc3ff','#ff7a2a'],title='#dff2ff',rad=[2.05,2.45,2.85]),
'zinc-fence':cfg(head='zinc_fence',h=3.3,z=.55,gap=1.0,grid='desk',bead='cube',jk='#0c3d24',cols=['#ffc60a','#ffffff','#e3170d'],idle='#0a5a30',bg=['#2fbf73','#0b8a4a','#045028'],lt=['#fff0d4','#ffd24a','#8affc0','#fff0d4','#ff8a4a'],title='#ffc60a'),
'spare-chair':cfg(head='chair',h=2.9,z=.4,gap=1.0,grid='helix',bead='cube',jk='#e2c79a',cols=['#e3101a','#fff8ea','#5a2a10'],idle='#d98a10',bg=['#ffd27a','#f5a81c','#c97800'],lt=['#fff0d0','#ffffff','#ffd9a0','#ffffff','#ff9a50'],title='#b80d16',fg=1,yaw=24),
'kitchen-table':cfg(head='kitchen_table',h=2.9,z=.3,grid='orbit',bead='ball',jk='#1437c8',cols=['#ff7a0d','#fffaf0','#ff3d6e'],idle='#5fae8e',bg=['#c9f2de','#8fd8b6','#54a888'],lt=['#fff2da','#ffffff','#c9ffe6','#ffffff','#ffc890'],title='#ffffff',fg=1)}
if SLUG in CC: C=CC[SLUG]
else:
    C=dict(J['look']); C['head']='obj'; C['fg']=C.get('bright'); C['bg']=DARK(*C['bg']['dark']) if isinstance(C['bg'],dict) else C['bg']
    q_=C['cols']; C.setdefault('lt',[('#fff0dc' if C.get('bright') else '#ffe9d6'),q_[0] if not C.get('ink') else '#ffffff',C['bg'][0] if isinstance(C['bg'][0],str) else C['bg'][3][1],'#ffffff',C.get('acc','#ffb060')])
hexc=Z['hexc']; ramp=Z['ramp']
def lerp(a,b,t): return tuple(p+(q-p)*t for p,q in zip(a,b))
def mat(c_,metal=0,rough=.2,coat=0,emit=0,ecol=None):
    m=bpy.data.materials.new('m'); m.use_nodes=True; I=m.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value=hexc(c_); I['Metallic'].default_value=metal; I['Roughness'].default_value=rough; I['Coat Weight'].default_value=coat; I['Emission Color'].default_value=hexc(ecol or c_); I['Emission Strength'].default_value=emit; return m
def I(m,n): return m.node_tree.nodes['Principled BSDF'].inputs[n]
def sm(o):
    for p in o.data.polygons: p.use_smooth=True
    return o
def empty(n): o=bpy.data.objects.new(n,None); col.link(o); return o
CL=os.path.join(HERE,'data',SLUG+'.cloth')
def cloth_head():
    if SLUG=='tablecloth': m=Z['gingham'](Z['mat']('g',rough=.75,sheen=.4),n=15)
    else: m=Z['mat']('b','#0f2fd0',rough=.38,sheen=.6,coat=.3)
    cut,size=120,3.9
    if BAKE:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=.96); h=bpy.context.active_object; bpy.ops.mesh.primitive_cylinder_add(radius=1.28,depth=2.2,location=(0,0,-2.05),vertices=96); n=bpy.context.active_object
        o=Z['drape'](size,cut,1.02,[h,n],m,70,bend=.18 if SLUG=='harmattan' else .3,rot=.5)
        for q in list(o.modifiers):
            if q.type in('SUBSURF','SOLIDIFY'): o.modifiers.remove(q)
        e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; v=[c for p in e.vertices for c in (o.matrix_world@p.co)]; open(CL,'wb').write(struct.pack(f'{len(v)}f',*v)); print('BAKED',len(v)//3,flush=True); os._exit(0)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=cut,y_subdivisions=cut,size=size); o=bpy.context.active_object; b=open(CL,'rb').read(); v=struct.unpack(f'{len(b)//4}f',b)
    for i,p in enumerate(o.data.vertices):
        x,y,z=v[i*3:i*3+3]; R=math.hypot(x,y); k=min(1,max(0,(-.55-z)/.35)); m_=R+(min(R,.90)-R)*k; p.co=(x*m_/max(R,1e-6),y*m_/max(R,1e-6),z)
    Z['put'](o,m); t=o.modifiers.new('t','SOLIDIFY'); t.thickness=.022; Z['smooth'](o,1)
    if SLUG=='tablecloth':
        for r,l,c_,me in((.30,(.1,-.1,1.27),'#e0200f',0),(.17,(-.36,-.2,1.06),'#f4f4f6',1)): bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=48,radius=r,location=l); Z['put'](sm(bpy.context.active_object),mat(c_,me,.1,1))
def taxi():
    rb=Z['rbox']; act=lambda:bpy.context.active_object; b=Z['mat']('b','#ffd21f',rough=.2,coat=1); g=Z['mat']('g','#15101c',rough=.05,coat=1); t=Z['mat']('t','#141414',rough=.7); hb=Z['mat']('h',**Z['CHROME']); lt=Z['mat']('lt','#fff3c9',emit=4)
    rb(2.2,.98,.82,(0,0,.66),b,.2); rb(1.95,.9,.3,(.02,0,1.16),b,.14); rb(1.5,1.0,.3,(-.08,0,.86),g,.07); rb(.2,.78,.3,(1.03,0,.86),g,.06); rb(.6,.22,.16,(.1,0,1.39),lt,.05)
    for a in(-.68,.7):
        for s in(-.46,.46):
            bpy.ops.mesh.primitive_cylinder_add(radius=.21,depth=.14,location=(a,s,.22),rotation=(pi/2,0,0),vertices=40); Z['put'](Z['smooth'](act()),t)
            bpy.ops.mesh.primitive_cylinder_add(radius=.1,depth=.16,location=(a,s,.22),rotation=(pi/2,0,0),vertices=32); Z['put'](Z['smooth'](act()),hb)
    for s in(-.32,.32): rb(.05,.16,.12,(1.1,s,.52),lt,.02,2)
def build_head():
    old=set(bpy.data.objects); hd=C['head']
    if hd=='cloth': cloth_head()
    elif hd=='chair': Z['chair'](0,0,Z['mat']('r','#e3101a',rough=.15,coat=1),R_(180))
    elif hd=='taxi': taxi()
    elif hd=='obj':
        import obj as OB,types
        o_=J['obj']; OB.N[0]=0; OB.MEMO.clear(); ca,cb,cc=o_['pal'][1:4]; fa,fb,fc=o_.get('fin') or ['gloss']*3; P_=types.SimpleNamespace(arg=o_.get('arg') or '',arg2=o_.get('arg2') or '',seed=o_.get('seed') or 1,ca=ca,cb=cb,cc=cc,a=OB.fin(ca,fa),b=OB.fin(cb,fb),c=OB.fin(cc,fc)); random.seed(P_.seed); getattr(OB,'o_'+o_['obj'])(P_)
    else: Z[hd]()
    bpy.context.view_layer.update(); K=[]
    for o in [o for o in bpy.data.objects if o not in old]:
        if o.type in('LIGHT','CAMERA') or (o.type in('MESH','CURVE') and (max(o.dimensions)>7.5 or o.hide_render)): bpy.data.objects.remove(o,do_unlink=True)
        else: K.append(o)
    E=empty('HEAD'); P=empty('HP'); lo=Vector((9e9,)*3); hi=-lo
    for o in K:
        if o.type=='EMPTY': continue
        for c_ in o.bound_box: p=o.matrix_world@Vector(c_); lo=Vector(map(min,lo,p)); hi=Vector(map(max,hi,p))
    for o in K:
        if o.parent is None: o.parent=P
    flat=hd in('late_checkout','back_burner'); c_=(lo+hi)/2; q=C['h']/((hi.y-lo.y) if flat else (hi.z-lo.z))
    if hd=='obj': q=min(q,C.get('wmax',3.0)/(hi.x-lo.x))
    if flat: P.rotation_euler=(pi/2,0,0); c_=Vector((c_.x,-c_.z,c_.y))
    P.scale=(q,)*3; P.location=-c_*q; P.parent=E; return E
HEAD=build_head()
NECK=None; NK=None; NK0=0; NONECK={'late-checkout','flint-winter','tell-me-twice'}
if C['head']!='cloth' and os.environ.get('NECK','1')!='0':   # sit the head on a neck above the collar instead of sinking into the jacket
    HEAD.rotation_euler=(0,R_(C.get('roll',0)),R_(C.get('yaw',0))); bpy.context.view_layer.update(); V_=[]
    for o in HEAD.children_recursive:
        if o.type=='MESH' and not o.hide_render: V_+=[o.matrix_world@v.co for v in o.data.vertices]
    if V_:
        zl=min(v.z for v in V_); zh=max(v.z for v in V_); Hh=zh-zl; low=[v for v in V_ if v.z<zl+.12*Hh]
        cx=sum(v.x for v in low)/len(low); cy=sum(v.y for v in low)/len(low); ext=min(max(v.x for v in low)-min(v.x for v in low),max(v.y for v in low)-min(v.y for v in low))
        hw=max(max(abs(v.x) for v in V_),max(abs(v.y) for v in V_)); tilt=math.sin(R_(abs(C.get('roll',0))+2.5))*hw
        wide_=max(max(v.x for v in low)-min(v.x for v in low),max(v.y for v in low)-min(v.y for v in low)); NT=-.50+.5*tilt+(.18 if wide_>1.5 else 0); C['z']=NT-zl; r_=min(.50,max(.30,.42*ext)); hit_=S.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((cx,cy,zl-.05)),Vector((0,0,1))); up_=(hit_[1].z-zl) if hit_[0] else 0; up_=up_ if up_<.6*Hh else 0; NECK=dict(r=r_,top=NT+up_+(.03 if up_ else .22),x=cx,y=cy)
        if SLUG in NONECK: NECK=None   # thin or scattered heads float a little above the collar instead, left where they are
        else:
            for ch_ in list(HEAD.children):   # put the bottom of the head over the middle of the collar, so yaw never swings it sideways
                mw_=ch_.matrix_world.copy(); mw_.translation.x-=cx; mw_.translation.y-=cy; ch_.matrix_world=mw_
            bpy.context.view_layer.update(); NECK['x']=NECK['y']=0
    HEAD.rotation_euler=(0,0,0); bpy.context.view_layer.update()
for m_ in bpy.data.materials:
    if m_.name.startswith('fl#') and m_.use_nodes: m_.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=1.5 if '#0a3bff' in m_.name else 2.1
for l in list(bpy.data.lights): bpy.data.lights.remove(l)
S.render.engine='CYCLES'; c=S.cycles; c.samples=SPP; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.use_adaptive_sampling=True; c.adaptive_threshold=.04; c.max_bounces=7; c.glossy_bounces=4; c.transmission_bounces=16 if SLUG=='flint-winter' else 7; c.max_bounces=18 if SLUG=='flint-winter' else 7; c.caustics_refractive=c.caustics_reflective=False; c.sample_clamp_indirect=5; c.seed=1
if os.environ.get('GPU'):
    pf=bpy.context.preferences.addons['cycles'].preferences
    for dt in('OPTIX','CUDA'):
        try: pf.compute_device_type=dt; pf.get_devices(); DV=[d for d in pf.devices if d.type==dt]
        except Exception: DV=[]
        if DV: break
    for d in pf.devices: d.use=d.type==pf.compute_device_type
    S.cycles.device='GPU'; S.cycles.denoising_use_gpu=True; print('GPU',pf.compute_device_type,[d.name for d in DV],flush=True)
S.render.resolution_x,S.render.resolution_y=W,H; S.view_settings.view_transform='Khronos PBR Neutral'; S.view_settings.exposure=0; S.render.image_settings.file_format='PNG'; S.render.use_persistent_data=True
STUDIO=isinstance(C['bg'][0],str)
# ---- world: what the glossy things reflect
w=bpy.data.worlds.new('W2'); S.world=w; w.use_nodes=True; nt=w.node_tree; bgn=nt.nodes['Background']; tc=nt.nodes.new('ShaderNodeTexCoord'); wm=nt.nodes.new('ShaderNodeMapping'); nt.links.new(tc.outputs['Generated'],wm.inputs[0])
if STUDIO: nz=nt.nodes.new('ShaderNodeTexEnvironment'); nz.image=bpy.data.images.load(os.path.join(Z['HD'],'studio.exr')); nt.links.new(wm.outputs[0],nz.inputs['Vector']); nt.links.new(nz.outputs[0],bgn.inputs[0])
else:
    nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=.75; nz.inputs['Detail'].default_value=1.5; nz.inputs['Distortion'].default_value=.4; r=nt.nodes.new('ShaderNodeValToRGB'); a_,b_,d_,e_=[x[1] for x in C['bg'][1:5]]
    ramp(r,[(0,a_),(.4,b_),(.5,d_),(.55,a_),(.64,'#ffffff'),(.68,e_),(.73,a_),(1,'#000000')]); nt.links.new(wm.outputs[0],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],r.inputs[0]); nt.links.new(r.outputs[0],bgn.inputs[0])
# ---- backdrop follows the camera
bpy.ops.mesh.primitive_plane_add(size=60); bd=bpy.context.active_object; m=bpy.data.materials.new('bd'); m.use_nodes=True; n=m.node_tree.nodes; K=m.node_tree.links; n.clear(); out=n.new('ShaderNodeOutputMaterial'); em=n.new('ShaderNodeEmission'); t_=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); K.new(t_.outputs['Object'],mp.inputs[0]); rr=n.new('ShaderNodeValToRGB')
n1=n.new('ShaderNodeTexNoise'); n1.noise_dimensions='4D'; n1.inputs['Scale'].default_value=1.5; n1.inputs['Detail'].default_value=.6; n1.inputs['Distortion'].default_value=.9; mp.inputs['Scale'].default_value=(.055,)*3; K.new(mp.outputs[0],n1.inputs['Vector'])
if STUDIO:   # soft spotlight on a paper wall
    ln_=n.new('ShaderNodeVectorMath'); ln_.operation='LENGTH'; K.new(t_.outputs['Object'],ln_.inputs[0]); mu=n.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=.062; K.new(ln_.outputs['Value'],mu.inputs[0]); ad=n.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=.22; K.new(n1.outputs['Fac'],ad.inputs[0]); K.new(mu.outputs[0],ad.inputs[2])
    ramp(rr,[(.12,C['bg'][0]),(.45,C['bg'][1]),(1,C['bg'][2])]); K.new(ad.outputs[0],rr.inputs[0])
else: ramp(rr,C['bg']); K.new(n1.outputs['Fac'],rr.inputs[0])
K.new(rr.outputs[0],em.inputs[0]); K.new(em.outputs[0],out.inputs[0]); bd.data.materials.append(m); bd.visible_diffuse=False; bd.visible_glossy=False; bd.visible_shadow=False; bd.visible_transmission=STUDIO
sun=None
if C.get('sun'): bpy.ops.mesh.primitive_circle_add(vertices=128,radius=3.3,fill_type='NGON'); sun=bpy.context.active_object; sun.data.materials.append(mat(C['sun'],0,.5,0,1.4)); sun.visible_diffuse=sun.visible_shadow=False
# ---- jacket
jk=mat(C['jk'],0,.36,.35); nt2=jk.node_tree; tn=nt2.nodes.new('ShaderNodeTexNoise'); tn.inputs['Scale'].default_value=26; tn.inputs['Detail'].default_value=5; bp=nt2.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.18; bp.inputs['Distance'].default_value=.03; nt2.links.new(tn.outputs['Fac'],bp.inputs['Height']); nt2.links.new(bp.outputs[0],nt2.nodes['Principled BSDF'].inputs['Normal'])
BD=empty('BD')
for o in body.build(jk,mat('#d8d8de',1,.2),mat('#050507',0,.7)): o.parent=BD
if NECK:
    nc=J['obj']['pal'][1] if J.get('obj') else C['cols'][0]; nm_=mat(nc,0,.42,.2)
    bpy.ops.mesh.primitive_cylinder_add(radius=NECK['r'],depth=NECK['top']+1.55,location=(NECK['x'],NECK['y'],(NECK['top']-1.55)/2),vertices=64); nk=sm(bpy.context.active_object); nk.data.materials.append(nm_); bv=nk.modifiers.new('b','BEVEL'); bv.width=.06; bv.segments=4; NK=nk; NK0=nk.location.z   # upright; frame() moves it with the head's position only, so it never tilts into the collar
# ---- grid
G=empty('G'); GR=C['grid']; RAD=C.get('rad',[1.85,2.35,2.82]); SZ=[.150,.135,.085]; LN=['kick','snare','hats']; COL=C['cols']; beads=[]; rings=[]
bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,radius=1); u=sm(bpy.context.active_object); BALL=u.data; bpy.data.objects.remove(u)
def unit(kind):
    if kind=='ball': return BALL
    if kind=='cube': bpy.ops.mesh.primitive_cube_add(size=1.75)
    else: bpy.ops.mesh.primitive_cylinder_add(radius=1.15,depth=.42,vertices=56)
    o=bpy.context.active_object; b=o.modifiers.new('b','BEVEL'); b.width=.22 if kind=='cube' else .14; b.segments=5; b.limit_method='ANGLE'; o.modifiers.new('w','WEIGHTED_NORMAL'); d=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    for p in d.polygons: p.use_smooth=True
    return d
UB=unit(C['bead'])
def inst(d,mm,par=None): d=d.copy(); d.materials.clear(); d.materials.append(mm); o=bpy.data.objects.new('b',d); col.link(o); o.parent=par; return o
wire=mat('#ffffff',1,.12)
for k in range(3):
    beads.append([])
    for s in range(NS): mm=mat(COL[k],.9 if C.get('metal') else 0,.2,1); beads[k].append((inst(UB,mm,G),mm))
    if GR!='desk': bpy.ops.mesh.primitive_torus_add(major_radius=1,minor_radius=.0105/RAD[k]*1.15,major_segments=220,minor_segments=14); o=sm(bpy.context.active_object); o.data.materials.append(wire); o.parent=G; rings.append(o)
th=lambda s:-pi/2-2*pi*s/NS
def spot(k,s,op):
    """where step s of lane k lives"""
    if GR=='orbit': R=RAD[k]*(.46+.54*op) if k else RAD[k]*(.62+.38*op); a=th(s); return (R*math.cos(a),R*math.sin(a),0),(0,0,a)
    if GR=='halo': R=RAD[k]*(.5+.5*op); a=pi/2-2*pi*s/NS; return (R*math.cos(a),.75,R*math.sin(a)),(pi/2,0,0)
    if GR=='helix': R=(1.95+.28*k)*(.6+.4*op); a=th(s); return (R*math.cos(a),R*math.sin(a),(.95-.85*k-0.75*s/NS)*op-.1),(0,0,a)
    R=3.05+.12*k; a=R_(-90-66+132*(s+.5)/NS); return (R*math.cos(a)*(.7+.3*op),R*math.sin(a)*(.75+.25*op),-1.62-.43*k-.9*(1-op)),(0,0,a+pi/2)
head_c=COL[0] if not C.get('ink') else '#ffffff'; LZ=SLUG=='red-laser'
moon=inst(BALL,mat(head_c,0,.25,1,.9),G); trail=[inst(BALL,mat(head_c,0,.4,0,.8),G) for _ in range(14)]
bpy.ops.mesh.primitive_cylinder_add(radius=.016 if LZ else .0085,depth=1); nd=bpy.context.active_object; nd.data.materials.append(mat(head_c,0,.4,0,14 if LZ else 3)); nd.parent=G
shock=[]
for _ in range(2): bpy.ops.mesh.primitive_torus_add(major_radius=1,minor_radius=.0028,major_segments=220,minor_segments=10); o=bpy.context.active_object; o.data.materials.append(mat('#ffffff',0,.5,0,2)); o.parent=G; shock.append(o)
for o in shock:
    if GR=='halo': o.rotation_euler=(pi/2,0,0); o.location=(0,.8,0)
    if GR=='desk': o.location=(0,0,-1.3)
random.seed(4); dust=mat(COL[1],0,.5,0,.5 if STUDIO else .9)
for _ in range(0 if STUDIO else 170):
    d=Vector((random.uniform(-9,9),random.uniform(-5,9),random.uniform(-5,5))); z_=random.uniform(.008,.024)
    if d.length<3.4: continue
    o=inst(BALL,dust); o.location=d; o.scale=(z_,)*3
def area(l,s,p,cc):
    d=bpy.data.lights.new('A','AREA'); d.energy=p; d.size=s; d.color=hexc(cc)[:3]; o=bpy.data.objects.new('A',d); col.link(o); o.location=l; o.rotation_euler=(-Vector(l)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return o
LT=C['lt']; kb=1.35 if STUDIO else 1; rb_=.36 if STUDIO else 1
area((-3.6,-6,3.5),1.6,240*kb*1.3,LT[0]); area((5.5,3.2,-.6),2.2,1500*rb_,LT[1]); area((-5.5,3.4,0),2.2,900*rb_,LT[2]); area((0,4,6),3,320*kb,LT[3]); area((3.2,-5,-3.2),1.2,90*kb,LT[4])
il=None
if C.get('inner'): il=bpy.data.lights.new('IN','AREA'); il.size=1.1; il.color=hexc(C['inner'])[:3]; ilo=bpy.data.objects.new('IN',il); col.link(ilo); ilo.parent=HEAD; ilo.location=(0,-.25,.1); ilo.rotation_euler=(pi/2,0,0); ilo.visible_camera=False
cd=bpy.data.cameras.new('C'); cam=bpy.data.objects.new('C',cd); col.link(cam); S.camera=cam; cd.sensor_fit='HORIZONTAL' if W>=H else 'VERTICAL'; cd.clip_end=300
# ---- title, standing behind the figure
TT_=[]; tmat=mat(C['title'],.1,.26,.5); TP=empty('TP'); size=min(.98,3.95/max(x['w'] for x in J['title']))*(1 if W>=H else .74); gap=C.get('gap',1.2); OVER=C.get('over'); ZT=1.46 if OVER else 0; GO=.13 if SLUG=='harmattan' or len(J['title'])<2 else .46
if OVER: w0_=J['title'][0]['w']; w1_=J['title'][1]['w'] if len(J['title'])>1 else -.13; size=min(.98,(7.2 if GO>.2 else 5.9)/(w0_+w1_+GO)*.98) if W>=H else .70; tw_=(w0_+w1_+GO)*size
for k_,W_ in enumerate(J['title']):
    for i_,g in enumerate(W_['g']):
        c_=bpy.data.curves.new('T','CURVE'); c_.dimensions='2D'; c_.fill_mode='BOTH'; c_.extrude=.17; c_.bevel_depth=.028; c_.bevel_resolution=3; c_.offset=-.028
        for P_ in g['o']:
            q=c_.splines.new('POLY'); q.points.add(len(P_)-1); q.use_cyclic_u=True
            for i,(a_,b_) in enumerate(P_): q.points[i].co=(a_,b_-.5,0,1)
        o=bpy.data.objects.new('T',c_); col.link(o); c_.materials.append(tmat); o.rotation_euler=(pi/2,0,0); o.scale=(size,)*3; o.parent=TP
        x=(-tw_/2+(w0_/2 if k_==0 else w0_+GO+w1_/2)*size+g['x']*size) if OVER else (-gap-W_['w']*size/2+g['x']*size) if k_==0 else (gap+W_['w']*size/2+g['x']*size); TT_.append((o,x,i_+(0 if k_==0 else len(J['title'][0]['g']))))
tl=bpy.data.lights.new('TL','AREA'); tl.shape='RECTANGLE'; tl.size=8; tl.size_y=1.2; tl.energy=0; tlo=bpy.data.objects.new('TL',tl); col.link(tlo); tlo.parent=TP; tlo.location=(0,-4.2,4.2); tlo.rotation_euler=(R_(44),0,0); tlo.visible_camera=False
# vertical: the title is stacked above the head
if W<H:
    w0_=J['title'][0]['w']; w1_=J['title'][1]['w'] if len(J['title'])>1 else -.13; top_=C['z']+C['h']/2; n0=len(J['title'][0]['g']); one=SLUG=='harmattan' or len(J['title'])<2; sz_=min(1.5,5.2/(w0_+w1_+.13)) if one else min(1.5,5.2/max(w0_,w1_)); ZT=0; k=0; NEW=[]
    for wi,W_ in enumerate(J['title']):
        for g in W_['g']: o,_,i=TT_[k]; o.scale=(sz_,)*3; o['dz']=top_+.75+sz_*(.5 if one or wi else 1.78); NEW.append((o,(g['x']+((-(w0_+w1_+.13)/2+(w0_/2 if wi==0 else w0_+.13+w1_/2)) if one else 0))*sz_,i)); k+=1
    TT_=NEW
# ---- time
EV=J['lanes']; TT={k:[e[0] for e in EV[k]] for k in LN}; ARM={k:{} for k in LN}
for k in LN:
    for e in EV[k]: ARM[k].setdefault(e[2],set()).add(e[1])
ss_=lambda x:(lambda y:y*y*(3-2*y))(max(0,min(1,x)))
ease=lambda x:1-(1-max(0,min(1,x)))**3
def back(x): x=max(0,min(1,x)); return 1+2.2*(x-1)**3+1.2*(x-1)**2
def sect(t):
    for i,(a,b,n_) in enumerate(J['sec']):
        if a<=t<b or i==len(J['sec'])-1: return i,a,b,n_
def openness(t):
    i,a,b,n_=sect(t); nx=J['sec'][i+1][2] if i+1<len(J['sec']) else ''; pull=.14*ease(t-(b-1)) if nx=='Hook' else 0
    if n_=='Hook': return .36+.64*back((t-a)/.55)
    if n_=='Intro': return .4+.45*ease((t-a)/6)-pull
    if n_=='Build': return .72-pull
    if n_=='Break': return .5-pull
    return 1-.5*ease((t-a)/1.4)
def hook(t):
    for a,b,n_ in J['sec']:
        if n_=='Hook' and a<=t<b+.8: return min(ease((t-a)/.12),1-ease((t-b)/.8)),t-a
    return 0,99
SH={'orbit':{'Intro':['side','wide'],'Build':['macro','side','wide','low'],'Hook':['wide','low','macro','top','side','wide'],'Break':['macro','side'],'Outro':['wide']},
    'halo':{'Intro':['macro','wide'],'Build':['side','low','macro','wide'],'Hook':['wide','low','front','macro','wide','side'],'Break':['macro','front'],'Outro':['wide']},
    'helix':{'Intro':['side','wide'],'Build':['macro','low','side','wide'],'Hook':['wide','macro','low','side','front','wide'],'Break':['macro','side'],'Outro':['wide']},
    'desk':{'Intro':['macro','wide'],'Build':['desk','side','macro','wide'],'Hook':['wide','desk','low','high','macro','wide'],'Break':['macro','desk'],'Outro':['wide']}}[GR]
def shot(t): i,a,b,n_=sect(t); L=SH[n_]; x=(t-a+1e-4)/(BLK*BAR); return L[int(x)%len(L)],x%1
def last(k,t): i=bisect.bisect_right(TT[k],t+1e-3)-1; return t-TT[k][i] if i>=0 else 99
def playhead(x,op,ke):
    if GR=='desk':
        Ro=3.42; f_=lambda a:Vector((Ro*math.cos(a)*(.7+.3*op),Ro*math.sin(a)*(.75+.25*op),-1.2-.9*(1-op))); a=R_(-90-66+132*(x+.5)/NS); moon.location=f_(a); nd.location=f_(a)+Vector((0,0,-.72)); nd.scale=(1,1,1.5)
        for q_,o in enumerate(trail): o.location=f_(a-.035*(q_+1.6)); o.scale=(.05*(1-q_/14)**1.3+.002,)*3
    elif GR=='helix':
        Ro=2.75*(.6+.4*op); f_=lambda a:Vector((Ro*math.cos(a),Ro*math.sin(a),1.05*op-.1)); a=th(x); moon.location=f_(a); nd.location=f_(a)+Vector((0,0,-1.4*op)); nd.scale=(1,1,2.8*op)
        for q_,o in enumerate(trail): o.location=f_(a+.055*(q_+1.6)); o.scale=(.052*(1-q_/14)**1.3+.002,)*3
    else:
        Ro=(RAD[2]+.32)*(.48+.52*op); Ri=1.25; f_=(lambda a,r:Vector((r*math.cos(a),.75,r*math.sin(a)))) if GR=='halo' else (lambda a,r:Vector((r*math.cos(a),r*math.sin(a),0))); a=pi/2-2*pi*x/NS if GR=='halo' else th(x)
        moon.location=f_(a,Ro); nd.location=f_(a,(Ro+Ri)/2); nd.rotation_euler=(f_(a,1)-f_(a,0)).to_track_quat('Z','Y').to_euler(); nd.scale=(1,1,Ro-Ri)
        for q_,o in enumerate(trail): o.location=f_(a+.055*(q_+1.6),Ro); o.scale=(.052*(1-q_/14)**1.3+.002,)*3
    moon.scale=(.12+.03*ke,)*3
def frame(fr):
    t=T0+fr/FPS; op=openness(t); hk,since=hook(t); i_,sa,sb,sn=sect(t); live=max(hk,.55); bar=int((t+1e-3)//BAR); ph=(t/BAR)%1; kt=last('kick',t); st_=last('snare',t); ke=math.exp(-kt/.13); se=math.exp(-st_/.16); sub=J['sub'][min(len(J['sub'])-1,int(t*24))]
    nod=ke*live; br=math.sin(t*2*pi/(2*BAR)); q=1+.045*ke*live+.025*sub; HEAD.scale=(q,)*3
    HEAD.location=(.03*math.sin(t*.9),-.05*nod,C['z']-.085*nod+.012*br); HEAD.rotation_euler=(R_(3.2*nod),R_(C.get('roll',0)+2.2*math.sin(t*pi/BAR)),R_(C.get('yaw',0)+(7 if C['head'] in('late_checkout','back_burner') else 12)*math.sin(t*.55)))
    if NK: NK.location=(HEAD.location.x,HEAD.location.y,NK0+HEAD.location.z-C['z'])
    BD.location=(0,0,-.03*nod+.02*br); BD.scale=(1+.006*br,1+.012*br,1); BD.rotation_euler=(R_(-.8*nod),0,R_(1.6*math.sin(t*.5)))
    if il: il.energy=140+260*sub*live+420*ke*live
    G.location=(0,-.03*nod,-.03*nod); G.rotation_euler=(R_(5*math.sin(t*.33)),R_(-9+5*math.sin(t*.27+1)),0) if GR=='orbit' else (0,R_(-4+3*math.sin(t*.27)),0) if GR=='helix' else (R_(1.5*math.sin(t*.3)),0,0)
    for k in range(3):
        if rings:
            R=Vector(spot(k,0,op)[0]); R=math.hypot(R.x,R.z) if GR=='halo' else math.hypot(R.x,R.y); rings[k].scale=(R,)*3
            if GR=='halo': rings[k].location=(0,.75,0); rings[k].rotation_euler=(pi/2,0,0)
            if GR=='helix': rings[k].location=(0,0,(.95-.85*k-.375)*op-.1)
        cur=ARM[LN[k]].get(bar,set()); prv=ARM[LN[k]].get(bar-1,set()); mixb=min(1,(ph*BAR)/.10); hits={}
        i=bisect.bisect_right(TT[LN[k]],t+1e-3)-1
        while i>=0 and t-TT[LN[k]][i]<1.2: e=EV[LN[k]][i]; hits[e[1]]=max(hits.get(e[1],0),math.exp(-(t-e[0])/.17)*(.55+.45*e[3])); i-=1
        for s,(b,mm) in enumerate(beads[k]):
            on=(s in cur)*mixb+(s in prv)*(1-mixb); h=hits.get(s,0); b.location,b.rotation_euler=spot(k,s,op); z=SZ[k]*(.42+.58*on)*(1+.75*h)*(.7+.3*op)
            if GR=='desk': z=(.118 if k<2 else .095)*(.55+.45*on); b.scale=(z*1.15,z*(1+2.2*h),z*1.15)
            else: b.scale=(z,)*3
            I(mm,'Base Color').default_value=lerp(hexc(C['idle']),hexc(COL[k]),on); I(mm,'Emission Strength').default_value=(.06*on+.5*h) if STUDIO else (.10*on+1.25*h)
    playhead(ph*NS,op,ke)
    for q_,o in enumerate(shock):
        dt=st_ if q_==0 else since; x_=dt/(.75 if q_==0 else 1.1); vis=0<=x_<1 and hk>0; o.hide_render=not vis
        if vis: rr_=1.3+(3.2 if q_==0 else 7)*ease(x_); o.scale=(rr_,rr_,rr_*.9); I(o.data.materials[0],'Emission Strength').default_value=1.6*(1-x_)**2.5
    sh_,u=shot(t); wob=.010*se*hk; push=.018*ke*hk; tall=W<H; up=.16*max(0,C['h']-2.2)+(.42 if OVER and sn=='Hook' and since<BLK*BAR else 0); tf=1+.17*max(0,C['h']-2.2)
    if sh_=='wide': az=R_(-20+u*15); el=R_((4 if GR=='halo' else 13)+u*4); D=12.6-1.4*u; look=Vector((0,0,-.95+up*2.1+(2.2 if tall else 0))); p=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))*D*(1.52 if tall else 1)*(1+.95*(tf-1))+Vector((0,0,-.9+up)); ln=46; fs=.9; foc=D-.9
    elif sh_=='low': p=Vector((-2.9+1.4*u,-6.9+.5*u,-2.65+.35*u))*(1.2 if tall else 1)*tf; look=Vector((.15,0,-.05+up*1.5)); ln=32; fs=.5; foc=p.length-1.0
    elif sh_=='top': D=12.8-1.2*u; p=Vector((.4,-6.0+1.2*u,D*(1.5 if tall else 1))); look=Vector((0,-.1,-.2)); ln=46; fs=1.2; foc=p.length-.6
    elif sh_=='high': p=Vector((2.2-1.2*u,-8.4,5.4-.6*u))*(1.35 if tall else 1)*(1+1.3*(tf-1)); look=Vector((0,-.4,-.7+up*2.2)); ln=42; fs=.8; foc=p.length-1.2
    elif sh_=='desk': p=Vector((-2.6+5.2*u,-7.2,-.75))*(1.3 if tall else 1)*tf; look=Vector((-.35+.7*u,-.6,-1.1+up*2.0)); ln=38; fs=.5; foc=(p-Vector((0,-2.9,-1.9))).length
    elif sh_=='front': p=Vector((.5-u,-8.6+1.1*u,.5))*(1.5 if tall else 1)*tf; look=Vector((0,0,.05+up*.6)); ln=50; fs=.8; foc=p.length-.8
    elif sh_=='side': az=R_(48-16*u); D=8.2; p=Vector((math.sin(az)*D,-math.cos(az)*D,2.0+up))*(1.35 if tall else 1)*tf; look=Vector((-.2,0,-.65+up)); ln=42; fs=.55; foc=p.length-.9
    else: p=Vector((2.9-1.2*u,-5.3-.2*u,.95+up-.35*u))*(1.35 if tall else 1)*tf; look=Vector((.1,0,C['z']-.05)); ln=40; fs=.42; foc=p.length-1.15
    cam.location=p*(1-push)+Vector((wob*math.sin(t*90),0,wob*math.cos(t*77))); f=(look-cam.location).normalized(); cam.rotation_euler=f.to_track_quat('-Z','Y').to_euler(); cam.rotation_euler.rotate_axis('Z',R_((16*u-8) if sh_=='top' else 2.2*math.sin(t*.21))); cd.lens=ln; cd.dof.use_dof=True; cd.dof.focus_distance=foc; cd.dof.aperture_fstop=fs; cd.shift_x=(.21 if not tall else 0) if sn=='Outro' else 0
    tv=sn=='Hook' and since<TB; tl.energy=(500 if STUDIO else 900) if tv else 0; TP.rotation_euler=(0,0,math.atan2(cam.location.x,-cam.location.y)); TP.location=(0,0,.05+(.5*up if not tall else 0)+ZT)
    for o,x_,i in TT_:
        o.hide_render=not tv
        if tv: d_=since-.018*i; e=ease(d_/.30); ot=ss_((since-.868*TB-.02*i)/(.13*TB)); o.location=(x_*(1+.02*since),2.5+(1-e)*7+ot*16,ot*1.5-(1-e)*.6+o.get('dz',0)); o.rotation_euler=(pi/2+(1-e)*.5,0,0)
    if tv: I(tmat,'Emission Strength').default_value=0 if C.get('ink') else 1.2*math.exp(-since/.28)+.30+.14*ke
    bd.location=look+f*(10 if sh_ in('top','high') else 13); bd.rotation_euler=(-f).to_track_quat('Z','Y').to_euler(); n1.inputs['W'].default_value=t*.045
    if sun: sun.location=look+f*12.6+Vector((2.6,0,1.9)); sun.rotation_euler=bd.rotation_euler
    if STUDIO: em.inputs[1].default_value=.90+.08*se*hk+.5*math.exp(-since/.18)*hk; mu.inputs[1].default_value=.062-.012*ke*hk; bgn.inputs[1].default_value=.50+.08*hk+.08*se*hk; wm.inputs['Rotation'].default_value=(0,0,t*.12+.6)
    else: em.inputs[1].default_value=(.5+.42*hk)+.12*se*hk+1.3*math.exp(-since/.2)*hk; bgn.inputs[1].default_value=1.0+.55*hk+.35*se*hk; wm.inputs['Rotation'].default_value=(t*.05,t*.03,t*.08)
for fr in range(F0,F1+1,ST): frame(fr); S.render.filepath=f'{OUT}{fr:05d}.png'; bpy.ops.render.render(write_still=True); print('FR',fr,flush=True)
