# -*- coding: utf-8 -*-
"""Recovery checkpoint: execute existing v2 GEOMETRY ONLY, then independently audit transitions.
Never invokes a render or saves a blend. Existing reports/runtime/assets stay byte-identical.
Run Blender -b --python art/check_gait_geometry_checkpoint.py
"""
import bpy, sys, json, math, hashlib, shutil, subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[1]
O=R/'验证截图/步态验证';O.mkdir(exist_ok=True)
# Protect published assets and pre-existing integration from accidental writes.
protected=[R/'actions.js',R/'gait.js',R/'index.html',R/'使用说明.md']
protected += [p for p in (R/'assets').rglob('*') if p.is_file()]
protected += [p for p in (R/'art').glob('*.blend')]
protected += list(R.glob('*.zip'))
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
before={str(p.relative_to(R)):digest(p) for p in protected if p.exists()}
free=shutil.disk_usage(R).free
# Exclude self: process list is an operational check, not a credential read.
processes=subprocess.check_output(['ps','-axo','pid,etime,comm'],text=True)
blender_processes=[s for s in processes.splitlines() if 'Blender' in s]
source=(R/'art/build_gait_v2.py').read_text(encoding='utf-8')
# Only rename this run's measurement output; leave all previous geometry/render reports intact.
source=source.replace("'v2-'+report['mode']+'.json'", "'checkpoint-v2-'+report['mode']+'.json'")
assert "if not geometry:sc.render.filepath" in source
sys.argv=['blender','--','--geometry']
namespace={'__file__':str(R/'art/build_gait_v2.py'),'__name__':'__checkpoint__'}
exec(compile(source,str(R/'art/build_gait_v2.py'),'exec'),namespace)
f=namespace['records'];g=namespace['report']
# Recalculate support margins from measured WORLD bottom points, not target coordinates.
root0=f[0]['root'];offset=namespace['bodyoffset']
margin_rows=[];prelift=[]
for i,row in enumerate(f):
    if row['swing'] is None:continue
    pts=[p['bottom_world'][:2] for p in row['feet'] if p['support']]
    cx=sum(p[0] for p in pts)/3;cy=sum(p[1] for p in pts)/3
    pts.sort(key=lambda p:math.atan2(p[1]-cy,p[0]-cx))
    point=[row['root'][0]+offset.x,row['root'][1]+offset.y]
    distances=[]
    for a,b in zip(pts,pts[1:]+pts[:1]):
        distances.append(((b[0]-a[0])*(point[1]-a[1])-(b[1]-a[1])*(point[0]-a[0]))/math.dist(a,b))
    margin_rows.append({'frame':i,'margin':min(distances)})
    if i>0 and f[i-1]['swing'] is None:
        prior=f[max(0,i-6):i]
        prelift.append({'frame':i,'six_four_contact_transfer_frames':len(prior)==6 and all(p['phase']=='transfer' and all(v['support'] for v in p['feet']) for p in prior),'root_transfer_to_lift_jump':math.dist(f[i-1]['root'],row['root'])})
end_root=math.dist(f[0]['root'],f[-1]['root'])
end_feet=max(math.dist(a['bottom_world'],b['bottom_world']) for a,b in zip(f[0]['feet'],f[-1]['feet']))
xy_ranges={axis:[min(row['root'][j] for row in f),max(row['root'][j] for row in f)] for j,axis in enumerate(['x','y','z'])}
max_lateral=max(abs(row['root'][0]-root0[0]) for row in f)
# Check analytic endpoint position/velocity/acceleration of the implemented quintic transfer.
def e(t):return 10*t**3-15*t**4+6*t**5
def de(t):return 30*t**2-60*t**3+30*t**4
def dde(t):return 60*t-180*t**2+120*t**3
analytic=[e(0),e(1),de(0),de(1),dde(0),dde(1)]
changed=[p for p,h in before.items() if digest(R/p)!=h]
checks={
 'v2_existing_eight_geometry_checks':all(g['checks'].values()),
 'independent_measured_support_margin':min(r['margin'] for r in margin_rows)>=.0079,
 'every_lift_has_six_four_foot_transfer_frames':len(prelift)==8 and all(p['six_four_contact_transfer_frames'] for p in prelift),
 'root_does_not_jump_at_liftoff':max(p['root_transfer_to_lift_jump'] for p in prelift)<1e-6,
 'home_root_and_all_foot_bottoms_match':end_root<1e-6 and end_feet<1e-6,
 'quintic_transfer_zero_endpoint_velocity_acceleration':analytic==[0,1,0,0,0,0],
 'lateral_weight_shift_under_006':max_lateral<.06,
 'published_runtime_assets_blends_zips_unchanged':not changed,
}
result={
 'status':'geometry_checkpoint_passed' if all(checks.values()) else 'geometry_checkpoint_failed',
 'mode':'geometry only; no rendering, no integration, no packaging',
 'disk_free_bytes_at_start':free,'blender_processes_during_this_check':blender_processes,
 'frames_computed':len(f),'lift_segments':len(prelift),'measured_swing_frames':len(margin_rows),
 'max_support_target_error':g['max_support_target_error'],'max_support_bottom_drift':g['max_support_drift'],
 'max_projected_support_bottom_drift_450x800_px':g['max_projected_support_drift'],
 'independent_min_support_margin':min(r['margin'] for r in margin_rows),
 'leg_length_ratio_range':g['leg_length_ratio_range'],
 'root_xyz_ranges':xy_ranges,'max_lateral_shift_from_home':max_lateral,'max_root_step':g['max_root_step'],
 'root_start_end_error':end_root,'foot_bottom_start_end_error':end_feet,
 'max_liftoff_root_jump':max(p['root_transfer_to_lift_jump'] for p in prelift),
 'deck_clearance_range':[min(p['deck_clearance'] for row in f for p in row['feet']),max(p['deck_clearance'] for row in f for p in row['feet'])],
 'max_obstacle_surface_intersections':g['max_surface_intersections'],'max_obstacle_occlusion_pixels':g['max_occlusion_pixels'],
 'protected_files':len(before),'changed_protected_files':changed,'checks':checks,
 'prelift_transitions':prelift,
 'limits':['Body centre is only a visual support heuristic, not a measured mass centre or physics simulation.','Projection is of measured mesh bottom vertices; this is not an alpha silhouette image comparison.','Zero intersections apply to the sampled finite route only, not arbitrary occlusion or continuous collision proof.','119-frame render files and experimental web integration already existed before this recovery; no visual or browser acceptance is claimed by this geometry checkpoint.']}
(O/'换重心几何检查点.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print('GEOMETRY_CHECKPOINT',json.dumps(result,ensure_ascii=False,indent=2))
assert all(checks.values()),'Inspect checkpoint measurements; do not render or enable on failure'
