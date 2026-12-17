"""Brand stills from the intro set. blender -b -P still.py -- mark.json out.png WxH samples kind(avatar|banner|dark)"""
import sys,os
i=sys.argv.index('--'); A0=sys.argv[i+1:]; OUTP,RES,SPN,KIND=A0[1:5]; HERE_=os.path.dirname(os.path.abspath(__file__))
sys.argv=sys.argv[:i+1]+[A0[0],'C:/tmp/a3d/x',RES,SPN,'1.77778','1','0']
src=open(os.path.join(HERE_,'logo.py'),encoding='utf8').read().replace('os.path.abspath(__file__)','HERE_+"/x"'); exec(src)
frame(84)
for o in [x[0] for x in spk]+[tr,hd,sh]: o.hide_render=True
for l in(il,fl): l.energy=0
G.rotation_euler=(0,0,0); G.location=(0,0,0); bk.default_value=2.5
DK=KIND in('dark','wallk','headk','bgk'); bg='#ff4606' if not DK else '#141216'
fp.hide_render=True
bpy.ops.mesh.primitive_plane_add(size=1,location=(0,2.6,0)); w_=bpy.context.active_object; w_.scale=(160,90,1); w_.rotation_euler=(pi/2,0,0); wm=mat(bg,0,.75); wm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.0; w_.data.materials.append(wm)
kl=bpy.data.lights.new('K','AREA'); kl.size=4.5; kl.energy=6800; ko=bpy.data.objects.new('K',kl); col.link(ko); ko.location=(-13,-17,17); ko.rotation_euler=(Vector((0,2,0))-ko.location).to_track_quat('-Z','Y').to_euler(); ko.visible_glossy=False
ink=nt.nodes['Principled BSDF'].inputs; ink['Base Color'].default_value=hexc('#08080a'); ink['Metallic'].default_value=0; ink['Roughness'].default_value=.16; ink['Coat Weight'].default_value=1; ink['Coat Roughness'].default_value=.04
S.world.node_tree.nodes['Background'].inputs[1].default_value=.42; S.world.node_tree.nodes['Background'].inputs[0].default_value=hexc('#ffffff')
cd.dof.use_dof=False; sw.location=(-16,-13,9); sw.scale=(2.2,18,1); te.default_value=12; se.default_value=9; le.default_value=0; re_.default_value=3; fe.default_value=0; be.default_value=0
L1,L2=[o for o,_ in t1],[o for o,_ in t2]
if KIND=='avatar':
    for o in L1+L2: o.hide_render=True
    G.rotation_euler=(0,0,math.radians(-14)); G.scale=(1,1,1); put((-2.6,-30,2.2),(.15,0,-.1),50,30,8); cd.lens=69
else:
    k1=1.9
    for L,z,k,c0 in((t1,-.1,1.0,'#fff8ec'),(t2,-1.75,1.5,'#0a0a0c')):
        pass
    G.scale=(.46,)*3; G.location=(5.9,0,.15); G.rotation_euler=(0,0,math.radians(-12))
    w1=J['t1']['w']*1.44
    for o,x in t1: o.hide_render=False; o.location=(x*.92-4.05,0,-.05); o.scale=(1.44*.92,)*3
    s2=.80; x0=-4.05-w1*.92/2; w2=J['t2']['w']*.66
    for o,x in t2: x=x-SH2; o.hide_render=False; o.location=((x+w2/2)*(s2/.66)+x0,0,-1.22); o.scale=(s2,)*3; o.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=hexc('#0a0a0c'); E_(o.data.materials[0]).default_value=0
    for o in L1[:1]: E_(o.data.materials[0]).default_value=.55
    w_.location.y=1.5; ko.location=(-9,-22,15); ko.rotation_euler=(Vector((0,1,0))-ko.location).to_track_quat('-Z','Y').to_euler(); kl.size=5; kl.energy=9000
    c9=bpy.data.curves.new('g2','CURVE'); c9.dimensions='2D'; c9.fill_mode='BOTH'; c9.extrude=.3; c9.bevel_depth=.07; c9.bevel_resolution=10; c9.offset=-.07; sp9=c9.splines.new('POLY'); sp9.points.add(len(P)-1); sp9.use_cyclic_u=True; sp9.use_smooth=False
    for i_,(x_,y_) in enumerate(P): sp9.points[i_].co=(x_,y_,0,1)
    g2=bpy.data.objects.new('g2',c9); col.link(g2); g2.data.materials.append(wm); g2.rotation_euler=(pi/2,0,0); g2.scale=(2.75,2.75,1.5); g2.location=(1.0,1.5,-3.6)
    for q_ in (top,sw,lf,rt): q_.visible_shadow=False
    G.location.z=.12; G.location.x=6.55; G.scale=(.5,)*3
    for o in L1: o.location.z+=.02; o.location.x=o.location.x*1.06+.3; o.scale=[q*1.06 for q in o.scale]
    for o in L2: o.location.z-=.08; o.location.x=o.location.x*1.06+.3; o.scale=[q*1.06 for q in o.scale]
    put((0,-40,0),(0,0,0),50,40,8); cd.sensor_width=36; cd.lens=36*40/34
if KIND[:2] in('wa','he','bg'):
    G.scale=(.001,)*3; G.location=(0,50,0)
    for o in G.children: o.hide_render=True
    if KIND.startswith('bg'):
        for o in L1+L2: o.hide_render=True
        g2.rotation_euler=(pi/2,0,0); g2.scale=(2.45,2.45,1.9); g2.location=(0,1.5,-.15)
    elif KIND.startswith('wall'):
        for o in L1+L2: o.hide_render=True
        g2.rotation_euler=(pi/2,-pi/2,0); g2.scale=(2.62,2.62,1.9); g2.location=(-.2,1.5,0); c9.use_path=False
    else:
        sp_=1.42; [setattr(o,'location',(o.location.x*sp_+5.6,o.location.y,o.location.z*sp_+.9)) or setattr(o,'scale',[q*sp_ for q in o.scale]) for o in L1+L2]; g2.location=(0,1.5,-1.2); g2.scale=(2.6,2.6,1.7)
    if DK:
        for q_ in(top,sw,lf,rt): q_.hide_render=True
        V_=KIND=='wallk'; kl.energy=0
        def gl(l,e,cc,sz):
            d=bpy.data.lights.new('GL','AREA'); d.size=sz; d.energy=e; d.color=hexc(cc)[:3]; o=bpy.data.objects.new('GL',d); col.link(o); o.location=l; o.rotation_euler=(Vector((0,1.6,0))-o.location).to_track_quat('-Z','Y').to_euler(); o.visible_glossy=True
        gl((-12,-3.2,17) if V_ else (-19,-3.4,12),9000,'#ffe9d6',2.2); gl((13,-2.6,-17) if V_ else (20,-2.8,-10),16000,'#ff4208',2.2)
        wi=wm.node_tree.nodes['Principled BSDF'].inputs; wi['Roughness'].default_value=.46; S.world.node_tree.nodes['Background'].inputs[1].default_value=.10
        for o in L2: E_(o.data.materials[0]).default_value=.9; o.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=hexc('#ff5a1a'); o.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=hexc('#ff5a1a')
S.render.threads_mode='AUTO' if os.environ.get('CI') else 'FIXED'; S.render.threads=3; S.render.filepath=OUTP; bpy.ops.render.render(write_still=True)
