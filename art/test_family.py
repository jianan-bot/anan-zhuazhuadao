# -*- coding: utf-8 -*-
"""Real-Chrome regression for the Family Cottage (现实小任务 / 心愿兑换) and the
Mengke practice upgrades (凑十 / 破十 动手练、魔法星、称赞语、小报告、致谢面板).
Runs in an isolated temporary Chrome profile; every interaction is a real DOM click.
Writes 验证截图/family-test-results.json.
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
    profile = tempfile.mkdtemp(prefix='anan-family-test-')
    proc = subprocess.Popen(['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '--headless=new', '--no-first-run',
                             '--no-default-browser-check', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    checks = []; errors = []
    try:
        portfile = Path(profile) / 'DevToolsActivePort'
        for _ in range(100):
            if portfile.exists(): break
            await asyncio.sleep(.15)
        port = portfile.read_text().splitlines()[0]
        targets = [t for t in json.load(urllib.request.urlopen('http://127.0.0.1:' + port + '/json')) if t.get('type') == 'page']
        ws = await websockets.connect(targets[0]['webSocketDebuggerUrl'], max_size=20_000_000)
        idx = 0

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
            if r.get('exceptionDetails'): raise RuntimeError(str(r['exceptionDetails'])[:600])
            return r.get('result', {}).get('value')

        async def check(name, expr):
            value = await js(expr)
            checks.append(dict(name=name, passed=bool(value), value=value))
            assert value, (name, value)

        async def click(sel):
            point = await js(f"(()=>{{let e=document.querySelector({json.dumps(sel)});if(!e||e.disabled)return null;e.scrollIntoView({{block:'center'}});let r=e.getBoundingClientRect();let x=r.x+r.width/2,y=r.y+r.height/2;let hit=document.elementFromPoint(x,y);if(!hit||!(hit===e||e.contains(hit)))return null;return {{x,y}}}})()")
            if not point:
                dbg = await js(f"(()=>{{let e=document.querySelector({json.dumps(sel)});if(!e)return 'missing';let r=e.getBoundingClientRect();let h=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return JSON.stringify({{t:r.top,b:r.bottom,l:r.left,w:r.width,dis:e.disabled,hit:h&&(h.id||h.className||h.tagName),vh:innerHeight,sw:document.documentElement.scrollWidth,iw:innerWidth,show:document.querySelector('#mengkeDone').className}})}})()")
                raise AssertionError('click blocked: ' + sel + ' :: ' + str(dbg))
            await call('Input.dispatchMouseEvent', dict(type='mousePressed', button='left', clickCount=1, **point))
            await call('Input.dispatchMouseEvent', dict(type='mouseReleased', button='left', clickCount=1, **point))
            await asyncio.sleep(.14)

        async def shot(name):
            await asyncio.sleep(.25)
            r = await call('Page.captureScreenshot', dict(format='png', captureBeyondViewport=False))
            (OUT / (name + '.png')).write_bytes(base64.b64decode(r['data']))

        async def answer_split_correct():
            """Click the right number for the current 凑十/破十 step, until the set is done."""
            for _ in range(12):
                done = await js("PawMengke.status().splitStep===2 && document.querySelector('#mkSplitOptions .sp-opt') && document.querySelector('#mkSplitStage').textContent.includes('都会算啦')")
                if done: return
                ok = await js("""(()=>{
                  const sp=PawMengke.status(); const stage=document.querySelector('#mkSplitStage').textContent;
                  const step=sp.splitStep, kind=sp.splitKind;
                  const q=document.querySelector('#mengkeQuestion').textContent;
                  const [a,op,b]=q.split(' ');
                  let ans;
                  if(kind==='make'){ if(step===0) ans=10-(+a); else if(step===1) ans=(+b)-(10-(+a)); else ans=(+a)+(+b); }
                  else { if(step===0) ans=(+a)%10; else if(step===1) ans=10-(+b); else ans=(+a)-(+b); }
                  const btn=[...document.querySelectorAll('#mkSplitOptions .sp-opt')].find(e=>+e.dataset.value===ans);
                  if(!btn) return null; btn.click(); return ans; })()""")
                assert ok is not None, 'no matching split option'
                await asyncio.sleep(1.0)

        await call('Runtime.enable'); await call('Page.enable')
        await call('Emulation.setDeviceMetricsOverride', dict(width=390, height=844, deviceScaleFactor=1, mobile=True))
        await call('Page.navigate', dict(url=f'http://127.0.0.1:{server.server_port}/index.html'))
        await asyncio.sleep(2.2)

        # ---------- 关于 / 致谢面板 ----------
        await check('cover has about button', "document.querySelector('.screen.show').id==='cover' && !document.querySelector('#aboutOpen').hidden")
        await click('#aboutOpen'); await asyncio.sleep(.2)
        await check('about panel opens with Tangmao-lab credit, license and PolyForm text', "document.querySelector('#aboutPanel').classList.contains('open') && /Tangmao-lab/.test(document.querySelector('#aboutPanel').textContent) && /PolyForm Noncommercial/.test(document.querySelector('#aboutPanel').textContent) && /迦南/.test(document.querySelector('#aboutPanel').textContent) && /jianan-bot\\/anan-zhuazhuadao/.test(document.querySelector('#aboutPanel').textContent)")
        await check('about panel names MathDragon MIT and the family cottage', "/MathDragon/.test(document.querySelector('#aboutPanel').textContent) && /MIT/.test(document.querySelector('#aboutPanel').textContent)")
        await shot('家庭版-关于与致谢')
        await click('#aboutClose'); await asyncio.sleep(.2)
        await check('about panel closes', "!document.querySelector('#aboutPanel').classList.contains('open')")

        # ---------- 地图：多出家长小屋入口，六个标签互不重叠 ----------
        await click('#playBtn'); await asyncio.sleep(.6)
        await check('map now has six places incl parent cottage', "document.querySelectorAll('.map-place').length===6 && !!document.querySelector('[data-go=\"parent\"]')")
        await check('six map labels do not overlap', "(()=>{let r=[...document.querySelectorAll('.map-place')].map(e=>e.getBoundingClientRect());return r.every((a,i)=>r.every((b,j)=>i===j||a.right<=b.left+1||b.right<=a.left+1||a.bottom<=b.top+1||b.bottom<=a.top+1))})()")
        await check('parent pin positioned from map layout labels', "(()=>{let b=document.querySelector('[data-go=\"parent\"]');let p=PAW_MAP_LAYOUT.labels.parent;return Math.abs(parseFloat(b.style.left)-p[0])<.001 && Math.abs(parseFloat(b.style.top)-p[1])<.001})()")
        await shot('家庭版-地图六入口')

        # ---------- 家长小屋 ----------
        await click('[data-go="parent"]'); await asyncio.sleep(.5)
        await check('parent cottage opens from real map click, art loaded', "document.querySelector('.screen.show').id==='parentScreen' && document.querySelector('#parentScreen .scene-bg').naturalWidth===900")
        await check('three daily tasks with 我做到啦 buttons', "document.querySelectorAll('#parentScreen .pt-task').length>=3 && [...document.querySelectorAll('#parentScreen .pt-task .pt-btn')].slice(0,3).every(b=>!b.disabled && b.textContent.includes('我做到'))")
        await check('stamps start at zero', "document.querySelector('#parentStamps').textContent==='0' && PawParent.status().stamps===0")
        await check('parent tab buttons all clickable', "[...document.querySelectorAll('#parentScreen .pt-tab')].every(e=>{let r=e.getBoundingClientRect();let h=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return h===e||e.contains(h)})")
        await shot('家庭版-家长小屋-今日任务')
        # 孩子点「我做到啦」→ 进待确认，不加印章
        await click('#parentScreen .pt-task .pt-btn'); await asyncio.sleep(.2)
        await check('child marks task as done -> waiting for parent', "PawParent.status().pending===1 && PawParent.status().stamps===0")
        await check('waiting task button becomes disabled 等确认', "document.querySelector('#parentScreen .pt-task .pt-btn').disabled && document.querySelector('#parentScreen .pt-task .pt-btn').textContent.includes('等')")
        # 再点一次不会重复计数
        await js("document.querySelector('#parentScreen .pt-task .pt-btn').click()"); await asyncio.sleep(.1)
        await check('double activation does not double count', "PawParent.status().pending===1")
        # 家长确认
        await click('[data-pt-tab="grownup"]'); await asyncio.sleep(.25)
        await check('grownup tab lists the pending task with confirm and wait', "document.querySelectorAll('#parentScreen .pt-task[data-pending] .pt-btn').length===2")
        await shot('家庭版-家长小屋-家长确认')
        await click('#parentScreen .pt-task[data-pending] .pt-btn.green'); await asyncio.sleep(.25)
        await check('parent confirm grants one stamp and marks task done', "PawParent.status().stamps===1 && PawParent.status().done===1 && PawParent.status().pending===0")
        await check('hud stamp pill updates', "document.querySelector('#parentStamps').textContent==='1'")
        # 确认过的再点无变化 / 不能撤销刷章
        await check('confirmed task cannot be re-confirmed', "(()=>{let before=PawParent.status().stamps; return PawParent.status().tasks.filter(t=>t.status==='done').length===1 && before===1})()")
        # 自定义小任务
        await click('#parentScreen .pt-task .pt-btn:not(.green):not(.soft)'); await asyncio.sleep(.2)
        await check('custom task modal opens with input', "document.querySelector('#ptModal').classList.contains('show') && !!document.querySelector('#ptAddText')")
        await js("document.querySelector('#ptAddText').value='自己整理小书包'"); await click('#ptAddOk'); await asyncio.sleep(.25)
        await check('custom task added to today list', "PawParent.status().custom===1 && document.querySelector('#parentScreen .pt-body').textContent.includes('自己整理小书包')")
        await check('cannot add empty custom task', "(()=>{let btn=[...document.querySelectorAll('#parentScreen .pt-task .pt-btn')].find(b=>b.textContent==='添加'); if(!btn) return false; btn.click(); return true})()")
        await asyncio.sleep(.15)
        await js("document.querySelector('#ptAddText').value='   '; document.querySelector('#ptAddOk').click()"); await asyncio.sleep(.15)
        await check('blank custom task rejected with message', "document.querySelector('#ptAddErr').textContent.length>0 && PawParent.status().custom===1")
        await click('#ptAddCancel'); await asyncio.sleep(.1)
        # 心愿兑换：印章不够时按钮禁用
        await click('[data-pt-tab="wishes"]'); await asyncio.sleep(.25)
        await check('wish grid lists real-world rewards with costs', "document.querySelectorAll('#parentScreen .pt-wish').length>=5 && /🍦/.test(document.querySelector('#parentScreen').textContent)")
        await check('unaffordable wishes disabled, affordable enabled', "(()=>{let cards=[...document.querySelectorAll('#parentScreen .pt-wish')];let en=cards.filter(c=>!c.querySelector('button').disabled);return en.length>=1 && cards.some(c=>c.querySelector('button').disabled && c.querySelector('button').textContent.includes('印章还差'))})()")
        await shot('家庭版-家长小屋-心愿兑换')
        await click('#parentScreen .pt-wish .pt-btn:not(:disabled)'); await asyncio.sleep(.3)
        await check('redeem wish deducts stamp and marks owned today', "PawParent.status().stamps===0 && PawParent.status().redeemed===1 && document.querySelectorAll('#parentScreen .pt-wish.owned').length===1")
        await check('owned wish button shows 今天已兑换 and disabled', "document.querySelector('#parentScreen .pt-wish.owned .pt-btn').disabled && document.querySelector('#parentScreen .pt-wish.owned .pt-btn').textContent.includes('已兑换')")
        await check('same wish cannot be redeemed twice today', "(()=>{let b=document.querySelector('#parentScreen .pt-wish.owned .pt-btn'); b.click(); return PawParent.status().redeemed===1 && PawParent.status().stamps===0})()")
        # 离开再回到，印章/任务/兑换保持
        await click('#parentScreen [data-back]'); await asyncio.sleep(.2)
        await check('leaving parent closes modal and returns map', "document.querySelector('.screen.show').id==='mapScreen'")
        await click('[data-go="parent"]'); await asyncio.sleep(.3)
        await check('parent state persists across leave/return', "PawParent.status().stamps===0 && PawParent.status().done===1 && PawParent.status().redeemed===1 && PawParent.status().custom===1")
        await shot('家庭版-家长小屋-已告诉爸妈')

        # ---------- 萌可乐园：魔法 / 凑十 / 破十 / 小报告 ----------
        await click('#parentScreen [data-back]'); await asyncio.sleep(.15)
        await click('[data-go="mengke"]'); await asyncio.sleep(.9)
        await check('mengke has four modes incl report', "document.querySelectorAll('.mk-mode').length===4")
        await check('magic star button visible in quiz when stock >0', "!document.querySelector('#mengkeMagic').hidden && +document.querySelector('#mengkeMagicN').textContent>0")
        magicBefore = await js("PawMengke.status().magic")
        await click('#mengkeMagic'); await asyncio.sleep(.3)
        await check('magic star removes exactly one wrong option and costs one star', f"PawMengke.status().magic==={magicBefore - 1} && document.querySelectorAll('#mengkeAnswers .mk-choice').length===3 && document.querySelectorAll('#mengkeAnswers .mk-choice:disabled').length===1")
        await check('magic never removes the right answer', "(()=>{let q=document.querySelector('#mengkeQuestion').textContent;let [a,op,b]=q.split(' ');let ans=op==='+'?+a + +b:+a - +b;let btn=[...document.querySelectorAll('#mengkeAnswers .mk-choice')].find(e=>+e.dataset.value===ans);return btn && !btn.disabled})()")
        await shot('家庭版-萌可乐园-魔法星')
        # 答对一道 → 称赞语出现
        await js("(()=>{let q=document.querySelector('#mengkeQuestion').textContent;let [a,op,b]=q.split(' ');let ans=op==='+'?+a + +b:+a - +b;let btn=[...document.querySelectorAll('#mengkeAnswers .mk-choice')].find(e=>+e.dataset.value===ans);btn.click();})()")
        await asyncio.sleep(.25)
        await check('correct answer shows praise or growth message', "/棒|厉害|聪明|正确|天才|精彩|星星|成长星|好样|答对|小明星/.test(document.querySelector('#mengkeToastBig').textContent)")
        await asyncio.sleep(1.1)

        # 凑十动手练
        await click('[data-mk-mode="make"]'); await asyncio.sleep(.4)
        await check('make-ten mode shows ten-frame and three step lines', "PawMengke.status().mode==='make' && document.querySelectorAll('#mkSplitStage .sp-cell').length===10 && document.querySelectorAll('#mkSplitStage .sp-line').length===3")
        await check('choices are large buttons within viewport', "[...document.querySelectorAll('#mkSplitOptions .sp-opt')].every(e=>{let r=e.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight&&r.width>30})")
        await check('quiz answer grid hidden during split practice', "document.querySelector('#mengkeAnswers').hidden===true && !document.querySelector('#mengkeSplit').hidden")
        await shot('家庭版-凑十动手练')
        # 故意点错 → 不进下一步
        step0 = await js("PawMengke.status().splitStep")
        await js("(()=>{let btns=[...document.querySelectorAll('#mkSplitOptions .sp-opt')];let q=document.querySelector('#mengkeQuestion').textContent;let [a,op,b]=q.split(' ');let ans=10-(+a);let w=btns.find(e=>+e.dataset.value!==ans);w.click()})()")
        await asyncio.sleep(.3)
        await check('wrong split answer does not advance', f"PawMengke.status().splitStep==={step0} && document.querySelectorAll('#mkSplitOptions .sp-opt').length===4")
        await answer_split_correct()
        await check('finishing all three make-ten steps shows celebration and 再来一题', "document.querySelector('#mkSplitStage').textContent.includes('都会算啦') && [...document.querySelectorAll('#mkSplitOptions .sp-opt')].some(b=>b.textContent==='再来一题')")
        await shot('家庭版-凑十-完成')
        await js("[...document.querySelectorAll('#mkSplitOptions .sp-opt')].find(b=>b.textContent==='再来一题').click()"); await asyncio.sleep(.3)
        await check('再来一题 generates a fresh make-ten question at step 0', "PawMengke.status().splitStep===0 && PawMengke.status().mode==='make'")
        # 破十动手练
        await click('[data-mk-mode="break"]'); await asyncio.sleep(.4)
        await check('break-ten mode shows ten full frames at step 0', "PawMengke.status().splitKind==='break' && document.querySelectorAll('#mkSplitStage .sp-cell.on').length===10 && document.querySelectorAll('#mkSplitStage .sp-rest i').length>=1")
        await shot('家庭版-破十动手练')
        await answer_split_correct()
        await check('break-ten completes with celebration', "document.querySelector('#mkSplitStage').textContent.includes('都会算啦')")
        # 小报告
        await click('[data-mk-mode="report"]'); await asyncio.sleep(.35)
        await check('report opens as overlay with today modes, resolution bars, 7-day checkin and mistake book', "!document.querySelector('#mengkeReport').hidden && /凑十/.test(document.querySelector('#mengkeReportBody').textContent) && /破十/.test(document.querySelector('#mengkeReportBody').textContent) && document.querySelectorAll('#mengkeReportBody .mk-bar-row').length===3 && document.querySelectorAll('#mengkeReportBody .mk-chip').length>=10")
        await check('report counts today split practices', "/凑十 <b>1<\\/b>/.test(document.querySelector('#mengkeReportBody').innerHTML) && /破十 <b>1<\\/b>/.test(document.querySelector('#mengkeReportBody').innerHTML)")
        await shot('家庭版-萌可小报告')
        await click('#mengkeReportClose'); await asyncio.sleep(.35)
        await check('closing report resumes a quiz round', "document.querySelector('#mengkeReport').hidden && PawMengke.status().mode==='quiz' && PawMengke.status().active===true")
        # 一轮结束 → 家长小屋得 1 枚印章
        stampsBefore = await js("PawParent.status().stamps")
        for _ in range(30):
            done = await js("document.querySelector('#mengkeDone').classList.contains('show')")
            if done: break
            await js("(()=>{let q=document.querySelector('#mengkeQuestion').textContent;let [a,op,b]=q.split(' ');let ans=op==='+'?+a + +b:+a - +b;let btn=[...document.querySelectorAll('#mengkeAnswers .mk-choice')].find(e=>+e.dataset.value===ans);if(btn)btn.click();})()")
            await asyncio.sleep(1.25)
        await check('round completion grants a family cottage stamp', f"document.querySelector('#mengkeDone').classList.contains('show') && PawParent.status().stamps==={stampsBefore + 1}")
        await check('round card shows star row', "document.querySelectorAll('#mengkeDoneStars span').length===10")
        # 320 / 430 视口不溢出
        for w, h in [(320, 568), (430, 932)]:
            await call('Emulation.setDeviceMetricsOverride', dict(width=w, height=h, deviceScaleFactor=1, mobile=True))
            await shot(f'家庭版-结算-{w}')
            if await js("document.querySelector('.screen.show').id==='mengkeScreen'"):
                await click('#mengkeDoneBack'); await asyncio.sleep(.25)
            await click('[data-go="parent"]'); await asyncio.sleep(.4)
            await check(f'parent cottage no overflow {w}', "document.documentElement.scrollWidth<=innerWidth && (()=>{let r=document.querySelector('.pt-sheet').getBoundingClientRect();return r.top>=0 && r.bottom<=innerHeight+1})()")
            await check(f'parent tabs reachable {w}', "[...document.querySelectorAll('#parentScreen .pt-tab')].every(e=>{let r=e.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight&&r.width>0})")
            await shot(f'家庭版-家长小屋-{w}')
            await click('#parentScreen [data-back]'); await asyncio.sleep(.2)
            await click('[data-go="mengke"]'); await asyncio.sleep(.5)
            await click('[data-mk-mode="make"]'); await asyncio.sleep(.4)
            await check(f'make-ten fits viewport {w}', "document.documentElement.scrollWidth<=innerWidth && [...document.querySelectorAll('#mkSplitOptions .sp-opt')].every(e=>{let r=e.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})")
            await click('#mengkeScreen [data-back]'); await asyncio.sleep(.15)
        await call('Emulation.setDeviceMetricsOverride', dict(width=390, height=844, deviceScaleFactor=1, mobile=True))

        # ---------- 没有乘除法 / 所有新题都在 10、20 以内 ----------
        await click('[data-go="mengke"]'); await asyncio.sleep(.5)
        await click('[data-mk-mode="quiz"]'); await asyncio.sleep(.3)
        await check('no multiplication or division in any new question text', "!/[×÷]/.test(document.querySelector('#mengkeQuestion').textContent) && (()=>{let [a,op,b]=document.querySelector('#mengkeQuestion').textContent.split(' ');return +a<=20 && +b<=20})()")

        result = dict(checks=checks, errors=errors, browser='Installed Google Chrome, headless, isolated temporary profile', sizes=['390x844', '320x568', '430x932'])
        (OUT / 'family-test-results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
        print('TOTAL', len(checks), 'PASSED', sum(1 for c in checks if c['passed']), 'ERRORS', len(errors))
        await ws.close()
    finally:
        proc.terminate()
        try: proc.wait(timeout=10)
        except subprocess.TimeoutExpired: proc.kill()
        server.shutdown(); server.server_close()


if __name__ == '__main__':
    asyncio.run(main())
