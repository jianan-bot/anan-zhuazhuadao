"""Build editable unified scenes and transparent product/character assets."""
import bpy, math, random, sys, ast, json
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'assets';OUT.mkdir(exist_ok=True)
SOURCE=ROOT/'art/base-dock.blend'
CODE=ROOT/'art/base_scene.py'
# Reuse tested primitive helpers; do not execute the source render entry point.
tree=ast.parse(CODE.read_text())
for node in tree.body:
    if isinstance(node,ast.FunctionDef) and node.name in ['mat','finish','uv','box','cyl','line','segment','lathe','ring','group_since']:
        exec(compile(ast.Module(body=[node],type_ignores=[]),str(CODE),'exec'))
random.seed(71)
MODE=[m for m in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['all']) if m!='preview']
PREVIEW='preview' in sys.argv

def load():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    global sc,cam,cream,wood,wooddark,teal,red,green,gold,white,black,pink,yellow,skin,tan
    sc=bpy.context.scene;cam=sc.camera
    def m(n):return bpy.data.materials[n]
    cream=m('Ivory cotton');wood=m('Honey cedar 2');wooddark=m('Cedar end grain');teal=m('Teal collar');red=m('Coral pinafore');green=m('Meadow moss');gold=m('Warm brass');white=m('Eye highlights');black=m('Glossy cocoa eyes');pink=m('Flower pink');yellow=m('Marigold');skin=m('Warm porcelain skin');tan=m('Toffee muzzle and paws')
    for o in sc.objects:
        if o.type not in {'CAMERA','LIGHT'}:o.hide_render=True
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
    sc.render.resolution_percentage=50 if PREVIEW else 100;sc.cycles.samples=24 if PREVIEW else 48

def visible(root,loc=None,scale=None):
    if isinstance(root,str):root=bpy.data.objects[root]
    root.hide_render=False
    for o in root.children_recursive:o.hide_render=False
    if loc is not None:root.location=loc
    if scale is not None:root.scale=(scale,)*3
    return root

def clone(root,name,loc,scale):
    src=bpy.data.objects[root]; mapping={}
    for o in [src]+list(src.children_recursive):
        n=o.copy();bpy.context.collection.objects.link(n);mapping[o]=n;n.hide_render=False
    for o,n in mapping.items():n.parent=mapping.get(o.parent)
    n=mapping[src];n.name=name;n.location=loc;n.scale=(scale,)*3
    return n

def render(name,target=(0,0,0),loc=(4,-12,10),ortho=12,icon=False):
    # Same soft toy light and saturation in every scene; interiors get a warmer bounce.
    if sc.node_tree:
        for n in sc.node_tree.nodes:
            if n.bl_idname=='CompositorNodeHueSat':n.inputs['Saturation'].default_value=1.24 if not icon else 1.18
    sc.view_settings.exposure=.43 if not icon else .36
    if not icon and name in ['kitchen','shop','tree']:
        sc.world.node_tree.nodes['Background'].inputs[1].default_value=.66
        for o in sc.objects:
            if o.type=='LIGHT':
                if 'Cool sky fill' in o.name:o.data.energy=680;o.data.color=(.85,.92,1)
                elif 'Warm softbox sun' in o.name:o.data.energy=1170
                elif 'Back garden glow' in o.name:o.data.energy=670
    elif not icon:
        sc.world.node_tree.nodes['Background'].inputs[1].default_value=.46
        for o in sc.objects:
            if o.type=='LIGHT':
                if 'Cool sky fill' in o.name:o.data.energy=560;o.data.color=(.82,.94,1)
                elif 'Warm softbox sun' in o.name:o.data.energy=1440;o.data.color=(1,.86,.69)
                elif 'Back garden glow' in o.name:o.data.energy=880
    cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=ortho
    sc.render.resolution_x=400 if icon else 900;sc.render.resolution_y=400 if icon else 1600
    sc.render.film_transparent=icon;sc.render.filepath=str(OUT/(name+'.png'))
    if not icon:bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'art'/(name+'.blend')))
    bpy.ops.render.render(write_still=True)

def cone(name,loc,r1,r2,depth,m):
    bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=r1,radius2=r2,depth=depth,location=loc)
    o=bpy.context.object;finish(o,name,m);be=o.modifiers.new('Round edges','BEVEL');be.width=.06;be.segments=3;return o

