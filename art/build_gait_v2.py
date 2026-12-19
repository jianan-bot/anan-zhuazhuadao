# -*- coding: utf-8 -*-
"""Finite supported gait v2. --geometry (no image writes), --preview, --final.
Reuses original model setup only. A body-centre proxy is a visual heuristic, NOT physics.
Keeps three world-space feet planted; every lift is preceded by four-foot weight transfer.
"""
import bpy, math, json, sys, ast
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[1]
src=(R/'art/build_supported_gait.py').read_text().split('# Front-left')[0]
exec(compile(src,str(R/'art/build_supported_gait.py'),'exec'))
geometry='--geometry' in sys.argv
preview='--final' not in sys.argv
O=R/'验证截图/步态验证';D=O/'v2-preview' if preview else R/'assets/gait';D.mkdir(exist_ok=True)
sc.render.resolution_x=225 if preview else 450;sc.render.resolution_y=400 if preview else 800
sc.cycles.samples=12 if preview else 24
bpy.context.view_layer.update()
restbottom=[min((p.matrix_world@v.co for v in p.data.vertices),key=lambda p:p.z) for p in paws]
bodyoffset=root0.to_3x3()@Vector((0,.10,.56));bodyoffset.z=0
order=[0,3,2,1];distance=.08;lift=.03;margin=.008;fps=12.5
positions=[p.copy() for p in restfeet];shift=Vector();frames=[]
def ease(t):return t*t*t*(10+t*(-15+6*t))
def polygon(feet,exclude):
    points=[(restbottom[i]+feet[i]-restfeet[i]).xy for i in range(4) if i!=exclude]
    center=sum(points,Vector((0,0)))/3
    return sorted(points,key=lambda p:math.atan2(p.y-center.y,p.x-center.x))
def inside_margin(point,poly):
    return min(((b-a).x*(point-a).y-(b-a).y*(point-a).x)/(b-a).length for a,b in zip(poly,poly[1:]+poly[:1]))
def target_shift(feet,foot):
    avg=sum((p-r for p,r in zip(feet,restfeet)),Vector())/4;avg.z=0
    point=(rootpos+bodyoffset+avg).xy;poly=polygon(feet,foot)
    # Project onto the eroded support halfplanes; nearest feasible shift, not centroid lurch.
    for _ in range(40):
        for a,b in zip(poly,poly[1:]+poly[:1]):
            edge=b-a;n=Vector((-edge.y,edge.x)).normalized();d=n.dot(point-a)
            if d<margin:point+=n*(margin-d)
    assert inside_margin(point,poly)>=margin-1e-6
    s=Vector((point.x-rootpos.x-bodyoffset.x,point.y-rootpos.y-bodyoffset.y,0))
    return s

def push(phase,feet,swing=None,t=0,tail_angle=0):
    frames.append({'phase':phase,'feet':[list(p) for p in feet],'shift':list(shift),'swing':swing,'t':t,'tail_angle':tail_angle})
def transfer(dest,phase='transfer'):
    global shift
    start=shift.copy()
    for k in range(1,7):shift=start.lerp(dest,ease(k/6));push(phase,positions,t=k/6)

push('rest',positions)
for direction,phase in [(-1,'approach'),(1,'return')]:
    if phase=='return':
        transfer(Vector((0,-distance,0)),'settle')
        for j in range(9):push('wag',positions,t=j/8,tail_angle=.55*math.sin(2*math.pi*j/8))
    for foot in order:
        transfer(target_shift(positions,foot))
        start=positions[foot].copy();end=start+Vector((0,direction*distance,0))
        for k in range(1,7):
            t=k/6;p=start.lerp(end,ease(t));p.z+=lift*math.sin(math.pi*t)**2
            current=[q.copy() for q in positions];current[foot]=p
            push(phase,current,foot if k<6 else None,t)
        positions[foot]=end
transfer(Vector(),'settle');push('rest',positions)
# Same camera-space rasterizer used by approved contact/rail audit, extracted without its entrypoint.
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
for node in ast.parse((R/'art/audit_contact.py').read_text()).body:
    if isinstance(node,ast.FunctionDef) and node.name=='depth':exec(compile(ast.Module(body=[node],type_ignores=[]),'audit_contact.py','exec'))
# All railing parts, Anan and rod/line: only this finite path is audited.
obstacles={
 'rail':[o for o in sc.objects if o.name.startswith(('Pier post','Post cap','Post grain','Sagging rope'))],
 'anan':[o for o in girl.children_recursive if o.type in {'MESH','CURVE'}],
 'rod':[o for o in sc.objects if o.name.startswith(('Bamboo fishing rod','Fine fishing line'))]}
bpy.context.view_layer.update()
obstacle_depth={name:depth(objs) for name,objs in obstacles.items()}
def worldmesh(objs):
    vertices=[];faces=[];deps=bpy.context.evaluated_depsgraph_get()
    for o in objs:
        ev=o.evaluated_get(deps);me=ev.to_mesh();me.calc_loop_triangles();offset=len(vertices)
        vertices.extend(o.matrix_world@v.co for v in me.vertices)
        faces.extend(tuple(offset+i for i in t.vertices) for t in me.loop_triangles);ev.to_mesh_clear()
    return BVHTree.FromPolygons(vertices,faces,all_triangles=True)
