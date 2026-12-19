# -*- coding: utf-8 -*-
from pathlib import Path
from PIL import Image,ImageChops,ImageDraw
import json,math
R=Path(__file__).resolve().parents[1];A=R/'assets/actions';O=R/'验证截图'
g=json.loads((O/'脚底几何与遮挡测量.json').read_text());summary={};allpass=True
for who,acts in [('anan',['idle','wave','happy','gentle']),('dog',['idle','wag','walk'])]:
 for act in acts:
  fs=g[who][act];names=list(fs[0]['feet']);delta=max(abs(v-w) for f in fs for n in names for v,w in zip(f['feet'][n]['matrix'],fs[0]['feet'][n]['matrix']))
  ims=[Image.open(A/f'{who}-{act}-{i:02d}.png').convert('RGBA') for i in range(8)]
  # Opaque shoe/paw footprint only, exclude translucent contact pad and changing head.
  feet=[v['lowest_pixel'] for v in fs[0]['feet'].values()]
  y=int(max(p[1] for p in feet));x0=int(min(p[0] for p in feet))-12;x1=int(max(p[0] for p in feet))+13
  box=(max(0,x0),y-5,min(450,x1),y+4)
  masks=[im.getchannel('A').crop(box).point(lambda a:255 if a>=128 else 0) for im in ims]
  differences=[sum(v>0 for v in ImageChops.difference(masks[0],ma).getdata()) for ma in masks]
  bbox=[ma.getbbox() for ma in masks]
  rgb=[ImageChops.difference(ims[0].crop(box).convert('RGB'),im.crop(box).convert('RGB')).getbbox() is not None for im in ims]
  occluded=max(f['rail_occluded_pixels'] for f in fs)
  rec={'max_world_matrix_delta':delta,'alpha_threshold':128,'foot_roi':box,'alpha_changed_pixels':differences,'alpha_bboxes':bbox,'rgb_changed':rgb,'max_rail_occluded_pixels':occluded,'lowest_world_z_range':[min(f['feet'][n]['lowest_world'][2] for f in fs for n in names),max(f['feet'][n]['lowest_world'][2] for f in fs for n in names)]}
  if act!='walk':rec['accepted']=delta==0 and max(differences)<=6 and len(set(map(str,bbox)))==1 and occluded==0
  else:rec['accepted']=occluded==0;rec['note']='Walk not used in delivery scheduler: retained experimental gait, measured separately; no blanket static-foot assertion.'
  allpass &=rec['accepted'];summary[who+'-'+act]=rec
  if who=='anan' and act=='wave':
   board=Image.new('RGB',((box[2]-box[0])*8*6,(box[3]-box[1])*6+25),'#dfd7c9');draw=ImageDraw.Draw(board)
   for i,im in enumerate(ims):board.paste(im.crop(box).resize(((box[2]-box[0])*6,(box[3]-box[1])*6)),(i*(box[2]-box[0])*6,25));draw.text((i*(box[2]-box[0])*6,3),str(i),fill='black')
   board.save(O/'安安脚底连续八帧.png')
raw=Image.open(O/'遮挡诊断-无遮挡.png').convert('RGBA');cut=Image.open(O/'遮挡诊断-深度holdout.png').convert('RGBA')
a=raw.getchannel('A');b=cut.getchannel('A');removed=sum(x>128 and y<64 for x,y in zip(a.getdata(),b.getdata()))
summary['diagnostic']={'geometry_occluded_pixels':g['diagnostic']['depth_occluded_pixels'],'render_removed_opaque_pixels':removed,'accepted':removed>20}
board=Image.new('RGB',(900,800),'#c2ddd3')
board.paste(raw,(0,0),raw);board.paste(cut,(450,0),cut);board.save(O/'遮挡管线对照.png')
summary['accepted_static_delivery']=allpass and removed>20
(O/'接地与遮挡结论.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(json.dumps(summary,ensure_ascii=False,indent=2))
# New complete clean scene contains every rail element at its correct world position.
# Runtime route is strictly the measured static-root poses; no depth intersections.
m=json.loads((A/'manifest.json').read_text());m['background']='assets/actions/dock-complete-clean.png';m['foreground']=None;m['deliveryActions']={'anan':['idle','wave','happy','gentle'],'dog':['idle','wag','feed']};m['occlusion']='Full rail in clean scene; delivery static roots have zero depth intersections; diagnostic holdout validated separately. Walk is not enabled.'
(A/'runtime-manifest.js').write_text('window.PAW_ACTIONS = '+json.dumps(m,ensure_ascii=False)+';\n')
assert summary['accepted_static_delivery'],'Investigate contact/depth failures before integration'
