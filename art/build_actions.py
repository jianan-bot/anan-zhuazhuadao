"""Finite, repeatable articulated exports. Run Blender -b --python art/build_actions.py -- [preview|final].
No rig required: retained part meshes rotate around explicit local pivots. Never alpha-crop frames separately.
"""
import bpy, math, ast, json, sys, random
from pathlib import Path
from mathutils import Vector
from math import sin, cos, pi
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'assets/actions'; OUT.mkdir(exist_ok=True)
PREVIEW='preview' in sys.argv
# Import only primitive helper definitions, never the original top-level render.
for node in ast.parse((ROOT/'art/base_scene.py').read_text()).body:
    if isinstance(node,ast.FunctionDef) and node.name in ['mat','finish','uv','box','cyl','line','segment','lathe','ring']:
        exec(compile(ast.Module(body=[node],type_ignores=[]),'base_scene.py','exec'))
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'art/base-dock.blend'))
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene; cam=sc.camera
sc.render.engine='CYCLES'; sc.cycles.samples=12 if PREVIEW else 24; sc.cycles.use_denoising=True
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.resolution_percentage=100
cam.location=(2,-15,11);cam.rotation_euler=(Vector((0,-1.15,.6))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=15.6
bpy.data.objects['SHORE COTTAGE'].location=(-2.4,4.2,.25)
bpy.data.objects['LITTLE SAILBOAT'].location.x=2.6
for o in sc.objects:
    if o.name.startswith(('Boat wake','Fish ripple','Little water bubble')):o.hide_render=True
for name in ['TANGERINE FISH','ROSE FISH']:
    r=bpy.data.objects[name]
    for o in [r]+list(r.children_recursive):o.hide_render=True
# Ground-cover rises out of the sand in varied clusters, not a solid green wall.
random.seed(114)
leaves=[bpy.data.materials['Leaf '+str(i)] for i in range(4)]
for x,y in [(-3.5,2.4),(-2.6,2.8),(2.4,2.4),(3.1,2.5),(-3.9,3.0),(3.7,3.3)]:
    for j in range(3):
        h=.14+j*.09;dx=random.uniform(-.22,.22);dy=random.uniform(-.1,.15)
        uv('Action pass low shore bush',(x+dx,y+dy,.37+h/2),(.24,.19,h),leaves[j])
    for j in range(5):
        dx=(j-2)*.075
        line('Action pass fine grass',[(x+dx,y-.19,.28),(x+dx*.9,y-.17,.48),(x+dx*1.5,y-.13,.56+random.random()*.13)],.017,leaves[2])
girl=bpy.data.objects['ANAN • girl'];dog=bpy.data.objects['XIAOHEI • puppy']
def members(root):return [root]+list(root.children_recursive)
chars=set(members(girl)+members(dog))
# Foreground post/cap/grain on the closest edge. Kept outside the clean background.
foreground=[]
for o in sc.objects:
    if o.name.startswith(('Pier post','Post cap')) and o.location.y < -1.6:foreground.append(o)
# The rope and grain curves contain world-space vertices and are static in the base.
for o in chars|set(foreground):o.hide_render=True
sc.render.resolution_x=450 if PREVIEW else 900;sc.render.resolution_y=800 if PREVIEW else 1600
sc.render.film_transparent=False;sc.render.filepath=str(OUT/'dock-clean.png');bpy.ops.render.render(write_still=True)
base_visible=[o for o in sc.objects if not o.hide_render and o.type not in {'CAMERA','LIGHT'}]
for o in base_visible:o.hide_render=True
sc.render.film_transparent=True
for o in foreground:o.hide_render=False
sc.render.filepath=str(OUT/'dock-front.png');bpy.ops.render.render(write_still=True)
for o in foreground:o.hide_render=True
# Explicit pivots retain the model's original local coordinates and meshes.
def pivot(root,name,point,objects):
    bpy.context.view_layer.update()
    p=bpy.data.objects.new(name,None);sc.collection.objects.link(p);p.parent=root;p.location=point
    bpy.context.view_layer.update()
    for o in objects:
        world=o.matrix_world.copy();o.parent=p;o.matrix_world=world
    return p
arm=pivot(girl,'ACTION free shoulder',(.34,0,1.36*.82),[o for o in girl.children if o.name.startswith(('Puffed sleeve','Forearm','Hand')) and o.location.x>0])
ghead=pivot(girl,'ACTION neck',(0,0,1.35),[o for o in girl.children if o.name.startswith(('Round face','Fitted hair','Swept fringe','Ear','Braided','Ribbon bow','Bright eye','Eye catchlight','Small eyebrow','Blushing','Tiny nose','Gentle smile','Curved wide','Straw hat','Hat coral','Woven brim','Hat flower'))])
dhead=pivot(dog,'ACTION dog neck',(0,-.20,.76),[o for o in dog.children if o.name.startswith(('Soft square','Floppy','Brow bean','Puppy eye','Muzzle','Puppy nose','Puppy smile','Little pink'))])
tail=pivot(dog,'ACTION tail base',(0,.48,.64),[o for o in dog.children if o.name.startswith('Wagging tail')])
legs=[]
for x in [-.25,.25]:
    for y in [-.20,.42]:
        legs.append(pivot(dog,'ACTION leg', (x,y,.43),[o for o in dog.children if o.name.startswith(('Puppy leg','Toffee paw')) and abs(o.location.x-x)<.02 and abs(o.location.y-y)<.07]))
# Delicate contact pads share the root/anchor, so the paws never drift off their shadow.
shadow=mat('Soft contact pad','514633',.95)
shadow.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.19
for root,positions in [(girl,[(-.20,-.07),(.20,-.07)]),(dog,[(-.25,-.255),(.25,-.255),(-.25,.365),(.25,.365)])]:
    for x,y in positions:
        o=uv('ACTION foot contact',(x,y,.008),(.18,.21,.009),shadow);o.parent=root;o.hide_render=True
pivots=[arm,ghead,dhead,tail]+legs
initial=dog.location.copy()
def pose(who,action,i):
    for p in pivots:p.rotation_euler=(0,0,0)
    dog.location=initial
    t=i/8*2*pi;s=sin(t)
    if who=='anan':
        ghead.rotation_euler[1]=.025*s
        if action=='wave':arm.rotation_euler[1]=-.65*(.5-.5*cos(t));arm.rotation_euler[0]=-.35*(.5-.5*cos(t));ghead.rotation_euler[2]=.06*s
        elif action=='happy':arm.rotation_euler[1]=-.42*(.5-.5*cos(t));ghead.rotation_euler[0]=.09*s
        elif action=='gentle':ghead.rotation_euler[1]=.09*s
    else:
        tail.rotation_euler[1]=(.12 if action=='idle' else .55)*s
        dhead.rotation_euler[2]=.035*s
        if action=='walk':
            dog.location.y-=.16*(.5-.5*cos(t))
            for n,p in enumerate(legs):p.rotation_euler[0]=.20*sin(2*t+(0 if n in [0,3] else pi))
        if action=='feed':dhead.rotation_euler[0]=.38*(.5-.5*cos(t));tail.rotation_euler[1]=.48*sin(2*t)
manifest={'version':1,'canvas':[450,800],'camera':{'location':[2,-15,11],'target':[0,-1.15,.6],'ortho':15.6},'fps':8,'characters':{},'background':'assets/actions/dock-clean.png','foreground':'assets/actions/dock-front.png'}
sc.render.resolution_x=450;sc.render.resolution_y=800
for who,root,actions in [('anan',girl,['idle','wave','happy','gentle']),('dog',dog,['idle','wag','walk'])]:
    manifest['characters'][who]={}
    for o in members(root):o.hide_render=False
    for action in actions:
        files=[]
        for i in range(8):
            if PREVIEW and i not in [0,2,4,6]:continue
            pose(who,action,i);name=f'{who}-{action}-{i:02d}.png';sc.render.filepath=str(OUT/name);bpy.ops.render.render(write_still=True);files.append('assets/actions/'+name)
        manifest['characters'][who][action]=files
    for o in members(root):o.hide_render=True
# Result-dialog shot uses the same original model/light, a separate stable close-up camera.
initial=Vector((0,0,0));dog.location=initial
cam.location=(.5,-5,3.2);target=Vector((0,-.25,.65));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.5
sc.render.resolution_x=320;sc.render.resolution_y=320
for o in members(dog):o.hide_render=False
files=[]
for i in range(8):
    pose('dog','feed',i);name=f'dog-feed-{i:02d}.png';sc.render.filepath=str(OUT/name);bpy.ops.render.render(write_still=True);files.append('assets/actions/'+name)
manifest['characters']['dog']['feed']=files
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
print('ACTION_EXPORT_COMPLETE',OUT)
