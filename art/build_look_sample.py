"""Independent look-development checkpoint; never overwrites runtime or base model."""
from pathlib import Path
import bpy, json, hashlib, math, shutil
from mathutils import Vector, Matrix
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'造型表演样稿';OUT.mkdir(exist_ok=True)
BASE=ROOT/'art/base-dock.blend'
assert BASE.is_file()
baseline={}
for name in ['index.html','actions.js','gait.js','world.css','environment.js','art/base-dock.blend']:
 p=ROOT/name;baseline[name]=hashlib.sha256(p.read_bytes()).hexdigest()
(OUT/'热修基线.json').write_text(json.dumps(baseline,ensure_ascii=False,indent=2))
for name in ['index.html','actions.js','gait.js','world.css','environment.js']:
 dst=OUT/'基线运行文件'/name;dst.parent.mkdir(exist_ok=True);shutil.copy2(ROOT/name,dst)
bpy.ops.wm.open_mainfile(filepath=str(BASE))
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;cam=sc.camera
sc.render.engine='CYCLES';sc.cycles.samples=12;sc.cycles.use_denoising=True
sc.render.resolution_x=450;sc.render.resolution_y=800;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
cam.location=(2,-15,11);cam.rotation_euler=(Vector((0,-1.15,.6))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=15.6
bpy.data.objects['SHORE COTTAGE'].location=(-2.4,4.2,.25)
bpy.data.objects['LITTLE SAILBOAT'].location.x=2.6
for name in ['TANGERINE FISH','ROSE FISH']:
 r=bpy.data.objects[name]
 for o in [r]+list(r.children_recursive):o.hide_render=True
for o in sc.objects:
 if o.name.startswith(('Boat wake','Fish ripple','Little water bubble')):o.hide_render=True
girl=bpy.data.objects['ANAN • girl'];dog=bpy.data.objects['XIAOHEI • puppy']
def render(name):
 sc.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
render('01-同镜头原造型')
changed=[]
for o in girl.children_recursive:
 n=o.name
 if n.startswith('Bright eye'):o.scale*=.88;changed.append(n)
 elif n.startswith('Eye catchlight'):o.scale*=.78;changed.append(n)
 elif n.startswith(('Cream blouse','Pinafore bib','Pinafore skirt','Shoulder strap')):o.scale.x*=1.065;changed.append(n)
 elif n.startswith(('Curved wide hat brim','Woven brim seam')):o.scale.x*=.94;o.scale.y*=.94;changed.append(n)
 elif n.startswith('Swept fringe'):
  o.scale.x*=1.16;o.scale.z*=.91;o.location.y-=.012;changed.append(n)
for o in dog.children_recursive:
 n=o.name
 if n.startswith('Soft square puppy head'):o.scale.x*=1.055;o.scale.y*=.97;changed.append(n)
 elif n.startswith('Brow bean'):o.scale.x*=1.15;o.scale.z*=1.10;changed.append(n)
 elif n.startswith('Floppy ear'):
  # Taper the upper hemisphere, retaining a soft round lower ear.
  if o.type=='MESH':
   for v in o.data.vertices:
    if v.co.z>0:v.co.x*=1-.20*min(v.co.z,1)
  o.scale.z*=1.055;o.rotation_euler.y*=.65;changed.append(n)
 elif n.startswith('Muzzle lobe'):o.scale.y*=.88;changed.append(n)
 elif n.startswith(('Puppy nose','Puppy smile','Little pink')):o.location.y+=.025;changed.append(n)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'角色局部校准候选.blend'))
render('02-同镜头候选造型')
# Same scene camera for event poses; the standing feet are never transformed.
arm=[o for o in girl.children if o.name.startswith(('Puffed sleeve','Forearm','Hand')) and o.location.x<0]
assert arm,'Expected left holding arm'
bpy.context.view_layer.update()
shoulder=girl.matrix_world@Vector((-.34,0,1.36*.82))
hand = next(o for o in arm if o.name.startswith('Hand'))
grip = hand.matrix_world.translation.copy()
rod=bpy.data.objects['Bamboo fishing rod'];rod_original=rod.matrix_world.copy()
rod_points = rod.data.splines[0].bezier_points
rod_start = rod_original @ rod_points[0].co
rod_tip = rod_original @ rod_points[-1].co
# The old decorative pole did not have an explicit hand constraint. Align its
# real first control point to the actual hand object, then rotate in world Y:
# the pole extends towards negative X, so positive Y raises its tip visibly.
rod_aligned = Matrix.Translation(grip - rod_start) @ rod_original
aligned_tip = rod_tip + grip - rod_start
arm_original={o:o.matrix_world.copy() for o in arm}
old_line=bpy.data.objects['Fine fishing line'];old_line.hide_render=True
bpy.data.objects['Fishing bobber'].hide_render=True
for o in sc.objects:
 if o.name.startswith('Bobber ripple'):o.hide_render=True
