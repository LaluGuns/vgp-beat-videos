"""Object library for beat covers. Every o_* builds one thing, facing -Y, any scale; stage.py frames it."""
import bpy, math, random, os
from mathutils import Vector, Matrix, noise
pi=math.pi; HERE=os.path.dirname(os.path.abspath(__file__))
def col(): return bpy.context.scene.collection.objects
def act(): return bpy.context.active_object
def hexc(h): v=[int(h[i:i+2],16)/255 for i in (1,3,5)]; return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in v)+(1,)
N=[0]; MEMO={}
def mat(*a,**k):
    q=(a,tuple(sorted(k.items())))
    if q not in MEMO: MEMO[q]=mat_(*a,**k)
    return MEMO[q]
def mat_(c='#ffffff',metal=0,rough=.3,trans=0,ior=1.45,emit=0,coat=0,sheen=0,sss=0,film=0):
    N[0]+=1; m=bpy.data.materials.new('m%d'%N[0]); m.use_nodes=True; I=m.node_tree.nodes['Principled BSDF'].inputs
    I['Base Color'].default_value=hexc(c); I['Metallic'].default_value=metal; I['Roughness'].default_value=rough; I['Transmission Weight'].default_value=trans; I['IOR'].default_value=ior; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.05; I['Sheen Weight'].default_value=sheen; I['Subsurface Weight'].default_value=sss; I['Thin Film Thickness'].default_value=film
    if emit: I['Emission Color'].default_value=hexc(c); I['Emission Strength'].default_value=emit if emit<=1.2 else 1.2+(emit-1.2)*(.05 if c.lower() not in('#ffffff','#fff3df','#fff1cf','#fff3c4','#fff3c9') else .5)
    return m
FIN=dict(gloss=dict(rough=.16,coat=1),satin=dict(rough=.38,coat=.4),matte=dict(rough=.85),chrome=dict(metal=1,rough=.05),metal=dict(metal=1,rough=.22),glass=dict(trans=1,rough=.02),glow=dict(emit=6),velvet=dict(rough=.8,sheen=1),wax=dict(rough=.4,sss=.25,coat=.2))
def fin(c,f): return mat('#f4f4f6' if f=='chrome' and c is None else c,**FIN[f])
def bump(m,scale=60,strength=.15,dist=.02):
    m=m.copy(); nt=m.node_tree; b=nt.nodes['Principled BSDF']; t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=6; u=nt.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value=strength; u.inputs['Distance'].default_value=dist; nt.links.new(t.outputs['Fac'],u.inputs['Height']); nt.links.new(u.outputs[0],b.inputs['Normal']); return m
def sm(o,sub=0,ang=None):
    for p in o.data.polygons: p.use_smooth=True
    if ang: e=o.modifiers.new('e','EDGE_SPLIT'); e.split_angle=math.radians(ang)
    if sub: s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=sub
    return o
def put(o,m): o.data.materials.clear(); o.data.materials.append(m); return o
def sph(r,l,m,s=None,rot=None):
    k='sph_'+m.name; d=bpy.data.meshes.get(k)
    if d is None: bpy.ops.mesh.primitive_uv_sphere_add(segments=72,ring_count=48,radius=1); o=act(); sm(o); d=o.data; d.name=k; d.materials.clear(); d.materials.append(m); bpy.data.objects.remove(o)
    o=bpy.data.objects.new('s',d); col().link(o); o.location=l; s=s or (1,1,1); o.scale=(r*s[0],r*s[1],r*s[2])
    if rot: o.rotation_euler=rot
    return o
def boxes(L,m,bev=0):
    v=[];f=[]
    for sx,sy,sz,(x,y,z) in L: k=len(v); v+=[(x+a*sx/2,y+b*sy/2,z+c*sz/2) for c in(-1,1) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]; f+=[(k+3,k+2,k+1,k),(k+4,k+5,k+6,k+7)]+[(k+i,k+(i+1)%4,k+(i+1)%4+4,k+i+4) for i in range(4)]
    o=mesh(v,f,m,False)
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=2
    return o
def cyl(r,d,l,m,rot=(0,0,0),bev=.02,v=96,r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r if r2 is None else r2,depth=d,location=l,rotation=rot); o=act(); sm(o)
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=4; b.limit_method='ANGLE'; b.angle_limit=.7
    o.modifiers.new('w','WEIGHTED_NORMAL'); return put(o,m)
def tor(R,r,l,m,rot=(0,0,0),s=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,location=l,rotation=rot,major_segments=160,minor_segments=28); o=act()
    if s: o.scale=s
    return put(sm(o),m)
def box(sx,sy,sz,l,m,bev=.06,rot=(0,0,0),seg=5):
    bpy.ops.mesh.primitive_cube_add(size=1,location=l,rotation=rot); o=act(); o.scale=(sx,sy,sz); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=min(bev,min(sx,sy,sz)*.49); b.segments=seg
    sm(o); o.modifiers.new('w','WEIGHTED_NORMAL'); return put(o,m)
def mesh(v,f,m,smooth=True,ang=None):
    d=bpy.data.meshes.new('x'); d.from_pydata(v,[],f); d.update(); o=bpy.data.objects.new('x',d); col().link(o); d.materials.append(m)
    return sm(o,0,ang) if smooth else o
def crv(P,k=8):
    Q=[]
    for i in range(len(P)-1):
        p0,p1,p2,p3=P[max(0,i-1)],P[i],P[i+1],P[min(len(P)-1,i+2)]
        for j in range(k): t=j/k; Q.append(tuple(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3) for a,b,c,d in zip(p0,p1,p2,p3)))
    return Q+[tuple(P[-1])]
def lathe(prof,m,l=(0,0,0),rot=(0,0,0),n=128,ang=38,sub=0):
    if ang>=60 and 4<len(prof)<24: prof=[(max(0,r),z) for r,z in crv(prof)]
    v=[];f=[];k=len(prof)
    for i in range(n):
        a=2*pi*i/n
        for r,z in prof: v.append((r*math.cos(a),r*math.sin(a),z))
    for i in range(n):
        j=(i+1)%n
        for q in range(k-1): f.append((i*k+q,j*k+q,j*k+q+1,i*k+q+1))
    o=mesh(v,f,m,True,ang); w=o.modifiers.new('wd','WELD'); w.merge_threshold=.0005; o.modifiers.move(len(o.modifiers)-1,0); o.location=l; o.rotation_euler=rot; return o
def tube(pts,r,m,cyc=False,res=10,radii=None,raw=False):
    if 2<len(pts)<=12 and not cyc and not raw:
        if radii: radii=[max(.01,x[0]) for x in crv([(q,) for q in radii])]
        pts=crv([tuple(p) for p in pts])
    c=bpy.data.curves.new('t','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=res; s=c.splines.new('POLY'); s.points.add(len(pts)-1)
    for i,p in enumerate(pts): s.points[i].co=(*p,1); s.points[i].radius=radii[i] if radii else 1
    s.use_cyclic_u=cyc; s.use_smooth=True; c.use_fill_caps=True; o=bpy.data.objects.new('t',c); col().link(o); c.materials.append(m); return o
def ext(polys,d,m,bev=.04,l=(0,0,0),rot=(0,0,0)):
    """extrude 2D outlines (XZ plane, holes allowed) along Y"""
    c=bpy.data.curves.new('e','CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; c.extrude=max(0,d/2-bev); c.bevel_depth=bev; c.bevel_resolution=4; c.offset=-bev if bev else 0
    for P in polys:
        s=c.splines.new('POLY'); s.points.add(len(P)-1); s.use_cyclic_u=True
        for i,(x,y) in enumerate(P): s.points[i].co=(x,y,0,1)
    o=bpy.data.objects.new('e',c); col().link(o); c.materials.append(m); o.matrix_world=Matrix.Translation(l)@Matrix.Rotation(rot[2],4,'Z')@Matrix.Rotation(rot[1],4,'Y')@Matrix.Rotation(rot[0],4,'X')@Matrix.Rotation(pi/2,4,'X'); return o
def circ(r,x=0,y=0,n=64,a0=0): return [(x+r*math.cos(a0+2*pi*i/n),y+r*math.sin(a0+2*pi*i/n)) for i in range(n)]
def star(n,r,q,a0=pi/2): return [((r if i%2==0 else q)*math.cos(a0+pi*i/n),(r if i%2==0 else q)*math.sin(a0+pi*i/n)) for i in range(2*n)]
def rnd(w,h,r,x=0,y=0,n=10):
    P=[]
    for cx,cy,a in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,pi/2),(-w/2+r,-h/2+r,pi),(w/2-r,-h/2+r,1.5*pi)): P+=[(x+cx+r*math.cos(a+pi/2*i/n),y+cy+r*math.sin(a+pi/2*i/n)) for i in range(n+1)]
    return P
def grp(objs,l=(0,0,0),rot=(0,0,0),s=1):
    e=bpy.data.objects.new('E',None); col().link(e)
    for o in objs: 
        mw=o.matrix_world.copy(); o.parent=e
    e.location=l; e.rotation_euler=rot; e.scale=(s,)*3 if not isinstance(s,tuple) else s; return e
def since(k): return [o for o in list(col())[k:] if o.parent is None]
def cnt(): return len(col())
def font(b=True): return bpy.data.fonts.load(b if ':' in str(b) else HERE+'/fonts/'+('Inter-700.ttf' if b is True else b),check_existing=True)
ROUND='C:/Windows/Fonts/ARLRDBD.TTF'
def text(t,m,size=1,d=.3,bev=.03,l=(0,0,0),rot=(0,0,0),f=True,off=0,sp=1,conv=False):
    c=bpy.data.curves.new('T','FONT'); c.body=t; c.font=font(f); c.size=size; c.extrude=d/2; c.bevel_depth=bev; c.bevel_resolution=4; c.align_x='CENTER'; c.align_y='CENTER'; c.offset=off; c.space_character=sp; c.space_line=.82; o=bpy.data.objects.new('T',c); col().link(o); c.materials.append(m); o.location=l; o.rotation_euler=(pi/2+rot[0],rot[1],rot[2])
    if conv: bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.convert(target='MESH'); o=act(); o.select_set(False)
    return o
def cloth(o,frames,press=0,grav=1,mass=.3,bend=.4,stiff=20,coll=[],self_=True,shrink=0,pin=None):
    S=bpy.context.scene; c=o.modifiers.new('cl','CLOTH'); s=c.settings; s.quality=6; s.mass=mass; s.bending_stiffness=bend; s.tension_stiffness=s.compression_stiffness=s.shear_stiffness=stiff; s.effector_weights.gravity=grav; s.shrink_min=shrink
    if pin: s.vertex_group_mass=pin
    if press: s.use_pressure=True; s.uniform_pressure_force=press
    c.collision_settings.distance_min=.012; c.collision_settings.use_self_collision=self_; c.collision_settings.self_distance_min=.012
    for k in coll: k.modifiers.new('co','COLLISION'); k.collision.thickness_outer=.012; k.collision.cloth_friction=8
    S.frame_start=1; S.frame_end=frames; c.point_cache.frame_end=frames
    for f in range(1,frames+1): S.frame_set(f)
    return o
def puff(src,m,size=1.0,r=None,k=1.15):
    """turn a flat curve object (text or outline) into an inflated foil shape"""
    from mathutils import kdtree
    c=src.data; c.bevel_depth=0; c.extrude=.03*size; bpy.context.view_layer.objects.active=src; src.select_set(True); bpy.ops.object.convert(target='MESH'); o=act(); o.select_set(False); rm=o.modifiers.new('r','REMESH'); rm.mode='VOXEL'; rm.voxel_size=.016*size; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='r')
    pts=[v.co for v in o.data.vertices if abs(v.normal.z)<.6]; kd=kdtree.KDTree(len(pts)); [kd.insert((p.x,p.y,0),i) for i,p in enumerate(pts)]; kd.balance()
    D=[kd.find((v.co.x,v.co.y,0))[2] for v in o.data.vertices]; R=r or sorted(D)[int(len(D)*.985)]
    for v,d in zip(o.data.vertices,D): u=min(1,d/R); h=R*k*math.sqrt(max(0,1-(1-u)**2)); h*=1+.05*noise.noise((v.co.x*5/size,v.co.y*5/size,1)); v.co.z=math.copysign(h,v.co.z)
    sm_=o.modifiers.new('s','SMOOTH'); sm_.factor=.5; sm_.iterations=7; put(o,m); return sm(o)
def balloon(t,m,size=1.6,l=(0,0,0),rot=(0,0,0),press=5): o=text(t,m,size,0,0,off=.035*size,sp=1.12,f=ROUND if os.path.exists(ROUND) else True); puff(o,m,size); o.location=l; o.rotation_euler=(pi/2+rot[0],rot[1],rot[2]); return o
# ---------- things ----------
def o_text(P): o_balloon(P)
def o_balloon(P):
    for i,w in enumerate(P.arg.split('/')): balloon(w,P.a if i%2==0 else P.b,1.7,(0,i*-.1,-i*1.35),rot=(0,0,(.08,-.06)[i%2]))
def o_neon(P): # neon sign: letters as glowing tubes on a dark board
    import json
    t=P.arg or 'OPEN'; box(len(t)*.95+.8,.12,1.9,(0,.25,0),mat('#0c0c12',rough=.25,coat=1),.1); o=text(t,mat(P.ca,emit=9),1.4,0,0,f='Inter-400.ttf'); o.data.fill_mode='NONE'; o.data.bevel_depth=.03; o.data.extrude=0
    tube([(x,0,z) for x,z in rnd(len(t)*.95+.5,1.6,.3)],.028,mat(P.cb,emit=9),True)
def o_saber(P): tube([(0,0,-.6),(0,0,2.4)],.12,mat(P.ca,emit=9)); cyl(.15,1.1,(0,0,-1.2),mat('#c9c9cf',metal=1,rough=.2)); [tor(.155,.025,(0,0,-1.65+i*.12),mat('#111111',rough=.4)) for i in range(5)]
def o_car(P): # wedge supercar, side three quarter
    prof=[(-2.1,.28),(-2.12,.62),(-1.95,.86),(-1.1,.92),(-.45,1.22),(.3,1.2),(1.1,.78),(2.0,.52),(2.2,.36),(2.15,.22),(1.75,.2),(-1.8,.2)]
    ext([prof],1.75,P.a,.09); ext([[(-.98,.9),(-.42,1.17),(.28,1.15),(.95,.8)]],1.79,mat('#08080c',rough=.06,coat=1),.02); ext([[(-.5,1.2),(.34,1.18),(1.12,.765),(.98,.72)]],1.5,mat('#08080c',rough=.06,coat=1),.02,(0.02,0,.018))
    k=mat('#0d0d0f',rough=.6)
    for x in(-1.35,1.3):
        for y in(-.82,.82): cyl(.4,.32,(x,y,.36),k,(pi/2,0,0),.06); cyl(.26,.34,(x,y,.36),P.c,(pi/2,0,0),.03); [box(.05,.36,.46,(x,y,.36),k,.01,(0,i*pi/5,0)) for i in range(5)]
    box(.1,.5,.07,(2.12,-.5,.44),mat('#fff6d8',emit=5),.02); box(.1,.5,.07,(2.12,.5,.44),mat('#fff6d8',emit=5),.02); box(.05,1.5,.06,(-2.1,0,.68),mat('#ff1a10',emit=8),.02); box(.5,1.9,.05,(-1.9,0,1.08),P.a,.02); [box(.2,.05,.2,(-1.9,y,.97),P.a,.01) for y in(-.6,.6)]
def o_tail(P): # tail lights in the dark
    k=P.arg; R=mat('#ff0f0a',emit=14); H=mat('#ff5a3c',emit=26); dk=mat(P.ca,rough=.2,coat=1,metal=.3); box(5.4,.5,1.5,(0,.3,0),dk,.22); box(4.9,.1,.1,(0,.02,-.55),mat('#050506',rough=.3),.03); box(1.1,.1,.34,(0,0,-.12),mat('#0a0a0b',rough=.4),.04)
    for s in(-1,1):
        if k=='gtr': [(tor(r*.82,.05,(s*x,-.0,.14),R,(pi/2,0,0)),cyl(r*.5,.08,(s*x,0,.14),H,(pi/2,0,0))) for x,r in((2.1,.36),(1.28,.36))]
        elif k=='supra': [cyl(.22,.08,(s*x,0,.14),R if i else H,(pi/2,0,0)) for i,x in enumerate((2.35,1.83,1.31,.95)[:4])]
        elif k=='mustang': [box(.2,.1,.72,(s*(1.35+i*.36),0,.08),H if i==1 else R,.04) for i in range(3)]
        elif k=='e30': box(1.05,.1,.34,(s*1.9,0,.2),R,.03); box(.34,.1,.34,(s*2.28,0,-.16),mat('#ff8a1a',emit=10),.03); box(.6,.1,.3,(s*1.7,0,-.16),H,.03)
        else: box(1.5,.08,.08,(s*1.75,0,.3),H,.03); box(.08,.08,.5,(s*2.46,0,.08),H,.03)
    if k=='bar': box(4.6,.08,.09,(0,0,.3),H,.03)
def o_wheel(P):
    tor(1.1,.42,(0,0,0),bump(mat('#101012',rough=.65),40,.2),(pi/2,0,0)); cyl(.86,.5,(0,0,0),mat('#08080a',rough=.5),(pi/2,0,0)); tor(.84,.06,(0,-.3,0),P.a,(pi/2,0,0))
    for i in range(6): a=i*pi/3; box(.17,.16,.78,(math.sin(a)*.44,-.3,math.cos(a)*.44),P.a,.05,(0,a,0))
    cyl(.17,.3,(0,-.3,0),P.b,(pi/2,0,0),.04)
def o_road(P): # ribbon of road bending into the air
    n=160; v=[];f=[]
    def c(t): return Vector((1.5*math.sin(t*2.3*pi),3.2*(t-.5)*1.6,-1.3+2.9*t**1.6))
    for i in range(n+1):
        t=i/n; p=c(t); d=(c(min(1,t+.005))-c(max(0,t-.005))).normalized(); s=d.cross(Vector((0,0,1))).normalized(); w=.62
        for q in(-w,w): v.append(tuple(p+s*q))
    for i in range(n): f.append((2*i,2*i+1,2*i+3,2*i+2))
    o=mesh(v,f,P.a); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.12
    for i in range(3,n-4,12):
        a,b=c(i/n),c((i+5)/n); tube([tuple(a+(b-a)*k/4+Vector((0,0,.025))) for k in range(5)],.035,P.b)
def o_flag(P): # checkered cloth
    n=70; v=[];f=[];g=[]
    for j in range(n+1):
        for i in range(n+1): x=i/n*3.2; z=j/n*2.2; v.append((x,.22*math.sin(x*2.6+z*.7)*(.25+x/3.2)+.08*math.sin(x*6+z*3),z-.12*x+.06*math.sin(x*3)))
    for j in range(n):
        for i in range(n): k=j*(n+1)+i; f.append((k,k+1,k+n+2,k+n+1)); g.append((i*8//n+j*6//n)%2)
    o=mesh(v,f,P.a); o.data.materials.append(P.b)
    for p,q in zip(o.data.polygons,g): p.material_index=q
    sm(o); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.02; tube([(0,0,-2.4),(0,0,2.35)],.06,P.c); sph(.12,(0,0,2.4),P.c)
def o_cone(P): lathe([(0,2.1),(.1,2.1),(.16,2.02),(.62,.12),(.6,.1),(0,.1)],P.a); box(1.7,1.7,.14,(0,0,.05),P.a,.06); lathe([(.262,1.62),(.275,1.62),(.4,1.1),(.385,1.1)],P.b); lathe([(.44,.95),(.452,.95),(.53,.6),(.52,.6)],P.b)
def o_steer(P):
    tor(1.4,.13,(0,0,0),P.a,(pi/2,0,0)); cyl(.42,.2,(0,0,0),P.b,(pi/2,0,0),.06)
    for a in(0,pi*.72,-pi*.72): box(.3,.1,1.1,(math.sin(a+pi)*.82,0,math.cos(a+pi)*.82),P.b,.05,(0,a+pi,0))
    sph(.12,(0,-.12,0),P.c,(1,.5,1))
def o_gauge(P):
    cyl(1.6,.3,(0,.1,0),mat('#0b0b0e',rough=.3,coat=1),(pi/2,0,0),.08); tor(1.6,.09,(0,-.05,0),P.b,(pi/2,0,0))
    for i in range(41): a=-2.3+4.6*i/40; L=.28 if i%5==0 else .13; box(.035 if i%5==0 else .018,.03,L,(math.sin(a)*(1.42-L/2),-.08,math.cos(a)*(1.42-L/2)),mat(P.ca if i>31 else '#ffffff',emit=4),.004,(0,a,0))
    a=1.15; box(.05,.05,1.35,(math.sin(a)*.5,-.14,math.cos(a)*.5),mat(P.ca,emit=9),.015,(0,a,0)); cyl(.16,.14,(0,-.14,0),P.b,(pi/2,0,0),.04)
def o_sun(P): # slatted sun disc
    R=1.6
    for i in range(9):
        z0=-R+i*.36; h=.3-.018*i if i<5 else .4; z1=min(z0+(.1+.032*i if i<7 else .37),R); P1=[]
        for a,b in((z0,z1),): xs=[]
        n=14; L=[(math.sqrt(max(0,R*R-(a+(b-a)*k/n)**2)),a+(b-a)*k/n) for k in range(n+1)]; ext([L+[(-x,z) for x,z in L[::-1]]],.35,P.a,.02)
def o_palm(P):
    pts=[(.5*math.sin(t*1.3),0,t*2.6-1.6) for t in [i/24 for i in range(25)]]; tube(pts,.12,P.b,radii=[1.5-.7*i/24 for i in range(25)]); 
    for i in range(3,24,2): p=pts[i]; tor(.12*(1.5-.7*i/24),.022,p,P.b)
    top=Vector(pts[-1])
    for i in range(11):
        a=i/11*2*pi; L=1.35+.25*(i%3); n=16; v=[];f=[]
        for k in range(n+1):
            t=k/n; r=L*t; z=.55*math.sin(t*pi*.72)*1.1-1.05*t**2.2; w=.26*math.sin(pi*min(1,t*.94+.05))**.7; c=top+Vector((math.cos(a)*r,math.sin(a)*r,z)); s=Vector((-math.sin(a),math.cos(a),0)); v+=[tuple(c-s*w+Vector((0,0,-.14*w*4))),tuple(c),tuple(c+s*w+Vector((0,0,-.14*w*4)))]
        for k in range(n): q=3*k; f+=[(q,q+1,q+4,q+3),(q+1,q+2,q+5,q+4)]
        o=mesh(v,f,P.a); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.025
    for a in(.4,2.5,4.4): sph(.17,(top.x+.2*math.cos(a),.2*math.sin(a),top.z-.14),P.c)
def o_float(P): # pool ring
    n=10; 
    for i in range(n):
        a0=2*pi*i/n; k=14; tube([(1.15*math.cos(a0+2*pi/n*j/k),1.15*math.sin(a0+2*pi/n*j/k),0) for j in range(k+1)],.46,P.a if i%2 else P.b,res=16)
def o_umbrella(P):
    n=12; R=1.8; rows=14
    for s in range(n):
        v=[];f=[]
        for j in range(rows+1):
            t=j/rows; ph=t*1.25; 
            for i in range(9):
                u=i/8; a=2*pi*(s+u)/n; sag=1-.07*math.sin(pi*u)*t; r=R*math.sin(ph)/math.sin(1.25)*sag; v.append((r*math.cos(a),r*math.sin(a),1.15*math.cos(ph)-.06*math.sin(pi*u)*t))
        for j in range(rows):
            for i in range(8): k=j*9+i; f.append((k,k+1,k+10,k+9))
        o=mesh(v,f,P.a if s%2 else P.b); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.02
    tube([(0,0,1.3),(0,0,-1.35)]+[(.2-.2*math.cos(t),0,-1.35-.2*math.sin(t)) for t in [i*pi/12 for i in range(13)]],.045,P.c); sph(.08,(0,0,1.3),P.c)
def o_city(P): # block of towers with lit windows
    random.seed(P.seed); n=4; T=[[],[]]; W=[]
    for i in range(-n,n+1):
        for j in range(-n,n+1):
            h=random.uniform(.6,1.6)+2.6*math.exp(-(i*i+j*j)/5)*random.uniform(.5,1); T[random.random()>.85].append((.78,.78,h,(i,j,h/2)))
            for k in range(int(h/.26)):
                for q in range(3):
                    if random.random()<.45: W.append((.13,.02,.12,(i-.24+q*.24,j-.395,.2+k*.25)))
                    if random.random()<.45: W.append((.02,.13,.12,(i+.395,j-.24+q*.24,.2+k*.25)))
    boxes(T[0],P.a,.02); T[1] and boxes(T[1],P.b,.02); boxes(W,mat(P.cc,emit=5))
def o_moon(P):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7,radius=1.5); o=act(); random.seed(P.seed); C=[(Vector((random.gauss(0,1),random.gauss(0,1),random.gauss(0,1))).normalized(),random.uniform(.06,.36)**1.3*1.2) for _ in range(90)]
    for v in o.data.vertices:
        d=v.co.normalized(); h=.02*noise.fractal(d*3,1,2,4)
        for c,r in C:
            x=(d-c).length/r
            if x<1.35: h+=r*(.16*(x*x-1) if x<1 else .16*.35*(1.35-x)/.35*max(0,1))*.9+(.03*r if x<1.35 and x>.9 else 0)
        v.co=d*(1.5+h)
    put(sm(o),P.a)
def o_planet(P):
    sph(1.15,(0,0,0),P.a); R=[]
    for i,(r,w) in enumerate(((1.55,.1),(1.8,.14),(2.12,.06),(2.3,.05))): R.append(lathe([(r-w,-.012),(r+w,-.012),(r+w,.012),(r-w,.012),(r-w,-.012)],P.b if i%2==0 else P.c))
    grp(R,rot=(.35,.32,0))
def o_rocket(P):
    lathe([(0,2.0),(.1,1.9),(.36,1.35),(.5,.7),(.52,.1),(.42,-.6),(.34,-.8),(0,-.8)],P.a,ang=60); lathe([(0,2.02),(.11,1.92),(.375,1.35),(.36,1.33),(0,1.35)],P.b,ang=60); tor(.2,.05,(0,-.49,.6),P.b,(pi/2,0,0)); cyl(.2,.05,(0,-.48,.6),mat('#0b1a3a',rough=.05,coat=1),(pi/2,0,0))
    for i in range(3): a=i*2*pi/3+pi/6; o=ext([[(.3,-.1),(.95,-.75),(.95,-1.2),(.38,-.75)]],.1,P.b,.03); o.matrix_world=Matrix.Rotation(a,4,'Z')@o.matrix_world
    for r,L,c in((.3,1.3,P.cc),(.16,.85,'#fff1b8')): lathe([(0,-.8),(r*.7,-.85),(r,-1.1),(r*.6,-.8-L*.65),(0,-.8-L)],mat(c,emit=7),ang=80)
def o_ufo(P):
    lathe([(0,.28),(.7,.22),(1.5,.02),(1.62,-.06),(1.5,-.14),(.8,-.3),(0,-.34)],P.a,ang=70); lathe([(0,.95),(.3,.9),(.55,.68),(.68,.36),(.7,.2)],mat('#bff6ff',trans=1,rough=.02),ang=80); sph(.22,(0,0,.4),P.b)
    for i in range(14): a=i*2*pi/14; sph(.075,(1.3*math.cos(a),1.3*math.sin(a),-.0),mat(P.cc,emit=8))
    if P.arg!='nobeam': lathe([(.5,-.34),(1.5,-2.6)],mat(P.cc,emit=.9,trans=1,rough=1),ang=80)
def o_crt(P):
    box(2.4,1.5,2.0,(0,.2,0),P.a,.22); box(1.9,.1,1.5,(-.05,-.56,.08),mat('#0a0a0c',rough=.4),.14); cols=[P.cb,P.cc,'#ffffff',P.cb,P.cc,'#ffffff']
    if P.arg=='bars': [box(.29,.06,1.3,(-.9+i*.34,-.6,.08),mat((['#f5f5f5','#f6e51d','#20e3e0','#26d12a','#ef2be0','#f3221a'])[i],emit=1.6),.01) for i in range(6)]
    elif P.arg=='face': box(1.72,.06,1.32,(-.05,-.6,.08),mat(P.cb,emit=1.5),.12); [box(.12,.06,.34,(x,-.65,.25),mat('#0a0a0c'),.05) for x in(-.4,.3)]; tube([(-.45+.8*t-.0,-.65,-.18-.16*math.sin(pi*t)) for t in [i/14 for i in range(15)]],.045,mat('#0a0a0c'))
    else: box(1.72,.06,1.32,(-.05,-.6,.08),mat(P.cb,emit=2.2),.12); [box(1.72,.07,.02,(-.05,-.61,-.5+i*.1),mat('#0a0a0c'),0) for i in range(12)]
    for z in(-.0,-.3): cyl(.08,.1,(1.05,-.57,z),P.c,(pi/2,0,0))
    [tube([(0,.2,1.0),(s*.8,.2,2.0)],.025,P.c) for s in(-1,1)]; [sph(.06,(s*.8,.2,2.0),P.c) for s in(-1,1)]; [box(.2,.2,.3,(s*.85,0,-1.1),P.c,.05) for s in(-1,1)]
def o_arcade(P):
    side=[(-.75,-2),(.85,-2),(.85,2),(-.55,2),(-.75,1.75),(-.45,1.35),(-.28,.35),(-1.0,.05),(-1.0,-.2),(-.75,-.35)]
    for x in(-.85,.85): ext([side],.1,P.a,.02,(x,0,0),(0,0,pi/2))
    box(1.62,1.3,1.6,(0,.15,-1.2),P.b,.02); box(1.62,.9,2.2,(0,.4,.9),P.b,.02); box(1.5,.08,.95,(0,-.32,.87),mat(P.cc,emit=2.4),.03,(-.16,0,0)); box(1.6,.1,.36,(0,-.62,1.72),mat(P.ca,emit=3),.03,(.3,0,0)); box(1.62,.75,.08,(0,-.64,.16),P.b,.02,(.35,0,0)); cyl(.03,.3,(-.4,-.7,.32),mat('#dddddd',metal=1)); sph(.1,(-.4,-.7,.5),P.c); [cyl(.07,.06,(.1+i*.22,-.68,.22),P.c,(.35,0,0)) for i in range(3)]
def o_joystick(P): box(2.2,2.2,.7,(0,0,-.9),P.a,.16); cyl(.5,.14,(-.2,.1,-.5),P.b,bev=.05); tube([(-.2,.1,-.5),(-.02,.1,.75)],.1,mat('#d9d9de',metal=1,rough=.15)); sph(.45,(.02,.1,.95),P.c); cyl(.24,.2,(.72,-.6,-.5),P.c,bev=.07)
def o_cassette(P):
    ext([rnd(3.2,2.0,.14),circ(.26,-.68,.05),circ(.26,.68,.05)],.36,P.a,.04); ext([rnd(2.7,1.15,.1,0,.18),circ(.3,-.68,.05),circ(.3,.68,.05)],.4,P.b,.01); box(2.7,.41,.16,(0,0,.6),P.c,.01)
    for s in(-1,1): ext([circ(.25,s*.68,.05),circ(.14,s*.68,.05)],.3,mat('#f7f7f5',rough=.4),.02); [box(.05,.3,.07,(s*.68+.13*math.cos(a),0,.05+.13*math.sin(a)),mat('#f7f7f5'),.01,(0,-a,0)) for a in [i*pi/3 for i in range(6)]]
    ext([[(-1.05,-1.0),(-.9,-.62),(.9,-.62),(1.05,-1.0)]],.46,P.a,.03); [cyl(.05,.5,(x,0,-.84),mat('#222222'),(pi/2,0,0)) for x in(-.6,.6)]
def o_floppy(P): ext([[(-1.5,-1.5),(1.5,-1.5),(1.5,1.3),(1.3,1.5),(-1.5,1.5)]],.2,P.a,.04); box(1.7,.24,1.0,(.0,0,1.0),mat('#d6d8de',metal=1,rough=.25),.03); box(.42,.26,.72,(.45,0,1.02),P.a,.02); box(2.3,.22,1.45,(0,0,-.62),P.b,.03); [box(1.9,.23,.03,(0,0,-.2-i*.28),P.c,0) for i in range(4)]
def o_keycap(P):
    v=[]; 
    for s,z in((1.3,0),(1.22,.25),(.92,1.2)): v+=[(-s,-s*.98,z),(s,-s*.98,z),(s,s,z),(-s,s,z)]
    f=[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,9,8),(5,6,10,9),(6,7,11,10),(7,4,8,11),(8,9,10,11),(3,2,1,0)]; o=mesh(v,f,P.a); b=o.modifiers.new('b','BEVEL'); b.width=.14; b.segments=6; o.modifiers.new('w','WEIGHTED_NORMAL'); t=text(P.arg or 'esc',P.b,.75,.03,.004,(0,0,1.2)); t.rotation_euler=(0,0,0)
