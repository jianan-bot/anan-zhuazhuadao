# -*- coding: utf-8 -*-
"""Recoverable finite puppy gait experiment. No changes to base blend or approved frames.
Blender -b --python art/build_supported_gait.py -- preview|final
Preview: 225x400, 12 samples. Final only after visual inspection: 450x800, 32 samples.
Foot path is world-space. Three support feet are planted while one swings. Body follows
mean foot displacement. Four sequential steps forward, stationary wag, four steps back.
"""
import bpy, math, json, sys
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1];O=R/'验证截图/步态验证';O.mkdir(parents=True,exist_ok=True)
preview='final' not in sys.argv
D=O/'低清帧' if preview else R/'assets/gait';D.mkdir(exist_ok=True)
# Load the same exact model and camera/pivots, suppressing original renders.
code=(R/'art/build_actions.py').read_text().split("manifest={'version'")[0]
code=code.replace('bpy.ops.render.render(write_still=True)','None')
exec(compile(code,str(R/'art/build_actions.py'),'exec'))
for o in sc.objects:
    if o.type not in {'CAMERA','LIGHT'}:o.hide_render=True
for o in members(dog):o.hide_render=False
sc.render.film_transparent=True;sc.render.resolution_x=225 if preview else 450;sc.render.resolution_y=400 if preview else 800
sc.render.resolution_percentage=100;sc.cycles.samples=12 if preview else 32
bpy.context.view_layer.update();root0=dog.matrix_world.copy();rootpos=root0.translation.copy()
paws=sorted([o for o in dog.children_recursive if o.name.startswith('Toffee paw')],key=lambda o:o.name)
limbs=sorted([o for o in dog.children_recursive if o.name.startswith('Puppy leg')],key=lambda o:o.name)
# Undo only the experimental leg pivot parenting. Keep exact original world rest pose.
for o in paws+limbs:
    w=o.matrix_world.copy();o.parent=dog;o.matrix_world=w
bpy.context.view_layer.update()
restpaw=[o.matrix_world.copy() for o in paws];restleg=[o.matrix_world.copy() for o in limbs]
restfeet=[p.translation.copy() for p in restpaw]
# Local hip and lower leg endpoints; baseline maps exactly to original leg center/scale.
hip=[root0@Vector((o.location.x,o.location.y,.50)) for o in limbs]
low=[root0@Vector((o.location.x,o.location.y,.04)) for o in limbs]
shadows=sorted([o for o in dog.children_recursive if o.name.startswith('ACTION foot contact')],key=lambda o:o.name)
shadowrest=[o.matrix_world.copy() for o in shadows]
# Associate pads by nearest paw in the ground plane, independent of object suffixes.
shadowindex=[min(range(4),key=lambda j:(shadowrest[j].translation-restfeet[i]).xy.length) for i in range(4)]
# Front-left, back-right, front-right, back-left: conservative three-foot support.
order=[0,3,2,1];distance=.12;lift=.045
positions=[p.copy() for p in restfeet];frames=[]
frames.append({'phase':'rest','feet':[list(p) for p in positions],'swing':None,'t':0.0})
for direction,phase in [(-1,'approach'),(1,'return')]:
    if phase=='return':
        for j in range(8):frames.append({'phase':'wag','feet':[list(p) for p in positions],'swing':None,'t':j/8})
    for foot in order:
        start=positions[foot].copy();end=start+Vector((0,direction*distance,0))
        for step in range(1,6):
            t=step/5;ease=t*t*(3-2*t);p=start.lerp(end,ease);p.z+=lift*math.sin(math.pi*t)**2
            current=[q.copy() for q in positions];current[foot]=p
            frames.append({'phase':phase,'feet':[list(q) for q in current],'swing':foot,'t':t})
        positions[foot]=end
