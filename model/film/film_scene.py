"""Renders the film with Blender's Python package (pip install bpy). Geometry: build_improved.py. Concept only, not to scale.
Run: python3 film_scene.py OUTDIR FIRST LAST [STEP] [SAMPLES] [SCALE]"""
import os,sys,time,math
HERE=os.path.dirname(os.path.abspath(__file__)); M=os.environ.get("MADANG_MODEL",os.path.join(HERE,"..")); sys.path[:0]=[HERE,M]
import numpy as np, bpy, bmesh
import film_time as F
A=sys.argv[1:]; sys.argv=sys.argv[:1]
import build_improved as BI
D=dict(np.load(os.path.join(HERE,"film_data.npz"))); rng=np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; COLL=S.collection
FADE=[]; MATS={}
def mat(name,col,metal=0.,rough=.4,emit=None,es=0.,alpha=1.,env=False,pattern=None,coat=0.,attr=None,image=None,spec=.5):
    m=bpy.data.materials.new(name); m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; b=N["Principled BSDF"]; o=N["Material Output"]
    b.inputs["Base Color"].default_value=(*col,1); b.inputs["Metallic"].default_value=metal; b.inputs["Roughness"].default_value=rough; b.inputs["Alpha"].default_value=alpha
    b.inputs["Coat Weight"].default_value=coat; b.inputs["Specular IOR Level"].default_value=spec
    if emit: b.inputs["Emission Color"].default_value=(*emit,1); b.inputs["Emission Strength"].default_value=es
    if attr:
        a=N.new("ShaderNodeAttribute"); a.attribute_name="Col"; e=N.new("ShaderNodeEmission"); e.inputs[1].default_value=es; L.new(a.outputs["Color"],e.inputs[0]); L.new(e.outputs[0],o.inputs[0])
    if pattern:                                                        # circuit-like floor plan: two brick patterns in object space
        px,py,lo,hi,seam=pattern; tc=N.new("ShaderNodeTexCoord"); mp=N.new("ShaderNodeMapping"); L.new(tc.outputs["Object"],mp.inputs[0])
        k=N.new("ShaderNodeTexBrick"); L.new(mp.outputs[0],k.inputs[0]); k.inputs["Color1"].default_value=(*lo,1); k.inputs["Color2"].default_value=(*hi,1); k.inputs["Mortar"].default_value=(*seam,1)
        k.inputs["Scale"].default_value=1.; k.inputs["Brick Width"].default_value=px; k.inputs["Row Height"].default_value=py; k.inputs["Mortar Size"].default_value=min(px,py)*.055; k.offset=.37
        L.new(k.outputs[0],b.inputs["Base Color"]); r=N.new("ShaderNodeMapRange"); r.inputs[3].default_value=rough; r.inputs[4].default_value=rough+.25; L.new(k.outputs[1],r.inputs[0]); L.new(r.outputs[0],b.inputs["Roughness"])
    if image:
        tc=N.new("ShaderNodeTexCoord"); mp=N.new("ShaderNodeMapping"); mp.inputs["Location"].default_value=(.5,.5,0); mp.inputs["Scale"].default_value=(1/35.5,1/35.5,1); im=N.new("ShaderNodeTexImage"); im.image=image; im.extension="EXTEND"
        L.new(tc.outputs["Object"],mp.inputs[0]); L.new(mp.outputs[0],im.inputs[0]); L.new(im.outputs[0],b.inputs["Emission Color"]); L.new(im.outputs[0],b.inputs["Base Color"]); b.inputs["Emission Strength"].default_value=es
    if env:                                                            # surroundings can fade to black
        x=N.new("ShaderNodeMixShader"); k=N.new("ShaderNodeEmission"); k.inputs[0].default_value=(0,0,0,1); x.inputs[0].default_value=0; L.new(b.outputs[0],x.inputs[1]); L.new(k.outputs[0],x.inputs[2]); L.new(x.outputs[0],o.inputs[0]); FADE.append(x)
    MATS[name]=m; return m
def mesh(name,parts,m,bevel=0.,parent=None):
    """parts: list of (lo, hi, kind) boxes, or cylinders standing up (kind 1)"""
    bm=bmesh.new()
    for lo,hi,k in parts:
        c=[(a+b)/2 for a,b in zip(lo,hi)]; s=[abs(b-a) for a,b in zip(lo,hi)]
        from mathutils import Matrix as X
        T=X.Translation(c)@X.Diagonal((*s,1))
        if k: bmesh.ops.create_cone(bm,cap_ends=True,segments=40,radius1=.5,radius2=.5,depth=1,matrix=T)
        else: bmesh.ops.create_cube(bm,size=1,matrix=T)
    if bevel: bmesh.ops.bevel(bm,geom=[e for e in bm.edges if e.calc_face_angle(0)>1.],offset=bevel,segments=2,affect="EDGES",clamp_overlap=True)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); o=bpy.data.objects.new(name,me); COLL.objects.link(o)
    if parent: o.parent=parent
    return o
