"""Blender scenes for beat covers. blender -b -P scenes.py -- <scene> <out.png> <size> <samples>"""
import bpy, sys, math, random
from mathutils import Vector, Matrix, noise
A=sys.argv[sys.argv.index('--')+1:]; NAME,OUT,SIZE,SPP=A[0],A[1],int(A[2]),int(A[3])
EXPO=dict(red_laser=-.4,low_orbit=0,fridge_light=.2,back_burner=-.9,basement_lights=0,taxi_rank=-.15,spare_chair=-.1,late_checkout=-.75,harmattan=-.1,flint_winter=-.15,second_helping=-.45,zinc_fence=0,kitchen_table=-.2,cold_harbour=.1,tablecloth=0,steel_toe=-.5)
S=bpy.context.scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global S; S=bpy.context.scene; S.render.engine='CYCLES'; c=S.cycles; c.samples=SPP; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.max_bounces=8; c.transmission_bounces=10; c.caustics_refractive=False; c.caustics_reflective=False; c.sample_clamp_indirect=6
    S.render.resolution_x=S.render.resolution_y=SIZE; S.view_settings.view_transform='Khronos PBR Neutral'; S.view_settings.exposure=EXPO.get(NAME,0); S.render.image_settings.file_format='PNG'; S.render.filepath=OUT
    w=bpy.data.worlds.new('W'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=0
def hexc(h): 
    v=[int(h[i:i+2],16)/255 for i in (1,3,5)]; return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in v)+(1,)
def world(stops,strength=1.0,scale=1.0,rot=(0,0,0),dist=0.0,kind='grad'):
    """coloured soft-box world: a banded gradient gives chrome its streaks"""
    nt=S.world.node_tree; n=nt.nodes; L=nt.links; bg=n['Background']; bg.inputs[1].default_value=strength
    tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=rot; L.new(tc.outputs['Generated'],mp.inputs[0])
    nz=n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=scale; nz.inputs['Detail'].default_value=1.5; nz.inputs['Distortion'].default_value=dist; L.new(mp.outputs[0],nz.inputs['Vector'])
    r=n.new('ShaderNodeValToRGB'); ramp(r,stops); L.new(nz.outputs['Fac'],r.inputs[0]); L.new(r.outputs[0],bg.inputs[0])
def ramp(r,stops):
    e=r.color_ramp.elements
    while len(e)>1: e.remove(e[0])
    e[0].position=stops[0][0]; e[0].color=hexc(stops[0][1])
    for p,c in stops[1:]: x=e.new(p); x.color=hexc(c)
def mat(name,col='#ffffff',metal=0,rough=.3,trans=0,ior=1.45,emit=0,coat=0,sheen=0,film=0,sss=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; I=b.inputs
    I['Base Color'].default_value=hexc(col); I['Metallic'].default_value=metal; I['Roughness'].default_value=rough; I['Transmission Weight'].default_value=trans; I['IOR'].default_value=ior; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.05; I['Sheen Weight'].default_value=sheen
    if 'Thin Film Thickness' in I: I['Thin Film Thickness'].default_value=film; I['Thin Film IOR'].default_value=1.6
    I['Subsurface Weight'].default_value=sss
    if emit: I['Emission Color'].default_value=hexc(col); I['Emission Strength'].default_value=emit
    return m
def bump(m,scale=60,strength=.15,detail=6,dist=.02):
    nt=m.node_tree; b=nt.nodes['Principled BSDF']; t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=detail; u=nt.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value=strength; u.inputs['Distance'].default_value=dist; nt.links.new(t.outputs['Fac'],u.inputs['Height']); nt.links.new(u.outputs[0],b.inputs['Normal']); return m
SPIN=[]; LOOK=Vector((0,0,0))
def cam(loc,look=(0,0,0),lens=70,dof=None,fs=2.8):
    global LOOK; LOOK=Vector(look)
    c=bpy.data.cameras.new('C'); o=bpy.data.objects.new('C',c); S.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); c.lens=lens; S.camera=o
    if dof: c.dof.use_dof=True; c.dof.focus_distance=dof; c.dof.aperture_fstop=fs
    return o
def area(loc,look,size,power,col='#ffffff',sy=None,vis=False):
    l=bpy.data.lights.new('A','AREA'); l.energy=power; l.color=hexc(col)[:3]; l.size=size
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=bpy.data.objects.new('A',l); S.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=vis; return o
def sun(rot,power,col='#ffffff',angle=.01):
    l=bpy.data.lights.new('S','SUN'); l.energy=power; l.angle=angle; l.color=hexc(col)[:3]; o=bpy.data.objects.new('S',l); S.collection.objects.link(o); o.rotation_euler=[math.radians(a) for a in rot]; return o
def act(): return bpy.context.active_object
def smooth(o,sub=0):
    for p in o.data.polygons: p.use_smooth=True
    if sub: m=o.modifiers.new('s','SUBSURF'); m.levels=m.render_levels=sub
    return o
def put(o,m): o.data.materials.clear(); o.data.materials.append(m); return o
def mesh(name,v,f,m,sm=True):
    d=bpy.data.meshes.new(name); d.from_pydata(v,[],f); d.update(); o=bpy.data.objects.new(name,d); S.collection.objects.link(o); d.materials.append(m)
    if sm: smooth(o)
    return o
