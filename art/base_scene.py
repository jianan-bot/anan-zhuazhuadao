"""Anan's Paw Island — editable 3D look-development scene, not the web game.
Run with Blender --background --python build_scene.py -- [preview|final]
"""
import bpy, math, random, sys
from pathlib import Path
from mathutils import Vector
from math import sin, cos, pi
random.seed(27)
OUT = Path(__file__).resolve().parent
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for d in list(bpy.data.materials): bpy.data.materials.remove(d)

def mat(name, hexcolor, rough=.55, metal=0):
    rgb = [int(hexcolor[i:i+2],16)/255 for i in (0,2,4)]
    rgb = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    m=bpy.data.materials.new(name); m.diffuse_color=(*rgb,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*rgb,1)
    p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal
    return m
skin=mat('Warm porcelain skin','F6C7AA',.52)
cream=mat('Ivory cotton','FFF3DB',.74)
red=mat('Coral pinafore','D95752',.65)
hair=mat('Chestnut hair','623523',.48)
hairlight=mat('Chestnut highlights','8C5031',.52)
black=mat('Glossy cocoa eyes','211A22',.16)
white=mat('Eye highlights','FFFFFF',.2)
blush=mat('Rosy cheeks','ED9A90',.7)
mouth=mat('Smile','8D4146',.6)
straw=mat('Woven honey straw','DAB774',.78)
strawlight=mat('Straw edge','ECD29B',.74)
fur=mat('Soft charcoal fur','302D37',.73)
fur2=mat('Ear charcoal','24232C',.7)
tan=mat('Toffee muzzle and paws','D4A173',.7)
teal=mat('Teal collar','259D94',.5)
gold=mat('Warm brass','E7BA59',.33,.45)
wood=[mat('Honey cedar '+str(i),c,.65) for i,c in enumerate(['BA875A','CB986A','D2A675','C49160','DAB285'])]
wooddark=mat('Cedar end grain','976A46',.7)
rope=mat('Cotton rope','D7C4A0',.85)
sand=mat('Peach sand','EACD9E',.87)
grass=mat('Meadow moss','8EBB73',.93)
leaf=[mat('Leaf '+str(i),c,.75) for i,c in enumerate(['397F60','63985C','88B467','A4C37A'])]
stone=mat('Warm river stones','ABB1A1',.9)
wall=mat('Butter plaster','F3E2B8',.85)
roof=mat('Terracotta roof','C9775B',.7)
rooflight=mat('Terracotta highlights','D98C6C',.7)
water=mat('Lagoon turquoise','53B6BC',.22)
foam=mat('Water glints','B2E6DF',.38)
pink=mat('Flower pink','F0A5B4',.6)
yellow=mat('Marigold','F6CD66',.65)

# Low-amplitude texture; silhouettes and lighting do the main visual work.
def bump(m, scale, strength, distance, stretch=None):
    n=m.node_tree.nodes; l=m.node_tree.links; p=n.get('Principled BSDF')
    tex=n.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=scale
    tex.inputs['Detail'].default_value=2
    if stretch:
        coord=n.new('ShaderNodeTexCoord'); v=n.new('ShaderNodeVectorMath'); v.operation='MULTIPLY'
        v.inputs[1].default_value=stretch; l.new(coord.outputs['Generated'],v.inputs[0]); l.new(v.outputs['Vector'],tex.inputs['Vector'])
    b=n.new('ShaderNodeBump'); b.inputs['Strength'].default_value=strength; b.inputs['Distance'].default_value=distance
    l.new(tex.outputs['Fac'],b.inputs['Height']); l.new(b.outputs['Normal'],p.inputs['Normal'])
bump(water,1.6,.22,.06,(1,4,1)); bump(straw,95,.2,.025)
for m in wood: bump(m,4,.16,.025,(.3,40,6))
bump(sand,28,.13,.025)

def finish(o,name,m):
    o.name=name
    if m:o.data.materials.append(m)
    if o.type=='MESH':
        for f in o.data.polygons:f.use_smooth=True
    return o

def uv(name,loc,scale,m,rot=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,location=loc)
    o=bpy.context.object; o.scale=scale
    if rot:o.rotation_euler=rot
    return finish(o,name,m)