def foliage(x,y,z=2.3):
    segment('branch trunk',(x,y,0),(x,y,z),.15,wooddark)
    for dx,dy,dz,s in [(-.4,0,0,.7),(.35,0,.1,.7),(0,.12,.6,.75),(0,-.25,.2,.7)]:
        uv('leaf mass',(x+dx,y+dy,z+dz),(s,s*.85,s),green)

def roofhouse(x,y,scale=.7,shop=False):
    r=clone('SHORE COTTAGE','Store exterior' if shop else 'Kitchen exterior',(x,y,.15),scale)
    if shop:
        for o in r.children_recursive:
            if o.type=='MESH' and ('tile' in o.name.lower() or 'Roof' in o.name):
                o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(teal)
        for i in range(7):box('Striped shop awning',(x-.95+i*.31,y-1.04,.95+scale),(.32,.65,.10),red if i%2 else cream,.035,(-.22,0,0))
    return r

def worldmap(cover=False):
    load()
    water=bpy.data.materials['Lagoon turquoise'];sand=bpy.data.materials['Peach sand']
    box('Ocean',(0,0,-.5),(100,100,.2),water,0)
    uv('Continuous island sand',(0,1,-.64),(4.4,6.4,1.0),sand)
    uv('Continuous grassy island',(0,1,-.43),(4.0,5.9,.9),green)
    road=line('Winding walking path',[(-1.7,-3,0),(-.6,-1.8,0),(.1,.4,0),(-.7,2.1,0),(1.6,3.1,0)],.29,sand)
    road.scale.z=.12;road.location.z=.48
    roofhouse(-1.7,2.8,.66);roofhouse(1.65,1.35,.63,True)
    # Treehouse entrance, elevated platform with a genuinely usable stair.
    tx,ty=1.65,-1.5
    cyl('Treehouse trunk',(tx,ty,.9),.35,2.5,wooddark)
    for i in range(5):box('Treehouse step',(tx-.7,ty-1.35+i*.22,.15+i*.20),(.7,.30,.18),wood)
    cyl('Treehouse platform',(tx,ty,1.1),1.02,.18,wood)
    box('Tree cabin',(tx,ty,1.78),(1.55,1.3,1.2),cream,.12)
    cone('Tree cabin roof',(tx,ty,2.65),1.2,.04,.8,red)
    box('Treehouse doorway',(tx,ty-.68,1.65),(.48,.07,.85),teal)
    for dx,dy in [(-.8,.3),(.8,.4),(0,.8)]:uv('Treehouse crown',(tx+dx,ty+dy,2.8),(.85,.7,.85),green)
    # Small sailboat and playful water markings add life to the open turquoise ocean.
    boat=clone('LITTLE SAILBOAT','Map sailboat',(3.6,-2.0,.05),.62)
    boat.rotation_euler[2]=-.62
    foam=bpy.data.materials['Water glints']
    for cx,cy,rx,ry in [(3.6,-2.0,.82,1.0),(1.55,-4.6,.60,.35),(-2.25,-4.0,.57,.31)]:
        ring('Map quiet wake',cx,cy,.09,rx,ry,foam,.021,start=.2,end=3.7)
    for i in range(5):
        y=-4.6+i*.13
        uv('Map foam bubbles',(1.55-.41+i*.13,y,.12),(.11,.09,.04),foam)
    for i in range(3):
        uv('Map foam bubbles',(3.95+.27*i,-1.35+i*.37,.12),(.11,.08,.04),foam)
    for i in range(8):box('Map pier plank',(-1.4,-3.1-i*.30,.2),(1.7,.28,.18),wood,.03)
    for x in [-2.15,-.65]:
        for y in [-3.3,-5.1]:cyl('Pier pillar',(x,y,.10),.10,1.1,wooddark)
    for x,y in [(-3.0,.8),(-3,3.8),(2.8,4.0),(-2.5,-1.6)]:foliage(x,y,1.4)
    for i in range(22):
        x=random.uniform(-3.4,3.4);y=random.uniform(-3.3,5)
        if abs(x)<.8:continue
        uv('Island flowers',(x,y,.52),(.09,.09,.08),pink if i%2 else yellow)
    if cover:
        visible('ANAN • girl',(-.56,-1.55,.5),1.78);visible('XIAOHEI • puppy',(1.05,-1.52,.5),1.67)
        render('cover',target=(.22,-1.38,1.93),loc=(2,-15,11.3),ortho=9.7)
    else:
        visible('ANAN • girl',(-.42,-1.82,.5),1.02);visible('XIAOHEI • puppy',(.35,-1.96,.5),.93)
        render('map',target=(0,.0,0),loc=(0,-13,17),ortho=19.0)
        anchors={}
        for k,p in {'kitchen':(-1.7,2.8,.8),'shop':(1.65,1.35,.8),'tree':(1.65,-1.5,1.2),'fish':(-1.4,-4.2,.2)}.items():
            c=world_to_camera_view(sc,cam,Vector(p));anchors[k]=[round(c.x*100,2),round((1-c.y)*100,2)]
        (ROOT/'art/map-anchors.json').write_text(json.dumps(anchors))