def tube(pts,r,m,cyc=False,res=10,radii=None):
    c=bpy.data.curves.new('t','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=res; s=c.splines.new('POLY'); s.points.add(len(pts)-1)
    for i,p in enumerate(pts): s.points[i].co=(*p,1); s.points[i].radius=radii[i] if radii else 1
    s.use_cyclic_u=cyc; s.use_smooth=True; c.use_fill_caps=True; o=bpy.data.objects.new('t',c); S.collection.objects.link(o); c.materials.append(m); return o
def backdrop(stops,y=6,size=30,angle=0,emit=1.0,noise_=0.0,z=0):
    """emissive gradient wall behind the subject, seen by the camera only"""
    bpy.ops.mesh.primitive_plane_add(size=size,location=(0,y,z),rotation=(math.pi/2,0,0)); o=act(); m=bpy.data.materials.new('bd'); m.use_nodes=True; nt=m.node_tree; n=nt.nodes; n.clear(); out=n.new('ShaderNodeOutputMaterial'); e=n.new('ShaderNodeEmission'); e.inputs[1].default_value=emit
    tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,angle); g=n.new('ShaderNodeTexGradient'); r=n.new('ShaderNodeValToRGB'); ramp(r,stops); L=nt.links
    mp.vector_type='TEXTURE'; mp.inputs['Scale'].default_value=(.42,.42,1); L.new(tc.outputs['Object'],mp.inputs[0]); 
    dv=n.new('ShaderNodeVectorMath'); dv.operation='DIVIDE'; dv.inputs[1].default_value=(size/2,size/2,1); L.new(tc.outputs['Object'],dv.inputs[0]); L.new(dv.outputs[0],mp.inputs[0])
    ad=n.new('ShaderNodeMath'); ad.inputs[1].default_value=.5; sx=n.new('ShaderNodeSeparateXYZ'); L.new(mp.outputs[0],sx.inputs[0]); L.new(sx.outputs[1],ad.inputs[0]); last=ad
    if noise_: 
        nz=n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1.6; nz.inputs['Detail'].default_value=0; L.new(mp.outputs[0],nz.inputs['Vector']); mm=n.new('ShaderNodeMath'); mm.operation='MULTIPLY_ADD'; mm.inputs[1].default_value=noise_; L.new(nz.outputs[0],mm.inputs[0]); L.new(ad.outputs[0],mm.inputs[2]); sb=n.new('ShaderNodeMath'); sb.operation='SUBTRACT'; sb.inputs[1].default_value=noise_/2; L.new(mm.outputs[0],sb.inputs[0]); last=sb
    L.new(last.outputs[0],r.inputs[0]); L.new(r.outputs[0],e.inputs[0]); L.new(e.outputs[0],out.inputs[0]); o.data.materials.append(m); o.visible_glossy=True; o.visible_diffuse=False; o.visible_shadow=False; return o
def floor(m,z=-1.6,size=60): bpy.ops.mesh.primitive_plane_add(size=size,location=(0,0,z)); return put(act(),m)
def cyc(m,z=-1.6,y=5,w=40,h=30,r=3):
    """studio sweep: floor curving into the wall"""
    v=[];N=16
    prof=[(-20,z)]+[(y-r+r*math.sin(a*math.pi/2/N),z+r-r*math.cos(a*math.pi/2/N)) for a in range(N+1)]+[(y,z+h)]
    for x in(-w,w): v+=[(x,p,q) for p,q in prof]
    k=len(prof); return mesh('cyc',v,[(i,i+1,i+1+k,i+k) for i in range(k-1)],m)
import os
HD=os.path.join(bpy.utils.resource_path('LOCAL'),'datafiles','studiolights','world')
def hdri(name='studio.exr',strength=1.0,rotz=0,tint=None):
    nt=S.world.node_tree; n=nt.nodes; L=nt.links; bg=n['Background']; bg.inputs[1].default_value=strength
    e=n.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(os.path.join(HD,name)); tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2]=math.radians(rotz); L.new(tc.outputs['Generated'],mp.inputs[0]); L.new(mp.outputs[0],e.inputs[0])
    if tint: 
        mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; L.new(e.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=hexc(tint); L.new(mx.outputs[2],bg.inputs[0])
    else: L.new(e.outputs[0],bg.inputs[0])
CHROME=dict(col='#f4f4f6',metal=1,rough=.04)
def red_laser():
    backdrop([(0,'#080102'),(.4,'#24060a'),(.62,'#5a0d12'),(.8,'#c9c2c0'),(1,'#1a0508')],y=7,angle=.5,noise_=.5)
    world([(0,'#000000'),(.36,'#2a0202'),(.46,'#ff8a70'),(.52,'#3a0202'),(.62,'#ffffff'),(.7,'#6a0a04'),(1,'#000000')],2.2,1.0,dist=.5)
    m=mat('c','#ff2a1c',metal=1,rough=.09,coat=1)
    def slab(poly,y0,y1,mm,bev=.07):
        n=len(poly); v=[(x,y0,z) for x,z in poly]+[(x,y1,z) for x,z in poly]; f=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]; o=mesh('s',v,f,mm,False); b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=5; b.limit_method='ANGLE'; bpy.context.view_layer.objects.active=o; smooth(o); w=o.modifiers.new('w','WEIGHTED_NORMAL'); return o
    G=[]
    G.append(slab([(-.28,.55),(.28,.55),(.42,.2),(1.45,-1.95),(1.05,-2.25),(.72,-2.05),(0,-.55),(-.72,-2.05),(-1.05,-2.25),(-1.45,-1.95),(-.42,.2)],-.17,.17,m))
    G.append(slab([(-.12,-.35),(.12,-.35),(.1,2.55),(-.1,2.55)],-.26,-.1,mat('n','#0a0809',metal=.2,rough=.18,coat=1),.02))
    G.append(slab([(-.1,2.5),(.1,2.5),(.34,3.25),(0,3.0),(-.34,3.25)],-.24,-.06,m,.03))
    sm=mat('st','#ffffff',metal=1,rough=.12)
    for i in range(6): x=-.075+i*.03; G.append(tube([(x,-.3,-.42),(x*.9,-.29,2.75)],.0055,sm))
    for z in(-.1,.16): bpy.ops.mesh.primitive_cube_add(size=1,location=(0,-.24,z)); o=act(); o.scale=(.3,.1,.09); put(o,sm); b=o.modifiers.new('b','BEVEL'); b.width=.1; b.segments=4; smooth(o); G.append(o)
    e=bpy.data.objects.new('E',None); S.collection.objects.link(e)
    for o in G: o.parent=e
    e.rotation_euler=(math.radians(8),math.radians(-24),math.radians(22)); e.location=(0,0,-.35); e.scale=(1.0,)*3
    tube([(-9,-.75,-.95),(9,-.75,1.25)],.018,mat('l','#ff1a08',emit=60)); tube([(-9,-.75,-.95),(9,-.75,1.25)],.045,mat('l2','#ff2a10',emit=3,trans=1,rough=1))
    area((3,-4,3),(0,0,0),2.5,260,'#ffd9cf'); area((-4,-2,-1),(0,0,0),2,200,'#ff2a12'); cam((0,-10,.2),(0,0,.2),62)
