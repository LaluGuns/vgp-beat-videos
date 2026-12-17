"""VG Cut: house lettering drawn to match the pistol mark. Heavy square strokes, cut corners, 9 degree slant. outline(text) -> polygons with holes"""
from shapely.geometry import LineString,Polygon,box
from shapely.ops import unary_union
from shapely import affinity
W=.235; h=W/2
def S(*p,w=W,cap='flat'): return LineString(p).buffer(w/2,cap_style=cap,join_style='mitre',mitre_limit=6)
L,R,B,T,M=h,.82-h,h,1-h,.5
def ch(g,*c):   # cut corners: (x,y,size,dx,dy)
    for x,y,s,dx,dy in c: g=g.difference(Polygon([(x,y),(x+dx*s,y),(x,y+dy*s)]))
    return g
r_=.82
def V2(x,y,s=.15): return (x,y,s,1 if x==0 else -1,1 if y==0 else -1)
def glyphs():
    G={}
    G['A']=(unary_union([Polygon([(0,0),(.33,1),(.63,1),(.96,0),(.70,0),(.48,.70),(.26,0)]),box(.24,.17,.72,.36)]),.96)
    G['B']=(ch(unary_union([box(0,0,r_,1)]).difference(unary_union([box(W,W*.82,r_-W,.5-W*.36),box(W,.5+W*.36,r_-W-.02,1-W*.82)])),V2(r_,0),V2(r_,1),(r_,.5,.10,-1,1),(r_,.5,.10,-1,-1)),r_)
    G['C']=(ch(S((r_,B),(L,B),(L,T),(r_,T)),V2(0,0),V2(0,1)),r_)
    G['D']=(ch(box(0,0,r_,1).difference(box(W,W,r_-W,1-W)),V2(r_,0,.2),V2(r_,1,.2)),r_)
    G['E']=(unary_union([S((.74,B),(L,B),(L,T),(.74,T)),box(0,.5-W*.43,.66,.5+W*.43)]),.74)
    G['F']=(unary_union([S((L,0),(L,T),(.74,T)),box(0,.44-W*.43,.66,.44+W*.43)]),.74)
    G['G']=(ch(unary_union([S((r_,T),(L,T),(L,B),(R,B),(R,.56)),box(.44,.56-W*.86,r_,.56)]),V2(0,0),V2(0,1),V2(r_,0)),r_)
    G['H']=(unary_union([box(0,0,W,1),box(r_-W,0,r_,1),box(0,.5-h,r_,.5+h)]),r_)
    G['I']=(box(0,0,W,1),W)
    G['J']=(ch(S((L,.36),(L,B),(R,B),(R,1)),V2(0,0),V2(r_,0)),r_)
    G['K']=(unary_union([box(0,0,W,1),Polygon([(W-.02,.40),(.54,1),(.86,1),(.40,.46)]),Polygon([(.27,.53),(.50,.70),(.90,0),(.60,0)])]),.88)
    G['L']=(S((L,1),(L,B),(.72,B)),.72)
    G['M']=(unary_union([box(0,0,W,1),box(1.06-W,0,1.06,1),Polygon([(0,1),(.27,1),(.53,.52),(.79,1),(1.06,1),(1.06,.9),(.62,.14),(.44,.14),(0,.9)])]),1.06)
    G['N']=(unary_union([box(0,0,W,1),box(.88-W,0,.88,1),Polygon([(0,1),(.27,1),(.88,0),(.61,0)])]),.88)
    G['O']=(ch(box(0,0,.86,1).difference(box(W,W,.86-W,1-W)),V2(0,0),V2(0,1),(.86,0,.15,-1,1),(.86,1,.15,-1,-1)),.86)
    G['P']=(ch(unary_union([box(0,0,W,1),box(0,.34,r_,1)]).difference(box(W,.34+W*.85,r_-W,1-W*.85)),V2(r_,1),(r_,.34,.15,-1,1)),r_)
    G['Q']=(unary_union([G['O'][0],Polygon([(.42,.34),(.64,.34),(.95,-.06),(.70,-.06)])]),.9)
    G['R']=(unary_union([ch(unary_union([box(0,0,W,1),box(0,.36,r_,1)]).difference(box(W,.36+W*.83,r_-W,1-W*.83)),V2(r_,1),(r_,.36,.12,-1,1)),Polygon([(.30,.42),(.57,.42),(.86,0),(.57,0)])]),.84)
    G['S']=(ch(S((.80,T),(L,T),(L,.5),(R-.0,.5),(R,B),(0,B)),V2(0,1),V2(r_,0),(0,.5-h,.11,1,1),(r_,.5+h,.11,-1,-1)),r_)
    G['T']=(unary_union([box(0,1-W,.84,1),box(.42-h,0,.42+h,1)]),.84)
    G['U']=(ch(S((L,1),(L,B),(.86-h,B),(.86-h,1)),V2(0,0),(.86,0,.15,-1,1)),.86)
    G['V']=(Polygon([(0,1),(.265,1),(.48,.31),(.695,1),(.96,1),(.63,0),(.33,0)]),.96)
    G['W']=(Polygon([(0,1),(.25,1),(.385,.34),(.55,.92),(.77,.92),(.935,.34),(1.07,1),(1.32,1),(1.08,0),(.80,0),(.66,.52),(.52,0),(.24,0)]),1.32)
    G['X']=(Polygon([(0,1),(.30,1),(.47,.70),(.64,1),(.94,1),(.62,.5),(.94,0),(.64,0),(.47,.30),(.30,0),(0,0),(.32,.5)]),.94)
    G['Y']=(Polygon([(0,1),(.29,1),(.47,.62),(.65,1),(.94,1),(.59,.38),(.59,0),(.35,0),(.35,.38)]),.94)
    G['Z']=(Polygon([(0,1),(.82,1),(.82,.78),(.34,W),(.82,W),(.82,0),(0,0),(0,.22),(.48,1-W),(0,1-W)]),.82)
    G['0']=(G['O'][0],.86); G['1']=(Polygon([(0,.74),(.22,1),(.44,1),(.44,0),(.2,0),(.2,.70),(.0,.56)]),.44)
    G['2']=(ch(S((0,T),(R,T),(R,.5),(L,.5),(L,B),(r_,B)),V2(r_,1),V2(0,0),(r_,.5-h,.11,-1,1),(0,.5+h,.11,1,-1)),r_)
    G['3']=(ch(unary_union([S((0,T),(R,T),(R,B),(0,B)),box(.18,.5-W*.43,r_,.5+W*.43)]),V2(r_,0),V2(r_,1)),r_)
    G['4']=(unary_union([box(r_-W-.06,0,r_-.06,1),S((L,1),(L,.36),(.9,.36))]),.9)
    G['5']=(ch(S((.80,T),(L,T),(L,.54),(R,.54),(R,B),(0,B)),V2(r_,0),(r_,.54+h,.13,-1,-1)),r_)
    G['6']=(ch(unary_union([S((.80,T),(L,T),(L,B),(R,B),(R,.5),(L,.5))]),V2(0,0),V2(0,1),V2(r_,0),(r_,.5+h,.13,-1,-1)),r_)
    G['7']=(Polygon([(0,1),(r_,1),(r_,.76),(.44,0),(.16,0),(.53,1-W),(0,1-W)]),r_)
    G['8']=(ch(box(0,0,r_,1).difference(unary_union([box(W,W*.85,r_-W,.5-W*.4),box(W,.5+W*.4,r_-W,1-W*.85)])),V2(0,0),V2(0,1),V2(r_,0),V2(r_,1)),r_)
    G['9']=(affinity.rotate(G['6'][0],180,origin=(r_/2,.5)),r_)
    G['$']=(unary_union([G['S'][0],box(.41-.06,-.12,.41+.06,1.12)]),r_); G['.']=(box(0,0,W,W),W); G['+']=(unary_union([box(0,.4,.6,.6),box(.2,.2,.4,.8)]),.6); G['#']=(unary_union([box(.17,0,.32,1),box(.50,0,.65,1),box(0,.23,.82,.38),box(0,.62,.82,.77)]),.82); G['-']=(box(0,.4,.5,.6),.5)
    return G