def o_cursor(P): ext([[(-.9,1.6),(-.9,-1.15),(-.28,-.55),(.12,-1.5),(.55,-1.32),(.15,-.38),(1.0,-.36)]],.5,P.a,.09)
def o_cd(P):
    ext([circ(1.6,n=160),circ(.22)],.05,mat('#f2f4f8',metal=1,rough=.14,film=420),.01); ext([circ(.5),circ(.22)],.06,P.a,.01)
def o_vinyl(P):
    for i in range(22): r=.62+i*.048; tor(r,.024,(0,0,0),mat('#0c0c0e',rough=.22,coat=1),(pi/2,0,0))
    ext([circ(1.7,n=160),circ(.04)],.06,mat('#0c0c0e',rough=.25,coat=1),.02); ext([circ(.58),circ(.04)],.09,P.a,.01); ext([circ(.3),circ(.26)],.095,P.b,.005)
def o_mic(P):
    m=mat('#c9ccd4',metal=1,rough=.25); sph(.62,(0,0,1.2),m); 
    for i in range(1,12): z=-.6+i*.1; r=math.sqrt(.3844-z*z) if abs(z)<.62 else 0; r and tor(r+.004,.014,(0,0,1.2+z),P.a)
    for i in range(16): a=i*pi/16; tor(.625,.012,(0,0,1.2),P.a,(pi/2,0,a))
    tor(.6,.07,(0,0,1.12),P.b); lathe([(.46,.78),(.44,.62),(.3,-1.9),(.24,-2.0),(0,-2.0)],P.b,ang=60); box(.14,.1,.4,(0,-.4,.1),P.c,.04)
def o_mic2(P): # vintage mic
    lathe([(0,1.5),(.45,1.42),(.62,1.1),(.66,.6),(.62,.1),(.45,-.25),(0,-.32)],P.a,ang=70); [box(.06,1.36,1.5,(x,0,.6),P.b,.03) for x in(-.48,-.24,0,.24,.48)]; box(1.4,1.4,.12,(0,0,.6),P.b,.04); tube([(0,0,-.3),(0,0,-1.6)],.09,P.b); lathe([(0,-1.5),(.7,-1.62),(.8,-1.75),(0,-1.75)],P.b,ang=60)
def o_boombox(P):
    box(3.6,.9,1.9,(0,0,0),P.a,.16)
    for s in(-1,1): cyl(.66,.1,(s*1.12,-.46,-.12),mat('#15151a',rough=.6),(pi/2,0,0)); tor(.66,.06,(s*1.12,-.48,-.12),P.b,(pi/2,0,0)); cyl(.6,.1,(s*1.12,-.44,-.12),mat('#15151a',rough=.6),(pi/2,0,0)); sph(.22,(s*1.12,-.48,-.12),P.b,(1,.5,1)); tor(.42,.02,(s*1.12,-.5,-.12),P.c,(pi/2,0,0))
    box(.8,.1,.55,(0,-.45,-.3),mat('#15151a',rough=.1,coat=1),.05); [box(.13,.1,.12,(-.32+i*.16,-.45,.18),P.c,.03) for i in range(5)]; box(3.2,.08,.22,(0,-.45,.7),P.b,.03); tube([(-1.5,0,.9),(-1.5,0,1.35),(-1.3,0,1.55),(1.3,0,1.55),(1.5,0,1.35),(1.5,0,.9)],.1,P.b); tube([(1.2,.3,.9),(2.1,.3,2.4)],.02,mat('#dddddd',metal=1))
def o_headphones(P):
    tube([(1.3*math.cos(a),0,.1+1.45*math.sin(a)) for a in [i*pi/40 for i in range(41)]],.1,P.a); tube([(1.22*math.cos(a),0,.12+1.36*math.sin(a)) for a in [.5+i*(pi-1)/40 for i in range(41)]],.17,P.b)
    for s in(-1,1): cyl(.62,.34,(s*1.3,0,-.25),P.a,(0,pi/2,0),.1); tor(.45,.17,(s*1.06,0,-.25),P.b,(0,pi/2,0)); cyl(.3,.36,(s*1.31,0,-.25),P.c,(0,pi/2,0),.04)
def o_phone(P): # handset
    tube([(-1.35,0,-.12),(-1.2,0,.18),(-.75,0,.42),(0,0,.5),(.75,0,.42),(1.2,0,.18),(1.35,0,-.12)],.24,P.a); [cyl(.48,.34,(s*1.4,0,-.22),P.a,(0,s*.28,0),.12,r2=.4) for s in(-1,1)]; tube([(1.4+.16*math.cos(i*.62)+i*.004,.16*math.sin(i*.62),-.5-i*.0085) for i in range(190)],.045,P.b)
def o_synth(P):
    box(4.2,1.5,.36,(0,0,0),P.a,.08)
    for i in range(15): box(.25,.85,.16,(-1.85+i*.265,-.28,.2),mat('#f7f4ea',rough=.2,coat=.6),.03)
    for i in range(14):
        if i%7 not in(2,6): box(.15,.52,.2,(-1.72+i*.265,-.1,.28),mat('#0d0d10',rough=.15,coat=1),.03)
    [cyl(.1,.16,(-1.85+i*.36,.48,.24),P.b if i%3 else P.c,bev=.03) for i in range(9)]; box(.6,.3,.05,(1.6,.48,.2),mat(P.cc,emit=3),.02)
def o_pads(P):
    box(3.1,3.1,.36,(0,0,0),P.a,.14); random.seed(P.seed)
    for i in range(4):
        for j in range(4): on=random.random()<.35; box(.58,.58,.2,(-1.02+i*.68,-1.02+j*.68,.2),mat(P.cb,emit=3) if on else P.c,.07)
def o_speaker(P):
    box(2.1,1.5,3.3,(0,0,0),P.a,.1)
    for z,R in((-.5,.82),(.98,.42)): tor(R,.07,(0,-.76,z),P.b,(pi/2,0,0)); cyl(R*.97,.06,(0,-.74,z),mat('#131317',rough=.6),(pi/2,0,0)); tor(R*.72,.07,(0,-.78,z),mat('#1d1d22',rough=.35),(pi/2,0,0)); sph(R*.34,(0,-.76,z),P.c,(1,.5,1))
def o_martini(P):
    g=mat('#ffffff',trans=1,rough=.01); lathe([(1.15,1.5),(1.18,1.5),(.07,.3),(.05,-1.2),(.12,-1.32),(.75,-1.42),(.75,-1.46),(0,-1.46)],g,ang=50); lathe([(0,1.2),(.88,1.2),(.06,.36),(0,.33)],mat(P.ca,trans=.5,rough=.02,emit=.25),ang=40); tube([(-1.1,-.1,1.75),(.35,0,.75)],.025,mat('#e8e8ee',metal=1)); sph(.17,(-.1,-.05,1.05),P.b); sph(.17,(-.42,-.07,1.27),P.b)
def o_coupe(P):
    g=mat('#ffffff',trans=1,rough=.01); lathe([(1.2,1.4),(1.23,1.4),(1.15,1.05),(.7,.72),(.07,.6),(.05,-1.2),(.12,-1.32),(.72,-1.42),(.72,-1.46),(0,-1.46)],g,ang=50); lathe([(0,1.22),(1.14,1.22),(1.06,1.02),(.6,.76),(0,.7)],mat(P.ca,trans=.4,rough=.02,emit=.3),ang=40); random.seed(3); [sph(random.uniform(.015,.05),(random.uniform(-.8,.8),random.uniform(-.8,.4),1.22+abs(random.gauss(0,.35))),mat('#fff3cf',trans=1,rough=0)) for _ in range(40)]
def o_bottle(P):
    lathe([(0,-1.8),(.55,-1.8),(.6,-1.72),(.6,.35),(.5,.75),(.2,1.15),(.18,1.75),(.22,1.76),(.22,1.88),(0,1.88)],mat(P.ca,trans=.85,rough=.03,coat=1),ang=45); lathe([(.612,-1.1),(.614,.1)],P.b); lathe([(0,2.05),(.2,2.05),(.21,1.8),(.2,1.8)],P.c); text(P.arg or 'VG',P.c,.5,.02,.004,(0,-.62,-.5))
def o_shots(P):
    g=mat('#ffffff',trans=1,rough=.01)
    for i in range(-2,3): x=i*.95; lathe([(.4,.75),(.42,.75),(.3,-.55),(0,-.55)],g,(x,0,0),ang=50); lathe([(0,.4 if i else .05),(.365,.4 if i else .05),(.275,-.36),(0,-.36)],mat(P.ca if i else P.cb,trans=.8,rough=.02),(x,0,0),ang=50)
def o_ice(P):
    random.seed(P.seed); [box(1.1,1.1,1.1,l,mat('#eaf7ff',trans=1,rough=.04,ior=1.31),.16,r) for l,r in(((-.65,0,-.5),(.1,.2,.4)),((.68,.1,-.5),(.0,-.2,1.0)),((.05,-.1,.5),(.5,.5,.2)))]; sph(.2,(.02,-.05,.52),P.a)
def o_pills(P):
    random.seed(P.seed)
    def cap(l,rot,s=1):
        k=cnt(); sph(.3,(0,0,.45),P.a); cyl(.3,.45,(0,0,.225),P.a,bev=0); cyl(.3,.45,(0,0,-.225),P.b,bev=0); sph(.3,(0,0,-.45),P.b); grp(since(k),l,rot,s)
    if P.arg=='one': cap((0,0,0),(0,.6,0),2)
    else:
        for i in range(9): a=i*2*pi/9; cap((1.5*math.cos(a),1.5*math.sin(a)*.0-.1*(i%2),1.5*math.sin(a)),(0,pi/2-a,0),.8)
def o_cig(P): # cigarette on ashtray
    lathe([(0,-.3),(1.3,-.3),(1.4,-.2),(1.42,.15),(1.25,.16),(1.15,-.1),(0,-.14)],P.a,ang=50); r=(0,pi/2-.22,.5); k=cnt(); cyl(.12,1.5,(0,0,.35),mat('#f9f7f2',rough=.7),bev=.01); cyl(.121,.6,(0,0,-.7),mat('#e2a04a',rough=.7),bev=.01); cyl(.115,.14,(0,0,1.16),mat('#ff4a12',emit=4),bev=.03); grp(since(k),(.45,-.1,.42),r)
    tube([(-.0+1.35+.12*math.sin(t*5)*t,.3+.1*math.sin(t*3),.75+t*1.9) for t in [i/60 for i in range(61)]],.05,mat('#ffffff',rough=1,emit=.15),radii=[.3+1.3*i/60*math.sin(pi*min(1,i/60*.9+.1)) for i in range(61)])
def leaflet(L,w,m,a,l=(0,0,0),teeth=9):
    P=[(0,0)]
    for s in(1,-1):
        rng=range(1,teeth*2+1) if s>0 else range(teeth*2,0,-1)
        for i in rng: t=i/(teeth*2); q=w*math.sin(pi*t**.8)*(1 if i%2 else .78); P.append((s*q,L*t-(0 if i%2 else .04)))
        if s>0: P.append((0,L*1.03))
    P=[(x*math.cos(a)+y*math.sin(a),-x*math.sin(a)+y*math.cos(a)) for x,y in P]; return ext([P],.06,m,0,l)
def o_leaf(P):
    for i,a in enumerate((0,.62,-.62,1.2,-1.2,1.85,-1.85)): leaflet((2.1,1.85,1.85,1.35,1.35,.8,.8)[i],(.27,.25,.25,.2,.2,.14,.14)[i],P.a,a,(0,-.02*i,0))
    tube([(0,0,0),(.03,0,-.5),(.1,0,-.95)],.045,P.a)
def o_mushroom(P):
    def one(l,s,t): k=cnt(); lathe([(0,-1.2),(.42,-1.2),(.45,-1.0),(.28,-.2),(.26,.4)],P.b,ang=60); lathe([(0,1.15),(.4,1.1),(.8,.88),(1.1,.45),(1.15,.2),(1.05,.12),(.3,.25),(0,.3)],P.a,ang=70); random.seed(5); [sph(.13+.06*(i%3),(1.0*math.sin(p)*math.cos(q),1.0*math.sin(p)*math.sin(q),.2+.93*math.cos(p)),P.c,(1,1,.5),(0,p,q)) for i,(p,q) in enumerate([(.15,0),(.65,-2.4),(.7,-1.1),(.75,.2),(.7,1.5),(1.12,-1.75),(1.1,-.5),(1.15,-2.9),(1.1,.9)])]; grp(since(k),l,t,s)
    one((0,0,0),1,(0,.08,0)); one((1.15,-.3,-.62),.5,(0,.25,0)); one((-1.05,.2,-.75),.38,(0,-.2,0))
def o_cherry(P):
    b=P.arg=='bomb'; [sph(.72,(x,0,z),P.a) for x,z in((-.75,-.8),(.8,-1.0))]; tube([(-.72,0,-.2),(-.5,0,.6),(.15,0,1.5)],.05,P.b); tube([(.75,0,-.4),(.6,0,.5),(.15,0,1.5)],.05,P.b)
    if b: [tube([(.15,0,1.5),(.15+.5*math.sin(a),0,1.5+.5*math.cos(a))],.03,mat(P.cc,emit=9),radii=[1,.2]) for a in [i*2*pi/11 for i in range(11)]]; sph(.12,(.15,0,1.5),mat('#fff3c4',emit=14))
    else: ext([[(0,0)]+[(1.2*t,.36*math.sin(pi*t)) for t in [i/12 for i in range(1,13)]]+[(1.2*t,-.36*math.sin(pi*t)) for t in [i/12 for i in range(11,0,-1)]]],.06,P.b,.02,(.15,0,1.5),(0,.4,0))
def fruit(l,s,m,dip=.28): return lathe([(0,.78-dip),(.12,.84-dip*.6),(.35,.95),(.75,.8),(1.0,.25),(.98,-.25),(.75,-.75),(.35,-.98),(0,-.9)],m,l,ang=80,sub=1)
def o_apple(P):
    o=fruit((0,0,0),1,P.a); tube([(0,0,.5),(.06,0,1.0),(.2,0,1.35)],.05,P.b); leaflet(.85,.22,P.c,1.1,(.1,0,1.05),teeth=14)
def o_citrus(P):
    o=sph(1.15,(0,0,0),bump(P.a,60,.25),(1,1,.92)); leaflet(.95,.26,P.b,.9,(.02,0,1.0),14); leaflet(.7,.2,P.b,-1.0,(.0,-.02,1.0),14); cyl(.07,.12,(0,0,1.08),P.b)
    ext([circ(1.0)],.2,P.c,.04,(1.7,-.5,-.1),(.0,0,.35)); [ext([[(.1*math.cos(a+.35),.1*math.sin(a+.35))]+[(.82*math.cos(a+.07+.55*t/6),.82*math.sin(a+.07+.55*t/6)) for t in range(7)]],.24,P.a,.04,(1.7,-.5,-.1),(0,0,.35)) for a in [i*2*pi/9 for i in range(9)]]
def o_peach(P):
    m=P.a; nt=m.node_tree; g=nt.nodes.new('ShaderNodeTexGradient'); tc=nt.nodes.new('ShaderNodeTexCoord'); r=nt.nodes.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].color=hexc(P.ca); e[1].color=hexc(P.cb); e[0].position=.1; e[1].position=.75; mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,.9,0); nt.links.new(tc.outputs['Generated'],mp.inputs[0]); nt.links.new(mp.outputs[0],g.inputs[0]); nt.links.new(g.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
    def one(l,s,rot):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=128,ring_count=96,radius=1); o=act()
        for v in o.data.vertices:
            x,y,z=v.co; a=math.atan2(x,-y); c=math.exp(-(a/.3)**2)*(1-.0*z); d=math.sqrt(x*x+y*y); k=1-.2*c*min(1,d*1.4); top=math.exp(-(d/.35)**2); v.co=(x*k*1.04,y*k,(z*.96+(.13*(z>0)*-top)+(-.12*top*(z<0)))*(1-.03*c))
        put(sm(o),m); q=leaflet(.9,.26,P.c,1.0,(0,0,.85),14); t=tube([(0,0,.7),(.03,0,1.05)],.05,P.c); grp([o,q,t],l,rot,s)
    if P.arg=='two': one((-.85,0,0),1,(0,0,.1)); one((1.05,.15,-.12),.88,(0,.15,-.35))
    else: one((0,0,0),1.2,(0,.06,.15))
def o_friedegg(P):
    random.seed(4); R=[1.6+.22*math.sin(3*a+1)+.16*math.sin(5*a)+.07*math.sin(9*a+2) for a in [i*2*pi/160 for i in range(160)]]; v=[(0,0,.16)];f=[]
    for j in range(1,13):
        for i in range(160): t=j/12; a=i*2*pi/160; r=R[i]*t; v.append((r*math.cos(a),r*math.sin(a),.16*math.cos(pi/2*t**3)+.04*math.sin(a*4+r*3)*t*(1-t)))
    f+=[(0,1+i,1+(i+1)%160) for i in range(160)]; f+=[(1+(j-1)*160+i,1+j*160+i,1+j*160+(i+1)%160,1+(j-1)*160+(i+1)%160) for j in range(1,12) for i in range(160)]; mesh(v,f,P.b); sph(.6,(.1,-.05,.16),P.a,(1,1,.55))
def o_popsicle(P): ext([rnd(1.5,2.6,.7)],.6,P.a,.16,(0,0,.5)); ext([rnd(1.5,1.2,.02,0,-.7)],.62,P.b,.14,(0,0,.5)); ext([rnd(.4,1.5,.18)],.14,mat('#e9c58e',rough=.7),.03,(0,0,-1.4)); [ext([rnd(.16,1.9,.08,x,.05)],.1,P.a,.04,(0,-.28,.5)) for x in(-.3,.3)]
def o_lollipop(P):
    for k,m in((0,P.a),(pi,P.b)): tube([((.05+.175*t)*math.cos(2*pi*t+k)*1.0,0,(.05+.175*t)*math.sin(2*pi*t+k)+.8) for t in [i/60*6 for i in range(5,61*1)]] ,.17,m) if False else tube([((.04+.2*t)*math.cos(2*pi*t+k),0,(.04+.2*t)*math.sin(2*pi*t+k)+.8) for t in [i/300*5.2 for i in range(301)]],.1,m)
    cyl(.07,2.4,(0,.02,-1.3),mat('#fbf8f0',rough=.5))
def o_melon(P): A=[(1.6*math.cos(a),-1.6*math.sin(a)) for a in [i*pi/40 for i in range(41)]]; q=lambda r:[(x*r,z*r) for x,z in A]; ext([q(1)],.7,P.a,.05); ext([q(.9)],.73,mat('#f5f7dc',rough=.5),.02); ext([q(.84)],.76,P.b,.03); [sph(.075,(r*math.cos(a),-.39,-r*math.sin(a)),mat('#120c0c',rough=.2,coat=1),(.7,.4,1.2)) for r,a in((.5,.6),(.55,1.5),(.5,2.5),(.98,.45),(1.05,1.05),(1.0,1.75),(1.02,2.35),(1.0,2.8))]
def heart(s=1,n=80): return [(s*1.0*math.sin(t)**3,s*(.8125*math.cos(t)-.3125*math.cos(2*t)-.125*math.cos(3*t)-.0625*math.cos(4*t))) for t in [2*pi*i/n for i in range(n)]]
def o_heart(P):
    o=ext([heart(1.5)],.1,P.a,0); o.data.dimensions='2D'; puff(o,P.a,1.5,k=.8)
    if P.arg!='plain': tube([(.06*math.sin(i*.25),0,-1.45-i*.035) for i in range(60)],.018,P.b)
def o_rose(P):
    random.seed(2); ga=2.39996
    for k in range(34):
        r=.07+.03*k**.98; h=.75-.017*k; a=k*ga; w=.26+.012*k; o_=.15+.024*k; v=[];f=[]
        for j in range(9):
            t=j/8
            for i in range(9): u=(i/8-.5)*2; th=u*w/(r+.12)*1.5; th=max(-1.4,min(1.4,th)); R=r+o_*.55*t**1.6+.1*u*u*t*(k/34); z=h-.55+.75*t-.22*u*u*t-.14*t**3*(k/22); v.append((R*math.cos(a+th),R*math.sin(a+th),z))
        for j in range(8):
            for i in range(8): q=j*9+i; f.append((q,q+1,q+10,q+9))
        o=mesh(v,f,P.a); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.02; u=o.modifiers.new('u','SUBSURF'); u.levels=u.render_levels=1
    tube([(0,0,.2),(.04,0,-.9),(.18,0,-2.3)],.06,P.b); leaflet(.95,.3,P.b,1.2,(.06,0,-1.1),8); leaflet(.8,.26,P.b,-1.2,(.08,0,-1.5),8)
def o_daisy(P):
    n=int(P.arg or 14)
    for i in range(n): a=i*2*pi/n; o=sph(.62,(1.05*math.cos(a),-.04*(i%2),1.05*math.sin(a)),P.a,(1,.16,.36),(0,-a,0))
    sph(.5,(0,-.08,0),bump(P.b,30,.5),(1,.5,1)); 
    if P.c: tube([(0,.1,0),(.06,.1,-1.6),(.3,.1,-3.0)],.07,P.c)
def o_lotus(P):
    for ring,(n,t,L,m) in enumerate(((10,1.25,1.5,P.a),(9,.85,1.4,P.b),(7,.45,1.25,P.a),(4,.15,1.0,P.b))):
        for i in range(n):
            a=2*pi*(i+ring*.5)/n; v=[];f=[]
            for j in range(13):
                s=j/12; w=.36*math.sin(pi*s**.75)**.8; b=t*(.35+.65*s)
                r=.18+L*s*math.sin(b); z=L*s*math.cos(b)*1.0
                for q in range(7): u=(q/6-.5)*2; v.append(((r-.16*u*u*w*2)*math.cos(a)-u*w*math.sin(a),(r-.16*u*u*w*2)*math.sin(a)+u*w*math.cos(a),z+.2*u*u*w))
            for j in range(12):
                for q in range(6): k=j*7+q; f.append((k,k+1,k+8,k+7))
            o=mesh(v,f,m); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.03; u=o.modifiers.new('u','SUBSURF'); u.levels=u.render_levels=1
    sph(.28,(0,0,.3),P.c)
def o_ring(P):
    tor(1.05,.11,(0,0,-.5),P.a,(pi/2,0,0)); o=gem(.62,P.cb); o.location=(0,0,1.02); [tube([(.16*math.cos(a),.16*math.sin(a),.5),(.5*math.cos(a),.5*math.sin(a),1.1)],.04,P.a) for a in(.8,2.35,3.9,5.5)]
