# -*- coding: utf-8 -*-
"""Final bounded art pass, repeatable from existing editable scenes; no blend backups.
Blender -b --python art/refine_world.py -- preview|final
"""
import bpy, ast, math, random, sys, json, shutil
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi
R=Path(__file__).resolve().parents[1];OUT=R/'assets';BEFORE=R/'验证截图/精修前';BEFORE.mkdir(exist_ok=True)
for n in ['map','cover','kitchen','shop','tree']:
    p=BEFORE/(n+'.png')
    if not p.exists():shutil.copy2(OUT/(n+'.png'),p)
for node in ast.parse((R/'art/base_scene.py').read_text()).body:
    if isinstance(node,ast.FunctionDef) and node.name in ['mat','finish','uv','box','cyl','line','segment','lathe','ring']:
        exec(compile(ast.Module(body=[node],type_ignores=[]),'base_scene.py','exec'))
preview='preview' in sys.argv
bpy.context.preferences.filepaths.save_version=0
for name in ['map','cover','kitchen','shop','tree']:
    bpy.ops.wm.open_mainfile(filepath=str(R/'art'/(name+'.blend')))
    sc=bpy.context.scene;random.seed(241)
    def material(n):return bpy.data.materials[n]
    green=material('Meadow moss');wood=material('Honey cedar 2');cream=material('Ivory cotton');teal=material('Teal collar');pink=material('Flower pink');gold=material('Warm brass')
    moss=mat('Refined dark leaf','54895C',.84);sage=mat('Refined sage leaf','9CC77B',.88);clay=mat('Refined unglazed terracotta','CA886A',.84)
    # Ground-cover on perimeter, deliberately away from the path and characters.
    if name in ['map','cover']:
        for x,y in [(-2.9,-1.1),(-3.1,1.6),(2.85,2.9),(-2.7,4.1),(2.8,-.2)]:
            for j in range(4):
                dx=(j-1.5)*.18;z=.55+(j%2)*.09
                uv('Refined tiered shore shrub',(x+dx,y+(j%2)*.16,z),(.25,.22,.19+(j%3)*.08),[moss,green,sage][j%3])
            for j in range(5):
                dx=(j-2)*.095
                line('Refined meadow sprig',[(x+dx,y-.2,.47),(x+dx*1.2,y-.19,.73),(x+dx*1.5,y-.16,.84)],.013,sage)
        sand=material('Peach sand')
        for x,y in [(-3.3,-1.9),(3.35,1.7),(-3.4,2.8)]:
            for j in range(3):uv('Refined shoreline pebble',(x+j*.11,y,.22),(.13,.1,.06),sand)
    else:
        # Added objects sit on rear worktops/shelves, visible above the 43% bottom UI.
        if name=='kitchen':
            for x in [-1.12,-.82]:
                cyl('Refined ceramic cup',(x,2.18,1.60),.10,.25,cream)
                ring('Refined cup foot contact',x,2.18,1.479,.077,.077,wood,.008)
                line('Refined cup handle',[(x+.09,2.18,1.67),(x+.17,2.18,1.60),(x+.09,2.18,1.55)],.018,teal)
            for j in range(6):box('Refined towel weave',(-2.56+j*.085,1.48,1.542),(.015,.40,.008),cream,.003)
        elif name=='shop':
            # Back shelf books fill a visible upper-row gap without crowding the counter.
            for i in range(5):
                x=-2.55+i*.18
                box('Refined gift notebook',(x,2.43,2.40),(.13,.25,.49+(i%2)*.06),[teal,cream,pink][i%3],.016)
                box('Refined notebook label',(x,2.296,2.41),(.08,.012,.13),cream,.004)
        else:
            for i in range(5):
                x=-.59+i*.20
                box('Refined library upper book',(x,2.13,3.12),(.15,.24,.43+(i%2)*.07),[cream,teal,pink][i%3],.014)
            # Existing original heart companion: satin ceramic, not a licensed replica.
            for o in sc.objects:
                if not o.hide_render and o.name.startswith(('mengke','Heart pet')) and o.type=='MESH':
                    mm=mat('Original pink companion satin '+o.name,'EE9EB5',.46)
                    if 'eye' not in o.name and 'nose' not in o.name:
                        o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(mm)
        # A small planted sill pot anchors itself on an existing sill/shelf.
        x,y,z=(-.93,2.38,1.83) if name=='kitchen' else ((2.48,2.37,2.84) if name=='shop' else (1.24,2.08,2.79))
        cyl('Refined plant saucer',(x,y,z),.17,.035,clay)
        lathe('Refined plant vessel',[(0,.11),(.16,.14),(.19,.15)],clay,(x,y,z+.018))
        cyl('Refined visible pot soil',(x,y,z+.21),.123,.016,moss)
        for j in range(5):
            a=j*2*pi/5;dx=.12*cos(a);dy=.12*sin(a)
            line('Refined basil stem',[(x,y,z+.21),(x+dx*.5,y+dy*.5,z+.38),(x+dx,y+dy,z+.52)],.012,moss)
            uv('Refined basil leaf',(x+dx,y+dy,z+.47),(.075,.043,.11),sage,(0,.35*cos(a),a))
        # Preserve approved lighting, strengthen contact read with more reliable sampling.
        sc.cycles.use_denoising=True;sc.cycles.max_bounces=6
    sc.render.resolution_x=900;sc.render.resolution_y=1600;sc.render.resolution_percentage=40 if preview else 100
    sc.cycles.samples=16 if preview else 48
    sc.render.filepath=str((R/'验证截图'/('精修预览-'+name+'.png')) if preview else OUT/(name+'.png'))
    bpy.ops.render.render(write_still=True)
print('REFINEMENT_DONE', 'preview' if preview else 'final')
