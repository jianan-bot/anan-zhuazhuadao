# -*- coding: utf-8 -*-
"""Read existing candidate frames only; measure temporal support drift and obstacles.
Does not enable the candidate or touch any approved runtime assets.
"""
from pathlib import Path
from PIL import Image, ImageDraw
import json, math
R=Path(__file__).resolve().parents[1];O=R/'验证截图/步态验证'
m=json.loads((O/'preview-measurements.json').read_text());fs=m['frames']
contact_error=0.;project_error=0.;support_pairs=0
for a,b in zip(fs,fs[1:]):
 for i in range(4):
  pa,pb=a['feet'][i],b['feet'][i]
  if pa['support'] and pb['support']:
   contact_error=max(contact_error,math.dist(pa['bottom_world'],pb['bottom_world']))
   project_error=max(project_error,math.dist(pa['bottom_pixel_450'],pb['bottom_pixel_450']))
   support_pairs+=1
bg=Image.open(R/'assets/actions/dock-complete-clean.png').convert('RGBA').resize((225,400))
anan=Image.open(R/'assets/actions/anan-idle-00.png').convert('RGBA').resize((225,400));bg.alpha_composite(anan)
frames=[];zoom=[]
for f in fs:
 im=Image.open(R/f['file']).convert('RGBA');assert im.size==(225,400)
 scene=bg.copy();scene.alpha_composite(im);frames.append(scene.convert('RGB'))
 crop=scene.crop((113,159,154,203)).resize((410,440),Image.Resampling.NEAREST)
 d=ImageDraw.Draw(crop);d.rectangle((0,0,410,28),fill='#fff5dc');d.text((8,8),f"{f['index']:02d} / {f['phase']} / swing {f['swing']}",fill='#24392e');zoom.append(crop.convert('RGB'))
frames[0].save(O/'候选步态全路线.gif',save_all=True,append_images=frames[1:],duration=100,loop=0)
zoom[0].save(O/'候选步态脚部放大.gif',save_all=True,append_images=zoom[1:],duration=100,loop=0)
board=Image.new('RGB',(1640,880),'#f7efdf')
for j,i in enumerate([0,2,5,10,15,20,30,49]):board.paste(zoom[i],((j%4)*410,(j//4)*440))
board.save(O/'候选步态关键姿势.png')
# Record animation discontinuity at the return to the existing runtime idle as alpha evidence.
old=Image.open(R/'assets/actions/dog-idle-00.png').convert('RGBA').resize((225,400),Image.Resampling.LANCZOS)
new=Image.open(R/fs[0]['file']).convert('RGBA')
oldbbox=old.getchannel('A').point(lambda a:255 if a>=128 else 0).getbbox()
newbbox=new.getchannel('A').point(lambda a:255 if a>=128 else 0).getbbox()
report={'candidate_frames':len(fs),'support_pairs_compared':support_pairs,'max_consecutive_support_bottom_world_drift':contact_error,'max_consecutive_support_projected_drift_450px':project_error,'support_target_error_max':m['support_target_error_max'],'deck_clearance_range':m['deck_clearance_range'],'root_y_range':m['root_y_range'],'lowres_alpha_bbox_old_idle':oldbbox,'lowres_alpha_bbox_new_rest':newbbox,'geometry_stance_stationarity_pass':contact_error<1e-5 and project_error<.001,'limitations':['Bounds/matrix measurements are not a complete evaluated-mesh obstacle/depth audit.','New rest image requires visual comparison against existing idle/wag at the same final resolution before seamless runtime use.','Preview only; not yet a user-facing game recording or an enabled feature.']}
(O/'支撑阶段连续测量.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
