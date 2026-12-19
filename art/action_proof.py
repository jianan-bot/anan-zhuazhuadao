# -*- coding: utf-8 -*-
"""Non-rendering milestone audit; preserves all source PNGs and their fixed canvases.
Run: python3 art/action_proof.py. Uses only Pillow and the exported manifest.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageChops
import json, hashlib
R=Path(__file__).resolve().parents[1];A=R/'assets/actions';O=R/'验证截图';O.mkdir(exist_ok=True)
m=json.loads((A/'manifest.json').read_text());frames=[];checks=[]
def check(name,passed,detail):
    checks.append(dict(name=name,passed=bool(passed),detail=detail))
def load(path):
    with Image.open(path) as im:return im.convert('RGBA')
clean=load(A/'dock-clean.png');front=load(A/'dock-front.png')
check('clean_and_front_same_canvas',clean.size==front.size,{'clean':clean.size,'front':front.size})
check('clean_is_opaque',clean.getchannel('A').getextrema()==(255,255),clean.getchannel('A').getextrema())
check('front_has_transparent_margin_and_visible_posts',front.getchannel('A').getextrema()==(0,255),front.getchannel('A').getbbox())
report={}
for who,actions in m['characters'].items():
    report[who]={}
    for action,paths in actions.items():
        ims=[load(R/p) for p in paths];expected=(320,320) if action=='feed' else (450,800)
        hashes=[hashlib.sha256(im.tobytes()).hexdigest() for im in ims]
        bboxes=[im.getchannel('A').getbbox() for im in ims]
        check(who+'_'+action+'_fixed_canvas',all(im.size==expected for im in ims),{'canvas':expected,'frames':len(ims)})
        check(who+'_'+action+'_eight_valid_alpha_frames',len(ims)==8 and all(b and im.getchannel('A').getextrema()[0]==0 for b,im in zip(bboxes,ims)),bboxes)
        check(who+'_'+action+'_different_rendered_poses',len(set(hashes))>=4,{'unique':len(set(hashes))})
        report[who][action]={'files':paths,'alpha_bboxes':bboxes,'unique_frame_hashes':len(set(hashes))}
        # The girl stays planted: compare a strip containing just the soles/feet.
        if who=='anan':
            base=ims[0];bottom=max(b[3] for b in bboxes);box=(0,bottom-7,450,bottom)
            diffs=[ImageChops.difference(base.crop(box),im.crop(box)).convert('RGB').getbbox() for im in ims]
            report[who][action]['foot_strip_pixel_identical']=all(d is None for d in diffs)
            report[who][action]['foot_strip_y']=[bottom-7,bottom]
# Same camera composition; front is composited after actors. No scene-wide transforms.
smallclean=clean.resize((450,800),Image.Resampling.LANCZOS);smallfront=front.resize((450,800),Image.Resampling.LANCZOS)
max_overlap=0
for i in range(8):
    bg=smallclean.copy();actors=Image.new('RGBA',(450,800))
    for who,action in [('anan','wave'),('dog','walk')]:
        im=load(R/m['characters'][who][action][i]);actors.alpha_composite(im)
    overlap=ImageChops.multiply(actors.getchannel('A'),smallfront.getchannel('A'))
    max_overlap=max(max_overlap,sum(v>0 for v in overlap.getdata()))
    bg.alpha_composite(actors);bg.alpha_composite(smallfront);frames.append(bg)
frames[0].save(O/'码头分层样稿.png')
# A readable 2x2 pose board: 450x800 scene plus close-up rows, no cropped/overlapping icons.
board=Image.new('RGB',(1800,1140),'#f8ecd9');d=ImageDraw.Draw(board)
for n,i in enumerate([0,2,4,6]):
    board.paste(frames[i].convert('RGB'),(n*450,20));d.text((n*450+12,4),'WAVE + WALK / frame '+str(i),fill='#3c503b')
    dog=load(A/f'dog-feed-{i:02d}.png');board.paste(dog,(n*450+65,820),dog)
board.save(O/'动作关键姿势.jpg',quality=94)
# Transparent checkerboard inspection proves that these are not whole-background frames.
board=Image.new('RGB',(1350,800),'#eee8db')
for x in range(0,1350,25):
    for y in range(0,800,25):
        if (x//25+y//25)%2:ImageDraw.Draw(board).rectangle((x,y,x+24,y+24),fill='#d8d3c8')
for n,name in enumerate(['anan-wave-04.png','dog-walk-04.png','dock-front.png']):
    im=load(A/name).resize((450,800));board.paste(im,(n*450,0),im)
board.save(O/'固定画布与前景透明层.png')
frames[0].save(R/'码头角色动作演示.gif',save_all=True,append_images=frames[1:],duration=125,loop=0,disposal=2)
# Foot-level crop magnified without rescaling individual frames or their anchors.
close=[]
for im in frames:close.append(im.crop((140,260,315,425)).resize((525,495)))
close[0].save(R/'码头动作近景演示.gif',save_all=True,append_images=close[1:],duration=125,loop=0,disposal=2)
report.update({'checks':checks,'front_actor_overlap_pixels_max':max_overlap,'notes':['The foreground posts have no actor intersection in these conservative poses; layering alone does not prove a crossing animation.','Full scene exports were already present before recovery; this script does not invoke Blender.','Clean background excludes ANAN/XIAOHEI via explicit hide_render in build_actions.py; scene geometry is unchanged during transparent pose rendering.','Local shoulder/neck/tail/leg pivots are in build_actions.py; PNG size checks alone do not prove articulation.'],'resource_bytes':sum(p.stat().st_size for p in A.rglob('*') if p.is_file()),'png_files':len(list(A.glob('*.png')))})
(O/'第一里程碑检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps({'passed':sum(c['passed'] for c in checks),'total':len(checks),'png_files':report['png_files'],'resource_bytes':report['resource_bytes'],'front_actor_overlap_pixels_max':max_overlap,'girl_foot_strips':{k:v['foot_strip_pixel_identical'] for k,v in report['anan'].items()}},ensure_ascii=False,indent=2))
assert all(c['passed'] for c in checks)
# Offline side-by-side preview, separate from index.html and the existing gameplay/music.
html='''<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>码头第一里程碑 · 分层动作样稿</title><style>body{margin:24px;background:#f5efdf;color:#3d5146;font:16px system-ui}main{display:flex;flex-wrap:wrap;gap:20px}figure{margin:0}img{max-width:100%;height:auto}figcaption{padding:8px;max-width:430px}.stage{width:min(450px,90vw)}button{padding:10px;margin:5px}</style><h1>码头 · 分层动作样稿</h1><p>独立检查页，不修改游戏。安安右肩/头部、小黑尾巴/四肢为 Blender 局部姿势变化；相机固定。</p><button onclick="document.querySelectorAll('[data-gif]').forEach(i=>i.src=i.dataset.gif)">播放样稿</button><button onclick="document.querySelectorAll('[data-still]').forEach(i=>i.src=i.dataset.still)">静帧 / 停止</button><main><figure><img class="stage" src="验证截图/码头分层样稿.png" data-still="验证截图/码头分层样稿.png" data-gif="码头角色动作演示.gif"><figcaption>点击播放：8 帧招手＋短距交替腿姿，450×800；背景与前景来自同一相机。未接入答题。</figcaption></figure><figure><img class="stage" src="assets/actions/dock-clean.png"><figcaption>干净背景：无安安、无小黑。鱼竿与绳栏仍是静态场景物件。</figcaption></figure><figure><img width="525" src="码头动作近景演示.gif" data-gif="码头动作近景演示.gif" data-still="验证截图/码头分层样稿.png"><figcaption>同机位局部放大，非另一套动作或镜头。小黑位移仅 0.16 场景单位，不是自由行走。</figcaption></figure></main><h2>透明层与统一画布</h2><img width="1000" src="验证截图/固定画布与前景透明层.png"><p>所有码头角色帧保持 450×800；背景/前景 900×1600，同比缩小合成，不逐图裁边。前景只拆出最近两个柱身/柱帽，绳栏与柱顶木纹仍在背景。保守姿势不跨越柱子，不能据此声称验证过穿越栏杆。</p><h2>关键姿势</h2><img width="1200" src="验证截图/动作关键姿势.jpg"><p>尚未接入玩法/喂食调度、切屏与减少动态模式；其余五场景和旧交付包不属于本次里程碑。</p></html>'''
(R/'码头动作样稿.html').write_text(html)