def room_base(kind):
    load()
    box('Floor foundation',(0,0,-.12),(7,6.3,.25),wood,.08)
    for i in range(16):box('Floor board',(-3.25+i*.43,0,.03),(.41,6.1,.09),wood,.025)
    box('Back wall',(0,3,1.9),(7,.18,3.8),cream)
    box('Left wall',(-3.45,.9,1.9),(.18,4.2,3.8),cream)
    for z in [.25,3.65]:box('Wall trim',(0,2.86,z),(6.9,.12,.15),wooddark)
    # Deep-set window and sill.
    box('Window surround',(-1.55,2.82,2.5),(1.8,.16,1.65),wooddark)
    box('Window daylight',(-1.55,2.70,2.5),(1.55,.06,1.40),teal)
    for x in [-1.55]:box('Window mullion',(x,2.64,2.5),(.07,.07,1.5),cream)
    box('Window crossbar',(-1.55,2.64,2.5),(1.6,.07,.07),cream)
    box('Window sill',(-1.55,2.51,1.75),(1.95,.5,.15),wood)
    # Side foreground intentionally left clear for DOM cards.

def shelf(x,y,z,w=1.6):
    box('Shelf back',(x,y,z),(w,.16,1.65),wooddark)
    for dx in [-w/2,w/2]:box('Shelf side',(x+dx,y-.19,z),(.11,.50,1.8),wood)
    for dz in [-.78,0,.78]:box('Shelf board',(x,y-.20,z+dz),(w,.54,.10),wood)

