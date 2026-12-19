"""Publish the verified runtime through the existing real-Chrome session.
No browser credential databases are read. Temporary upload credentials stay in memory.
"""
from pathlib import Path
from zipfile import ZipFile
import subprocess,json,time,hashlib,mimetypes,base64,sys
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'线上发布记录.json'
ACCOUNT='a8e01a148f0cbaa55b7ad82d315f7802'
PROJECT='anan-zhuazhuadao'
BASE='/api/v4/accounts/'+ACCOUNT+'/pages/projects/'+PROJECT
API='https://api.cloudflare.com/client/v4/pages/assets/'
log={'project':PROJECT,'site':'https://'+PROJECT+'.pages.dev/','started':time.strftime('%Y-%m-%dT%H:%M:%S%z'),'stage':'initializing'}
if REPORT.exists():
 previous=json.loads(REPORT.read_text())
 if previous.get('deployment_id'):
  raise SystemExit('A deployment is already recorded; verify it before creating another.')
 if previous.get('stage')=='submitting':
  raise SystemExit('Previous submission status uncertain; inspect project deployments before retry.')
def checkpoint(stage,**fields):
 log.update(stage=stage,**fields);REPORT.write_text(json.dumps(log,ensure_ascii=False,indent=2));print(stage,flush=True)
def chrome(js):
 script='''tell application "Google Chrome"
repeat with w in windows
repeat with t in tabs of w
if URL of t contains "dash.cloudflare.com/'''+ACCOUNT+'''/pages/view/'''+PROJECT+'''" then return execute t javascript '''+json.dumps(js)+'''
end repeat
end repeat
return "TARGET_TAB_NOT_FOUND"
end tell'''
 r=subprocess.run(['osascript','-'],input=script,text=True,capture_output=True,timeout=30)
 if r.returncode:raise RuntimeError(r.stderr[:500])
 if r.stdout.strip()=='TARGET_TAB_NOT_FOUND':raise RuntimeError('Target Chrome tab not found')
 return r.stdout.strip()
def page_request(path,method='GET',form=None):
 options={'method':method,'credentials':'include','headers':{'X-Cross-Site-Security':'dash'}}
 body=''
 if form is not None:
  body='const f=new FormData();for(const [k,v] of Object.entries('+json.dumps(form)+'))f.append(k,v);o.body=f;'
 js='(()=>{window.__ananPublishResult=null;const o='+json.dumps(options)+';'+body+'fetch('+json.dumps(path)+',o).then(async r=>{const t=await r.text();let j;try{j=JSON.parse(t)}catch(e){j={success:false,errors:[{message:"Non-JSON response"}]}}window.__ananPublishResult={http:r.status,data:j};}).catch(e=>window.__ananPublishResult={error:String(e)});return "started"})()'
 chrome(js)
 for _ in range(90):
  time.sleep(1)
  s=chrome('JSON.stringify(window.__ananPublishResult)')
  if s in ('null','undefined',''):continue
  chrome('delete window.__ananPublishResult; "cleared"')
  r=json.loads(s)
  if r.get('error'):raise RuntimeError(r['error'])
  if r['http']>=400 or not r['data'].get('success'):
   raise RuntimeError('Cloudflare request failed HTTP '+str(r['http'])+' '+json.dumps(r['data'].get('errors',[]))[:500])
  return r['data']['result']
 raise TimeoutError('Chrome request timed out')
def asset_request(endpoint,payload,jwt):
 config='url = "'+API+endpoint+'"\nheader = "Authorization: Bearer '+jwt+'"\nheader = "Content-Type: application/json"\n'
 # Use a pipe for request body and config via a private inherited descriptor: no token on argv/disk.
 import os
 rd,wr=os.pipe();os.write(wr,config.encode());os.close(wr)
 try:
  r=subprocess.run(['curl','--silent','--show-error','--max-time','120','--config','/dev/fd/'+str(rd),'-X','POST','--data-binary','@-','-w','\n%{http_code}'],input=json.dumps(payload,separators=(',',':')).encode(),capture_output=True,pass_fds=(rd,),timeout=135)
 finally:os.close(rd)
 if r.returncode:raise RuntimeError('Asset request transport failed: '+r.stderr.decode(errors='replace')[:250])
 raw,_,status=r.stdout.rpartition(b'\n')
 try:result=json.loads(raw)
 except Exception:raise RuntimeError('Asset API non-JSON HTTP '+status.decode(errors='replace'))
 if int(status)>=400 or not result.get('success'):
  raise RuntimeError('Asset API failed HTTP '+status.decode()+' '+json.dumps(result.get('errors',[]))[:500])
 return result.get('result')