material=bpy.data.materials.get('Milk cream') or bpy.data.objects['Fine fishing line'].data.materials[0]
curve=bpy.data.curves.new('Candidate event line','CURVE');curve.dimensions='3D';curve.bevel_depth=.006;curve.bevel_resolution=2
spl=curve.splines.new('POLY');spl.points.add(2)
line=bpy.data.objects.new('Candidate event line',curve);sc.collection.objects.link(line);curve.materials.append(material)
poses=[]
for i,(label,angle,lift) in enumerate([('03-起竿',0,0),('04-收竿最高点',.42,1.0),('05-回落',.06,.16)]):
 rot=Matrix.Rotation(angle,4,'Y')
 motion=Matrix.Translation(shoulder)@rot@Matrix.Translation(-shoulder)
 for o,mat in arm_original.items():o.matrix_world=motion@mat
 newgrip=motion@grip
 rodmotion=Matrix.Translation(newgrip)@rot@Matrix.Translation(-grip)
 rod.matrix_world=rodmotion@rod_aligned
 tip=rodmotion@aligned_tip
 end=Vector((-3.28,-2.38,.13+lift))
 mid=tip.lerp(end,.5);mid.y+=.015
 for p,v in zip(spl.points,[tip,mid,end]):p.co=(*v,1)
 bpy.context.view_layer.update()
 actual_hand=hand.matrix_world.translation.copy()
 actual_rod_grip=rod.matrix_world@rod_points[0].co
 gap=(actual_hand-actual_rod_grip).length
 assert gap<1e-5,('Hand/rod disconnected',gap)
 render(label)
 poses.append({'name':label,'hand_world':list(actual_hand),'rod_grip_world':list(actual_rod_grip),'grip_gap':gap,'rod_tip_world':list(tip),'line_end_world':list(end),'arm_parts':[o.name for o in arm]})
unchanged=all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in baseline.items())
assert unchanged,'Runtime changed during sample generation'
(OUT/'样稿测量.json').write_text(json.dumps({'runtime_and_base_unchanged':unchanged,'changed_parts':changed,'poses':poses,'resolution':[450,800],'samples':12,'status':'candidate, visual review required; not integrated'},ensure_ascii=False,indent=2))
# Continuous mechanical sample: lift and hold a modeled fish at the line end.
# This is a pose study only, not the answer/reward event used by the game.
fish=bpy.data.objects['TANGERINE FISH']
for obj in [fish]+list(fish.children_recursive):obj.hide_render=False
fish.scale=(.72,.72,.72)
sequence=OUT/'提鱼连续帧';sequence.mkdir(exist_ok=True)
# Capture the actual head groups before posing: local articulation, not a
# whole-character bob. Names and feet remain untouched for the runtime chain.
girl_head_parts=[o for o in girl.children_recursive if o.name.startswith(('Round face','Fitted hair','Swept fringe','Ear','Braided','Ribbon bow','Bright eye','Eye catchlight','Small eyebrow','Blushing','Tiny nose','Gentle smile','Curved wide','Straw hat','Hat coral','Woven brim','Hat flower'))]
dog_head_parts=[o for o in dog.children_recursive if o.name.startswith(('Soft square','Floppy','Brow bean','Puppy eye','Muzzle','Puppy nose','Puppy smile','Little pink'))]
bpy.context.view_layer.update()
girl_head_original={o:o.matrix_world.copy() for o in girl_head_parts}
dog_head_original={o:o.matrix_world.copy() for o in dog_head_parts}
girl_neck=girl.matrix_world@Vector((0,0,1.35))
dog_neck=dog.matrix_world@Vector((0,-.20,.76))
measurements=[]
for frame in range(12):
 progress=min(frame/8,1)
 eased=progress*progress*(3-2*progress)
 angle=.42*eased
 girl_look=Matrix.Translation(girl_neck)@Matrix.Rotation(-.16*eased,4,'Z')@Matrix.Rotation(-.04*eased,4,'X')@Matrix.Translation(-girl_neck)
 dog_look=Matrix.Translation(dog_neck)@Matrix.Rotation(-.25*eased,4,'Z')@Matrix.Rotation(-.16*eased,4,'X')@Matrix.Translation(-dog_neck)
 for obj,original in girl_head_original.items():obj.matrix_world=girl_look@original
 for obj,original in dog_head_original.items():obj.matrix_world=dog_look@original
 rotation=Matrix.Rotation(angle,4,'Y')
 movement=Matrix.Translation(shoulder)@rotation@Matrix.Translation(-shoulder)
 for obj,original in arm_original.items():obj.matrix_world=movement@original
 current_grip=movement@grip
 rod_movement=Matrix.Translation(current_grip)@rotation@Matrix.Translation(-grip)
 rod.matrix_world=rod_movement@rod_aligned
 tip=rod_movement@aligned_tip
 # Keep the demonstration fish away from the image's left crop and the front
 # post. Runtime will later start from the actual clicked fish, not this path.
 hook=Vector((-2.35+.30*eased,-3.05+.15*eased,.15+1.15*eased))
 fish.rotation_euler=(0,-.14*eased,-.16+.12*eased)
 fish.location=(0,0,0)
 bpy.context.view_layer.update()
 mouth_offset=fish.matrix_world.to_3x3()@Vector((.415,-.025,.15))
 fish.location=hook-mouth_offset
 mid=tip.lerp(hook,.5);mid.y+=.015
 for point,position in zip(spl.points,[tip,mid,hook]):point.co=(*position,1)
 bpy.context.view_layer.update()
 gap=(hand.matrix_world.translation-(rod.matrix_world@rod_points[0].co)).length
 hook_gap=((fish.matrix_world@Vector((.415,-.025,.15)))-hook).length
 assert gap<1e-5 and hook_gap<1e-5,(gap,hook_gap)
 sc.render.filepath=str(sequence/f'frame-{frame:02d}.png')
 bpy.ops.render.render(write_still=True)
 measurements.append({'frame':frame,'grip_gap':gap,'fish_line_gap':hook_gap,'hook_world':list(hook)})
(OUT/'提鱼联动测量.json').write_text(json.dumps(measurements,ensure_ascii=False,indent=2))
print('LOOK_SAMPLE_CHECKPOINT',str(OUT),'runtime unchanged',unchanged)
