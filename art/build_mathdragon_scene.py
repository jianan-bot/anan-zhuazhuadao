# -*- coding: utf-8 -*-
"""Build the Mengke Wonderland 3D scene + six transparent Mengke growth hero images.
All geometry is procedural/new; no original SVG/asset is copied. The character is
the heart-pink companion already established on Paw Island (not a licensed figure).
Run: Blender -b --python 爪爪岛-全场景三维版/art/build_mathdragon_scene.py -- preview|final
"""
import bpy, ast, json, math, random, sys
from pathlib import Path
from mathutils import Vector
from math import sin, cos, pi
from bpy_extras.object_utils import world_to_camera_view

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/mengke'; OUT.mkdir(exist_ok=True)
PREVIEW='preview' in sys.argv
for node in ast.parse((ROOT/'art/base_scene.py').read_text()).body:
    if isinstance(node,ast.FunctionDef) and node.name in ['mat','finish','uv','box','cyl','line','segment','lathe','ring']:
        exec(compile(ast.Module(body=[node],type_ignores=[]),'base_scene.py','exec'))

bpy.ops.wm.open_mainfile(filepath=str(ROOT/'art/base-dock.blend'))
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene; cam=sc.camera
for o in list(sc.objects):
    if o.type not in {'CAMERA','LIGHT'}: bpy.data.objects.remove(o,do_unlink=True)
random.seed(89)

pink=mat('Mengke opal blush','F59BB6',.43)
pinkdeep=mat('Mengke rose glaze','DC6C93',.48)
pinklight=mat('Mengke pearl blush','FFD4E1',.45)
cream=mat('Mengke ivory cream','FFF2E4',.72)
plum=mat('Mengke cocoa-berry eyes','30273A',.17)
white=mat('Mengke eye sparks','FFFFFF',.18)
coral=mat('Mengke coral nose','F26752',.42)
blush=mat('Mengke warm cheeks','E78BA5',.7)
gold=mat('Mengke warm sun brass','F0C269',.31,.48)
leaf=mat('Mengke grove sage','84B969',.93)
leafdark=mat('Mengke grove jade','4F9063',.88)
leaflight=mat('Mengke grove spring','B5D986',.88)
wood=mat('Mengke honey cedar','C99565',.67)
wooddark=mat('Mengke caramel cedar','956C49',.7)
sand=mat('Mengke vanilla path','F3D6A2',.89)
teal=mat('Mengke pool glint','71D7D0',.27)
tealdeep=mat('Mengke still water','36B6B4',.27)
foam=mat('Mengke milk foam','D5FFF4',.39)
cloud=mat('Mengke cotton clouds','FFF9EB',.85)
violet=mat('Mengke lavender','B7A8EB',.67)

# ---- wide lagoon with a single bright meadow island ----
box('Valley horizon',(0,3,-.83),(200,200,.1),teal,0)
uv('Mengke lagoon',(0,2,-.46),(6.4,5.7,.43),tealdeep)
uv('Mengke island',(0,.60,-.06),(3.70,4.95,.31),leaf)
uv('Meadow sunny patch',(-1.45,1.95,.235),(1.65,1.16,.035),leaflight)
for i in range(17):
    a=2*pi*i/17
    uv('Shore pebble',(3.08*cos(a),1.92+4.30*sin(a),.035),(.15,.105,.08),sand)
path=line('Valley stepping path',[(-1.75,-3.0,.225),(-1.10,-2.1,.228),(-1.70,-1.10,.23),(-.74,.1,.235),(-.56,1.86,.238)],.27,sand);path.scale.z=.11
for i in range(9):
    x=-1.45+.25*math.sin(i*.8); y=-2.80+i*.46
    uv('Path stepping stone',(x,y,.24),(.18,.095,.045),cream)