obs_bvh={n:worldmesh(objs) for n,objs in obstacles.items()}
records=[];max_support_error=0.;min_margin=1.;length_ratios=[];depth_counts={n:0 for n in obstacles};collisions={n:0 for n in obstacles}
for n,f in enumerate(frames):
    feet=[Vector(p) for p in f['feet']];shift=Vector(f['shift']);dog.location=rootpos+shift
    for p in pivots:p.rotation_euler=(0,0,0)
    tail.rotation_euler[1]=f['tail_angle'];bpy.context.view_layer.update()
    ratios=[]
    for i,(paw,leg) in enumerate(zip(paws,limbs)):
        w=restpaw[i].copy();w.translation=feet[i];paw.matrix_world=w
        a=hip[i]+shift;b=low[i]+feet[i]-restfeet[i];v=a-b
        localv=root0.to_3x3().inverted()@v
        q=Vector((0,0,1)).rotation_difference(localv.normalized())
        orientation=root0.to_quaternion()@q
        leg.matrix_world=Matrix.Translation((a+b)/2)@orientation.to_matrix().to_4x4()@Matrix.Diagonal((.13,.14,v.length/2,1))
        ratios.append(v.length/.46)
        sh=shadows[shadowindex[i]];sw=shadowrest[shadowindex[i]].copy();sw.translation.x+=feet[i].x-restfeet[i].x;sw.translation.y+=feet[i].y-restfeet[i].y;sh.matrix_world=sw
        sh.hide_render=(feet[i].z-restfeet[i].z)>.015
    bpy.context.view_layer.update();footrows=[]
    for i,paw in enumerate(paws):
        bottom=min((paw.matrix_world@v.co for v in paw.data.vertices),key=lambda p:p.z)
        projected=world_to_camera_view(sc,cam,bottom);error=(paw.matrix_world.translation-feet[i]).length
        if i!=f['swing']:max_support_error=max(max_support_error,error)
        footrows.append({'id':i,'support':i!=f['swing'],'bottom_world':list(bottom),'bottom_pixel_450':[projected.x*450,(1-projected.y)*800],'target_error':error,'deck_clearance':bottom.z-.71})
    proxy=(dog.location+bodyoffset).xy
    pm=inside_margin(proxy,polygon(feet,f['swing'])) if f['swing'] is not None else None
    if pm is not None:min_margin=min(min_margin,pm)
    length_ratios.extend(ratios)
    actorobjs=[o for o in members(dog) if o.type in {'MESH','CURVE'} and not o.name.startswith('ACTION foot contact')]
    ad=depth(actorobjs);bvh=worldmesh(actorobjs);intersection={};occlusion={}
    for key,rd in obstacle_depth.items():
        occlusion[key]=int((np.isfinite(ad)&np.isfinite(rd)&(rd<ad-.0001)).sum())
        intersection[key]=len(bvh.overlap(obs_bvh[key]));depth_counts[key]=max(depth_counts[key],occlusion[key]);collisions[key]=max(collisions[key],intersection[key])
    pcenter=world_to_camera_view(sc,cam,dog.matrix_world@Vector((0,-.2,.6)))
    path=D/f'dog-trip-{n:03d}.png'
    records.append({'index':n,'phase':f['phase'],'root':list(dog.location),'feet':footrows,'swing':f['swing'],'support_margin':pm,'leg_ratios':ratios,'occlusion_pixels':occlusion,'surface_intersections':intersection,'hitbox':[pcenter.x*100-7,(1-pcenter.y)*100-6,14,12],'file':str(path.relative_to(R))})
    if not geometry:sc.render.filepath=str(path);bpy.ops.render.render(write_still=True)
max_support_drift=0.;max_projection_drift=0.
for a,b in zip(records,records[1:]):
    for p,q in zip(a['feet'],b['feet']):
        if p['support'] and q['support']:
            max_support_drift=max(max_support_drift,math.dist(p['bottom_world'],q['bottom_world']))
            max_projection_drift=max(max_projection_drift,math.dist(p['bottom_pixel_450'],q['bottom_pixel_450']))
root_steps=[math.dist(a['root'],b['root']) for a,b in zip(records,records[1:])]
checks={'support_world_error':max_support_error<1e-5,'support_temporal_drift':max_support_drift<1e-5,'support_margin':min_margin>=.0079,'leg_length_bound':min(length_ratios)>.91 and max(length_ratios)<1.06,'finite_route_no_surface_crossing':not any(collisions.values()),'finite_route_no_front_occlusion':not any(depth_counts.values()),'returns_home':math.dist(records[0]['root'],records[-1]['root'])<1e-6,'root_step_bound':max(root_steps)<.04}
report={'mode':'geometry' if geometry else 'preview' if preview else 'final','frames':records,'fps':fps,'checks':checks,'max_support_target_error':max_support_error,'max_support_drift':max_support_drift,'max_projected_support_drift':max_projection_drift,'min_visual_proxy_margin':min_margin,'leg_length_ratio_range':[min(length_ratios),max(length_ratios)],'max_root_step':max(root_steps),'max_occlusion_pixels':depth_counts,'max_surface_intersections':collisions,'note':'Support proxy is a visual heuristic, not physics. Only this finite route is tested; no arbitrary occlusion claim.'}
(O/('v2-'+report['mode']+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='frames'},ensure_ascii=False,indent=2))
assert all(checks.values()),'Geometry not accepted; inspect v2 report before rendering/integration'
if not geometry and not preview:
    runtime={'version':2,'fps':fps,'frames':[{'src':f['file'],'root':f['root'],'hitbox':f['hitbox'],'phase':f['phase']} for f in records]}
    (R/'assets/gait/manifest.json').write_text(json.dumps(runtime,indent=2),encoding='utf-8')
    (R/'assets/gait/manifest.js').write_text('window.PAW_GAIT='+json.dumps(runtime)+';\n',encoding='utf-8')