def main():
 zpath=ROOT/'安安的爪爪岛-步态精修本地游戏.zip'
 expected='db8a6b36ab5b8dcb2d8341507fe6465919ae08d1f9a343e29f77c361ab7cc1a5'
 assert hashlib.sha256(zpath.read_bytes()).hexdigest()==expected,'Verified ZIP hash mismatch'
 files={}
 with ZipFile(zpath) as z:
  assert z.testzip() is None
  for name in z.namelist():
   if name.endswith('/'):continue
   if name in ('index.html','world.css','actions.js','gait.js','environment.js','mengke.js') or name.startswith('assets/'):
    assert '..' not in Path(name).parts
    files[name]=z.read(name)
 # Overlay the current reviewed runtime files from disk (the archived bundle keeps its provenance).
 for _name in ['index.html','world.css','actions.js','gait.js','environment.js','mengke.js']:
  files[_name]=(ROOT/_name).read_bytes()
 for _p in sorted((ROOT/'assets/mengke').rglob('*')):
  if _p.is_file(): files[str(_p.relative_to(ROOT))]=_p.read_bytes()
 assert 'gait.js' in files and 'mengke.js' in files and 'assets/山水之间.m4a' in files
 assert 'assets/mengke/math-engine.js' in files and 'assets/mengke/mengke-valley.png' in files
 assert b'gait.js' in files['index.html']
 project=page_request(BASE)
 assert project['name']==PROJECT
 prior=project.get('canonical_deployment') or {}
 manifest={};byhash={};hashes={}
 for name,data in files.items():
  digest=hashlib.md5(data).hexdigest();manifest['/'+name]=digest
  mime=mimetypes.guess_type(name)[0] or 'application/octet-stream'
  if name.endswith('.js'):mime='application/javascript'
  byhash[digest]={'key':digest,'value':base64.b64encode(data).decode(),'metadata':{'contentType':mime},'base64':True}
  hashes[name]=hashlib.sha256(data).hexdigest()
 checkpoint('verified',previous_deployment_id=prior.get('id'),previous_url=prior.get('url'),branch=project.get('production_branch','main'),file_count=len(files),runtime_bytes=sum(map(len,files.values())),zip_sha256=expected,resource_sha256=hashes)
 token=page_request(BASE+'/upload-token')['jwt']
 missing=asset_request('check-missing',{'hashes':list(byhash)},token)
 assert isinstance(missing,list),'Unexpected missing list'
 checkpoint('uploading',missing_count=len(missing),uploaded_count=0)
 batch=[];size=0;done=0
 def upload(items):
  nonlocal token,done
  for attempt in range(3):
   try:asset_request('upload',items,token);break
   except Exception:
    if attempt==2:raise
    token=page_request(BASE+'/upload-token')['jwt'];time.sleep(2)
  done+=len(items);checkpoint('uploading',uploaded_count=done)
 for h in missing:
  item=byhash[h];n=len(item['value'])
  if batch and size+n>3000000:upload(batch);batch=[];size=0
  batch.append(item);size+=n
 if batch:upload(batch)
 asset_request('upsert-hashes',{'hashes':list(byhash)},token)
 token=None
 checkpoint('submitting')
 dep=page_request(BASE+'/deployments','POST',{'manifest':json.dumps(manifest,ensure_ascii=False,separators=(',',':')),'branch':project.get('production_branch','main'),'commit_message':'Deploy verified gait refinement with music and interaction'})
 checkpoint('submitted',deployment_id=dep['id'],deployment_url=dep.get('url'),deployment_status=dep.get('latest_stage'))
 for _ in range(30):
  dep=page_request(BASE+'/deployments/'+log['deployment_id'])
  stage=dep.get('latest_stage',{})
  if stage.get('status')=='failure':raise RuntimeError('Deployment failed '+json.dumps(stage))
  if stage.get('name')=='deploy' and stage.get('status')=='success':
   checkpoint('deployed',deployment_status=stage);break
  time.sleep(3)
 else:raise TimeoutError('Deployment still pending; use recorded deployment ID')
 current=page_request(BASE)
 assert (current.get('canonical_deployment') or {}).get('id')==log['deployment_id'],'Production alias not yet current'
 checkpoint('production_confirmed')
 checks=[]
 for name in ['index.html','world.css','actions.js','gait.js','environment.js','mengke.js','assets/map-layout.js','assets/actions/runtime-manifest.js','assets/山水之间.m4a']+([n for n in files if 'trip-' in n and n.endswith('.png')][:1]):
  if name not in files:continue
  from urllib.parse import quote
  url=log['site']+('' if name=='index.html' else quote(name))+'?deploy='+log['deployment_id']
  ok=False;status=''
  for _ in range(4):
   r=subprocess.run(['curl','--silent','--show-error','--location','--max-time','45','-w','\n%{http_code}',url],capture_output=True,timeout=50)
   data,_,statusb=r.stdout.rpartition(b'\n');status=statusb.decode(errors='replace')
   ok=r.returncode==0 and status=='200' and hashlib.sha256(data).hexdigest()==hashes[name]
   if ok:break
   time.sleep(3)
  checks.append({'path':name,'status':status,'hash_match':ok})
  checkpoint('verifying_live',live_checks=checks)
  if not ok:raise RuntimeError('Live resource mismatch: '+name)
 checkpoint('live_resources_verified',live_checks=checks)
 print(json.dumps({k:log.get(k) for k in ['site','deployment_id','file_count','stage']},ensure_ascii=False))
if __name__=='__main__':
 try:main()
 except Exception as e:
  log['last_error']=str(e);REPORT.write_text(json.dumps(log,ensure_ascii=False,indent=2));print('STOP:',str(e));sys.exit(1)