def low_orbit():
    backdrop([(0,'#07031a'),(.4,'#2a1170'),(.62,'#8a5bff'),(.78,'#ffb38a'),(1,'#180a3a')],y=8,angle=2.6,noise_=.35)
    world([(0,'#050212'),(.4,'#1c0c55'),(.5,'#b79bff'),(.55,'#0a0424'),(.66,'#ffd2b0'),(.72,'#0a0424'),(1,'#000000')],1.5,.7,dist=.35)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=1.25); put(smooth(act()),mat('c',**CHROME))
    for k,(R,r,t,q) in enumerate([(1.95,.05,(70,8,0),.0),(2.3,.022,(76,-14,20),.0),(2.62,.09,(66,20,-30),.0)]):
        bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,major_segments=200,minor_segments=24,rotation=[math.radians(a) for a in t]); put(smooth(act()),mat('r%d'%k,'#f7f2ff' if k!=1 else '#ff7a3c',metal=1,rough=.08)); SPIN.append((act(),'Y',(1,-1,1)[k]))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,radius=.27,location=(1.75,-1.55,-.45)); put(smooth(act()),mat('o','#ff6a24',rough=.25,coat=1,emit=.6)); h=bpy.data.objects.new('H',None); S.collection.objects.link(h); act().parent=h; SPIN.append((h,'Y',1))
    area((-4,-4,4),(0,0,0),2,300,'#e9ddff'); cam((0,-10,.6),(0,0,0),66)
def gingham(m,a='#f6f1e8',b='#d3141c',n=13):
    nt=m.node_tree; N=nt.nodes; L=nt.links; bs=N['Principled BSDF']; tc=N.new('ShaderNodeTexCoord'); sp=N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['UV'],sp.inputs[0]); s=[]
    for ax in(0,1):
        mu=N.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=n; L.new(sp.outputs[ax],mu.inputs[0]); fr=N.new('ShaderNodeMath'); fr.operation='FRACT'; L.new(mu.outputs[0],fr.inputs[0]); g=N.new('ShaderNodeMath'); g.operation='GREATER_THAN'; g.inputs[1].default_value=.5; L.new(fr.outputs[0],g.inputs[0]); s.append(g)
    ad=N.new('ShaderNodeMath'); L.new(s[0].outputs[0],ad.inputs[0]); L.new(s[1].outputs[0],ad.inputs[1]); hv=N.new('ShaderNodeMath'); hv.operation='MULTIPLY'; hv.inputs[1].default_value=.5; L.new(ad.outputs[0],hv.inputs[0]); mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=hexc(a); mx.inputs[7].default_value=hexc(b); L.new(hv.outputs[0],mx.inputs[0]); L.new(mx.outputs[2],bs.inputs['Base Color']); return m
def drape(size,cut,z,coll,m,frames=45,mass=.3,bend=.4,sub=1,rot=0):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=cut,y_subdivisions=cut,size=size,location=(0,0,z),rotation=(0,0,rot)); o=act(); put(o,m); c=o.modifiers.new('cl','CLOTH'); c.settings.quality=6; c.settings.mass=mass; c.settings.bending_stiffness=bend; c.settings.tension_stiffness=20; c.settings.compression_stiffness=20; c.collision_settings.distance_min=.012; c.collision_settings.use_self_collision=True; c.collision_settings.self_distance_min=.012
    for k in coll: k.modifiers.new('co','COLLISION'); k.collision.thickness_outer=.012; k.collision.cloth_friction=8
    S.frame_start=1; S.frame_end=frames
    for f in range(1,frames+1): S.frame_set(f)
    t=o.modifiers.new('t','SOLIDIFY'); t.thickness=.02; smooth(o,sub); return o