def box(name,loc,size,m,bevel=.07,rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        mod=o.modifiers.new('Soft crafted edges','BEVEL'); mod.width=bevel; mod.segments=3
        mod=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    if rot:o.rotation_euler=rot
    return finish(o,name,m)

def cyl(name,loc,r,depth,m,vertices=48,rot=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth,location=loc)
    o=bpy.context.object
    mod=o.modifiers.new('Soft rim','BEVEL');mod.width=min(.035,r*.15);mod.segments=3
    mod=o.modifiers.new('Normals','WEIGHTED_NORMAL')
    if rot:o.rotation_euler=rot
    return finish(o,name,m)

def line(name,pts,r,m):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.resolution_u=24
    s=c.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
    for p,co in zip(s.bezier_points,pts):p.co=co;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
    c.bevel_depth=r;c.bevel_resolution=4
    o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o);o.data.materials.append(m)
    return o

def segment(name,a,b,r,m):
    a,b=Vector(a),Vector(b);o=cyl(name,(a+b)/2,r,(b-a).length,m)
    o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o

def lathe(name,rings,m,center=(0,0,0),elliptic=1):
    verts=[];faces=[];N=64
    for z,r in rings:
        for k in range(N):
            t=2*pi*k/N;verts.append((center[0]+r*cos(t),center[1]+r*sin(t)*elliptic,center[2]+z))
    for j in range(len(rings)-1):
        for k in range(N):a=j*N+k;b=j*N+(k+1)%N;faces.append((a,b,b+N,a+N))
    faces.extend([tuple(reversed(range(N))),tuple((len(rings)-1)*N+k for k in range(N))])
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);finish(o,name,m)
    mod=o.modifiers.new('Sculpted smooth surface','SUBSURF');mod.levels=2
    return o

def ring(name,x,y,z,rx,ry,m,thick=.012,start=0,end=2*pi):
    return line(name,[(x+rx*cos(t),y+ry*sin(t),z) for t in [start+(end-start)*i/40 for i in range(41)]],thick,m)

# Shore: curved, continuous land rather than disconnected floating tiles.
uv('Sandbank', (0,8,-.73),(18,7.5,1.25),sand)
uv('Continuous meadow',(0,8.5,-.5),(17,6.5,1.35),grass)
box('Water',(0,0,-.10),(200,200,.18),water,0)
for i in range(20):
    x=random.uniform(-10,10);y=random.uniform(-7,2)
    line('Quiet water glint',[(x,y,.016),(x+.16,y+.02,.018),(x+.38,y,.016)],.009,foam)

# Pier deck from shore out towards the camera; Z=.72 is its walking surface.
for i in range(15):
    y=-1.75+i*.32
    box('Individual dock plank %02d'%i,(0,y,.58),(3.85,.30,.26),wood[i%5],.045)
for x in [-1.55,1.55]:
    box('Dock bearer',(x,.5,.34),(.22,5.1,.22),wooddark,.035)
for x in [-1.85,1.85]:
    for y in [-1.75,.4,2.65]:
        cyl('Pier post',(x,y,.34),.16,1.8,wooddark)
        cyl('Post cap',(x,y,1.27),.19,.1,wood[2])
        ring('Post grain',x,y,1.325,.115,.115,wooddark,.007)
    for ya,yb in [(-1.75,.4),(.4,2.65)]:
        line('Sagging rope',[(x,ya,1.13),(x,(ya+yb)/2,.93),(x,yb,1.13)],.027,rope)
for i in range(15):
    for x in [-1.48,1.48]:
        cyl('Recessed nail',(x,-1.75+i*.32,.716),.021,.006,wooddark,16)

# Character coordinates face towards -Y. Group transforms keep editable parts.
def group_since(name, before, loc, angle=0):
    root=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(root)
    for o in list(bpy.context.scene.objects):
        if o not in before and o!=root:o.parent=root
    root.location=loc;root.rotation_euler[2]=angle
    return root

before=set(bpy.context.scene.objects)
# Girl: short body, shaped pinafore, large head; hat adds thickness not flat disks.
for x in [-.20,.20]:
    uv('Red Mary Jane shoe',(x,-.07,.12),(.18,.27,.12),red)
    cyl('Cream sock',(x,.02,.31),.115,.27,cream)
    uv('Knee',(x,.02,.50),(.12,.12,.20),skin)