def empty(n,parent=None): o=bpy.data.objects.new(n,None); COLL.objects.link(o); o.parent=parent; return o
def bx(*p): return ((p[0],p[2],p[4]),(p[1],p[3],p[5]),0)
def cyl(x,y,r,z0,z1): return ((x-r,y-r,z0),(x+r,y+r,z1),1)
def hose(name,pts,r,m,parent):
    c=bpy.data.curves.new(name,"CURVE"); c.dimensions="3D"; c.bevel_depth=r; c.bevel_resolution=5; c.resolution_u=14; s=c.splines.new("NURBS"); s.points.add(len(pts)-1); s.use_endpoint_u=True; s.order_u=3
    for q,p in zip(s.points,pts): q.co=(*p,1)
    c.materials.append(m); o=bpy.data.objects.new(name,c); COLL.objects.link(o); o.parent=parent; return o
# ---------------- package
mat("cooler",(.42,.50,.58),1.,.24); mat("lid",(.50,.58,.66),1.,.20,alpha=1.); mat("water",(.05,.30,.85),0,.15,(.05,.35,1.),.25,.30); mat("warm",(.85,.25,.12),0,.15,(1.,.22,.08),.22,.30)
mat("core",(.4,.12,.05),.5,.28,coat=.6,pattern=(1.1,.7,(.50,.13,.04),(.36,.085,.028),(.66,.24,.09)))
mat("sram",(.05,.3,.2),.4,.30,coat=.5,pattern=(.9,.9,(.025,.22,.165),(.018,.165,.13),(.05,.34,.26))); mat("seat",(.35,.75,.8),.8,.2)
mat("hbm",(.10,.09,.26),.3,.35,coat=.3); mat("hbm2",(.24,.22,.52),.3,.35,coat=.3); mat("basedie",(.5,.2,.5),.4,.28,coat=.6,pattern=(1.4,.8,(.38,.12,.42),(.29,.08,.34),(.55,.24,.58)))
mat("column",(1.,.62,.18),1.,.22); mat("rail",(1.,.62,.18),1.,.25); mat("sigcol",(.35,.80,.68),1.,.3); mat("frame",(.045,.06,.07),0,.45); mat("interposer",(.16,.18,.17),.2,.4)
PK=empty("package"); LAY={l:empty(l,PK) for l in F.LIFT}; OBJ={}
def channels(l,r,z,up):                                                # true direction: the fine channels run across, from a cold duct to a warm one
    q=lambda a,b:sorted((z+up*a,z+up*b)); e=np.linspace(-r+1.2,r-1.2,121); z0,z1=q(.8,1.9)
    return [bx(-r+.5,r-.5,e[i],e[i+1],z0,z1) for i in range(0,120,2)]+[bx(*sorted((s*r,s*(r-.5))),-r,r,z0,z1) for s in(-1,1)]
g={}
for l,m,a,b,k in BI.build():
    if l in("top","low") and (m=="water" or (m=="cooler" and abs(abs(b[2]-a[2])-1.1)<1e-6)): continue
    g.setdefault((l,m),[]).append((a,b,k))
g[("top","cooler")]+=channels("top",21,11.2,1); g[("low","cooler")]+=channels("low",18.6,1.6,-1)
for (l,m),p in g.items(): OBJ[l,m]=mesh(f"{l}.{m}",p,MATS[m],{"core":.14,"sram":.10,"hbm":.05,"hbm2":.05,"basedie":.06,"frame":.18,"lid":.10}.get(m,.03 if len(p)<20 else 0),LAY[l])
# heat maps on blocks and planes
HT={}; HV={}
cells=[(12*i,12*j) for i in(-1,0,1) for j in(-1,0,1)]
for k in("new","base"):
    mm=mat("heat"+k,(0,0,0),0,.5,attr=True,es=.62); HT[k]=o=mesh("heat"+k,[bx(x-5.5,x+5.5,y-5.5,y+5.5,2.75+i*.62,2.75+i*.62+.56) for x,y in cells for i in range(8)],mm); me=o.data; bm=bmesh.new(); bm.from_mesh(me)
    bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if e.calc_length()>5],cuts=9,use_grid_fill=True); bm.to_mesh(me); bm.free(); me.color_attributes.new("Col","FLOAT_COLOR","POINT"); v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get("co",v); HV[k]=v.reshape(-1,3)
