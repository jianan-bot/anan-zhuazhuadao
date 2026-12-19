# -*- coding: utf-8 -*-
"""Run all 71 retained assertions plus finite-route checks. Captures real game, not previews."""
from pathlib import Path
R=Path(__file__).resolve().parents[1]
s=(R/'art/test_actions.py').read_text()
extra=r'''
            # The preceding test injected delayed onload events; route must tolerate them too.
            await call('Emulation.setDeviceMetricsOverride',dict(width=390,height=844,deviceScaleFactor=1,mobile=True))
            await click('[data-go="fish"]');await click('#touchDog')
            # These frames are intentionally requested on interaction, and the
            # preceding case adds 1.5s to every image callback. Wait for the
            # actual decoded route state, retaining the assertion and a bound.
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if await js("document.querySelector('#actorDog').dataset.action==='trip' && PawGait.status().index>0"):break
                await asyncio.sleep(.1)
            await check('gait decoded frame and root available',"document.querySelector('#actorDog').naturalWidth===450 && document.querySelector('#actorDog').dataset.action==='trip' && PawGait.status().index>0")
            firstEpoch=await js('PawGait.status().epoch')
            await js("for(let i=0;i<20;i++)document.querySelector('#touchDog').click()")
            await check('repeated gait clicks do not restart epoch',f'PawGait.status().epoch==={firstEpoch}')
            indexBefore=await js('PawGait.status().index')
            await js("PawActors.answer(true)")
            await check('answer wag queues instead of teleporting',f"PawGait.status().pending==='wag' && PawGait.status().index>={indexBefore} && document.querySelector('#actorDog').dataset.action==='trip'")
            await call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
            paused=await js("document.querySelector('#actorDog').src")
            await asyncio.sleep(.3)
            await check('midroute reduced motion holds actual pose',f"PawGait.status().paused && !PawGait.status().timer && document.querySelector('#actorDog').src==={json.dumps(paused)}")
            await call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'no-preference'}]})
            await asyncio.sleep(.3)
            await check('resume continues from held root not home',f'PawGait.status().index>{indexBefore}')
            await click('#fishBack');await asyncio.sleep(.1)
            await check('gait screen exit invalidates route and pending',"!PawGait.busy() && !PawGait.status().timer && PawGait.status().pending===null")
            for width,height in [(320,568),(390,844),(430,932)]:
                await call('Emulation.setDeviceMetricsOverride',dict(width=width,height=height,deviceScaleFactor=1,mobile=True))
                await click('[data-go="fish"]');await click('#touchDog');await asyncio.sleep(1.4)
                await check(f'gait moving hitbox matches frame projection {width}',"(()=>{let i=document.querySelector('#actorDog'),f=PAW_GAIT.frames[+i.dataset.frame],b=document.querySelector('#touchDog');return i.dataset.action==='trip' && Math.abs(parseFloat(b.style.left)-f.hitbox[0])<.001 && Math.abs(parseFloat(b.style.top)-f.hitbox[1])<.001})()")
                await click('#touchDog')
                await check(f'gait fish still hit-testable {width}',"[...document.querySelectorAll('.fish')].every(e=>{let r=e.getBoundingClientRect(),h=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return h===e||e.contains(h)})")
                await click('#fishBack')
            await call('Emulation.setDeviceMetricsOverride',dict(width=390,height=844,deviceScaleFactor=1,mobile=True))
            await click('[data-go="fish"]');await click('#touchDog');await asyncio.sleep(1.2)
            await js("Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'))")
            await check('gait simulated hidden cancels finite path',"!PawGait.busy()&&!PawGait.status().timer")
            await js("delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))")
            await click('#touchDog')
            realframes=[];near=[];sampled=[];started=time.monotonic()
            while time.monotonic()-started<15:
                state=await js('PawGait.status()');sampled.append(state)
                cap=await call('Page.captureScreenshot',dict(format='png',captureBeyondViewport=False))
                image=Image.open(io.BytesIO(base64.b64decode(cap['data']))).convert('RGB');realframes.append(image)
                near.append(image.crop((210,320,310,440)).resize((400,480)))
                if not state['loading'] and state['phase']=='idle' and time.monotonic()-started>3:break
                await asyncio.sleep(.06)
            await check('complete measured route returns home',"!PawGait.busy() && document.querySelector('#actorDog').src.endsWith('dog-idle-00.png') && document.querySelector('#actorDog').dataset.action==='idle'")
            await check('actual capture covered approach wag return',json.dumps(all(any(v['phase']==p for v in sampled) for p in ['approach','wag','return'])))
            realframes[0].save(ROOT/'实际游戏小黑固定路线来回.gif',save_all=True,append_images=realframes[1:],duration=120,loop=0)
            near[0].save(ROOT/'实际游戏小黑步态近景.gif',save_all=True,append_images=near[1:],duration=120,loop=0)
            (OUT/'步态实际捕获状态.json').write_text(json.dumps(sampled,ensure_ascii=False,indent=2))
            await click('#fishBack')
'''
# Inject into existing harness without deleting any of its baseline assertions.
s=s.replace('source=source.replace(', 'block += '+repr(extra)+'\nsource=source.replace(',1)
s=s.replace("OUT/'action-test-results.json'","OUT/'gait-test-results.json'")
exec(compile(s,str(R/'art/test_actions.py'),'exec'),{'__name__':'__main__','__file__':str(R/'art/test_actions.py')})
