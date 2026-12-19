# -*- coding: utf-8 -*-
"""Run unchanged baseline plus action tests inside its isolated Chrome/CDP harness.
The injected block uses real DOM inputs and screenshots. Hidden-state event is simulated explicitly.
"""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'art/test_chrome.py').read_text()
block=r'''
            await click('#treeScreen [data-back]')
            for width,height in [(320,568),(390,844),(430,932)]:
                await call('Emulation.setDeviceMetricsOverride',dict(width=width,height=height,deviceScaleFactor=1,mobile=True))
                await click('[data-go="fish"]'); await asyncio.sleep(.3)
                await check(f'environment active on fish only {width}',"document.querySelector('#fishScreen .local-water-fx').classList.contains('active') && !document.querySelector('#mapScreen .local-water-fx').classList.contains('active')")
                await check(f'clean background and actors loaded {width}',"document.querySelector('.fishing-bg').src.includes('dock-complete-clean') && ['actorAnan','actorDog'].every(id=>{let i=document.getElementById(id);return i.complete&&i.naturalWidth===450})")
                await click('#touchAnan'); first=await js("document.querySelector('#actorAnan').src")
                await asyncio.sleep(.3)
                await check(f'wave actual frame changes {width}',f"document.querySelector('#actorAnan').src!=={json.dumps(first)} && document.querySelector('#actorAnan').dataset.action==='wave' && document.querySelector('#actorAnan').naturalWidth===450")
                await asyncio.sleep(1)
                await check(f'wave settles to idle {width}',"document.querySelector('#actorAnan').src.endsWith('anan-idle-00.png') && PawActors.status().every(s=>!s.timer&&!s.loading)")
                await click('#touchDog');await asyncio.sleep(.2)
                await check(f'dog wag actual frame {width}',"document.querySelector('#actorDog').src.includes('dog-wag-') && +document.querySelector('#actorDog').dataset.frame>0")
                await check(f'fish hit targets unobstructed {width}',"[...document.querySelectorAll('.fish')].every(e=>{let r=e.getBoundingClientRect(),h=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return e===h||e.contains(h)})")
                await shot(f'动作接入码头-{width}x{height}')
                await click('#fishBack');await asyncio.sleep(.2)
                await check(f'screen exit cancels {width}',"PawActors.status().every(s=>!s.timer&&!s.loading&&s.playing==='false')")
            await click('[data-go="fish"]')
            await js("for(let i=0;i<30;i++)document.querySelector('#touchAnan').click()")
            await asyncio.sleep(.3)
            await check('rapid repeats only one actor timer',"PawActors.status().filter(s=>s.timer).length===1 && document.querySelector('#actorAnan').dataset.action==='wave'")
            await click('#fishBack');await click('[data-go="fish"]');await asyncio.sleep(.4)
            await check('old callbacks do not return after rapid screens',"PawActors.status().every(s=>!s.timer&&!s.loading) && document.querySelector('#actorAnan').src.endsWith('anan-idle-00.png')")
            await call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
            await click('#touchAnan');await click('#touchDog');await asyncio.sleep(.3)
            await check('reduced motion static and clickable',"PawActors.status().every(s=>!s.timer&&!s.loading) && document.querySelector('#actorDog').src.endsWith('dog-idle-00.png')")
            await call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'no-preference'}]})
            await click('#touchAnan')
            await js("Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'))")
            await asyncio.sleep(.3)
            await check('simulated hidden visibility event cancels animation',"PawActors.status().every(s=>!s.timer&&!s.loading&&s.playing==='false')")
            await js("delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))")
            # Wrong/right responses through the actual fish buttons and unchanged question arithmetic.
            await js("(()=>{let [a,op,b]=document.querySelector('#qtext').textContent.split(' ');let ans=op==='+'?+a + +b:+a - +b;[...document.querySelectorAll('.fish')].find(e=>+e.dataset.value!==ans).click()})()")
            await asyncio.sleep(.2)
            await check('wrong answer gentle pose and no question advance',"document.querySelector('#actorAnan').dataset.action==='gentle' && document.querySelector('#qNo').textContent==='1'")
            await js("(()=>{let [a,op,b]=document.querySelector('#qtext').textContent.split(' ');let ans=op==='+'?+a + +b:+a - +b;let e=[...document.querySelectorAll('.fish')].find(e=>+e.dataset.value===ans);e.click();e.click()})()")
            await asyncio.sleep(.2)
            await check('correct answer happy and wag',"document.querySelector('#actorAnan').dataset.action==='happy' && document.querySelector('#actorDog').dataset.action==='wag'")
            await asyncio.sleep(1)
            await check('duplicate correct clicks only advance once',"document.querySelector('#qNo').textContent==='2'")
            # Actual game screenshot animation, not a Blender/standalone preview.
            await call('Emulation.setDeviceMetricsOverride',dict(width=390,height=844,deviceScaleFactor=1,mobile=True))
            from PIL import Image
            import io
            captures=[]
            await click('#touchAnan');await click('#touchDog')
            for i in range(10):
                cap=await call('Page.captureScreenshot',dict(format='png',captureBeyondViewport=False))
                captures.append(Image.open(io.BytesIO(base64.b64decode(cap['data']))).convert('RGB'))
                await asyncio.sleep(.09)
            captures[0].save(ROOT/'实际游戏码头动作.gif',save_all=True,append_images=captures[1:],duration=130,loop=0)
            await click('#fishBack');await click('[data-go="kitchen"]');await click('[data-dish="corn"]');await asyncio.sleep(10.5)
            before=await js("JSON.parse(localStorage.getItem('zzd_fishing_art_v1')).gifts.dog.length")
            await js("let b=document.querySelector('.pet-btn');b.click();b.click();b.click()")
            await asyncio.sleep(.2)
            await check('dog feeding actual animated closeup',"document.querySelector('#feedActor').src.includes('dog-feed-') && +document.querySelector('#feedActor').dataset.frame>0 && document.querySelector('#feedActor').naturalWidth===320")
            await check('feed duplicate reward guarded',f"JSON.parse(localStorage.getItem('zzd_fishing_art_v1')).gifts.dog.length==={before+1}")
            captures=[]
            for i in range(4):
                cap=await call('Page.captureScreenshot',dict(format='png',captureBeyondViewport=False));captures.append(Image.open(io.BytesIO(base64.b64decode(cap['data']))).convert('RGB'));await asyncio.sleep(.09)
            await click('#cookClose');await asyncio.sleep(.2)
            captures[0].save(ROOT/'实际游戏小黑喂食.gif',save_all=True,append_images=captures[1:],duration=130,loop=0)
            await check('close dialog cancels feeding',"PawActors.status().every(s=>s.name!=='feed') && !document.querySelector('#cookOverlay').classList.contains('show')")
            await click('[data-dish="corn"]');await asyncio.sleep(1)
            await check('old feed close cannot close new cooking dialog',"document.querySelector('#cookOverlay').classList.contains('show') && document.querySelector('#cookTitle').textContent==='正在做饭…'")
            await click('#cookClose')
            # Capture complete natural feed cycle separately; no gameplay duration changes.
            await click('[data-dish="corn"]');await asyncio.sleep(10.5)
            await click('.pet-btn')
            fullfeed=[]
            for i in range(11):
                cap=await call('Page.captureScreenshot',dict(format='png',captureBeyondViewport=False))
                fullfeed.append(Image.open(io.BytesIO(base64.b64decode(cap['data']))).convert('RGB'))
                await asyncio.sleep(.075)
            fullfeed[0].save(ROOT/'实际游戏小黑喂食完整周期.gif',save_all=True,append_images=fullfeed[1:],duration=110,loop=0)
            await asyncio.sleep(.5)
            # Direct file:// navigation exercises classic JS manifest (no fetch/CORS server dependency).
            await call('Page.navigate',dict(url=(ROOT/'index.html').as_uri()));await asyncio.sleep(2)
            await click('#playBtn');await click('[data-go="fish"]');await asyncio.sleep(.4)
            await click('#touchAnan');await asyncio.sleep(.25)
            await check('file URL plays decoded action frame without fetch',"location.protocol==='file:' && document.querySelector('#actorAnan').naturalWidth===450 && document.querySelector('#actorAnan').dataset.action==='wave' && +document.querySelector('#actorAnan').dataset.frame>0")
            await click('#fishBack')
            await check('map labels use projection plus documented offsets',"[...document.querySelectorAll('.map-place')].every(b=>{let p=PAW_MAP_LAYOUT.labels[b.dataset.go];return Math.abs(parseFloat(b.style.left)-p[0])<.001&&Math.abs(parseFloat(b.style.top)-p[1])<.001})")
            await check('map labels do not overlap each other',"(()=>{let r=[...document.querySelectorAll('.map-place')].map(e=>e.getBoundingClientRect());return r.every((a,i)=>r.every((b,j)=>i===j||a.right<=b.left||b.right<=a.left||a.bottom<=b.top||b.bottom<=a.top))})()")
            await call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
            await asyncio.sleep(.2)
            await check('water effects reduced motion stops CSS animation',"[...document.querySelectorAll('.local-water-fx')].every(e=>!e.classList.contains('active')) && [...document.querySelectorAll('.local-water-fx i')].every(e=>getComputedStyle(e).animationName==='none')")
            await call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'no-preference'}]})
            await js("Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'))")
            await check('water effects hidden lifecycle',"document.querySelectorAll('.local-water-fx.active').length===0")
            await js("delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))")
            # Delay actual Image onload notification on a fresh file navigation to exercise epoch cancellation.
            await call('Page.addScriptToEvaluateOnNewDocument',dict(source="(()=>{const Native=window.Image;window.Image=function(...args){let i=new Native(...args),handler=null;Object.defineProperty(i,'onload',{get(){return handler},set(fn){handler=fn;i.addEventListener('load',()=>setTimeout(()=>fn.call(i),1500),{once:true})}});return i}})()"))
            await call('Page.reload');await asyncio.sleep(.4)
            await click('#playBtn');await click('[data-go="fish"]');await click('#touchAnan');await click('#fishBack')
            await asyncio.sleep(2)
            await check('delayed image load callback discarded after exit',"document.querySelector('.screen.show').id==='mapScreen' && PawActors.status().every(s=>!s.timer&&!s.loading&&s.action==='idle')")
'''
source=source.replace("            await check('loaded images'",block+"            await check('loaded images'")
source=source.replace("OUT/'test-results.json'","OUT/'action-test-results.json'")
exec(compile(source,str(ROOT/'art/test_chrome.py'),'exec'),{'__name__':'__main__','__file__':str(ROOT/'art/test_chrome.py')})