def tablecloth():
    m=gingham(mat('g',rough=.75,sheen=.4)); bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=1.15,depth=.08,location=(0,0,.75)); t=act(); o=drape(4.6,110,.95,[t],m,60); t.hide_render=True
    cyc(mat('w','#8fc3df',rough=.9),z=-1.55,y=4.5)
    c=mat('c',**CHROME)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=48,radius=.36,location=(.22,-.2,1.2)); put(smooth(act()),mat('tm','#e0200f',rough=.12,coat=1,sss=.1))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=48,radius=.22,location=(-.5,-.35,1.06)); put(smooth(act()),c)
    hdri('studio.exr',.55,40); area((-4,-4,6),(0,0,0),1.2,900,'#fff3df'); cam((0,-9,3.0),(0,0,.42),74)
def steel_toe():
    cyc(mat('w','#ff5a0a',rough=.8),z=-2.2,y=5); hdri('studio.exr',.9,120); c=mat('c','#e9eaee',metal=1,rough=.05); random.seed(4)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.95); b=act(); V=[v.co.normalized() for v in b.data.vertices]; put(b,c); b.hide_render=False; smooth(b,2)
    for i,v in enumerate(V):
        h=1.05 if len(V)<50 else random.uniform(.55,1.25); bpy.ops.mesh.primitive_cone_add(vertices=40,radius1=.21,radius2=.0,depth=h,location=v*(.82+h/2)); o=act(); o.rotation_euler=v.to_track_quat('Z','Y').to_euler(); put(smooth(o),c)
    area((-5,-5,6),(0,0,0),1.5,1300,'#fff1e0'); area((5,-2,0),(0,0,0),1,300,'#ff8a3a'); cam((0,-10.5,1.6),(0,0,-.05),64)
def late_checkout():
    m=mat('sat','#5c0718',rough=.32,sheen=1,coat=.3)
    N=220; v=[];f=[]
    for j in range(N):
        for i in range(N):
            x=(i/(N-1)-.5)*11; y=(j/(N-1)-.5)*11; a=noise.noise((x*.35,y*.22,1.7)); z=.55*math.sin(1.9*x+3.2*a+.5*y)*(.6+.5*noise.noise((x*.3,y*.3,4)))+.35*a; v.append((x,y,z*.8))
    for j in range(N-1):
        for i in range(N-1): k=j*N+i; f.append((k,k+1,k+1+N,k+N))
    mesh('cloth',v,f,m); g=mat('k','#e6b565',metal=1,rough=.09); P=[]
    bpy.ops.mesh.primitive_torus_add(major_radius=.62,minor_radius=.14,location=(0,1.25,0),major_segments=96,minor_segments=32); P.append(act())
    bpy.ops.mesh.primitive_torus_add(major_radius=.2,minor_radius=.07,location=(0,.48,0),rotation=(math.pi/2,0,0)); P.append(act())
    bpy.ops.mesh.primitive_cylinder_add(radius=.12,depth=2.5,location=(0,-.75,0),rotation=(math.pi/2,0,0),vertices=64); P.append(act())
    for y,w in((-1.35,.55),(-1.72,.7),(-1.95,.45)): bpy.ops.mesh.primitive_cube_add(size=1,location=(w/2,y,0)); o=act(); o.scale=(w,.2,.13); bpy.ops.object.transform_apply(scale=True); b=o.modifiers.new('b','BEVEL'); b.width=.035; b.segments=4; P.append(o)
    e=bpy.data.objects.new('E',None); S.collection.objects.link(e)
    for o in P: put(smooth(o),g); o.parent=e
    e.location=(0,.05,.72); e.rotation_euler=(math.radians(6),math.radians(-8),math.radians(-32)); e.scale=(1.12,)*3
    hdri('interior.exr',1.1,120,'#ffd9c8'); area((-5,3,5),(0,0,0),2.2,700,'#ffe2c4'); area((2,6,4),(0,0,.7),3,260,'#fff0dc'); area((5,-3,3),(0,0,0),1.5,260,'#ff3b5c'); cam((0,-1.5,10.5),(0,0,0),72)
def second_helping():
    cyc(mat('w','#ffc40c',rough=.85),z=-1.35,y=6); random.seed(8); ms=[mat('s%d'%i,c,rough=.16,coat=1,sss=.05) for i,c in enumerate(['#e3210c','#f0481b','#c8140a','#ff6a2b'])]
    for k in range(150):
        n=110; R=random.uniform(.35,1.45); h=random.gauss(0,.33)*(1.35-R*.6); ph=random.random()*6.28; tw=random.uniform(1.1,2.3); ti=Vector((random.gauss(0,.22),random.gauss(0,.22),1)).normalized(); q=Vector((0,0,1)).rotation_difference(ti); pts=[]
        for i in range(n):
            a=ph+tw*6.28*i/n; r=R*(1+.13*math.sin(3*a+k)+.06*math.sin(7*a)); p=q@Vector((r*math.cos(a),r*math.sin(a),h+.16*math.sin(2.3*a+k*1.7))); p.z=max(p.z,-1.02); pts.append((p.x,p.y,p.z-.25+.55*(1-R/1.5)))
        tube(pts,.062,ms[k%4],res=6)
    c=mat('c',**CHROME); G=[]
    G.append(tube([(0,0,.1),(0,0,.5),(0,0,3.6)],.07,c,radii=[.7,.8,1.5]))
    for x in(-.21,-.07,.07,.21): G.append(tube([(x*.4,0,.12),(x,0,-.15),(x,0,-1.15)],.036,c,radii=[1.3,1.2,.7]))
    e=bpy.data.objects.new('E',None); S.collection.objects.link(e)
    for o in G: o.parent=e
    e.location=(.3,-.55,1.25); e.rotation_euler=(math.radians(-16),math.radians(24),0); e.scale=(1.15,)*3
    hdri('studio.exr',.7,30); area((-4,-5,7),(0,0,0),1.2,1100,'#fff6e6'); cam((0,-9.2,3.9),(0,0,.62),58)
