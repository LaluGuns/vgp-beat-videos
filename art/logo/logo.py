"""Intro: the VG pistol mark in gunmetal. blender -b -P logo.py -- mark.json outprefix WxH samples bar f0 f1 [step]"""
import bpy,sys,json,math,random,os
from mathutils import Vector,Matrix,noise
A=sys.argv[sys.argv.index('--')+1:]; J=json.load(open(A[0])); OUT=A[1]; W,H=map(int,A[2].split('x')); SPP=int(A[3]); BAR=float(A[4]); F0,F1=int(A[5]),int(A[6]); ST=int(A[7]) if len(A)>7 else 1; FPS=24; pi=math.pi; HERE=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; S.render.engine='CYCLES'; c=S.cycles; c.samples=SPP; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.use_adaptive_sampling=True; c.adaptive_threshold=.04; c.max_bounces=6; c.caustics_refractive=c.caustics_reflective=False; c.sample_clamp_indirect=6; S.render.resolution_x,S.render.resolution_y=W,H; S.view_settings.view_transform='Khronos PBR Neutral'; S.render.image_settings.file_format='PNG'; S.render.use_persistent_data=True
col=S.collection.objects
def hexc(h): v=[int(h[i:i+2],16)/255 for i in(1,3,5)]; return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in v)+(1,)
def mat(cc,metal=0,rough=.2,coat=0,emit=0):
    m=bpy.data.materials.new('m'); m.use_nodes=True; I=m.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value=hexc(cc); I['Metallic'].default_value=metal; I['Roughness'].default_value=rough; I['Coat Weight'].default_value=coat; I['Emission Color'].default_value=hexc(cc); I['Emission Strength'].default_value=emit; return m
E_=lambda m:m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
def emis(cc,k):
    m=bpy.data.materials.new('e'); m.use_nodes=True; n=m.node_tree.nodes; n.clear(); o=n.new('ShaderNodeOutputMaterial'); e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=hexc(cc); e.inputs[1].default_value=k; m.node_tree.links.new(e.outputs[0],o.inputs[0]); return m,e.inputs[1]
steel=mat('#a6a8b0',1,.15,.3); nt=steel.node_tree; tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.2,30,30); tx=nt.nodes.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value=9; tx.inputs['Detail'].default_value=6; nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],tx.inputs['Vector']); bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.07; bp.inputs['Distance'].default_value=.03; nt.links.new(tx.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs[0],nt.nodes['Principled BSDF'].inputs['Normal'])
G=bpy.data.objects.new('G',None); col.link(G)
cv=bpy.data.curves.new('mk','CURVE'); cv.dimensions='2D'; cv.fill_mode='BOTH'; cv.extrude=.52; cv.bevel_depth=.15; cv.bevel_resolution=3; cv.offset=-.15; sp=cv.splines.new('POLY'); P=J['mark']; sp.points.add(len(P)-1); sp.use_cyclic_u=True
for i,(x,y) in enumerate(P): sp.points[i].co=(x,y,0,1)
mk=bpy.data.objects.new('mk',cv); col.link(mk); cv.materials.append(steel); mk.rotation_euler=(pi/2,0,0); mk.parent=G
mx,mz=J['muzzle']; ax=Vector((1,0,-.16)).normalized()
def along(o,l): o.location=l; o.rotation_euler=ax.to_track_quat('Z','Y').to_euler(); o.parent=G; return o
bpy.ops.mesh.primitive_torus_add(major_radius=.33,minor_radius=.075,major_segments=96,minor_segments=20); t=bpy.context.active_object; t.data.materials.append(mat('#d9dae0',1,.08)); [setattr(p,'use_smooth',True) for p in t.data.polygons]; along(t,Vector((mx,0,mz))+ax*.02)
bpy.context.view_layer.objects.active=mk; mk.select_set(True); bpy.ops.object.convert(target='MESH'); mk=bpy.context.active_object; mk.select_set(False)
bpy.ops.mesh.primitive_cylinder_add(radius=.31,depth=4.4,vertices=72); cu=bpy.context.active_object; along(cu,Vector((mx,0,mz))-ax*1.5); cu.hide_render=True; cu.display_type='WIRE'; bo=mk.modifiers.new('b','BOOLEAN'); bo.operation='DIFFERENCE'; bo.object=cu; bo.solver='EXACT'; mk.modifiers.new('w','WEIGHTED_NORMAL')
for q_ in range(7): bpy.ops.mesh.primitive_torus_add(major_radius=.3,minor_radius=.018,major_segments=72,minor_segments=10); t=bpy.context.active_object; t.data.materials.append(steel); along(t,Vector((mx,0,mz))-ax*(.25+.33*q_))
bm,bk=emis('#ff6a1f',0); bpy.ops.mesh.primitive_cylinder_add(radius=.3,depth=.02,vertices=64); b=bpy.context.active_object; b.data.materials.append(bm); along(b,Vector((mx,0,mz))-ax*2.7)
def word(s,size,z,gap,m):
    L=[];tot=sum(g['w'] for g in J[s])+gap*(len(J[s])-1); x=-tot/2
    for g in J[s]:
        if g['o']:
            c_=bpy.data.curves.new('T','CURVE'); c_.dimensions='2D'; c_.fill_mode='BOTH'; c_.extrude=.08; c_.bevel_depth=.012; c_.bevel_resolution=2; c_.offset=-.012
            for P_ in g['o']:
                q=c_.splines.new('POLY'); q.points.add(len(P_)-1); q.use_cyclic_u=True
                for i,(a_,b_) in enumerate(P_): q.points[i].co=(a_-g['w']/2,b_,0,1)
            o=bpy.data.objects.new('T',c_); col.link(o); c_.materials.append(m); o.rotation_euler=(pi/2,0,0); o.scale=(size,)*3; L.append((o,(x+g['w']/2)*size))
        x+=g['w']+gap
    return L