lathe('Pinafore skirt',[(.53,.42),(.57,.47),(.68,.46),(1.0,.32),(1.12,.30)],red,elliptic=.78)
uv('Cream blouse',(0,0,1.18),(.34,.24,.35),cream)
box('Pinafore bib',(0,-.228,1.14),(.39,.06,.35),red,.06)
for x in [-.18,.18]:
    line('Shoulder strap',[(x,-.26,1.1),(x,-.22,1.48),(x,.02,1.50),(x,.22,1.18)],.043,red)
    uv('Brass bib button',(x,-.285,1.25),(.027,.013,.027),gold)
# Arms angle inward to fishing handle.
for a,b in [((-.34,0,1.36),(-.50,-.12,1.12)),((.34,0,1.36),(.48,-.22,1.12))]:
    uv('Puffed sleeve',a,(.17,.17,.20),cream)
    segment('Forearm',a,b,.095,skin);uv('Hand',b,(.105,.10,.11),skin)
uv('Neck',(0,0,1.54),(.13,.13,.16),skin)
uv('Round face',(0,-.025,2.03),(.58,.48,.59),skin)
# Hair cap mesh follows head, ends above brows in front and low behind.
verts=[];faces=[];N=64;R=18
for j in range(R+1):
    for k in range(N):
        a=2*pi*k/N; front=max(0,-sin(a)); limit=2.0-.80*front
        t=.015+(limit-.015)*j/R
        verts.append((.60*sin(t)*cos(a),.04+.51*sin(t)*sin(a),2.06+.61*cos(t)))
for j in range(R):
    for k in range(N):faces.append((j*N+k,j*N+(k+1)%N,(j+1)*N+(k+1)%N,(j+1)*N+k))
me=bpy.data.meshes.new('Hair cap');me.from_pydata(verts,[],faces);me.update()
o=bpy.data.objects.new('Fitted hair cap',me);bpy.context.collection.objects.link(o);finish(o,'Fitted hair cap',hair)
for x,z,angle in [(-.32,2.34,-.35),(-.08,2.41,-.3),(.17,2.38,.4),(.37,2.29,.5)]:
    uv('Swept fringe',(x,-.39,z),(.17,.11,.24),hair,(0,angle,0))
for side in [-1,1]:
    uv('Ear',(side*.55,-.01,2.01),(.11,.12,.17),skin)
    for j in range(5):
        uv('Braided pigtail',(side*(.52+.035*sin(j*2)),.08,1.91-j*.13),(.125,.14,.13),hair)
    uv('Ribbon bow',(side*.55,-.02,1.34),(.16,.08,.065),red)
    for x in [side*.23]:
        uv('Bright eye',(x,-.467,2.055),(.081,.043,.105),black)
        uv('Eye catchlight',(x-.019,-.506,2.093),(.024,.011,.029),white)
        line('Small eyebrow',[(x-.065,-.453,2.23),(x,-.468,2.245),(x+.06,-.453,2.23)],.016,hair)
    uv('Blushing cheek',(side*.35,-.40,1.91),(.082,.017,.044),blush)
uv('Tiny nose',(0,-.512,1.965),(.049,.048,.045),skin)
line('Gentle smile',[(-.08,-.478,1.865),(0,-.495,1.835),(.08,-.478,1.865)],.013,mouth)
lathe('Curved wide hat brim',[(2.48,.47),(2.47,.70),(2.49,.86),(2.53,.88),(2.57,.78),(2.57,.47)],straw,elliptic=.92)
lathe('Straw hat crown',[(2.54,.48),(2.58,.50),(2.83,.46),(2.92,.34),(2.94,.02)],straw,elliptic=.92)
lathe('Hat coral ribbon',[(2.57,.503),(2.60,.505),(2.67,.49)],red,elliptic=.92)
for r in [.60,.68,.76,.82]:ring('Woven brim seam',0,0,2.56,r,r*.92,strawlight,.008)
for i in range(6):
    a=2*pi*i/6;uv('Hat flower petal',(.48+.065*cos(a),-.28,2.71+.065*sin(a)),(.046,.025,.048),cream)
uv('Hat flower center',(.48,-.311,2.71),(.035,.022,.035),yellow)
girl=group_since('ANAN • girl',before,(-.62,-.58,.72),.08)
# Shorten the torso and limbs without flattening the face or hat.
for o in girl.children:
    if o.type=='MESH' and o.name.startswith(('Pinafore skirt','Straw','Curved wide','Hat coral','Fitted hair')):
        if o.name.startswith('Pinafore skirt'):
            for v in o.data.vertices:v.co.z *= .82
        else:
            for v in o.data.vertices:v.co.z -= .27
    elif o.type=='CURVE':
        for spline in o.data.splines:
            for p in spline.bezier_points:
                for attr in ['co','handle_left','handle_right']:
                    v=getattr(p,attr);v.z = v.z*.82 if v.z<1.5 else v.z-.27
    elif o.location.z < 1.5:
        o.location.z *= .82;o.scale.z *= .82
    else:
        o.location.z -= .27

