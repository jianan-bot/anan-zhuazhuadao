# -*- coding: utf-8 -*-
"""Build the Parent Cottage 3D scene + parent NPC portrait for Paw Island.
Original procedural toy-diorama art, same palette/camera language as the Mengke valley.
Run: Blender -b --python art/build_parent_scene.py -- preview|final
"""
import bpy, ast, json, math, random, sys
from pathlib import Path
from mathutils import Vector
from math import sin, cos, pi
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/parent'; OUT.mkdir(exist_ok=True)
PREVIEW='preview' in sys.argv
for node in ast.parse((ROOT/'art/base_scene.py').read_text()).body:
    if isinstance(node,ast.FunctionDef) and node.name in ['mat','finish','uv','box','cyl','line','segment','lathe','ring']:
        exec(compile(ast.Module(body=[node],type_ignores=[]),'base_scene.py','exec'))
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'art/base-dock.blend'))
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene; cam=sc.camera
for o in list(sc.objects):
    if o.type not in {'CAMERA','LIGHT'}: bpy.data.objects.remove(o,do_unlink=True)
random.seed(41)

# colours
sky=mat('Parent lagoon turquoise','67D5D7',.3)
sea=mat('Parent lagoon deep','3DB8BE',.28)
sand=mat('Parent vanilla sand','F6D9A5',.88)
grass=mat('Parent sunny meadow','93C975',.92)
grasslight=mat('Parent lime glade','B5DC8B',.9)
cream=mat('Parent warm cream','FFF1DC',.7)
mint=mat('Parent mint stucco','A7DCCB',.8)
corarl=mat('Parent coral tile','EA8068',.7)
corallight=mat('Parent peach tile','F49D82',.7)
wood=mat('Parent honey cedar','CB9A67',.65)
wooddark=mat('Parent walnut','9C704A',.7)
teal=mat('Parent teal trim','58B7B0',.5)
gold=mat('Parent brass','F0C166',.32,.45)
pink=mat('Parent blossom pink','F2A2BA',.55)
pinklight=mat('Parent blush','FFD1DD',.55)
leaf=mat('Parent sage','79B56B',.9)
leafdark=mat('Parent jade','4E8E66',.88)
plum=mat('Parent cocoa eyes','2D2638',.18)
white=mat('Parent eye spark','FFFFFF',.2)
nose=mat('Parent peach nose','EFAA8E',.5)
blush=mat('Parent warm cheek','ED9AA6',.65)
skin=mat('Parent porcelain skin','F7C8A8',.52)
skin2=mat('Parent honey skin','E8B18D',.52)
hairbrown=mat('Parent chestnut hair','6B3D2C',.5)
hairdark=mat('Parent espresso hair','3E2A26',.5)
shirtblue=mat('Parent sky shirt','6DAEDB',.7)
shirtdad=mat('Parent teal shirt','4AA8A1',.7)
dressmom=mat('Parent coral dress','E86067',.65)
apron=mat('Parent linen apron','FFEFD0',.75)
shoe=mat('Parent berry shoes','A7465C',.6)
purple=mat('Parent lavender','BBA6E8',.65)
blue=mat('Parent sky blue','8BC8EE',.55)

# base scene
box('Parent horizon',(0,3,-.95),(200,200,.1),sky,0)
uv('Parent turquoise lagoon',(0,2,-.56),(6.4,5.7,.43),sea)
uv('Parent island',(0,.55,-.10),(4.05,5.35,.33),grass)
uv('Parent sunny meadow',(-.85,1.65,.24),(1.95,1.68,.04),grasslight)
for i in range(20):
    a=2*pi*i/20
    uv('Parent shore pebble',(3.42*cos(a),1.98+4.72*sin(a),.03),(.16,.10,.08),sand)

# path to porch
path=line('Parent garden path',[(-1.95,-3.3,.21),(-1.05,-2.15,.22),(-.55,-1.0,.23),(.20,-.15,.24),(.9,.55,.24)],.31,sand);path.scale.z=.1
for i in range(7):
    uv('Parent path pebble',(-1.75+i*.22+.15*sin(i),-2.7+i*.44,.245),(.12,.08,.035),cream)