HT["new"].parent=LAY["hbm"]
# ---------------- the published design, for the comparison: HBM under the tier with no plate below it
BS=empty("base"); BL={}
for l,z in(("bhbm",0),("bsram",F.LIFT_CMP["sram"]),("bcore",F.LIFT_CMP["core"])): BL[l]=empty(l,BS); BL[l].location=(0,0,z)
HT["base"].parent=BL["bhbm"]
for l,m,b in(("bsram","sram",.1),("bsram","seat",.03),("bcore","core",.14)): mesh("b"+m,g[(l[1:],m)],MATS[m],b,BL[l])
# ---------------- module, tray, rack (generic shapes of our own)
E=empty("tray"); black=mat("black",(.018,.021,.026),.6,.38,env=True); graph=mat("graph",(.07,.08,.095),.9,.34,env=True); alu=mat("alu",(.55,.58,.62),1.,.28,env=True); pcb=mat("pcb",(.012,.035,.045),.1,.4,env=True,pattern=(7.,3.,(.010,.032,.042),(.012,.040,.050),(.03,.10,.11)))
gold=mat("gold",(1.,.62,.2),1.,.25,env=True); chip=mat("chip",(.025,.027,.03),.2,.3,env=True); cold=mat("cold",(.03,.16,.5),0,.25,(.03,.25,1.),.35,env=True,coat=.8); hot=mat("hot",(.5,.08,.03),0,.25,(1.,.14,.03),.35,env=True,coat=.8); led=mat("led",(0,0,0),0,.5,(.25,.75,1.),7.,env=True); vent=mat("vent",(.006,.007,.009),.2,.6,env=True)
def ring(r0x,r1x,r0y,r1y,z0,z1): return [bx(-r1x,-r0x,-r1y,r1y,z0,z1),bx(r0x,r1x,-r1y,r1y,z0,z1),bx(-r0x,r0x,-r1y,-r0y,z0,z1),bx(-r0x,r0x,r0y,r1y,z0,z1)]
def module(P):
    out=[mesh("mbase",[bx(-49,49,-64,64,-13,-10)]+ring(46,49,61,64,-10,29.5),graph,.6,P),mesh("mboard",ring(19,45.5,19,60.5,-1.6,0),pcb,.1,P)]
    ch=[]; cap=[]; r=np.random.default_rng(3)
    for s in(-1,1):
        for y in np.arange(-44,45,11): ch.append(bx(*sorted((s*31,s*39)),y-3.8,y+3.8,0,5.2))
        for x in np.arange(-36,37,6): cap.append(cyl(x,s*36,1.9,0,6.4)); 
        for x in np.arange(-38,39,4.2): cap.append(bx(x-1.1,x+1.1,s*46-.7,s*46+.7,0,1.3))
        for x in(-24,0,24): ch.append(bx(x-8,x+8,*sorted((s*50,s*57)),0,3))
    out+=[mesh("mchip",ch,chip,.3,P),mesh("mcap",cap,alu,.15,P),mesh("mgold",[bx(*sorted((s*28.5,s*29.6)),-22,22,0,3) for s in(-1,1)],gold,.1,P)]
    x,y=21*.62,21*.76
    out+=[hose("mh1",[(-x,-y,18.5),(-x,-y,25.),(-x,-34,25.),(-x,-52,14),(-x,-66,14),(-x,-72,14)],2.3,cold,P),hose("mh2",[(x,y,18.5),(x,y,25.),(x+9,y-4,25.5),(27,-10,24),(27,-44,18),(27,-58,14),(27,-72,14)],2.3,hot,P)]
    out+=[mesh("mq",[((q-3.4,-76,10.6),(q+3.4,-66,17.4),0) for q in(-x,27)],alu,.8,P)]
    return out
def modlid(P):
    o=[mesh("lidm",[bx(-49,49,-64,64,29.8,33.)]+[bx(-40,40,y-1.1,y+1.1,33.,33.9) for y in np.arange(-52,-19,5.5)],graph,.7,P),mesh("lidl",[bx(-40,40,56.4,57.4,33.,33.4)],led,.05,P)]
    c=bpy.data.curves.new("name","FONT"); c.body="MADANG"; c.size=17; c.align_x="CENTER"; c.align_y="CENTER"; c.extrude=.25; c.font=bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf"); c.space_character=1.12; c.materials.append(alu); t=bpy.data.objects.new("name",c); COLL.objects.link(t); t.parent=P; t.location=(0,18,33.1); o.append(t); return o
T0=E; HM=empty("hero",T0); HOSE=[o for o in module(HM) if o.name.startswith("mh")]; LID=empty("lid",E); modlid(LID)
def copy_tree(src,dst):
    for o in src.children:
        n=o.copy(); COLL.objects.link(n); n.parent=dst
POS=[(-110+110*i,160*j) for j in(0,1) for i in range(4)]
for x,y in POS:
    if (x,y)==(0,0): continue
    p=empty("mod",E); p.location=(x,y,0); 
    if y==0: copy_tree(HM,p)
    else: copy_tree(HM,p)
    copy_tree(LID,p)