# Puppy: compact four-legged body, soft square head and drooping ears.
before=set(bpy.context.scene.objects)
uv('Puppy body',(0,.10,.56),(.40,.54,.44),fur)
for x in [-.25,.25]:
    for y in [-.20,.42]:
        uv('Puppy leg',(x,y,.27),(.13,.14,.23),fur)
        uv('Toffee paw',(x,y-.055,.105),(.15,.19,.10),tan)
uv('Puppy chest',(0,-.28,.53),(.23,.09,.27),tan)
box('Soft square puppy head',(0,-.34,1.02),(.90,.72,.78),fur,.28)
for side in [-1,1]:
    uv('Floppy ear',(side*.49,-.22,.94),(.18,.19,.43),fur2,(0,side*.15,side*.10))
    uv('Brow bean',(side*.20,-.707,1.24),(.074,.025,.044),tan)
    uv('Puppy eye',(side*.20,-.717,1.11),(.066,.034,.077),black)
    uv('Puppy eye sparkle',(side*.20-.018,-.75,1.136),(.019,.009,.023),white)
    uv('Muzzle lobe',(side*.115,-.728,.89),(.17,.15,.14),tan)
uv('Puppy nose',(0,-.869,.95),(.11,.065,.075),black)
line('Puppy smile',[(-.1,-.861,.84),(0,-.886,.81),(.1,-.861,.84)],.013,mouth)
uv('Little pink tongue',(.025,-.858,.787),(.057,.026,.062),blush)
ring('Teal collar',0,-.22,.70,.36,.35,teal,.048)
cyl('Brass paw tag',(0,-.588,.65),.075,.025,gold,32,(pi/2,0,0))
line('Wagging tail',[(0,.48,.64),(.16,.76,.88),(.29,.69,1.0)],.085,fur)
dog=group_since('XIAOHEI • puppy',before,(.85,-.66,.72),-.12)
# A real rod and fishing line are separate from the character geometry.
line('Bamboo fishing rod',[(-1.1,-.8,1.65),(-1.65,-1.0,2.40),(-2.55,-1.65,3.17),(-3.24,-2.1,3.33)],.028,wooddark)
line('Fine fishing line',[(-3.24,-2.1,3.33),(-3.26,-2.2,2.3),(-3.28,-2.38,.13)],.006,cream)
uv('Fishing bobber',(-3.28,-2.38,.12),(.055,.055,.12),red)
ring('Bobber ripple',-3.28,-2.38,.025,.20,.14,foam,.009)

# Shore cottage — a real doorway, layered roof tiles, flower boxes and steps.
before=set(bpy.context.scene.objects)
box('Cottage plaster walls',(0,0,1.50),(2.7,2.3,2.3),wall,.16)
box('Stone foundation',(0,0,.42),(2.85,2.45,.30),stone,.09)
# Gable prism, front towards -Y.
verts=[(-1.35,-1.15,2.62),(1.35,-1.15,2.62),(0,-1.15,3.60),(-1.35,1.15,2.62),(1.35,1.15,2.62),(0,1.15,3.60)]
me=bpy.data.meshes.new('Gable');me.from_pydata(verts,[],[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)]);me.update()
o=bpy.data.objects.new('Plaster gables',me);bpy.context.collection.objects.link(o);finish(o,'Plaster gables',wall)
angle=math.atan2(1.02,1.55)
for side in [-1,1]:
    box('Roof thickness',(side*.77,0,3.13),(1.91,2.85,.17),roof,.08,(0,side*angle,0))
    for row in range(4):
        x=side*(.20+row*.39);z=3.64-abs(x)*1.02/1.55
        for col in range(8):
            box('Overlapping clay tile',(x,-1.26+col*.36,z),(.46,.38,.10),rooflight if (row+col)%4==0 else roof,.045,(0,side*angle,0))