# ---- cottage ----
hx,hy=.72,.92
# foundation
uv('Cottage round lawn',(hx,hy,.10),(1.72,1.42,.20),grasslight)
cyl('Cottage stone plinth',(hx,hy,.32),1.32,.19,cream)
# cylindrical main body with windows & door
cyl('Cottage wall',(hx,hy,1.10),1.15,1.48,mint)
# cone roof
lathe('Cottage coral roof',[(0,1.43),(.10,1.39),(.34,1.12),(.66,.72),(1.00,.25),(1.12,0)],corallight,(hx,hy,1.81),1)
# roof dots/shakes
for i in range(12):
    a=2*pi*i/12
    uv('Cottage roof pearl',(hx+1.34*cos(a),hy+1.34*sin(a),1.87),(.07,.07,.06),gold if i%2 else cream)
# roof tip
uv('Cottage finial',(hx,hy,3.02),(.13,.13,.13),gold)
cyl('Cottage finial stem',(hx,hy,2.92),.05,.16,wooddark)
# door facing camera (-y)
cy=-1.16+hy  # front radius line
box('Cottage door frame',(hx,hy-1.13,.94),(.56,.13,.98),cream,.06)
box('Cottage round-top door',(hx,hy-1.155,.92),(.46,.13,.88),wood,.055)
uv('Cottage door top',(hx,hy-1.15,1.36),(.23,.07,.16),wood)
cyl('Cottage door knob',(hx+.14,hy-1.235,.92),.045,.03,gold)
# heart on door
uv('Cottage door heart left',(hx-.075,hy-1.235,1.20),(.075,.025,.065),pinklight)
uv('Cottage door heart right',(hx+.075,hy-1.235,1.20),(.075,.025,.065),pinklight)
box('Cottage door heart point',(hx,hy-1.235,1.10),(.14,.025,.14),pinklight,.02,rot=(0,pi/4,0))
# windows either side
for sx in [-.58,.58]:
    wx=hx+sx; wy=hy-1.02+abs(sx)*.13
    cyl('Cottage round window frame',(wx,wy,1.20),.245,.12,cream,rot=(pi/2,0,0))
    cyl('Cottage round window glass',(wx,wy-.07,1.20),.175,.06,blue,rot=(pi/2,0,0))
    box('Cottage window cross v',(wx,wy-.105,1.20),(.035,.02,.32),cream,.012)
    box('Cottage window cross h',(wx,wy-.105,1.20),(.32,.02,.035),cream,.012)
    uv('Cottage window flower dot',(wx-.12,wy-.15,1.06),(.055,.03,.055),pink)
# doorstep
box('Cottage doorstep',(hx,hy-1.36,.37),(.82,.36,.16),sand,.05)
# chimney
box('Cottage chimney',(hx+.70,hy+.5,3.0),(.26,.26,.9),cream,.035)
box('Cottage chimney cap',(hx+.70,hy+.5,3.48),(.37,.37,.10),corarl,.035)
for i in range(4):
    a=i*1.3
    uv('Cottage chimney puff',(hx+.70+.05*a,hy+.5+.02*a,3.72+i*.22),(.14+i*.03,.14+i*.03,.11+i*.03),cream)
# window boxes flowers
for sx in [-.58,.58]:
    wx=hx+sx; wy=hy-1.02+abs(sx)*.13
    box('Cottage window box',(wx,wy-.14,.97),(.44,.16,.12),wooddark,.03)
    for j in range(3):
        uv('Cottage window flower',(wx-.14+j*.14,wy-.19,1.07),(.055,.04,.05),pink if j%2 else gold)

