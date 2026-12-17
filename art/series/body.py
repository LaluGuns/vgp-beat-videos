"""Puffer jacket bust, quilted procedurally, standing under a head at the origin (radius 1). Front is -Y."""
import bpy,math
from mathutils import Vector,noise
pi=math.pi
def cat(P,t):
    n=len(P)-1; x=min(max(t,0),.99999)*n; i=int(x); u=x-i; p=[P[max(0,i-1)],P[i],P[i+1],P[min(n,i+2)]]; return tuple(.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3) for a,b,c,d in zip(*p))
def quilt(name,K,mat,NU=420,NV=300,q=9,amp=.13,seed=0,open_=False,sq=2.6,coll=None,wr=1.0):
    """K: list of (cx,cy,cz,a,b) stations from bottom to top; q quilt rows; superellipse sections"""
    v=[];f=[]
    ln=[0]; C=[cat(K,j/(NV-1)) for j in range(NV)]
    for j in range(1,NV): ln.append(ln[-1]+(Vector(C[j][:3])-Vector(C[j-1][:3])).length+.35*abs(C[j][3]-C[j-1][3]))
    T=ln[-1]
    for j in range(NV):
        cx,cy,cz,a,b=C[j]; d=Vector(C[min(NV-1,j+1)][:3])-Vector(C[max(0,j-1)][:3]); d=d.normalized() if d.length>1e-6 else Vector((0,0,1)); d=-d if d.z<0 else d; ux=Vector((1,0,0)); ux=(ux-d*ux.dot(d)).normalized(); uy=d.cross(ux)
        s=ln[j]/T*q+.0; ph=s%1; puff=abs(math.sin(pi*ph))**.55
        for i in range(NU):
            th=2*pi*i/NU; c,sn=math.cos(th),math.sin(th); r=(abs(c)**sq+abs(sn)**sq)**(-1/sq); x,y=a*c*r,b*sn*r; nrm=Vector((c/a,sn/b)).normalized(); p3=(c*3.1+seed,sn*3.1,s*.9)
            big=noise.noise((c*1.7+seed,sn*1.7,s*.55)); seam=1-puff; fold=noise.noise((c*7.5+seed*3,sn*7.5,s*.8+seed)); fine=noise.noise((c*17+seed,sn*17,s*2.1))
            h=amp*(puff-.5)*(1+.6*big)+wr*(.085*fold*(.3+seam*1.5)+.032*fine*(.35+seam)+.05*noise.noise((c*4.2+seed,sn*4.2,s*1.6)))+.10*big
            o=ux*(x+nrm.x*h)+uy*(y+nrm.y*h); v.append((cx+o.x,cy+o.y,cz+o.z))
    for j in range(NV-1):
        for i in range(NU): a_=j*NU+i; b_=j*NU+(i+1)%NU; f.append((a_,b_,b_+NU,a_+NU))
    m=bpy.data.meshes.new(name); m.from_pydata(v,[],f); m.update(); m.materials.append(mat)
    for p in m.polygons: p.use_smooth=True
    ob=bpy.data.objects.new(name,m); (coll or bpy.context.scene.collection.objects).link(ob); s=ob.modifiers.new('s','SUBSURF'); s.levels=0; s.render_levels=1; return ob
def build(mat,metal,inner):
    O=[]
    O.append(quilt('torso',[(0,.1,-6.2,1.75,1.12),(0,.1,-5.2,1.85,1.18),(0,.08,-4.2,1.98,1.22),(0,.08,-3.3,2.06,1.22),(0,.1,-2.8,1.94,1.12),(0,.12,-2.42,1.66,1.0),(0,.1,-2.12,1.26,.92),(0,.06,-1.86,1.0,.92)],mat,q=8,amp=.115,seed=2.3,wr=1.35))
    O.append(quilt('collar',[(0,.06,-1.98,1.10,1.02),(0,.04,-1.7,1.10,1.04),(0,.02,-1.35,1.08,1.06),(0,0,-1.02,1.10,1.09),(0,0,-.86,1.06,1.05),(0,0,-.86,.96,.95),(0,0,-1.15,.92,.91),(0,0,-1.6,.88,.87)],mat,NV=200,q=3.0,amp=.11,seed=7.1,wr=1.15))
    for s in(-1,1): O.append(quilt('arm',[(s*.95,.16,-2.42,.66,.62),(s*1.5,.14,-2.62,.78,.76),(s*2.12,.10,-2.95,.86,.86),(s*2.42,.02,-3.6,.84,.86),(s*2.56,-.1,-4.4,.80,.84),(s*2.6,-.3,-5.3,.74,.78),(s*2.55,-.5,-6.2,.7,.72)],mat,q=8,amp=.115,seed=4.7+s*3,wr=1.35))
    bpy.ops.mesh.primitive_cylinder_add(radius=.78,depth=.7,location=(0,.06,-1.75),vertices=96); n=bpy.context.active_object; n.data.materials.append(inner); O.append(n)
    # zip down the front
    import itertools
    pts=[(0,-1.17-.02*math.sin(z*5),z) for z in [-.92-.045*k for k in range(24)]]+[(0,-1.10-.14*min(1,(-2.0-z)/.8)-.0,z) for z in [-2.0-.045*k for k in range(90)]]
    c=bpy.data.curves.new('zip','CURVE'); c.dimensions='3D'; c.bevel_depth=.035; sp=c.splines.new('POLY'); sp.points.add(len(pts)-1)
    for i,p in enumerate(pts): sp.points[i].co=(*p,1)
    z=bpy.data.objects.new('zip',c); bpy.context.scene.collection.objects.link(z); c.materials.append(inner); O.append(z)
    for i,p in enumerate(pts[::1]):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(p[0]+(.018 if i%2 else -.018),p[1]-.03,p[2])); b=bpy.context.active_object; b.scale=(.05,.03,.018); b.data.materials.append(metal); O.append(b)
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,-1.24,-1.1)); b=bpy.context.active_object; b.scale=(.06,.03,.2); m=b.modifiers.new('b','BEVEL'); m.width=.2; b.data.materials.append(metal); O.append(b)
    return O