def interior(kind):
    room_base(kind)
    if kind=='kitchen':
        for x in [-2.2,-.7,.8,2.3]:
            box('Cabinet',(x,2.13,.68),(1.38,1.3,1.28),teal)
            box('Cabinet door',(x,1.46,.70),(1.18,.08,.99),cream)
            uv('Cabinet knob',(x+.3,1.38,.82),(.055,.05,.055),gold)
        box('Continuous worktop',(0,2.08,1.37),(6.2,1.5,.15),wood)
        for x in [.35,1.1]:cyl('Stove burner',(x,1.9,1.47),.28,.05,black)
        pot((.75,1.9,1.48),.72)
        box('Chopping board',(-1.5,1.8,1.48),(.9,.6,.07),wooddark)
        for i in range(3):uv('Tomato',(-1.7+i*.22,1.8,1.61),(.12,.12,.12),red)
        shelf(1.65,2.73,2.65,2)
        for i in range(4):cyl('Ceramic jar',(1.0+i*.43,2.43,2.15),.13,.4,cream)
        # Wall utensils and hanging herb pots give the room lived-in detail above the worktop.
        for i,y in enumerate([.82,.24,-.34]):
            pendant=mat('Pendant enamel '+str(i),'FFDF8A',.35)
            segment('Pendant cord',(i*1.1-1.55,1.52,3.45),(i*1.1-1.55,1.52,2.95),.018,wooddark)
            lathe('Warm hanging lamp',[(0,.06),(.04,.21),(.20,.25),(.25,.10)],pendant,(i*1.1-1.55,1.52,2.70),1)
            uv('Lamp warm bulb',(i*1.1-1.55,1.52,2.73),(.07,.07,.1),cream)
        for row in range(2):
            box('Spice shelf',(2.05,2.75,2.69+row*.47),(1.4,.38,.08),wood)
            for i in range(5):
                m=[red,teal,yellow,green][i%4]
                cyl('Spice jar',(1.50+i*.26,2.59,2.89+row*.47),.085,.2,m)
                cyl('Spice cork',(1.50+i*.26,2.59,3.02+row*.47),.064,.05,wood)
        # Gingham mat and a live-looking stack of dishes.
        gingham=mat('Tea towel coral','F4A399',.84)
        box('Folded gingham towel',(-2.32,1.48,1.51),(.63,.47,.055),gingham,.05,(-.04,.03,.04))
        for i in range(3):cyl('Resting bowl',(-.18,1.60,1.5+i*.065),.27,.075,cream)
        uv('Teapot body',(-.56,1.45,1.77),(.24,.22,.23),yellow)
        line('Teapot spout',[(-.75,1.45,1.75),(-.93,1.45,1.86),(-.98,1.45,1.96)],.04,yellow)
        line('Teapot handle',[(-.34,1.45,1.87),(-.28,1.45,1.76),(-.36,1.45,1.62)],.042,cream)
        cyl('Teapot lid',(-.56,1.45,1.98),.13,.045,cream)
        uv('Tea lid knob',(-.56,1.45,2.04),(.055,.055,.05),red)
        # Serving bowls and a little potted plant on the sill; each is actual geometry.
        box('Sill herb pot',(-2.2,2.29,1.92),(.33,.33,.3),red,.08)
        for dx in [-.12,0,.1]:
            line('Sill basil sprig',[(-2.2,2.26,2.02),(-2.2+dx,2.28,2.35+dx*.4)],.025,green)
            uv('Sill basil leaf',(-2.2+dx,2.26,2.34+dx*.4),(.11,.07,.15),green)
        box('Warm woven doormat',(-.50,-1.35,.11),(1.73,.89,.045),teal,.05)
        for i in range(7):box('Doormat woven stripe',(-1.17+i*.22,-1.35,.14),(.05,.77,.018),cream,.01)
        visible('ANAN • girl',(-1.95,-.82,.1),1.26);visible('XIAOHEI • puppy',(.4,-1.25,.1),1.23)
        pet('rabbit',(2.60,-.72,.1),.64)
    elif kind=='shop':
        for x in [-2,0,2]:
            shelf(x,2.7,2.0,1.7)
            for i,k in enumerate(['ball','bear','car']):toy(k,(x-.5+i*.5,2.35,1.28),.31)
            for i,k in enumerate(['bone','ribbon','kite']):toy(k,(x-.5+i*.5,2.35,2.08),.31)
        box('Shop counter',(0,.55,.72),(4.8,1.05,1.4),teal)
        box('Counter top',(0,.55,1.48),(5.0,1.22,.16),wood)
        for i in range(9):box('Counter stripe',(-2.05+i*.51,-.01,.8),(.27,.06,1.0),cream,.02)
        box('Register',(1.3,.6,1.72),(.65,.5,.4),red)
        box('Register display',(1.3,.6,2.03),(.5,.12,.3),black)
        # Gift wrapping, a price board, counter jars, and woven display baskets.
        for i in range(4):
            uv('Wrapped parcel',(-1.55+i*.33,.40,1.78),(.27,.29,.27),[yellow,cream,teal,red][i])
            if i%2:
                box('Parcel ribbon',(-1.55+i*.33,.40,1.79),(.074,.61,.57),red if i==1 else yellow,.01)
        for i in range(3):
            cyl('Sweet jar',(.72+i*.24,.58,1.76),.10,.29,cream)
            cyl('Jar lid',(.72+i*.24,.58,1.925),.113,.06,[red,teal,yellow][i])
        box('Chalkboard price stand',(-2.15,1.0,1.78),(.1,.08,.56),wooddark,.03,(-.1,0,0))
        box('Chalkboard',(-2.15,.97,2.25),(.86,.14,.68),green,.065,(.09,0,0))
        for i in range(3):
            box('Chalk writing',(-2.28+i*.13,1.055,2.28+i*.075),(.09,.02,.034),cream,.02)
        for i in range(5):uv('Chalkboard star',(-2.42+i*.135,.98,2.08),(.037,.02,.037),yellow)
        # Family of plush toys and two real baskets beside the counter.
        pet('rabbit',(2.03,-.61,.12),.62)
        pet('duck',(-.32,.97,1.58),.55)
        uv('Round shop rug',(0,-1.0,.105),(2.45,1.23,.055),cream)
        ring('Rug stitched outline',0,-1.0,.15,2.17,1.03,red,.055,0,2*pi)
        for i in range(3):box('Rug stripe',(-.6+i*.6,-1.0,.158),(.12,1.38,.015),teal,.01)
        visible('ANAN • girl',(-2.42,-.35,.11),1.20)
        visible('XIAOHEI • puppy',(-2.26,.40,.11),1.07)
        # Packed baskets frame the shop and add recognizable color blocks.
        for bx in [-2.35,2.41]:
            lathe('Display basket',[(.09,.33),(.15,.42),(.55,.49),(.59,.46),(.55,.41),(.15,.34)],wood,(bx,.42,0))
            ring('Basket rim',bx,.42,.58,.47,.47,wooddark,.055)
            for i in range(5):
                uv('Basket ball',(bx-.26+i*.13,.35+(i%2)*.14,.52+(i%2)*.08),(.125,.125,.125),[red,yellow,teal,pink,cream][i])
    else:
        # Curved library wall, tiered shelves and real ascending steps.
        for o in list(sc.objects):
            if o.name in ['Back wall','Left wall']:o.hide_render=True
        for i in range(13):
            a=pi*.12+i*pi*.76/12;x=3.05*cos(a);y=3.05*sin(a)
            box('Curved wood wall',(x,y,1.8),(.60,.23,3.6),wood,.06,(0,0,a-pi/2))
        for x in [-2,-.1,1.8]:
            shelf(x,2.30,1.95,1.55)
            for level in [1.22,2.02]:
                for i in range(7):box('Library book',(x-.6+i*.19,2.02,level+.24),(.14,.27,.45+random.random()*.15),[teal,red,cream,green][i%4],.012)
        cyl('Round green rug',(-.3,.0,.12),1.6,.04,green)
        # Low story nook and tidy stacks of books rather than a malformed staircase.
        for sx,sy,ry,cols in [(-2.73,.41,.28,3),(1.25,.56,-.24,4),(-.56,-.68,.32,2)]:
            for j in range(cols):
                box('Stacked picture book',(sx+sin(ry)*j*.035,sy+cos(ry)*j*.035,.18+j*.095),(.57-j*.034,.44,.084),[red,teal,yellow,cream][j%4],.024,(0,0,ry+j*.06))
                box('Book page block',(sx+sin(ry)*j*.035+.012,sy-.006,.18+j*.095),(.48-j*.032,.39,.045),cream,.012,(0,0,ry+j*.06))
        uv('Round pink story stool',(1.95,.86,.29),(.34,.34,.22),pink)
        uv('Stool soft seat',(1.95,.86,.48),(.36,.36,.09),cream)
        for dx,dy in [(-.19,0),(.19,0),(0,.18)]:
            segment('Stool wooden leg',(1.95+dx,.86+dy,.43),(1.95+dx*1.2,.86+dy*1.2,.08),.048,wood)
        # Arched window and another jar of flowers make the space read as a children's library.
        arch=mat('Window sky glass','88D9D4',.32)
        cyl('Arched library window',(2.27,2.86,2.52),.69,.09,cream,64,(pi/2,0,0))
        cyl('Library window glass',(2.25,2.78,2.52),.56,.045,arch,64,(pi/2,0,0))
        box('Window sunrise rail',(2.25,2.75,2.53),(.055,.04,1.14),cream,.01)
        box('Window sunrise cross',(2.25,2.72,2.53),(1.14,.04,.055),cream,.01)
        for i in range(4):uv('Overhead cloud',(1.53+i*.10,2.68,2.82+(i%2)*.055),(.20,.08,.13),cream)
        box('Reading bench',(-2.0,1.83,.56),(1.72,.64,.66),wood)
        box('Reading bench cushion',(-2.0,1.80,.90),(1.52,.61,.15),red,.07)
        box('Reading bench cushion',(-2.0,1.9,1.08),(1.44,.18,.3),cream,.065)
        # Apple-shaped mini cushions on the rug and an open storybook.
        uv('Rounded reading cushion',(-.96,-1.16,.23),(.51,.45,.17),red)
        uv('Pillow button',(-.96,-1.16,.384),(.075,.075,.03),cream)
        uv('Sage reading cushion',(1.02,-.82,.23),(.42,.39,.16),teal)
        for side in [-1,1]:
            box('Open picture book',(-.34+side*.31,.76,.18),(.58,.64,.075),cream,.03,(0,side*.10,.04*side))
            box('Picture book cover',(-.34+side*.31,.76,.128),(.61,.66,.025),red,.018)
            for j in range(3):box('Book picture block',(-.34+side*.31,.86+j*.14,.228),(.35,.07,.012),teal if j%2 else yellow,.005)
        pet('rabbit',(-1.32,.22,.20),.92);pet('duck',(.55,-.25,.22),.84);pet('mengke',(-.1,1.1,.22),.76);pet('cat',(-2.0,1.6,1.04),.72)
        uv('Ball of story wool',(.97,1.10,.28),(.21,.21,.17),pink)
        line('Story wool tail',[(1.15,1.08,.22),(1.44,1.22,.14),(1.22,1.48,.14),(1.59,1.68,.13)],.028,pink)
    floorbg=mat('Warm room surround','DCE9DD',.9)
    box('Backdrop',(0,0,-.45),(200,200,.1),floorbg,0)
    render(kind,target=(0,-1.3,.7),loc=(2,-15,11),ortho=14.7)

