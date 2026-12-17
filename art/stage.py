"""Stage an object from obj.py and render it. blender -b -P stage.py -- jobs.json outdir size samples shard/total [only,ids] [build]
job: id obj arg pal[bg,a,b,c] fin[a,b,c] stage cam(az,el) fill seed roll shift"""
import bpy, sys, os, json, math, random, time, traceback, types
from mathutils import Vector, Matrix
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import obj; from obj import *
A=sys.argv[sys.argv.index('--')+1:]; J=json.load(open(A[0],encoding='utf8')); OUT=A[1]; SIZE=int(A[2]); SPP=int(A[3]); sh,tot=map(int,A[4].split('/')) if len(A)>4 else (0,1)
only=set(A[5].split(',')) if len(A)>5 and A[5] not in('','-','all') else None; BUILD=len(A)>6
HD=os.path.join(bpy.utils.resource_path('LOCAL'),'datafiles','studiolights','world')
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; S.render.engine='CYCLES'; c=S.cycles; c.samples=SPP; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.max_bounces=8; c.transmission_bounces=10; c.caustics_refractive=c.caustics_reflective=False; c.sample_clamp_indirect=6
    S.render.resolution_x=S.render.resolution_y=SIZE; S.view_settings.view_transform='Khronos PBR Neutral'; S.render.image_settings.file_format='PNG'; w=bpy.data.worlds.new('W'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=0; obj.N[0]=0; obj.MEMO.clear(); return S
def ramp(r,st):
    e=r.color_ramp.elements
    while len(e)>1: e.remove(e[0])
    e[0].position=st[0][0]; e[0].color=hexc(st[0][1])
    for p,c in st[1:]: x=e.new(p); x.color=hexc(c)
def hdri(S,name,k,rz,tint=None):
    nt=S.world.node_tree; n=nt.nodes; L=nt.links; bg=n['Background']; bg.inputs[1].default_value=k; e=n.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(os.path.join(HD,name)); tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2]=math.radians(rz); L.new(tc.outputs['Generated'],mp.inputs[0]); L.new(mp.outputs[0],e.inputs[0])
    if tint: mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; L.new(e.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=hexc(tint); L.new(mx.outputs[2],bg.inputs[0])
    else: L.new(e.outputs[0],bg.inputs[0])
def gworld(S,st,k,scale,dist):
    nt=S.world.node_tree; n=nt.nodes; L=nt.links; bg=n['Background']; bg.inputs[1].default_value=k; tc=n.new('ShaderNodeTexCoord'); nz=n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=scale; nz.inputs['Detail'].default_value=1.5; nz.inputs['Distortion'].default_value=dist; L.new(tc.outputs['Generated'],nz.inputs['Vector']); r=n.new('ShaderNodeValToRGB'); ramp(r,st); L.new(nz.outputs['Fac'],r.inputs[0]); L.new(r.outputs[0],bg.inputs[0])
def look(o,l,t): o.location=l; o.rotation_euler=(Vector(t)-Vector(l)).to_track_quat('-Z','Y').to_euler(); return o
def area(l,t,size,p,c='#ffffff',sy=None):
    d=bpy.data.lights.new('A','AREA'); d.energy=p; d.color=hexc(c)[:3]; d.size=size
    if sy: d.shape='RECTANGLE'; d.size_y=sy
    o=bpy.data.objects.new('A',d); col().link(o); look(o,l,t); o.visible_camera=False; return o
def sun(d,p,c='#ffffff',ang=.012):
    l=bpy.data.lights.new('S','SUN'); l.energy=p; l.angle=ang; l.color=hexc(c)[:3]; o=bpy.data.objects.new('S',l); col().link(o); o.rotation_euler=(-Vector(d)).to_track_quat('-Z','Y').to_euler(); return o
def soft(L,X,Y,d,s,pw,k=1): area(L-X*s*3.6+d*s*1.4+Y*s*.6,L,s*2.4,pw*70*k,'#ffffff',s*3.4); area(L+d*s*6.5+Y*s*1.2+X*s*.8,L,s*5.5,pw*85*k,'#ffffff')
def mixh(a,b,t): x=[int(a[i:i+2],16) for i in(1,3,5)]; y=[int(b[i:i+2],16) for i in(1,3,5)]; return '#%02x%02x%02x'%tuple(int(p+(q-p)*t) for p,q in zip(x,y))
def bounds(os_):
    dg=bpy.context.evaluated_depsgraph_get(); P=[]
    for o in os_:
        if o.type not in('MESH','CURVE','FONT'): continue
        e=o.evaluated_get(dg)
        try: m=e.to_mesh()
        except Exception: continue
        if not m: continue
        vs=m.vertices; st=max(1,len(vs)//400); P+=[o.matrix_world@vs[i].co for i in range(0,len(vs),st)]; e.to_mesh_clear()
    return P
def backdrop(st,cam_o,dist,size,angle,nz_):
    """gradient card parented behind the subject, facing the camera"""
    bpy.ops.mesh.primitive_plane_add(size=size); o=act(); m=bpy.data.materials.new('bd'); m.use_nodes=True; nt=m.node_tree; n=nt.nodes; L=nt.links; n.clear(); out=n.new('ShaderNodeOutputMaterial'); e=n.new('ShaderNodeEmission'); tc=n.new('ShaderNodeTexCoord'); dv=n.new('ShaderNodeVectorMath'); dv.operation='SCALE'; dv.inputs['Scale'].default_value=2.2/size*1.35; L.new(tc.outputs['Object'],dv.inputs[0]); mp=n.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,angle); L.new(dv.outputs[0],mp.inputs[0]); sx=n.new('ShaderNodeSeparateXYZ'); L.new(mp.outputs[0],sx.inputs[0]); nz=n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=.9; nz.inputs['Detail'].default_value=0; L.new(mp.outputs[0],nz.inputs['Vector']); mm=n.new('ShaderNodeMath'); mm.operation='MULTIPLY_ADD'; mm.inputs[1].default_value=nz_; L.new(nz.outputs[0],mm.inputs[0]); L.new(sx.outputs[1],mm.inputs[2]); ad=n.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=.5; ad.inputs[2].default_value=.5-nz_*.25; L.new(mm.outputs[0],ad.inputs[0]); r=n.new('ShaderNodeValToRGB'); ramp(r,st); L.new(ad.outputs[0],r.inputs[0]); L.new(r.outputs[0],e.inputs[0]); L.new(e.outputs[0],out.inputs[0]); put(o,m); o.visible_diffuse=False; o.visible_shadow=False
    f=(LOOK-cam_o.location).normalized(); o.location=LOOK+f*dist; o.rotation_euler=(-f).to_track_quat('Z','Y').to_euler(); return o
LOOK=Vector((0,0,0))
def run(j):
    global LOOK
    S=reset(); st=j.get('stage','sweep'); bg,ca,cb,cc=j['pal'][:4]; fa,fb,fc=(j.get('fin') or ['gloss','gloss','gloss']); P=types.SimpleNamespace(arg=j.get('arg',''),arg2=j.get('arg2',''),seed=j.get('seed',1),ca=ca,cb=cb,cc=cc,a=fin(ca,fa),b=fin(cb,fb),c=fin(cc,fc))
    if fa=='chrome': P.a=mat(ca,metal=1,rough=.05)
    random.seed(P.seed); getattr(obj,'o_'+j['obj'])(P); bpy.context.view_layer.update()
    sub=[o for o in col() if o.type in('MESH','CURVE','FONT') and not o.hide_render]; roll=j.get('roll',0)
    if roll:
        e=bpy.data.objects.new('R',None); col().link(e)
        for o in list(col()):
            if o.parent is None and o is not e: o.parent=e
        e.rotation_euler=(0,math.radians(roll),0); bpy.context.view_layer.update()
    pts=bounds([o for o in sub if not o.name.startswith('long')])
    if st=='pattern': # iso grid of the thing, the middle one in the accent colours
        c0=sum(pts,Vector())/len(pts); lo=Vector([min(p[i] for p in pts) for i in range(3)]); hi=Vector([max(p[i] for p in pts) for i in range(3)]); w=max(hi.x-lo.x,(hi.y-lo.y)*.9)*1.12; base=bpy.data.collections.new('G'); roots=[o for o in col()]
        for o in roots: S.collection.objects.unlink(o); base.objects.link(o)
        P2=types.SimpleNamespace(arg=P.arg,arg2=P.arg2,seed=P.seed,ca=cc,cb=cb,cc=ca,a=fin(cc,'gloss'),b=fin(cb,fb),c=fin(ca,fc)); random.seed(P.seed); getattr(obj,'o_'+j['obj'])(P2); hero=list(col())
        if roll:
            e=bpy.data.objects.new('R',None); col().link(e)
            for o in hero:
                if o.parent is None: o.parent=e
            e.rotation_euler=(0,math.radians(roll),0)
        for q in range(-5,6):
            for i in range(-5,6):
                if (i,q)==(0,0): continue
                o=bpy.data.objects.new('i',None); o.instance_type='COLLECTION'; o.instance_collection=base; o.location=(i*w+(q%2)*w/2,q*w*.62 if j.get('el',45)>60 else q*w*.95,0); col().link(o)
        bpy.context.view_layer.update(); pts=bounds(hero)
    lo=Vector([min(p[i] for p in pts) for i in range(3)]); hi=Vector([max(p[i] for p in pts) for i in range(3)]); LOOK=(lo+hi)/2; R=max((p-LOOK).length for p in pts); z0=lo.z
    az,el=math.radians(j.get('az',25)),math.radians(j.get('el',12)); d=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el))); cd=bpy.data.cameras.new('C'); c=bpy.data.objects.new('C',cd); col().link(c); cd.lens=j.get('lens',72); S.camera=c; fill=j.get('fill',.62); t2=cd.sensor_width/2/cd.lens; dist=R/t2*1.4
    for _ in range(7):
        look(c,LOOK+d*dist,LOOK); bpy.context.view_layer.update(); M=c.matrix_world.inverted(); q=[M@p for p in pts]; u=[v.x/-v.z/t2 for v in q]; w_=[v.y/-v.z/t2 for v in q]; cx,cy=(max(u)+min(u))/2,(max(w_)+min(w_))/2; ext_=max(max(u)-min(u),max(w_)-min(w_))/2; rt=c.matrix_world.to_3x3(); LOOK=LOOK+rt@Vector((cx*t2*dist,cy*t2*dist,0)); dist*=ext_/fill
    ortho=j.get('ortho') or j['obj']=='penrose'
    if ortho: cd.type='ORTHO'; cd.ortho_scale=dist*t2*2
    sx,sy=j.get('shift',[0,0]); cd.shift_x=-sx/2; cd.shift_y=-sy/2; look(c,LOOK+d*dist*(8 if st=='pattern' or ortho else 1),LOOK); cd.clip_end=dist*60; cd.clip_start=dist*.01; s=R; rt=c.matrix_world.to_3x3(); X,Y=rt@Vector((1,0,0)),rt@Vector((0,1,0)); L=LOOK; pw=s*s
    if st=='pattern':
        cd.type='ORTHO'; cd.ortho_scale=dist*t2*2*j.get('zoom',2.6); bpy.ops.mesh.primitive_plane_add(size=s*80,location=(0,0,z0)); put(act(),mat(bg,rough=.9)); hdri(S,'studio.exr',.5,40); sun(Vector((-.5,-.55,1)),4.2,'#fff1dc')
    elif st=='sweep':
        y=s*2.6; r=s*1.6; n=18; prof=[(-s*14,z0)]+[(y-r+r*math.sin(a*pi/2/n),z0+r-r*math.cos(a*pi/2/n)) for a in range(n+1)]+[(y,z0+s*18)]; k=len(prof); o=mesh([(x,p,q) for x in(-s*22,s*22) for p,q in prof],[(i,i+1,i+1+k,i+k) for i in range(k-1)],mat(bg,rough=.88)); o.location=(L.x,L.y,0); o.rotation_euler=(0,0,az); hdri(S,'studio.exr',.55,40); area(L+Vector((0,0,1))*s*3.4-X*s*2.6+d*s*2.6,L,s*.55,pw*110,'#fff3e2'); soft(L,X,Y,d,s,pw,.7); sun(-X*.9+Vector((0,0,1.25))+d*.7,1.5,'#fff3e2')
    elif st=='wall':
        f=-d; bpy.ops.mesh.primitive_plane_add(size=s*60,location=L+f*s*1.25); o=act(); o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); put(o,mat(bg,rough=.88)); hdri(S,'studio.exr',.5,120); area(L+Y*s*3.2-X*s*3.0+d*s*3.2,L,s*.5,pw*230,'#fff3e2'); soft(L,X,Y,d,s,pw,.8); sun(d*1.2-X*.5+Y*.7,.7,'#fff6ea',.02); area(L+X*s*3,L,s*1.5,pw*30,mixh(ca,'#ffffff',.4))
    elif st=='top':
        bpy.ops.mesh.primitive_plane_add(size=s*80,location=(0,0,z0-.01)); put(act(),mat(bg,rough=.85)); hdri(S,'studio.exr',.5,30); sun(Vector((-.75,.55,1)),3.6,'#fff1dc',.01); soft(L,X,Y,d,s,pw,.6)
    elif st=='dark':
        bpy.ops.mesh.primitive_plane_add(size=s*80,location=(0,0,z0-.005)); put(act(),mat(mixh(bg,'#000000',.45),rough=.2,coat=.3)); wb=S.world.node_tree.nodes['Background']; wb.inputs[0].default_value=hexc(mixh(bg,'#ffffff',.3)); wb.inputs[1].default_value=.05; q0=set(o.name for o in bpy.data.objects if o.type=='LIGHT'); area(L+X*s*6.5+Y*s*1.2-d*s*1.4,L,s*2.2,pw*560,cb,s*5); area(L-X*s*6.5+Y*s*.6-d*s*.9,L,s*2.2,pw*480,cc,s*5); area(L-X*s*4.5+d*s*3.5+Y*s*.8,L,s*2.6,pw*60,'#ffffff',s*3.4); area(L+d*s*6.5+Y*s*1.2+X*s*.8,L,s*5.5,pw*50,'#ffffff'); area(L+Y*s*3.4+d*s*2-X*s*1.5,L,s*.9,pw*110,'#fff6ea')
        rc=bpy.data.collections.new('RC')
        for o in sub:
            try: rc.objects.link(o)
            except Exception: pass
        for o in bpy.data.objects:
            if o.type=='LIGHT' and o.name not in q0: o.light_linking.receiver_collection=rc
        area(L+Y*s*5+d*s*1.2,L,s*1.6,pw*60,'#ffffff').visible_glossy=False; backdrop([(0,mixh(bg,'#000000',.6)),(.45,mixh(bg,'#000000',.35)),(1,bg)],c,s*9,s*40,0,.2)
    elif st=='night': # only the thing's own light, wet floor
        bpy.ops.mesh.primitive_plane_add(size=s*80,location=(0,0,z0-.12*s)); put(act(),bump(mat('#08080b',rough=.12,coat=.5),3.5,.25,.05)); wb=S.world.node_tree.nodes['Background']; wb.inputs[0].default_value=hexc(mixh(bg,'#ffffff',.3)); wb.inputs[1].default_value=.05; area(L+Y*s*4-d*s*1.5,L,s*1.5,pw*40,mixh(bg,'#ffffff',.35)); backdrop([(0,'#020203'),(.55,mixh(bg,'#000000',.75)),(1,mixh(bg,'#000000',.2))],c,s*9,s*40,0,.15)
    elif st=='grad':
        g=j.get('grad') or [bg,ca,cb,cc]; gworld(S,[(0,mixh(g[0],'#000000',.6)),(.4,mixh(g[1],'#000000',.35)),(.48,g[2]),(.54,'#05030a'),(.62,'#ffffff'),(.67,'#05030a'),(.76,g[3]),(1,mixh(g[0],'#000000',.5))],1.45,1.0,.5); backdrop([(0,mixh(g[0],'#000000',.35)),(.34,g[0]),(.58,g[1]),(.76,g[2]),(1,mixh(g[0],'#000000',.2))],c,s*6,s*30,random.Random(P.seed).uniform(-1.2,1.2)+(0 if P.seed%2 else pi),.8); area(L-X*s*3+Y*s*3+d*s*3,L,s*1.2,pw*60)
    elif st=='sea':
        zz=z0+s*j.get('sink',.35); n=200; v=[];
        for a in range(n):
            for b in range(n):
                x=(a/(n-1)-.5)*s*20; y=(b/(n-1))**1.6*s*40-s*8; h=0
                for k,(am,fr) in enumerate(((.13,.8),(.07,1.7),(.03,3.6))): h+=am*(1-abs(noise.noise((x/s*fr*.6+k,y/s*fr,P.seed+k)))*2)
                v.append((x,y,h*s*.8))
        o=mesh(v,[(a*n+b,(a+1)*n+b,(a+1)*n+b+1,a*n+b+1) for a in range(n-1) for b in range(n-1)],mat(mixh(bg,'#000000',.35),metal=.5,rough=.1,coat=1)); o.location=(L.x,L.y,zz); o.rotation_euler=(0,0,az); g=j.get('grad') or [mixh(bg,'#ffffff',.55),mixh(bg,'#ffffff',.25),bg]; gworld(S,[(0,bg),(.5,mixh(bg,'#ffffff',.75)),(.65,g[1]),(1,mixh(bg,'#000000',.4))],.85,1.1,.2); bd=backdrop([(0,g[0]),(.5,g[0]),(.62,g[1]),(1,g[2])],c,s*26,s*110,0,.12); area(L-X*s*3+Y*s*4+d*s*2.5,L,s*1.4,pw*130,'#fff3e2')
    else: # cut: transparent, for the flat editorial layouts
        S.render.film_transparent=True; S.render.image_settings.color_mode='RGBA'; hdri(S,'studio.exr',.75,40); area(L-X*s*3+Y*s*3.2+d*s*2.6,L,s*.7,pw*150,'#fff6ea'); area(L+X*s*3.2+Y*s*.4-d*s*.6,L,s*1.0,pw*60,'#ffffff'); soft(L,X,Y,d,s,pw,.8)
    S.view_settings.exposure=j.get('expo',0); S.render.filepath=f"{OUT}/{j['id']}.png"
    if not BUILD: bpy.ops.render.render(write_still=True)
os.makedirs(OUT,exist_ok=True); todo=[j for i,j in enumerate(J) if (only is None or j['id'] in only)]; todo=[j for i,j in enumerate(todo) if i%tot==sh]
for j in todo:
    t=time.time()
    try: run(j); print('DONE',j['id'],j['obj'],round(time.time()-t,1),flush=True)
    except Exception: print('FAIL',j['id'],j['obj'],traceback.format_exc()[-420:],flush=True)
