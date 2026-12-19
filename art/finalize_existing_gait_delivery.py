# -*- coding: utf-8 -*-
"""Finalize already-produced gait delivery WITHOUT rebuilding either ZIP or running renders.
Reuses the successful extracted-browser report only when its full runtime fingerprint
matches the current game archive, source archive and workspace, and archive hashes match
those recorded by the original packaging pass.
"""
from pathlib import Path
from html.parser import HTMLParser
from datetime import datetime
import hashlib,json,zipfile,tempfile
R=Path(__file__).resolve().parents[1];O=R/'验证截图'
GAME='安安的爪爪岛-步态精修本地游戏.zip';SOURCE='安安的爪爪岛-步态精修可编辑源文件.zip'
def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def sha_file(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return h.hexdigest()
previous=json.loads((O/'步态交付包校验.json').read_text(encoding='utf-8'))
browser=json.loads((O/'步态解压验收/test-results.json').read_text(encoding='utf-8'))
assert browser['tested_archive']==GAME and browser['entry_protocol']=='file:'
assert browser['assertions_modified'] is False
assert len(browser['checks'])==86 and all(c['passed'] for c in browser['checks']) and browser['errors']==[]
required_checks=['midroute reduced motion holds actual pose','resume continues from held root not home','gait screen exit invalidates route and pending','complete measured route returns home','actual capture covered approach wag return']
byname={c['name']:c for c in browser['checks']}
assert all(n in byname and byname[n]['passed'] for n in required_checks)
expected=browser['runtime_sha256'];assert expected==previous['runtime_fingerprint']
class Dependencies(HTMLParser):
 def __init__(self):super().__init__();self.refs=[]
 def handle_starttag(self,tag,attrs):self.refs.extend(v for k,v in attrs if k in {'src','href'} and v)
result={'status':'passed','checked_at':datetime.now().isoformat(timespec='seconds'),'archive_policy':'Existing valid archives retained byte-for-byte; no rebuild. Final report/checkpoint are sidecar documents.', 'packages':[], 'extracted_browser':{'checks':86,'errors':0,'entry_protocol':'file:','report':'验证截图/步态解压验收/test-results.json','report_sha256':sha_file(O/'步态解压验收/test-results.json'),'reused':True,'reuse_basis':'Both archive SHA256 values equal the original packaging record; all extracted runtime paths and bytes equal successful browser report runtime_sha256.','critical_checks':required_checks},'main_browser':{'checks':86,'errors':0},'notes':['The archive source checklist is the pre-final historical snapshot; the current sidecar checklist and final report record extracted-browser acceptance.','No fresh browser run was needed: the successful extracted-file run is verified against these exact archive bytes and runtime dependencies.']}
original={p['name']:p for p in previous['packages']}
for name in [GAME,SOURCE]:
 path=R/name;digest=sha_file(path)
 assert digest==original[name]['sha256'],('Archive changed since packaging',name)
 assert path.stat().st_size==original[name]['bytes']
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None
  names=set(z.namelist());assert len(names)==len(z.namelist())
  for rel,h in expected.items():
   assert rel in names and sha_bytes(z.read(rel))==h,rel
   assert sha_file(R/rel)==h,('workspace no longer matches accepted runtime',rel)
  parsed=Dependencies();parsed.feed(z.read('index.html').decode('utf-8'))
  required={r for r in parsed.refs if not r.startswith(('http:','https:','data:','#'))}
  required.update(['gait.js','assets/gait/manifest.js','assets/gait/manifest.json','actions.js','assets/actions/runtime-manifest.js','environment.js','assets/map-layout.js'])
  assert required<=names,required-names
  gait=json.loads(z.read('assets/gait/manifest.json'))
  manifest_js=z.read('assets/gait/manifest.js').decode().strip()
  assert manifest_js.startswith('window.PAW_GAIT=')
  assert json.loads(manifest_js[len('window.PAW_GAIT='):].rstrip(';'))==gait
  assert len(gait['frames'])==119 and gait['fps']==12.5
  from PIL import Image
  import io
  for i,frame in enumerate(gait['frames']):
   ref=frame['src'];assert ref==f'assets/gait/dog-trip-{i:03d}.png' and ref in names
   with Image.open(io.BytesIO(z.read(ref))) as im:assert im.size==(450,800) and im.mode=='RGBA'
  actions=z.read('assets/actions/runtime-manifest.js').decode().strip()
  actions=json.loads(actions.split('=',1)[1].strip().rstrip(';'))
  assert actions['background'] in names
  if actions.get('foreground'):assert actions['foreground'] in names
  for who,acts in actions['characters'].items():
   for action,refs in acts.items():
    for ref in refs:
     assert ref in names
     with Image.open(io.BytesIO(z.read(ref))) as im:assert im.size==((320,320) if action=='feed' else (450,800))
  for prefix,items in [('pet',['dog','cat','duck','rabbit','mengke']),('dish',['corn','rice','noodle','pudding']),('toy',['bone','ball','ribbon','bear','kite','car']),('fish',['orange','pink'])]:
   for item in items:assert f'assets/{prefix}-{item}.png' in names
  if name==GAME:
   assert not any(n.endswith(('.blend','.blend1')) or '/低清' in n or 'profile' in n for n in names)
  else:
   for n in ['base-dock.blend','base_scene.py','build_actions.py','build_supported_gait.py','build_gait_v2.py','audit_contact.py','check_gait_geometry_checkpoint.py','check_contact_pixels.py','test_chrome.py','test_actions.py','test_gait.py','package_delivery.py','map-anchors.json']:
    assert 'art/'+n in names,n
   for n in ['map','cover','kitchen','shop','tree']:assert 'art/'+n+'.blend' in names
  # Actual extraction, followed by all entries vs source archive byte comparison.
  with tempfile.TemporaryDirectory(prefix='paw-final-retained-zip-') as td:
   target=Path(td);z.extractall(target)
   for entry in z.infolist():
    if not entry.is_dir():assert sha_file(target/entry.filename)==sha_bytes(z.read(entry.filename)),entry.filename
  result['packages'].append({'name':name,'absolute_path':str(path),'bytes':path.stat().st_size,'files':len(names),'sha256':digest,'mtime':datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec='seconds'),'testzip':True,'all_extracted_entries_hash_verified':True,'runtime_fingerprint_matches_browser':True,'entry_dependencies_present':True,'gait_frames':119,'gait_canvas':[450,800],'reused_without_rebuilding':True})
