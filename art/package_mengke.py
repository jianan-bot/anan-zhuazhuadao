# -*- coding: utf-8 -*-
"""Build and verify the Mengke Wonderland local delivery ZIP without changing prior archives."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile,time,zipfile
from html.parser import HTMLParser
from PIL import Image
R=Path(__file__).resolve().parents[1];O=R/'验证截图'
GAME='安安的爪爪岛-家庭乐园本地游戏.zip';SOURCE='安安的爪爪岛-家庭乐园可编辑源文件.zip'
EXCLUDE_EXACT={'integrate.py'}
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def runtime_files(root):
 return [root/n for n in ['index.html','world.css','actions.js','environment.js','gait.js','mengke.js','parent.js']]+sorted(p for p in (root/'assets').rglob('*') if p.is_file())
def fingerprint(root):return {str(p.relative_to(root)):sha(p) for p in runtime_files(root)}
class Deps(HTMLParser):
 def __init__(self):super().__init__();self.refs=[]
 def handle_starttag(self,tag,attrs):self.refs.extend(v for k,v in attrs if k in {'src','href','data-src'} and v)
def audit(root):
 d=Deps();d.feed((root/'index.html').read_text(encoding='utf-8'));checked=set()
 for ref in d.refs:
  if ref.startswith(('http:','https:','#','data:')):continue
  p=(root/ref).resolve();assert p.is_relative_to(root.resolve()) and p.is_file(),ref;checked.add(ref)
 for need in ['mengke.js','parent.js','assets/mengke/manifest.js','assets/mengke/math-engine.js','assets/mengke/mengke-valley.png','assets/mengke/LICENSE-MathDragon.txt','assets/parent/parent-cottage.png','assets/parent/parent-npc.png','assets/licenses/Tangmao-lab-LICENSE.txt','assets/licenses/Tangmao-lab-THIRD_PARTY_NOTICES.txt','assets/map-layout.js','gait.js','environment.js','actions.js']:
  assert (root/need).is_file(),need
 for ref in re.findall(r'url\([\s"\']*([^\)"\']+)',(root/'world.css').read_text()):
  ref=ref.strip().strip('"\'')
  if ref.startswith('data:'):continue
  p=(root/ref).resolve();assert p.is_relative_to(root.resolve()) and p.is_file(),ref;checked.add(ref)
 m=json.loads((root/'assets/mengke/manifest.json').read_text())
 assert len(m['stages'])==6 and [s['name'] for s in m['stages']]==['爱心萌可','金夹萌可','羽翼可心','甜星可心','花冠可心','公主可心']
 assert [s['need'] for s in m['stages']]==[0,1,3,6,10,15]
 for s in m['stages']:
  for ref in (s['image'],s['badge']):assert (root/ref).is_file(),ref
 with Image.open(root/'assets/mengke/mengke-valley.png') as im:assert im.size==(900,1600)
 for i in range(6):
  with Image.open(root/f'assets/mengke/mengke-scene-{i}.png') as im:assert im.size==(900,1600) and im.mode=='RGBA'
 return len(checked)
accepted=json.loads((O/'mengke-test-results.json').read_text())
assert len(accepted['checks'])>=64 and all(c['passed'] for c in accepted['checks']) and not accepted['errors']
family=json.loads((O/'family-test-results.json').read_text())
assert len(family['checks'])>=50 and all(c['passed'] for c in family['checks']) and not family['errors']
# Prior delivery archives stay byte-for-byte untouched.
prior={p.name:sha(p) for p in R.glob('*.zip') if p.name not in {GAME,SOURCE}}
before=fingerprint(R);asset_count=audit(R)
assets=sorted(p for p in (R/'assets').rglob('*') if p.is_file())
shots=[O/n for n in ['01-封面-390x844.png','02-地图-390x844.png','萌可乐园-390x844.png','萌可乐园-错题讲解.png','04-结算-390x844.png','06-厨房-390x844.png','08-树屋-390x844.png'] if (O/n).is_file()]+[O/n for n in ['家庭版-地图六入口.png','家庭版-关于与致谢.png','家庭版-家长小屋-今日任务.png','家庭版-家长小屋-心愿兑换.png','家庭版-萌可乐园-魔法星.png','家庭版-凑十动手练.png','家庭版-破十动手练.png','家庭版-萌可小报告.png'] if (O/n).is_file()]
reports=[O/'mengke-test-results.json',O/'gait-test-results.json',O/'family-test-results.json']+[(O/'步态验证'/n) for n in ['换重心几何检查点.json','Checkpoint4-首尾alpha对比.json']]
reports=[p for p in reports if p.is_file()]
media=[R/n for n in ['六场景实机预览-步态交付.jpg','环境精修前后对照.jpg'] if (R/n).is_file()]
source=sorted(p for p in (R/'art').iterdir() if p.suffix in {'.py','.json','.blend'} and p.name not in EXCLUDE_EXACT and p.name!='mengke-valley.blend1')
runtime=runtime_files(R)+[R/'使用说明.md']+shots+reports+media
info={'runtime_fingerprint':before,'runtime_files':len(runtime),'resource_files':len(assets),'asset_bytes':sum(p.stat().st_size for p in assets),'prior_zips':prior,'packages':[]}
for name,files in [(GAME,runtime),(SOURCE,runtime+source)]:
 files=list(dict.fromkeys(files));target=R/name
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in files:z.write(p,p.relative_to(R))
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  if name==GAME:assert not any(n.endswith(('.blend','.blend1')) or '/低清' in n or 'profile' in n for n in z.namelist())
  with tempfile.TemporaryDirectory(prefix='paw-mengke-zip-audit-') as td:
   root=Path(td);z.extractall(root)
   for p in files:assert sha(root/p.relative_to(R))==sha(p),str(p)
   deps=audit(root);assert fingerprint(root)==before
 info['packages'].append({'name':name,'bytes':target.stat().st_size,'files':len(files),'sha256':sha(target),'entries_hash_verified':True,'resolved_dependencies':deps})
assert fingerprint(R)==before and all(sha(R/n)==h for n,h in prior.items())
info['prior_zips_unchanged']=True
(O/'萌可交付包校验.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in info.items() if k not in ('runtime_fingerprint','prior_zips')},ensure_ascii=False,indent=2))