def rbox(sx,sy,sz,loc,m,bev=.12,seg=6,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=rot); o=act(); o.scale=(sx,sy,sz); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=seg; put(smooth(o),m); o.modifiers.new('w','WEIGHTED_NORMAL'); return o
def taxi_rank():
    floor(mat('f','#ff3f73',rough=.85),0); g=mat('g','#15101c',rough=.05,coat=1); t=mat('t','#141414',rough=.7); hub=mat('h',**CHROME); lt=mat('lt','#fff3c9',emit=2)
    cols=['#fdfaf2','#fdfaf2','#ff7a1a','#fdfaf2','#ffd21f','#fdfaf2','#fdfaf2']; random.seed(3); P=0
    for j in range(-3,4):
        for i in range(-2,3):
            P+=1; col='#ffd21f' if (i,j)==(0,0) else '#fdfaf2'; b=mat('b%d'%P,col,rough=.22,coat=1); x=i*2.75+(j%2)*1.35; y=j*1.5
            rbox(2.2,.98,.82,(x,y,.66),b,.2); rbox(1.95,.9,.3,(x+.02,y,1.16),b,.14); rbox(1.5,1.0,.3,(x-.08,y,.86),g,.07); rbox(.2,.78,.3,(x+1.03,y,.86),g,.06)
            for a in(-.68,.7):
                for s in(-.46,.46): bpy.ops.mesh.primitive_cylinder_add(radius=.21,depth=.14,location=(x+a,y+s,.22),rotation=(math.pi/2,0,0),vertices=40); put(smooth(act()),t); bpy.ops.mesh.primitive_cylinder_add(radius=.1,depth=.16,location=(x+a,y+s,.22),rotation=(math.pi/2,0,0),vertices=32); put(smooth(act()),hub)
            for s in(-.32,.32): rbox(.05,.16,.12,(x+1.1,y+s,.52),lt,.02,2)
    hdri('studio.exr',.55,60); sun((38,22,20),4.2,'#fff0dc',.02); c=cam((9,-10,11.5),(0,0,.5),90); c.data.type='ORTHO'; c.data.ortho_scale=6.6
def fridge_light():
    floor(mat('f','#0f1513',rough=.28),-1.5); w=mat('w','#0c1110',rough=.6); d=mat('d','#dfe8e2',rough=.22,coat=1); e=mat('e','#b6ffdb',emit=7)
    rbox(1.7,.12,3.2,(0,.75,.1),d,.05); 
    for x in(-.85,.85): rbox(.14,1.5,3.2,(x,0,.1),d,.05)
    rbox(1.7,1.5,.14,(0,0,1.66),d,.05); rbox(1.7,1.5,.14,(0,0,-1.45),d,.05); bpy.ops.mesh.primitive_plane_add(size=1,location=(0,.66,.1),rotation=(math.pi/2,0,0)); o=act(); o.scale=(1.55,3.0,1); put(o,e)
    for z in(-.55,.25,.95): rbox(1.55,1.1,.03,(0,.1,z),mat('gl','#e9fff5',trans=1,rough=.02),.01,2)
    a=math.radians(62); rbox(.16,1.62,3.3,(.9+math.sin(a)*.8,-.78-math.cos(a)*.8+.05,.1),d,.07,rot=(0,0,math.pi/2-a+math.radians(34))); 
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=48,radius=.3,location=(-.3,-.05,-.22)); put(smooth(act()),mat('lm','#ffd400',rough=.3,coat=.6)); bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=48,radius=.2,location=(.32,0,.48)); put(smooth(act()),mat('c',**CHROME)); rbox(.3,.3,.55,(.35,0,-.25),mat('mk','#ff4b2e',rough=.3),.03)
    area((0,.45,.1),(0,-6,-1.6),1.5,420,'#a8ffd6',3.0); area((-6,-3,5),(0,0,0),2,60,'#2d6bff'); S.world.node_tree.nodes['Background'].inputs[0].default_value=hexc('#0a1a18'); S.world.node_tree.nodes['Background'].inputs[1].default_value=.25; cam((-4.6,-8.6,2.3),(.15,-.1,-.05),58)
def harmattan():
    N=260; v=[];f=[]
    for j in range(N):
        for i in range(N):
            x=(i/(N-1)-.5)*26; y=(j/(N-1))*34-7; d=1.6*noise.noise((x*.13,y*.16,3.1))+.5*noise.noise((x*.4+1,y*.3,8)); rip=.035*math.sin(9*(y+.6*math.sin(x*.7)+1.2*noise.noise((x*.3,y*.3,1)))); v.append((x,y,d+rip-1.75))
    for j in range(N-1):
        for i in range(N-1): k=j*N+i; f.append((k,k+1,k+1+N,k+N))
    mesh('dune',v,f,bump(mat('s','#d9953f',rough=.95),220,.25)); b=mat('b','#0f2fd0',rough=.35,sheen=.6,coat=.3)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=48,radius=.85,location=(0,0,.35)); h=act(); o=drape(4.4,90,1.45,[h],b,38,bend=.15,rot=.4); h.hide_render=True
    backdrop([(0,'#e8b56a'),(.42,'#f0c98a'),(.6,'#f6dcb0'),(1,'#e0a052')],y=26,size=70,angle=0,noise_=.1,z=8); bpy.ops.mesh.primitive_circle_add(vertices=96,radius=2.1,fill_type='NGON',location=(3.4,25,9.2),rotation=(math.pi/2,0,0)); put(act(),mat('sn','#fff6e4',emit=2.2))
    S.world.node_tree.nodes['Background'].inputs[0].default_value=hexc('#f2c88c'); S.world.node_tree.nodes['Background'].inputs[1].default_value=.75; sun((58,8,-38),3.6,'#ffdfae',.02); cam((0,-9.5,1.15),(0,0,.45),52)
