"""Export game assets without modifying the approved look-development scene."""
import bpy, sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'art/base-dock.blend'
OUT=ROOT/'assets';OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
sc=bpy.context.scene;cam=sc.camera
fishroots=[bpy.data.objects[n] for n in ['TANGERINE FISH','ROSE FISH']]
fishobjects=set(fishroots)
for r in fishroots:fishobjects.update(r.children_recursive)
effects={o for o in sc.objects if o.name.startswith(('Fish ripple','Little water bubble'))}
collection=bpy.data.collections.new('GAME • fish and dedicated effects');sc.collection.children.link(collection)
for o in fishobjects|effects:
    for c in list(o.users_collection):c.objects.unlink(o)
    collection.objects.link(o);o.hide_render=True
# Recompose for portrait: retain the pier, move the cottage into the left background.
cottage=bpy.data.objects.get('SHORE COTTAGE');cottage.location.x=-2.4;cottage.location.y=4.2
boat=bpy.data.objects.get('LITTLE SAILBOAT');boat.location.x=2.6
for o in sc.objects:
    if o.name.startswith('Boat wake'):o.hide_render=True
cam.location=(2,-15,11)
cam.rotation_euler=(Vector((0,-1.15,.6))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=15.6
sc.render.resolution_x=900;sc.render.resolution_y=1600
preview='preview' in sys.argv
sc.render.resolution_percentage=50 if preview else 100
sc.cycles.samples=24 if preview else 64
sc.render.image_settings.color_mode='RGBA';sc.render.film_transparent=False
sc.render.filepath=str(OUT/'fishing-bg.png')
bpy.ops.render.render(write_still=True)
# Isolate the same modeled fish, with transparent film and matching camera direction.
for o in sc.objects:
    if o.type not in {'LIGHT','CAMERA'}:o.hide_render=True
sc.render.resolution_x=400;sc.render.resolution_y=300;sc.render.resolution_percentage=100
sc.render.film_transparent=True;sc.cycles.samples=64
for root,name in zip(fishroots,['fish-orange.png','fish-pink.png']):
    for o in root.children_recursive:o.hide_render=False
    root.hide_render=False
    center=root.matrix_world@Vector((-.03,0,.18))
    cam.location=center+Vector((.9,-5,3.4))
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.65
    sc.render.filepath=str(OUT/name);bpy.ops.render.render(write_still=True)
    for o in root.children_recursive:o.hide_render=True
    root.hide_render=True
print('ASSETS_EXPORTED',OUT)