# ---- coze round story pavilion behind Mengke ----
cx,cy=.86,1.08
uv('Pavilion meadow mound',(cx,cy,.13),(1.42,1.20,.17),leaflight)
cyl('Pavilion stone floor',(cx,cy,.315),1.02,.13,sand)
cyl('Pavilion wood floor',(cx,cy,.405),.88,.09,wood)
for i in range(10):
    a=2*pi*i/10
    cyl('Pavilion slender post',(cx+1.02*cos(a),cy+1.02*sin(a),.84),.055,.78,cream if i%2 else wood)
lathe('Pavilion scalloped roof',[(0,.95),(.11,1.25),(.32,1.33),(.65,.80),(.86,.06)],pink,(cx,cy,1.19),1)
for i in range(10):
    a=2*pi*i/10
    uv('Pavilion roof pearl',(cx+1.27*cos(a),cy+1.27*sin(a),1.34),(.10,.10,.10),gold if i%2 else cream)
ring('Pavilion warm rim',cx,cy,1.20,.98,.98,gold,.035)
uv('Pavilion finial',(cx,cy,2.10),(.14,.14,.14),gold)
# Storybook and a cup on the pavilion table.
box('Pavilion storybook left',(cx-.20,cy-.1,.475),(.42,.45,.045),cream,.036,(0,.13,-.14))
box('Pavilion storybook right',(cx+.21,cy-.1,.475),(.42,.45,.045),cream,.036,(0,-.13,.14))
box('Pavilion storybook rose jacket',(cx,cy-.07,.448),(.89,.49,.028),pinkdeep,.035)
for i in range(3):
    box('Pavilion storybook line',(cx-.23+i*.23,cy-.21+i*.025,.503),(.23,.018,.006),pinkdeep if i==1 else violet,.001)
cyl('Pavilion story cup',(cx+.55,cy+.02,.545),.085,.19,cream)
ring('Pavilion cup handle',cx+.63,cy+.02,.56,.08,.08,pink,.02,0,4.6)

# ---- blossom shrubs and individual flowers ----
for x,y,s in [(-1.93,-1.15,.92),(-1.20,.85,.75),(-2.00,1.94,.82),(2.17,-.37,.75)]:
    uv('Blossom bush',(x,y,.33),(.60*s,.48*s,.32*s),leafdark)
    for dx in [-.24,0,.23]:
        uv('Bush soft blossom',(x+dx*s,y-.04*s,.42*s),(.23*s,.21*s,.20*s),pink if dx else cream)
for i in range(15):
    x=random.uniform(-2.45,2.45); y=random.uniform(-2.75,2.25)
    if x>.55 and y>.6: continue
    uv('Meadow blossom',(x,y,.265),(.075,.075,.065),pink if i%3 else cream)
    cyl('Blossom stem',(x,y-.11,.24),.012,.065,leafdark,12)

# ---- rose circular mat: all stage heroes are framed above this, keeping eye line stable ----
uv('Mengke vanilla carpet rim',(-.85,-.52,.245),(1.55,.94,.075),pinklight)
uv('Mengke rose carpet',(-.85,-.52,.255),(1.40,.84,.08),pinkdeep)
for i in range(8):
    a=i*2*pi/8
    uv('Mengke carpet petal',(-.85+.86*cos(a),-.52+.51*sin(a),.305),(.24,.16,.025),pink)
uv('Mengke center cushion',(-.85,-.52,.315),(.91,.55,.115),cream)

# ---- storybook trees and sculpted heart gems along the skyline ----
def storytree(x,y,z=.48,s=1):
    segment('Honey story tree trunk',(x,y,z),(x+.08*s,y+.02*s,z+1.0*s),.095*s,wooddark)
    for dx,dy,dz,sx,sz in [(-.34,.05,.97,.41,.43),(.34,.03,1.01,.38,.39),(0,.09,1.32,.45,.45),(0,-.08,.98,.43,.45)]:
        uv('Pillow green crown',(x+(dx+.08)*s,y+dy*s,z+dz*s),(sx*s,.35*s,sz*s),leaf if dx else leaflight)
    for dx in [-.24,.2]:
        for j in range(3):
            uv('Peach pink blossom',(x+dx*s+j*.075*s,y-.26*s,z+1.08*s+j*.09*s),(.06*s,.05*s,.06*s),pink)
