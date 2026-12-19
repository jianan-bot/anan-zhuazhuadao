"""Publish the verified Mengke Wonderland edition on top of the verified archive.
Uses the already logged-in real Chrome tab through DeployChrome's proven transport.
The archive remains intact; new and changed runtime files are added in memory only.
"""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'art/deploy_chrome.py').read_text()
source=source.replace("REPORT=ROOT/'线上发布记录.json'", "REPORT=ROOT/'萌可乐园发布记录-跨轮成长修正.json'")
needle=" assert 'gait.js' in files and 'assets/山水之间.m4a' in files"
replacement=""" assert 'gait.js' in files and 'assets/山水之间.m4a' in files
 # Verified archive kept untouched; current Mengke edition files replace/extend it.
 for name in ['index.html','world.css','mengke.js']:
  files[name]=(ROOT/name).read_bytes()
 for p in sorted((ROOT/'assets/mengke').rglob('*')):
  if p.is_file(): files[str(p.relative_to(ROOT))]=p.read_bytes()
 assert 'mengke.js' in files and 'assets/mengke/math-engine.js' in files and 'assets/mengke/mengke-valley.png' in files"""
assert source.count(needle)==1
source=source.replace(needle,replacement)
source=source.replace("'commit_message':'Deploy verified gait refinement with music and interaction'","'commit_message':'Add Mengke Wonderland math growth, mistakes lessons, and 3D Mengke stages'")
# Verify all new entry resources online as well.
source=source.replace("'assets/actions/runtime-manifest.js','assets/山水之间.m4a']","'assets/actions/runtime-manifest.js','assets/山水之间.m4a','mengke.js','assets/mengke/math-engine.js','assets/mengke/manifest.js','assets/mengke/mengke-valley.png','assets/mengke/mengke-scene-0.png','assets/mengke/mengke-stage-5.png']")
exec(compile(source,str(ROOT/'art/deploy_chrome.py'),'exec'),{'__name__':'__main__','__file__':str(ROOT/'art/deploy_chrome.py')})
