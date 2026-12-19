"""One-time structured migration from the preserved fishing edition."""
from pathlib import Path
import re,json,shutil
ROOT=Path(__file__).resolve().parents[1]
s=(ROOT.parent/'爪爪岛-钓鱼美术接入版/index.html').read_text()
# Replace complete known scene SVG blocks (no nested svg inside these blocks).
for screen,name in [('cover','cover'),('mapScreen','map'),('kitchenScreen','kitchen'),('shopScreen','shop'),('treeScreen','tree')]:
    pat=r'(<section id="'+screen+r'"[^>]*>\s*)<svg class="stage"[\s\S]*?</svg>'
    s,n=re.subn(pat,lambda m:m[1]+f'<img class="stage scene-bg" src="assets/{name}.png" alt="" draggable="false">',s,count=1)
    assert n==1,screen
s=re.sub(r'<svg class="logo-svg"[\s\S]*?</svg>','<h1 class="island-title"><small>安安的</small><br>爪爪岛</h1>',s,count=1)
# Old global symbols are no longer needed after all runtime avatar replacements below.
s=re.sub(r'<svg[^>]*>\s*<defs>[\s\S]*?</defs>\s*</svg>','',s,count=1)
anchors=json.loads((ROOT/'art/map-anchors.json').read_text())
buttons=''.join(f'<button class="place map-place" data-go="{k}" type="button" style="left:{v[0]}%;top:{v[1]+5}%">{dict(kitchen="小厨房",shop="小商店",tree="树屋",fish="钓鱼码头")[k]}<span>进入 ›</span></button>' for k,v in anchors.items())
s=s.replace('src="assets/map.png" alt="" draggable="false">','src="assets/map.png" alt="" draggable="false">'+buttons)
for key,emoji in [('corn','🥣'),('rice','🍚'),('noodle','🍜'),('pudding','🍮')]:
    s=s.replace(f'<span class="d-emoji">{emoji}</span>',f'<img class="dish-art" src="assets/dish-{key}.png" alt="">')
s=s.replace('<div class="pot" id="cookPot">🍲</div>','<div class="pot" id="cookPot"><img src="assets/pot.png" alt="锅具"></div>')
s=re.sub(r'<div class="big-emoji">[\s\S]*?</div>','<img class="celebrate-art" src="assets/celebrate.png" alt="安安和小黑庆祝">',s)
s=s.replace("    pot.textContent = dish.emoji;","    pot.innerHTML = `<img src=\"assets/dish-${dishKey}.png\" alt=\"${dish.name}\">`;")
s=s.replace("        pot.textContent = '🍽️';","        pot.innerHTML = `<img src=\"assets/dish-${dishKey}.png\" alt=\"${dish.name}\">`;")
s=s.replace("    $('cookPot').textContent = '💖';","    $('cookPot').innerHTML = `<img src=\"assets/pet-${petKey}.png\" alt=\"${pet.name}\">`;")
s=s.replace('<svg viewBox="0 0 180 210" style="width:44px;height:52px"><use href="#${PETS[k].sprite}"/></svg>','<img class="pet-choice-art" src="assets/pet-${k}.png" alt="">')
s=s.replace('<svg viewBox="0 0 180 210" style="width:62px;height:74px"><use href="#${pet.sprite}"/></svg>','<img class="pet-card-art" src="assets/pet-${k}.png" alt="">')
s=s.replace('<div class="t-emoji">${toy.emoji}</div>','<img class="toy-art" src="assets/toy-${toy.id}.png" alt="">')
s=s.replace("${(state.gifts[k] || []).join('') || '（还没收到礼物）'}","${giftMarkup(state.gifts[k] || [])}")
s=s.replace('  function renderTree() {', '''  function giftMarkup(gifts) {
    const all = [...TOYS.map(t=>[t.emoji,'toy-'+t.id,t.name]), ...Object.entries(DISHES).map(([k,d])=>[d.emoji,'dish-'+k,d.name])];
    return gifts.length ? gifts.map(g=>{const item=all.find(x=>x[0]===g);return item?`<img class="gift-art" src="assets/${item[1]}.png" alt="${item[2]}" title="${item[2]}">`:'<span>礼物</span>'}).join('') : '（还没收到礼物）';
  }
  function renderTree() {''')
s=s.replace('等我们长大一点，树屋上面那扇锁着的门就会打开哦。','在树屋陪朋友读书、分享礼物吧。')
s=s.replace('</style>','</style>\n<link rel="stylesheet" href="world.css">',1)
s=s.replace('</body>','<script src="music.js"></script>\n</body>')
(ROOT/'index.html').write_text(s)
for f in (ROOT.parent/'爪爪岛-钓鱼美术接入版/assets').glob('*.png'):shutil.copy2(f,ROOT/'assets'/f.name)
print('Integrated',len(s),'characters; remaining svg:',len(re.findall('<svg',s)))