for x,y,s in [(-2.55,2.46,1.05),(2.64,2.57,1.00),(-2.65,.55,.87),(2.78,-1.08,.8)]:
    storytree(x,y,.48,s)

# ---- foreground lily pond (outside the hero and button areas) ----
uv('Mengke lily pond',(1.62,-1.42,.235),(1.13,.84,.065),teal)
for x,y,r in [(1.31,-1.18,.15),(1.98,-1.62,.13),(1.75,-.97,.085)]:
    uv('Mengke lily leaf',(x,y,.302),(r,r*.72,.028),leafdark)
    uv('Mengke water lily',(x+.018,y,.332),(.061,.060,.054),pinklight)
    uv('Lily golden center',(x+.02,y,.354),(.036,.036,.027),gold)
for x,y in [(1.45,-1.50),(1.89,-1.30),(1.14,-1.71)]:
    uv('Mengke pond glint',(x,y,.309),(.19,.022,.013),foam)

def heart(x,y,z,s,m):
    uv('Heart lobe left',(x-.22*s,y,z+s*.22*s),(.31*s,.127*s,.28*s),m,rot=(0,-.34,0))
    uv('Heart lobe right',(x+.22*s,y,z+s*.22*s),(.31*s,.127*s,.28*s),m,rot=(0,.34,0))
    lathe('Heart petal point',[(0,.14*s),(.21*s,.36*s),(.39*s,.19*s)],m,(x,y,z-.38*s),1)
for x,y,z,s in [(-2.43,-1.91,.23,.21),(-.47,2.42,.34,.23),(2.68,2.04,.38,.25),(2.55,.67,.27,.20),(.03,-2.73,.17,.18)]:
    heart(x,y,z,s,pink)

for x,y in [(.89,1.06),(1.87,.90)]:
    segment('Pavilion lantern cord',(x,y,2.10),(x,y,1.80),.012,wooddark)
    uv('Pavilion honey lantern',(x,y,1.67),(.117,.117,.155),cream)
    uv('Pavilion lantern cap',(x,y,1.81),(.09,.09,.034),gold)
    uv('Pavilion lantern tassel',(x,y,1.49),(.032,.032,.067),pinkdeep)
for x,y,z,s in [(-2.45,3.8,2.55,1),(1.75,4.1,2.73,1.12),(-.4,4.4,2.56,.79),(2.83,3.5,2.20,.73),(-2.95,3.1,1.93,.66)]:
    for dx,dz,r in [(-.40,0,.24),(0,.09,.35),(.4,0,.27)]:
        uv('Mengke drifting cloud',(x+dx*s,y,z+dz*s),(r*1.35*s,.32*s,r*s),cloud)

# Scene camera: framing keeps the mat low-centre-left; UI top/bottom overlays occupy free water.
sc.render.engine='CYCLES';sc.cycles.use_denoising=True;sc.cycles.max_bounces=6
sc.view_settings.exposure=.43
for n in sc.node_tree.nodes:
    if n.bl_idname=='CompositorNodeHueSat': n.inputs['Saturation'].default_value=1.24
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
cam.data.type='ORTHO';cam.location=(0,-13,14.0)
cam.rotation_euler=(Vector((0,0.30,.55))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=11.4
sc.render.resolution_percentage=100;sc.render.resolution_y=1600

# Landscape must have no hero baked in; hero will always be a real separate layer.
sc.cycles.samples=20 if PREVIEW else 72;sc.render.resolution_x=450 if PREVIEW else 900
sc.render.film_transparent=False;sc.render.filepath=str((ROOT/'验证截图/萌可乐园-预览.png') if PREVIEW else OUT/'mengke-valley.png')
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'art/mengke-valley.blend'))
if PREVIEW: print('MENGKE_VALLEY_PREVIEW_READY');sys.exit(0)