def flint_winter():
    world([(0,'#b9d9f2'),(.45,'#f5fbff'),(.55,'#7fb4e6'),(.7,'#ffffff'),(1,'#9cc7ee')],1.0,1.1,dist=.5); backdrop([(0,'#ffffff'),(.5,'#dcebf8'),(1,'#9cc3e6')],y=9,angle=0,noise_=.1); ice=mat('i','#eaf6ff',trans=1,rough=.03,ior=1.31); fr=mat('fr','#f4faff',rough=.5,sss=.2); random.seed(11)
    for k in range(26):
        a=random.random()*6.28; tilt=random.uniform(0,1.0) if k else .05; L=random.uniform(1.1,2.5)*(1.25-.5*tilt) if k else 3.1; r=random.uniform(.13,.3) if k else .4; d=Vector((math.sin(tilt)*math.cos(a),math.sin(tilt)*math.sin(a)*.7,math.cos(tilt)))
        bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=r,depth=L,location=d*(L/2)+Vector((0,0,-1.75))); o=act(); o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); put(o,ice); bm=o.data
        for p in bm.vertices:
            if p.co.z>0: p.co.x*=.82; p.co.y*=.82
        bpy.ops.mesh.primitive_cone_add(vertices=6,radius1=r*.82,radius2=0,depth=r*1.9,location=d*(L+r*.95)+Vector((0,0,-1.75))); q=act(); q.rotation_euler=o.rotation_euler; put(q,ice)
        for z in(o,q): b=z.modifiers.new('b','BEVEL'); b.width=.012; b.segments=2
    tube([(1.9*math.cos(t)*(1-.02*t),1.5*math.sin(t)*(1-.02*t),-1.3+t*.12) for t in [i*.06 for i in range(330)]],.028,mat('r','#e0101c',rough=.35,coat=.5)); bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=48,radius=.24,location=(-1.55,-1.3,-1.45)); put(smooth(act()),mat('rb','#e0101c',rough=.15,coat=1))
    floor(mat('sn','#eef6fc',rough=.6,sss=.1),-1.75); area((-4,-4,6),(0,0,0),2,500,'#ffffff'); area((5,2,3),(0,0,0),2,300,'#9fd0ff'); cam((0,-10,1.5),(0,0,-.05),60)
def back_burner():
    m=mat('en','#0a0a0d',rough=.16,coat=1); floor(bump(m,9,.05),-.2); ir=mat('ir','#1a1a1f',metal=1,rough=.32)
    for R,r,z in((1.02,.09,0),(.78,.05,.1),(.5,.05,.13),(1.9,.07,-.1)): bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,location=(0,0,z),major_segments=160,minor_segments=24); put(smooth(act()),ir)
    bpy.ops.mesh.primitive_cylinder_add(radius=.98,depth=.16,vertices=128,location=(0,0,.0)); o=act(); put(smooth(o),ir); b=o.modifiers.new('b','BEVEL'); b.width=.04; b.segments=4
    for i in range(44):
        a=i/44*2*math.pi; L=.62+.16*math.sin(i*2.4)+.08*math.sin(i*5.1); d=Vector((math.cos(a),math.sin(a),.55)).normalized(); base=Vector((math.cos(a)*1.06,math.sin(a)*1.06,.02)); n=18
        for c,s,e in(('#0a3bff',1.0,5),('#8fe3ff',.52,14)): tube([base+d*L*s*k/n+Vector((0,0,.18*(k/n)**2)) for k in range(n+1)],.085*(.6+.4*s),mat('fl%s%d'%(c,i),c,emit=e,trans=.7,rough=.3),radii=[max(.02,math.sin(math.pi*min(1,(k/n)*.82+.18))**.9) for k in range(n+1)],res=6)
    for i in range(4): a=i*math.pi/2+.78; tube([(math.cos(a)*q,math.sin(a)*q,z) for q,z in((1.75,.55),(2.7,.55),(3.1,.1))],.075,ir)
    hdri('studio.exr',.12,0,'#9fb8ff'); area((-3,3,5),(0,0,0),1,60,'#c9d8ff').visible_glossy=False; cam((0,-3.2,9.6),(0,0,0),72)