segment('Roof ridge',(0,-1.48,3.67),(0,1.48,3.67),.10,rooflight)
box('Door surround',(-.30,-1.20,1.31),(1.01,.18,1.94),wood[1],.12)
box('Sea green door',(-.30,-1.31,1.29),(.80,.12,1.72),teal,.09)
for x in [-.53,-.30,-.07]:box('Door panel',(x,-1.38,1.16),(.018,.012,1.29),leaf[0],.006)
uv('Door brass knob',(.0,-1.43,1.22),(.047,.04,.047),gold)
for i in range(2):box('Doorstep',(-.3,-1.43-i*.22,.45-i*.12),(1.25,.55,.18),stone,.07)
box('Window frame',(.85,-1.22,1.78),(.67,.14,.75),cream,.055)
box('Window glass',(.85,-1.31,1.78),(.53,.035,.60),teal,.025)
box('Window mullion',(.85,-1.34,1.78),(.055,.05,.63),cream,.01)
box('Window transom',(.85,-1.34,1.78),(.57,.05,.055),cream,.01)
box('Window flower box',(.85,-1.43,1.30),(.83,.39,.26),wood[1],.05)
for i in range(6):
    x=.54+i*.12
    uv('Window foliage',(x,-1.46,1.50),(.13,.14,.16),leaf[i%4])
    uv('Window blossoms',(x,-1.50,1.64+random.uniform(-.03,.04)),(.065,.06,.06),pink if i%2 else yellow)
cyl('Round attic window',(0,-1.18,2.94),.22,.09,wooddark,48,(pi/2,0,0))
cyl('Attic glass',(0,-1.24,2.94),.16,.04,teal,48,(pi/2,0,0))
box('Chimney',(.75,.65,3.52),(.37,.41,.92),wall,.055)
box('Chimney lip',(.75,.65,4.00),(.48,.52,.16),roof,.055)
cottage=group_since('SHORE COTTAGE',before,(-3.75,3.95,.25),-.07)
cottage.scale=(.72,.72,.72)

# Soft trees with designed crown masses and visible branching.
def tree(x,y,h):
    segment('Tree trunk',(x,y,.55),(x+.05,y,h*.70),.17,wooddark)
    segment('Tree branch',(x,y,h*.48),(x-.48,y+.04,h*.78),.08,wooddark)
    for dx,dy,dz,s in [(-.43,.0,.02,.76),(.46,.08,.08,.72),(0,.0,.65,.83),(0,.42,.23,.74),(0,-.30,.18,.76)]:
        uv('Soft foliage crown',(x+dx,y+dy,h+dz),(s,s*.86,s*.90),leaf[random.randrange(1,4)])
for x,y,h in [(3.8,5.4,2.45),(5.8,5.0,2.9),(-6.5,5.4,2.7),(1.8,7.1,2.9)]:tree(x,y,h)
for x,y in [(-5.7,3.1),(-2.6,3.1),(2.8,3.5),(4.5,3.0),(6.2,3.0)]:
    for j in range(4):
        dx=random.uniform(-.48,.48);dy=random.uniform(-.2,.25)
        uv('Shore shrub',(x+dx,y+dy,.65),(.38,.30,.40),leaf[random.randrange(4)])
    for j in range(5):
        dx=random.uniform(-.4,.4);dy=random.uniform(-.35,.15);z=random.uniform(.58,.9)
        segment('Flower stem',(x+dx,y+dy,.45),(x+dx,y+dy,z),.013,leaf[0])
        for k in range(5):
            a=k*2*pi/5;uv('Flower petal',(x+dx+.055*cos(a),y+dy+.055*sin(a),z),(.046,.046,.022),pink if j%2 else cream)
        uv('Pollen',(x+dx,y+dy,z+.01),(.025,.025,.02),yellow)
for x,y,s in [(-5,1.5,.45),(-3.9,1.75,.32),(3.4,1.65,.40),(4,2,.26),(6,2.0,.5)]:
    uv('Beach pebble',(x,y,.18),(s,s*.7,s*.48),stone)
# Short boundary fence, not a wall across the landscape.
for i in range(6):
    x=1.8+i*.49
    box('Fence upright',(x,4,.94),(.13,.13,.92),cream,.04)
for z in [.80,1.16]:box('Fence rail',(3.02,4.03,z),(2.65,.12,.11),cream,.03)

# Small fishing bucket.
lathe('Teal fishing pail',[(.74,.19),(.78,.23),(1.12,.27),(1.15,.27),(1.15,.23),(1.08,.23),(.79,.19)],teal,(1.35,.48,0))
line('Bucket handle',[(1.09,.48,1.08),(1.12,.48,1.43),(1.36,.48,1.51),(1.60,.48,1.38),(1.61,.48,1.08)],.018,rope)