def gem(R,c):
    n=8; T=[(R*.56*math.cos(2*pi*i/n),R*.56*math.sin(2*pi*i/n),R*.34) for i in range(n)]; G=[(R*math.cos(2*pi*(i+.5)/n),R*math.sin(2*pi*(i+.5)/n),R*.06) for i in range(n)]; U=[(R*.84*math.cos(2*pi*i/n)*1.0,R*.84*math.sin(2*pi*i/n),R*.2) for i in range(n)]; B=[(0,0,-R*.86)]; v=T+U+G+B; f=[tuple(range(n))]
    for i in range(n): j=(i+1)%n; f+=[(i,n+i,2*n+i),(i,2*n+i,j),(j,2*n+i,n+j),(n+i,2*n+(i-1)%n,2*n+i),(2*n+i,2*n+(i-1)%n,3*n)]
    o=mesh(v,f,mat(c,trans=1,rough=0,ior=2.0),False); return o
def o_gem(P): o=gem(1.6,P.ca); o.rotation_euler=(.12,.1,.2)
def o_chain(P):
    n=int(P.arg or 7)
    def link(l,rot,m):
        p=[(.34*math.cos(a)+(.0),.0,(.36 if math.sin(a)>=0 else -.36)+.34*math.sin(a)) for a in [i*2*pi/60 for i in range(60)]]; o=tube(p,.13,m,True); o.location=l; o.rotation_euler=rot; return o
    for i in range(n): link(((i-(n-1)/2)*.98,.0,.12*math.sin(i*1.3)),(pi/2*(i%2),pi/2,0),P.b if i==n//2 and P.arg2 else P.a)
def o_chainbreak(P):
    k=cnt(); P.arg='4'; P.arg2=''; o_chain(P); grp(since(k),(-1.7,0,-.6),(0,.5,0)); k=cnt(); o_chain(P); grp(since(k),(1.7,0,.7),(0,.5,.4)); [tube([(.0,0,.05),(.5*math.cos(a),0,.05+.5*math.sin(a))],.03,P.b,radii=[1,.2]) for a in [i*pi/5 for i in range(10)]]
def o_crown(P):
    n=5; R=1.2; v=[];f=[];N_=120
    for i in range(N_): a=2*pi*i/N_; u=(i*n/N_)%1; h=.55+.95*(1-abs(2*u-1))**1.15; fl=1+.16*h; v+=[(R*math.cos(a),R*math.sin(a),-.6),(R*fl*math.cos(a),R*fl*math.sin(a),-.6+h)]
    for i in range(N_): j=(i+1)%N_; f.append((2*i,2*j,2*j+1,2*i+1))
    o=mesh(v,f,P.a); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.08; b=o.modifiers.new('b','BEVEL'); b.width=.02; b.segments=3
    tor(R+.02,.1,(0,0,-.58),P.a); [sph(.15,(R*1.25*math.cos(a),R*1.25*math.sin(a),1.02),P.b) for a in [2*pi*(i+.5)/n for i in range(n)]]; [sph(.12,((R+.04)*math.cos(a),(R+.04)*math.sin(a),-.3),P.c if i%2 else P.b,(1,1,1.2)) for i,a in enumerate([2*pi*i/10 for i in range(10)])]
def o_coins(P):
    random.seed(P.seed)
    for s,(x,y,n) in enumerate(((-.95,.1,7),(.2,.2,12),(1.3,0,4))):
        for i in range(n): cyl(.52,.13,(x+random.uniform(-.04,.04),y+random.uniform(-.04,.04),-1.5+i*.14),P.a,(0,0,random.random()),.025); tor(.42,.018,(x,y,-1.43+i*.14),P.a)
    cyl(.52,.13,(.3,-.75,-.95),P.a,(pi/2,0,.3),.025); text('$',P.b,.7,.06,.01,(.3,-.82,-.95),(0,0,.3))
def o_cash(P): # banknote roll with band
    tube([((.1+.032*t)*math.cos(t*2*pi),(.1+.032*t)*math.sin(t*2*pi),0) for t in [i/60 for i in range(60*14)]],.0,P.a) if False else None
    n=600; v=[];f=[]
    for i in range(n): t=i/60; r=.12+.052*t; a=t*2*pi; v+=[(r*math.cos(a),r*math.sin(a),-1.35),(r*math.cos(a),r*math.sin(a),1.35)]
    f=[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n-1)]; o=mesh(v,f,P.a); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.02; R=.12+.052*10; tor(R+.03,.06,(0,0,.15),P.b,s=(1,1,2)); text('$',P.b,.9,.03,.005,(0,-R-.03,-.7))
    e=grp(since(0) if False else [x for x in col() if x.parent is None and x.type in('MESH','CURVE','FONT')],(0,0,0),(0,.75,.3))
def o_dice(P):
    def die(l,rot,s,m,q):
        k=cnt(); box(1.5,1.5,1.5,(0,0,0),m,.22); 
        F={1:[(0,0)],2:[(-.4,-.4),(.4,.4)],3:[(-.42,-.42),(0,0),(.42,.42)],5:[(-.42,-.42),(.42,.42),(0,0),(-.42,.42),(.42,-.42)],6:[(-.4,-.45),(-.4,0),(-.4,.45),(.4,-.45),(.4,0),(.4,.45)]}
        for a,b in F[q[0]]: sph(.15,(a,-.74,b),P.b,(1,.35,1))
        for a,b in F[q[1]]: sph(.15,(a,b,.74),P.b,(1,1,.35))
        for a,b in F[q[2]]: sph(.15,(.74,a,b),P.b,(.35,1,1))
        grp(since(k),l,rot,s)
    die((-.75,0,0),(.0,0,.5),1,P.a,(5,6,1)); die((1.05,-.5,.15),(.5,.4,.2),.8,P.c,(2,3,6))
def o_cards(P):
    for i in range(5):
        a=-.62+i*.31; k=cnt(); ext([rnd(1.5,2.15,.12)],.035,mat('#fbf7ee',rough=.35,coat=.5),.008,(0,0,1.1)); ext([rnd(1.26,1.9,.08),rnd(1.2,1.84,.07)],.045,P.a if i%2 else P.b,.004,(0,0,1.1)); m=P.a if i%2 else P.b
        if i==2: ext([star(5,.42,.18)],.05,m,.006,(0,0,1.1))
        elif i%2: ext([heart(.36)],.05,m,.006,(0,0,1.1))
        else: ext([[(0,.5),(.34,0),(0,-.5),(-.34,0)]],.05,m,.006,(0,0,1.1))
        grp(since(k),(0,-.05*i,-1.1),(0,a,0))
def o_queen(P): lathe([(0,-1.8),(.85,-1.8),(.9,-1.65),(.82,-1.5),(.62,-1.4),(.6,-1.3),(.4,-1.0),(.27,-.2),(.3,.35),(.5,.45),(.5,.55),(.32,.6),(.34,.72),(.5,1.35),(.42,1.32),(0,1.3)],P.a,ang=50); [sph(.1,(.48*math.cos(a),.48*math.sin(a),1.4),P.a) for a in [i*2*pi/9 for i in range(9)]]; sph(.17,(0,0,1.5),P.b)
def o_king(P): lathe([(0,-1.8),(.85,-1.8),(.9,-1.65),(.82,-1.5),(.62,-1.4),(.6,-1.3),(.4,-1.0),(.27,-.2),(.3,.35),(.5,.45),(.5,.55),(.32,.6),(.34,.72),(.52,1.3),(.45,1.4),(0,1.5)],P.a,ang=50); box(.14,.14,.5,(0,0,1.75),P.b,.03); box(.4,.14,.14,(0,0,1.8),P.b,.03)
def o_pawns(P): 
    for i in range(3): lathe([(0,-1.1),(.6,-1.1),(.62,-.95),(.45,-.8),(.25,-.3),(.22,.2),(.36,.27),(.36,.34),(.2,.4)],P.a if i!=1 else P.b,((i-1)*1.25,0,0),ang=50); sph(.36,((i-1)*1.25,0,.62),P.a if i!=1 else P.b)
def o_trophy(P): lathe([(.95,1.4),(1.0,1.4),(.98,1.0),(.75,.3),(.3,-.1),(.14,-.3),(.14,-.7),(.3,-.85),(.65,-.95),(.65,-1.05),(0,-1.05)],P.a,ang=50); lathe([(0,1.3),(.92,1.35)],P.a); [tube([(s*.92,0,1.15),(s*1.4,0,1.2),(s*1.5,0,.75),(s*1.2,0,.3),(s*.68,0,.2)],.08,P.a,res=8) for s in(-1,1)]; box(1.4,1.4,.6,(0,0,-1.35),P.b,.05); ext([star(5,.4,.17)],.1,P.b,.02,(0,-.88,.75),(-.2,0,0))
def o_bell(P): lathe([(0,1.35),(.3,1.3),(.5,1.05),(.6,.4),(.75,-.4),(1.1,-.95),(1.2,-1.15),(1.1,-1.2),(.95,-1.05),(0,.9)],P.a,ang=60); tor(.22,.07,(0,0,1.5),P.a,(pi/2,0,0)); sph(.24,(0,0,-1.2),P.b); [tor(r,.025,(0,0,z),P.a) for r,z in((.62,.35),(.645,.2),(.9,-.68))]
def o_cowbell(P):
    n=int(P.arg or 1)
    for q in range(n):
        k=cnt(); v=[]
        for (w,d,z) in((.62,.38,1.1),(1.05,.72,-1.1)): v+=[(-w,-d,z),(w,-d,z),(w,d,z),(-w,d,z)]
        o=mesh(v,[(0,1,2,3),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],P.a if q%2==0 else P.b); b=o.modifiers.new('b','BEVEL'); b.width=.12; b.segments=5; b.limit_method='ANGLE'; s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.07; o.modifiers.new('w','WEIGHTED_NORMAL'); tube([(-.3,0,1.1),(-.3,0,1.42),(.3,0,1.42),(.3,0,1.1)],.08,P.a if q%2==0 else P.b); sph(.07,(0,-.5,.75),P.c); grp(since(k),((q-(n-1)/2)*1.75,-.1*q,.0),(.06,(.22,-.2,.15)[q%3],.3*(q%2)),1 if n==1 else .9)
def o_candle(P):
    n=int(P.arg or 1); H=[1.7,1.1,1.4,.8,1.25][:n]
    for i,h in enumerate(H): x=(i-(n-1)/2)*.95; lathe([(0,h),(.26,h+.02),(.36,h+.06),(.38,h-.04),(.38,-1.2),(0,-1.2)],P.a,(x,0,0),ang=70); tube([(x,0,h),(x+.02,0,h+.22)],.022,mat('#1b1411')); lathe([(0,0),(.09,.06),(.12,.2),(.06,.45),(0,.62)],mat('#ffb54a',emit=9),(x+.02,0,h+.16),ang=90); lathe([(0,0),(.04,.05),(.05,.14),(0,.3)],mat('#fff4d2',emit=18),(x+.02,-.08,h+.18),ang=90)
def o_hourglass(P): lathe([(.0,-1.3),(.75,-1.3),(.85,-1.0),(.6,-.4),(.09,0),(.6,.4),(.85,1.0),(.75,1.3),(0,1.3)],mat('#ffffff',trans=1,rough=.01),ang=70); lathe([(0,.5),(.6,.5),(.45,.28),(.05,0),(0,0)],P.b,ang=60); lathe([(0,-.5),(.12,-.62),(.72,-1.1),(.7,-1.26),(0,-1.26)],P.b,ang=60); tube([(0,0,0),(0,0,-.6)],.02,P.b); [cyl(1.05,.18,(0,0,z),P.a,bev=.05) for z in(-1.42,1.42)]; [tube([(.9*math.cos(a),.9*math.sin(a),-1.4),(.9*math.cos(a),.9*math.sin(a),1.4)],.06,P.a) for a in(.5,2.6,4.7)]
def o_clock(P): # arg h:m
    h,m=map(int,(P.arg or '10:10').split(':')); cyl(1.5,.5,(0,.1,0),P.a,(pi/2,0,0),.14); cyl(1.28,.06,(0,-.16,0),P.b,(pi/2,0,0)); [box(.05 if i%3 else .1,.04,.26 if i%3==0 else .15,(1.08*math.sin(i*pi/6),-.2,1.08*math.cos(i*pi/6)),P.c,.01,(0,i*pi/6,0)) for i in range(12)]
    for a,L,w in((2*pi*(h%12+m/60)/12,.68,.1),(2*pi*m/60,1.0,.06)): box(w,.05,L,(math.sin(a)*L*.42,-.24,math.cos(a)*L*.42),P.c,.02,(0,a,0))
    cyl(.09,.12,(0,-.25,0),P.c,(pi/2,0,0)); [(sph(.42,(s*.85,.1,1.5),P.a,(1,1,.75),(0,s*.5,0)),tube([(s*.9,.1,-1.2),(s*1.25,.1,-1.75)],.1,P.a)) for s in(-1,1)]; tube([(-.75,.1,1.85),(0,.1,2.15),(.75,.1,1.85)],.05,P.a)
def o_match(P):
    n=int(P.arg or 1)
    for i in range(n): x=(i-(n-1)/2)*.62; box(.17,.17,3.0,(x,0,-.5),mat('#ecd0a0',rough=.8),.02); sph(.2,(x,0,1.1),P.a if i==0 or n==1 else P.b,(1,1,1.35))
    flame((-(n-1)/2*.62,0,1.1),1.1)
def flame(l,s,c1='#ff5a12',c2='#ffc23d',c3='#fff3c9'):
    k=cnt(); lathe([(0,-.3),(.3,-.15),(.46,.15),(.4,.55),(.2,1.05),(.07,1.5),(0,1.8)],mat(c1,emit=3.4),ang=90); lathe([(0,-.2),(.2,-.1),(.31,.14),(.24,.5),(.08,.95),(0,1.15)],mat(c2,emit=6),(0,-.3,0),ang=90); lathe([(0,-.1),(.13,0),(.18,.15),(.1,.45),(0,.65)],mat(c3,emit=10),(0,-.5,0),ang=90); return grp(since(k),l,(0,.06,0),s)
def o_flame(P): flame((0,0,-.8),1.6,P.ca,P.cb,'#fff3c9')
def o_bomb(P): sph(1.25,(0,0,-.3),P.a); cyl(.36,.34,(.35,0,1.0),P.a,(0,.32,0),.05); p=[(.4,0,1.1),(.55,0,1.5),(.85,0,1.75),(1.2,0,1.7),(1.4,0,1.95)]; tube(p,.05,mat('#d9b98a',rough=.9)); [tube([p[-1],(1.4+.45*math.cos(a),0,1.95+.45*math.sin(a))],.03,mat('#ffc23d',emit=9),radii=[1,.15]) for a in [i*2*pi/11 for i in range(11)]]; sph(.11,p[-1],mat('#fff3c9',emit=14))
def o_barrel(P):
    lathe([(0,-1.5),(1.05,-1.5),(1.05,-.55),(1.12,-.5),(1.05,-.45),(1.05,.45),(1.12,.5),(1.05,.55),(1.05,1.5),(0,1.44)],P.a,ang=30); [tor(1.05,.05,(0,0,z),P.a) for z in(-1.5,1.5)]
    k=cnt(); cyl(.1,.06,(0,0,0),P.b,(pi/2,0,0),.01); [ext([[(r*math.cos(a+t),r*math.sin(a+t)) for r,t in [(.17,-pi/6+i*pi/18) for i in range(7)]+[(.55,pi/6-i*pi/18) for i in range(7)]]],.06,P.b,.01) for a in(pi/2,pi/2+2*pi/3,pi/2-2*pi/3)]; grp(since(k),(0,-1.08,0))
def o_katana(P):
    n=40; 
    def c(t): return (.16*math.sin(pi*t*.5)**2*-1,3.0*t)
    L=[c(i/n) for i in range(n+1)]; e=[(x-.1*(1-(i/n)**14),z) for i,(x,z) in enumerate(L)]; w=[(x+.1,z-.0) for x,z in L]; ext([e+w[:-1][::-1]],.05,mat('#eef1f6',metal=1,rough=.34),.018)
    cyl(.34,.07,(0,0,-.02),P.b,bev=.02); cyl(.1,1.15,(0,0,-.62),P.a,bev=.03); [box(.05,.22,.2,(0,0,-.2-i*.17),P.c,.01,(0,pi/4,0)) for i in range(6)]; sph(.115,(0,0,-1.2),P.b)
def o_katanas(P):
    for i,a in enumerate((-.62,0,.62)): k=cnt(); o_katana(P); grp(since(k),(0,-.2*i,-.4),(0,a,0))
def o_katanasun(P): cyl(1.35,.1,(0,.5,.4),P.a,(pi/2,0,0),.02); k=cnt(); o_katana(P); grp(since(k),(-1.1,0,-.9),(0,.7,0))
def o_shuriken(P):
    n=int(P.arg or 4); pts=star(n,1.6,.42); ext([pts,circ(.24)],.16,P.a,.05)
def o_kunai(P): v=[(0,0,2.0),(-.42,0,.55),(0,-.13,.5),(.42,0,.55),(0,.13,.5),(0,0,-.05)]; mesh(v,[(0,1,2),(0,2,3),(0,3,4),(0,4,1),(5,2,1),(5,3,2),(5,4,3),(5,1,4)],P.a,False); cyl(.09,1.1,(0,0,-.55),P.b,bev=.02); tor(.22,.06,(0,0,-1.3),P.a,(pi/2,0,0)); [tube([(-1.5+.25*i,-.2,1.6-.1*i),(-1.2+.25*i,-.2,.9),(-1.35+.25*i,-.2,.85),(-.95+.25*i,-.2,-.1)],.03,mat(P.cc,emit=9),raw=True) for i in(0,)] 
def o_torii(P):
    [cyl(.17,2.9,(s*1.05,0,-.3),P.a,(0,-s*.04,0),.02) for s in(-1,1)]; [cyl(.23,.3,(s*1.11,0,-1.65),P.b,bev=.03) for s in(-1,1)]; box(2.7,.2,.2,(0,0,.55),P.a,.03); box(.16,.2,.4,(0,0,.86),P.a,.02)
    for z,h,w,m in((1.16,.2,1.75,P.a),(1.36,.16,1.95,P.b)): up=[(x,z+.16*(abs(x)/w)**3*1.6) for x in [w*(i/20-1) for i in range(41)]]; ext([up+[(x,zz+h) for x,zz in up[::-1]]],.4,m,.03)
def o_lantern(P):
    n=9; prof=[]
    for i in range(n*8+1): t=i/(n*8); z=-1.2+2.4*t; prof.append(((.62+.5*math.sin(pi*t)**.8)*(1-.035*abs(math.sin(pi*i/8))**.5*-1*-1),z))
    lathe(prof,mat(P.ca,emit=1.3,rough=.6,coat=.2),ang=100); [cyl(.62,.22,(0,0,z),P.b,bev=.03) for z in(-1.28,1.28)]; tube([(0,0,1.3),(0,0,2.2)],.025,P.b); [tube([(x,0,-1.4),(x*1.2,0,-2.1)],.02,P.c) for x in(-.12,-.04,.04,.12)]
def o_fan(P): # folding fan
    n=22; a0=-1.25; a1=1.25; v=[];f=[]
    for i in range(n*2+1): a=a0+(a1-a0)*i/(n*2); d=-.07*(i%2); v+=[(.75*math.sin(a),d,.75*math.cos(a)),(2.1*math.sin(a),d,2.1*math.cos(a))]
    o=mesh(v,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n*2)],P.a,False); o.data.materials.append(P.b)
    for i,p in enumerate(o.data.polygons): p.material_index=1 if (abs(i-n)<5) and P.arg=='sun' else 0
    s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.02; [box(.06,.03,.95,(.42*math.sin(a),-.02,.42*math.cos(a)),P.c,.01,(0,a,0)) for a in [a0+(a1-a0)*i/n for i in range(n+1)]]; [box(.1,.06,2.15,(1.05*math.sin(a),-.05,1.05*math.cos(a)),P.c,.02,(0,a,0)) for a in(a0,a1)]; cyl(.09,.2,(0,0,0),P.b,(pi/2,0,0)); P.arg=='sun' and ext([circ(.45)],.02,P.b,.004,(0,-.12,1.42))
def o_strawhat(P): m=bump(P.a,90,.5); lathe([(0,.85),(.35,.82),(.68,.62),(.8,.2),(.82,.0),(1.3,-.08),(1.8,-.02),(1.85,.02),(1.8,.04),(1.3,-.02),(.84,.04)],m,ang=80); [tor(r,.02,(0,0,-.05+.02*(r>1.5)),m) for r in(1.0,1.15,1.3,1.45,1.6,1.75)]; lathe([(.83,.02),(.85,.03),(.8,.34),(.77,.34)],P.b)
def o_boat(P): # paper boat
    v=[(-2.0,0,.35),(2.0,0,.35),(-1.1,0,-.75),(1.1,0,-.75),(0,-.75,-.1),(0,.75,-.1),(0,0,1.35),(-1.0,-.02,-.1),(1.0,-.02,-.1)]; f=[(0,2,4),(2,3,4),(3,1,4),(0,5,2),(2,5,3),(3,5,1),(7,8,6)]; o=mesh(v,f,P.a,False); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.035
    k=cnt(); o=mesh([(-.95,-.1,.0),(0,-.28,-.05),(0,0,1.36),(.95,-.1,.0),(0,.28,-.05)],[(0,1,2),(1,3,2),(3,4,2),(4,0,2)],P.b if P.arg else P.a,False); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.03
def o_chest(P): box(2.6,1.5,1.0,(0,0,-.5),P.a,.05); k=cnt(); A=[(.75*math.cos(a),.75*math.sin(a)) for a in [i*pi/24 for i in range(25)]]; ext([A],2.6,P.a,.04,(0,0,0),(0,0,pi/2)); [ext([[(x*1.04,z*1.04) for x,z in A]],.2,P.b,.02,(y,0,0),(0,0,pi/2)) for y in(-1.05,0,1.05)]; grp(since(k),(0,.35,.15),(-.75,0,0)); [box(.2,1.56,1.04,(x,0,-.5),P.b,.02) for x in(-1.05,0,1.05)]; box(.5,.14,.5,(0,-.78,-.15),P.b,.06); random.seed(1); [cyl(.2,.06,(random.uniform(-1.1,1.1),random.uniform(-.6,.4),.05+random.uniform(0,.22)),P.c,(random.uniform(-.7,.7),random.uniform(-.7,.7),0),.015) for _ in range(46)]
def o_fin(P): n=24; a=[(-.95+1.35*(i/n)**1.5,1.9*math.sin(pi/2*i/n)) for i in range(n+1)]; b=[(.4+.45*math.sin(pi*i/n*.95)*-.6+.5*(i/n)**2,1.9*(1-i/n)) for i in range(1,n+1)]; ext([a+b],.2,P.a,.09,(0,0,0),(0,0,.5))
def o_ridge(P): # spine of plates coming out of the sea
    for i in range(11): t=i/10; s=.35+1.15*math.sin(pi*(t*.85+.08)); pts=[(-.5,0),(-.62,.5),(-.38,.55),(-.42,1.05),(-.15,1.0),(0,1.7),(.17,1.0),(.45,1.05),(.36,.55),(.62,.5),(.5,0)]; ext([[(x*s,z*s) for x,z in pts]],.12,P.a if i%2 else P.b,.03,(-2.5+5*t,.8*math.sin(t*4),0),(0,0,.9+.5*math.cos(t*4)))
def o_ghost(P):
    n=int(P.arg or 1)
    for q in range(n):
        v=[];f=[];K=120;J=40
        for j in range(J+1):
            t=j/J
            for i in range(K): a=2*pi*i/K; z=1.35-2.6*t; r=.85*math.sqrt(max(0,1-((t-.33)/.33)**2)) if t<.33 else .85+.28*(t-.33); fo=max(0,t-.35)**1.2*.34; r*=1+fo*math.sin(a*7+q)*.9+fo*.3*math.sin(a*3+1); v.append((r*math.cos(a),r*math.sin(a)*.85,z+.12*max(0,t-.8)*5*math.sin(a*7+q)*.5))
        f=[(j*K+i,j*K+(i+1)%K,(j+1)*K+(i+1)%K,(j+1)*K+i) for j in range(J) for i in range(K)]; k=cnt(); o=mesh(v,f,P.a); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.03; [sph(.13,(x,-.74,.62),P.b,(.8,.4,1.25)) for x in(-.27,.27)]; grp(since(k),((q-(n-1)/2)*1.5,q*.55,.12*q),(0,.06*(-1)**q,.15*(q-1)),1-.12*q)
def o_pumpkin(P):
    v=[];K=180;J=60
    for j in range(J+1):
        for i in range(K): a=2*pi*i/K; p=pi*j/J; r=1+.1*abs(math.sin(a*5))**.6*1; R=1.35*math.sin(p)**.85*r; v.append((R*math.cos(a),R*math.sin(a),1.02*math.cos(p)-.22*math.exp(-(math.sin(p)/.3)**2)*(1 if p<1.5 else -1)))
    mesh(v,[(j*K+i,(j+1)*K+i,(j+1)*K+(i+1)%K,j*K+(i+1)%K) for j in range(J) for i in range(K)],P.a); tube([(0,0,.7),(.05,0,1.1),(.25,0,1.4)],.13,P.b,radii=[1.5,1,.8])
    g=mat('#ffdb5a',emit=6); k=mat('#120a06'); [ext([[(-.2,-.14),(.2,-.14),(0,.22)]],.5,g,.02,(x,-1.12,.25),(0,0,x*.6)) for x in(-.5,.5)]; ext([[(-.75,.06),(-.45,-.1),(-.3,0),(-.1,-.14),(.1,-.14),(.3,0),(.45,-.1),(.75,.06),(.5,-.3),(.28,-.24),(.12,-.4),(-.12,-.4),(-.28,-.24),(-.5,-.3)]],.5,g,.01,(0,-1.15,-.15))
def o_web(P):
    n=12; [tube([(0,0,0),(2*math.cos(a),0,2*math.sin(a))],.018,P.a) for a in [i*2*pi/n for i in range(n)]]
    for r in [.25+.22*i for i in range(8)]:
        p=[]
        for i in range(n):
            a,b=i*2*pi/n,(i+1)*2*pi/n
            for k in range(8): t=k/8; q=1-.12*math.sin(pi*t); p.append((r*q*(math.cos(a)*(1-t)+math.cos(b)*t),0,r*q*(math.sin(a)*(1-t)+math.sin(b)*t)))
        tube(p,.014,P.a,True)
    sph(.3,(.5,-.16,.1),P.b,(1,.7,1.2)); sph(.18,(.5,-.2,-.3),P.b); [tube([(.5+s*.1,-.2,-.1+i*.1),(.5+s*(.55+.06*i),-.4,.15+i*.22-.2),(.5+s*(.85+.04*i),-.1,-.35+i*.32)],.028,P.b) for s in(-1,1) for i in range(4)]
def o_cat(P):
    sph(1.15,(0,0,0),P.a,(1.08,.9,.95))
    for s in(-1,1): o=mesh([(-.42,-.12,0),(.42,-.12,0),(0,.3,0),(.06*s,0,.95)],[(0,1,3),(1,2,3),(2,0,3),(2,1,0)],P.a); b=o.modifiers.new('b','BEVEL'); b.width=.09; b.segments=5; o.location=(s*.68,0,.68); o.rotation_euler=(0,s*.32,0); sph(.2,(s*.42,-.93,.08),P.b,(1,.4,1.1)); sph(.1,(s*.42,-1.02,.08),mat('#0a0a0c',rough=.05,coat=1),(.6,.4,1.7)); [tube([(s*.45,-.92,-.22-i*.1),(s*1.35,-.95,-.12-i*.17)],.012,P.c) for i in range(3)]
    sph(.09,(0,-1.04,-.18),P.c,(1.2,.6,.8)); [tube([(0,-1.03,-.24),(s*.1,-1.03,-.38),(s*.26,-.98,-.36)],.018,P.c) for s in(-1,1)]