for n,h in previous['prior_action_zips'].items():assert sha_file(R/n)==h,('prior ZIP changed',n)
assets=[p for p in (R/'assets').rglob('*') if p.is_file()]
result.update({'resource_files':len(assets),'resource_bytes':sum(p.stat().st_size for p in assets),'gait_resource_bytes':sum(p.stat().st_size for p in (R/'assets/gait').rglob('*') if p.is_file()),'action_resource_bytes':sum(p.stat().st_size for p in (R/'assets/actions').rglob('*') if p.is_file()),'prior_action_zips_unchanged':True,'runtime_files_verified':len(expected),'document_mtimes':{str(p.relative_to(R)):datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec='seconds') for p in [R/'使用说明.md',R/'步态执行清单.md',R/'art/package_delivery.py',O/'步态解压验收/test-results.json']}})
# Update previous report truthfully now that extracted acceptance is proven, without touching ZIPs.
previous['extracted_browser_checks']=86;previous['extracted_browser_errors']=0
previous['final_verification_report']='验证截图/步态最终交付核验.json'
previous['extracted_browser_reuse_basis']=result['extracted_browser']['reuse_basis']
(O/'步态交付包校验.json').write_text(json.dumps(previous,ensure_ascii=False,indent=2),encoding='utf-8')
(O/'步态最终交付核验.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
lines=['# 步态精修 · 最终交付报告','','既有新版本两ZIP已完成：未重新生成有效包，未渲染、未改玩法。原动作精修ZIP原字节保留。','', '## 正式文件']
for p in result['packages']:lines.extend([f"- `{p['name']}`：{p['bytes']:,}字节，{p['files']}文件。",f"  SHA256：`{p['sha256']}`"])
lines.extend(['','## 验证',f"- 递归资源{result['resource_files']}文件，{result['resource_bytes']:,}字节；其中步态{result['gait_resource_bytes']:,}字节。",'- 两包testzip、所有条目实际临时解压后哈希比对、入口脚本/manifest/119张固定450×800帧和动态宠物/菜品/玩具依赖均通过。','- 主副本86/86、异常0；新运行ZIP解压版file://完整86/86、异常0。复用此前成功报告，但核实了该报告全部运行文件哈希与当前两包、工作副本逐一一致，且两包SHA256与最初生成记录相同。','- 解压版检查实际包含完整步态回位、中途减少动态冻结/关闭后恢复、切屏清理、三尺寸命中及延迟加载；不是只有旧33项。','','## 文档与边界','- 包内使用说明是步态版：先摇尾回应、119帧有限路线约9.52秒，不是自由行走；中途减少动态冻结，关闭后继续，离开场景复位。','- 源包内清单保留打包当时“待最终解压验收”的历史状态；以包外最新步态执行清单和本报告为最终状态。为保留已验证ZIP原字节，本次不重打包只为更新历史清单。','- Chrome模拟手机非真机，hidden模拟非OS后台；身体代理非物理质心；其他宠物静态，萌可自制。','- 真实游戏GIF覆盖完整动作阶段，120ms离散编码，非严格原速录屏。','- 本报告及验证截图/步态最终交付核验.json为包外最终验收附件。无剩余打包/验证阻塞。'])
(R/'步态精修最终交付报告.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