def pot(loc=(0,0,0),s=1):
    lathe('Round copper pot',[(0,.34),(.06,.44),(.18,.45),(.36,.40),(.45,.30)],red,loc,1)
    ring('Pot rim',loc[0],loc[1],loc[2]+.44,.31,.31,gold,.05)
    uv('Soup surface',(loc[0],loc[1],loc[2]+.42),(.3,.3,.045),yellow)
    for x in [-.46,.46]:box('Pot handle',(loc[0]+x,loc[1],loc[2]+.31),(.28,.14,.11),wooddark,.04)
    for i in range(3):uv('Steam puff',(loc[0]-.18+i*.18,loc[1],loc[2]+.72+i%2*.16),(.07,.07,.18),cream)

def toy(kind,loc=(0,0,0),s=1):
    if kind=='ball':
        uv('Painted toy ball',loc,(.43*s,)*3,red)
        ring('Ball curved stripe',loc[0],loc[1],loc[2],.435*s,.435*s,cream,.055*s,start=.25,end=pi*1.75)
        ring('Ball curved stripe',loc[0],loc[1],loc[2],.435*s,.435*s,teal,.05*s,start=pi*1.1,end=pi*2.6)
    elif kind=='bone':
        segment('Chew bone',(loc[0]-.34*s,loc[1],loc[2]),(loc[0]+.34*s,loc[1],loc[2]),.12*s,cream)
        for dx in [-.34,.34]:
            for dy in [-.08,.08]:uv('Bone knob',(loc[0]+dx*s,loc[1]+dy*s,loc[2]),(.16*s,)*3,cream)
    elif kind=='ribbon':
        for side in [-1,1]:
            uv('Ribbon loop',(loc[0]+side*.23*s,loc[1],loc[2]+.12*s),(.25*s,.09*s,.16*s),red,(0,side*.45,side*.3))
        uv('Ribbon knot',loc,(.12*s,.12*s,.12*s),gold)
        for side in [-1,1]:segment('Ribbon tail',(loc[0],loc[1],loc[2]),(loc[0]+side*.28*s,loc[1],loc[2]-.36*s),.06*s,red)
    elif kind=='bear':
        uv('Plush bear body',(loc[0],loc[1],loc[2]-.12*s),(.29*s,.23*s,.37*s),tan)
        uv('Plush bear head',(loc[0],loc[1]-.03*s,loc[2]+.30*s),(.31*s,.25*s,.30*s),tan)
        for dx in [-.22,.22]:uv('Bear ear',(loc[0]+dx*s,loc[1],loc[2]+.53*s),(.12*s,.11*s,.13*s),tan)
        for dx in [-.105,.105]:uv('Bear eye',(loc[0]+dx*s,loc[1]-.25*s,loc[2]+.35*s),(.035*s,.025*s,.04*s),black)
        uv('Bear muzzle',(loc[0],loc[1]-.23*s,loc[2]+.22*s),(.13*s,.08*s,.09*s),cream)
    elif kind=='kite':
        me=bpy.data.meshes.new('Kite cloth');me.from_pydata([(loc[0],loc[1],loc[2]+.5*s),(loc[0]+.4*s,loc[1],loc[2]),(loc[0],loc[1],loc[2]-.5*s),(loc[0]-.4*s,loc[1],loc[2])],[],[(0,1,2),(0,2,3)]);me.update();o=bpy.data.objects.new('Colorful kite',me);bpy.context.collection.objects.link(o);finish(o,o.name,red)
        line('Kite cross spar',[(loc[0]-.38*s,loc[1]-.02,loc[2]),(loc[0],loc[1]-.02,loc[2]+.47*s),(loc[0]+.38*s,loc[1]-.02,loc[2])],.018*s,wooddark)
        line('Kite tail',[(loc[0],loc[1],loc[2]-.5*s),(loc[0]+.05*s,loc[1],loc[2]-.8*s),(loc[0]-.03*s,loc[1],loc[2]-1.0*s)],.018*s,teal)
    else:
        box('Toy wooden car',(loc[0],loc[1],loc[2]),(.85*s,.42*s,.32*s),teal,.12)
        box('Car bonnet',(loc[0]+.20*s,loc[1],loc[2]+.16*s),(.35*s,.39*s,.16*s),red,.06)
        for dx in [-.27,.27]:
            uv('Car wheel',(loc[0]+dx*s,loc[1]-.22*s,loc[2]-.16*s),(.12*s,.08*s,.12*s),black)

