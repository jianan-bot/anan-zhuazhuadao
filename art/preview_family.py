# -*- coding: utf-8 -*-
"""Screenshot + overlap probe for the new Family Cottage and Mengke practice modes.
Uses the installed Google Chrome with an isolated temporary profile (real DOM clicks).
"""
import asyncio, base64, functools, http.server, json, subprocess, tempfile, threading, urllib.request
from pathlib import Path
import websockets

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '验证截图'; OUT.mkdir(exist_ok=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass


async def main():
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    profile = tempfile.mkdtemp(prefix='anan-family-preview-')
    proc = subprocess.Popen(['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '--headless=new', '--no-first-run',
                             '--no-default-browser-check', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        portfile = Path(profile) / 'DevToolsActivePort'
        for _ in range(100):
            if portfile.exists(): break
            await asyncio.sleep(.15)
        port = portfile.read_text().splitlines()[0]
        targets = [t for t in json.load(urllib.request.urlopen('http://127.0.0.1:' + port + '/json')) if t.get('type') == 'page']
        ws = await websockets.connect(targets[0]['webSocketDebuggerUrl'], max_size=20_000_000)
        idx = 0
        errors = []

        async def call(method, params=None):
            nonlocal idx
            idx += 1; cur = idx
            await ws.send(json.dumps(dict(id=cur, method=method, params=params or {})))
            while True:
                msg = json.loads(await ws.recv())
                if msg.get('method') == 'Runtime.exceptionThrown':
                    errors.append(msg['params']['exceptionDetails'])
                if msg.get('id') == cur:
                    if 'error' in msg: raise RuntimeError(msg['error'])
                    return msg.get('result', {})

        async def js(s):
            r = await call('Runtime.evaluate', dict(expression=s, returnByValue=True, awaitPromise=True))
            if r.get('exceptionDetails'): raise RuntimeError(r['exceptionDetails'])
            return r.get('result', {}).get('value')

        async def click(sel):
            point = await js(f"(()=>{{let e=document.querySelector({json.dumps(sel)});if(!e||e.disabled)return null;e.scrollIntoView({{block:'nearest'}});let r=e.getBoundingClientRect();let x=r.x+r.width/2,y=r.y+r.height/2;let hit=document.elementFromPoint(x,y);if(!hit||!(hit===e||e.contains(hit)))return null;return {{x,y}}}})()")
            if not point:
                raise RuntimeError('click blocked ' + sel)
            await call('Input.dispatchMouseEvent', dict(type='mousePressed', button='left', clickCount=1, **point))
            await call('Input.dispatchMouseEvent', dict(type='mouseReleased', button='left', clickCount=1, **point))
            await asyncio.sleep(.12)

        async def shot(name):
            await asyncio.sleep(.3)
            r = await call('Page.captureScreenshot', dict(format='png', captureBeyondViewport=False))
            (OUT / (name + '.png')).write_bytes(base64.b64decode(r['data']))

        await call('Runtime.enable'); await call('Page.enable')
        await call('Emulation.setDeviceMetricsOverride', dict(width=390, height=844, deviceScaleFactor=1, mobile=True))
        await call('Page.navigate', dict(url=f'http://127.0.0.1:{server.server_port}/index.html'))
        await asyncio.sleep(2.2)

        await click('#playBtn'); await asyncio.sleep(.5)
        await shot('家庭版-地图六入口')
        # 地图六入口互不重叠
        overlap = await js("(()=>{let r=[...document.querySelectorAll('.map-place')].map(e=>e.getBoundingClientRect());return r.every((a,i)=>r.every((b,j)=>i===j||a.right<=b.left+1||b.right<=a.left+1||a.bottom<=b.top+1||b.bottom<=a.top+1))})()")
        print('map labels non-overlap:', overlap)
        print('parent label:', await js("(()=>{let e=document.querySelector('[data-go=\"parent\"]');let r=e.getBoundingClientRect();return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)}})()"))

        # 家长小屋
        await click('[data-go="parent"]'); await asyncio.sleep(.6)
        await shot('家庭版-家长小屋-今日任务')
        print('parent active:', await js("document.querySelector('.screen.show').id"))
        # 我做到啦 → 待确认
        await js("document.querySelector('#parentScreen .pt-task .pt-btn').click()"); await asyncio.sleep(.25)
        await shot('家庭版-家长小屋-已告诉爸妈')
        # 家长确认 tab
        await click('[data-pt-tab="grownup"]'); await asyncio.sleep(.3)
        await shot('家庭版-家长小屋-家长确认')
        await click('#parentScreen .pt-task .pt-btn.green'); await asyncio.sleep(.3)
        print('stamps after confirm:', await js("PawParent.status().stamps"))
        # 心愿兑换
        await click('[data-pt-tab="wishes"]'); await asyncio.sleep(.3)
        await shot('家庭版-家长小屋-心愿兑换')
        # 兑换一个 1 印章心愿
        await js("(()=>{let b=[...document.querySelectorAll('#parentScreen .pt-wish .pt-btn')].find(e=>!e.disabled);if(b)b.click()})()"); await asyncio.sleep(.3)
        print('stamps after wish:', await js("PawParent.status().stamps"), 'redeemed:', await js("PawParent.status().redeemed"))

        # 回地图 → 萌可乐园
        await click('#parentScreen [data-back]'); await asyncio.sleep(.2)
        await click('[data-go="mengke"]'); await asyncio.sleep(1.0)
        await shot('家庭版-萌可乐园-答一答')
        # 魔法按钮
        print('magic:', await js("PawMengke.status().magic"), 'hidden:', await js("document.querySelector('#mengkeMagic').hidden"))
        await click('#mengkeMagic'); await asyncio.sleep(.35)
        await shot('家庭版-萌可乐园-魔法星')
        print('magic after use:', await js("PawMengke.status().magic"), 'disabled choices:', await js("document.querySelectorAll('#mengkeAnswers .mk-choice:disabled').length"))
        # 凑十
        await click('[data-mk-mode="make"]'); await asyncio.sleep(.4)
        await shot('家庭版-凑十动手练')
        print('split:', await js("PawMengke.status().mode"), await js("document.querySelector('#mkSplitStage').innerText.slice(0,80)"))
        # 破十
        await click('[data-mk-mode="break"]'); await asyncio.sleep(.4)
        await shot('家庭版-破十动手练')
        print('split stage:', await js("PawMengke.status().splitKind"), await js("document.querySelector('#mkSplitStage').innerText.slice(0,80)"))
        # 小报告
        await click('[data-mk-mode="report"]'); await asyncio.sleep(.4)
        await shot('家庭版-萌可小报告')
        print('report open:', await js("PawMengke.status().reportOpen"), 'chars:', await js("document.querySelector('#mengkeReportBody').innerText.length"))
        # 320x568 检查
        await call('Emulation.setDeviceMetricsOverride', dict(width=320, height=568, deviceScaleFactor=1, mobile=True))
        await shot('家庭版-小报告-320x568')
        print('overflow 320:', await js("document.documentElement.scrollWidth<=innerWidth"))
        await click('#mengkeReportClose'); await asyncio.sleep(.3)
        await click('[data-mk-mode="make"]'); await asyncio.sleep(.4)
        await shot('家庭版-凑十-320x568')
        print('overflow 320 make:', await js("document.documentElement.scrollWidth<=innerWidth"))
        # 报告弹层内按钮可达
        print('make option reachable:', await js("[...document.querySelectorAll('#mkSplitOptions .sp-opt')].every(e=>{let r=e.getBoundingClientRect();let h=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return r.top>=0&&r.bottom<=innerHeight&&(h===e||e.contains(h))})"))
        print('errors:', len(errors))
        if errors: print(errors[:2])
        await ws.close()
    finally:
        proc.terminate()
        try: proc.wait(timeout=10)
        except subprocess.TimeoutExpired: proc.kill()
        server.shutdown(); server.server_close()


if __name__ == '__main__':
    asyncio.run(main())