def o_snake(P):
    n=420; p=[];R=[]
    for i in range(n): t=i/n; a=t*2*pi*3.1; r=1.45-.95*t; p.append((r*math.cos(a),r*math.sin(a),-1.1+1.7*t**1.2)); R.append(.25+.8*min(1,t*4)*(1-.2*t))
    h=Vector(p[-1]); d=(h-Vector(p[-4])).normalized()
    for k in range(40): t=k/40; q=h+d*(t*.2)+Vector((0,-t*.5,.9*t-.45*t*t)); p.append(tuple(q)); R.append(.85-.15*t)
    L=len(p); step=14
    for i in range(0,L-1,step): s=slice(i,min(L,i+step+1)); tube(p[s],.24,P.a if (i//step)%2 else P.b,res=8,radii=R[s])
    e=Vector(p[-1]); sph(.28,e+Vector((0,-.12,.05)),P.a,(1,1.35,.8)); [sph(.07,e+Vector((x,-.3,.18)),P.c) for x in(-.15,.15)]; tube([tuple(e+Vector((0,-.45,0))),tuple(e+Vector((0,-.8,.02)))],.02,mat('#e3101a'))
def o_egg(P): # scaled egg
    lathe([(1.1*math.sin(p)*(1-.16*math.cos(p)),1.5*math.cos(p)) for p in [i*pi/40 for i in range(41)]],P.b,ang=90)
    for j in range(17):
        p=.12+j*.17; r=1.1*math.sin(p)*(1-.16*math.cos(p)); z=1.5*math.cos(p); n=max(3,int(2*pi*r/.3))
        for i in range(n): a=2*pi*(i+.5*(j%2))/n; sph(.19,(r*math.cos(a),r*math.sin(a),z),P.a if (i+j)%7 else P.c,(.45,.95,1.15),(0,p-pi/2+.25,a)) if p<3.05 else None
def o_claw(P):
    for i,x in enumerate((-.95,0,.95)): tube([(x+.55*(t-.3)**2*1.6,-.5*math.sin(t*2.4),1.6-3.1*t) for t in [k/30 for k in range(31)]],.34,P.a,res=16,radii=[(1-(k/30)**1.7)**.8*(.7+.3*min(1,k/5))+.005 for k in range(31)]); lathe([(0,.5),(.3,.42),(.4,.1),(.36,-.18),(0,-.2)],P.b,(x+.08,.12,1.6),(.2,0,0),ang=70)
def o_soccer(P):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1.5); o=act(); V=[v.co.normalized() for v in o.data.vertices]; bpy.data.objects.remove(o); sph(1.46,(0,0,0),P.b); 
    for v in V:
        t=v.orthogonal().normalized(); near=min((w for w in V if (w-v).length>.1),key=lambda w:(w-v).length); t=(near-v*near.dot(v)).normalized(); b=v.cross(t); R=.52; ring=[(v*1.0+ (t*math.cos(a)+b*math.sin(a))*R*.72).normalized()*1.485 for a in [i*2*pi/5 for i in range(5)]]; vs=[tuple(v*1.5)];fs=[];m=8
        pts=[]
        for i in range(5):
            for k in range(m): q=ring[i].lerp(ring[(i+1)%5],k/m).normalized()*1.485; pts.append(q)
        for lv in(.5,1): vs+=[tuple(v.lerp(q.normalized(),lv).normalized()*1.492) for q in pts]
        M=len(pts); fs=[(0,1+i,1+(i+1)%M) for i in range(M)]+[(1+i,1+M+i,1+M+(i+1)%M,1+(i+1)%M) for i in range(M)]; mesh(vs,fs,P.a); tube([tuple(q*1.0) for q in pts],.012,mat('#1a1a1a'),True)
        for i in range(5):
            w=ring[i].normalized(); o2=sorted(V,key=lambda x:-(x.dot(w)))[:3]; far=(o2[0]+o2[1]+o2[2]-v).normalized() if False else None
            d=(w-v*0).normalized(); e=((w-v*.0)+(w-v)*1.05).normalized(); tube([tuple((w.lerp(e,k/6)).normalized()*1.468) for k in range(7)],.014,mat('#1a1a1a'))
def o_disco(P):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=22,radius=1.5); o=act(); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.inset(thickness=.012,depth=.02,use_individual=True); bpy.ops.object.mode_set(mode='OBJECT'); put(o,P.a); o.rotation_euler=(.35,.12,.3); tube([(0,0,1.45),(0,0,2.6)],.02,P.b); cyl(.16,.2,(0,0,1.55),P.b)
def o_popper(P):
    k=cnt(); lathe([(0,-1.7),(.1,-1.7),(.75,.4),(.8,.4),(.8,.5),(0,.5)],P.a,ang=40); [lathe([(.1+.65*t,-1.7+2.1*t),(.12+.65*t,-1.7+2.1*t),(.12+.65*(t+.1),-1.7+2.1*(t+.1))],P.b) for t in(.2,.45,.7)]; random.seed(5); ms=[P.a,P.b,P.c]
    for i in range(60): a=random.random()*6.28; h=random.uniform(.6,2.6); r=h*random.uniform(.05,.5); box(.16,.16,.02,(r*math.cos(a),r*math.sin(a),.4+h),ms[i%3],.005,(random.random()*3,random.random()*3,random.random()*3))
    for i in range(7): a=i*.9; tube([(.15*math.sin(t*9+i)+ (t*.55)*math.cos(a),.15*math.cos(t*9+i)+(t*.55)*math.sin(a),.5+t*1.5) for t in [j/60 for j in range(61)]],.035,ms[i%3])
    grp(since(k),(0,0,0),(0,.5,0))
def o_partyhat(P): lathe([(0,1.9),(.02,1.9),(1.05,-1.2),(1.0,-1.2)],P.a,ang=80); [tor(1.05*(1-t)+.03,.05,(0,0,-1.2+3.1*t),P.b) for t in(.0,.22,.44,.66)]; random.seed(2); [tube([(0,0,1.85),tuple(Vector((0,0,1.95))+Vector((random.gauss(0,1),random.gauss(0,1),random.gauss(0,1)+.4)).normalized()*.45)],.025,P.c) for _ in range(60)]
def o_piano(P): [box(.46,2.6,.3,((i-4)*.49,0,-(.18 if i in(2,5) else 0)),P.a,.05) for i in range(9)]; [box(.28,1.6,.36,((i-4)*.49+.245,.5,.28),P.b,.05) for i in range(8) if i not in(2,6)]
def o_gear(P):
    def g(R,n,l,m,ph=0): pts=[]; [pts.extend([((R+(.0 if k in(0,3) else .26))*math.cos(ph+2*pi*(i+q)/n),(R+(.0 if k in(0,3) else .26))*math.sin(ph+2*pi*(i+q)/n)) for k,q in enumerate((0,.12,.38,.5))]) for i in range(n)]; ext([pts,circ(R*.32)],.5,m,.05,l); [cyl(R*.13,.6,(l[0]+R*.64*math.cos(a),l[1],l[2]+R*.64*math.sin(a)),mat('#0d0d10',rough=.5),(pi/2,0,0)) for a in [i*2*pi/5 for i in range(5)]]
    g(1.05,14,(-.55,0,-.25),P.a); g(.62,9,(1.35,0,.75),P.b,.2); g(.45,7,(.95,0,-1.15),P.c,.15)
def o_target(P): [cyl(1.7-.34*i,.2+.03*i,(0,0,0),(P.a,P.b)[i%2],(pi/2,0,0),.02) for i in range(5)]; k=cnt(); lathe([(0,0),(.03,.35),(.07,.4),(.07,1.0),(.04,1.1),(.04,1.5)],mat('#dfe1e7',metal=1,rough=.15),ang=40); [box(.5,.02,.5,(0,0,1.65),P.c,0,(0,0,a)) for a in(0,pi/2)]; grp(since(k),(0,-.15,0),(pi/2+.25,0,.35))
def o_dumbbell(P): cyl(.14,2.6,(0,0,0),mat('#dfe1e7',metal=1,rough=.15),(0,pi/2,0)); [cyl(r,.3,(s*x,0,0),m,(0,pi/2,0),.08,v=6 if P.arg=='hex' else 96) for s in(-1,1) for x,r,m in((.85,.85,P.a),(1.2,.7,P.b),(1.48,.5,P.a))]
def o_pyramid(P):
    z0=.35; R=1.8; h=2.3; q=lambda r,z:[(-r,-r,z),(r,-r,z),(r,r,z),(-r,r,z)]; a=.5; o=mesh(q(R,-1.2)+q(R*a,-1.2+h*(1-a)),[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],P.a,False); [box(2*R*(1-t*.5)+.02,2*R*(1-t*.5)+.02,.02,(0,0,-1.2+h*t*.5),P.b,0) for t in [i/6 for i in range(1,6)]]; mesh(q(R*a,.25)+[(0,0,.25+h*a)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(3,2,1,0)],P.c,False); sph(.2,(0,-.62,.62),mat('#ffffff',rough=.1,coat=1),(1.3,.5,.8)); sph(.1,(0,-.72,.62),mat('#0a0a0c'),(1,.5,1))
def o_dome(P): # palace dome with arches
    w=P.a; box(3.0,2.2,1.5,(0,0,-.95),w,.03); lathe([(0,1.95),(.04,1.7),(.1,1.5),(.35,1.25),(.8,.95),(.98,.6),(.92,.2),(.78,-.05),(.78,-.2),(0,-.2)],w,ang=70); sph(.07,(0,0,1.95),P.b)
    def arch(x,s): A=[(s*.5*math.cos(t),s*(.45+.75*math.sin(t)**1.3)) for t in [i*pi/24 for i in range(25)]]; ext([[(s*.5,-.5*s)]+A+[(-s*.5,-.5*s)]],.1,P.b,.01,(x,-1.1,-1.05))
    arch(0,1.0); [arch(s*1.02,.55) for s in(-1,1)]
    for s in(-1,1): lathe([(0,1.7),(.03,1.5),(.14,1.35),(.17,1.2),(.12,1.1),(.11,-1.7),(.16,-1.7)],w,(s*2.0,0,0),ang=50); [tor(.14,.03,(s*2.0,0,z),w) for z in(1.05,.2,-.7)]; lathe([(0,.55),(.1,.35),(.3,.2),(.3,0),(0,0)],w,(s*1.05,-.4,-.2),ang=60)
def o_arches(P):
    for i in range(6): s=1-.13*i; A=[(1.5*s*math.cos(t),.2+1.5*s*math.sin(t)) for t in [k*pi/36 for k in range(37)]]; B=[(x*.86,.2+(z-.2)*.86) for x,z in A]; ext([[(1.5*s,-1.6)]+A+[(-1.5*s,-1.6),(-1.29*s,-1.6)]+B[::-1]+[(1.29*s,-1.6)]],.5,(P.a,P.b,P.c)[i%3],.02,(0,i*.55,0))
def o_bridge(P):
    for y in(-.6,.6): [tube([(x,y,.0+1.45*((x/1.6)**2 if abs(x)<=1.6 else (1-(abs(x)-1.6)/1.5)**1.4)) for x in [-3.1+6.2*i/80 for i in range(81)]],.045,P.b)]; [tube([(x,y,-.35),(x,y,.0+1.45*((x/1.6)**2 if abs(x)<=1.6 else (1-(abs(x)-1.6)/1.5)**1.4))],.012,P.b) for x in [-2.9+i*.2 for i in range(30)]]
    box(6.2,1.5,.14,(0,0,-.42),P.a,.02)
    for x in(-1.6,1.6): [box(.42,.3,3.0,(x,y,.1),P.a,.03) for y in(-.62,0,.62)]; box(.46,1.6,.3,(x,0,1.6),P.a,.03); [ext([[(-.16,-1),(-.16,.1),(0,.35),(.16,.1),(.16,-1)]],.44,mat('#0a0a0c'),0,(x,y,1.0),(0,0,pi/2)) for y in()]
def o_bandaid(P):
    for a,m in((.75,P.a),(-.75,P.b)): k=cnt(); ext([rnd(3.4,1.0,.5)],.14,m,.05); ext([rnd(1.05,1.0,.08)],.2,P.c,.04); [sph(.045,(x*s,-.09,z),mat('#5a3322'),(1,.3,1)) for s in(-1,1) for x in(.85,1.1) for z in(-.2,0,.2)]; grp(since(k),(0,-.12 if a>0 else 0,0),(0,a,0))
def o_cactus(P):
    def arm(p,r,n=12): 
        o=tube(p,r,P.a,res=10); 
        for i in range(n): a=2*pi*i/n; tube([(x+r*1.0*math.cos(a),y+r*math.sin(a),z) for x,y,z in p[:]],.04,P.a) if len(set((x,y) for x,y,z in p))==1 else None
    arm([(0,0,-1.3),(0,0,1.2)],.48); sph(.48,(0,0,1.2),P.a); [(tube([(0,0,z),(s*.75,0,z),(s*.95,0,z+.15),(s*1.0,0,z+.35),(s*1.0,0,z+.95)],.26,P.a),sph(.26,(s*1.0,0,z+.95),P.a)) for s,z in((-1,-.1),(1,-.5))]; random.seed(3)
    for i in range(130): a=random.random()*6.28; z=random.uniform(-1.2,1.3); c=Vector((.48*math.cos(a),.48*math.sin(a),z)); tube([tuple(c),tuple(c*1.0+Vector((math.cos(a),math.sin(a),.2))*.16)],.01,P.c)
    lathe([(0,-1.9),(.7,-1.9),(.85,-1.2),(.92,-1.2),(.92,-1.05),(0,-1.05)],P.b,ang=40); [sph(.13,(x,-.05,z),P.c) for x,z in((0,1.72),(-1.0,1.14),(1.0,.74))]
def o_dominoes(P):
    for i in range(9): t=i/8; a=max(0,1.05-.26*max(0,i-1)) if i else 1.2; a=max(0,1.12-.2*i); k=cnt(); box(.2,.8,1.6,(0,0,.8),P.a if i%3 else P.b,.05); [sph(.07,(-.1,y,z),P.c,(.3,1,1)) for y,z in((-.18,1.2),(.18,1.2),(0,.4))]; grp(since(k),(-2.2+i*.56,0,0),(0,a,0))
def o_grinder(P): lathe([(0,-1.7),(.72,-1.7),(.75,-1.5),(.6,-1.2),(.42,-.4),(.5,.15),(.6,.3),(.6,.42),(.3,.46),(.32,.55),(.62,.8),(.66,1.15),(.4,1.5),(0,1.55)],P.a,ang=45); sph(.14,(0,0,1.68),P.b); tor(.6,.03,(0,0,.36),P.b); random.seed(3); [sph(.06,(random.gauss(0,.8),random.gauss(-.3,.6),-1.68),mat('#1b1310',rough=.6)) for _ in range(26)]
def o_aspirin(P): lathe([(1.0,1.3),(1.04,1.3),(.9,-1.5),(0,-1.5)],mat('#ffffff',trans=1,rough=.01),ang=50); lathe([(0,.6),(.96,.6),(.86,-1.36),(0,-1.36)],mat('#e8fbff',trans=1,rough=.0,ior=1.33),ang=50); cyl(.42,.16,(.1,-.1,-.7),P.a,(.5,.4,0),.05); random.seed(4); [sph(random.uniform(.02,.07),(.1+random.gauss(0,.22),-.1+random.gauss(0,.2),random.uniform(-.6,.9)),mat('#ffffff',trans=1,rough=0,ior=1.1)) for _ in range(60)]
def o_perfume(P): box(1.7,.9,1.8,(0,0,-.5),mat(P.ca,trans=.9,rough=.02),.16); box(1.35,.6,1.25,(0,0,-.66),mat(P.cb,trans=.6,rough=.05),.1); cyl(.28,.3,(0,0,.5),P.c); sph(.5,(0,0,1.05),P.c); box(.9,.02,.5,(0,-.46,-.5),P.c,.01); P.arg and text(P.arg,mat('#111111'),.2,.01,.002,(0,-.48,-.5))
def o_lipstick(P): cyl(.52,1.3,(0,0,-1.1),P.b,bev=.04); cyl(.44,.5,(0,0,-.3),P.c,bev=.03); o=cyl(.36,1.3,(0,0,.5),P.a,bev=.02); o.modifiers.clear(); bpy.context.view_layer.objects.active=o; 
def lipcut(o): pass
def o_pin(P): # safety pin
    tube([(-.35,0,-1.5),(-.35,0,1.3)],.07,P.a); tube([(.35,0,-1.5),(.42,0,1.1)],.06,P.a,radii=[1,.5]); tube([(.35*math.cos(a),.1*math.sin(a),-1.5+.3*math.sin(a)-.0) for a in [pi+i*pi/20*1 for i in range(21)]],.07,P.a); tor(.2,.07,(0,0,-1.75),P.a,(pi/2,0,0)); ext([rnd(1.15,.8,.34)],.36,P.b,.12,(0,0,1.45))
def o_tophat(P): lathe([(0,1.2),(.85,1.2),(.9,1.1),(.78,-.6),(1.4,-.62),(1.5,-.5),(1.5,-.56),(1.4,-.72),(0,-.72)],P.a,ang=50); lathe([(.8,-.55),(.82,-.55),(.845,-.15),(.82,-.15)],P.b); P.arg=='rabbit' and [sph(.2,(s*.25,0,1.8),mat('#f7f4ee',rough=.9),(.8,.5,3.2),(0,s*.14,0)) for s in(-1,1)]
def o_fedora(P): lathe([(0,.55),(.3,.62),(.72,.78),(.85,.6),(.95,-.3),(1.4,-.42),(1.95,-.3),(1.97,-.25),(1.9,-.28),(1.4,-.36),(0,-.36)],P.a,ang=70); lathe([(.945,-.3),(.965,-.3),(.93,.0),(.9,.0)],P.b)
def o_witchhat(P):
    p=[(0,0,-.6),(0,0,.4),(.1,0,1.1),(.4,0,1.6),(.85,0,1.75)]; tube(p,1,P.a,res=24,radii=[.92,.55,.3,.16,.02]); lathe([(0,-.62),(1.9,-.75),(1.95,-.7),(1.9,-.66),(0,-.52)],P.a,ang=60); lathe([(.94,-.6),(.97,-.6),(.8,-.2),(.77,-.2)],P.b); box(.42,.1,.4,(0,-.96,-.4),P.c,.04,(-.3,0,0)); 
def o_clownnose(P): sph(.75,(0,-.1,0),P.a); lathe([(0,2.6),(.9,.95),(.86,.9)],P.b,ang=60); [sph(.14,(0,0-.0-(.9-.54*(z-.95))*1.0*.95,z),P.c) for z in(1.25,1.65,2.05)]; sph(.2,(0,0,2.65),P.c); tor(.9,.14,(0,0,.95),P.c)
def o_juggle(P): [sph(.42,(1.5*math.cos(a),0,1.5*math.sin(a)),(P.a,P.b,P.c)[i%3]) for i,a in enumerate([i*2*pi/9 for i in range(9)])]
def o_desync(P): [ext([circ(1.5,n=120)],.12,(P.a,P.b,P.c)[i%3],.02,(-.75+i*.36,-.35*i,.4*math.sin(i*1.7))) for i in range(5)]
def o_chili(P): p=[(-1.4+2.9*t,0,.8*math.sin(t*pi*.9)-.6*t*t*1.6+.2) for t in [i/30 for i in range(31)]]; tube(p,.42,P.a,res=16,radii=[.85*(1-(i/30)**2.4)+.06 for i in range(31)]); sph(.35,p[0],P.a,(1,1,1)); cyl(.2,.2,(-1.6,0,.28),P.b,(0,-1.2,0),.06,r2=.3); tube([(-1.65,0,.3),(-2.0,0,.55),(-2.3,0,.6)],.08,P.b)
def o_metronome(P): o=mesh([(-1.1,-.8,-1.6),(1.1,-.8,-1.6),(1.1,.8,-1.6),(-1.1,.8,-1.6),(-.4,-.35,1.5),(.4,-.35,1.5),(.4,.35,1.5),(-.4,.35,1.5)],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)],P.a); b=o.modifiers.new('b','BEVEL'); b.width=.07; b.segments=4; o.modifiers.new('w','WEIGHTED_NORMAL'); box(2.4,1.8,.2,(0,0,-1.65),P.a,.05); ext([[(-.55,-1.15),(.55,-1.15),(.25,1.2),(-.25,1.2)]],.04,P.b,.01,(0,-.62,0),(-.145,0,0)); k=cnt(); tube([(0,0,0),(0,0,2.5)],.03,mat('#e8e8ee',metal=1,rough=.1)); ext([[(-.2,.1),(.2,.1),(.14,-.25),(-.14,-.25)]],.14,P.c,.03,(0,0,1.7)); grp(since(k),(0,-.82,-1.0),(-.1,.36,0))
def o_drop(P): n=int(P.arg or 1); [lathe([(0,1.5*s),(.05*s,1.3*s),(.3*s,.6*s),(.68*s,-.05*s),(.78*s,-.5*s),(.6*s,-1.0*s),(.3*s,-1.2*s),(0,-1.26*s)],P.a,(x,0,z),ang=90) for x,z,s in ((0,0,1.1),(1.6,.8,.4),(-1.5,-.7,.5))[:n]]
def o_pipes(P): n=11; [(cyl(.17,h:=1.4+2.1*(1-abs(i-5)/5)**1.1,((i-5)*.4,0,h/2-1.6),P.a,bev=.01),cyl(.06,.5,((i-5)*.4,0,-1.8),P.a,r2=.17),box(.2,.1,.1,((i-5)*.4,-.15,-1.15),mat('#0a0a0c'),.01)) for i in range(n)]; box(5,.9,.35,(0,0,-2.15),P.b,.04)
def o_bowl(P): sph(1.4,(0,0,0),mat('#ffffff',trans=1,rough=0,ior=1.06)); o=sph(1.3,(0,0,-.05),mat(P.ca,trans=1,rough=0,ior=1.2)); tor(.62,.06,(0,0,1.25),mat('#ffffff',trans=1,rough=.02)); sph(.3,(-.15,-.4,-.1),P.b,(1.35,.6,.8)); mesh([(.2,-.4,-.1),(.6,-.4,.2),(.6,-.4,-.4)],[(0,1,2)],P.b); random.seed(6); [sph(random.uniform(.05,.2),(random.gauss(0,.7),random.gauss(0,.4),1.4+abs(random.gauss(0,.7))),mat('#ffffff',trans=1,rough=0,ior=1.1,film=380)) for _ in range(24)]
def o_shapes(P): [tube(p,.16,m,True) for p,m in(([(-1.9+.75*math.cos(a),0,.75*math.sin(a)) for a in [i*2*pi/80 for i in range(80)]],P.a),([(.0+(x),0,z) for x,z in((-.8,-.65),(.8,-.65),(0,.8))],P.b),([(1.9+x,0,z) for x,z in((-.68,-.68),(.68,-.68),(.68,.68),(-.68,.68))],P.c))]
def o_marbles(P): random.seed(P.seed); [sph(r,(x,y,r-.6),mat(c,trans=1,rough=.0) if k%2 else mat(c,rough=.05,coat=1)) for k,(x,y,r,c) in enumerate(((-1.1,0,.75,P.ca),(.4,.3,.6,P.cb),(1.5,-.1,.5,P.cc),(-.1,-.9,.45,P.cb),(.9,-.9,.36,P.ca),(-1.5,-1.1,.32,P.cc),(2.1,-.9,.26,P.cb)))]
def o_bulb(P): lathe([(0,1.4),(.5,1.3),(.95,.85),(1.05,.3),(.85,-.25),(.5,-.75),(.42,-1.0)],mat(P.ca,trans=.95,rough=.02) if P.arg!='black' else mat('#0a0a0c',rough=.05,coat=1),ang=90); lathe([(.44,-1.0),(.46,-1.05),(.4,-1.65),(.2,-1.8),(0,-1.82)],P.b,ang=50); [tor(.43-.01*i,.05,(0,0,-1.1-i*.13),P.b) for i in range(5)]; P.arg!='black' and tube([(-.2,0,-.8),(-.35,0,.2)]+[(-.35+.7*t,0,.25+.14*math.sin(t*pi*7)) for t in [i/60 for i in range(61)]]+[(.35,0,.2),(.2,0,-.8)],.022,mat(P.cc,emit=26))
def o_iron(P): # clothes iron
    n=40; B=[(1.9*math.cos(t)*(1 if math.cos(t)>0 else .6),.8*math.sin(t)*(1-.35*max(0,math.cos(t))**2)) for t in [2*pi*i/n for i in range(n)]]
    def lay(z0,z1,s0,s1,m,dx=0): v=[(x*s0,y*s0,z0) for x,y in B]+[(x*s1+dx,y*s1,z1) for x,y in B]; o=mesh(v,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+[tuple(range(n,2*n)),tuple(range(n-1,-1,-1))],m,True,40)
    lay(-1.0,-.82,1.02,1.02,mat('#e9ebf0',metal=1,rough=.06)); lay(-.8,-.2,1,.72,P.a,-.1); lay(-.2,-.05,.72,.6,P.a,-.1); tube([(.75,0,-.2),(.6,0,.55),(.2,0,.85),(-.7,0,.85),(-1.0,0,.6),(-1.0,0,-.2)],.17,P.b); cyl(.24,.12,(.15,0,.0),P.c); 