E=empty("body",T0); E.location=(55,0,0)      # tray body, centred on the four columns
# tray: x from -220 to 220 around -0; manifold pipes in front of each row
CX=-0.; tr=[bx(-222,222,-420,260,-20,-17),bx(-222,-219,-420,260,-17,27),bx(219,222,-420,260,-17,27)]
mesh("tray",tr,graph,.5,E)
for y in(-88,72):
    for z,m,n in((14,cold,"c"),(14,hot,"h")):
        yy=y+(-4 if n=="c" else 8)
    mesh("man",[bx(-212,212,y-9,y-1,6,16)],cold,2.4,E); mesh("man2",[bx(-212,212,y-20,y-12,6,16)],hot,2.4,E)
    mesh("clamp",[bx(x-3,x+3,y-22,y+1,-17,18) for x in(-212,-110,0,110,212)],black,.5,E)
fr=[]; ch=[]; al=[]
for sx in(-1,1):
    al.append(bx(*sorted((sx*62,sx*142)),-262,-182,-10,6)); al+= [bx(*sorted((sx*62,sx*142)),-262+k*8,-262+k*8+2.5,6,15) for k in range(11)]
    for i in range(12): ch.append(bx(sx*102-52+i*3.2-2 if False else sx*(20+i*3.1)-.8,sx*(20+i*3.1)+.8,-290,-150,-12,18))
mesh("cpu",al,alu,.4,E); mesh("dimm",ch,pcb,.1,E); mesh("dimmled",[(( a[0],-289,18.),(b[0],-151,18.4),0) for a,b,_ in ch],led if False else graph,0,E)
mesh("mb",[bx(-215,215,-330,-120,-16,-14)],pcb,.2,E)
mesh("ssd",[bx(-205+i*41,-205+i*41+37,-412,-345,-12,16) for i in range(10)],black,.8,E)
def front(P,first=False):
    y=-424
    a=[mesh("fp",ring(150,222,0,.1,0,0)[:0]+[bx(-222,222,y,y+6,-20,24)],black,1.2,P),mesh("fv",[bx(-190+i*13.2,-190+i*13.2+9.4,y-.5,y+.5,-11,14) for i in range(24)],vent,.3,P),
       mesh("fl",[bx(150,205,y-1.,y,1,2.6)],led,.1,P),mesh("fh",[bx(s*212-4,s*212+4,y-14,y,-16,20) for s in(-1,1)],alu,1.6,P),mesh("fd",[bx(150+i*7,152.4+i*7,y-1.,y,9,11.4) for i in range(6)],led,.1,P)]
    return a
front(E); RK=empty("rack"); one=empty("tray1",None); front(one); mesh("top1",[bx(-222,222,-420,260,22,24)],black,.4,one); one.location=(0,0,50)
one.parent=RK
for k in list(range(-9,0))+list(range(2,12)):
    p=empty("tn",RK); p.location=(0,0,50*k); copy_tree(one,p)
mesh("posts",[bx(*sorted((s*230,s*262)),-440,-405,-520,620) for s in(-1,1)]+[bx(*sorted((s*230,s*262)),240,290,-520,620) for s in(-1,1)]+[bx(-262,262,-440,290,600,625)],graph,3,RK)
mesh("plines",[bx(s*246-1.2,s*246+1.2,-441.5,-440,-460,590) for s in(-1,1)],led,.2,RK)
for s in(-1,1):
    for n,m,x in(("c",cold,272),("h",hot,290)): mesh("riser",[cyl(s*x,-300,7,-520,620)],m,0,RK)
floor=mesh("floor",[bx(-6000,6000,-6000,6000,-540,-520)],mat("floor",(.015,.017,.02),0,.22,env=True),0,None)
# ---------------- moving points
def dots(name,n,r,es):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1); v=np.array([x.co for x in bm.verts],np.float32); f=np.array([[q.index for q in p.verts] for p in bm.faces]); bm.free()
    me=bpy.data.meshes.new(name); nv,nf=len(v),len(f); me.vertices.add(n*nv); me.loops.add(n*nf*3); me.polygons.add(n*nf); me.loops.foreach_set("vertex_index",(f[None]+np.arange(n)[:,None,None]*nv).ravel().astype(np.int32)); me.polygons.foreach_set("loop_start",np.arange(n*nf,dtype=np.int32)*3)
    me.update(calc_edges=True); me.color_attributes.new("Col","FLOAT_COLOR","POINT"); me.materials.append(mat(name,(0,0,0),attr=True,es=es)); o=bpy.data.objects.new(name,me); COLL.objects.link(o); o.visible_shadow=False
    def put(p,c,s=1.):
        s=np.broadcast_to(np.asarray(s,np.float32),(n,)) if np.ndim(s) else np.full(n,s,np.float32)
        me.vertices.foreach_set("co",(p[:,None].astype(np.float32)+v[None]*(r*s)[:,None,None]).ravel()); a=np.ones((n,nv,4),np.float32); a[...,:3]=c[:,None]; me.color_attributes["Col"].data.foreach_set("color",a.ravel()); me.update()
    return o,put
