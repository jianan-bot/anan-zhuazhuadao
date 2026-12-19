# -*- coding: utf-8 -*-
"""Validate the actual delivery ZIP by extracting to an isolated temporary directory.
Runs baseline Chrome assertions from file://, then checks decoded actor frames and layout scripts.
No persistent server or browser profile remains afterwards.
"""
from pathlib import Path
import tempfile,zipfile
R=Path(__file__).resolve().parents[1]
source=(R/'art/test_chrome.py').read_text()
with tempfile.TemporaryDirectory(prefix='paw-delivery-browser-') as td:
    target=Path(td)
    with zipfile.ZipFile(R/'安安的爪爪岛-动作精修本地游戏.zip') as z:
        assert z.testzip() is None
        z.extractall(target)
    source=source.replace("ROOT=Path(__file__).resolve().parents[1]",'ROOT=Path('+repr(str(target))+')')
    source=source.replace("OUT=ROOT/'验证截图';OUT.mkdir(exist_ok=True)",'OUT=Path('+repr(str(R/'验证截图/解压包浏览器'))+');OUT.mkdir(exist_ok=True)')
    source=source.replace("f'http://127.0.0.1:{server.server_port}/index.html'","(ROOT/'index.html').as_uri()")
    block='''
            await click('#treeScreen [data-back]');await click('[data-go="fish"]');await asyncio.sleep(.4)
            await click('#touchAnan');first=await js("document.querySelector('#actorAnan').src")
            await asyncio.sleep(.3)
            await check('extracted file URL decodes and advances actor',f"location.protocol==='file:' && document.querySelector('#actorAnan').naturalWidth===450 && document.querySelector('#actorAnan').src!=={json.dumps(first)} && document.querySelector('#actorAnan').dataset.action==='wave'")
            await check('extracted runtime dependencies and environment',"!!PAW_MAP_LAYOUT && !!PAW_ACTIONS && document.querySelector('#fishScreen .local-water-fx').classList.contains('active')")
            await click('#fishBack');await asyncio.sleep(.2)
            await check('extracted actions clean up',"PawActors.status().every(s=>!s.timer&&!s.loading)")
'''
    source=source.replace("            await check('loaded images'",block+"            await check('loaded images'")
    exec(compile(source,str(R/'art/test_chrome.py'),'exec'),{'__name__':'__main__','__file__':str(R/'art/test_chrome.py')})