def o_duck(P): sph(1.1,(.1,0,-.55),P.a,(1.25,.95,.8)); sph(.7,(-.75,0,.7),P.a); mesh([(1.1,-.35,-.4),(1.1,.35,-.4),(1.75,0,.35),(1.0,0,.1),(1.3,0,-.7)],[(0,3,2),(3,1,2),(1,4,2),(4,0,2)],P.a); lathe([(0,0),(.26,.05),(.3,.18),(0,.5)],P.b,(-1.3,0,.62),(0,-pi/2,0),ang=80).scale=(.55,1.25,1.2); [sph(.09,(-1.12,s*.42,.92),mat('#0a0a0c',rough=.05,coat=1)) for s in(-1,1)]; [sph(.55,(.3,s*.82,-.45),P.a,(1.2,.3,.62),(0,-.2,s*.1)) for s in(-1,1)]
def o_smiley(P): sph(1.5,(0,0,0),P.a,(1,.55,1)); [sph(.2,(x,-.74,.42),P.b,(.75,.4,1.5)) for x in(-.45,.45)]; tube([(.95*math.sin(a),-.83+.28*(abs(a)/1.15)**2,-.12-.78*math.cos(a)+.0) for a in [-1.15+2.3*i/30 for i in range(31)]],.085,P.b)
def o_lava(P): lathe([(.45,1.5),(.8,-.9),(0,-.9)],mat('#ffffff',trans=1,rough=.01,ior=1.15),ang=60); lathe([(0,2.0),(.36,1.95),(.47,1.45),(0,1.45)],P.b,ang=40); lathe([(.82,-.88),(.5,-1.5),(.95,-2.1),(0,-2.1)],P.b,ang=40); g=mat(P.ca,emit=1.6,rough=.2); [sph(r,(x,0,z),g,(1,1,s)) for x,z,r,s in((0,-.75,.55,.55),(.1,-.1,.3,1.2),(-.12,.55,.24,1.1),(.1,1.05,.14,1.0),(-.28,.1,.12,1))]
def o_cloud(P): [sph(r,(x,y,z),P.a) for x,y,z,r in((0,0,0,.95),(-1.0,.05,-.2,.7),(1.05,.05,-.22,.72),(.5,-.1,.5,.62),(-.5,0,.42,.6),(-1.65,0,-.42,.45),(1.7,0,-.45,.45),(.4,-.3,-.35,.55),(-.45,-.3,-.38,.55))]; P.arg=='rain' and [lathe([(0,.35),(.06,.12),(.1,-.02),(.06,-.12),(0,-.14)],P.b,(x,-.1,z),ang=90) for x,z in((-1.2,-1.3),(-.5,-1.7),(.1,-1.25),(.7,-1.75),(1.3,-1.3),(-.9,-2.1),(.3,-2.2),(1.1,-2.3))]; P.arg=='bolt' and ext([[(.1,-.6),(-.5,-1.6),(-.05,-1.55),(-.35,-2.5),(.6,-1.3),(.12,-1.35),(.5,-.6)]],.25,P.b,.04)
def o_bolt(P): ext([[(.35,1.8),(-.95,-.15),(-.1,-.1),(-.5,-1.8),(1.0,.4),(.12,.35),(.9,1.8)]],.6,P.a,.09)
def o_star(P): v=[];s=star(5,1.6,.66); v=[(x,0,z) for x,z in s]+[(0,-.6,0),(0,.6,0)]; o=mesh(v,[(i,(i+1)%10,10) for i in range(10)]+[((i+1)%10,i,11) for i in range(10)],P.a,False); b=o.modifiers.new('b','BEVEL'); b.width=.05; b.segments=3
def o_globe(P):
    sph(1.4,(0,0,0),P.a); random.seed(P.seed); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6,radius=1.42); o=act(); 
    for v in o.data.vertices: d=v.co.normalized(); h=noise.fractal(d*1.35+Vector((3.1,1,P.seed)),1,2,5); v.co=d*(1.385+(.05 if h>.08 else -.02))
    put(sm(o),P.b); tor(1.68,.06,(0,0,0),P.c,(pi/2,0,0)).rotation_euler=(pi/2,.41,0); tube([(-.67,0,-1.55),(-.1,0,-2.0),(0,0,-2.1)],.07,P.c); lathe([(0,-2.0),(.5,-2.1),(.75,-2.3),(0,-2.3)],P.c,ang=50)
def o_plug(P): # plug reaching for socket
    box(1.3,.2,1.9,(1.9,0,0),P.b,.12,(0,0,pi/2)); box(.04,1.0,1.4,(1.78,0,0),mat('#ffffff',rough=.3),.02); [cyl(.12,.06,(1.75,0,z),mat('#101014'),(0,pi/2,0)) for z in(-.25,.25)]; cyl(.5,.9,(-.2,0,0),P.a,(0,pi/2,0),.12,r2=.4); [cyl(.07,.6,(.5,0,z),mat('#e9ebf0',metal=1,rough=.1),(0,pi/2,0),.03) for z in(-.25,.25)]; tube([(-.6,0,0),(-1.2,0,.0),(-1.7,0,-.5),(-1.4,0,-1.1),(-.8,0,-1.0),(-.9,0,-.4),(-1.9,0,.5),(-2.8,0,.6)],.09,P.a)
def o_cubes(P): # letter/toy blocks or matrix
    random.seed(P.seed); n=3
    for i in range(n):
        for j in range(n):
            for k in range(n):
                if random.random()<.84: box(.82,.82,.82,(i-1,j-1,k-1),(P.a,P.b,P.c)[random.choice([0,0,1,2])],.1)
def o_blocks(P): T=P.arg or 'ABC'; [(box(1.1,1.1,1.1,l,(P.a,P.b,P.c)[i%3],.1,r),None) for i,(l,r) in enumerate((((-.65,0,-.55),(0,0,.2)),((.65,.05,-.55),(0,0,-.25)),((.02,0,.56),(0,0,.1))))]; [text(T[i%len(T)],mat('#fbf7ee',rough=.4),.85,.05,.01,(l[0]+math.sin(r)*.56,-.56*math.cos(r)+l[1],l[2]),(0,0,r)) for i,(l,r) in enumerate((((-.65,0,-.55),.2),((.65,.05,-.55),-.25),((.02,0,.56),.1)))]
def o_rings(P): [tor(1.7-.22*i,.055,(0,0,0),(P.a,P.b,P.c)[i%3],(pi/2+.32*i,.2*i,.25*i)) for i in range(7)]
def o_links(P): [tor(.9,.15,(x,0,z),m,(pi/2+t,0,u)) for x,z,m,t,u in((-.75,.4,P.a,.18,.2),(.75,.4,P.b,-.18,-.2),(0,-.75,P.c,.2,.0))]
def o_tangle(P):
    for p,q,R,k,m,rot in((3,7,.95,.5,P.a,(.5,.3,0)),(2,5,.8,.42,P.b,(1.3,.2,.6))):
        T=[i/700*2*pi for i in range(700)]; o=tube([((R+k*math.cos(q*t))*math.cos(p*t),(R+k*math.cos(q*t))*math.sin(p*t),k*1.25*math.sin(q*t)) for t in T],.085,m,True,res=8); o.rotation_euler=rot
def o_ribbons(P):
    for q in range(5):
        v=[];n=200
        for i in range(n+1): t=i/n; x=-2.4+4.8*t; z=.75*math.sin(t*6.5+q*.55)+.25*math.sin(t*13+q)-.9+q*.42; y=.5*math.cos(t*5+q*.8)-.12*q; w=.2+.1*math.sin(t*9+q); v+=[(x,y,z-w),(x,y+.22*math.sin(t*8+q),z+w)]
        o=mesh(v,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)],(P.a,P.b,P.c)[q%3]); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.03
def o_scarf(P):
    n=160;v=[]
    for i in range(n+1): t=i/n; a=t*2*pi*1.35; r=1.15+.12*math.sin(a*2); v+= [(r*math.cos(a),r*.8*math.sin(a),.35+.18*math.sin(a+.5)-.3*t+ .34*u+.05*math.sin(a*5+u*3)) for u in(-1,-.33,.33,1)]
    f=[(4*i+k,4*i+4+k,4*i+5+k,4*i+1+k) for i in range(n) for k in range(3)]; m=bump(P.a,50,.5); o=mesh(v,f,m); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.14; u=o.modifiers.new('u','SUBSURF'); u.levels=u.render_levels=2
    v=[]
    for i in range(61): t=i/60; v+=[(.35+.9*t+ .05*math.sin(t*7)+.05*u,-1.0-.35*t*math.sin(t*3),.0+.34*u*(1-.0*t)-.0-1.6*t*t+.25*math.sin(t*5)*t) for u in(-1,-.33,.33,1)]
    o=mesh(v,[(4*i+k,4*i+4+k,4*i+5+k,4*i+1+k) for i in range(60) for k in range(3)],m); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.14; u=o.modifiers.new('u','SUBSURF'); u.levels=u.render_levels=2
def o_basketball(P): sph(1.5,(0,0,0),bump(P.a,90,.4)); m=mat('#15100e',rough=.6); [tor(1.5,.028,(0,0,0),m,r) for r in((pi/2,0,0),(0,0,0),(pi/2,0,pi/2))]; [tube([tuple(Vector((s*(.75+.0),0,0)).lerp(Vector((s*.75,0,0)),0)+Vector((0,math.sqrt(2.25-.5625)*math.cos(a),math.sqrt(2.25-.5625)*math.sin(a)))) for a in [i*2*pi/80 for i in range(80)]],.028,m,True) for s in(-1,1)]
def o_eraser(P): k=cnt(); box(2.4,1.0,.7,(0,0,0),P.a,.14); box(1.3,1.03,.73,(-.55,0,0),P.b,.03); grp(since(k),(.4,0,.6),(0,.35,.25)); random.seed(2); [tube([(x:=random.uniform(-1.6,.6),y:=random.uniform(-.8,.4),-.1),(x+.2,y+.05,-.06),(x+.32,y+.12,-.1)],.045,P.a) for _ in range(22)]
def o_hook(P): tube([(0,0,1.7),(0,0,-.5)]+[(-.62+.62*math.cos(a),0,-.5-.75*math.sin(a)) for a in [i*pi/24 for i in range(1,25)]]+[(-1.24,0,-.1),(-1.24,0,.15)],.1,P.a,radii=[1]*26+[.9,.15]); mesh([(-1.24,0,.2),(-.95,0,-.3),(-1.2,.05,-.2),(-1.2,-.05,-.2)],[(0,1,2),(0,3,1)],P.a); tor(.2,.07,(0,0,1.9),P.a,(pi/2,0,0)); tube([(0,0,2.1),(.1,0,3.2)],.02,P.b); sph(.32,(0,0,.5),P.b); sph(.3,(0,0,.8),P.c)
def o_bag(P): o=mesh([(-1.5,-.5,-1.2),(1.5,-.5,-1.2),(1.5,.5,-1.2),(-1.5,.5,-1.2),(-1.15,-.3,.6),(1.15,-.3,.6),(1.15,.3,.6),(-1.15,.3,.6)],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)],P.a); b=o.modifiers.new('b','BEVEL'); b.width=.12; b.segments=5; o.modifiers.new('w','WEIGHTED_NORMAL'); tube([(.7*math.cos(a),0,.6+1.05*math.sin(a)) for a in [i*pi/30 for i in range(31)]],.08,P.b); box(2.5,1.06,.16,(0,0,.35),P.b,.05); box(.34,.2,.42,(0,-.5,.3),P.c,.08); box(.2,.06,1.75,(0,-.45,-.45),P.b,.02,(-.11,0,0))
def o_eye(P): sph(1.5,(0,0,0),mat('#fbfaf5',rough=.08,coat=1)); k=cnt(); lathe([(0,1.53),(.3,1.505),(.72,1.335),(.75,1.3)],P.a,ang=90); lathe([(0,1.56),(.22,1.545),(.32,1.5)],mat('#08080a',rough=.03,coat=1),ang=90); [tube([tuple(Vector((r*math.cos(a),r*math.sin(a),math.sqrt(2.34-r*r)))) for r in(.34,.5,.7)],.012,P.b) for a in [i*2*pi/48 for i in range(48)]]; grp(since(k),(0,0,0),(pi/2+.1,0,-.2))
def o_spiral(P): [tube([((.03+.42*t)*math.cos(2*pi*t+k),0,(.03+.42*t)*math.sin(2*pi*t+k)) for t in [i/300*4 for i in range(301)]],.1,m) for k,m in((0,P.a),(pi,P.b))]
def o_hypno(P): [cyl(1.8-.18*i,.16,(.05*i*math.cos(i*.9),-.16*i,.05*i*math.sin(i*.9)),(P.a,P.b)[i%2],(pi/2,0,0),.02) for i in range(10)]
def o_infinity(P): tube([(1.9*math.cos(t)/(1+math.sin(t)**2),.28*math.sin(2*t)*1.0,1.9*math.sin(t)*math.cos(t)/(1+math.sin(t)**2)) for t in [i*2*pi/240 for i in range(240)]],.3,P.a,True,res=16)
def o_arrow(P): ext([[(-1.9,.4),(.2,.4),(.2,1.05),(1.8,0),(.2,-1.05),(.2,-.4),(-1.9,-.4)]],.7,P.a,.1)
def o_bauble(P): sph(1.25,(0,0,-.2),P.a); cyl(.26,.28,(0,0,1.1),P.b,bev=.03); tor(.15,.04,(0,0,1.32),P.b,(pi/2,0,0)); [tor(r,.045,(0,0,z),P.c) for r,z in((1.22,.1),(1.225,-.5),(1.16,.28),(1.17,-.68))]
def o_candycane(P): p=[(-.5,0,-2.0+i*.1) for i in range(31)]+[(-.5+.62-.62*math.cos(a),0,1.0+.62*math.sin(a)) for a in [i*pi/24 for i in range(1,25)]]+[(.74,0,.9),(.74,0,.75)]; tube(p,.22,P.b,res=14); n=len(p); [tube([tuple(Vector(p[min(n-1,j+k)])+Vector((.2*math.cos(k*.9),-.2*math.sin(k*.9)-.0,0))*1.02) for k in range(6)],.07,P.a) for j in range(0,n-5,4)]
def o_tree(P): [lathe([(0,z+1.15),(r,z),(r*.95,z-.05),(0,z+.1)],P.a,ang=50) for z,r in((-1.1,1.35),(-.45,1.1),(.2,.82),(.8,.52))]; cyl(.2,.6,(0,0,-1.4),P.b); ext([star(5,.34,.15)],.12,P.c,.03,(0,0,2.1)); random.seed(7); [sph(.1,(r*math.cos(a),r*math.sin(a),z-.0),P.b if i%2 else P.c) for i,(r,a,z) in enumerate([(r*.98,random.random()*6.28,z+.02) for z,r in((-1.1,1.3),(-.45,1.06),(.2,.78),(.8,.5)) for _ in range(8)])]
def o_gift(P): box(2.0,2.0,1.5,(0,0,-.5),P.a,.04); box(2.14,2.14,.42,(0,0,.4),P.a,.04); [box(*s,(0,0,-.05),P.b,.02) for s in((.36,2.18,1.95),(2.18,.36,1.95))]; [tube([(s*(.02+.75*math.sin(t)*abs(math.cos(t*.5))),.0,.65+.62*math.sin(t*.5)*math.sin(t)+.05) for t in [i*pi/30 for i in range(31)]],.12,P.b) for s in(-1,1)]; sph(.17,(0,0,.72),P.b)
def o_ball(P): # beach ball
    n=6
    for s in range(n): v=[(1.5*math.sin(pi*j/40)*math.cos(2*pi*(s+i/12)/n),1.5*math.sin(pi*j/40)*math.sin(2*pi*(s+i/12)/n),1.5*math.cos(pi*j/40)) for j in range(41) for i in range(13)]; mesh(v,[(j*13+i,(j+1)*13+i,(j+1)*13+i+1,j*13+i+1) for j in range(40) for i in range(12)],(P.a,mat('#fbf8f1',rough=.2,coat=1),P.b,mat('#fbf8f1',rough=.2,coat=1),P.c,mat('#fbf8f1',rough=.2,coat=1))[s])
    cyl(.22,.06,(0,0,1.49),P.a)
def o_lamp(P): lathe([(.55,1.7),(1.15,.6),(1.12,.6),(.52,1.7)],mat(P.ca,emit=1.1,rough=.8),ang=60); tube([(0,0,.9),(0,0,-1.1)],.05,P.b); lathe([(0,-1.0),(.35,-1.1),(.6,-1.35),(0,-1.35)],P.b,ang=60); sph(.25,(0,0,.95),mat('#fff1cf',emit=12)); tube([(.35,-.1,.75),(.35,-.1,.2)],.012,P.b); sph(.04,(.35,-.1,.18),P.b); P.arg=='table' and (box(2.2,1.5,.14,(0,0,-1.45),P.c,.04),box(1.9,1.3,.6,(0,0,-1.85),P.c,.04),box(1.6,.06,.4,(0,-.67,-1.85),P.c,.03),sph(.07,(0,-.74,-1.85),P.b),[box(.12,.12,.8,(x,y,-2.5),P.c,.02) for x in(-.85,.85) for y in(-.5,.5)])
def o_pod(P): sph(1.3,(0,0,0),P.a,(1.15,1.0,.85)); o=sph(1.06,(0,-.42,.18),mat('#15120f',rough=.9),(1.05,.8,.7)); tor(1.0,.09,(0,-.62,.2),P.b,(pi/2+.1,0,0),(1.06,.72,1)); sph(.5,(0,-1.0,.12),P.c); [sph(.3,(s*.78,-1.0,.2),P.c,(1.7,.35,.6),(0,-s*.12,0)) for s in(-1,1)]; [sph(.1,(s*.2,-1.45,.17),mat('#080808',rough=.02,coat=1)) for s in(-1,1)]
def o_signpost(P): cyl(.09,3.6,(0,0,-.2),P.c); [ext([[(-1.3*s,-.25),(.9*s,-.25),(1.3*s,0),(.9*s,.25),(-1.3*s,.25)]],.16,m,.04,(.25*s,-.12,z),(0,r,.12*s)) for s,z,m,r in((1,1.1,P.a,.05),(-1,.45,P.b,-.06),(1,-.2,P.a,.1))]
def o_stairs(P): n=9; [box(1.5,.5,.16+.0*i,(0,i*.42-1.6,i*.3-1.3),P.a if i%2 else P.b,.02) for i in range(n)]; [box(1.5,.06,.3,(0,i*.42-1.82,i*.3-1.45),P.a,.01) for i in range(n)]; box(1.2,.08,2.0,(0,2.05,2.2),P.c,.03); box(1.5,.14,2.3,(0,2.15,2.3),P.b,.03); sph(.06,(.42,1.98,2.1),P.b)
def o_door(P): box(1.9,.24,3.3,(0,.1,0),P.b,.03); box(1.55,.3,3.0,(0,.06,-.1),mat(P.cc,emit=2.5),.0); k=cnt(); box(1.5,.12,2.95,(.75,0,0),P.a,.03); [box(1.05,.16,z,(.75,0,c),P.a,.05) for c,z in((.75,1.0),(-.65,1.2))]; sph(.09,(1.35,-.12,-.05),P.b); grp(since(k),(-.77,-.12,-.1),(0,0,-1.0))
def o_tyremark(P): o_wheel(P)
def o_drill(P):
    n=600; R=.42; k=cnt()
    for ph in(0,pi): v=[]; [v.extend([( (.12)*math.cos(a:=ph+i/n*2*pi*3.6),.12*math.sin(a),z:=-1.6+3.0*i/n),(R*math.cos(a+.25)*(1-.0*i/n),R*math.sin(a+.25),z),(R*math.cos(a+1.15),R*math.sin(a+1.15),z+.03),(.12*math.cos(a+1.5),.12*math.sin(a+1.5),z)]) for i in range(n+1)]; mesh(v,[(4*i+j,4*i+j+1,4*i+5+j,4*i+4+j) for i in range(n) for j in range(3)],P.a,True,50)
    lathe([(0,-2.2),(.05,-2.12),(.4,-1.6),(.14,-1.5)],P.a,ang=40); cyl(.13,3.0,(0,0,-.1),P.a); cyl(.36,1.1,(0,0,1.9),P.b,v=6,bev=.03); cyl(.45,.3,(0,0,1.45),P.b); grp(since(k),(0,0,0),(0,.0,0))
def o_flask(P): lathe([(.3,1.6),(.36,1.6),(.3,1.5),(.3,.5),(1.25,-1.15),(1.2,-1.4),(0,-1.4)],mat('#ffffff',trans=1,rough=.01),ang=60); lathe([(0,-.3),(.74,-.3),(1.17,-1.12),(1.12,-1.32),(0,-1.32)],mat(P.ca,emit=.8,rough=.05),ang=50); random.seed(2); [sph(random.uniform(.05,.14),(random.gauss(0,.18),random.gauss(0,.15),-.2+random.uniform(0,2.6)),mat(P.cb,emit=.6,rough=.05,coat=1)) for _ in range(16)]
def o_goggles(P): ext([rnd(3.2,1.6,.72)],.8,mat('#101116',rough=.03,coat=1,metal=.6,film=360),.3); tor(1,.1,(0,.1,0),P.a,(pi/2,0,0),(1.62,.82,1.2)); tube([(1.55*math.cos(a),.2+1.9*math.sin(a),.0) for a in [i*pi/40 for i in range(41)]],.24,P.b)
def o_shades(P): [(ext([rnd(1.4,.95,.36,s*.85,0),rnd(1.16,.71,.28,s*.85,0)],.16,P.a,.04),ext([rnd(1.2,.76,.3,s*.85,0)],.05,mat('#0b0b10',rough=.02,coat=1,metal=.5,film=300 if P.arg else 0),.01,(0,.02,0)),tube([(s*1.55,.0,.25),(s*1.6,.5,.25),(s*1.55,1.7,.22),(s*1.5,2.1,-.15)],.07,P.a)) for s in(-1,1)]; tube([(-.2,0,.15),(0,-.05,.25),(.2,0,.15)],.07,P.a)
def o_magnifier(P): tor(1.0,.13,(0,0,.6),P.a,(pi/2,0,0)); lathe([(0,.1),(.5,.085),(.95,.02),(.95,-.02),(.5,-.085),(0,-.1)],mat('#f2fbff',trans=1,rough=0,ior=1.5),(0,0,.6),(pi/2,0,0),ang=90); k=cnt(); cyl(.1,.35,(0,0,-.2),P.b); cyl(.2,1.5,(0,0,-1.1),P.c,bev=.08); grp(since(k),(.75,0,-.15),(0,-.75,0)); 
def o_snail(P): 
    m=P.a; tube([((.04+.17*t)*math.cos(2*pi*t+.5)+.15,(-.1+.0*t),(.04+.17*t)*math.sin(2*pi*t+.5)+.55) for t in [i/260*4.2 for i in range(261)]],.46,m,res=14,radii=[.25+.8*i/260 for i in range(261)]); tube([(2.0,0,-.62),(1.2,0,-.62),(0,0,-.6),(-1.1,0,-.55),(-1.6,0,-.2),(-1.75,0,.3)],.34,P.b,radii=[.1,.6,1,1,.9,.8]); sph(.28,(-1.75,0,.35),P.b); [(tube([(-1.8,s*.1,.5),(-2.0,s*.22,1.05)],.04,P.b),sph(.085,(-2.0,s*.22,1.1),P.c)) for s in(-1,1)]
def o_puzzle(P):
    def edge(x0,y0,x1,y1,s):
        dx,dy=x1-x0,y1-y0; nx,ny=dy,-dx; P_=[]; 
        prof=[(0,0),(.36,0),(.4,.02),(.39,.07)]+[(.5+.14*math.sin(a),.17-.14*math.cos(a)) for a in [-2.3*-1*-1+i*4.6/20 for i in range(21)]]+[(.61,.07),(.6,.02),(.64,0)]
        prof=[(0,0),(.36,0),(.405,.03)]+[(.5-.145*math.sin(a),.185+.145*math.cos(a)) for a in [2.45-i*4.9/22 for i in range(23)]]+[(.595,.03),(.64,0)]
        return [(x0+dx*u+nx*w*s,y0+dy*u+ny*w*s) for u,w in prof]
    q=1.1; ext([edge(-q,-q,q,-q,1)+edge(q,-q,q,q,-1)+edge(q,q,-q,q,1)+edge(-q,q,-q,-q,-1)],.5,P.a,.07)
def o_pan(P): lathe([(1.35,.25),(1.45,.28),(1.2,-.2),(0,-.22),(0,-.12),(1.12,-.1)],P.a,ang=50); tube([(1.35,0,.15),(2.0,0,.35),(3.2,0,.45)],.13,P.b); flame((0,0,.15),.9)
def o_halo(P): tor(1.2,.12,(0,0,.9),mat(P.ca,emit=4),(.25,0,0)); [[sph(.3,(s*(.55+i*.36),.1+.05*j,.15+.17*i-.42*j-.05*i*i*.5),P.b,(1.3-.12*j,.28,2.2-.4*j),(0,s*(.55+.2*i+.12*j),0)) for i in range(5-j)] for s in(-1,1) for j in range(2)]
def o_pillow(P): 
    bpy.ops.mesh.primitive_cube_add(size=1); o=act(); o.scale=(2.6,.22,1.7); bpy.ops.object.transform_apply(scale=True); r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=.05; bpy.ops.object.modifier_apply(modifier='r'); cloth(o,26,press=4,grav=0,mass=.25,bend=.06,stiff=12,self_=False); put(o,P.a); sm(o,1)
    P.arg=='z' and [text('Z',P.b,s,.15,.03,(1.3+i*.45,-.2,1.2+i*.55),(0,.2,0)) for i,s in enumerate((.4,.55,.75))]
def o_tops(P): [(lathe([(0,-1.1),(.04,-1.05),(.2,-.6),(.85,.05),(.9,.2),(.7,.35),(.15,.45),(.1,1.0),(0,1.02)],m,(x,y,0),(0,r,0),ang=60),) for x,y,r,m in((-1.0,0,.22,P.a),(1.05,-.2,-.28,P.b))]
def o_cans(P): [(lathe([(0,-.5),(.45,-.5),(.48,-.45),(.45,-.4),(.45,.4),(.48,.5),(.43,.5),(.42,-.4),(0,-.4)],m,(x,0,z),(0,r,0),ang=40)) for x,z,r,m in((-1.7,.5,-1.2,P.a),(1.7,-.4,1.25,P.b))]; tube([(-1.25,0,.33),(0,0,-.25),(1.25,0,-.25)],.02,P.c) if False else tube([(-1.25+2.5*t,0,.33-.55*t-.35*math.sin(pi*t)) for t in [i/30 for i in range(31)]],.022,P.c)
def o_siren(P): cyl(1.2,.4,(0,0,-1.0),P.b,bev=.08); lathe([(0,1.2),(.5,1.15),(.85,.8),(.92,.2),(.92,-.8)],mat(P.ca,trans=.85,rough=.05,emit=.9),ang=90); box(.3,.1,.8,(0,0,.0),mat('#fff3df',emit=22),.03); [tube([(1.35*math.cos(a),0,.3+1.35*math.sin(a)),(1.85*math.cos(a),0,.3+1.85*math.sin(a))],.06,P.a) for a in [.15+i*(pi-.3)/8 for i in range(9)]]
def o_prism(P): ext([[(-1.3,-1.0),(1.3,-1.0),(0,1.25)]],1.0,mat('#ffffff',trans=1,rough=0,ior=1.5),.03); tube([(-3.4,-.1,-.75),(-.68,-.1,.1)],.035,mat('#ffffff',emit=12)); [tube([(.6,-.1,.15+.03*i),(3.4,-.1,-.2-.28*i)],.05,mat(c,emit=6)) for i,c in enumerate(('#ff2a1a','#ff8a12','#ffe11a','#2be04a','#1fa0ff','#7a2bff'))]
def o_dragonball(P): sph(1.5,(0,0,0),P.a); n=int(P.arg or 4); [ext([star(5,.3,.125)],.3,P.b,.02,(x,-1.33,z)) for x,z in ((-.38,.35),(.38,.35),(-.38,-.4),(.38,-.4))[:n]]
def o_waves(P): # field of spheres
    for i in range(17):
        for j in range(17): x,y=(i-8)*.36,(j-8)*.36; r=math.hypot(x,y); sph(.13,(x,y,.42*math.cos(r*2.4)),P.a if math.cos(r*2.4)<.5 else P.b)
def o_penrose(P): # impossible triangle, only from az 135 el 35.26 in ortho
    s=.5; L=5; q=s*1.0
    for i in range(L): box(q,q,q,(i*s,0,0),P.a,.0)
    for i in range(L): box(q,q,q,(L*s,i*s,0),P.b,.0)
    for i in range(L): box(q,q,q,(L*s,L*s,i*s),P.c,.0)