def pet(kind,loc=(0,0,0),s=1):
    mats={'cat':cream,'duck':yellow,'rabbit':white,'mengke':pink}
    furmat=mats[kind]
    uv(kind+' rounded body',(loc[0],loc[1],loc[2]+.43*s),(.39*s,.32*s,.47*s),furmat)
    uv(kind+' soft head',(loc[0],loc[1]-.04*s,loc[2]+1.02*s),(.48*s,.39*s,.47*s),furmat)
    if kind=='cat':
        for side in [-1,1]:
            me=bpy.data.meshes.new('Ear mesh');me.from_pydata([(loc[0]+side*.18*s,loc[1],loc[2]+1.27*s),(loc[0]+side*.48*s,loc[1],loc[2]+1.23*s),(loc[0]+side*.27*s,loc[1],loc[2]+1.68*s)],[],[(0,1,2)]);me.update();o=bpy.data.objects.new('Pointed cat ear',me);bpy.context.collection.objects.link(o);finish(o,o.name,furmat)
    elif kind=='rabbit':
        for side in [-1,1]:uv('Long rabbit ear',(loc[0]+side*.22*s,loc[1],loc[2]+1.67*s),(.12*s,.13*s,.47*s),white,(0,side*.16,0))
    elif kind=='duck':
        for side in [-1,1]:uv('Little duck wing',(loc[0]+side*.34*s,loc[1],loc[2]+.43*s),(.18*s,.19*s,.26*s),yellow)
        uv('Orange beak',(loc[0],loc[1]-.42*s,loc[2]+.91*s),(.20*s,.19*s,.11*s),red)
    else:
        # Original heart-inspired companion silhouette; new stylized design, not a licensed character model.
        uv('Heart pet cheek',(loc[0]-.23*s,loc[1],loc[2]+1.23*s),(.30*s,.2*s,.31*s),pink)
        uv('Heart pet cheek',(loc[0]+.23*s,loc[1],loc[2]+1.23*s),(.30*s,.2*s,.31*s),pink)
        cone('Heart pet point',(loc[0],loc[1],loc[2]+.72*s),.34*s,.04*s,.58*s,pink)
    for side in [-1,1]:
        uv(kind+' eye',(loc[0]+side*.17*s,loc[1]-.365*s,loc[2]+1.07*s),(.06*s,.04*s,.08*s),black)
        uv(kind+' eye glint',(loc[0]+side*.15*s,loc[1]-.40*s,loc[2]+1.10*s),(.018*s,.012*s,.022*s),white)
        uv(kind+' foot',(loc[0]+side*.23*s,loc[1]-.04*s,loc[2]+.12*s),(.14*s,.18*s,.12*s),furmat)
    if kind!='duck':uv(kind+' nose',(loc[0],loc[1]-.40*s,loc[2]+.89*s),(.07*s,.05*s,.06*s),red)
    if kind in ['cat','rabbit']:line(kind+' whiskers',[(loc[0]-.35*s,loc[1]-.39*s,loc[2]+.88*s),(loc[0]-.57*s,loc[1]-.40*s,loc[2]+.90*s)],.012*s,wooddark)