# Add six hero stages to the same saved landscape for geometry measurements; never bake them.
valley_objs=list(sc.objects)
def hero(kind,s=1):
    x,y,z=-.85,-.62,.43
    m=pinklight if kind==5 else (pinkdeep if kind==4 else pink)
    parts=[]
    def add(o):o.name='Hero '+o.name;parts.append(o);return o
    add(uv('Hero body',(x,y,z+.47*s),(.38*s,.27*s,.43*s),m))
    add(uv('Hero soft belly',(x-.006,y-.228*s,z+.45*s),(.235*s,.043*s,.29*s),pinklight))
    add(uv('Hero sweet head',(x,y-.018*s,z+1.02*s),(.49*s,.38*s,.43*s),m))
    for sd in [-1,1]:
        add(uv('Hero round ear',(x+sd*.35*s,y+.025*s,z+1.27*s),(.265*s,.19*s,.275*s),m))
        add(uv('Hero warm cheek',(x+sd*.30*s,y-.324*s,z+.91*s),(.112*s,.022*s,.068*s),blush))
        add(uv('Hero cocoa eye',(x+sd*.185*s,y-.346*s,z+1.045*s),(.061*s,.037*s,.080*s),plum))
        add(uv('Hero eye diamond',(x+sd*.168*s,y-.376*s,z+1.068*s),(.023*s,.014*s,.025*s),white))
        add(uv('Hero rosy hand',(x+sd*.34*s,y-.02*s,z+.51*s),(.115*s,.115*s,.135*s),m))
        add(uv('Hero blush foot',(x+sd*.225*s,y-.115*s,z+.105*s),(.16*s,.16*s,.105*s),m))
    add(uv('Hero coral nose',(x,y-.381*s,z+.955*s),(.064*s,.035*s,.050*s),coral))
    add(line('Hero small smile',[(x-.092*s,y-.36*s,z+.858*s),(x,y-.382*s,z+.818*s),(x+.092*s,y-.36*s,z+.858*s)],.015*s,pinkdeep))
    if kind>=1:add(uv('Hero golden hair clip',(x-.30*s,y-.17*s,z+1.322*s),(.105*s,.055*s,.105*s),gold))
    if kind>=2:
        for sd in [-1,1]:
            wing=lathe('Hero wing',[(0,.035*s),(.16*s,.095*s),(.32*s,.02*s),(.22*s,.15*s)],pinklight,(x+sd*.45*s,y+.12*s,z+.78*s),1)
            wing.rotation_euler=(0,0,sd*.38);add(wing)
            add(uv('Hero wing jewel',(x+sd*.56*s,y+.07*s,z+.87*s),(.061*s,.056*s,.061*s),gold))
    if kind>=3:
        add(lathe('Hero little sash',[(0,.345*s),(.07*s,.375*s),(.19*s,.31*s)],pinkdeep,(x,y-.025*s,z+.595*s),1))
        add(ring('Hero star medal',x,y-.398*s,z+.695*s,.055*s,.055*s,gold,.022*s))
        add(uv('Hero medal stone',(x,y-.407*s,z+.695*s),(.032*s,.02*s,.034*s),white))
    if kind>=4:
        for i in range(5):
            a=2*pi*i/5+pi/2
            add(uv('Hero flower crown',(x+.31*s*cos(a),y-.05*s,z+1.29*s+.065*s*sin(a)),(.052*s,.048*s,.054*s),cream if i%2 else gold))
        for sd in [-1,1]:
            add(uv('Hero star ribbon',(x+sd*.42*s,y+.24*s,z+1.03*s),(.115*s,.07*s,.17*s),pinklight,rot=(0,sd*.25,sd*.28)))
    if kind>=5:
        add(lathe('Hero queen cape',[(0,.28*s),(.24*s,.38*s),(.62*s,.44*s),(.72*s,.21*s)],violet,(x,y+.12*s,z+.79*s),1))
        for sd in [-1,1]:
            add(uv('Hero golden heart',(x+sd*.30*s,y-.23*s,z+1.46*s),(.065*s,.033*s,.068*s),gold))
        add(uv('Hero halo',(x,y+.14*s,z+1.46*s),(.32*s,.15*s,.035*s),cream))
    return parts