# Toy sailboat on the right: shaped hull, inset deck and gently bowed sail.
before=set(bpy.context.scene.objects)
uv('Painted hull',(0,0,.10),(.48,.94,.25),cream)
uv('Blue inner deck',(0,0,.25),(.37,.76,.08),teal)
segment('Boat mast',(0,0,.27),(0,0,2.10),.028,wooddark)
segment('Sail boom',(-.03,0,.72),(.0,.72,.72),.022,wooddark)
me=bpy.data.meshes.new('Canvas sail');me.from_pydata([(0,.03,2.02),(.12,.82,.77),(.0,.03,.77),(.16,.28,1.25)],[],[(0,1,3),(1,2,3),(2,0,3)]);me.update()
o=bpy.data.objects.new('Cream triangular sail',me);bpy.context.collection.objects.link(o);finish(o,'Cream triangular sail',cream)
mod=o.modifiers.new('Canvas thickness','SOLIDIFY');mod.thickness=.018
line('Sail hem',[(0,.03,2.02),(.12,.82,.77),(0,.03,.77),(0,.03,2.02)],.012,rope)
group_since('LITTLE SAILBOAT',before,(4.3,.0,0),-.7)
ring('Boat wake',4.3,0,.025,.90,1.12,foam,.013,start=.3,end=4.8)

# Fish are positioned on the water plane, not screen-space stickers.
def fish(name,loc,color,angle,scale=1):
    before=set(bpy.context.scene.objects);m=mat(name+' scales',color,.42)
    uv('Fish round body',(0,0,.20),(.43,.25,.32),m)
    uv('Fish pale belly',(.03,-.035,.08),(.32,.20,.14),cream)
    for side in [-1,1]:
        uv('Fish tail lobe',(-.49,side*.10,.13),(.19,.13,.075),m,(0,side*.3,side*.45))
    uv('Fish dorsal fin',(-.08,.02,.34),(.17,.055,.12),m)
    uv('Fish side fin',(-.05,-.20,.13),(.12,.055,.10),m,(.3,.2,.4))
    uv('Fish eye',(.22,-.188,.24),(.065,.035,.068),black)
    uv('Fish sparkle',(.237,-.218,.263),(.017,.012,.020),white)
    uv('Fish lips',(.415,-.025,.15),(.050,.073,.055),m)
    root=group_since(name,before,loc,angle);root.scale=(scale,scale,scale)
    ring('Fish ripple',loc[0],loc[1],.025,.66*scale,.36*scale,foam,.012,start=.3,end=5.8)
fish('TANGERINE FISH',(-1.2,-3.65,.0),'F4A551',-.16,1.03)
fish('ROSE FISH',(1.45,-3.12,.0),'E989A7',.24,.84)

# Second art pass: preserve editable geometry, strengthen color and expression.
def recolor(m, value):
    rgb=[int(value[i:i+2],16)/255 for i in (0,2,4)]
    rgb=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    m.diffuse_color=(*rgb,1)
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*rgb,1)
for m,c in [(water,'36BCC7'),(grass,'88BE59'),(red,'E64D4F'),(sand,'F1D5A5'),(roof,'D47754'),(rooflight,'E89B6E'),(pink,'F47DA5'),(teal,'17AB9B')]:recolor(m,c)
for m,c in zip(leaf,['38865A','63A454','8BC363','AED777']):recolor(m,c)
# Slightly larger pupils and clearer smile; retain the small-child face.
for o in girl.children:
    if o.name.startswith('Bright eye'):o.scale *= 1.08
    if o.name.startswith('Blushing cheek'):o.scale *= 1.18
    if o.name=='Gentle smile':
        pts=[(-.11,-.480,1.60),(0,-.505,1.55),(.11,-.480,1.60)]
        for p,co in zip(o.data.splines[0].bezier_points,pts):p.co=co
# Turn the puppy gently towards Anan rather than straight at the camera.
dog.rotation_euler[2]=-.25
for o in dog.children:
    if o.name.startswith('Puppy eye'):o.scale *= 1.07
    if o.name=='Little pink tongue':o.scale.z *= 1.2