def o_eightball(P): sph(1.5,(0,0,0),P.a); k=cnt(); lathe([(0,1.515),(.35,1.475),(.72,1.335)],mat('#fbf8f1',rough=.15,coat=1),ang=90); t=text('8',mat('#0a0a0c'),.95,.01,.0,(0,0,1.53)); t.rotation_euler=(0,0,0); grp(since(k),(0,0,0),(pi/2-.12,0,-.22))
def o_mhelmet(P): sph(1.4,(0,0,0),P.a,(1,1.1,1.02)); k=mat('#07070a',rough=.02,coat=1,film=320,metal=.6); o=sph(1.2,(0,-.36,.12),k,(1.02,1.02,.5)); box(1.1,.6,.35,(0,-1.25,-.75),P.a,.14); [box(.2,.06,.06,(x,-1.57,-.75),mat('#0a0a0c'),.02) for x in(-.3,0,.3)]; box(.22,2.6,.05,(0,0,1.0),P.b,.02) if False else tube([(0,1.5*math.sin(a)*1.04,1.43*math.cos(a)) for a in [-.95+2.2*i/24 for i in range(25)]],.09,P.b)
def o_suitcase(P): box(2.6,.95,1.8,(0,0,0),P.a,.2); [box(2.66,1.0,.07,(0,0,z),P.b,.02) for z in(-.5,0,.5)] if P.arg=='ribs' else [box(.16,1.0,1.84,(x,0,0),P.b,.03) for x in(-.8,.8)]; tube([(-.4,0,.9),(-.4,0,1.25),(.4,0,1.25),(.4,0,.9)],.08,P.b); [box(.2,.12,.24,(x,-.48,.2),P.c,.04) for x in(-.8,.8)]; box(.7,.03,.45,(.1,-.49,-.35),P.c,.02,(0,.2,0))
def o_polaroid(P): k=cnt(); [(k2:=cnt(),box(2.0,.05,2.4,(0,0,0),mat('#fbf8f0',rough=.5),.02),box(1.7,.06,1.65,(0,-.005,.25),m,.0),cyl(.42,.07,(x,-.01,z),n,(pi/2,0,0),0) if i else None,grp(since(k2),l,r)) for i,(l,r,m,n,x,z) in enumerate((((-.5,.2,0),(0,-.2,0),P.b,P.a,0,0),((.55,0,-.1),(0,.16,0),P.a,P.c,.2,.35)))]
def o_rock(P): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1.3); o=act(); [setattr(v,'co',v.co.normalized()*(1.15+.45*noise.noise(v.co.normalized()*1.4+Vector((P.seed,0,0)))+.1*noise.noise(v.co*4))) for v in o.data.vertices]; put(o,P.a); d=o.modifiers.new('d','DECIMATE'); d.ratio=.22; box(2.4,2.4,.5,(0,0,-1.6),P.b,.03)
def o_spring(P): tube([(.85*math.cos(t),.85*math.sin(t),-1.6+3.2*(t/(2*pi*7))) for t in [i*2*pi*7/500 for i in range(501)]],.13,P.a,res=12); sph(.6,(0,0,2.2),P.b)
def o_snowglobe(P): sph(1.4,(0,0,.3),mat('#ffffff',trans=1,rough=0,ior=1.08)); lathe([(0,-.9),(1.0,-.9),(1.2,-1.1),(1.35,-1.7),(1.35,-1.8),(0,-1.8)],P.b,ang=40); sph(1.2,(0,0,-.95),mat('#ffffff',rough=.8),(1,1,.35)); [lathe([(0,z+.6),(r,z),(0,z+.05)],P.a,(0,0,0),ang=50) for z,r in((-.4,.5),(-.1,.4),(.2,.28))]; random.seed(1); [sph(.028,tuple(Vector((random.gauss(0,1),random.gauss(0,1),random.gauss(0,1))).normalized()*random.uniform(.5,1.2)+Vector((0,0,.4))),mat('#ffffff',emit=.6)) for _ in range(110)]
def o_flute(P): k=cnt(); cyl(.22,4.6,(0,0,0),bump(P.a,20,.2),(0,pi/2,0),.02); [tor(.235,.035,(x,0,0),P.b,(0,pi/2,0)) for x in(-2.1,-1.2,1.0,2.1)]; [cyl(.075,.04,(x,0,.215),mat('#120a06'),bev=0) for x in(-.7,-.4,-.1,.2,.5,.8)]; [tube([(2.1+.05*i,0,-.2),(2.2+.1*i,-.05,-1.2)],.03,P.c) for i in range(3)]; grp(since(k),(0,0,0),(.6,-.42,0))
def o_porch(P): box(1.3,1.3,.1,(0,0,1.0),P.a,.03); mesh([(-.75,-.75,1.05),(.75,-.75,1.05),(.75,.75,1.05),(-.75,.75,1.05),(0,0,1.75)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],P.a,False); [tube([(x*.6,y*.6,1.0),(x*.42,y*.42,-.9)],.05,P.a) for x in(-1,1) for y in(-1,1)]; box(1.0,1.0,.14,(0,0,-.95),P.a,.03); cyl(.3,1.0,(0,0,-.2),mat('#ffd991',emit=7),bev=.1); tor(.16,.04,(0,0,1.85),P.a,(pi/2,0,0)); tube([(0,0,2.0),(0,.6,2.35),(0,1.2,1.9)],.05,P.a); [sph(.06,l,mat('#fff6e0',rough=.8),(1.6,.5,1)) for l in((1.3,-.3,.6),(-1.2,-.4,.1),(1.0,-.5,-.6))]
def o_rope(P): [(cyl(.1,2.5,(x,0,-.3),P.b,bev=.02),sph(.2,(x,0,1.05),P.b),lathe([(0,-1.4),(.3,-1.45),(.55,-1.6),(0,-1.6)],P.b,(x,0,0),ang=50)) for x in(-1.8,1.8)]; tube([(-1.8+3.6*t,0,.75-1.1*math.sin(pi*t)) for t in [i/60 for i in range(61)]],.2,P.a,res=14)
def o_bus(P): box(3.8,1.2,1.9,(0,0,.1),P.a,.14); [box(3.5,1.23,.5,(0,0,z),mat('#ffdf9a',emit=2.2),.04) for z in(.0,.72)]; [box(.08,1.26,.52,(x,0,z),P.a,.01) for x in(-1.2,-.6,0,.6,1.2) for z in(0,.72)]; [cyl(.3,1.3,(x,0,-.85),mat('#0c0c0e',rough=.6),(pi/2,0,0),.05) for x in(-1.2,1.2)]; box(3.82,1.24,.1,(0,0,.38),P.b,.02); [sph(.1,(1.9,y,-.45),mat('#fff3cf',emit=12)) for y in(-.4,.4)]
def o_lighthouse(P): [lathe([(.75-.07*i,-1.8+.45*i),(.75-.07*(i+1),-1.8+.45*(i+1))],P.a if i%2 else P.b,ang=60) for i in range(6)]; cyl(.52,.1,(0,0,.95),P.c); cyl(.26,.5,(0,0,1.22),mat('#fff0b8',emit=12)); lathe([(0,1.95),(.4,1.5),(.38,1.46),(0,1.46)],P.c,ang=50); [lathe([(.1,0),(.95,3.6)],mat('#fff0b8',emit=.5,trans=1,rough=1),(0,0,1.22),(0,a,0)) for a in(pi/2-.05,-pi/2-.05)] if P.arg=='beam' else None; o=sph(1.5,(0,0,-2.4),mat('#2b2f3a',rough=.9),(1.3,1,.5))
def o_jersey(P): B=[(-.85,-1.6),(.85,-1.6),(.85,.6),(1.55,.15),(1.9,.75),(1.0,1.5),(.45,1.6)]+[(.4*math.cos(a),1.6-.4*math.sin(a)) for a in [i*pi/12 for i in range(1,12)]]+[(-.45,1.6),(-1.0,1.5),(-1.9,.75),(-1.55,.15),(-.85,.6)]; ext([B],.34,P.a,.12); text(P.arg or '13',P.b,1.4,.06,.01,(0,-.2,-.35)); [box(.12,.36,2.1,(s*.74,0,-.5),P.b,.02) for s in(-1,1)]
def o_three(P): [sph(.72,(1.15*math.cos(a),1.15*math.sin(a)*.6,.9*math.sin(a)*0+(.9 if i==0 else -.5)),m) for i,(a,m) in enumerate(((pi/2,P.a),(pi/2+2*pi/3,P.b),(pi/2-2*pi/3,P.c)))]
def o_banana(P): [tube([(1.5*math.cos(a)+dx,dy,1.5*math.sin(a)+1.0) for a in [pi+.35+i*(pi-.7)/30 for i in range(31)]],.34,P.a,res=3,radii=[.3+.75*math.sin(pi*i/30)**.5 for i in range(31)]) for dx,dy in((0,0),)]; [sph(.12,(1.5*math.cos(a),0,1.5*math.sin(a)+1.0),P.b) for a in(pi+.33,2*pi-.33)]
def o_briefcase(P): box(2.9,.8,1.9,(0,0,-.2),P.a,.1); box(2.94,.84,.06,(0,0,.1),P.b,.02); tube([(-.45,0,.75),(-.45,0,1.1),(.45,0,1.1),(.45,0,.75)],.09,P.a); [box(.3,.1,.22,(x,-.4,.1),P.b,.03) for x in(-.9,.9)]
def o_turbine(P):
    for q in range(20):
        a=q*2*pi/20; v=[]
        for i in range(13): r=.3+1.15*i/12; v+=[(r*math.cos(a+.5*i/12),-.28+.02*i,r*math.sin(a+.5*i/12)),(r*math.cos(a+.22+.5*i/12),.22,r*math.sin(a+.22+.5*i/12))]
        mesh(v,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(12)],P.a)
    tor(1.55,.16,(0,0,0),P.b,(pi/2,0,0)); lathe([(0,.55),(.12,.45),(.34,0),(.34,-.3),(0,-.3)],P.c,(0,0,0),(pi/2,0,0),ang=60)
def o_xring(P): pass
def o_barrier(P): k=cnt(); box(3.6,.18,.7,(0,0,.5),P.b,.03); [ext([[(x-.2,.15),(x+.15,.15),(x+.5,.85),(x+.15,.85)]],.2,P.a,.0) for x in(-1.5,-.8,-.1,.6,1.25)]; [box(.12,.5,2.4,(s*1.3,0,-.4),P.c,.02) for s in(-1,1)]; [sph(.2,(s*1.3,0,1.05),mat('#ff9a12',emit=6)) for s in(-1,1)]
def o_origami(P): # crane
    v=[(0,0,-.35),(-.9,0,.15),(.9,0,.15),(0,-.28,.0),(0,.28,.0),(-1.9,0,1.5),(1.8,0,1.6),(2.15,0,1.25),(-.2,-1.7,1.25),(.35,-.2,.3),(-.35,-.2,.3),(-.2,1.7,1.25),(.35,.2,.3),(-.35,.2,.3)]; f=[(0,1,3),(0,3,2),(0,4,1),(0,2,4),(1,5,3),(1,4,5),(2,3,6),(2,6,4),(6,7,3),(10,9,8),(13,11,12),(3,10,9),(4,12,13)]; o=mesh(v,f,P.a,False); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.02
def o_monas(P): lathe([(0,-1.9),(.2,-1.9),(.16,.9),(.12,1.2),(0,1.2)],P.a,n=4,ang=10); lathe([(1.3,-1.25),(.9,-1.5),(.35,-1.65),(.3,-1.9),(1.3,-1.1)],P.a,n=4,ang=10); box(.5,.5,.12,(0,0,1.22),P.a,.02); lathe([(0,0),(.16,.08),(.24,.25),(.14,.5),(0,.75)],P.b,(0,0,1.28),ang=90); box(3.4,3.4,.15,(0,0,-1.95),P.c,.02)
def o_beads(P): n=17; [sph(.26,(1.45*math.cos(a),0,1.45*math.sin(a)),P.a if i%4 else P.b) for i,a in enumerate([pi/2+i*2*pi/n for i in range(n)])]; sph(.36,(0,0,-1.85),P.b); [tube([(x,0,-2.1),(x*1.5,0,-3.0)],.025,P.c) for x in(-.12,-.06,0,.06,.12)]
def o_candy(P): sph(.95,(0,0,0),P.a); [tube([(.97*math.cos(t)*math.sin(pi*u),.97*math.sin(t)*math.sin(pi*u),.97*math.cos(pi*u)) for u,t in [(i/30,k+i/30*2.2) for i in range(31)]],.05,P.b) for k in [j*2*pi/6 for j in range(6)]]; [lathe([(.12,0),(.75,.7),(.72,.75),(.1,.06)],P.b,(s*.9,0,0),(0,s*pi/2,0),ang=80) for s in(-1,1)]
def o_jelly(P): v=[];K=120;J=30; [v.append(((1.25-.35*(j/J)**1.5)*(1+.09*abs(math.cos(a*5)))*math.cos(a)*(1 if j<J else 1),(1.25-.35*(j/J)**1.5)*(1+.09*abs(math.cos(a*5)))*math.sin(a),-1+1.7*math.sin(pi/2*j/J))) for j in range(J+1) for a in [2*pi*i/K for i in range(K)]]; f=[(j*K+i,j*K+(i+1)%K,(j+1)*K+(i+1)%K,(j+1)*K+i) for j in range(J) for i in range(K)]+[tuple(J*K+i for i in range(K))]; o=mesh(v,f,mat(P.ca,trans=.75,rough=.06,sss=.2,coat=1),True,60); cyl(1.9,.1,(0,0,-1.06),P.b,bev=.04); sph(.3,(0,0,.98),P.c)
def o_towers(P): [box(.7,.7,h,(x,y,h/2-1.5),m,.03) for x,y,h,m in((-1.3,.2,1.8,P.b),(-.45,0,3.2,P.a),(.45,.1,2.4,P.c),(1.3,.2,1.4,P.a))]
def o_monolith(P): box(1.3,.5,3.2,(0,0,0),P.a,.02)
def o_ice2(P): o_ice(P)
def o_island(P): o=lathe([(0,.1),(1.6,.05),(1.5,-.15),(1.1,-.6),(.5,-1.2),(.15,-1.9),(0,-2.0)],bump(P.b,6,.8,.2),n=14,ang=5); cyl(1.62,.14,(0,0,.08),P.a,bev=.05,v=40); box(.7,.6,.6,(-.3,.1,.45),mat('#fbf6ea',rough=.5),.02); ext([[(-.5,0),(.5,0),(0,.5)]],.75,P.c,.02,(-.3,.1,.75)); lathe([(0,1.2),(.38,.45),(0,.45)],P.a,(.75,.1,0),ang=60); cyl(.06,.4,(.75,.1,.3),P.b); [sph(.3,(x,-.6,z),mat('#ffffff',rough=.9),(1.8,.8,.6)) for x,z in((-1.5,-.7),(1.4,-1.2),(1.7,.9))]
def o_fingers(P): pass
def o_beltcar(P): pass
def o_guitar(P): # flying V
    k=cnt(); ext([[(-.28,.55),(.28,.55),(.42,.2),(1.45,-1.95),(1.05,-2.25),(.72,-2.05),(0,-.55),(-.72,-2.05),(-1.05,-2.25),(-1.45,-1.95),(-.42,.2)]],.36,P.a,.07); ext([[(-.12,-.35),(.12,-.35),(.1,2.55),(-.1,2.55)]],.16,P.b,.02,(0,-.18,0)); ext([[(-.1,2.5),(.1,2.5),(.34,3.25),(0,3.0),(-.34,3.25)]],.2,P.a,.03,(0,-.15,0)); st=mat('#ffffff',metal=1,rough=.12); [tube([(-.075+i*.03,-.28,-.3),((-.075+i*.03)*.9,-.27,2.75)],.0055,st) for i in range(6)]; [box(.3,.1,.09,(0,-.22,z),st,.03) for z in(-.1,.16)]; grp(since(k),(0,0,0),(0,.35,.3))
# ---------- 2026-12-17: five new beats ----------
def o_lemonade(P):
    k0=cnt(); g=mat('#ffffff',trans=1,rough=.0,ior=1.12); lathe([(0,-1.5),(.72,-1.5),(.78,-1.45),(1.02,1.35),(1.05,1.4),(1.0,1.41),(.96,1.36),(.73,-1.3),(0,-1.3)],g,ang=50)
    lathe([(0,-1.28),(.71,-1.28),(.915,.86),(0,.86)],mat('#ffd92e',rough=.15,coat=.3,emit=.22),ang=50); random.seed(3)
    for i in range(5): a=i*1.26; box(.46,.46,.46,(.42*math.cos(a),.42*math.sin(a),.82+.07*(i%3)),mat('#ffffff',trans=1,rough=.04,ior=1.2),.06,(.5*i,.7*i,.3*i))
    for o in list(col())[k0:]:
        if o.data.materials and o.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value>.9: o.visible_shadow=False
    d=Vector((.36,.05,1)).normalized(); q=d.to_track_quat('Z','Y').to_euler()
    for i in range(22): cyl(.1,.172,Vector((-.18,-.1,-.9))+d*(.17*i),P.b if i%2 else P.c,q,0)
    L=(1.02,-.25,1.28); R=(0,0,-.35); ext([circ(.62)],.13,P.a,.03,L,R); ext([circ(.55)],.145,P.c,.02,L,R); [ext([[(.07*math.cos(a+.39),.07*math.sin(a+.39))]+[(.49*math.cos(a+.08+.62*t/6),.49*math.sin(a+.08+.62*t/6)) for t in range(7)]],.16,P.a,.02,L,R) for a in [i*pi/4 for i in range(8)]]
    sph(.6,(-1.5,.2,-.92),bump(P.a,60,.25),(1.18,.95,.95),(0,.2,.4)); sph(.12,(-2.2,.06,-.78),P.a,(1.2,1,1)); leaflet(.8,.22,P.b if False else mat('#2f8f3a',rough=.4,coat=.4),.7,(-1.35,.1,-.4),12)
def o_henna(P):
    """mandala of petals, facing -Y"""
    def petal(r0,ln,w,y,m,n,off=0,d=.09):
        for i in range(n):
            a=2*pi*(i+off)/n; poly=[(w*math.sin(pi*t)**.9*(1 if k else -1)*(1-.25*t),r0+ln*t) for k in(1,0) for t in ([j/18 for j in range(19)] if k else [1-j/18 for j in range(1,18)])]; poly=[(x*math.cos(a)-z*math.sin(a),x*math.sin(a)+z*math.cos(a)) for x,z in poly]; ext([poly],d,m,.03,(0,y,0))
    def dots(R,n,r,y,m,off=0): [sph(r,(R*math.sin(2*pi*(i+off)/n),y,R*math.cos(2*pi*(i+off)/n)),m) for i in range(n)]
    cyl(2.02,.12,(0,.22,0),P.b,(pi/2,0,0),.04); tor(2.02,.05,(0,.16,0),P.a,(pi/2,0,0)); petal(1.18,.80,.21,.10,P.a,16); petal(1.22,.55,.11,.02,P.c,16,0,.1); dots(1.93,32,.055,.08,P.c,.5)
    tor(1.17,.035,(0,.04,0),P.a,(pi/2,0,0)); petal(.50,.66,.19,-.02,P.c,12); petal(.54,.46,.10,-.10,P.b,12,0,.1); dots(1.08,24,.05,-.02,P.a,.5); petal(.14,.42,.12,-.12,P.a,8); tor(.5,.03,(0,-.06,0),P.a,(pi/2,0,0)); sph(.17,(0,-.2,0),P.b,(1,.6,1)); dots(.30,8,.035,-.2,P.c,.5)
def o_static(P):
    box(2.7,1.5,2.1,(0,.2,0),P.a,.24); box(2.5,.1,1.9,(0,-.52,0),P.b,.2); m=mat('#ffffff',rough=.15,coat=1).copy(); nt=m.node_tree; b=nt.nodes['Principled BSDF']; tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(62,1,46); sn=nt.nodes.new('ShaderNodeVectorMath'); sn.operation='FLOOR'; wn=nt.nodes.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions='3D'; r=nt.nodes.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.34; e[0].color=hexc('#07070a'); e[1].position=.72; e[1].color=hexc('#ffffff'); x=e.new(.55); x.color=hexc(mix_('#8f97b5'))
    nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],sn.inputs[0]); nt.links.new(sn.outputs[0],wn.inputs['Vector']); nt.links.new(wn.outputs['Value'],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color']); nt.links.new(r.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.9
    o=box(1.75,.16,1.42,(-.24,-.58,.04),m,.14); tor(1,.001,(0,3,0),P.b)
    for z in(.55,.12): cyl(.17,.14,(.95,-.6,z),P.c,(pi/2,0,0),.03); box(.05,.06,.26,(.95,-.69,z),P.b,.01,(0,.6*z,0))
    [box(.36,.05,.035,(.95,-.58,-.28-.1*i),P.c,.01) for i in range(4)]; sph(.16,(0,.3,1.12),P.b,(1.6,1,.7)); [tube([(0,.3,1.12),(sx*1.0,.3,2.5+.1*sx)],.028,mat('#d9dae0',metal=1,rough=.12)) for sx in(-1,1)]; [sph(.07,(sx*1.0,.3,2.5+.1*sx),P.c) for sx in(-1,1)]; [box(.22,.22,.34,(sx*.95,.1,-1.2),P.b,.05) for sx in(-1,1)]
def mix_(h): return h
def o_deadair(P):
    """studio sign that went dark, hanging by one cable"""
    e=bpy.data.objects.new('E',None); col().link(e); k=len(col())
    box(3.5,.62,1.35,(0,0,0),P.a,.12); box(3.28,.1,1.13,(0,-.31,0),P.b,.08); box(3.16,.06,1.01,(0,-.37,0),mat('#1b1214',rough=.08,coat=1),.06); text('ON AIR',mat('#5d5357',rough=.22,coat=.6),.86,.07,.015,(0,-.42,-.01),sp=1.06); [cyl(.07,.1,(sx*1.5,-.37,sz*.45),P.c,(pi/2,0,0)) for sx in(-1,1) for sz in(-1,1)]; [cyl(.09,.2,(sx*1.35,0,.75),P.c) for sx in(-1,1)]
    for o in list(col())[k:]:
        if o.parent is None: o.parent=e
    e.rotation_euler=(0,math.radians(19),0); t=math.radians(19); A=Vector((-1.35*math.cos(t)+.85*math.sin(t),0,1.35*math.sin(t)+.85*math.cos(t))); o=tube([A,A+Vector((.02,0,16))],.035,P.c); o.name='long'
    B=Vector((1.35*math.cos(t)+.85*math.sin(t),0,-1.35*math.sin(t)+.85*math.cos(t))); tube(crv([B,B+Vector((.12,-.1,.5)),B+Vector((.62,-.2,.55)),B+Vector((.75,-.25,-.05)),B+Vector((.55,-.25,-.5))],10),.035,P.c); [tube([B+Vector((.55,-.25,-.5)),B+Vector((.55+dx,-.25+dy,-.72))],.012,mat('#e08a3a',metal=1,rough=.2)) for dx,dy in((-.07,0),(0,.04),(.07,-.02),(.03,-.06))]
def o_halodebt(P):
    tor(1.35,.15,(0,0,.75),P.a,(.34,.16,0)); s=Vector((.42,-1.22,.42)); tube(crv([s+Vector((0,0,.17)),s+Vector((.10,-.2,-.12)),s+Vector((.02,-.16,-.55)),s+Vector((.04,-.1,-.82))],10),.018,P.c)
    L=(.46,-1.32,-1.18); rot=(0,-.12,.22); ext([[(-.52,-.8),(.52,-.8),(.52,.42),(.24,.74),(-.24,.74),(-.52,.42)],circ(.09,0,.5,24)],.06,P.c,.015,L,rot); tor(.12,.028,(.50,-1.36,-.69),P.a,(pi/2,0,.22)); text('IOU',P.b,.52,.05,.01,(.475,-1.42,-1.05),(0,-.12,.22)); [box(w,.03,.045,(.44+dx,-1.40,-1.50-.13*i),P.b,.005,(0,-.12,.22)) for i,(w,dx) in enumerate(((.7,0),(.46,-.12)))]

# ---------- 18 Dec 2026: the household set ----------
def jn(objs,m,vox=.05,smth=12):
    """weld separate parts into one soft shape"""
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]; bpy.ops.object.convert(target='MESH'); bpy.ops.object.join(); o=act(); o.select_set(False)
    r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=vox; r.use_smooth_shade=True; q=o.modifiers.new('q','SMOOTH'); q.factor=.5; q.iterations=smth; return put(o,m)
def links(A,B,m,n=None,r=.09,t=.026):
    A,B=Vector(A),Vector(B); d=B-A; n=n or max(2,int(d.length/(r*2.5))); q=d.to_track_quat('X','Z')
    for i in range(n):
        o=tor(r,t,A+d*((i+.5)/n),m,s=(1.5,1,1)); o.rotation_mode='QUATERNION'; from mathutils import Quaternion; o.rotation_quaternion=q@Quaternion((1,0,0),pi/2*(i%2)); o.name='long'
def o_porchswing(P):
    e=bpy.data.objects.new('E',None); col().link(e); k=cnt(); W=3.3
    [box(W,.2,.09,(0,-.55+i*.25,-.5),P.a,.035) for i in range(5)]; [box(.26,.1,1.15,(-W/2+.2+i*(W-.4)/8,.62+0*i,.12),P.a,.035) for i in range(9)]; box(W,.13,.2,(0,.6,.74),P.a,.05); box(W,.16,.16,(0,-.66,-.62),P.a,.04); box(W,.16,.16,(0,.6,-.62),P.a,.04)
    for sx in(-1,1): x=sx*(W/2-.04); box(.17,1.4,.11,(x,-.05,.12),P.a,.045); box(.14,.14,.62,(x,-.6,-.2),P.a,.04)
    jn([sph(.5,(-.82,-.1,-.24),P.b,(1.45,1.05,.42))],P.b,.05,4); o=box(.95,.3,.9,(.78,.32,.1),P.b,.14,(-.22,.12,.1)); [box(.97,.32,.07,(.78,.32+0*z,.1+z),P.c,.03,(-.22,.12,.1)) for z in(-.2,.2)]
    for sx in(-1,1):
        x=sx*(W/2-.04); links((x,-.55,.18),(x,.02,2.0),P.c); links((x,.6,.84),(x,.02,2.0),P.c); links((x,.02,2.0),(x,.02,9),P.c)
    for o in list(col())[k:]:
        if o.parent is None: o.parent=e
    e.rotation_euler=(math.radians(-7),0,0)
def o_kettle(P):
    lathe([(0,-1.1),(1.18,-1.1),(1.3,-1.0),(1.34,-.8),(1.22,-.1),(.95,.45),(.62,.72),(.6,.78)],P.a,ang=80); lathe([(.66,.74),(.6,.86),(.35,.98),(0,1.02)],P.a,ang=80); tor(.63,.045,(0,0,.77),P.c); sph(.17,(0,0,1.17),P.b); cyl(.06,.16,(0,0,1.04),P.c); lathe([(1.2,-1.12),(1.24,-1.2),(0,-1.2)],P.c,ang=50)
    tube(crv([(.95,0,-.45),(1.4,0,-.2),(1.68,0,.35),(2.0,0,.72)],12),.27,P.a,radii=None); 
    o=cyl(.2,.3,(2.06,0,.79),P.c,(0,.82,0),.03); o=sph(.15,(2.2,0,.92),P.b)
    H=crv([(-.95,0,.5),(-1.12,0,1.25),(-.62,0,1.95),(.0,0,2.1),(.62,0,1.95),(1.02,0,1.35),(.9,0,.55)],14); tube(H,.065,P.c,raw=True); n=len(H); tube(H[int(n*.3):int(n*.7)],.15,P.b,raw=True); [sph(.12,(x,0,.5),P.c) for x in(-.95,.9)]
    w=mat('#ffffff',rough=.9,emit=.35); [sph(r,(2.5+x,0,1.15+z),w) for x,z,r in((.02,.08,.13),(.22,.3,.2),(.5,.5,.27),(.42,.82,.2),(.78,.86,.16))]