stages=[('爱心萌可',0,1.30),('金夹萌可',1,1.48),('羽翼可心',2,1.65),('甜星可心',3,1.83),('花冠可心',4,2.00),('公主可心',5,2.16)]
manifest={'version':1,'canvas':[900,1600],'background':'assets/mengke/mengke-valley.png','stages':[],'note':'Scene and badge share the authored 3D Mengke model. Runtime chooses the matching stage; no SVG or emoji stand-in.'}
for o in valley_objs:
    if o.type not in {'CAMERA','LIGHT'}:o.hide_render=True
for i,(name,kind,s) in enumerate(stages):
    parts=hero(kind,s);bpy.context.view_layer.update()
    # Portrait full-canvas transparent film on the same camera as the scenery.
    sc.render.resolution_x=900;sc.render.resolution_y=1600;sc.render.film_transparent=True
    sc.cycles.samples=40
    cam.data.ortho_scale=11.4;cam.location=(0,-13,14.0)
    cam.rotation_euler=(Vector((0,.30,.55))-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()
    sc.render.filepath=str(OUT/f'mengke-scene-{i}.png');bpy.ops.render.render(write_still=True)
    xs=[];ys=[]
    for o in parts:
        if o.type=='MESH':
            for v in o.data.vertices:
                c=world_to_camera_view(sc,cam,o.matrix_world@v.co);xs.append(c.x);ys.append(1-c.y)
        elif o.type=='CURVE':
            for sp in o.data.splines:
                for p in sp.bezier_points:
                    c=world_to_camera_view(sc,cam,o.matrix_world@p.co);xs.append(c.x);ys.append(1-c.y)
    box={'left':max(0,min(xs)),'top':max(0,min(ys)),'right':min(1,max(xs)),'bottom':min(1,max(ys))}
    # Square headshot used in progress and evolution dialogs.
    sc.render.resolution_x=sc.render.resolution_y=700;sc.render.film_transparent=True;sc.cycles.samples=44
    cam.data.ortho_scale=4.35;cam.location=(0,-12,6.25)
    cam.rotation_euler=(Vector((0,0,1.03))-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()
    sc.render.filepath=str(OUT/f'mengke-stage-{i}.png');bpy.ops.render.render(write_still=True)
    manifest['stages'].append({'n':i,'name':name,'need':[0,1,3,6,10,15][i],
      'image':f'assets/mengke/mengke-scene-{i}.png','badge':f'assets/mengke/mengke-stage-{i}.png',
      'sceneBox':{'left':round(box['left'],5),'top':round(box['top'],5),'width':round(box['right']-box['left'],5),'height':round(box['bottom']-box['top'],5)}})
    for o in parts:bpy.data.objects.remove(o,do_unlink=True)
# Transparent heart pin for the map; uses the same 3D palette.
for o in list(sc.objects):
    if o.type in {'MESH','CURVE'}:bpy.data.objects.remove(o,do_unlink=True)
heart(0,0,0,.72,pink)
sc.render.film_transparent=True;sc.render.resolution_x=sc.render.resolution_y=360;sc.cycles.samples=36
cam.data.ortho_scale=2.9;cam.location=(0,-10,3.3)
cam.rotation_euler=(Vector((0,0,.45))-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()
sc.render.filepath=str(OUT/'map-heart.png');bpy.ops.render.render(write_still=True)
(OUT/'manifest.js').write_text('window.PAW_MENGKE = '+json.dumps(manifest,ensure_ascii=False,separators=(',',':'))+';\n')
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
print('MENGKE_ASSETS_READY', [(s['n'],s['name'],s['sceneBox']) for s in manifest['stages']])
