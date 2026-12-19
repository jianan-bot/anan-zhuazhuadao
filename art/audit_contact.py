# -*- coding: utf-8 -*-
"""Audit existing poses without re-exporting them; render only complete clean background and diagnostic occlusion pair.
Blender -b --python art/audit_contact.py
"""
import bpy, json, math
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
R=Path(__file__).resolve().parents[1];O=R/'验证截图';A=R/'assets/actions'
code=(R/'art/build_actions.py').read_text().split("manifest={'version'")[0]
code=code.replace('bpy.ops.render.render(write_still=True)','None')
# Reuses exact original setup and pivots but suppresses every original render.
exec(compile(code,str(R/'art/build_actions.py'),'exec'))
sc.render.resolution_x=450;sc.render.resolution_y=800
sc.render.resolution_percentage=100;sc.cycles.samples=32
sc.render.film_transparent=True
static=[o for o in base_visible+foreground if o.type in {'MESH','CURVE'}]
rail=[o for o in static if o.name.startswith(('Pier post','Post cap','Post grain','Sagging rope'))]
records={}; camera0=tuple(v for row in cam.matrix_world for v in row)
# Project geometry rather than comparing noisy RGB, including the lowest vertex.
def foot_record(root):
    bpy.context.view_layer.update();result={}
    for o in root.children_recursive:
        if not o.name.startswith(('Red Mary Jane shoe','Cream sock','Knee','Puppy leg','Toffee paw')):continue
        points=[o.matrix_world@v.co for v in o.data.vertices]
        low=min(points,key=lambda p:p.z);c=world_to_camera_view(sc,cam,low)
        result[o.name]={'matrix':[round(v,9) for row in o.matrix_world for v in row], 'lowest_world':[round(v,7) for v in low], 'lowest_pixel':[round(c.x*450,5),round((1-c.y)*800,5)]}
    return result
# Camera-space triangle z-buffer provides a depth test against every rail segment.
import numpy as np
def depth(objects):
    out=np.full((800,450),np.inf,dtype=np.float32);deps=bpy.context.evaluated_depsgraph_get()
    inv=cam.matrix_world.inverted()
    for obj in objects:
        if obj.type not in {'MESH','CURVE'}:continue
        ev=obj.evaluated_get(deps);mesh=ev.to_mesh();mesh.calc_loop_triangles()
        pts=[]
        for v in mesh.vertices:
            w=obj.matrix_world@v.co;c=world_to_camera_view(sc,cam,w);z=-(inv@w).z
            pts.append((c.x*450,(1-c.y)*800,z))
        pts=np.asarray(pts)
        for tri in mesh.loop_triangles:
            a,b,c=pts[list(tri.vertices)];x0=max(0,int(math.floor(min(a[0],b[0],c[0]))));x1=min(449,int(math.ceil(max(a[0],b[0],c[0]))));y0=max(0,int(math.floor(min(a[1],b[1],c[1]))));y1=min(799,int(math.ceil(max(a[1],b[1],c[1]))))
            if x1<x0 or y1<y0:continue
            den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(den)<1e-9:continue
            yy,xx=np.mgrid[y0:y1+1,x0:x1+1];xx=xx+.5;yy=yy+.5
            u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
            v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den
            valid=(u>=0)&(v>=0)&(u+v<=1)
            z=u*a[2]+v*b[2]+(1-u-v)*c[2]
            patch=out[y0:y1+1,x0:x1+1];np.minimum(patch,np.where(valid,z,np.inf),out=patch)
        ev.to_mesh_clear()
    return out
bpy.context.view_layer.update();rd=depth(rail)
for who,root,actions in [('anan',girl,['idle','wave','happy','gentle']),('dog',dog,['idle','wag','walk'])]:
    records[who]={}
    for action in actions:
        frames=[]
        for i in range(8):
            pose(who,action,i);bpy.context.view_layer.update()
            ad=depth(members(root));mask=np.isfinite(ad)&np.isfinite(rd)&(rd<ad-.0001)
            frames.append({'frame':i,'feet':foot_record(root),'rail_occluded_pixels':int(mask.sum()),'root_world':[round(v,6) for v in root.matrix_world.translation]})
        records[who][action]=frames
# Render just one corrected background: all original foreground geometry is restored,
# while every character and contact pad stays hidden. No duplicate baked actors.
for o in sc.objects:
    if o.type not in {'CAMERA','LIGHT'}:o.hide_render=True
for o in static:o.hide_render=False
sc.render.resolution_x=900;sc.render.resolution_y=1600;sc.render.film_transparent=False
sc.render.filepath=str(A/'dock-complete-clean.png');bpy.ops.render.render(write_still=True)
# Deliberately non-delivery diagnostic puts puppy behind the near right post/rope.
pose('dog','idle',0);dog.location=(1.65,-1.53,.72);bpy.context.view_layer.update()
sc.render.resolution_x=450;sc.render.resolution_y=800;sc.render.film_transparent=True
for o in static:o.hide_render=True
for o in members(dog):o.hide_render=False
sc.render.filepath=str(O/'遮挡诊断-无遮挡.png');bpy.ops.render.render(write_still=True)
ad=depth(members(dog));mask=np.isfinite(ad)&np.isfinite(rd)&(rd<ad-.0001)
# All rail meshes/curves use true Cycles holdout, so nearer and farther rail parts
# are resolved per ray, never a full railing slapped on top of the character.
hold=bpy.data.materials.new('DIAGNOSTIC rail holdout');hold.use_nodes=True
ns=hold.node_tree.nodes;ns.clear();h=ns.new('ShaderNodeHoldout');out=ns.new('ShaderNodeOutputMaterial');hold.node_tree.links.new(h.outputs[0],out.inputs['Surface'])
for o in rail:
    o.hide_render=False;o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(hold)
sc.render.filepath=str(O/'遮挡诊断-深度holdout.png');bpy.ops.render.render(write_still=True)
records['diagnostic']={'root':[1.65,-1.53,.72],'depth_occluded_pixels':int(mask.sum()),'rail_objects':[o.name for o in rail],'method':'Cycles material holdout; per-ray depth, not unconditional front overlay'}
records['camera']={'position':[2,-15,11],'target':[0,-1.15,.6],'ortho':15.6,'canvas':[450,800]}
records['route']={'anan_root':[-.62,-.58,.72],'dog_x':.85,'dog_y_range':[-.82,-.66],'dog_z':.72,'leg_angle_range_radians':[-.2,.2]}
(O/'脚底几何与遮挡测量.json').write_text(json.dumps(records,ensure_ascii=False,indent=2))
print('AUDIT_COMPLETE diagnostic occluded pixels:',int(mask.sum()))
