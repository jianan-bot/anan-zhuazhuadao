# -*- coding: utf-8 -*-
"""Additional conservative support-polygon check. No rendering or asset changes.
Uses body-root + original body center as a proxy, NOT a measured physical center of mass.
This catches missing weight-transfer evidence instead of treating fixed soles as full gait validation.
"""
from pathlib import Path
import json, math
R=Path(__file__).resolve().parents[1];O=R/'验证截图/步态验证'
m=json.loads((O/'preview-measurements.json').read_text())
rows=[]
def cross(a,b,p):return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
for f in m['frames']:
 if f['swing'] is None:continue
 # Only interior swing frames are three-point support; t=1 is already on the deck.
 swing=f['feet'][f['swing']]
 if swing['deck_clearance']<=.016:continue
 supports=[p['bottom_world'][:2] for p in f['feet'] if p['support']]
 c=[f['root'][0]+math.sin(.25)*.10,f['root'][1]+math.cos(.25)*.10]
 cx=sum(p[0] for p in supports)/3;cy=sum(p[1] for p in supports)/3
 supports.sort(key=lambda p:math.atan2(p[1]-cy,p[0]-cx))
 distances=[]
 for i,a in enumerate(supports):
  b=supports[(i+1)%3];distances.append(cross(a,b,c)/math.dist(a,b))
 rows.append({'frame':f['index'],'phase':f['phase'],'swing':f['swing'],'body_center_proxy_xy':c,'support_triangle_xy':supports,'minimum_signed_margin':min(distances),'proxy_inside':min(distances)>=0})
failed=[r for r in rows if not r['proxy_inside']]
result={'assumption':'body center (local 0,.10,.56) projected to deck as a conservative visual weight-transfer proxy; not a rigid-body mass calculation','checked_swing_frames':len(rows),'outside_frames':len(failed),'worst_margin':min(r['minimum_signed_margin'] for r in rows),'rows':rows,'decision':'Do not enable before explicit weight-transfer/visual evaluation and obstacle-depth audit. Stationary support points alone are not full gait acceptance.'}
(O/'支撑多边形补充诊断.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='rows'},ensure_ascii=False,indent=2))