def icon_base():
    load()
    for o in sc.objects:
        if o.type not in {'CAMERA','LIGHT'}:o.hide_render=True
    sc.render.film_transparent=True

def icon_pet(kind):
    icon_base()
    if kind=='dog':visible('XIAOHEI • puppy',(0,0,0),1)
    else:pet(kind,(0,0,0),.85)
    render('pet-'+kind,target=(0,-.25,.9),loc=(.5,-5,3.2),ortho=2.8,icon=True)

def icon_toy(kind):
    icon_base();toy(kind,(0,0,.1),.85);render('toy-'+kind,target=(0,0,.1),loc=(2,-5,3),ortho=2.1,icon=True)

def icon_dish(kind):
    icon_base()
    porcelain=mat('Dish porcelain','FFF7E8',.3)
    broth=mat('Golden corn broth','F3C55D',.38)
    caramel=mat('Caramel sauce','AE582D',.3)
    if kind=='pudding':
        cyl('Dessert plate',(0,0,.05),.66,.09,porcelain)
        cyl('Caramel pool',(0,0,.103),.46,.016,caramel)
        custard=mat('Vanilla custard','F5CE79',.4)
        lathe('Fluted custard',[(.11,.31),(.14,.34),(.45,.25),(.49,.23)],custard)
        cyl('Caramel top',(0,0,.49),.24,.025,caramel)
        for i in range(4):uv('Whipped cream',(0,0,.53+i*.045),(.11-i*.021,.11-i*.021,.05),cream)
        uv('Cherry',(.15,.03,.55),(.09,.09,.09),red)
        line('Cherry stem',[(.15,.03,.62),(.17,.04,.71),(.23,.05,.74)],.01,green)
    else:
        bowlrings=[(.02,.32),(.06,.35),(.11,.48),(.28,.59),(.34,.60),(.36,.57),(.29,.53),(.14,.41)]
        lathe('Serving bowl',bowlrings,porcelain)
        if kind=='corn':
            cyl('Golden soup',(0,0,.295),.53,.025,broth)
            for i in range(15):
                a=i*2.4;r=.12+(i%4)*.085
                uv('Corn kernel',(r*cos(a),r*sin(a),.327),(.045,.032,.025),yellow)
            for x,y in [(-.24,.05),(.18,.16),(.13,-.25)]:
                uv('Clam shell',(x,y,.35),(.13,.085,.044),tan,(0,.35,.5))
                line('Shell stripe',[(x-.08,y,.37),(x,y+.015,.39),(x+.08,y,.37)],.007,cream)
        elif kind=='rice':
            uv('Rice mound',(0,0,.30),(.47,.46,.18),cream)
            for i in range(65):
                a=i*2.4;r=.43*math.sqrt((i+.5)/65);z=.33+.14*math.sqrt(max(0,1-(r/.46)**2))
                uv('Individual rice grain',(r*cos(a),r*sin(a),z),(.035,.016,.014),cream,(0,0,a))
            for i in range(14):
                a=i*2.4;r=.13+(i%4)*.08
                box('Egg and carrot',(r*cos(a),r*sin(a),.44),(.07,.065,.05),yellow if i%3 else red,.015)
        else:
            cyl('Tomato broth',(0,0,.29),.53,.025,red)
            for i in range(8):
                y=-.31+i*.085
                line('Curled noodles',[(-.36,y,.335),(-.17,y+.08,.35),(.07,y-.04,.35),(.35,y,.335)],.022,yellow)
            for x,y in [(-.23,.17),(.21,.10)]:
                uv('Egg white',(x,y,.365),(.17,.13,.045),cream)
                uv('Egg yolk',(x,y,.409),(.075,.067,.025),yellow)
            segment('Chopstick one',(-.45,.43,.43),(.64,-.12,.47),.018,wooddark)
            segment('Chopstick two',(-.42,.50,.43),(.67,-.05,.47),.018,wooddark)
        for x,y in [(-.2,-.07),(.14,.24),(.28,-.13)]:uv('Fresh garnish',(x,y,.36 if kind=='corn' else .46),(.06,.025,.018),green,(0,0,.6))
    render('dish-'+kind,target=(0,0,.3),loc=(2,-5,4.6),ortho=1.85,icon=True)