def ramp(x,k):
    x=np.clip(x,0,1)[...,None]; k=np.array(k,float); i=np.minimum((x*(len(k)-1)).astype(int),len(k)-2)[...,0]; f=x*(len(k)-1)-i[...,None]; return k[i]*(1-f)+k[i+1]*f
WC=[(.01,.10,1.),(.03,.45,1.),(.35,.55,.95),(1.,.35,.08),(1.,.08,.02)]      # cold water to warm water
HC=[(.02,.03,.16),(.06,.12,.55),(.32,.08,.62),(.80,.10,.32),(1.,.36,.05),(1.,.82,.25)]      # surfaces, 40 to 86 C
heat=lambda T,lo=20.,hi=86.: ramp((T-lo)/(hi-lo),HC)
class Water:
    """points that follow the drawn path: port, cold duct, down, along a fine channel, up, warm duct, port"""
    def __init__(s,n,r,z,up,tmap,T0,name):
        s.o,s.put=dots(name,n,.16,1.5); s.n=n; g=np.linspace(-r+.6,r-.6,11); c=(g[1:]+g[:-1])/2; d=rng.integers(0,5,n)*2; e=np.where((d==0)|(rng.random(n)<.5),d+1,d-1)
        yd=rng.uniform(-r+1.6,r-1.6,n); j=rng.normal(0,.55,n).clip(-1.1,1.1); zd=z+up*rng.uniform(2.3,3.8,n); zc=z+up*rng.uniform(.95,1.75,n); y0,y1=-r+1.4,r-1.4
        e1=np.linspace(-r+1.2,r-1.2,121); yc=np.round((yd-(e1[1]+e1[2])/2)/(e1[2]-e1[0]))*(e1[2]-e1[0])+(e1[1]+e1[2])/2; xa=c[d]+j; xb=c[e]+j
        s.k=np.stack([np.c_[xa,np.full(n,y0),zd],np.c_[xa,yc,zd],np.c_[xa,yc,zc],np.c_[xb,yc,zc],np.c_[xb,yc,zd],np.c_[xb,np.full(n,y1),zd]],1)
        L=np.linalg.norm(np.diff(s.k,axis=1),axis=2); L[:,2]*=1.6; s.c=np.c_[np.zeros(n),np.cumsum(L,1)]; s.ph=rng.random(n); s.T0=T0
        ix=np.clip(((c[e]/r*.5+.5)*80).astype(int),0,79); iy=np.clip(((yd/r*.5+.5)*72).astype(int),0,71); s.dT=tmap[ix,iy]-T0
    def step(s,t,v=9.,T=40.,on=1.):
        l=s.c[:,-1]; q=(s.ph*l+v*t)%l; p=np.zeros((s.n,3)); 
        for i in range(5):
            m=(q>=s.c[:,i])&(q<=s.c[:,i+1]); f=((q-s.c[:,i])/np.maximum(s.c[:,i+1]-s.c[:,i],1e-6))[:,None]; p=np.where(m[:,None],s.k[:,i]*(1-f)+s.k[:,i+1]*f,p)
        w=np.clip((q-s.c[:,2])/(s.c[:,3]-s.c[:,2]),0,1); s.put(p,ramp(w*s.dT/4.6,WC),on*np.minimum(1,np.minimum(q,l-q)/.8))
WT=Water(3400,21,11.2,1,D["water_top"],40.,"wtop"); WT.o.parent=LAY["topduct"]; WL=Water(2400,18.6,1.6,-1,D["water_low"],40.,"wlow"); WL.o.parent=LAY["lowduct"]
def path_dots(o_put,n,K,ph,t,v,col,size):
    """K: n x m x 3 way points"""
    L=np.linalg.norm(np.diff(K,axis=1),axis=2); c=np.c_[np.zeros(n),np.cumsum(L,1)]; l=c[:,-1]; q=((ph+v*t/l)%1)*l; p=np.zeros((n,3))
    for i in range(K.shape[1]-1):
        m=(q>=c[:,i])&(q<=c[:,i+1]); f=((q-c[:,i])/np.maximum(c[:,i+1]-c[:,i],1e-6))[:,None]; p=np.where(m[:,None],K[:,i]*(1-f)+K[:,i+1]*f,p)
    e=np.minimum(1,np.minimum(q,l-q)/1.2); o_put(p,col,size*e)
