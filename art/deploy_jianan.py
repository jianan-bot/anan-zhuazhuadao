# -*- coding: utf-8 -*-
"""Publish the Family Cottage + Mengke practice edition on top of the verified archive.
Uses the real, logged-in Chrome tab through DeployChrome's transport; no credential DB is read.
"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / 'art/deploy_chrome.py').read_text()
source = source.replace("REPORT=ROOT/'线上发布记录.json'", "REPORT=ROOT/'迦南署名发布记录.json'")
needle = " assert 'gait.js' in files and 'mengke.js' in files and 'assets/山水之间.m4a' in files"
replacement = """ assert 'gait.js' in files and 'assets/山水之间.m4a' in files
 # Verified archive stays untouched; current edition files replace/extend it in memory only.
 for name in ['index.html','world.css','mengke.js','parent.js','environment.js','assets/map-layout.js','README.md','LICENSE']:
  files[name]=(ROOT/name).read_bytes()
 for sub in ['assets/mengke','assets/parent','assets/licenses']:
  for p in sorted((ROOT/sub).rglob('*')):
   if p.is_file(): files[str(p.relative_to(ROOT))]=p.read_bytes()
 assert 'parent.js' in files and 'assets/parent/parent-cottage.png' in files and 'assets/parent/parent-npc.png' in files
 assert 'assets/licenses/Tangmao-lab-LICENSE.txt' in files and 'assets/licenses/Tangmao-lab-THIRD_PARTY_NOTICES.txt' in files
 assert b'parent.js' in files['index.html'] and b'parentScreen' in files['index.html']
 assert b'.pt-sheet' in files['world.css'] and 'PawParent' in files['parent.js'].decode('utf-8')"""
assert source.count(needle) == 1
source = source.replace(needle, replacement)
source = source.replace("'commit_message':'Deploy verified gait refinement with music and interaction'", "'commit_message':'Credit edition: 迦南 byline, GitHub link, and optional song fallback'")
source = source.replace("'assets/actions/runtime-manifest.js','assets/山水之间.m4a']", "'assets/actions/runtime-manifest.js','assets/山水之间.m4a','parent.js','assets/parent/parent-cottage.png','assets/parent/parent-npc.png','assets/licenses/Tangmao-lab-LICENSE.txt','assets/licenses/Tangmao-lab-THIRD_PARTY_NOTICES.txt']")
exec(compile(source, str(ROOT / 'art/deploy_chrome.py'), 'exec'), {'__name__': '__main__', '__file__': str(ROOT / 'art/deploy_chrome.py')})