frames.append({'phase':'rest','feet':[list(p) for p in restfeet],'swing':None,'t':0.0})
records=[];max_support_error=0.;min_clearance=100.;max_clearance=-100.
for n,f in enumerate(frames):
    feet=[Vector(p) for p in f['feet']]
    shift=sum((p-r for p,r in zip(feet,restfeet)),Vector())/4;shift.z=0
    dog.location=rootpos+shift
    for p in pivots:p.rotation_euler=(0,0,0)
    if f['phase']=='wag':tail.rotation_euler[1]=.55*math.sin(2*math.pi*f['t'])
    bpy.context.view_layer.update()
    for i,(paw,leg) in enumerate(zip(paws,limbs)):
        # Plant each paw in world space: no root-relative sliding or CSS translation.
        w=restpaw[i].copy();w.translation=feet[i];paw.matrix_world=w
        a=hip[i]+shift;b=low[i]+(feet[i]-restfeet[i]);v=a-b
        from mathutils import Matrix
        # Leg is a soft ellipsoid segment whose end points follow hip and foot.
        # At rest its dimensions and orientation exactly reproduce the base mesh.
        leg.matrix_world=Matrix.Translation((a+b)/2)@v.to_track_quat('Z','Y').to_matrix().to_4x4()@Matrix.Diagonal((.13,.14,v.length/2,1))
        # The rotational symmetry in X/Y is almost equal; retain root yaw for rest.
        if (feet[i]-restfeet[i]-shift).length<1e-8:
            lw=restleg[i].copy();lw.translation+=shift;leg.matrix_world=lw
        sh=shadows[shadowindex[i]];sw=shadowrest[shadowindex[i]].copy();sw.translation.x+=feet[i].x-restfeet[i].x;sw.translation.y+=feet[i].y-restfeet[i].y;sh.matrix_world=sw
        sh.hide_render=(feet[i].z-restfeet[i].z)>.015
    bpy.context.view_layer.update()
    footrows=[]
    from bpy_extras.object_utils import world_to_camera_view
    for i,paw in enumerate(paws):
        vertices=[paw.matrix_world@v.co for v in paw.data.vertices];bottom=min(vertices,key=lambda v:v.z)
        projected=world_to_camera_view(sc,cam,bottom)
        error=(paw.matrix_world.translation-feet[i]).length
        max_support_error=max(max_support_error,error if i!=f['swing'] else 0)
        clearance=bottom.z-.71;min_clearance=min(min_clearance,clearance);max_clearance=max(max_clearance,clearance)
        footrows.append({'id':i,'support':i!=f['swing'],'target':list(feet[i]),'world_center':list(paw.matrix_world.translation),'bottom_world':list(bottom),'bottom_pixel_450':[projected.x*450,(1-projected.y)*800],'target_error':error,'deck_clearance':clearance})
    bounds=[]
    for o in [o for o in dog.children_recursive if o.type=='MESH' and not o.name.startswith('ACTION foot contact')]:
        bounds.extend(o.matrix_world@Vector(v) for v in o.bound_box)
    bounds=[min(p[k] for p in bounds) for k in range(3)]+[max(p[k] for p in bounds) for k in range(3)]
    path=D/f'dog-trip-{n:02d}.png';sc.render.filepath=str(path);bpy.ops.render.render(write_still=True)
    records.append({'index':n,'phase':f['phase'],'swing':f['swing'],'root':list(dog.location),'feet':footrows,'body_bounds':bounds,'file':str(path.relative_to(R))})
report={'preview':preview,'canvas':[sc.render.resolution_x,sc.render.resolution_y],'camera':[2,-15,11],'root_y_range':[min(f['root'][1] for f in records),max(f['root'][1] for f in records)],'stride':distance,'swing_lift':lift,'support_target_error_max':max_support_error,'deck_clearance_range':[min_clearance,max_clearance],'frames':records,'enabled':False,'note':'Candidate only: visual/contact/obstacle audit required before integration. Base blend and previous assets untouched.'}
(O/('preview-measurements.json' if preview else 'final-measurements.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
assert max_support_error<1e-5 and min_clearance>=-.001
print('SUPPORTED_GAIT_CANDIDATE',len(records),'support_error',max_support_error,'clearance',min_clearance,max_clearance)
