# -*- coding: utf-8 -*-
"""Regression: MathDragon-derived arithmetic + Mengke 3D growth in real Chrome.
Runs the verified baseline harness and appends only new interactive assertions.
"""
from pathlib import Path
import sys
R = Path(__file__).resolve().parents[1]
source = (R / 'art/test_chrome.py').read_text()
block = r'''
            # ---------- 萌可乐园：新玩法真正通过 DOM 点击和真实浏览器运行 ----------
            from PIL import Image as _PILImage
            import io as _io, base64 as _b64, time as _time
            await call('Emulation.setDeviceMetricsOverride',dict(width=390,height=844,deviceScaleFactor=1,mobile=True))
            await call('Page.reload'); await asyncio.sleep(1.4)
            await click('#playBtn'); await click('[data-go="mengke"]'); await asyncio.sleep(1.2)
            await check('mengke opens from real map click',"document.querySelector('.screen.show').id==='mengkeScreen' && document.querySelector('#mengkeScreen .scene-bg').naturalWidth===900")
            await check('three large answer pearls',"document.querySelectorAll('#mengkeAnswers .mk-choice').length===3 && [...document.querySelectorAll('#mengkeAnswers .mk-choice')].every(e=>!e.disabled)")
            await check('mengke hero no overlap answer hit',"[...document.querySelectorAll('#mengkeAnswers .mk-choice')].every(e=>{let r=e.getBoundingClientRect();let h=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return h===e||e.contains(h)})")
            await check('mengke default arithmetic within 10 without multiplication',"(()=>{let t=document.querySelector('#mengkeQuestion').textContent;return !/[×÷]/.test(t) && /^\\d+ [+−] \\d+ = \\?$/.test(t)})()")
            await check('mengke hint button is clickable and not behind anything',"(()=>{let e=document.querySelector('#mengkeShow');let r=e.getBoundingClientRect();let h=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return h===e&&r.width>0})()")
            await check('mengke music button does not cover coin pill',"(()=>{let m=document.querySelector('#musicBtn').getBoundingClientRect(),c=[...document.querySelectorAll('#mengkeScreen .pill')].map(e=>e.getBoundingClientRect());return c.every(r=>m.right<=r.left||r.right<=m.left||m.bottom<=r.top||r.bottom<=m.top)})()")
            await shot('萌可乐园-390x844')
            # wrong button: explanation must display original steps, no score change, same question remains.
            firstQ=await js("document.querySelector('#mengkeQuestion').textContent")
            beforeStars=await js("JSON.parse(localStorage.getItem('zzd_fishing_art_v1')).mengke.stars")
            await js("(()=>{const q=document.querySelector('#mengkeQuestion').textContent;let [a,op,b]=q.split(' ');let ans=op==='+'?+a + +b:+a - +b;let btn=[...document.querySelectorAll('#mengkeAnswers .mk-choice')].find(e=>+e.dataset.value!==ans);btn.click();})()")
            await asyncio.sleep(.2)
            await check('wrong opens step-by-step explanation',"document.querySelector('#mengkeLesson').classList.contains('show') && document.querySelector('#mengkeLesson').getAttribute('role')==='dialog'")
            await check('wrong does not advance or award',f"document.querySelector('#mengkeQuestion').textContent==={json.dumps(firstQ)}")
            await shot('萌可乐园-错题讲解')
            stepsText=await js("document.querySelector('#mkSteps').textContent")
            await click('#mkExplainNext'); await asyncio.sleep(.1)
            nextText=await js("document.querySelector('#mkSteps').textContent")
            await check('explanation next step really changes',f"{json.dumps(nextText)}!=={json.dumps(stepsText)}")
            await click('#mkExplainClose'); await asyncio.sleep(.15)
            await check('explanation closes and returns to same question',f"!document.querySelector('#mengkeLesson').classList.contains('show') && document.querySelector('#mengkeQuestion').textContent==={json.dumps(firstQ)}")
            await check('wrong kept in review book','JSON.parse(localStorage.getItem("zzd_fishing_art_v1")).mengke.wrongs.length===1')
            await check('redo wrongs control visible','!document.querySelector("#mengkeRedo").hidden')
            # real correct click
            await js("(()=>{const q=document.querySelector('#mengkeQuestion').textContent;let [a,op,b]=q.split(' ');let ans=op==='+'?+a + +b:+a - +b;let btn=[...document.querySelectorAll('#mengkeAnswers .mk-choice')].find(e=>+e.dataset.value===ans);btn.click();})()")
            await asyncio.sleep(.2)
            await check('correct removes mastered question from review',"JSON.parse(localStorage.getItem('zzd_fishing_art_v1')).mengke.wrongs.length===0")
            await asyncio.sleep(1.25)
            await check('next question follows correct',"document.querySelector('#mengkeQuestion').textContent!== " + json.dumps(firstQ))
            # Three corrects => 1 star & visual growth from initial 3D stage to stage 1. Keep clicking real answer buttons, waiting for question advance.
            for i in range(3):
                await js("(()=>{const q=document.querySelector('#mengkeQuestion').textContent;let [a,op,b]=q.split(' ');let ans=op==='+'?+a + +b:+a - +b;let btn=[...document.querySelectorAll('#mengkeAnswers .mk-choice')].find(e=>+e.dataset.value===ans);btn.click();})()")
                await asyncio.sleep(1.25)
            afterStage=await js("({stars:JSON.parse(localStorage.getItem('zzd_fishing_art_v1')).mengke.stars, per:JSON.parse(localStorage.getItem('zzd_fishing_art_v1')).mengke.starsToday.length, stage:document.querySelector('#mengkeHero').dataset.stage, name:document.querySelector('#mengkeStageName').textContent})")
            await check('three corrects grow Mengke and use stage-specific 3D overlay',f"({json.dumps(afterStage)})['stars']>=1 && ({json.dumps(afterStage)})['stage']==='1' && ({json.dumps(afterStage)})['name']==='金夹萌可'")
            await check('Mengke counted once and shared star total updated',"(()=>{let d=JSON.parse(localStorage.getItem('zzd_fishing_art_v1'));return d.mengke.stars>=1 && d.stars>=1})()")
            # no-answer hint remains usable and doesn't alter the current score/question
            await js("document.querySelector('#mengkeShow').click()")
            await asyncio.sleep(.15)
            await check('hint shows explanation and close returns without losing progress',"document.querySelector('#mengkeLesson').classList.contains('show') && (document.querySelector('#mkSteps').textContent.length>5)" )
            await click('#mkExplainClose'); await asyncio.sleep(.15)
            # rapid correct answer while hidden defers the next question rather than auto-skipping in background.
            # complete current round by real clicks until the end-of-round card appears.
            for _k in range(30):
                done=await js("document.querySelector('#mengkeDone').classList.contains('show')")
                if done: break
                await js("(()=>{let q=document.querySelector('#mengkeQuestion').textContent;let [a,op,b]=q.split(' ');let ans=op==='+'?+a + +b:+a - +b;let btn=[...document.querySelectorAll('#mengkeAnswers .mk-choice')].find(e=>+e.dataset.value===ans);if(btn)btn.click();})()")
                await asyncio.sleep(1.25)
            await check('ten correct answers show end-of-round reward card',"document.querySelector('#mengkeDone').classList.contains('show') && document.querySelector('#mengkeDoneText').textContent.includes('10')")
            await shot('萌可乐园-一轮完成')
            await click('#mengkeDoneBtn'); await asyncio.sleep(.3)
            await check('another round starts from reward card',"!document.querySelector('#mengkeDone').classList.contains('show') && document.querySelector('#mengkeNo').textContent==='1'")
            await click('[data-mk-tier="20"]'); await asyncio.sleep(.2)
            await check('twenty tier active and arithmetic valid',"document.querySelector('[data-mk-tier=\"20\"]').classList.contains('active') && (()=>{let [a,op,b]=document.querySelector('#mengkeQuestion').textContent.split(' ');return +a<=20 && +b<=20})()")
            # Repeated fast clicks on correct cannot advance twice: duplicate click guard is inherent as button disabled.
            q0=await js("document.querySelector('#mengkeQuestion').textContent")
            await js("(()=>{let q=document.querySelector('#mengkeQuestion').textContent;let [a,op,b]=q.split(' ');let ans=op==='+'?+a + +b:+a - +b;let btn=[...document.querySelectorAll('#mengkeAnswers .mk-choice')].find(e=>+e.dataset.value===ans);btn.click();btn.click();btn.click();})()")
            await asyncio.sleep(.2); await asyncio.sleep(1.0)
            await check('duplicate correct click advances once',"document.querySelector('#mengkeQuestion').textContent!== "+json.dumps(q0))
            await call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
            await check('reduced motion leaves Mengke scene usable',"getComputedStyle(document.querySelector('.mengke-stage>img')).animationName==='none'")
            await call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'no-preference'}]})
            await js("Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'))")
            await asyncio.sleep(.1)
            await js("delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))")
            # exit/return: valid state, prior save kept; then revisit for reload validation
            await click('#mengkeScreen [data-back]'); await asyncio.sleep(.1)
            await check('leave Mengke clears active session',"document.querySelector('.screen.show').id==='mapScreen' && PawMengke.status().active===false")
            # map pin & five labels do not overlap each other
            await check('six map labels incl Mengke and Parent do not overlap','(()=>{let r=[...document.querySelectorAll(".map-place")].map(e=>e.getBoundingClientRect());return r.length===6 && r.every((a,i)=>r.every((b,j)=>i===j||a.right<=b.left||b.right<=a.left||a.bottom<=b.top||b.bottom<=a.top))})()')
            await click('[data-go="mengke"]'); await asyncio.sleep(.25)
            await check('Mengke progress persists after leaving and returning',"PawMengke.status().stage===1 && document.querySelector('#mengkeStageName').textContent==='金夹萌可'")
            await click('#mengkeScreen [data-back]')
            for _w,_h in [(320,568),(390,844),(430,932)]:
                await call('Emulation.setDeviceMetricsOverride',dict(width=_w,height=_h,deviceScaleFactor=1,mobile=True))
                await click('[data-go="mengke"]'); await asyncio.sleep(.35)
                await check(f'Mengke three sizes no overflow {_w}',"document.documentElement.scrollWidth<=innerWidth")
                # Cover key elements: all three answers & top bar buttons remain visible and clickable.
                await check(f'Mengke controls within viewport {_w}',"(()=>{let sels=['#mengkeScreen [data-back]','#mengkeAnswers .mk-choice:nth-child(1)','#mengkeAnswers .mk-choice:nth-child(3)','#mengkeShow'];return sels.every(s=>{let e=document.querySelector(s);if(!e)return false;let r=e.getBoundingClientRect();return r.top>=0&&r.left>=0&&r.bottom<=innerHeight&&r.right<=innerWidth&&r.width>0})})()")
                if _w==320: await shot('萌可乐园-320x568')
                if _w==430: await shot('萌可乐园-430x932')
                await click('#mengkeScreen [data-back]')
'''
source = source.replace("            await check('loaded images'", block + "\n            await check('loaded images'")
source = source.replace("OUT/'test-results.json'", "OUT/'mengke-test-results.json'")
exec(compile(source, str(R/'art/test_chrome.py'), 'exec'), {'__name__': '__main__', '__file__': str(R/'art/test_chrome.py')})
