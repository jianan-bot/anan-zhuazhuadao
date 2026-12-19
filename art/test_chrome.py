"""Finite regression using installed Google Chrome and an isolated test profile."""
import asyncio, base64, functools, http.server, json, subprocess, tempfile, threading, time
from pathlib import Path
import websockets
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'验证截图';OUT.mkdir(exist_ok=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
async def main():
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with tempfile.TemporaryDirectory(prefix='anan-chrome-test-') as profile:
        proc=subprocess.Popen(['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','--headless=new','--no-first-run','--no-default-browser-check','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            portfile=Path(profile)/'DevToolsActivePort'
            for _ in range(100):
                if portfile.exists():break
                await asyncio.sleep(.15)
            port=portfile.read_text().splitlines()[0]
            import urllib.request
            targets=json.load(urllib.request.urlopen('http://127.0.0.1:'+port+'/json'))
            ws=await websockets.connect(targets[0]['webSocketDebuggerUrl'],max_size=20_000_000)
            idx=0;errors=[]
            async def call(method,params=None):
                nonlocal idx
                idx+=1;cur=idx
                await ws.send(json.dumps(dict(id=cur,method=method,params=params or {})))
                while True:
                    msg=json.loads(await ws.recv())
                    if msg.get('method')=='Runtime.exceptionThrown':errors.append(msg['params'])
                    if msg.get('id')==cur:
                        if 'error' in msg:raise RuntimeError(msg['error'])
                        return msg.get('result',{})
            async def js(s):
                r=await call('Runtime.evaluate',dict(expression=s,returnByValue=True,awaitPromise=True))
                if r.get('exceptionDetails'):raise RuntimeError(r['exceptionDetails'])
                return r.get('result',{}).get('value')
            async def click(selector):
                point=await js(f"(()=>{{let e=document.querySelector({json.dumps(selector)});if(!e||e.disabled)return null;e.scrollIntoView({{block:'nearest'}});let r=e.getBoundingClientRect();let x=r.x+r.width/2,y=r.y+r.height/2;let hit=document.elementFromPoint(x,y);if(!hit||!(hit===e||e.contains(hit)))throw Error('Click blocked: '+{json.dumps(selector)});return {{x,y}}}})()")
                assert point,selector
                await call('Input.dispatchMouseEvent',dict(type='mousePressed',button='left',clickCount=1,**point))
                await call('Input.dispatchMouseEvent',dict(type='mouseReleased',button='left',clickCount=1,**point))
                await asyncio.sleep(.1)
            async def shot(name):
                await asyncio.sleep(.2)
                r=await call('Page.captureScreenshot',dict(format='png',captureBeyondViewport=False))
                (OUT/(name+'.png')).write_bytes(base64.b64decode(r['data']))
            await call('Runtime.enable');await call('Page.enable')
            await call('Page.addScriptToEvaluateOnNewDocument',dict(source="window.__nurseryOsc=0;(()=>{const C=window.AudioContext||window.webkitAudioContext;if(!C)return;const orig=C.prototype.createOscillator;C.prototype.createOscillator=function(){const n=orig.call(this),start=n.start;n.start=function(...args){if(n.type==='triangle')window.__nurseryOsc++;return start.apply(this,args)};return n}})()"))
            await call('Emulation.setDeviceMetricsOverride',dict(width=390,height=844,deviceScaleFactor=1,mobile=True))
            await call('Page.navigate',dict(url=f'http://127.0.0.1:{server.server_port}/index.html'))
            await asyncio.sleep(2)
            checks=[]
            async def check(name,expr):
                value=await js(expr);checks.append(dict(name=name,passed=bool(value),value=value));assert value,(name,value)
            music="document.querySelector('#bgmAudio')"
            await check('cover visible',"document.querySelector('.screen.show').id==='cover'")
            await check('song loads and waits for play',music+".readyState>=2 && "+music+".duration>200 && "+music+".paused && document.querySelector('[data-music=\"mountain\"]').classList.contains('active')")
            await shot('01-封面-390x844')
            await click('#playBtn');await asyncio.sleep(.8)
            await check('song starts after PLAY',music+".paused===false && "+music+".currentTime>.15")
            await shot('02-地图-390x844')
            await click('#musicBtn');await shot('09-音乐面板-390x844')
            await check('music panel fit',"document.querySelector('#musicPanel').classList.contains('open') && document.querySelector('.music-card').getBoundingClientRect().height<=innerHeight")
            await click('[data-music="nursery"]');await asyncio.sleep(.6)
            await check('nursery replaces song',music+".paused && window.__nurseryOsc>=2 && document.querySelector('[data-music=\"nursery\"]').classList.contains('active')")
            count=await js('window.__nurseryOsc');await asyncio.sleep(.75)
            await check('nursery keeps scheduling notes',f'window.__nurseryOsc>{count}')
            await click('[data-music="off"]');await asyncio.sleep(.25)
            count=await js('window.__nurseryOsc');await asyncio.sleep(.75)
            await check('off stops both',f'{music}.paused && window.__nurseryOsc==={count} && document.querySelector("[data-music=off]").classList.contains("active")')
            await click('[data-music="mountain"]');await asyncio.sleep(.5)
            await check('song can play again',music+".paused===false && "+music+".currentTime>.15")
            firstCount=await js('window.__nurseryOsc')
            await click('[data-music="nursery"]');await asyncio.sleep(.22);await click('[data-music="nursery"]');await asyncio.sleep(.22)
            await check('repeated nursery choice schedules notes and pauses song (not an overlap audio measurement)',f'window.__nurseryOsc>{firstCount} && {music}.paused && document.querySelector("[data-music=nursery]").classList.contains("active")')
            await click('#musicClose')
            await call('Page.reload');await asyncio.sleep(2)
            await check('choice persists without autoplay',"document.querySelector('[data-music=\"nursery\"]').classList.contains('active') && "+music+".paused && window.__nurseryOsc===0")
            await click('#playBtn');await asyncio.sleep(.8)
            await check('saved nursery starts on PLAY',"window.__nurseryOsc>0 && "+music+".paused")
            await click('#musicBtn');await click('[data-music="mountain"]');await click('#musicClose');await asyncio.sleep(.3)
            await click('[data-go="fish"]');await shot('03-码头-390x844')
            for tier in range(3):
                await click(f'[data-tier="{tier}"]')
                await check('tier '+str(tier),f"document.querySelector('[data-tier=\"{tier}\"]').classList.contains('active') && document.querySelectorAll('.fish').length===3")
                await click('#hintBtn');await shot('提示-'+str(tier));await click('#hintBtn')
            await click('[data-tier="0"]')
            wrong=await js("(()=>{let t=document.querySelector('#qtext').textContent;let [a,op,b]=t.split(' ');let ans=op==='+'?+a + +b:+a - +b;let e=[...document.querySelectorAll('.fish')].find(e=>+e.dataset.value!==ans);e.click();return true})()")
            await check('wrong stays on first question',"document.querySelector('#qNo').textContent==='1'")
            for n in range(10):
                await js("(()=>{let t=document.querySelector('#qtext').textContent;let [a,op,b]=t.split(' ');let ans=op==='+'?+a + +b:+a - +b;let e=[...document.querySelectorAll('.fish')].find(e=>+e.dataset.value===ans);if(!e)throw Error('No right fish');e.click()})()")
                await asyncio.sleep(.93)
            await check('10 question completion',"document.querySelector('#fishDone').classList.contains('show')")
            await shot('04-结算-390x844');await click('#fishDoneBtn')
            await click('[data-go="shop"]');await shot('05-商店-390x844')
            await check('six toys',"document.querySelectorAll('.toy').length===6")
            await click('.toy button:not(:disabled)')
            await check('purchase recorded',"JSON.parse(localStorage.getItem('zzd_fishing_art_v1')).toyOwned.length===1")
            await click('#shopScreen [data-back]');await click('[data-go="kitchen"]');await shot('06-厨房-390x844')
            await click('[data-dish="pudding"]');await asyncio.sleep(10.6)
            await check('five pets for feeding',"document.querySelectorAll('.pet-btn').length===5")
            await shot('07-喂食-390x844');await click('.pet-btn');await asyncio.sleep(1.6)
            await check('feeding persisted',"JSON.parse(localStorage.getItem('zzd_fishing_art_v1')).hearts.mengke===4")
            await click('#kitchenScreen [data-back]');await click('[data-go="tree"]');await shot('08-树屋-390x844')
            await check('five pet cards',"document.querySelectorAll('.pet-card').length===5")
            for width,height in [(320,568),(430,932)]:
                await call('Emulation.setDeviceMetricsOverride',dict(width=width,height=height,deviceScaleFactor=1,mobile=True))
                await click('#musicBtn')
                await check(f'music panel fits and no overflow {width}',"document.querySelector('#musicPanel').classList.contains('open') && document.documentElement.scrollWidth<=innerWidth && (()=>{let r=document.querySelector('.music-card').getBoundingClientRect();return r.top>=0 && r.bottom<=innerHeight})()")
                if width==320: await shot('10-音乐面板-320x568')
                await click('#musicClose')
                await click('#treeScreen [data-back]')
                for go,screen in [('kitchen','kitchenScreen'),('shop','shopScreen'),('tree','treeScreen'),('fish','fishScreen')]:
                    await click(f'[data-go="{go}"]');await shot(f'{go}-{width}x{height}')
                    await check(f'no horizontal overflow {go} {width}',"document.documentElement.scrollWidth<=innerWidth")
                    await click('#fishBack' if go=='fish' else f'#{screen} [data-back]')
                await click('[data-go="tree"]')
            await check('loaded images',"[...document.images].every(e=>e.complete && e.naturalWidth>0)")
            await check('no runtime exceptions',json.dumps(len(errors)==0))
            result=dict(checks=checks,errors=errors,browser='Installed Google Chrome, headless, isolated temporary profile',sizes=['390x844','320x568','430x932'])
            (OUT/'test-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
            print(json.dumps(result,ensure_ascii=False,indent=2))
            await ws.close()
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
            server.shutdown();server.server_close()
if __name__=='__main__':asyncio.run(main())