def sockp(s=1): return [(x*s,y*s) for x,y in crv([(-.27,1.0),(-.27,.0),(-.25,-.35),(-.1,-.62),(.35,-.7),(.78,-.68),(.95,-.46),(.82,-.22),(.45,-.14),(.29,.05),(.27,.35),(.27,1.0)],8)]
def o_sockdrawer(P):
    W=3.0
    box(W,1.5,2.9,(0,.2,0),P.a,.07); box(W+.2,1.72,.14,(0,.14,1.5),P.a,.05)
    for z in(.92,-.92): box(W-.28,.12,.78,(0,-.58,z),P.a,.04); [sph(.1,(x,-.74,z),P.c) for x in(-.7,.7)]
    box(W-.28,.1,.8,(0,-1.75,0),P.a,.04); [sph(.11,(x,-1.88,.0),P.c) for x in(-.7,.7)]; [box(.08,1.3,.7,(x,-1.12,0),P.c,.02) for x in(-W/2+.2,W/2-.2)]; box(W-.3,.06,.74,(0,-.55,0),mat('#140f12',rough=.9),0); box(W-.4,1.2,.06,(0,-1.15,-.3),P.c,0)
    C=[P.b,fin(P.cc,'velvet'),mat('#ffffff',rough=.8),mat('#16161a',rough=.8)]; random.seed(4)
    for i,(x,z,r,s) in enumerate(((-.95,-.48,.1,.78),(-.1,-.66,-.08,.9),(.88,-.44,.12,.8))):
        m=C[i%3 if i<2 else 0]; l=(x,-1.93,z); R=(0,r,0); ext([sockp(s)],.17,m,.07,l,R)
        n=C[(i+1)%3]; [ext([rnd(.57*s,.1*s,.03,0,y*s)],.19,n,.03,l,R) for y in(.84,.62,.4)]; ext([circ(.2*s,.74*s,-.45*s)],.19,n,.06,l,R)
    for i in range(9): sph(.27,(-1.1+i*.275,-1.2-.2*(i%2),.22+.1*math.sin(i*2.1)),C[i%4],(1,1.1,.72),(.4*i,.3*i,.5*i))
def o_fruitbowl(P):
    lathe([(0,-1.2),(.62,-1.2),(.66,-1.12),(.5,-1.0),(1.25,-.62),(1.75,-.02),(1.85,.12),(1.78,.13),(1.6,-.05),(1.1,-.5),(0,-.72)],P.a,ang=60)
    st=mat('#4a2b17',rough=.7)
    def app(l,s,m): lathe([(0,-.82),(.3,-.95),(.75,-.7),(1.0,.0),(.9,.6),(.5,.86),(.2,.76),(0,.58)],m,l,(.15,.2,0),ang=80).scale=(s,)*3; tube([(l[0],l[1],l[2]+.55*s),(l[0]+.12*s,l[1],l[2]+1.15*s)],.05*s,st)
    app((-.78,-.3,.42),.62,mat('#d2140f',rough=.2,coat=1)); app((.1,.45,.66),.66,mat('#8fc12c',rough=.2,coat=1)); o=sph(.58,(.55,-.55,.36),bump(mat('#ff8a14',rough=.38,coat=.4),70,.35)); sph(.05,(.5,-1.06,.6),mat('#3f6b22')); sph(.52,(1.05,.2,.4),bump(mat('#ffd21f',rough=.35,coat=.4),70,.3),(1.2,.95,.95),(0,.3,.5))
    for j in range(3):
        a=.25*(j-1); Q=[(-1.05+2.1*t,-.05+.22*j,.72+.18*j+.75*(1-(2*t-1)**2)) for t in [i/14 for i in range(15)]]; tube(Q,.2,mat('#ffcf1a',rough=.35,coat=.3),raw=True,radii=[.22]+[.6]+[.85]+[1]*9+[.85,.6,.25]); [sph(.065,Q[i],st) for i in(0,14)]
    g=mat('#5b1f7a',rough=.12,coat=1); random.seed(2); WO=[(-1.2,.5),(-1.0,.5),(-.62,1.25),(-.02,1.75),(.12,1.85)]; WI=[(-.72,0),(-.5,1.1),(-.05,1.6),(.13,1.78)]
    def wall(W,z): # bowl radius at height z on the outer or inner face (profile above), so no grape cuts through the wall
        for (z0,r0),(z1,r1) in zip(W,W[1:]):
            if z0<=z<=z1: return r0+(r1-r0)*(z-z0)/(z1-z0)
        return W[-1][1]
    for i in range(15):
        x,y,z=-1.35+.23*(i%4)-.1*(i//4)+random.uniform(-.04,.04),-.95-.1*(i//4)+random.uniform(-.05,.05),.22-.25*(i//4); r=math.hypot(x,y)
        if z<.14:
            ro,ri=wall(WO,z),wall(WI,z)
            if ri-.19<r<ro+.19: k=(ri-.19 if r-ri<ro-r else ro+.19)/r; x,y=x*k,y*k # move to the nearer face
        elif r>1.45: z=max(z,.34) # over the rim lip: rest on top of it
        sph(.17,(x,y,z),g)
    for a,r,z in((-2.55,1.82,.33),(-2.4,1.82,.33),(-2.25,1.82,.33),(-2.48,2.02,.17),(-2.32,2.02,.17)): # grapes over the lip join the inside and hanging parts into one bunch
        sph(.17,(r*math.cos(a),r*math.sin(a),z),g)
    tube([(-1.0,-.85,.4),(-.8,-.6,.75)],.035,st)
def o_paperroute(P):
    pap=mat('#f1ece0',rough=.9); ink=mat('#2a2926',rough=.9)
    def roll(l,rz,ry=0,s=1):
        k=cnt(); S=[]; n=240
        for i in range(n+1): a=i/n*2*pi*6.2; r=.12+.4*i/n; S.append((r*math.cos(a),r*math.sin(a)))
        v=[(x,yy,z) for x,z in S for yy in(-1.55,1.55)]; f=[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)]; o=mesh(v,f,pap); q=o.modifiers.new('s','SOLIDIFY'); q.thickness=.022
        tor(.54,.035,(0,-.12,0),P.a,(pi/2,0,0)); tor(.54,.035,(0,.06,0),P.a,(pi/2,0,0))
        for i in range(34):
            y=-1.44+i*.085
            if abs(y+.03)<.2 or i in(2,3): continue
            for c,(a0,a1) in enumerate(((-.75,-.12),(.0,.63),(.75,1.38),(1.5,2.13))):
                if i<2 and c in(0,3): continue
                e=a0+(a1-a0)*(1 if (i*3+c)%5 else .55); tube([(.531*math.sin(t),y,.531*math.cos(t)) for t in [a0+(e-a0)*u/8 for u in range(9)]],.011 if i>3 else .034,ink,raw=True)
        grp(since(k),l,(0,ry,rz),s)
    roll((-.58,0,-.5),.06); roll((.55,.1,-.5),-.05); roll((0,0,.46),.35,.2)
def o_laundry(P):
    W=2.6; box(W,2.2,3.1,(0,0,0),P.a,.16); box(W-.2,.06,.5,(0,-1.1,1.16),P.c,.05); tor(.92,.14,(0,-1.13,-.22),P.c,(pi/2,0,0)); cyl(.86,.1,(0,-1.1,-.22),mat('#0e1014',rough=.6),(pi/2,0,0))
    random.seed(6); C=[P.b,mat('#ffffff',rough=.85),fin(P.cc,'velvet'),mat('#ffc60a',rough=.85),mat('#2b4bff',rough=.85)]
    for i in range(13):
        a=i*.62; r=.28+.026*i; Q=[((r+.05*math.sin(5*t))*math.cos(a+t),-1.17-.05*math.sin(3*t+i),-.22+(r+.05*math.sin(5*t))*math.sin(a+t)) for t in [u*.16 for u in range(12)]]; tube(Q,.12,C[i%5],raw=True,radii=[.3,.6,.85]+[1]*6+[.85,.6,.3])
    gl=mat('#ffffff',trans=1,rough=.0,ior=1.1); o=sph(.86,(0,-1.2,-.22),gl,(1,.3,1)); o.visible_shadow=False; cyl(.2,.16,(.82,-1.17,1.16),P.b,(pi/2,0,0)); box(.04,.06,.2,(.82,-1.27,1.2),P.c,.01); [cyl(.085,.1,(.1+i*.24,-1.15,1.16),P.b if i==0 else mat('#d8d4cb',rough=.4),(pi/2,0,0)) for i in range(2)]; box(.85,.1,.26,(-.75,-1.12,1.16),mat('#16181c',rough=.15,coat=1),.04); box(.1,.2,.34,(.98,-1.22,-.22),P.b,.04); [cyl(.12,.14,(x,y,-1.6),mat('#1b1b1f')) for x in(-1,1) for y in(-.8,.8)]
def o_bikechain(P):
    T=26; R=1.32; G=[]
    for i in range(T):
        a=2*pi*i/T; w=2*pi/T
        for da,r in((-.5,R-.1),(-.22,R-.06),(-.1,R+.12),(.1,R+.12),(.22,R-.06)): G.append((r*math.cos(a+da*w),r*math.sin(a+da*w)))
    H=[circ(.2)]+[[(x+.68*math.cos(q),y+.68*math.sin(q)) for x,y in circ(.27)] for q in [i*2*pi/5+.3 for i in range(5)]]; ext([G]+H,.09,P.a,.02); ext([circ(.34),circ(.2)],.2,P.c,.03); [cyl(.05,.2,(.98*math.cos(i*2*pi/5+.95),0,.98*math.sin(i*2*pi/5+.95)),P.b,(pi/2,0,0)) for i in range(5)]
    pit=2*pi*(R+.02)/T; L=[]; n=int(T*.66); a0=math.radians(-62)
    for i in range(n+1): a=a0+i*2*pi/T; L.append((R*math.cos(a)*1.0,R*math.sin(a)))
    x,z=L[-1]; dx,dz=L[-1][0]-L[-2][0],L[-1][1]-L[-2][1]; th=math.atan2(dz,dx)
    for i in range(9): th+= .16 if i<7 else -.25; x+=pit*math.cos(th); z+=pit*math.sin(th); L.append((x,z))
    x,z=L[0]; th=math.atan2(L[0][1]-L[1][1],L[0][0]-L[1][0])
    for i in range(8): th+=(-.02 if i<3 else .3); x+=pit*math.cos(th); z+=pit*math.sin(th); L.insert(0,(x,z))
    pl=[]
    for i in range(len(L)-1):
        A,B=L[i],L[i+1]; c=((A[0]+B[0])/2,(A[1]+B[1])/2); t=math.atan2(B[1]-A[1],B[0]-A[0]); d=pit; y=.13 if i%2 else .085; out=[]
        for u in range(40):
            f=u/40*2*pi; cx=d/2 if math.cos(f)>0 else -d/2; px=cx+.105*math.cos(f); pz=.105*math.sin(f)
            if abs(math.cos(f))<.3: pz*=.8
            out.append((c[0]+px*math.cos(t)-pz*math.sin(t),c[1]+px*math.sin(t)+pz*math.cos(t)))
        for sy in(-1,1): ext([out],.035,P.b if i%2 else P.c,.008,(0,sy*y,0))
    [cyl(.055,.34,(x,0,z),P.c,(pi/2,0,0),.01,24) for x,z in L]
def o_coffeemug(P):
    lathe([(0,-1.1),(.9,-1.1),(1.0,-1.0),(1.02,.95),(1.0,1.02),(.94,1.0),(.9,.9),(.9,-.9),(0,-.95)],P.a,ang=55); lathe([(1.026,.2),(1.035,.19),(1.035,-.35),(1.026,-.36)],P.b,ang=50); cyl(.9,.04,(0,0,.74),mat('#3a1c0c',rough=.08,coat=1),bev=0); [tor(.2+.17*i,.018,(.12,-.1,.765),mat('#b98552',rough=.4),s=(1,.8,.4)) for i in range(3)]
    tube(crv([(.95,0,.62),(1.5,0,.62),(1.78,0,.1),(1.5,0,-.5),(.95,0,-.6)],14),.14,P.a,raw=True)
    d=mat('#3a1c0c',rough=.1,coat=1); [(tube([(1.04*math.sin(a),-1.04*math.cos(a),1.0),(1.05*math.sin(a),-1.05*math.cos(a),1.0-h)],.06,d),sph(.085,(1.05*math.sin(a),-1.05*math.cos(a),1.0-h),d,(1,.7,1.2))) for a,h in((-.45,.55),(-.25,.95),(.02,.4))]; tube([(1.0*math.sin(a),-1.0*math.cos(a),1.02) for a in [-.6+i*.08 for i in range(10)]],.065,d,raw=True)
    cyl(1.75,.1,(0,0,-1.18),P.c,bev=.05); tor(1.62,.07,(0,0,-1.1),P.c); k=cnt(); tube([(0,0,0),(0,0,1.7)],.045,mat('#e8e6e0',metal=1,rough=.15)); sph(.22,(0,0,1.85),mat('#e8e6e0',metal=1,rough=.15),(.8,.3,1.2)); grp(since(k),(-1.25,-1.15,-.98),(0,pi/2-.02,.35)); w=mat('#fff6e6',rough=.6); box(.36,.36,.3,(1.25,-.95,-.96),w,.04,(0,0,.4))
def o_shoebox(P):
    W,D,H=3.0,1.8,1.15; [box(*s,l,P.a,.02) for s,l in(((W,.06,H),(0,-D/2,0)),((W,.06,H),(0,D/2,0)),((.06,D,H),(-W/2,0,0)),((.06,D,H),(W/2,0,0)),((W,D,.06),(0,0,-H/2)))]; box(1.3,.03,.55,(-.65,-D/2-.035,0),P.c,.01); [box(w,.02,.05,(-.65-.5+w/2,-D/2-.06,.14-.12*i),mat('#1a1a1e',rough=.8),0) for i,w in enumerate((.9,.65,.8))]
    k=cnt(); box(W+.14,D+.14,.05,(0,0,.16),P.b,.02); [box(*s,l,P.b,.02) for s,l in(((W+.14,.05,.36),(0,-D/2-.06,0)),((W+.14,.05,.36),(0,D/2+.06,0)),((.05,D+.14,.36),(-W/2-.06,0,0)),((.05,D+.14,.36),(W/2+.06,0,0)))]; grp(since(k),(.35,.72,1.42),(-.95,.1,-.12))
    t=mat('#fffaf2',rough=.95); random.seed(8)
    for i in range(16): x=-1.3+i*.173; v=[];f=[]; a=random.uniform(-.5,.5); h=random.uniform(.5,1.05); v=[(x-.32,-.75+.4*random.random(),.2),(x+.34,-.6+.5*random.random(),.2),(x+.2+a*.3,-.2+.5*random.random(),.2+h),(x-.2,.5*random.random(),.2+h*.7)]; mesh(v,[(0,1,2,3)],t,False)
    for s,l in((1,(-.4,0)),(-1,(.6,0))):
        Q=crv([(l[0],-.3,.35),(l[0]+.1*s,-.75,.95),(l[0]+.35*s,-1.08,.6),(l[0]+.25*s,-1.15,-.1),(l[0]+.75*s,-1.3,-.5),(l[0]+1.3*s,-1.75,-.54)],14); tube(Q,.055,P.c if s>0 else P.b,raw=True); cyl(.062,.26,Q[-1],mat('#1a1a1e',rough=.2),(pi/2,0,math.atan2(Q[-1][1]-Q[-3][1],Q[-1][0]-Q[-3][0])+pi/2))
def o_backseat(P):
    W=3.6
    for sx in(-1,1):
        n=5; w=(W/2-.12)/n
        for i in range(n): x=sx*(.1+w*(i+.5)); box(w*.99,.5,1.75,(x,.55,.55),P.a,.2,(-.16,0,0)); box(w*.99,1.75,.5,(x,-.45,-.55),P.a,.2,(.05,0,0))
    box(.24,.44,1.7,(0,.5,.5),P.b,.1,(-.16,0,0)); box(.24,1.7,.44,(0,-.45,-.56),P.b,.1,(.05,0,0)); box(W+.1,1.6,.3,(0,-.35,-.9),P.b,.1); [box(.95,.3,.5,(sx*.95,.78,1.75),P.a,.16,(-.16,0,0)) for sx in(-1,1)]; [cyl(.035,.4,(sx*.95+d,.74,1.42),P.c,(-.16,0,0)) for sx in(-1,1) for d in(-.25,.25)]
    for sx,a in((-1,0),(1,0)):
        A=Vector((sx*1.68,.3,1.5)); B=Vector((sx*.22,-.48,-.25)); pts=[A.lerp(B,t)+Vector((0,-.18-.22*math.sin(pi*t),.0)) for t in [i/16 for i in range(17)]]; v=[];d=(B-A).normalized(); q=Vector((d.z,0,-d.x)).normalized()*.11
        for p in pts: v+=[tuple(p+q),tuple(p-q)]
        o=mesh(v,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(16)],P.c if sx<0 else P.c); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.03; box(.26,.12,.3,tuple(pts[-1]),mat('#d8d8dc',metal=1,rough=.15),.03,(0,.75*sx,0)); box(.28,.16,.26,(sx*.2,-.68,-.36),P.b,.04); box(.12,.03,.1,(sx*.2,-.77,-.34),mat('#e3210c',rough=.3),.01)
def o_rainboots(P):
    def boot(l,rz,ry=0,rx=0):
        k=cnt(); a=[cyl(.5,1.75,(0,0,.5),P.a,bev=.05),sph(.52,(0,-.1,-.5),P.a,(1,1.1,1)),sph(.5,(0,-.62,-.62),P.a,(1.02,1.35,.78))]; jn(a,P.a,.05,10)
        lathe([(.44,1.1),(.5,1.2),(.56,1.28),(.6,1.4),(.57,1.46),(.5,1.45),(.46,1.3),(.4,.4),(0,.3)],P.b,ang=70); b=ext([[(x*.56,y*1.0-.42+(0)) for x,y in circ(1,n=72)]],.17,P.b,.04,(0,0,-1.0),(-pi/2,0,0)); [ext([rnd(.15,.09,.02)],.04,P.b,.01,(x,-1.42,-1.04)) for x in(-.1,.1)] if False else 0
        tube([(.5*math.sin(t),-.5*math.cos(t),.95) for t in [i*.2-.7 for i in range(8)]],.035,P.b,raw=True); box(.16,.06,.2,(.36,-.4,.95),P.c,.02,(0,0,.7)); grp(since(k),l,(rx,ry,rz))
    boot((-.62,.05,0),-.35); boot((.68,-.1,-.37),.75,math.radians(0),math.radians(-0)) if False else boot((.66,0,0),.3,.0)
def o_candlewax(P):
    random.seed(11); h=1.35; lathe([(0,h-.12),(.3,h-.1),(.42,h+.02),(.5,h+.05),(.55,h-.04),(.54,-1.05),(0,-1.05)],P.a,ang=75); parts=[]
    for i in range(13):
        a=i*2*pi/13+random.uniform(-.12,.12); L=random.choice((.5,.8,1.2,1.6,1.95)); r=random.uniform(.075,.12); c,s=math.cos(a),math.sin(a); tube([(.5*c,.5*s,h+.0),(.57*c,.57*s,h-.12),(.58*c,.58*s,h-L)],r,P.a); sph(r*1.45,(.58*c,.58*s,h-L),P.a,(1,1,1.35))
    for a,d in((-1.9,.5),(-1.2,.75),(-.6,.5),(2.6,.5),(1.2,.55)): sph(.34,(d*math.cos(a),d*math.sin(a),-1.04),P.a,(1.5,1.2,.28))
    lathe([(0,-1.16),(1.05,-1.14),(1.3,-.98),(1.36,-1.0),(1.12,-1.24),(.5,-1.3),(0,-1.3)],P.b,ang=70); tor(.3,.075,(1.55,0,-1.08),P.b,(pi/2,0,0)); tube([(0,0,h-.1),(.02,0,h+.16),(.07,0,h+.3)],.026,mat('#1b1411')); lathe([(0,0),(.11,.07),(.155,.25),(.08,.58),(0,.85)],mat('#ffb54a',emit=9),(.07,0,h+.2),ang=90); lathe([(0,0),(.05,.05),(.065,.18),(0,.4)],mat('#fff4d2',emit=18),(.07,-.11,h+.23),ang=90)
def o_cornerstore(P):
    box(3.4,1.9,2.5,(0,.2,0),P.a,.04); box(3.6,2.1,.2,(0,.2,1.35),P.c,.04); box(3.5,.14,.5,(0,-.8,1.02),P.c,.03); text('OPEN LATE',P.b,.36,.06,.012,(0,-.9,1.01),sp=1.08)
    lit=mat('#ffe2a0',emit=1.6); box(1.75,.1,1.15,(-.6,-.76,-.2),lit,.01); [box(1.85,.14,.07,(-.6,-.79,z),P.c,.01) for z in(-.8,.4)]; [box(.07,.14,1.25,(x,-.79,-.2),P.c,.01) for x in(-1.5,-.6,.3)]; random.seed(3); C=['#e3210c','#2b4bff','#0b8d5b','#ff8a14','#f3b9c8','#16161a']
    for z in(-.72,-.3): box(1.7,.12,.04,(-.6,-.86,z),P.c,0); [cyl(.075,.22+.06*(i%3),(-1.36+i*.17,-.88,z+.15),mat(C[(i*5+int(z*10))%6],rough=.3),bev=.02,v=32) for i in range(10)]
    box(.95,.1,1.7,(1.02,-.76,-.36),P.c,.02); box(.72,.1,1.35,(1.02,-.8,-.28),lit,.01); sph(.06,(.7,-.9,-.4),P.b); box(.5,.04,.2,(1.02,-.87,.05),P.b,.02)
    n=10; w=3.5/n
    for i in range(n):
        x=-1.75+w*(i+.5); m=P.b if i%2 else mat('#fffaf0',rough=.7); mesh([(x-w/2,-.78,.76),(x+w/2,-.78,.76),(x+w/2,-1.55,.4),(x-w/2,-1.55,.4)],[(0,1,2,3)],m,False).modifiers.new('s','SOLIDIFY').thickness=.04; ext([[(x-w/2,.42)]+[(x+w/2*math.cos(pi+pi*t/10),.3+w/2*math.sin(pi+pi*t/10)) for t in range(11)]+[(x+w/2,.42)]],.04,m,0,(0,-1.56,0))
    box(4.3,3.0,.14,(0,-.15,-1.32),mat('#b9b4aa',rough=.9),.05); k=cnt(); [box(.5,.4,.3,(0,0,z),mat('#c98a45',rough=.8),.03) for z in(0,.32)]; [sph(.1,(-.14+.14*i,-.05+.1*(i%2),.52),mat('#ff8a14',rough=.4)) for i in range(3)]; grp(since(k),(-1.5,-1.15,-1.08),(0,0,.15))
def o_hosereel(P):
    R=[]; n=4; 
    for j in range(3):
        for i in range(5): tor(.72+.21*j,.115,(0,-.44+.22*i,0),P.a,(pi/2,0,0))
    for y in(-.66,.66): ext([circ(1.5),circ(1.28)],.09,P.b,.03,(0,y,0)); [box(.16,.09,2.6,(0,y,0),P.b,.03,(0,a,0)) for a in(0,pi/3,-pi/3)]; cyl(.3,.14,(0,y,0),P.c,(pi/2,0,0))
    cyl(.12,1.7,(0,0,0),P.c,(pi/2,0,0)); box(.1,.12,.8,(.35,-.86,.2),P.c,.03,(0,1.1,0)); cyl(.1,.4,(.7,-1.05,.4),P.b,(pi/2,0,0)); [tube([(sx*1.5,y,-1.75),(0,y,.0)],.075,P.c) for sx in(-1,1) for y in(-.8,.8)]; [tube([(sx*1.5,-.9,-1.75),(sx*1.5,.9,-1.75)],.075,P.c) for sx in(-1,1)]
    Q=crv([(-1.14,-.1,0),(-1.16,-.35,-.7),(-1.25,-.9,-1.35),(-.7,-1.5,-1.68),(.35,-1.6,-1.68),(1.1,-1.3,-1.68),(1.9,-1.35,-1.55),(2.25,-1.4,-1.1)],14); tube(Q,.115,P.a,raw=True); d=Vector(Q[-1])-Vector(Q[-4]); q=d.to_track_quat('Z','Y').to_euler(); e=Vector(Q[-1]); d.normalize(); cyl(.16,.4,e+d*.1,P.b,q,.03); cyl(.12,.5,e+d*.5,P.c,q,.03,r2=.2); w=mat('#ffffff',trans=1,rough=0,ior=1.25); sph(.13,e+d*1.0,w); sph(.09,e+d*1.28+Vector((.08,0,0)),w); sph(.06,e+d*1.5+Vector((.2,0,-.02)),w)
def o_lamppost(P):
    tube([(0,0,-2.6),(0,0,1.6)],.1,P.a); lathe([(0,-2.75),(.62,-2.75),(.62,-2.6),(.45,-2.5),(.36,-2.1),(.22,-1.95),(.16,-1.6),(.1,-1.5)],P.a,ang=50); [lathe([(.1,z-.1),(.17,z-.05),(.17,z+.05),(.1,z+.1)],P.b,ang=50) for z in(-.9,.6)]
    for sx in(-1,1):
        tube(crv([(0,0,1.0),(sx*.35,0,1.45),(sx*.85,0,1.6),(sx*1.12,0,1.35),(sx*1.12,0,1.1)],12),.055,P.a,raw=True); tor(.17,.035,(sx*.42,0,1.08),P.a,(pi/2,0,0)); x=sx*1.12; lathe([(0,1.12),(.1,1.1),(.42,.82),(.44,.76),(.1,.76),(0,.76)],P.a,(x,0,0),ang=40); sph(.33,(x,0,.48),mat('#ffe3a3',emit=11)); lathe([(0,.1),(.12,.14),(.16,.22),(.1,.26)],P.b,(x,0,0),ang=50)
    lathe([(0,2.75),(.06,2.6),(.1,2.5),(.5,2.28),(.52,2.2),(.1,2.2),(0,2.2)],P.a,ang=40); sph(.4,(0,0,1.9),mat('#ffe3a3',emit=11)); lathe([(.1,1.5),(.22,1.52),(.26,1.6),(.1,1.6)],P.b,ang=50)
def o_busticket(P):
    def tk(w,h):
        O=[(-w/2,-h/2),(w/2,-h/2)]; n=9
        for i in range(n): y0=-h/2+h*(i+.5)/n; O+=[(w/2-.085*math.sin(t*pi/8),y0-.085*math.cos(t*pi/8)) for t in range(9)]
        O+=[(w/2,h/2),(-w/2,h/2)]
        for i in range(n): y0=h/2-h*(i+.5)/n; O+=[(-w/2+.085*math.sin(t*pi/8),y0+.085*math.cos(t*pi/8)) for t in range(9)]
        return O
    def one(l,ry,m,m2,y):
        k=cnt(); W,H=3.7,1.75; ext([tk(W,H),circ(.15,1.2,.42),circ(.15,.55,-.5)],.07,m,.012); t=-.05; text('BUS',m2,.95,.03,.004,(-.72,t,.2),sp=.98); text('ONE WAY',m2,.25,.03,.003,(-.73,t,-.42),sp=1.12); [box(.014,.03,.02+.0*i,(.42,t,-.8+i*.1),m2,0) for i in range(17)]
        random.seed(5); x=.62
        while x<1.58: w=random.choice((.02,.035,.06)); (abs(x-1.2)>.25) and box(w,.03,.36,(x,t,.42) if False else (x,t,.38),m2,0); x+=w+random.choice((.03,.05))
        text('0417',m2,.26,.03,.003,(1.15,t,-.5),f='Inter-700.ttf'); grp(since(k),l,(0,ry,0))
    one((.12,.3,.42),-.32,P.b,P.a,0); one((0,0,-.28),.16,P.a,P.b,0)