ND=2600; do,dput=dots("data",ND,.19,1.7); db,dbput=dots("datab",900,.26,1.7); dn,dnput=dots("datan",900,.26,1.7); NH=1500; ho,hput=dots("heatdots",NH,.26,1.7)
corners=[c for c in cells if c!=(0,0)]; ringo=[(-12,-12),(0,-12),(12,-12),(12,0),(12,12),(0,12),(-12,12),(-12,0)]
u5=lambda n:rng.uniform(-4.6,4.6,(n,2)); own=rng.integers(0,8,ND); src=rng.integers(0,9,ND); near=rng.random(ND)<.62
src=np.where(near,[cells.index(ringo[i]) for i in own],src); U=u5(ND); V=u5(ND); PHD=rng.random(ND); kind=rng.random(ND)
Cc=np.array(cells,float); Rr=np.array(ringo,float)
def data_paths(o):
    zh,zs,zc=o["hbm"]+7.8,o["sram"]+9.45,o["core"]+9.4; a=Cc[src]+U; b=Rr[own]+V; K=np.stack([np.c_[a,np.full(ND,zh)],np.c_[a,np.full(ND,zs)],np.c_[b,np.full(ND,zs)],np.c_[b,np.full(ND,zc)]],1)
    m=(kind>.80)&(kind<=.92); b2=Rr[(own+1)%8]+V; K[m]=np.stack([np.c_[b,np.full(ND,zc)],np.c_[b,np.full(ND,zs)],np.c_[b2,np.full(ND,zs)],np.c_[b2,np.full(ND,zc)]],1)[m]      # core to core through the tier
    q=kind>.92; sy=np.where(U[:,0]>0,1.,-1.); x=(V[:,0]*3.6); far=np.c_[x*1.5,sy*55,np.full(ND,o["frame"]+3.)]; K[q]=np.stack([np.c_[b,np.full(ND,zs)],np.c_[x,sy*20.3,np.full(ND,zs)],np.c_[x,sy*20.3,np.full(ND,o["frame"]+3.)],far],1)[q]      # results leave by the signal columns
    c=np.tile([.10,.55,1.],(ND,1)); c[m]=(.15,1.,.55); c[q]=(1.,.72,.15); return K,c,np.where(q,1.35,1.)
hk=rng.random(NH); hc=rng.integers(0,9,NH); hh=rng.integers(0,8,NH); hu=u5(NH); hs=rng.random(NH); hp=rng.random(NH)
def heat_paths(o):
    n=NH; low=hk<.62; z0=np.where(low,o["hbm"]+7.2,o["core"]+10.2); z1=np.where(low,o["low"]+1.9,o["top"]+11.4); a=np.where(low[:,None],Cc[hc],Rr[hh])+hu
    z0=np.where(low,o["hbm"]+2.9+4.4*hs,z0); K=np.stack([np.c_[a,z0],np.c_[a,(z0+z1)/2],np.c_[a,z1]],1); c=np.where(low[:,None],[1.,.20,.04],[1.,.50,.08]); return K,c
qa=rng.integers(0,9,900); qb=rng.integers(0,8,900); qu=u5(900); qv=u5(900); qp=rng.random(900); qk=np.sort(rng.random(900))[rng.permutation(900)]
def cmp_paths(x0):
    zh,zs,zc=97.8,90+F.LIFT_CMP["sram"]+9.45,90+F.LIFT_CMP["core"]+9.4; a=Cc[[cells.index(ringo[i]) for i in qb]]+qu; b=Rr[qb]+qu; f=lambda p,z:np.c_[p[:,0]+x0,p[:,1],np.full(900,z)]; return np.stack([f(a,zh),f(a,zs),f(b,zc)],1)
# ---------------- light, camera, renderer
def area(n,loc,at,size,e,col,parent=None,sy=None):
    from mathutils import Vector as Vc
    l=bpy.data.lights.new(n,"AREA"); l.shape="RECTANGLE"; l.size=size; l.size_y=sy or size; l.energy=e; l.color=col; o=bpy.data.objects.new(n,l); COLL.objects.link(o); o.location=loc; o.rotation_mode="QUATERNION"; o.rotation_quaternion=(Vc(at)-Vc(loc)).to_track_quat("-Z","Y"); o.visible_camera=False; return o