# ---- mailbox & noticeboard ----
mbx,mby=-1.85,-1.45
segment('Parent mailbox post',(mbx,mby,.12),(mbx,mby,.92),.065,wooddark)
uv('Parent mailbox body',(mbx,mby,1.05),(.28,.22,.22),pink)
cyl('Parent mailbox front',(mbx,mby-.22,1.05),.14,.05,cream,rot=(pi/2,0,0))
box('Parent mailbox slot',(mbx,mby-.245,1.09),(.17,.02,.035),wooddark,.005)
line('Parent mailbox flag',[(mbx+.24,mby,1.00),(mbx+.39,mby,1.04),(mbx+.37,mby,1.24)],.022,gold)
for i,(dx,dz,rot) in enumerate([(-.13,.02,-.25),(.08,.05,.2)]):
    box('Parent mailbox letter',(mbx+dx,mby-.26+dz*0,1.34+dz),(.22,.025,.15),cream,.01,rot=(0,rot,0))
    box('Parent mailbox letter heart',(mbx+dx,mby-.28,1.35+dz),(.08,.02,.08),pink,.01,rot=(pi/4,0,0))

# noticeboard near path
nbx,nby=-1.25,-.42
segment('Parent noticeboard post',(nbx,nby,.15),(nbx,nby,1.0),.06,wooddark)
box('Parent noticeboard frame',(nbx,nby-.04,1.08),(.78,.12,.66),wood,.045)
box('Parent noticeboard paper',(nbx,nby-.12,1.08),(.66,.06,.54),cream,.025)
for i,(dx,dz,col,rot) in enumerate([(-.18,.13,pinklight,-.08),(.13,.12,blue,.08),(-.10,-.12,sky,.1),(.18,-.10,gold,-.09)]):
    box('Parent notice note',(nbx+dx,nby-.16,1.08+dz),(.20,.025,.17),col,.01,rot=(0,rot,0))
uv('Parent noticeboard heart',(nbx,nby-.18,1.30),(.055,.02,.055),pink)