def zinc_fence():
    N=900; v=[];f=[]; W=14
    for j,z in enumerate((-5,6)):
        for i in range(N): x=(i/(N-1)-.5)*W; v.append((x,1.6+.13*math.sin(x*2*math.pi/.42),z))
    for i in range(N-1): f.append((i,i+1,i+1+N,i+N))
    mesh('zn',v,f,bump(mat('z','#0b7d43',metal=.35,rough=.36,coat=.2),14,.2)); floor(bump(mat('f','#c4431d',rough=.95),30,.5),-2.0); y=mat('y','#ffc60a',rough=.3,coat=.7); k=mat('k','#121212',rough=.55); c=mat('c',**CHROME); rb=mat('rb','#1c1c1c',rough=.35)
    def cone(x,z,R):
        for r0,yy,mm,rr in((R,-.47,c,.05),(R*.88,-.47,rb,.06)): bpy.ops.mesh.primitive_torus_add(major_radius=r0,minor_radius=rr,location=(x,yy,z),rotation=(math.pi/2,0,0),major_segments=96); put(smooth(act()),mm)
        bpy.ops.mesh.primitive_cone_add(vertices=96,radius1=R*.86,radius2=R*.25,depth=.14,location=(x,-.53,z),rotation=(-math.pi/2,0,0),end_fill_type='NOTHING'); put(smooth(act()),k); bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,radius=R*.3,location=(x,-.5,z)); put(smooth(act()),c)
    z=-2.0
    for h,w,sp in((1.75,2.2,[(0,0,.72)]),(1.25,1.9,[(-.45,0,.38),(.45,0,.38)]),(.95,1.55,[(0,0,.36)])):
        rbox(w,.9,h,(0,0,z+h/2),y,.06)
        for x,dz,R in sp: cone(x,z+h/2+dz,R)
        z+=h+.02
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=48,radius=.34,location=(.2,-.05,z+.33)); put(smooth(act()),mat('rd','#e3170d',rough=.15,coat=1))
    hdri('studio.exr',.4,0); sun((48,10,32),4.2,'#fff0d4',.012); cam((0,-11,.4),(0,0,.15),60)
def chair(x,y,m,r=0,s=1):
    P=[]
    P.append(rbox(.9,.9,.09,(0,0,.9),m,.03,3))
    for a in(-.39,.39):
        P.append(rbox(.09,.09,.9,(a,-.39,.45),m,.025,3)); P.append(rbox(.09,.09,1.95,(a,.39,.97),m,.025,3))
    for z in(1.25,1.55,1.85): P.append(rbox(.75,.06,.14,(0,.39,z),m,.025,3))
    e=bpy.data.objects.new('E',None); S.collection.objects.link(e)
    for o in P: o.parent=e
    e.location=(x,y,0); e.rotation_euler=(0,0,r); e.scale=(s,)*3
def spare_chair():
    floor(mat('f','#f2a516',rough=.85),0); w=mat('w','#fff4dc',rough=.35,coat=.5); rd=mat('r','#e3101a',rough=.15,coat=1)
    for j in range(-4,5):
        for i in range(-4,5): chair(i*1.75,j*1.75,rd if (i,j)==(0,0) else w,math.radians(180) if (i,j)==(0,0) else 0)
    hdri('studio.exr',.45,0); sun((52,0,-50),4.6,'#fff0d0',.008); c=cam((8,-12,12),(0,0,.6),90); c.data.type='ORTHO'; c.data.ortho_scale=6.6
def kitchen_table():
    m=mat('w','#8fd0b4',rough=.8); cyc(m,z=-1.5,y=4.5); wh=mat('wh','#f7f3e8',rough=.25,coat=.8); t=mat('t','#f4efe2',rough=.3,coat=.5); bpy.ops.mesh.primitive_cylinder_add(vertices=128,radius=1.75,depth=.16,location=(0,0,-.35)); o=act(); put(smooth(o),t); b=o.modifiers.new('b','BEVEL'); b.width=.07; b.segments=6; bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=.2,depth=1.1,location=(0,0,-.95)); put(smooth(act()),t); bpy.ops.mesh.primitive_cone_add(vertices=96,radius1=.8,radius2=.2,depth=.22,location=(0,0,-1.4)); put(smooth(act()),t)
    z=-.27; bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=.34,depth=.72,location=(-.55,.1,z+.36)); o=act(); put(smooth(o),mat('mug','#1437ff',rough=.15,coat=1)); b=o.modifiers.new('b','BEVEL'); b.width=.05; b.segments=5; bpy.ops.mesh.primitive_torus_add(major_radius=.2,minor_radius=.05,location=(-.95,.1,z+.36),rotation=(math.pi/2,0,0)); put(smooth(act()),mat('mug2','#1437ff',rough=.15,coat=1)); bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=.29,depth=.02,location=(-.55,.1,z+.725)); put(act(),mat('cf','#1a0d07',rough=.05,coat=1))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=.4,location=(.42,-.35,z+.39)); put(smooth(act()),bump(mat('or','#ff7a0d',rough=.35,sss=.1,coat=.4),70,.12)); bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=48,radius=.24,location=(-.2,-.75,z+.22)); o=act(); o.scale=(1,1,1.25); o.rotation_euler=(1.25,.3,.5); put(smooth(o),mat('eg','#fff6ea',rough=.45,sss=.15))
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=.17,depth=1.7,location=(.75,.55,z+.85)); o=act(); put(smooth(o),mat('gl','#ffe1ea',trans=1,rough=.02)); tube([(.75,.55,z+.1),(.8,.5,z+1.5),(.98,.38,z+2.15)],.022,mat('gr','#155c33',rough=.4)); random.seed(2)
    for i in range(9): a=i/9*6.28; bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=24,radius=.19,location=(.98+.2*math.cos(a),.33,z+2.2+.2*math.sin(a))); o=act(); o.scale=(1,.35,1); put(smooth(o),mat('pt%d'%i,'#ff3d6e',rough=.45,sss=.1))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=24,radius=.12,location=(.98,.24,z+2.2)); put(smooth(act()),mat('pc','#ffd21a',rough=.5)); hdri('studio.exr',.5,20); sun((50,12,38),3.6,'#fff2da',.01); cam((0,-10,2.6),(0,0,.12),60)
