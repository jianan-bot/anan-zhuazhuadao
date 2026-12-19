# -*- coding: utf-8 -*-
"""Gait delivery: read-only assets, recursive dependency validation, isolated extracted-file test.
python3 art/package_delivery.py [--test-extracted]
Does not render, alter gameplay, crop frames, or overwrite prior action-edition ZIPs.
"""
from pathlib import Path
from html.parser import HTMLParser
from PIL import Image, ImageDraw, ImageFont
import hashlib,json,re,sys,tempfile,zipfile,shutil,subprocess
R=Path(__file__).resolve().parents[1];O=R/'验证截图'
GAME='安安的爪爪岛-步态精修本地游戏.zip';SOURCE='安安的爪爪岛-步态精修可编辑源文件.zip'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def runtime_files(root):
 return [root/n for n in ['index.html','world.css','actions.js','environment.js','gait.js']]+sorted(p for p in (root/'assets').rglob('*') if p.is_file())
def fingerprint(root):return {str(p.relative_to(root)):sha(p) for p in runtime_files(root)}
def test_extracted():
 # Exact published assets are tested; harness files are copied only into the temporary tree.
 expected=fingerprint(R); oldzips={p.name:sha(p) for p in R.glob('*动作精修*.zip')}
 dest=O/'步态解压验收';dest.mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='paw-gait-final-extracted-') as td:
  root=Path(td)
  with zipfile.ZipFile(R/GAME) as z:
   assert z.testzip() is None;z.extractall(root)
  assert fingerprint(root)==expected
  (root/'art').mkdir(exist_ok=True)
  for name in ['test_chrome.py','test_actions.py','test_gait.py']:
   code=(R/'art'/name).read_text(encoding='utf-8')
   if name=='test_chrome.py':
    old="f'http://127.0.0.1:{server.server_port}/index.html'"
    assert code.count(old)==1
    code=code.replace(old,"(ROOT/'index.html').as_uri()")
   (root/'art'/name).write_text(code,encoding='utf-8')
  # Every baseline/action/gait assertion is unchanged. Only initial URL becomes file://.
  proc=subprocess.run([sys.executable,str(root/'art/test_gait.py')],capture_output=True,text=True,timeout=600)
  (dest/'test-run.log').write_text(proc.stdout+'\nSTDERR\n'+proc.stderr,encoding='utf-8')
  assert proc.returncode==0,proc.stdout[-3000:]+proc.stderr[-3000:]
  report=json.loads((root/'验证截图/gait-test-results.json').read_text())
  assert len(report['checks'])==86 and all(c['passed'] for c in report['checks']) and not report['errors']
  report.update({'entry_protocol':'file:','tested_archive':GAME,'runtime_sha256':expected,'assertions_modified':False,'harness_only_change':'initial navigation URL uses extracted index.html file URI'})
  (dest/'test-results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
  assert fingerprint(root)==expected
 assert fingerprint(R)==expected
 assert all(sha(R/n)==h for n,h in oldzips.items())
 print('EXTRACTED_FILE_GAIT_TEST: 86/86, errors=0; exact runtime bytes unchanged; prior ZIPs unchanged')
if '--test-extracted' in sys.argv:
 test_extracted();sys.exit(0)
# Read current accepted report before writing any new archive.
accepted=json.loads((O/'gait-test-results.json').read_text())
assert len(accepted['checks'])==86 and all(c['passed'] for c in accepted['checks']) and not accepted['errors']
oldzips={p.name:sha(p) for p in R.glob('*动作精修*.zip')}
before=fingerprint(R)
# Refresh a static preview from the accepted current-entry screenshots, not a new render.
font=lambda n:ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',n)
shots=['01-封面-390x844','02-地图-390x844','03-码头-390x844','06-厨房-390x844','05-商店-390x844','08-树屋-390x844']
board=Image.new('RGB',(1560,700),'#F5F0E5');d=ImageDraw.Draw(board)
d.text((20,14),'安安的爪爪岛 · 步态精修 · 本地实机预览',font=font(28),fill='#365149')
for i,n in enumerate(shots):
 im=Image.open(O/(n+'.png')).convert('RGB');im.thumbnail((250,550));board.paste(im,(i*260+5,100));d.text((i*260+14,65),n.split('-')[1],font=font(22),fill='#365149')
d.text((20,665),'86项通过时的Chrome模拟视口截图；非真机。小黑仅有限路线互动。',font=font(19),fill='#685F4B')
board.save(R/'六场景实机预览-步态交付.jpg',quality=94)
class Dependencies(HTMLParser):
 def __init__(self):super().__init__();self.refs=[]
 def handle_starttag(self,tag,attrs):self.refs.extend(v for k,v in attrs if k in {'src','href'} and v)
def extract_js_json(p,prefix):
 text=p.read_text(encoding='utf-8').strip();assert text.startswith(prefix)
 return json.loads(text[len(prefix):].strip().removesuffix(';'))
def dependencies(root):
 parsed=Dependencies();parsed.feed((root/'index.html').read_text(encoding='utf-8'))
 checked=set()
 def require(ref):
  if ref.startswith(('http:','https:','#','data:')):return
  p=(root/ref).resolve();assert p.is_relative_to(root.resolve()) and p.is_file(),ref;checked.add(ref)
 for ref in parsed.refs:require(ref)
 assert {'gait.js','assets/gait/manifest.js','actions.js','assets/actions/runtime-manifest.js','environment.js','assets/map-layout.js'}<=checked
 gait=json.loads((root/'assets/gait/manifest.json').read_text())
 assert gait==extract_js_json(root/'assets/gait/manifest.js','window.PAW_GAIT=')
 assert len(gait['frames'])==119 and gait['fps']==12.5
 for i,f in enumerate(gait['frames']):
  require(f['src']);assert f['src']==f'assets/gait/dog-trip-{i:03d}.png'
  with Image.open(root/f['src']) as im:assert im.size==(450,800) and im.mode=='RGBA'
 action=extract_js_json(root/'assets/actions/runtime-manifest.js','window.PAW_ACTIONS = ')
 require(action['background'])
 if action.get('foreground'):require(action['foreground'])
 for who,actions in action['characters'].items():
  for name,paths in actions.items():
   for ref in paths:
    require(ref)
    with Image.open(root/ref) as im:assert im.size==((320,320) if name=='feed' else (450,800))
 # Inline template assets are checked by their full value sets, not a regex matching ${sprite}.
 for prefix,names in [('pet',['dog','cat','duck','rabbit','mengke']),('dish',['corn','rice','noodle','pudding']),('toy',['bone','ball','ribbon','bear','kite','car']),('fish',['orange','pink'])]:
  for n in names:require(f'assets/{prefix}-{n}.png')
 # Any static CSS url must resolve; runtime JS strings are supplied by checked manifests above.
 for ref in re.findall(r'url\([\s\"\']*([^\)\"\']+)',(root/'world.css').read_text()):require(ref.strip())
 return len(checked)
assert dependencies(R)>119
assets=sorted(p for p in (R/'assets').rglob('*') if p.is_file())
assert not any(p.suffix in {'.blend','.blend1'} or 'diagnostic' in p.name.lower() for p in assets)
runtime=runtime_files(R)+[R/'使用说明.md']
reports=[O/'gait-test-results.json',O/'步态验证/换重心几何检查点.json',O/'步态验证/Checkpoint4-首尾alpha对比.json']
extracted=O/'步态解压验收/test-results.json'
if extracted.exists():
 er=json.loads(extracted.read_text());assert er['runtime_sha256']==before and len(er['checks'])==86 and all(c['passed'] for c in er['checks']);reports.append(extracted)
media=[R/n for n in ['六场景实机预览-步态交付.jpg','环境精修前后对照.jpg','视频参考与精修交付对照.jpg','实际游戏小黑固定路线来回.gif','实际游戏小黑步态近景.gif','实际游戏小黑喂食完整周期.gif']]
for p in media:assert p.is_file()
media_info=[]
for p in media:
 with Image.open(p) as im:media_info.append({'name':p.name,'bytes':p.stat().st_size,'frames':getattr(im,'n_frames',1),'sha256':sha(p)})
source=sorted(p for p in (R/'art').iterdir() if p.suffix in {'.py','.json','.blend'} and p.name!='integrate.py')
required_source={'base-dock.blend','base_scene.py','build_actions.py','build_supported_gait.py','build_gait_v2.py','audit_contact.py','check_gait_geometry_checkpoint.py','check_contact_pixels.py','test_chrome.py','test_actions.py','test_gait.py','package_delivery.py','map-anchors.json'}
assert required_source<={p.name for p in source}
result={'runtime_fingerprint':before,'resource_files':len(assets),'resource_bytes':sum(p.stat().st_size for p in assets),'gait_resource_bytes':sum(p.stat().st_size for p in (R/'assets/gait').rglob('*') if p.is_file()),'action_resource_bytes':sum(p.stat().st_size for p in (R/'assets/actions').rglob('*') if p.is_file()),'media':media_info,'packages':[],'main_browser_checks':86,'main_browser_errors':0,'extracted_browser_checks':86 if extracted.exists() else None,'extracted_browser_errors':0 if extracted.exists() else None,'prior_action_zips':oldzips}
for name,files in [(GAME,runtime+reports+media),(SOURCE,runtime+reports+media+source+[R/'执行清单.md',R/'步态执行清单.md'])]:
 files=list(dict.fromkeys(files));target=R/name
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in files:z.write(p,p.relative_to(R))
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  if name==GAME:assert not any(n.endswith(('.blend','.blend1')) or '/低清' in n or 'profile' in n for n in z.namelist())
  with tempfile.TemporaryDirectory(prefix='paw-gait-zip-audit-') as td:
   root=Path(td);z.extractall(root)
   for p in files:assert sha(root/p.relative_to(R))==sha(p),str(p)
   count=dependencies(root);assert fingerprint(root)==before
 result['packages'].append({'name':name,'bytes':target.stat().st_size,'files':len(files),'sha256':sha(target),'testzip':True,'all_entries_hash_verified':True,'resolved_dependencies':count})
assert fingerprint(R)==before and all(sha(R/n)==h for n,h in oldzips.items())
result['runtime_assets_unchanged']=True;result['prior_action_zips_unchanged']=True
(O/'步态交付包校验.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='runtime_fingerprint'},ensure_ascii=False,indent=2))