def o_screendoor(P):
    k=cnt(); W,H=2.0,3.9; [box(.2,.14,H,(sx*(W/2-.1),0,0),P.a,.03) for sx in(-1,1)]; [box(W,.14,h,(0,0,z),P.a,.03) for z,h in((H/2-.11,.22),(-H/2+.2,.4),(-.35,.2))]; g=mat('#2a2c30',rough=.5)
    v=[];f=[]; L=[]
    for i in range(45): L.append((.008,.008,H-.3,(-W/2+.2+i*(W-.4)/44,0,.05)))
    for i in range(88): L.append((W-.3,.008,.008,(0,0,-H/2+.35+i*(H-.55)/87)))
    boxes(L,g); [box(.05,.06,1.0,(x,-.02,-1.0),P.a,.015) for x in(-.45,0,.45)]; [ext([[(sx*(W/2-.2),s*(z0)),(sx*(W/2-.2),s*(z0-.42)),(sx*(W/2-.62),s*z0)]],.07,P.a,.015,(0,0,0)) for sx in(-1,1) for s,z0 in((1,H/2-.22),)]
    tube([(W/2-.1,-.1,-.12),(W/2-.1,-.26,-.06),(W/2-.1,-.26,.28),(W/2-.1,-.1,.34)],.035,P.c); moth=P.b; [mesh([(0,-.06,0),(s*.3,-.16,.2),(s*.34,-.12,-.02),(s*.14,-.06,-.16)],[(0,1,2,3)],moth,False) for s in(-1,1)]; 
    for o in list(col())[-2:]: o.location=(-.32,0,.95)
    sph(.045,(-.32,-.07,.93),P.c,(.8,.8,2.2)); grp([o for o in list(col())[k:] if o.parent is None],(-.1,-.05,0),(0,0,-.55))
    k2=cnt(); [box(.24,.3,H+.5,(x,.35,.1),P.c,.03) for x in(-1.28,1.28)]; box(2.8,.3,.26,(0,.35,H/2+.28),P.c,.03); box(3.2,1.3,.16,(0,-.1,-H/2-.2),P.c,.04); box(.12,.12,.3,(-1.1,.12,1.1),P.b,.02); box(.12,.12,.3,(-1.1,.12,-1.1),P.b,.02)
def o_parkinglot(P):
    W,D=4.6,3.6; box(W,D,.3,(0,0,-.3),bump(mat(P.ca,rough=.92),90,.35),.06); ln=mat('#fffaf0',rough=.7); [box(.07,1.35,.02,(-1.95+i*.98,.95,-.14),ln,0) for i in range(5)]; box(3.98,.07,.02,(0,1.62,-.14),ln,0); [box(.07,.9,.02,(-1.95+i*.98,-1.3,-.14),ln,0) for i in range(5)]
    [box(.62,.14,.1,(-1.46+i*.98,1.42,-.1),P.c,.03) for i in range(4)]
    k=cnt(); B=P.b; box(.62,1.2,.26,(0,0,.12),B,.09); box(.54,.62,.24,(0,.06,.34),B,.1); gl=mat('#0f1218',rough=.05,coat=1); box(.48,.64,.15,(0,.06,.35),gl,.05); box(.56,.5,.13,(0,.06,.35),gl,.04); box(.5,.56,.05,(0,.06,.455),B,.02); [cyl(.125,.1,(x,y,.0),mat('#0c0c0e',rough=.6),(0,pi/2,0)) for x in(-.3,.3) for y in(-.36,.36)]; [sph(.05,(x,-.6,.14),mat('#fff3cf',emit=8)) for x in(-.2,.2)]; [sph(.045,(x,.6,.14),mat('#ff2a1a',emit=4)) for x in(-.2,.2)]; grp(since(k),(.52,.82,.0),(0,0,.0),1.06)
    tube([(-2.05,-1.5,-.2),(-2.05,-1.5,1.75)],.045,P.c); tube([(-2.05,-1.5,1.7),(-1.5,-1.5,1.82)],.035,P.c); box(.4,.16,.07,(-1.4,-1.5,1.83),P.c,.02,(0,-.2,0)); box(.3,.1,.03,(-1.4,-1.5,1.79),mat('#ffe3a3',emit=12),0,(0,-.2,0)); ext([rnd(.4,.5,.06)],.05,P.b,.01,(2.0,1.35,.85)); text('P',mat('#fffaf0',rough=.5),.42,.03,.004,(2.0,1.31,.85)); tube([(2.0,1.4,-.2),(2.0,1.4,.9)],.03,P.c); box(1.1,.5,.02,(-.95,-.2,-.14),ln,0) if False else None

def o_tincan(P):
    """tin can telephone"""
    def can(l,rz,rx,m,lab):
        k=cnt(); H=1.5; pr=[(.62,H/2),(.66,H/2+.03),(.68,H/2),(.66,H/2-.04)]
        for i in range(27): z=H/2-.08-i*(H-.16)/26; pr.append((.655+.014*math.cos(i*pi) if i<6 or i>20 else .65,z))
        pr+=[(.66,-H/2+.04),(.68,-H/2),(.66,-H/2-.03),(.6,-H/2-.0),(.56,-H/2+.05),(0,-H/2+.05)]; lathe(pr,m,ang=40); lathe([(.62,H/2),(.61,-H/2+.1),(0,-H/2+.1)],m,ang=50)
        lathe([(.662,.42),(.67,.4),(.67,-.4),(.662,-.42)],lab,ang=50); lathe([(.673,.12),(.676,.1),(.676,-.1),(.673,-.12)],P.c,ang=50); sph(.06,(0,0,-H/2+.0),P.c); g=grp(since(k),l,(rx,0,rz)); bpy.context.view_layer.update(); return g.matrix_world@Vector((0,0,-H/2))
    t=mat('#d9dce0',metal=1,rough=.18); A=can((-1.15,.25,.55),.75,1.15,t,P.a); B=can((1.15,-.45,-.45),-2.2,1.25,t,P.b)
    Q=crv([tuple(A),tuple(A+Vector((-.2,.7,-.5))),(-.6,1.0,-1.1),(.0,.1,-1.22),(.45,-.6,-1.15),(-.2,-.95,-1.2),(-.75,-.3,-1.2),(.1,.5,-1.18),(1.1,1.0,-1.0),tuple(B+Vector((.15,.65,.1))),tuple(B)],16); tube(Q,.03,P.c,raw=True)
def o_tinroof(P):
    """small shack under a corrugated roof, rain bouncing off"""
    box(2.3,1.9,1.35,(0,0,-.55),P.a,.03); ext([[(-1.15,0),(1.15,0),(0,.95)]],1.9,P.a,.01,(0,0,.1)); box(.62,.1,1.0,(-.45,-.97,-.72),P.c,.03); sph(.05,(-.25,-1.05,-.72),P.b); box(.6,.1,.5,(.5,-.97,-.4),mat('#ffdf9a',emit=2.0),.01); [box(*s,l,P.c,.01) for s,l in(((.7,.12,.06),(.5,-.98,-.13)),((.7,.12,.06),(.5,-.98,-.67)),((.05,.12,.5),(.5,-.98,-.4)),((.06,.12,.6),(.18,-.98,-.4)),((.06,.12,.6),(.82,-.98,-.4)))]
    t=mat(P.cb,metal=1,rough=.3) ; n=150
    for sx in(-1,1):
        a=math.atan2(.95,1.15); L=1.82; v=[];f=[]
        for i in range(n+1):
            y=-1.25+2.5*i/n; h=.055*math.sin(i/n*2*pi*13)
            for u in(0,1): x=u*L*math.cos(a); z=1.12-u*L*math.sin(a); v.append((sx*(x+h*math.sin(a)),y,z+h*math.cos(a)))
        f=[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)]; o=mesh(v,f,t); q=o.modifiers.new('s','SOLIDIFY'); q.thickness=.025
    tube([(0,-1.28,1.17),(0,1.28,1.17)],.085,t,raw=True); box(3.4,3.0,.14,(0,-.1,-1.3),mat('#b9a58a',rough=.9),.06)
    w=mat('#ffffff',rough=.1,coat=1,emit=.25); random.seed(4)
    for i in range(16): x=random.uniform(-1.9,1.9); y=random.uniform(-1.3,.4); z=1.5+random.uniform(.1,1.2); tube([(x,y,z),(x+.06,y,z+.3)],.022,w)
    for i in range(9): sx=random.choice((-1,1)); u=random.uniform(.15,1.4); y=random.uniform(-1.2,.2); [sph(.035,(sx*(u*.77+.12*d),y,1.32-u*.64+.1*(1-abs(d))),w) for d in(-1,0,1)]

# ---------- 18 Dec 2026, second lot ----------
def o_backyard(P):
    gr=bump(mat(P.ca,rough=.95),160,.9,.05); box(4.6,3.4,.34,(0,0,-1.2),mat('#7a4a2a',rough=.95),.05); box(4.6,3.4,.12,(0,0,-1.0),gr,.05); w=P.b
    for i in range(15): x=-2.2+i*.315; ext([[(-.115,0),(.115,0),(.115,.85),(0,1.05),(-.115,.85)]],.06,w,.012,(x,1.55,-.94))
    for i in range(7): y=1.35-i*.315; ext([[(-.115,0),(.115,0),(.115,.85),(0,1.05),(-.115,.85)]],.06,w,.012,(-2.22,y,-.94),(0,0,pi/2))
    for z in(-.7,-.3): box(4.5,.05,.1,(0,1.6,z),w,.01); box(.05,2.3,.1,(-2.17,.45,z),w,.01)
    tr=mat('#6b4226',rough=.8); tube([(-1.15,.75,-.95),(-1.12,.75,.1),(-1.05,.72,.9)],.15,tr,radii=[1.35,1,.8]); tube([(-1.1,.75,.35),(-.6,.6,.8),(-.15,.45,.95)],.07,tr); lf=bump(mat('#2f8f3a',rough=.7),30,.6,.06); [sph(r,l,lf,(1,1,.88)) for r,l in((.8,(-1.1,.7,1.35)),(.6,(-1.65,.55,1.05)),(.58,(-.55,.6,1.35)),(.5,(-1.05,.3,1.75)),(.36,(-.2,.45,1.2)))]
    [tube([(-.12+dx,.35,1.0),(-.12+dx,.2,-.35)],.014,mat('#e8d9b5',rough=.8)) for dx in(-.1,.1)]; tor(.27,.1,(-.12,.2,-.52),mat('#17171a',rough=.6),(pi/2,0,.35))
    lathe([(0,0),(.72,0),(.8,.06),(.84,.24),(.78,.28),(.72,.22),(.68,.1),(0,.08)],P.c,(1.15,-.55,-.94),ang=60); cyl(.7,.04,(1.15,-.55,-.76),mat('#7fd4f2',rough=.05,coat=1),bev=0); sph(.15,(1.35,-.65,-.66),mat('#ffd21f',rough=.3,coat=1)); sph(.1,(1.45,-.72,-.48),mat('#ffd21f',rough=.3,coat=1)); cyl(.03,.12,(1.56,-.78,-.49),mat('#ff7a1f',rough=.4),(0,pi/2,-.4),r2=.01)
def o_lunchbox(P):
    W=2.7; k=cnt(); ext([rnd(W,1.75,.22)],1.05,P.a,.05); [ext([rnd(W+.04,1.79,.24),rnd(W-.1,1.65,.18)],.07,P.c,.02,(0,y,0)) for y in(-.5,.5)]; box(W+.02,1.06,.03,(0,0,.28),mat('#1a1a1e',rough=.6),0)
    for sx in(-.75,.75): box(.28,.07,.42,(sx,-.55,.27),P.c,.02); box(.16,.06,.2,(sx,-.6,.2),P.b,.02)
    tube(crv([(-.55,0,.86),(-.55,0,1.12),(-.35,0,1.3),(.35,0,1.3),(.55,0,1.12),(.55,0,.86)],10),.06,P.c,raw=True); tube([(-.34,0,1.3),(.34,0,1.3)],.1,P.b)
    ext([star(5,.5,.21)],.05,P.b,.01,(0,-.545,-.28)); grp(since(k),(-.45,0,0),(0,0,.0))
    k=cnt(); lathe([(0,-.9),(.4,-.9),(.43,-.85),(.43,.45),(.36,.6),(.36,.66)],P.b,ang=50); cyl(.435,.28,(0,0,-.35),P.c,bev=.01); lathe([(.4,.6),(.4,1.08),(.34,1.14),(0,1.14)],mat('#e9ecef',metal=1,rough=.18),ang=50); tube(crv([(.4,0,1.0),(.66,0,.98),(.66,0,.7),(.4,0,.7)],10),.045,mat('#e9ecef',metal=1,rough=.18),raw=True); grp(since(k),(1.55,-.45,.02),(0,0,-.4))
    k=cnt(); lathe([(0,.78-.28),(.12,.67),(.35,.95),(.75,.8),(1.0,.25),(.98,-.25),(.75,-.75),(.35,-.98),(0,-.9)],mat('#d2140f',rough=.2,coat=1),ang=80,sub=1); tube([(0,0,.5),(.1,0,1.25)],.06,mat('#4a2b17')); grp(since(k),(-1.55,-1.05,-.55),(0,.15,0),.34)
def o_paperplane(P):
    m=mat(P.ca,rough=.85); e=mat(P.cb,rough=.85); N_=(1.95,0,0); 
    def q(v,f,mm): o=mesh(v,f,mm,False); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.018; return o
    q([N_,(-1.5,-1.35,.42),(-1.5,-.14,.16)],[(0,1,2)],m); q([N_,(-1.5,1.35,.42),(-1.5,.14,.16)],[(0,2,1)],m); q([N_,(-1.5,-.14,.16),(-1.5,-.02,-.62)],[(0,1,2)],e); q([N_,(-1.5,.14,.16),(-1.5,.02,-.62)],[(0,2,1)],m); q([N_,(-.35,-.42,.185),(-.35,-.1,.12)],[(0,1,2)],e); q([N_,(-.35,.42,.185),(-.35,.1,.12)],[(0,2,1)],e)
    grp([o for o in list(col()) if o.parent is None],(.35,0,.35),(.35,-.38,.28)); Q=crv([(-1.35,.25,-.35),(-2.1,.4,-.75),(-2.35,.5,-1.35),(-1.75,.5,-1.65),(-1.35,.5,-1.2),(-1.9,.5,-.95),(-2.9,.5,-1.25),(-3.6,.5,-2.0)],12); n=len(Q)
    for i in range(0,n-4,7): tube(Q[i:i+4],.035,P.c,raw=True)
def o_pocketchange(P):
    den=bump(mat(P.ca,rough=.9),220,.5,.02); st=mat(P.cb,rough=.6); O=[(-1.35,1.2),(1.35,1.2),(1.35,-.75),(0,-1.5),(-1.35,-.75)]; box(5.2,.2,5.2,(0,.32,0),den,.02); ext([O],.16,den,.05,(0,.02,0)); box(2.78,.22,.32,(0,-.0,1.12),den,.05)
    def stitch(a,b):
        a,b=Vector(a),Vector(b); n=max(2,int((b-a).length/.15))
        for i in range(n): p=a.lerp(b,(i+.2)/n); r=a.lerp(b,(i+.75)/n); tube([tuple(p),tuple(r)],.02,st)
    for k_ in(.1,.2):
        I=[(-1.35+k_,.95),(-1.35+k_,-.75+k_*.6),(0,-1.5+k_*1.15),(1.35-k_,-.75+k_*.6),(1.35-k_,.95)]; [stitch((I[i][0],-.075,I[i][1]),(I[i+1][0],-.075,I[i+1][1])) for i in range(4)]
    [stitch((-1.3,-.12,z),(1.3,-.12,z)) for z in(1.03,1.22)]; [cyl(.085,.06,(x,-.13,1.12),P.c,(pi/2,0,0)) for x in(-1.25,1.25)]
    g=mat('#e0b040',metal=1,rough=.22); s=mat('#dfe3e8',metal=1,rough=.18); c=mat('#b4693a',metal=1,rough=.25); random.seed(5)
    def coin(l,r,m,rot):
        k=cnt(); ext([circ(r)],.07,m,.015); ext([circ(r*.93),circ(r*.82)],.085,m,.008); ext([star(5,r*.45,r*.2)],.085,m,.008); grp(since(k),l,rot)
    for i,(x,z,r,m) in enumerate(((-.85,1.5,.38,s),(-.25,1.72,.44,g),(.42,1.52,.34,c),(.95,1.66,.4,s),(.1,1.38,.36,s),(-.55,1.3,.33,c),(.72,1.3,.36,g))): coin((x,.12+.015*i,z),r,m,(.1,random.uniform(-.4,.4),random.uniform(-.25,.25)))
    coin((1.65,-.1,-.4),.36,g,(0,.4,.3)); coin((1.85,-.12,-1.35),.3,c,(0,.9,-.3)); coin((-1.75,-.1,-1.5),.36,s,(0,.2,.4))
def o_fireescape(P):
    box(3.6,.5,5.0,(0,.6,0),P.a,.02); br=mat(mixc(P.ca,'#000000',.22),rough=.9)
    for j in range(27):
        z=-2.42+j*.186; box(3.62,.505,.022,(0,.6,z),br,0); [box(.022,.505,.17,(x+(.2 if j%2 else 0),.598,z+.093),br,0) for x in[-1.7+i*.4 for i in range(9)] if abs(x+(.2 if j%2 else 0))<1.78]
    lit=mat('#ffdc93',emit=2.0); dk=mat('#1c2533',rough=.1,coat=1); fr=mat('#f4ead8',rough=.6)
    for r in range(3):
        for x in(-1.0,1.0): z=-1.45+r*1.62; box(.82,.1,1.05,(x,.33,z),fr,.02); box(.68,.1,.9,(x,.3,z),lit if (r,x) in((0,1.0),(1,-1.0),(2,1.0)) else dk,0); box(.7,.12,.05,(x,.29,z),fr,0); box(.94,.2,.08,(x,.3,z-.56),fr,.02)
    m=P.b
    for r in range(3):
        z=-2.02+r*1.62; [box(3.3,.035,.045,(0,-.0-.14*i,z),m,0) for i in range(6)]; box(3.34,.05,.1,(0,-.74,z),m,.01); [box(.05,.95,.07,(x,-.27,z),m,0) for x in(-1.65,0,1.65)]; [tube([(-1.65,-.74,z+h),(1.65,-.74,z+h)],.024,m) for h in(.55,.28)]; [tube([(x,-.74,z),(x,-.74,z+.55)],.018,m) for x in[-1.65+i*.3 for i in range(12)]]; [tube([(x,-.74,z+.55),(x,.2,z+.55)],.024,m) for x in(-1.65,1.65)]
        if r<2:
            s=1 if r%2==0 else -1; A=Vector((-1.2*s,-.45,z)); B=Vector((.9*s,-.45,z+1.6))
            for dy in(-.2,.2): tube([tuple(A+Vector((0,dy,0))),tuple(B+Vector((0,dy,0)))],.032,m); tube([tuple(A+Vector((0,dy,.42))),tuple(B+Vector((0,dy,.42)))],.02,m)
            [box(.16,.42,.025,tuple(A.lerp(B,(i+.5)/11)),m,0) for i in range(11)]
    lathe([(0,0),(.13,0),(.17,.24),(0,.24)],P.c,(1.35,-.5,-.38),ang=50); [leaflet(.4,.09,mat('#2f9a46',rough=.4),a,(1.35,-.5,-.15),8) for a in(.5,1.2,1.9,2.6)]
def mixc(a,b,t): x=[int(a[i:i+2],16) for i in(1,3,5)]; y=[int(b[i:i+2],16) for i in(1,3,5)]; return '#%02x%02x%02x'%tuple(int(p+(q-p)*t) for p,q in zip(x,y))
def o_keyring(P):
    tor(.78,.05,(0,0,1.05),P.c,(pi/2,0,0)); tor(.78,.05,(0,.1,1.05),P.c,(pi/2,0,0))
    def key(m,a,sh,y):
        k=cnt(); L=1.95; hd=circ(.46,0,-.5) if sh==0 else rnd(.9,.86,.2,0,-.5) if sh==1 else [(.5*math.cos(t)*(1+.16*math.cos(3*t)),-.5+.5*math.sin(t)*(1+.16*math.cos(3*t))) for t in [i*2*pi/72 for i in range(72)]]
        ext([hd,circ(.14,0,-.26)],.11,m,.025); T=[(-.12,-.85),(.12,-.85),(.12,-2.5),(0,-2.65),(-.12,-2.5)]; ext([T],.1,m,.02); [ext([rnd(w,.1,.02,-.12-w/2+.04,z)],.1,m,.015) for w,z in((.2,-1.75),(.3,-1.95),(.16,-2.15),(.26,-2.35))]; box(.04,.115,1.35,(.03,0,-1.65),mat('#5a5a60',metal=1,rough=.3),0); grp(since(k),(.78*math.sin(a),y,1.05-.78*math.cos(a)+.22),(0,-a,0))
    key(mat('#e2b23c',metal=1,rough=.2),-.42,0,.04); key(mat('#dfe3e8',metal=1,rough=.15),.02,1,-.1); key(mat('#c0693a',metal=1,rough=.22),.45,2,.06)
    k=cnt(); ext([rnd(.95,1.5,.22,0,-.75),circ(.12,0,-.2)],.12,P.a,.04); text('VG',P.b,.46,.05,.008,(0,-.08,-.85)); grp(since(k),(.78*math.sin(1.15),-.05,1.05-.78*math.cos(1.15)+.16),(0,-.95,0)); tube([(0,0,1.83),(0,0,9)],.02,P.c).name='long'
def o_bottlecap(P):
    def cap(l,rot,s,m,lab,face=True):
        k=cnt(); n=21; v=[];f=[]; N2=n*16; prof=[(0,.24,0),(.72,.24,0),(.86,.2,0),(.95,.1,.2),(1.02,-.08,.75),(1.07,-.24,1)]
        for r,z,q in prof:
            for i in range(N2): a=2*pi*i/N2; rr=r+q*.055*math.cos(n*a); v.append((rr*math.cos(a),rr*math.sin(a),z))
        for j in range(len(prof)-1):
            for i in range(N2): f.append((j*N2+i,j*N2+(i+1)%N2,(j+1)*N2+(i+1)%N2,(j+1)*N2+i))
        o=mesh(v,f,m,True,50); q=o.modifiers.new('s','SOLIDIFY'); q.thickness=.035; q.offset=-1
        if face: cyl(.7,.012,(0,0,.247),lab,bev=0); o=ext([star(5,.5,.21)],.03,P.c,.006); o.rotation_euler=(0,0,0); o.matrix_world=Matrix.Translation((0,0,.262))
        else: cyl(.84,.02,(0,0,.16),lab,bev=0)
        grp(since(k),l,rot,s)
    cap((-.15,0,.35),(1.12,.0,-.12),1.25,P.a,P.b); cap((1.35,-.75,-.95),(.12,.1,.3),.62,P.b,P.a); cap((-1.35,-.8,-.92),(2.75,.1,.2),.62,P.c,mat('#e8e2d4',rough=.7),False); cap((.25,-1.45,-1.0),(.05,-.06,1.0),.5,P.c if False else P.a,P.c)
def o_pillowfort(P):
    def pil(l,s,m,rot):
        k=cnt(); o=box(1,1,1,(0,0,0),m,0); o.modifiers.clear(); o.modifiers.new('a','SUBSURF').levels=0
        bpy.data.objects.remove(o); n=26; v=[];f=[]
        for sg in(1,-1):
            for i in range(n+1):
                for j in range(n+1): x=-1+2*i/n; y=-1+2*j/n; h=((1-x**4)*(1-y**4))**.42; p=1-.1*(1-abs(y))*abs(x)**3; v.append((x*(1-.07*(1-y*y)),y*(1-.07*(1-x*x)),sg*.36*h+.015*math.sin(7*x+3*y)*h))
        m_=(n+1)**2
        for i in range(n):
            for j in range(n): a=i*(n+1)+j; f+=[(a,a+n+1,a+n+2,a+1),(m_+a,m_+a+1,m_+a+n+2,m_+a+n+1)]
        o=mesh(v,f,m); w=o.modifiers.new('w','WELD'); w.merge_threshold=.02; B=[(x,y,0) for x,y in [(-1+.07*(1-t*t)*1,t) for t in [i/8-1 for i in range(17)]]]; o.scale=(s[0]/2,s[1]/2,1); o.location=l; o.rotation_euler=rot; return o
    pil((-1.35,.15,-.35),(1.7,1.7,1),P.a,(0,pi/2-.14,0)); pil((1.35,.15,-.35),(1.7,1.7,1),P.b,(0,pi/2+.14,0)); pil((0,.95,-.35),(2.5,1.7,1),P.c,(pi/2-.12,0,0)); pil((0,-.2,-1.16),(2.5,1.9,1),mat('#fff6e6',rough=.9),(0,0,.02))
    v=[];n=60;m2=24; st=[mat('#fff6e6',rough=.9),P.a]
    for i in range(n+1):
        for j in range(m2+1): u=-1+2*i/n; w=-1+2*j/m2; x=2.15*u; e=max(0,abs(x)-1.42); z=.72+.16*math.cos(u*3.1)-e*1.55+.05*math.sin(9*w+2*u)*(e+.25)-.12*max(0,-w-.6)*3; xx=math.copysign(min(abs(x),1.42)+e*.42,x); v.append((xx,.1+1.28*w,z))
    f=[[],[]]
    for i in range(n):
        for j in range(m2): a=i*(m2+1)+j; f[(i//5)%2].append((a,a+m2+1,a+m2+2,a+1))
    for k_ in(0,1): o=mesh(v,f[k_],st[k_]); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.05
    [sph(.06,(-1.3+i*.29,-1.2,.74-.17*math.sin(pi*i/9)),mat('#ffd98a',emit=12)) for i in range(10)]; tube([(-1.3+i*.145,-1.2,.8-.17*math.sin(pi*i/18)) for i in range(19)],.014,mat('#1a1a1e'),raw=True); cyl(.09,.5,(.35,-.75,-.72),P.b,(0,pi/2,.5)); lathe([(.09,0),(.15,.12),(.15,.2),(0,.2)],P.b,(.57,-.63,-.72),(0,pi/2,.5),ang=50); sph(.12,(.72,-.55,-.72),mat('#fff1cf',emit=14),(.4,1,1),(0,0,.5))
def o_doormat(P):
    W,D=3.6,2.2; m=bump(mat(P.ca,rough=1),150,1.0,.06); box(W,D,.16,(0,0,0),m,.03); random.seed(9); [box(W-.2*i,.06,.175,(0,sg*(D/2-.12-.14*i),0),P.b if i==0 else m,0) for i in range(1) for sg in(-1,1)]; [box(.06,D-.24,.175,(sg*(W/2-.12),0,0),P.b,0) for sg in(-1,1)]
    v=[];f=[]
    for i in range(5200): x=random.uniform(-W/2,W/2); y=random.uniform(-D/2,D/2); a=random.uniform(0,2*pi); h=random.uniform(.03,.075); k=len(v); dx,dy=.011*math.cos(a),.011*math.sin(a); tx,ty=random.uniform(-.03,.03),random.uniform(-.03,.03); v+=[(x-dx,y-dy,.07),(x+dx,y+dy,.07),(x+tx,y+ty,.08+h)]; f.append((k,k+1,k+2))
    mesh(v,f,mat(P.ca,rough=1),False); t=text('HELLO',P.b,1.0,.1,.012,(0,-.02,.1),(-pi/2,0,0),sp=1.05)
    k=cnt(); cb=mat('#c98a45',rough=.85); box(1.15,.95,.7,(0,0,.35),cb,.02); box(.2,.96,.705,(0,0,.352),mat('#e9c48c',rough=.35,coat=.5),0); box(.42,.3,.01,(.3,-.12,.706),mat('#fffaf0',rough=.8),0); [box(.26-.06*i,.025,.012,(.27,-.06-.06*i,.708),mat('#1a1a1e',rough=.8),0) for i in range(3)]; box(.4,.01,.26,(-.32,-.481,.36),P.c,0); grp(since(k),(1.75,-1.5,-.08),(0,0,.32))