# ---- parents: toy characters ----
def person(x,y,z,s=1, top_mat=shirtblue, bottom_mat=shirtblue, mom=False):
    parts=[]
    def add(o):parts.append(o);return o
    # shoes
    for sd in [-1,1]:
        add(uv('Npc shoe',(x+sd*.16*s,y-.02*s,z+.08*s),(.14*s,.18*s,.10*s),shoe if mom else wooddark))
        add(uv('Npc leg',(x+sd*.15*s,y,z+.28*s),(.095*s,.10*s,.24*s),skin))
    if mom:
        add(lathe('Npc coral skirt',[(0,.29*s),(.30*s,.36*s),(.58*s,.25*s)],dressmom,(x,y,z+.44*s),1))
        add(uv('Npc apron bib',(x,y-.225*s,z+.72*s),(.20*s,.045*s,.26*s),apron))
        add(uv('Npc skirt apron',(x,y-.24*s,z+.53*s),(.21*s,.045*s,.20*s),apron))
    else:
        add(uv('Npc shirt',(x,y,z+.68*s),(.30*s,.23*s,.34*s),shirtdad))
        add(uv('Npc apron',(x,y-.21*s,z+.63*s),(.22*s,.045*s,.27*s),apron))
    if mom:
        add(uv('Npc blouse',(x,y,z+.86*s),(.27*s,.21*s,.19*s),cream))
        for sd in [-1,1]:
            add(uv('Npc sleeve',(x+sd*.28*s,y,z+.78*s),(.10*s,.10*s,.20*s),cream))
    else:
        for sd in [-1,1]:
            add(uv('Npc short sleeve',(x+sd*.30*s,y,z+.79*s),(.115*s,.11*s,.18*s),shirtdad))
    # arms
    add(uv('Npc wave arm upper',(x+.40*s,y-.01*s,z+.82*s),(.10*s,.095*s,.22*s),skin))
    add(uv('Npc wave arm low',(x+.49*s,y-.02*s,z+1.04*s),(.085*s,.08*s,.19*s),skin,rot=(0,.55,0)))
    add(uv('Npc other arm',(x-.42*s,y-.02*s,z+.68*s),(.085*s,.08*s,.24*s),dressmom if mom else shirtblue,rot=(0,-.25,0)))
    add(uv('Npc other hand',(x-.47*s,y-.04*s,z+.44*s),(.085*s,.085*s,.085*s),skin))
    # neck + head
    add(uv('Npc neck',(x,y,z+1.05*s),(.085*s,.08*s,.08*s),skin))
    add(uv('Npc head',(x,y-.01*s,z+1.32*s),(.375*s,.34*s,.355*s),skin))
    # ears
    for sd in [-1,1]:
        add(uv('Npc ear',(x+sd*.375*s,y-.01*s,z+1.30*s),(.075*s,.07*s,.09*s),skin))
    # hair
    if mom:
        add(uv('Npc hair cap',(x,y+.035*s,z+1.50*s),(.40*s,.355*s,.28*s),hairbrown))
        add(uv('Npc side lock L',(x-.34*s,y+.02*s,z+1.25*s),(.13*s,.16*s,.31*s),hairbrown))
        add(uv('Npc side lock R',(x+.34*s,y+.02*s,z+1.25*s),(.13*s,.16*s,.31*s),hairbrown))
        add(uv('Npc bun',(x,y+.25*s,z+1.38*s),(.21*s,.15*s,.20*s),hairbrown))
        add(uv('Npc hair flower',(x+.27*s,y-.25*s,z+1.60*s),(.075*s,.05*s,.075*s),pink))
        add(uv('Npc hair flower c',(x+.27*s,y-.29*s,z+1.60*s),(.03*s,.02*s,.03*s),gold))
    else:
        add(uv('Npc short hair cap',(x,y+.03*s,z+1.54*s),(.39*s,.35*s,.20*s),hairdark))
        add(uv('Npc fringe L',(x-.16*s,y-.26*s,z+1.50*s),(.17*s,.09*s,.12*s),hairdark))
        add(uv('Npc fringe R',(x+.06*s,y-.29*s,z+1.50*s),(.15*s,.09*s,.12*s),hairdark))
    # face
    for sd in [-1,1]:
        add(uv('Npc eye',(x+sd*.145*s,y-.322*s,z+1.33*s),(.047*s,.035*s,.062*s),plum))
        add(uv('Npc eye spark',(x+sd*.132*s,y-.352*s,z+1.35*s),(.017*s,.012*s,.018*s),white))
        add(uv('Npc cheek',(x+sd*.24*s,y-.295*s,z+1.235*s),(.072*s,.022*s,.045*s),blush))
    add(uv('Npc nose',(x,y-.355*s,z+1.265*s),(.04*s,.028*s,.036*s),nose))
    add(line('Npc smile',[(x-.085*s,y-.335*s,z+1.195*s),(x,y-.355*s,z+1.165*s),(x+.085*s,y-.335*s,z+1.195*s)],.015*s,shoe))
    # top buttons
    add(uv('Npc button a',(x,y-.245*s,z+.82*s),(.027*s,.015*s,.027*s),gold))
    return parts

mom=person(-.95,-.65,.24,1.00, mom=True)
dad=person(.02,-.42,.24,1.08, mom=False)

# ---- meadow decorations ----
for x,y,s in [(-2.60,2.15,.98),(2.62,2.25,1.02),(-2.70,.55,.84),(2.80,-.70,.86)]:
    segment('Parent tree trunk',(x,y,.42),(x+.06*s,y,.42+1.0*s),.095*s,wooddark)
    for dx,dz,r in [(-.33,.98,.40),(.31,1.0,.37),(0,1.32,.44),(.02,1.0,.41)]:
        uv('Parent fluffy tree crown',(x+dx*s,y,.40+dz*s),(r*s,.34*s,r*s),leaf if dx else grasslight)
for x,y in [(-1.95,-2.35),(1.72,-2.35),(-1.55,1.25),(2.12,.05),(-2.1,-.75)]:
    uv('Parent blossom bush',(x,y,.42),(.40,.36,.30),leafdark)
    for j in range(3):
        dx=(j-1)*.20
        uv('Parent bush blossom',(x+dx,y-.12,.62+((j%2)*.06)),(.10,.08,.09),pink if j!=1 else cream)