def collect_all():
    for name in ['cover','map']:worldmap(name=='cover')
    for name in ['kitchen','shop','tree']:interior(name)
    for k in ['dog','cat','duck','rabbit','mengke']:icon_pet(k)
    for k in ['bone','ball','ribbon','bear','kite','car']:icon_toy(k)
    for k in ['corn','rice','noodle','pudding']:icon_dish(k)
    icon_base();pot((0,0,0),1);render('pot',target=(0,0,.35),loc=(1,-5,3.4),ortho=2.5,icon=True)
    icon_base();visible('ANAN • girl',(0,0,0),1);visible('XIAOHEI • puppy',(1,-.2,0),.9);render('celebrate',target=(.3,0,1.3),loc=(.3,-7,4.3),ortho=4.5,icon=True)
    print('WORLD_ASSETS_COMPLETE',OUT)
if 'all' in MODE or not MODE:collect_all()
elif MODE[0]=='world':
    for name in MODE[1:]:
        if name=='cover':worldmap(True)
        elif name=='map':worldmap(False)
        elif name in ['kitchen','shop','tree']:interior(name)
elif MODE[0]=='icons':
    for k in MODE[1:]:
        if k.startswith('pet-'):icon_pet(k[4:])
        elif k.startswith('toy-'):icon_toy(k[4:])
        elif k.startswith('dish-'):icon_dish(k[5:])