GL=glyphs()
def outline(t,track=.13,space=.42,slant=.16):
    """[(char, x centre, [rings])], total width; each glyph centred on its own x, height 1"""
    x=0;O=[]
    for c in t.upper():
        if c==' ': x+=space-track; continue
        g,w=GL[c]; g=affinity.affine_transform(g.buffer(0),[1,slant,0,1,-slant/2,0]); P=[]
        for p in (g.geoms if g.geom_type=='MultiPolygon' else [g]):
            p=p.buffer(-.008,join_style='round').buffer(.008,join_style='round').simplify(.0015); P+= [list(p.exterior.coords)[:-1]]+[list(i.coords)[:-1] for i in p.interiors]
        O.append((c,x+w/2,[[(a-w/2,b) for a,b in r] for r in P])); x+=w+track
    tot=x-track; return [(c,cx-tot/2,P) for c,cx,P in O],tot
def draw(im,t,xy,size,col,anchor='ls',track=.13,ss=3):
    from PIL import Image,ImageDraw
    O,tot=outline(t,track); w,hh=int((tot+.3)*size)+4,int(size*1.3)+4; m=Image.new('L',(w*ss,hh*ss),0)
    from PIL import ImageChops
    for c,cx,P in O:
        l=Image.new('L',m.size,0); d=ImageDraw.Draw(l)
        for i,r in enumerate(P): d.polygon([((cx+tot/2+.12+a)*size*ss,(1.14-b)*size*ss) for a,b in r],fill=255 if Polygon(r).area and not any(Polygon(q).contains(Polygon(r)) for q in P if q is not r) else 0)
        m=ImageChops.lighter(m,l)
    m=m.resize((w,hh),Image.LANCZOS); x,y=xy; x-= .12*size if anchor[0]=='l' else (tot+.12)*size if anchor[0]=='r' else (tot/2+.12)*size
    if len(col)==4: m=m.point(lambda v:int(v*col[3]/255))
    if im.mode=='RGBA': l=Image.new('RGBA',im.size,col[:3]+(0,)); l.paste(Image.new('RGBA',m.size,col[:3]+(255,)),(int(x),int(y-1.14*size)),m); im.alpha_composite(l)
    else: im.paste(Image.new('RGB',m.size,col[:3]),(int(x),int(y-1.14*size)),m)
    return tot*size
if __name__=='__main__':
    from PIL import Image
    from mark import ink
    im=Image.new('RGB',(1500,900),(12,12,14)); c=(242,236,224)
    draw(im,'VIRZY GUNS',(60,150),96,c); draw(im,'BEATS',(60,240),60,(255,106,31)); draw(im,'LOW ORBIT',(60,400),130,c); draw(im,'LEASE FROM $29',(60,480),50,(255,106,31)); draw(im,'SUBSCRIBE',(760,480),50,c)
    draw(im,'ABCDEFGHIJKLM',(60,610),76,c); draw(im,'NOPQRSTUVWXYZ',(60,720),76,c); draw(im,'0123456789 135 BPM',(60,830),70,c); im.save('C:/tmp/a3d/font.jpg',quality=92)