for i in range(22):
    fx=random.uniform(-2.8,2.85); fy=random.uniform(-2.8,2.25)
    if hx-.55<fx<hx+1.2 and .3<fy<1.6: continue
    if -.95<fx<.55 and -1.15<fy<.45: continue
    uv('Parent wildflower',(fx,fy,.245),(.07,.07,.06),pink if i%3 else (gold if i%4==0 else cream))
    cyl('Parent flower stem',(fx,fy-.10,.235),.012,.075,leafdark,12)
# tiny fence left
for j in range(5):
    fx=-2.55+j*.28
    cyl('Parent garden fence picket',(fx,-1.05,.38),.035,.45,cream,16)
    uv('Parent fence picket cap',(fx,-1.05,.62),(.055,.055,.055),cream)
box('Parent garden fence rail',(-2.0,-1.05,.48),(1.30,.05,.06),wood,.01)

# ---- clouds & skyline hearts ----
for x,y,z,s in [(-2.15,3.85,2.75,1),(1.65,4.10,2.86,1.12),(3.0,3.2,2.25,.72),(-3.0,3.2,2.35,.7)]:
    for dx,dz,r in [(-.36,0,.23),(0,.08,.33),(.36,0,.25)]:
        uv('Parent drifting cloud',(x+dx*s,y,z+dz*s),(r*1.3*s,.3*s,r*s),cream)
for x,y,z,s in [(-2.42,-2.15,.3,.22),(2.28,-1.62,.3,.2),(-2.55,1.35,.42,.23)]:
    uv('Parent heart L',(x-.14*s,y,z+.17*s),(.2*s,.1*s,.18*s),pink,rot=(0,-.34,0))
    uv('Parent heart R',(x+.14*s,y,z+.17*s),(.2*s,.1*s,.18*s),pink,rot=(0,.34,0))
    lathe('Parent heart tip',[(0,.09*s),(.14*s,.23*s),(.25*s,.12*s)],pink,(x,y,z-.24*s),1)

# camera + render
sc.render.engine='CYCLES';sc.cycles.use_denoising=True;sc.cycles.max_bounces=6
sc.view_settings.exposure=.43
for n in sc.node_tree.nodes:
    if n.bl_idname=='CompositorNodeHueSat': n.inputs['Saturation'].default_value=1.23
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
cam.data.type='ORTHO';cam.location=(0,-13,14.0)
cam.rotation_euler=(Vector((0,.30,.55))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=11.4
sc.render.resolution_percentage=100;sc.render.resolution_y=1600
sc.cycles.samples=20 if PREVIEW else 72;sc.render.resolution_x=450 if PREVIEW else 900
sc.render.film_transparent=False;sc.render.filepath=str((ROOT/'验证截图/家长小屋-预览.png') if PREVIEW else OUT/'parent-cottage.png')
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'art/parent-cottage.blend'))
if PREVIEW: print('PARENT_PREVIEW_READY');sys.exit(0)

# NPC portrait: transparent square of the two parents, same authored 3D models.
for o in list(sc.objects):
    if o.type in {'MESH','CURVE'}:
        pass
# hide scenery by moving it below ground? Easier render heroes on transparent film: hide all except npc parts
npc_names=set(id(o) for o in mom+dad)
all_mesh=[o for o in sc.objects if o.type in {'MESH','CURVE'}]
for o in all_mesh: o.hide_render = id(o) not in npc_names
# place a soft giant pastel backdrop behind? transparent for icon use
sc.render.film_transparent=True;sc.render.resolution_x=sc.render.resolution_y=420;sc.cycles.samples=52
cam.data.ortho_scale=3.05
target=Vector((-.20,0,1.22))
cam.location=(-.20,-10,2.55)
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()
sc.render.filepath=str(OUT/'parent-npc.png');bpy.ops.render.render(write_still=True)
# restore scene view for save? keep blend with background only
print('PARENT_ASSETS_READY')
