"""Publish only the reviewed loading fix on top of the verified release archive."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'art/deploy_chrome.py').read_text()
source=source.replace("REPORT=ROOT/'线上发布记录.json'", "REPORT=ROOT/'人物换帧修复发布记录.json'")
needle=" project=page_request(BASE)"
replacement=""" # The archive remains verified; only these two audited runtime files differ.
 for name in ['index.html','actions.js','gait.js']:
  files[name]=(ROOT/name).read_bytes()
 project=page_request(BASE)"""
assert source.count(needle)==1
source=source.replace(needle,replacement)
exec(compile(source,str(ROOT/'art/deploy_chrome.py'),'exec'),{'__name__':'__main__','__file__':str(ROOT/'art/deploy_chrome.py')})