# Crown surfaces with subtle asymmetry, rather than identical smooth balls.
for o in list(bpy.context.scene.objects):
    if o.name.startswith('Soft foliage crown'):
        tex=bpy.data.textures.new(o.name+' organic volume',type='CLOUDS');tex.noise_scale=.38;tex.noise_depth=1
        sub=o.modifiers.new('Fine crown topology','SUBSURF');sub.levels=1
        mod=o.modifiers.new('Soft irregular foliage','DISPLACE');mod.texture=tex;mod.strength=.10;mod.mid_level=.5
# Ripples vary in radius and arc; avoid uniform rings everywhere.
for x,y in [(-1.85,-1.75),(1.85,-1.75),(-3.28,-2.38)]:
    for j in range(2):ring('Expanding water arc',x,y,.022,.30+j*.17,.17+j*.10,foam,.008,start=.3+j*.9,end=4.5+j*.5)
for x,y in [(-1.2,-3.65),(1.45,-3.12)]:
    for j in range(3):
        uv('Little water bubble',(x-.65-j*.15,y+.09*j,.035),(.037-j*.007,.037-j*.007,.022),foam)
# Add a striped seat and pennant to the little sailboat.
boat=bpy.data.objects.get('LITTLE SAILBOAT')
o=box('Boat cross bench',(0,.18,.34),(.72,.17,.07),wood[2],.025);o.parent=boat
me=bpy.data.meshes.new('Pennant mesh');me.from_pydata([(0,0,2.08),(0,0,2.32),(0,.40,2.19)],[],[(0,1,2)]);me.update()
o=bpy.data.objects.new('Coral mast pennant',me);bpy.context.collection.objects.link(o);finish(o,o.name,red);o.parent=boat
mod=o.modifiers.new('Pennant cloth thickness','SOLIDIFY');mod.thickness=.012
# A few seashells at the shoreline, not a carpet of decoration.
shellmat=mat('Shell peach','F2AC94',.65)
for x,y,s in [(-2.8,1.45,.13),(2.7,1.7,.12),(3.05,1.9,.09)]:
    uv('Beach shell',(x,y,.16),(s,s*.7,s*.38),shellmat)
    for a in [-.6,0,.6]:
        line('Shell ridge',[(x,y+.06,.17),(x+sin(a)*s*.7,y-.02,.20),(x+sin(a)*s,y-.07,.17)],.008,cream)

# Lighting: broad warm key with blue sky fill; no baked interface or text.
world=bpy.data.worlds.new('Pastel daylight') if not bpy.data.worlds else bpy.data.worlds[0]
bpy.context.scene.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.58,.73,.82,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.32

def area(name,loc,power,size,color,target):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color
    o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
area('Warm softbox sun',(-5,-4,10),1500,6,(1,.87,.71),(0,0,0))
area('Cool sky fill',(5,0,7),850,7,(.75,.88,1),(0,0,1))
area('Back garden glow',(0,7,9),1100,5,(1,.94,.78),(0,1,1))
sc=bpy.context.scene
bpy.ops.object.camera_add(location=(3.8,-14,9.7))
cam=bpy.context.object;cam.name='CAMERA • dock art direction'
cam.rotation_euler=(Vector((0,1.15,1.20))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=14.3;cam.data.lens=50;sc.camera=cam
sc.render.engine='CYCLES';sc.cycles.samples=48;sc.cycles.use_denoising=True
sc.cycles.max_bounces=6
sc.render.resolution_x=1600;sc.render.resolution_y=900;sc.render.resolution_percentage=60
sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=.35
# A restrained saturation lift counters AgX's pastel compression.
sc.use_nodes=True
nodes=sc.node_tree.nodes;nodes.clear()
rl=nodes.new('CompositorNodeRLayers');sat=nodes.new('CompositorNodeHueSat');out=nodes.new('CompositorNodeComposite')
sat.inputs['Saturation'].default_value=1.12
sc.node_tree.links.new(rl.outputs['Image'],sat.inputs['Image']);sc.node_tree.links.new(sat.outputs['Image'],out.inputs['Image'])
sc.render.film_transparent=False
sc.render.filepath=str(OUT/'dock-preview.png')
if '--' in sys.argv and 'final' in sys.argv[sys.argv.index('--')+1:]:
    sc.render.resolution_percentage=100;sc.cycles.samples=96;sc.render.filepath=str(OUT/'安安的爪爪岛-码头美术样稿.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'安安的爪爪岛-码头场景.blend'))
bpy.ops.render.render(write_still=True)
print('RENDER_COMPLETE',sc.render.filepath)