t1=word('VIRZY GUNS',1.32,0,.17,mat('#f1ede4',.1,.3,.4,.35)); t2=word('BEATS',.62,0,.55,mat('#ff6a1f',0,.35,.3,.95))
# the shot: tracer, sparks, shell
tm,tk=emis('#ff7a2a',6); bpy.ops.mesh.primitive_cone_add(radius1=.085,radius2=.0,depth=1,vertices=24); tr=bpy.context.active_object; tr.data.materials.append(tm); tr.rotation_euler=(0,-pi/2,0); tr.location.x=-.5; bpy.ops.object.transform_apply(location=True,rotation=True); hm,hk=emis('#fff1dc',12); bpy.ops.mesh.primitive_uv_sphere_add(radius=.13); hd=bpy.context.active_object; hd.data.materials.append(hm)
random.seed(5); spk=[]; sm_,sk_=emis('#ffb36a',8); um=bpy.data.meshes.new('u'); bpy.ops.mesh.primitive_cube_add(size=1); u0=bpy.context.active_object; um=u0.data; um.materials.append(sm_); bpy.data.objects.remove(u0)
for _ in range(90): o=bpy.data.objects.new('s',um); col.link(o); a=random.gauss(0,.42); b_=random.gauss(0,.42); spk.append((o,Vector((random.uniform(5,26),a*13,b_*13+random.uniform(-1,2))),random.uniform(.25,.95)))
bpy.ops.mesh.primitive_cylinder_add(radius=.17,depth=.8,vertices=48); sh=bpy.context.active_object; sh.data.materials.append(mat('#d8a03c',1,.16)); bb=sh.modifiers.new('b','BEVEL'); bb.width=.03; bb.segments=3; [setattr(p,'use_smooth',True) for p in sh.data.polygons]; sh.modifiers.new('w','WEIGHTED_NORMAL')
fl=bpy.data.lights.new('F','POINT'); fl.color=hexc('#ff8a3c')[:3]; fl.shadow_soft_size=.5; flo=bpy.data.objects.new('F',fl); col.link(flo); flo.parent=G; flo.location=(mx+1.0,-1.2,mz)
il=bpy.data.lights.new('IL','POINT'); il.color=hexc('#ff5a14')[:3]; il.shadow_soft_size=.12; ilo=bpy.data.objects.new('IL',il); col.link(ilo); ilo.parent=G; ilo.location=Vector((mx,0,mz))-ax*2.2
# flat glossy floor under everything, black
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-7.15)); fp=bpy.context.active_object; fp.data.materials.append(mat('#08080a',0,.16,.4))
# strip lights that the metal sees
def strip(l,sx,sz,cc,k,look=(0,0,0)):
    m,e=emis(cc,k); bpy.ops.mesh.primitive_plane_add(size=1); o=bpy.context.active_object; o.scale=(sx,sz,1); o.data.materials.append(m); o.location=l; o.rotation_euler=(Vector(look)-Vector(l)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return o,e
top,te=strip((0,-3,11),22,1.2,'#ffffff',9); sw,se=strip((-20,-13,5),1.6,16,'#ffffff',10); lf,le=strip((-15,-4,1),1.2,14,'#8f7bff',5); rt,re_=strip((15,-5,2),1.2,12,'#ff7a2a',5); bk_,be=strip((0,9,7),26,1.5,'#cfd3ff',6); fi_,fe=strip((6,-44,10),70,16,'#565a70',.55)
S.world=bpy.data.worlds.new('W'); S.world.use_nodes=True; S.world.node_tree.nodes['Background'].inputs[0].default_value=hexc('#14121c'); S.world.node_tree.nodes['Background'].inputs[1].default_value=.35
cd=bpy.data.cameras.new('C'); cam=bpy.data.objects.new('C',cd); col.link(cam); S.camera=cam; cd.dof.use_dof=True; cd.clip_end=400
ease=lambda x:1-(1-max(0,min(1,x)))**3; ss=lambda x:(lambda y:y*y*(3-2*y))(max(0,min(1,x)))
def put(p,l,lens,foc,fs,roll=0): cam.location=p; cam.rotation_euler=(Vector(l)-Vector(p)).to_track_quat('-Z','Y').to_euler(); cam.rotation_euler.rotate_axis('Z',math.radians(roll)); cd.lens=lens; cd.dof.focus_distance=foc; cd.dof.aperture_fstop=fs
def frame(fr):
    t=fr/FPS; d=t-BAR; b=BAR/4; tall=W<H; k=1.75 if tall else 1
    rec=math.exp(-d/.11)*(d>=0); slow=math.exp(-max(0,d)/.5)*(d>=0)
    G.rotation_euler=(0,math.radians(-4.6*rec),0); G.location=(-.55*rec,0,.25*rec)
    if d<0: bk.default_value=.15+6*ss((t-.9*b*2)/(BAR-.9*b*2))**2 if t>b*2*.9 else .1
    else: bk.default_value=14*math.exp(-d/.22)+.5
    il.energy=60*bk.default_value
    fl.energy=26000*math.exp(-max(0,d)/.055)*(d>=0)+1500*slow*.4
    if t<b*2: u=t/(b*2); p=Vector((-5.6+4.6*u,-3.1+.3*u,4.55-.3*u)); put(p,(-1.2+4.2*u,0,2.35),30,(p-Vector((-2.6+4.6*u,-.5,2.9))).length,.12,-4+3*u); sw.location=(-22+40*u,-11,6)
    elif d<0: u=(t-b*2)/(b*2); p=Vector((mx+4.6-1.5*ss(u),-1.9+1.2*u,mz-.15+.5*(1-u))); put(p,(mx,0,mz-.03),42,(p-Vector((mx,0,mz))).length,.09,5-5*u); sw.location=(6-10*u,-12,6)
    else:
        u=d/BAR; s_=.22*math.exp(-d/.16); p=Vector((1.0-2.2*u+s_*math.sin(d*95),-(27-1.6*ease(u*1.4))*k,-1.0+.9*u+s_*math.cos(d*80))); put(p,(0,0,-1.55),46,p.length,2.0,.6*math.sin(d*60)*math.exp(-d/.15)); sw.location=(-21+62*u,-16,4)
    vis=d>=0
    for o,v,life in spk:
        x=d/life; o.hide_render=not(vis and x<1)
        if vis and x<1: q=Vector((mx-.3,0,mz))+v*(1-math.exp(-d*3.2))/3.2+Vector((0,0,-4.5*d*d)); w=(v*math.exp(-d*3.2)+Vector((0,0,-9*d))); o.location=q; o.rotation_euler=w.to_track_quat('X','Z').to_euler(); o.scale=(.05+.028*w.length*(1-x),.035*(1-x)+.006,.035*(1-x)+.006)
    x=mx+.4+95*max(0,d); tr.hide_render=hd.hide_render=not(vis and d<.6); hd.location=(x,0,mz-.16*(x-mx)*.0); tr.location=hd.location; tr.scale=(min(9,1+60*max(0,d)),1,1)
    sh.hide_render=not(vis and d<1.1); sh.location=(-1.2-3.2*d,-1.4-3.5*d,3.4+9.5*d-11*d*d); sh.rotation_euler=(d*9,d*14+1.2,d*5)
    for L,de,z0 in((t1,.03,-5.35),(t2,.16,-6.5)):
        for i,(o,x0) in enumerate(L): e=ease((d-de-.022*i)/.36); o.hide_render=d<de+.022*i; o.location=(x0*(1.10-.10*e+.018*max(0,d)),-(1-e)*1.6,z0)
for fr in range(F0,F1+1,ST): frame(fr); S.render.filepath=f'{OUT}{fr:05d}.png'; bpy.ops.render.render(write_still=True); print('FR',fr,flush=True)
