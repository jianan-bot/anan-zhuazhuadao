"""Publish the verified Mengke Wonderland edition on top of the verified archive.
Uses the already logged-in real Chrome tab through DeployChrome's proven transport.
The archive remains intact; new and changed runtime files are added in memory only.
"""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'art/deploy_chrome.py').read_text()
source=source.replace("REPORT=ROOT/'线上发布记录.json'", "REPORT=ROOT/'萌可乐园发布记录.json'")
source=source.replace("'commit_message':'Deploy verified gait refinement with music and interaction'","'commit_message':'Publish Mengke Wonderland edition'")
exec(compile(source,str(ROOT/'art/deploy_chrome.py'),'exec'),{'__name__':'__main__','__file__':str(ROOT/'art/deploy_chrome.py')})