LR=[area("rk",(-700,-1500,900),(0,-300,50),700,6.5e7,(.85,.92,1.)),area("rr",(1100,-900,500),(0,-200,0),300,3.0e7,(.35,.6,1.),sy=1100),area("rt",(0,-100,1100),(0,-60,0),600,2.6e7,(1.,.95,.88))]
LS=[area("sk",(-60,-90,120),(0,0,8),90,3.3e5,(1.,.96,.9)),area("sr",(120,60,60),(0,0,8),30,2.6e5,(.35,.62,1.),sy=150),area("sl",(-130,40,30),(0,0,8),24,1.5e5,(1.,.55,.3),sy=150),area("su",(30,-60,-110),(0,0,0),80,1.1e5,(.6,.75,1.))]
SW=area("sweep",(0,-10,70),(0,0,8),10,0,(1.,1.,1.),sy=130); LGT=empty("lights")
for o in LS+[SW]: o.parent=LGT
Wd=bpy.data.worlds.new("w"); S.world=Wd; Wd.use_nodes=True; n=Wd.node_tree.nodes; k=Wd.node_tree.links; bg=n["Background"]; lp=n.new("ShaderNodeLightPath"); g2=n.new("ShaderNodeBackground"); mx=n.new("ShaderNodeMixShader"); tc=n.new("ShaderNodeTexCoord"); sx=n.new("ShaderNodeSeparateXYZ"); cr=n.new("ShaderNodeValToRGB")
k.new(tc.outputs["Generated"],sx.inputs[0]); mr=n.new("ShaderNodeMapRange"); mr.inputs[1].default_value=-1; k.new(sx.outputs[2],mr.inputs[0]); k.new(mr.outputs[0],cr.inputs[0]); cr.color_ramp.elements[0].color=(.01,.012,.018,1); cr.color_ramp.elements[1].color=(.16,.19,.24,1); k.new(cr.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=1.
g2.inputs[0].default_value=(.0035,.005,.009,1); k.new(lp.outputs["Is Camera Ray"],mx.inputs[0]); k.new(bg.outputs[0],mx.inputs[1]); k.new(g2.outputs[0],mx.inputs[2]); k.new(mx.outputs[0],n["World Output"].inputs[0])
cd=bpy.data.cameras.new("c"); CO=bpy.data.objects.new("c",cd); COLL.objects.link(CO); S.camera=CO; cd.clip_end=20000; cd.clip_start=.5; cd.sensor_width=360
R=S.render; R.engine="CYCLES"; C=S.cycles; C.device="CPU"; C.use_denoising=True; C.denoiser="OPENIMAGEDENOISE"; C.max_bounces=4; C.diffuse_bounces=2; C.glossy_bounces=3; C.transparent_max_bounces=14; C.transmission_bounces=2; C.caustics_reflective=False; C.caustics_refractive=False; C.sample_clamp_indirect=4; C.adaptive_threshold=.03; C.seed=3; R.use_persistent_data=True; R.threads_mode="AUTO"
S.view_settings.view_transform="AgX"; S.view_settings.look="AgX - Medium High Contrast"; R.image_settings.file_format="PNG"; R.image_settings.compression=30
def show(o,on):
    for x in [o]+list(o.children_recursive): x.hide_render=not on
def heat_into(k,m,lo,hi):
    from scipy.ndimage import map_coordinates as mc
    v=HV[k]; x=(v[:,0]/17.6*.5+.5)*(m.shape[0]-4)+1.5; y=(v[:,1]/17.6*.5+.5)*(m.shape[1]-4)+1.5; c=np.ones((len(v),4),np.float32); c[:,:3]=heat(mc(m,[x,y],order=1,mode="nearest"),lo,hi); c[:,:3]*=np.where(v[:,2]%.62<9,1,1)[:,None]
    me=HT[k].data; me.color_attributes["Col"].data.foreach_set("color",c.ravel()); me.update()
def at_T(A_,T): i=np.clip(np.searchsorted(D["Ts"],T)-1,0,len(D["Ts"])-2); f=(T-D["Ts"][i])/(D["Ts"][i+1]-D["Ts"][i]); return A_[i]*(1-f)+A_[i+1]*f
def conv_i(t): return F.sm(t,48.6,53.8)*(len(D["conv"])-1)
def setup(t):
    from mathutils import Matrix as X
    o=F.offsets(t); side=F.SIDE(t); PK.location=(side,0,0)
    for l,e in LAY.items(): e.location=(0,0,o[l])
    rk=t<7.6; env=t<28.2; fade=F.sm(t,25.0,27.6)
    show(RK,rk); RK.location=(55,F.rack_shift(t),0); floor.hide_render=not rk; show(T0,env); lz=F.sm(t,11.2,13.6); LID.location=(0,130*F.sm(t,12.2,14.6),70*lz); LID.rotation_euler=(math.radians(-14)*F.sm(t,11.8,14.),0,0)
    if t>14.8: show(LID,False)
    for h,d in zip(HOSE,((-40,-20,30),(45,10,30))): q=F.sm(t,21.6,23.8); h.location=tuple(q*x for x in d); h.hide_render=bool(q>=1)
    for f in FADE: f.inputs[0].default_value=fade
    cmpr=74.5<=t<87.6; show(PK,t>6.); show(BS,cmpr); BS.location=(-F.PAIR,0,90)
    hot=47.0<=t<62.4 or cmpr; HT["new"].hide_render=not hot
    for m in("hbm","hbm2","basedie"): OBJ["hbm",m].hide_render=hot or t<6
    if cmpr:
        for l in("frame","cols","top","topduct"): show(LAY[l],False)
        T=F.water_T(t); heat_into("new",at_T(D["new_map"],T),20,90); heat_into("base",at_T(D["base_map"],T),20,90)
    elif hot: i=conv_i(t); q=int(i); q1=min(q+1,len(D["conv"])-1); heat_into("new",D["conv"][q]*(1-i+q)+D["conv"][q1]*(i-q),40,80)
    if 48.8<t<55.0:
        for l in("top","topduct","sram","core"): show(LAY[l],False)
    if 64.4<t<74.5:
        for l in("top","topduct"): show(LAY[l],False)
    # glass lid while the water is the subject
    gl=F.pulse(t,14.6,16.6,30.8,32.4)+F.sm(t,37.5,39.5); b=MATS["lid"].node_tree.nodes["Principled BSDF"]; b.inputs["Alpha"].default_value=1-.90*min(gl,1)
    wa=.30*(1-.55*min(gl,1))
    for m in("water","warm"): MATS[m].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value=.16
    w=F.pulse(t,14.8,16.8,33.,34.)+F.pulse(t,38.6,40.4,94.9,97.); w=min(w,1)
    WT.o.hide_render=bool(w<=.01 or cmpr or (48.8<t<55.0) or (64.4<t<74.5)); WL.o.hide_render=bool(w<=.01 or t<25.) 
    if w>.01: WT.step(t,on=w); WL.step(t,on=w*(1.15 if cmpr else 1.))
    d=F.pulse(t,63.2,65.,73.4,74.4); do.hide_render=bool(d<=.01)
    if d>.01: K,c,s=data_paths(o); path_dots(dput,ND,K,PHD,t,17.,c,s*d*(PHD*0+np.where(np.argsort(np.argsort(U[:,1]))<ND*(.12+.88*F.sm(t,64.5,70.5)),1.,0.)))
    h=F.pulse(t,56.6,57.8,62.,63.); ho.hide_render=bool(h<=.01)
    if h>.01: K,c=heat_paths(o); path_dots(hput,NH,K,hp,t,11.,c,h)
    db.hide_render=dn.hide_render=not cmpr
    if cmpr:
        q=F.pulse(t,75.2,76.4,87.2,87.6)
        for put,x0,bw in((dbput,-F.PAIR,np.interp(F.water_T(t),D["F"],D["base_sum"])),(dnput,F.PAIR,np.interp(F.water_T(t),D["F"],D["new_sum"]))): path_dots(put,900,cmp_paths(x0),qp,t,15.,np.tile([.10,.60,1.],(900,1)),q*np.where(qk<bw/36.,1.,0.))
    # lights ride with the package
    LGT.location=(0,0,F.lift_pkg(t)); far=1-F.sm(t,6.5,10.5)
    for l,e in zip(LR,(9.5e7,4.2e7,3.4e7)): l.data.energy=e*(far*.93+.07)*(1-fade); l.hide_render=bool(fade>=1)
    k=F.sm(t,7.,10.5)*(1+1.6*F.sm(t,36.8,39.5)*(1-F.sm(t,89.5,91.5)))*(1-.55*F.pulse(t,46.6,48.6,55.4,57.4))*(1-.35*F.pulse(t,56.5,58.,62.,63.5)); 
    if cmpr: k=1.5
    for l,e in zip(LS,(3.3e5,2.6e5,1.5e5,1.1e5)): l.data.energy=e*k
    LS[2].data.energy*=1-.96*F.pulse(t,19.0,19.7,27.3,28.6)      # its mirror image would sit on the glass
    z=2.0 if 37.5<t<89.5 else 1.
    sw=F.pulse(t,31.8,32.6,35.4,36.2)+F.pulse(t,91.,91.8,94.6,95.6); SW.location=(-75+150*F.sm(t,31.8,36.2) if t<50 else -75+150*F.sm(t,91,95.6),-10,60); SW.data.energy=1.6e5*sw; SW.hide_render=bool(sw<=0)
    e,r,u,f,lens=F.basis(t); m=X(((r[0],u[0],-f[0],e[0]),(r[1],u[1],-f[1],e[1]),(r[2],u[2],-f[2],e[2]),(0,0,0,1))); CO.matrix_world=m; cd.lens=lens; _,_,_,fs,dist=F.cam(t)
    cd.dof.use_dof=bool(fs>.5); cd.dof.focus_distance=float(dist-(8 if dist<130 else 0)); cd.lens=float(lens*10); cd.shift_x=float(F.shift(t))
    if fs>.5: cd.dof.aperture_fstop=max(float(lens/100/(2*dist*.028/fs)),.1)
if __name__=="__main__":
    out,a,b=A[0],int(A[1]),int(A[2]); st=int(A[3]) if len(A)>3 else 1; C.samples=int(A[4]) if len(A)>4 else 24; sc=float(A[5]) if len(A)>5 else 1.; os.makedirs(out,exist_ok=True); R.resolution_x,R.resolution_y=int(F.W*sc),int(F.H*sc); R.resolution_percentage=100
    for i in range(a,b,st):
        p=os.path.join(out,f"{i:05d}.png")
        if os.path.exists(p): continue
        t0=time.time(); setup(i/F.FPS); R.filepath=p+".tmp.png"; bpy.ops.render.render(write_still=True); os.replace(p+".tmp.png",p); print(i,round(time.time()-t0,2),flush=True)
