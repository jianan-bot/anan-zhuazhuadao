# -*- coding: utf-8 -*-
"""Single source: projected map anchors + explicit label offsets (not camera coordinates).
The old integrate.py applied an undocumented +5 percentage-point Y offset; never run it.
This generates a classic script for file:// and a small lifecycle-scoped water effect.
"""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[1]
a=json.loads((R/'art/map-anchors.json').read_text())
# Labels occupy the open ground just below each door; fish label stays below the pier.
offsets={'mengke':[0,-5.7],'kitchen':[0,5],'shop':[0,5],'tree':[0,6],'fish':[0,5],'parent':[0,5]}
payload={'projection':a,'labelOffsets':offsets,'labels':{k:[v[0]+offsets[k][0],v[1]+offsets[k][1]] for k,v in a.items()},'backgroundFit':'fill','source':'art/map-anchors.json'}
(R/'assets/map-layout.js').write_text('window.PAW_MAP_LAYOUT='+json.dumps(payload)+';\n',encoding='utf-8')
(R/'environment.js').write_text('''/* Local, bounded water highlights; no whole-background animation and no timers. */
(() => {
 const layout=window.PAW_MAP_LAYOUT;
 document.querySelectorAll('.map-place').forEach(b=>{const p=layout.labels[b.dataset.go];b.style.left=p[0]+'%';b.style.top=p[1]+'%';b.dataset.anchor=layout.projection[b.dataset.go].join(',');});
 const style=document.createElement('style');style.textContent=`
 .local-water-fx{position:absolute;inset:0;pointer-events:none;z-index:1;overflow:hidden}
 .local-water-fx i{position:absolute;width:24px;height:7px;border:1px solid #daf9ec;border-radius:50%;opacity:.0;pointer-events:none}
 .local-water-fx.active i{animation:localRipple 3.6s ease-in-out infinite}
 .local-water-fx i:nth-child(2){animation-delay:-1.2s;width:17px}
 .local-water-fx i:nth-child(3){animation-delay:-2.4s;width:28px}
 @keyframes localRipple{0%,100%{opacity:.08;transform:scale(.85)}50%{opacity:.52;transform:scale(1.16)}}
 @media(prefers-reduced-motion:reduce){.local-water-fx i{animation:none!important;opacity:.12}}
 `;document.head.appendChild(style);
 const entries=[['mapScreen',[[9,66],[87,61],[81,76]]],['fishScreen',[[8,48],[89,48],[90,84]]]];
 const layers=entries.map(([id,points])=>{const e=document.createElement('div');e.className='local-water-fx';e.setAttribute('aria-hidden','true');points.forEach(([x,y])=>{const i=document.createElement('i');i.style.left=x+'%';i.style.top=y+'%';e.appendChild(i)});document.getElementById(id).appendChild(e);return e});
 const reduce=matchMedia('(prefers-reduced-motion:reduce)');
 const sync=()=>layers.forEach(e=>e.classList.toggle('active',!document.hidden&&!reduce.matches&&e.parentElement.classList.contains('show')));
 entries.forEach(([id])=>new MutationObserver(sync).observe(document.getElementById(id),{attributes:true,attributeFilter:['class']}));
 document.addEventListener('visibilitychange',sync);reduce.addEventListener('change',sync);sync();
})();
''',encoding='utf-8')
print(json.dumps(payload,ensure_ascii=False,indent=2))