def basement_lights():
    backdrop([(0,'#05010f'),(.4,'#2b0a6b'),(.62,'#ff2f8e'),(.8,'#ffb14a'),(1,'#12042e')],y=8,angle=.9,noise_=.5); world([(0,'#030008'),(.4,'#2a0a66'),(.48,'#ff3a94'),(.53,'#05000c'),(.6,'#ffffff'),(.64,'#05000c'),(.74,'#ffa23f'),(.8,'#020005'),(1,'#1a0a50')],1.9,2.4,dist=1.0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=44,ring_count=24,radius=1.75); o=act(); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.inset(thickness=.012,depth=.02,use_individual=True); bpy.ops.object.mode_set(mode='OBJECT')
    put(o,mat('d','#f4f4f8',metal=1,rough=.03)); random.seed(1); o.rotation_euler=(.35,.12,.3); SPIN.append((o,'L',1))
    tube([(0,0,1.7),(0,0,6)],.02,mat('w','#cccccc',metal=1,rough=.2)); bpy.ops.mesh.primitive_cylinder_add(radius=.2,depth=.22,location=(-.1,-.2,1.78)); 
    put(smooth(act()),mat('cp',**CHROME)); area((-4,-5,3),(0,0,0),1,300,'#ffffff'); cam((0,-10,.0),(0,0,.15),62)
def cold_harbour():
    N=330; v=[];f=[]
    for j in range(N):
        for i in range(N):
            x=(i/(N-1)-.5)*22; y=(j/(N-1))*30-7; z=0
            for k,(a,fr,s) in enumerate(((.34,.55,1),(.2,1.1,2),(.09,2.3,3),(.04,4.7,4))): z+=a*(1-abs(noise.noise((x*fr*.6+k,y*fr,s*3.3)))*2)
            v.append((x,y,z-1.75))
    for j in range(N-1):
        for i in range(N-1): k=j*N+i; f.append((k,k+1,k+1+N,k+N))
    mesh('sea',v,f,mat('s','#0c2b3a',metal=.55,rough=.1,coat=1)); r=mat('r','#ff3312',rough=.2,coat=1); wt=mat('w','#f6f1e6',rough=.3,coat=.6); G=[]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=1.0); G.append(put(smooth(act()),r)); bpy.ops.mesh.primitive_torus_add(major_radius=.98,minor_radius=.1,major_segments=128); G.append(put(smooth(act()),wt)); bpy.ops.mesh.primitive_cone_add(vertices=96,radius1=.5,radius2=.12,depth=1.2,location=(0,0,1.45)); G.append(put(smooth(act()),r)); bpy.ops.mesh.primitive_uv_sphere_add(radius=.16,location=(0,0,2.12)); G.append(put(smooth(act()),mat('lp','#fff2c0',emit=14)))
    e=bpy.data.objects.new('E',None); S.collection.objects.link(e)
    for o in G: o.parent=e
    e.location=(0,0,-.7); e.rotation_euler=(.1,.26,0); backdrop([(0,'#9fb8bf'),(.45,'#c9d6d6'),(.56,'#7795a3'),(1,'#2c4656')],y=22,size=60,noise_=.25,z=6); world([(0,'#2c4656'),(.5,'#dfe9ea'),(.62,'#6f8d9b'),(1,'#1b2f3b')],.9,1.2); area((-5,-3,6),(0,0,0),3,500,'#eaf4ff'); cam((0,-10,.75),(0,0,.1),58)
reset(); globals()[NAME]()
if len(A)>4:
    # loop mode: <w>x<h> <total frames> <first> <last>; the camera sways on a closed path, SPIN objects turn whole steps
    w,h=map(int,A[4].split('x')); T,f0,f1=int(A[5]),int(A[6]),int(A[7]); S.render.resolution_x,S.render.resolution_y=w,h; S.render.use_persistent_data=True; c=S.camera; b=c.location.copy(); tgt=LOOK; ortho=c.data.type=='ORTHO'
    if w>h and not ortho: c.data.sensor_fit='VERTICAL'; c.data.sensor_height=c.data.sensor_width*1.12
    elif w>h: c.data.ortho_scale*=w/h*.92
    elif h>w and not ortho: c.data.sensor_fit='HORIZONTAL'
    elif h>w: c.data.ortho_scale*=h/w
    c.data.shift_x=float(os.environ.get('SHIFT','0'))
    sp=[(o,o.rotation_euler.copy(),ax,k) for o,ax,k in SPIN]
    for f in range(f0,f1+1):
        t=f/T*2*math.pi; d=b-tgt; q=Matrix.Rotation(math.radians(7*math.sin(t)),4,'Z')@Matrix.Rotation(math.radians(2.5*math.sin(t+1.2)),4,'X'); c.location=tgt+(q@d)*(1+.018*math.cos(t)); c.rotation_euler=(tgt-c.location).to_track_quat('-Z','Y').to_euler()
        for o,r,ax,k in sp: o.rotation_euler=(Matrix.Rotation(k*t,3,ax)@r.to_matrix()).to_euler() if ax!='L' else (r.to_matrix()@Matrix.Rotation(k*t,3,'Z')).to_euler()
        S.render.filepath=f'{OUT}_{f:04d}.png'; bpy.ops.render.render(write_still=True)
else: bpy.ops.render.render(write_still=True)
