"""Isolated look-dev export: raised poses and prop separation from the saved base.
Never changes the approved action/gait frames or the web runtime.
"""
import bpy, ast, json, sys
from pathlib import Path
from mathutils import Vector, Matrix
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'assets/catch'; OUT.mkdir(exist_ok=True)
PREVIEW='preview' in sys.argv
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'art/base-dock.blend'))
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;cam=sc.camera;girl=bpy.data.objects['ANAN • girl'];dog=bpy.data.objects['XIAOHEI • puppy']
sc.render.engine='CYCLES';sc.cycles.samples=64;sc.cycles.use_denoising=True
sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
cam.location=(2,-15,11);cam.rotation_euler=(Vector((0,-1.15,.6))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=15.6
bpy.data.objects['SHORE COTTAGE'].location=(-2.4,4.2,.25);bpy.data.objects['LITTLE SAILBOAT'].location.x=2.6
for o in sc.objects:
    if o.name.startswith(('Boat wake','Fish ripple','Little water bubble')):o.hide_render=True
def mem(root):return [root]+list(root.children_recursive)
anan,small=set(mem(girl)),set(mem(dog));fish={}
for key,name in [('orange','TANGERINE FISH'),('pink','ROSE FISH')]:
    r=bpy.data.objects[name];nodes=set(mem(r));fish[key]=nodes
    for o in nodes:o.hide_render=True
baseline_hidden = {o:o.hide_render for o in sc.objects}
def render(name,res,alpha,only=None):
    sc.render.resolution_x,sc.render.resolution_y=res
    sc.render.film_transparent=alpha and only is not None
    for o in sc.objects:
        o.hide_render = baseline_hidden[o]
        if only is not None and o.type in {'MESH','CURVE','FONT','SURFACE','META','VOLUME'}:
            o.hide_render = o not in only
    sc.render.resolution_percentage=100;sc.render.filepath=str(OUT/name);bpy.ops.render.render(write_still=True)
rod=bpy.data.objects['Bamboo fishing rod'];old_line=bpy.data.objects['Fine fishing line'];old_bobber=bpy.data.objects['Fishing bobber']
props={rod,old_line,old_bobber}|{o for o in sc.objects if o.name.startswith('Bobber ripple')}
# Complete static set: no person, no pole or line baked into it.
baseline_hidden.update({o:True for o in anan|small|props})
render('dock-no-pole.png',(900,1600),False)
# Static pole/line as a movable transparent layer on that background.
render('rod-layer.png',(900,1600),True,props)
# Animated poses use the real rod, hand, line and head without a duplicate pole.
baseline_hidden.update({o:False for o in anan|small|{rod}})
baseline_hidden.update({o:True for o in props-{rod}})
for o in anan:o.hide_render=False
rod.hide_render=False
bpy.context.view_layer.update()
arm=[o for o in girl.children if o.name.startswith(('Puffed sleeve','Forearm','Hand')) and o.location.x<0]
assert len(arm)==3,[o.name for o in arm]
girl_head_parts=[o for o in girl.children_recursive if o.name.startswith(('Round face','Fitted hair','Swept fringe','Ear','Braided','Ribbon bow','Bright eye','Eye catchlight','Small eyebrow','Blushing','Tiny nose','Gentle smile','Curved wide','Straw hat','Hat coral','Woven brim','Hat flower'))]
dog_head_parts=[o for o in dog.children_recursive if o.name.startswith(('Soft square','Floppy','Brow bean','Puppy eye','Muzzle','Puppy nose','Puppy smile','Little pink'))]
girl_head_original={o:o.matrix_world.copy() for o in girl_head_parts};dog_head_original={o:o.matrix_world.copy() for o in dog_head_parts}
arm_original={o:o.matrix_world.copy() for o in arm};rod_original=rod.matrix_world.copy()
hand=next(o for o in arm if o.name.startswith('Hand'))
grip=hand.matrix_world.translation.copy();shoulder=girl.matrix_world@Vector((-.34,0,1.36*.82))
girl_neck=girl.matrix_world@Vector((0,0,1.35));dog_neck=dog.matrix_world@Vector((0,-.20,.76))
points=rod.data.splines[0].bezier_points;rod_start=rod_original@points[0].co;rod_tip=rod_original@points[-1].co
rod_yaw_shift=grip-rod_start;aligned_tip=rod_tip+rod_yaw_shift
curve=bpy.data.curves.new('CATCH live fishing line','CURVE');curve.dimensions='3D';curve.bevel_depth=.006;curve.bevel_resolution=2
curve.materials.append(old_line.data.materials[0]);spl=curve.splines.new('POLY');spl.points.add(2)
live_line=bpy.data.objects.new('CATCH live fishing line',curve);sc.collection.objects.link(live_line);live_line.hide_render=False
baseline_hidden[live_line]=False
manifest={'version':1,'canvas':[450,800],'camera':{'location':[2,-15,11],'target':[0,-1.15,.6],'ortho':15.6},'background':'assets/catch/dock-no-pole.png','rodLayer':'assets/catch/rod-layer.png','poses':{},'fps':12,'note':'Runtime lifts the actual clicked fish. The fixed hold point is a visual illustration; real fish is always the chosen button.'}
poses=[(.42,'hold',-.16,.035,-.25,-.16),(.42,'wiggle',-.10,-.035,-.27,-.13),(-.10,'settle',0,0,-.03,.015)]
for angle,label,yaw,pitch,dyaw,dpitch in poses:
    # Restore each independent part from its measured baseline pose before posing.
    for o,original in girl_head_original.items():o.matrix_world=original
    for o,original in dog_head_original.items():o.matrix_world=original
    for o,original in arm_original.items():o.matrix_world=original
    rot=Matrix.Rotation(angle,4,'Y')
    arm_turn=Matrix.Translation(shoulder)@rot@Matrix.Translation(-shoulder)
    for o,original in arm_original.items():o.matrix_world=arm_turn@original
    current_grip=arm_turn@grip
    rod_turn=Matrix.Translation(current_grip)@rot@Matrix.Translation(-grip)
    rod.matrix_world=rod_turn@Matrix.Translation(rod_yaw_shift)@rod_original
    for o,original in girl_head_original.items():o.matrix_world=Matrix.Translation(girl_neck)@Matrix.Rotation(yaw,4,'Z')@Matrix.Rotation(pitch,4,'X')@Matrix.Translation(-girl_neck)@original
    for o,original in dog_head_original.items():o.matrix_world=Matrix.Translation(dog_neck)@Matrix.Rotation(dyaw,4,'Z')@Matrix.Rotation(dpitch,4,'X')@Matrix.Translation(-dog_neck)@original
    bpy.context.view_layer.update()
    hand_point=hand.matrix_world.translation.copy();pole_point=rod.matrix_world@points[0].co
    assert (hand_point-pole_point).length<1e-5
    tip=rod_turn@aligned_tip
    # World Y is the screen's vertical direction; the fish is lifted above the dock.
    hook=Vector((-2.4-(.10 if label=='wiggle' else 0),-3.0,2.30 if label!='settle' else 2.26))
    for i,(point,pos) in enumerate(zip(spl.points,[tip,tip.lerp(hook,.5)+Vector((0,.015,0)),hook])):point.co=(*pos,1)
    render(f'anan-{label}.png',(450,800),True,anan|small|{rod}|{live_line})
    manifest['poses'][label]={'image':f'assets/catch/anan-{label}.png','rodTip':list(tip),'grip':list(hand_point),'gripGap':(hand_point-pole_point).length}
# Restore scene only in memory; no mainfile saved. Clean out look-dev-only server object.
(OUT/'manifest.js').write_text('window.PAW_CATCH = '+json.dumps(manifest,ensure_ascii=False,separators=(',',':'))+';\n')
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
print('CATCH_EXPORTED',OUT,json.dumps({k:v['gripGap'] for k,v in manifest['poses'].items()}))
