"""One of each prop on a clean floor in the sky, to look at closely.
cd tools && python3 show.py [name ...]; then tools/show.sh OUT_DIR [name ...]"""
import sys, json
import town, church
from town import *
Y = 40.0
def fur(k): return lambda m, r: furniture(m, k, r)
def low(m, first, y=1.3):         # only what is near the ground
    y += m.point((0, 0, 0))[1]
    for i in range(first, len(m.P)):
        g = m.P[i][..., 1].max(1) < y
        for l in 'PNCKSG': getattr(m, l)[i] = getattr(m, l)[i][g]

def wetly(f):                    # as it is after years on the bottom
    def g(m, r):
        p.LAKE = 99
        try: f(m, r)
        finally: p.LAKE = 0.0
    return g
p = town.pr
SHOW = {k: (fur(k), d) for k, d in dict(crate=1.7, table=2.6, chair=2.0, bed=3.2, shelf=3.0, stove=2.6, counter=3.4, bench=2.6, pew=2.6).items()}
SHOW.update(sign1=(lambda m, r: (m.at((-.5, 1.2, 0)).__enter__(), p.shop_sign(m, 'pretzel', '#6d3527', r), m.stack.pop()), 1.5), sign2=(lambda m, r: (m.at((-.5, 1.2, 0)).__enter__(), p.shop_sign(m, 'mortar', GREEN, r), m.stack.pop()), 1.5), lamp=(lambda m, r: lamp_post(m, 0, 0, 0, 3), 5.0), door=(lambda m, r: plank_door(m, -.6, 0, 1.12, 2.24, '#4f8a94', 0, r, arch=(1.85, .58, .4)), 3.0),
            tree=(lambda m, r: dead_tree(m, 0, 0, 0, .8, 4), 8.0), roots=(lambda m, r: (n := len(m.P), dead_tree(m, 0, 0, 0, 1.55, 4), low(m, n)), 5.5), roots2=(lambda m, r: (n := len(m.P), p.tree(m, np.random.default_rng(9), 1.2, reach=1.75, land=lambda x, z: -.16 * z), m.quad((-3, .48, -3), (-3, -.48, 3), (3, -.48, 3), (3, .48, -3), '#7a7f52', town.GROUND, solid=False), low(m, n)), 6.0))
SHOW.update(barrel=(lambda m, r: p.barrel(m, r, lid=True), 1.9), wash=(p.wash_pole, 6.0), bollard=(lambda m, r: p.bollard(m, r, down=.0, rope=True), 2.4), cart=(p.cart, 3.6), stall=(lambda m, r: p.stall(m, r, GREEN), 4.4), well=(p.well, 4.6),
            crane=(p.crane, 8.5), basket=(lambda m, r: p.basket(m, r, fill='#a8433a'), .9), onions=(lambda m, r: p.basket(m, r, fill='#c98f34'), .9), cabbages=(lambda m, r: p.basket(m, r, fill='#7d8c3e'), .9), bucket=(p.bucket, .8), scales=(p.scales, .8), lectern=(p.lectern, 1.7), kettle=(p.kettle, .6), open=(lambda m, r: p.crate(m, r, lid=False), 1.7), hung=(lambda m, r: [None for i, k in enumerate(('sheet', 'shirt', 'trousers', 'socks')) if m.at((i * .8 - 1.2, 1.3, 0)).__enter__() and (p.garment(m, k, [CHALK, SKY, MUST, ROSE][i], r, .7), m.stack.pop())], 2.6), vat=(lambda m, r: p.barrel(m, r, lid=False), 1.9))
import places as pl
def up(y, f):                    # hung on a wall of its own
    def g(m, r):
        m.box((2.6, 2.4, .1), '#dfe3cc', PLASTER, 0, pos=(0, 1.2, -.05))
        with m.at((0, y, 0)): f(m, r)
    return g
SHOW.update(rooffall=(lambda m, r: m.at((0, .04, 0)).__enter__() and (church.fallen(m, r, 1.6), m.stack.pop()), 2.4), harvest=(up(1.2, __import__('rooms').sheaf), .95), busstop=(pl.busstop, 3.4), timetable=(up(1.2, pl.timetable), 1.1), trough=(wetly(pl.trough), 2.8), washplace=(wetly(pl.washplace), 3.4), heights=(up(0, pl.heights), 2.0), tub=(pl.tub, 1.6), trestle=(pl.trestle, 1.8), woodpile=(pl.woodpile, 1.6), crown=(lambda m, r: pl.crown(m), 2.6),
            names=(up(1.4, lambda m, r: pl.boatname(m, r, 'OLD TOM')), 2.6), ghost=(up(1.2, lambda m, r: p.ghost(m, .5, .9, '#cfdde0')), 3.0), curtain=(up(2.2, lambda m, r: p.curtain(m, r, 1.05, 1.5, MUST)), 2.6),
            pictures=(up(1.2, lambda m, r: [m.at((-.38 + i % 3 * .38, .30 - i // 3 * .28, 0)).__enter__() and (pl.drawing(m, r, k), m.stack.pop()) for i, k in enumerate(('house', 'boat', 'bus', 'cat', 'tree', 'fish', 'family', 'church'))]), 1.5),
            skiff=(lambda m, r: pl.upturned(m, r, 4.2, 1.45, .58, '#4f7488', town.hull), 4.6), keepsb=(lambda m, r: m.at(yaw=180).__enter__() and (p.counter(m, r, '#c08a4a', keeps='bread'), m.stack.pop()), 3.2), keepsk=(lambda m, r: m.at(yaw=180).__enter__() and (p.counter(m, r, p.OAK, keeps='books'), m.stack.pop()), 3.2))
SHOW.update(dustpan=(lambda m, r: m.at((0, .1, 0)).__enter__() and (p.dustpan(m), m.stack.pop()), .5), gilt=(lambda m, r: m.at((0, .5, 0)).__enter__() and (p.frame(m, .5, .36, style='gilt'), m.stack.pop()), .9))
SHOW.update(globes=(lambda m, r: m.at((0, .6, 0)).__enter__() and (places.globes(m, r), m.stack.pop()), 1.4))
def rank_(fn, n, d, *a, **k): return lambda m, r: [m.at(((i - (n - 1) / 2) * d, 0, 0)).__enter__() and (fn(m, r, *a, **k), m.stack.pop()) for i in range(n)]
SHOW.update(jars3=(lambda m, r: (rank_(p.balsam, 3, .075, 1.0, 1)(m, r), m.at((0, .2, 0)).__enter__(), rank_(p.albarello, 3, .09, 1.0, 1)(m, r), m.stack.pop(), m.at((0, .4, 0)).__enter__(), rank_(p.drug, 3, .085, 1.0, 1)(m, r), m.stack.pop()), .75), sheaves=(wetly(lambda m, r: m.at((0, .5, 0)).__enter__() and (rank_(p.herbs, 5, .16)(m, r), m.stack.pop())), 1.0))
SHOW.update(stand=(lambda m, r: town.bandstand(m, 0, 0, 0, r), 9.5), hull=(lambda m, r: town.hull(m, 5.2, 1.7, .75, BLUE, r), 5.2), wheel=(lambda m, r: m.at((0, 3.4, 0)).__enter__() and (p.waterwheel(m, r), m.stack.pop()), 9.0), seat=(lambda m, r: p.treebench(m, r), 6.0), oven=(p.oven, 3.6), dresser=(p.dresser, 3.0), desk=(p.desk, 2.4), rack=(p.bread_rack, 3.0), sack=(p.sack, 1.4), hopper=(p.hopper, 2.4), font=(p.font, 2.0))
SHOW.update(works=(lambda m, r: (church.clock_works(m, .9), church.clock_weights(m, .7, r)), 2.0), worksb=(lambda m, r: m.at((0, 0, 0), yaw=180).__enter__() and (church.clock_works(m, .9), m.stack.pop()), 1.6), pair=(lambda m, r: town.leaves(m, 0, .8, 0, 2.1, .3, town.SAGE, 0, r), 2.6))
SHOW.update(timber=(lambda m, r: [(m.at((-.9 + i * .6, .3, 0), yaw=25, pitch=90).__enter__(), f(), m.stack.pop()) for i, f in enumerate((lambda: m.tube([(0, 0, 0), (0, .5, 0)], .2, p.WOODD, p.WOOD, 14), lambda: m.lathe([(0, 0), (.1, 0), (.12, .3), (.09, .7), (0, .7)], p.WOODL, p.WOOD, 14), lambda: m.tube([(0, 0, 0), (0, .5, 0)], .05, p.WOODC, p.WOOD, 9), lambda: m.box((.2, .5, .2), p.WOODC, p.WOOD, .01, pos=(0, .25, 0))))], 2.0))          # cut ends
SHOW.update(pile=(lambda m, r: [(m.at((x, y, z), yaw=a).__enter__(), p.sack(m, r, lying=l), m.stack.pop()) for x, y, z, l, a in ((0, 0, -.23, 1, 2), (.03, 0, .23, 1, -3), (.01, .310, 0, 1, 4), (.80, 0, .1, 0, 60))], 1.6))
G = ['#d9a441', '#c98a35', '#7f8c45']
SHOW.update(poplar=(lambda m, r: town.leaf_tree(m, 0, 0, 0, 1, 3, G, True, 2), 13.0), oak=(lambda m, r: town.leaf_tree(m, 0, 0, 0, 1, 4, G, False, 2), 9.0), oak1=(lambda m, r: town.leaf_tree(m, 0, 0, 0, 1, 7, G, False, 1), 9.0), oak0=(lambda m, r: town.leaf_tree(m, 0, 0, 0, 1, 8, G, False, 0), 9.0), poplar0=(lambda m, r: town.leaf_tree(m, 0, 0, 0, 1, 3, G, True, 0), 13.0), rock=(lambda m, r: town.rock(m, 0, .3, 0, 1, 5), 3.6))
import trees
SHOW.update(ringers=(lambda m, r: (m.quad((-1.6, 0, 0), (1.6, 0, 0), (1.6, 2.2, 0), (-1.6, 2.2, 0), '#e6dcc4', town.PLASTER, solid=False), church.ringers(m)), 2.6))
SHOW.update({f'{f}{d}': (lambda m, r, f=f, d=d: trees.leaf_tree(m, 0, 0, 0, 1, 3 + d, dict(birch=['#d9a441', '#c98a35'], cherry=['#b9623a', '#c9793f']).get(f, ['#7f8c45', '#94994e']), detail=d, form=f), 9.0 if f in ('oak', 'cherry') else 11.0) for f in ('oak', 'cherry', 'birch', 'poplar') for d in range(4)})
def afield(f, x, z):              # something that stands on the ground out there, stood on the showroom's floor
    def g(m, r): t = m.stack[-1][1]; y = float(town.lies(x, z)); m.stack.append((np.eye(3), t - (x, y, z))); f(m, r); m.stack.pop(); m.quad((-9, -2.5, 9), (9, -2.5, 9), (9, 2.5, -9), (-9, 2.5, -9), '#8a7f63', town.GROUND, solid=False) if False else None
    return g
SHOW.update(barn=(afield(lambda m, r: town.barn(m, 34, 92, 9, 5.5, 14, np.random.default_rng(63)), 34, 92), 11.0), fieldwall=(afield(lambda m, r: town.drystone(m, (57, 86), (64, 84), np.random.default_rng(6), 1.0, step=.62, cope=True), 60.5, 85), 6.5))
SHOW.update(posts=(lambda m, r: [town.fields.post(m, i * 1.1 - 1.1, 0, lambda x, z: np.zeros(np.shape(x)), (1, 0), 1.6) for i in range(3)], 4.0))
SHOW.update(rocks3=(lambda m, r: [town.rock(m, (i - 1) * 2.6, -.25, 0, 1.1, i + 40) for i in range(3)], 7.0))
SHOW.update(bench2=(p.workbench, 3.4), tins=(lambda m, r: [m.at((i * .22, 0, 0)).__enter__() and (p.tin(m, r), m.stack.pop()) for i in range(-1, 2)], .8), coat=(lambda m, r: m.at((0, 1.4, 0)).__enter__() and (p.coat(m, r, '#7a5a34'), m.stack.pop()), 2.2),
            ring=(lambda m, r: m.at((0, .5, 0)).__enter__() and (p.life_ring(m, r), m.stack.pop()), 1.4), rug=(p.rug, 3.4), front=(lambda m, r: town.house(m, 0, 0, 0, 7.4, 7, 2, 0, town.ROSE, shut=town.SAGE, seed=3, door=.3, balcony=True, ridge='z'), 11.), bakery=(lambda m, r: town.house(m, 0, 0, 0, 9, 8, 2, 0, CHALK, shut=town.MUST, seed=21, door=.62, inside='bakery'), 13.), sacks=(lambda m, r: [m.at((i * .56, 0, 0), yaw=i * 18).__enter__() and (p.sack(m, r), m.stack.pop()) for i in (-1, 0, 1)], 1.9), loaves=(lambda m, r: [m.at((i * .30, 0, 0), yaw=60).__enter__() and (p.loaf(m, r, long=i > 0), m.stack.pop()) for i in (-1, 0, 1)], 1.0), yard=(p.yard_lamp, 4.0), loaf=(p.loaf, .6), plate=(p.plate, .5), mug=(p.mug, .4), candle=(p.candle, .5),
            picture=(lambda m, r: m.at((0, .5, 0)).__enter__() and (p.picture(m, r), m.stack.pop()), 1.0), mortar=(p.mortar, .5), ladder=(p.ladder, 3.6), globe=(p.globe, .7), blackboard=(lambda m, r: m.at((0, .9, 0)).__enter__() and (p.blackboard(m, r), m.stack.pop()), 3.0), wallmap=(lambda m, r: m.at((0, 1.2, 0)).__enter__() and (p.wallmap(m, r), m.stack.pop()), 1.9), satchel=(lambda m, r: m.at((0, .78, 0)).__enter__() and (p.satchel(m, r), m.stack.pop()), 1.1),
            candlestick=(p.candlestick, 1.1), peel=(p.peel, 2.4), frame=(lambda m, r: m.at((0, .5, 0)).__enter__() and (p.shutter(m, 1, .5, 1.2, '#4f8a94', r), m.stack.pop()), 2.2))
def patch(a, b, c):
    def f(m, r):
        with m.at((0, 1, 0)): m.box((2.4, 1.9, .1), c, town.PLASTER, 0, pos=(0, 0, -.05)); p.fallen(m, c, r, a, b)
    return f
def hung(what, w, h, **q):
    def f(m, r):
        with m.at((0, .5, 0)): p.picture(m, r, w, h, what, **q)
    return f
SHOW.update(oil1=(hung('valley', .55, .42), .9), oil2=(hung('boat', .5, .38), .9), oil3=(hung('flowers', .40, .50), .9), oil4=(hung('cat', .30, .38), .9), oil5=(hung('bread', .46, .36), .9), oil6=(hung('elder', .40, .50), .9))
def askew(m, r): m.quad((-1, 0, -.001), (1, 0, -.001), (1, 1.3, -.001), (-1, 1.3, -.001), '#cfdde0', town.PLASTER, solid=False); m.at((0, .6, 0)).__enter__(); p.picture(m, r, .55, .42, crooked=-8, wall='#cfdde0'); m.stack.pop()
SHOW.update(askew=(askew, 1.3))
def sash(n):
    def f(m, r):
        with m.at((0, .8, 0)): town.window(m, -.525, 0, 1.05, 1.4, None, r, glass=False, broken=np.random.default_rng(n))
    return f
SHOW.update(sash1=(sash(1), 2.3), sash2=(sash(2), 2.3), sash3=(sash(3), 2.3))
SHOW.update(fallen=(patch(.5, .32, '#d9a441'), 2.2), fallen2=(patch(.34, .22, '#c9c0ae'), 1.8))
def door_(m, r):
    m.wall(2.4, 3, [(.62, 0, 1.78, 2.3, .4)], .35, '#d9a441', town.CHALK); p.arch(m, 1.2, 1.9, .58, .4, 7, .235, -.12, .12, STN, town.CHALK, r)
    for s in (-1, 1): m.box((.2, 1.9, .22), STN, STONE, pos=(1.2 + s * .68, .95, 0), solid=False)
SHOW.update(arch=(door_, 3.6), millstone=(p.millstones, 3.4), altar=(lambda m, r: town.church.reredos(m, r), 4.4))
SHOW.update(chimney=(lambda m, r: m.at((0, .6, 0)).__enter__() and (p.chimney(m, '#d9a441', STN, .6, r), m.stack.pop()), 3.2), post=(lambda m, r: p.jetty_post(m, r, 0, 1.4, True), 1.8))
SHOW.update({f'{k}_{w}': (wetly(lambda m, r, k=k, w=w: p.KINDS[k](m, r, wood=w)), d) for k, d, ws in (('table', 2.4, ('pine', 'oak', 'walnut', 'drift')), ('chair', 1.8, ('pine', 'oak', 'walnut', 'blue'))) for w in ws})
SHOW.update(torn=(wetly(lambda m, r: p.chair(m, r, 'oak', 'torn')), 1.5), drawer=(wetly(lambda m, r: p.table(m, r, wood='pine', drawer='open')), 2.0), gone=(wetly(lambda m, r: p.table(m, r, wood='walnut', drawer='gone')), 2.0))
SHOW.update(crate=(wetly(lambda m, r: p.crate(m, r, lid=True)), 1.7), open=(wetly(lambda m, r: p.crate(m, r, lid=False, fill='jars')), 1.4), packing=(wetly(lambda m, r: p.crate(m, r, lid=False, fill='plates')), 1.4))
def row(*fs, dx=.12): return lambda m, r: [m.at(((i - (len(fs) - 1) / 2) * dx, 0, 0)).__enter__() and (f(m, r), m.stack.pop()) for i, f in enumerate(fs)]
SHOW.update({f'shelf_{g}': (wetly(lambda m, r, g=g: p.shelf(m, r, .9, goods=g)), 2.5) for g in ('books', 'jars', 'balsam', 'drugs', 'bakery')})
SHOW.update(vials=(row(lambda m, r: p.balsam(m, r), lambda m, r: p.albarello(m, r, 1, 2), lambda m, r: p.drug(m, r, 1, 2)), .5), crocks=(row(lambda m, r: p.crock(m, r), lambda m, r: p.proving(m, r), lambda m, r: p.tinplate(m, r), dx=.27), 1.0))
SHOW.update(oven=(wetly(p.oven), 4.0), mouth=(wetly(lambda m, r: m.at((0, -.55, -.7)).__enter__() and (p.oven(m, r), low(m, 1, 1.35), m.stack.pop())), 1.9), rack=(wetly(p.bread_rack), 2.6), peel=(lambda m, r: m.at((0, 1.4, 0)).__enter__() and (p.peel(m, r), m.stack.pop()), 2.0), loaves=(lambda m, r: [m.at((-.36 + i * .30, 0, .1 * (i % 2))).__enter__() and (p.loaf(m, r, long=i == 3), m.stack.pop()) for i in range(4)], .95))
SHOW.update(dresser=(wetly(p.dresser), 2.6), dresser2=(wetly(lambda m, r: p.dresser(m, r, 1.1)), 2.6), counter=(wetly(p.counter), 3.2), bed=(p.bed, 3.0), bed_wet=(wetly(lambda m, r: p.bed(m, r, 'green', 1)), 3.0), bed_oak=(wetly(lambda m, r: p.bed(m, r, 'oak', 2)), 3.0))
def at_(y, f): return lambda m, r: m.at((0, y, 0)).__enter__() and (f(m, r), m.stack.pop())
SHOW.update(lid=(wetly(lambda m, r: m.at((0, -.42, 0)).__enter__() and (p.desk(m, r, True), m.stack.pop())), .95), desk=(wetly(p.desk), 1.9), board=(at_(.75, wetly(p.blackboard)), 2.9), satchel=(at_(.78, lambda m, r: p.satchel(m, r, look='buckle')), 1.0), blue=(at_(.78, lambda m, r: p.satchel(m, r, look='blue')), 1.0), stove=(wetly(p.stove), 2.4), supper=(p.left, .55), pot=(p.pot, .6), stove_dry=(p.stove, 2.4))
SHOW.update(watch=(p.watch, 2.2), watch2=(wetly(lambda m, r: m.at(yaw=150).__enter__() and (p.watch(m, r), m.stack.pop())), 2.2), washing=(lambda m, r: [m.at(((i % 4) * .95 - 1.4, 1.3, -(i // 4) * 1.2)).__enter__() and (p.garment(m, k, c, np.random.default_rng(i + 3), w), m.stack.pop()) for i, (k, c, w) in enumerate((('sheet', CHALK, .9), ('shirt', SKY, .5), ('trousers', MUST, .42), ('sheet', ROSE, .9)))], 3.0), washing2=(lambda m, r: [m.at((i * .95 - 1.4, 1.3, 0)).__enter__() and (p.garment(m, k, c, np.random.default_rng(i + 12), w), m.stack.pop()) for i, (k, c, w) in enumerate((('sheet', CREAM, .9), ('socks', ROSE, .28), ('shirt', CHALK, .5), ('sheet', '#8fa0a8', .9)))], 3.0), barrel=(wetly(lambda m, r: p.barrel(m, r, lid=True)), 1.7), bucket=(wetly(p.bucket), .8), bench=(wetly(p.bench), 2.2), hopper=(wetly(p.hopper), 2.4), sack=(wetly(p.sack), 1.3), frame=(wetly(SHOW['frame'][0]), 1.8), door=(wetly(SHOW['door'][0]), 3.0), coats=(lambda m, r: [m.at((i * .6 - .6, 1.4, 0)).__enter__() and (p.coat(m, np.random.default_rng(i + 1), c), m.stack.pop()) for i, c in enumerate(('#7a5a34', '#3f5a66', '#8c4a38'))], 2.4))
SHOW.update(coats2=(lambda m, r: [m.at((i * .6 - .3, 1.05, 0)).__enter__() and (p.coat(m, np.random.default_rng(k), c, look='scarf'), m.stack.pop()) for i, (k, c) in enumerate(((4, '#7a5a34'), (6, '#3f5a66')))], 1.6), mugs=(row(lambda m, r: p.mug(m, r), lambda m, r: p.mug(m, r, '#3a5f73'), lambda m, r: p.mug(m, r, '#d8c69c')), .5), cap=(wetly(lambda m, r: m.at((0, -3.6, 0)).__enter__() and (p.wash_pole(m, r), m.stack.pop())), 2.2), foot=(wetly(lambda m, r: (p.wash_pole(m, r, 2.6))), 2.6))
def walled(f): return lambda m, r: (m.quad((-1, 0, -.001), (1, 0, -.001), (1, 1.6, -.001), (-1, 1.6, -.001), '#cfdde0', town.PLASTER, solid=False), f(m, r))
SHOW.update({f'nook_{k}': (walled(wetly(lambda m, r, k=k: p.nook(m, r, k))), 1.7) for k in ('blue', 'apothecary', 'school', 'bakery')})
SHOW.update(boots=(lambda m, r: [m.at(((i - 1.5) * .15, 0, 0)).__enter__() and (p.boot(m, c, s_, t), m.stack.pop()) for i, (c, s_, t) in enumerate((('#33453d', 1, 0), ('#8f3f38', .84, 0), ('#c79a3a', .62, 0), ('#c79a3a', .62, -78)))], .9), loafy=(p.loaf, .45), counter2=(wetly(lambda m, r: m.at(yaw=180).__enter__() and (p.counter(m, r, '#4f7488'), m.stack.pop())), 2.6))
SHOW.update(oillamp=(lambda m, r: m.at((0, .5, 0)).__enter__() and (p.hanging_lamp(m, .75), m.stack.pop()), 1.0), sinker=(p.sinker, 2.0), works=(lambda m, r: m.at((0, 1.2, 0)).__enter__() and (church.clock_works(m, 0), m.stack.pop()), 2.6), stalks=(wetly(lambda m, r: [m.at((i * .3 - .3, .5, 0)).__enter__() and (p.herbs(m, r), m.stack.pop()) for i in range(3)]), 1.2), stones=(wetly(lambda m, r: town.rooms(m, 9, 8, 2, 2.9, 'mill', r)), 7.0))
SHOW.update(reredos=(lambda m, r: m.at((0, -.55, 0)).__enter__() and (church.reredos(m, r), m.stack.pop()), 4.2), pulpit=(church.pulpit, 3.4), pulpitb=(lambda m, r: m.at(yaw=150).__enter__() and (church.pulpit(m, r), m.stack.pop()), 3.4), altar=(lambda m, r: m.at((0, -.2, 0), yaw=-90).__enter__() and (church.altar(m, r), m.stack.pop()), 2.7))
SHOW.update({f'stove_near{i}': (w(lambda m, r, x=x: m.at((x, -.08, 0)).__enter__() and (p.stove(m, r), low(m, 1, 1.0), m.stack.pop())), .95) for i, x, w in ((0, .25, lambda f: f), (1, -.2, lambda f: f), (2, .25, wetly))}, coat_near=(lambda m, r: m.at((0, .72, 0)).__enter__() and (p.coat(m, np.random.default_rng(4), '#3f6f86', look='scarf'), m.stack.pop()), .62), coat_near2=(lambda m, r: m.at((0, .72, 0)).__enter__() and (p.coat(m, np.random.default_rng(3), '#c98f34', .86, look='belt'), m.stack.pop()), .7), boot_near=(lambda m, r: p.boot(m, '#33453d'), .42))
import things as th
def put(n, m):                                                # each made at the origin, as the game has it, and moved whole: some are bent about it
    q = Mesh(); th.PARTS[n](q); R, t = m.stack[-1]; W = np.linalg.inv(R).T
    for i in range(len(q.P)): m.P.append(q.P[i] @ R.T + t); m.N.append(norm(q.N[i] @ W.T)); [getattr(m, k).append(getattr(q, k)[i].copy()) for k in 'CKSG']
def held(*ns, y=0.0, yaw=0): return lambda m, r: m.at((0, y, 0), yaw=yaw).__enter__() and ([put(n, m) for n in ns], m.stack.pop())          # what tools/things.py makes, its origin y up
SHOW.update(t_tin=(held('tin', y=.06), .36), t_bell=(held('bell', y=.19), .40), t_clock=(held('clock', y=.15), .50), t_cornet=(held('cornet', y=.16), .62), t_cat=(held('ironcat', y=.16), .62), t_lantern=(held('lantern', 'lantern_glass', y=.46), .62), t_pouch=(held('cartridge_box', y=.03), .30), t_satchel=(held('satchel', y=.30), .72), t_belt=(held('belt', 'holster', y=.24), .80), t_holster=(held('holster', y=.24), .5), t_gun=(held('gun_frame', y=.10), .5), t_buoy=(held('buoy', y=.6), 2.0), t_cork=(held('cork', y=.09), .4), t_paper=(held('paperboat', y=.03), .5), t_sally=(held('sally', y=1.1), 2.0), t_churchbell=(held('churchbell', 'clapper', y=1.3), 3.4), t_plank=(held('plank', y=.1), 3.4), t_gull=(held('gull_sit'), .6), t_fish=(held('fish', y=.1), .6), t_boat=(held('boat', y=.1), 6.0))
SHOW.update(chandelier=(lambda m, r: m.at((0, 1.9, 0)).__enter__() and (p.chandelier(m, r), m.stack.pop()), 2.2), pendant=(lambda m, r: m.at((0, .5, 0)).__enter__() and (p.pendant(m, .6), m.stack.pop()), 1.0), oar=(lambda m, r: m.at((-1.1, .3, 0), roll=-90).__enter__() and (p.oar(m, r), m.stack.pop()), 2.8), vessel=(lambda m, r: m.at((0, 3.0, 0)).__enter__() and (church.vessel(m, r, town.hull), m.stack.pop()), 2.6), sally_near=(held('sally', y=.30), .75), bookshelf=(lambda m, r: p.wall_shelf(m, r), 4.0), banner=(lambda m, r: m.at((0, 1.8, 0)).__enter__() and (church.banner(m, '#3f6f86'), m.stack.pop()), 2.6), broom=(p.broom, 1.6), left=(p.left, .5), hopper_near=(wetly(lambda m, r: m.at((.35, -.55, -.2)).__enter__() and (p.hopper(m, r), m.stack.pop())), 1.1), lectern_near=(lambda m, r: m.at((0, -.75, 0)).__enter__() and (p.lectern(m, r), m.stack.pop()), .9), ring_near=(lambda m, r: m.at((-.2, .2, 0)).__enter__() and (p.life_ring(m, r), m.stack.pop()), .7), ladder_near=(lambda m, r: m.at((0, -.9, 0)).__enter__() and (p.ladder(m, r), low(m, 1, .6), m.stack.pop()), .9), sign_near=(lambda m, r: m.at((-.5, .5, 0)).__enter__() and (p.shop_sign(m, 'pretzel', '#6d3527', r), m.stack.pop()), .9))
def tipped(*ns, y=0.0, yaw=0, pitch=0, roll=0): return lambda m, r: m.at((0, y, 0), yaw=yaw, pitch=pitch, roll=roll).__enter__() and ([put(n, m) for n in ns], m.stack.pop())
SHOW.update(t_bell2=(tipped('bell', y=.12, yaw=30, pitch=-125), .34), t_bell3=(held('bell', y=.21), .30), t_tin2=(tipped('tin', y=.10, yaw=30, pitch=55), .32), t_clock2=(tipped('clock', y=.15, yaw=30), .40))
SHOW.update(t_satchel2=(tipped('satchel', y=.30, yaw=60), .55), t_satchel3=(tipped('satchel', y=.30, yaw=-30, pitch=0, roll=25), .55))
def loaded(m, r):
    with m.at((0, .03, 0), yaw=205): put('cartridge_box', m); [m.at((-.046 + .023 * (i // 3), .0505, .025 - .025 * (i % 3))).__enter__() and (put('cartridge_head', m), m.stack.pop()) for i in range(8)]
SHOW.update(t_pouch2=(loaded, .24), t_sally2=(tipped('sally', y=.30), .30), t_sally3=(tipped('sally', y=.95), .34))
def upto(f, y, **k):
    def g(m, r):
        with m.at((0, y, 0), **k): f(m, r)
    return g
SHOW.update(lamp_near=(upto(lambda m, r: p.hanging_lamp(m, .75), .25), .62), lamp_under=(upto(lambda m, r: p.hanging_lamp(m, .75), 1.0), .72), ring_up=(upto(p.life_ring, .47), 1.0), ring_part=(upto(p.life_ring, .15), .60))
SHOW.update(lamp_tip=(upto(lambda m, r: p.hanging_lamp(m, .36), .25, pitch=-75), .62))
SHOW.update(lectern_back=(upto(p.lectern, -.95, yaw=0), .42), lectern_up=(upto(p.lectern, -.75), .72), lectern_side=(upto(p.lectern, -.75, yaw=75), .62), lectern_tip=(upto(p.lectern, .9, pitch=-110), .8))
import small
SHOW.update({'o_' + f.__name__: ((lambda f: lambda m, r: m.at((0, .15, 0)).__enter__() and (f(m), m.stack.pop()))(f), .30) for f in small.ALL})
SHOW.update(kettle_near=(p.kettle, .36), left_near=(upto(p.left, .02, yaw=0), .30), left_tip=(upto(p.left, .16, pitch=40), .32))
SHOW.update(kettle_spout=(lambda m, r: m.at((-.12, 0, 0), yaw=-70).__enter__() and (p.kettle(m, r), m.stack.pop()), .30))
SHOW.update(kettle_mouth=(lambda m, r: m.at((-.17, -.03, 0)).__enter__() and (p.kettle(m, r), m.stack.pop()), .22), t_sally4=(tipped('sally', y=.93, yaw=30), .32))
SHOW.update(t_satchel4=(tipped('satchel', y=.25, yaw=90, pitch=0, roll=50), .42), t_satchel5=(tipped('satchel', y=.22, yaw=0, roll=0, pitch=45), .40))
def heron(m, r, at=(0, 0, 0), down=False, lift=None, look=(0, -.12, -1), gape=.06, lid=.42):
    """A whole Heron, put together as game/heron.gd does it: facing -z, its feet where they rest. lift: a leg to hold up."""
    H = [np.array(q, float) for q in ((-.32, -.38, -.40), (.32, -.38, -.40), (0, -.38, .62))]; F = [np.array(q, float) for q in ((-1.25, 0, -1.10), (1.25, 0, -1.10), (0, 0, 1.75))]; L1, L2 = 1.95, 3.3; B = np.array([0, 4.35, 0]); at = np.asarray(at, float); u_ = lambda v: v / np.linalg.norm(v)
    made = {}
    def put(n, x, y, z, t):                                   # each made at the origin, as the game has it, and moved whole
        if n not in made: made[n] = Mesh(); th.PARTS[n](made[n])
        R0, t0 = m.stack[-1]; q = made[n]; R, t_ = R0 @ np.stack([x, y, z], 1), t0 + R0 @ (np.asarray(t, float) + at); W = np.linalg.inv(R).T
        for i in range(len(q.P)): m.P.append(q.P[i] @ R.T + t_); m.N.append(norm(q.N[i] @ W.T)); [getattr(m, k).append(getattr(q, k)[i].copy()) for k in 'CKSG']
    def limb(n, a, b, l, s, x): y = (b - a) * s; k = np.linalg.norm(y); y = y / k; x = u_(x - y * (x @ y)); put(n, x, y * k / l, np.cross(x, y), a)
    I = np.eye(3); put('h_body', *I, B); zf = -u_(np.array(look, float)); xh = u_(np.cross((0, 1, 0), zf)); yh = np.cross(zf, xh); hd = B + (0, 1.52, -1.80); hp = lambda q: hd + xh * q[0] + yh * q[1] + zf * q[2]
    for n in ('h_head', 'h_eye'): put(n, xh, yh, zf, hd)
    rx = lambda a: (xh, yh * math.cos(a) + zf * math.sin(a), zf * math.cos(a) - yh * math.sin(a)); put('h_lid', *rx(lid), hp((0, .02, -.33)))
    put('h_beak', *rx(gape), hp((0, -.28, -.30))); x, y, z = rx(-gape); put('h_beak', x, -y, z, hp((0, -.32, -.30)))
    a, e = B + (0, .12, -.98), hd + zf * .02; u, v = u_(np.array((0, .75, -.75))), u_(zf * .75 + (0, -.6, 0)); far = np.clip(np.linalg.norm(a - e) * 1.07, 1.84, 2.1 * 1.04); lo, hi = 0., 2.8
    for _ in range(9):
        k = (lo + hi) / 2; t = np.linspace(0, 1, 6)[:, None]; P = a * (1 - t) ** 3 + 3 * (a + u * k) * t * (1 - t) ** 2 + 3 * (e + v * k) * t * t * (1 - t) + e * t ** 3; lo, hi = (lo, k) if np.linalg.norm(np.diff(P, axis=0), axis=1).sum() > far else (k, hi)
    for _ in range(3):
        P[5] = e
        for i in (4, 3, 2, 1): P[i] = P[i + 1] + u_(P[i] - P[i + 1]) * far / 5
        P[0] = a
        for i in range(5): P[i + 1] = P[i] + u_(P[i + 1] - P[i]) * far / 5
    for i in range(5): limb('h_neck', P[i], P[i + 1], .42, 1, I[0] * (1 - i / 4) + xh * i / 4)
    def ram(a, b, pin): y = u_(b - a); x = u_(pin - y * (pin @ y)); put('h_barrel', x, y, np.cross(x, y), a); put('h_rod', x, -y, -np.cross(x, y), b)
    for i in range(3):
        hip, foot = B + H[i], F[i] + (0, (1.15 if i == lift else 0) + .17, 0) + (0, 0, -.35 * (i == lift)); d = foot - hip; n = np.linalg.norm(d); d = d / n; out = u_(F[i]) + (0, .85, 0); out = u_(out - d * (out @ d)); pin = np.cross(d, out); x = (L1 ** 2 - L2 ** 2 + n * n) / 2 / n; knee = hip + d * x + out * math.sqrt(max(L1 ** 2 - x * x, 0))
        limb('h_thigh', hip, knee, L1, -1, pin); limb('h_shin', knee, foot, L2, -1, pin); put('h_foot', *I, foot)
        for j, w in enumerate((0, -math.tau / 3, math.tau / 3)):
            R = town.rot(math.degrees(w)); q = R @ town.rot(0, -38 if i == lift else 0); put('h_toe', *q.T, foot + R @ (0, -.055, -.069))
        s = u_(B + (0, -.38, .05) - hip); px = u_(pin); pz = u_(s - px * (s @ px)); put('h_yoke', px, np.cross(pz, px), pz, hip)
        def fr(a, b, l): y = (a - b); k = np.linalg.norm(y); y = y / k; x = u_(pin - y * (pin @ y)); z = np.cross(x, y); return lambda q: a + x * q[0] + y * q[1] * k / l + z * q[2]
        T, Sh = fr(hip, knee, L1), fr(knee, foot, L2); ram(B + H[i] * (.45, 1, .45) + (0, -.20, 0), T((0, -.70, .24)), px); ram(T((0, -.90, .24)), Sh((0, -.28, .25)), px)
SHOW.update(heron=(heron, 9.0, [((-5.5, 1.6, -7.5), (0, 3.2, -.3), 48), ((6.5, 3.2, 6.0), (0, 3.2, 0), 48), ((1.6, 1.6, -4.6), (0, 5.4, -1.6), 42), ((-2.6, 1.6, 2.4), (0, 4.2, 0), 55)]),
            heron_face=(lambda m, r: heron(m, r, look=(-.1, -.3, -1), gape=.20, lid=1.0), 9.0, [((-.9, 4.7, -5.6), (0, 5.8, -2.3), 26), ((-1.9, 5.4, -3.4), (0, 5.75, -2.3), 30), ((1.6, 6.9, -.4), (0, 5.8, -1.9), 34), ((.5, 4.2, -2.4), (0, 5.8, -2.3), 38)]),
            heron_leg=(lambda m, r: heron(m, r, lift=0), 9.0, [((-3.2, 1.6, -2.6), (-1.0, .6, -1.2), 45), ((-2.7, 1.6, -3.2), (-.9, 3.6, -.7), 50), ((-1.2, 1.7, -.9), (1.0, .25, -1.0), 42), ((2.6, 2.6, .6), (.7, 4.0, -.4), 40)]))
def worn(m, r):                                               # belt and holster where game/rig.gd hangs them
    with m.at((0, .24, 0)):
        put('belt', m)
        with m.at((.215, 0, .03)): put('holster', m)
def armed(m, r):                                              # and the revolver in it, as game/rig.gd's holster_it has it
    worn(m, r); B = (0, 0.034, -0.108)
    with m.at((.215, .29, .0975), pitch=-90 - 2.29):
        put('gun_frame', m); [m.at(q).__enter__() and (put(n, m), m.stack.pop()) for n, q in (('gun_barrel', B), ('gun_cylinder', (B[0], B[1] + .044, B[2] + .066)), ('gun_hammer', (0, .058, .026)), ('gun_trigger', (0, .026, -.036)))]
def swinging(m, r):                                           # the church bell with its clapper in it, from underneath
    with m.at((0, 3.2, 0)):
        put('churchbell', m)
        with m.at((0, -.21, 0), pitch=12): put('clapper', m)
SHOW.update(t_armed=(armed, .8, [((.62, .70, -.25), (.20, .22, .05), 26), ((.10, .95, -.02), (.21, .22, .06), 24), ((.80, .25, .05), (.215, .17, .04), 22), ((.0, .20, .55), (.21, .20, .04), 26)]), t_worn=(worn, .8, [((.55, .75, -.25), (.17, .20, .02), 26), ((-.1, .85, -.45), (.05, .22, -.08), 34)]), bell_under=(swinging, 4.0, [((1.6, 1.0, 1.8), (.1, 2.8, 0), 36), ((-1.6, 3.6, -1.9), (.1, 3.1, 0), 36)]),
            buoy_near=(lambda m, r: m.at((0, .7, 0)).__enter__() and (put('buoy', m), m.stack.pop()), 2.0, [((1.3, 1.5, 1.1), (0, 1.0, 0), 34), ((1.2, .4, -1.2), (0, .55, 0), 34)]), t_cat2=(held('ironcat', y=.16), .62, [((-.12, .33, -.50), (0, .20, 0), 32), ((.35, .30, .45), (0, .14, 0), 32)]))
SHOW.update(heron_lit=(lambda m, r: heron(m, r, look=(-.05, -.62, -1), gape=.12, lid=.42), 9.0, [((-.4, 1.65, -7.0), (0, 5.6, -2), 30), ((-3.2, 1.65, -5.0), (0, 5.6, -2), 32), ((.3, 1.65, -9.0), (0, 4.0, 0), 50), ((-.6, 4.6, -5.0), (0, 5.8, -2.2), 22)])); LIT = {'heron_lit'}
import underfoot as uf
SHOW.update(broom_near=(lambda m, r: p.broom(m, r), 1.6, [((.55, .75, .75), (0, .28, 0), 40), ((.28, .22, .34), (0, .14, 0), 42)]), nook=(lambda m, r: p.nook(m, r, 'blue'), 1.8, [((.25, .95, 1.5), (0, .3, .2), 48)]), well_near=(p.well, 2.6, [((1.9, .9, 1.5), (0, .45, 0), 40), ((.0, .35, 1.75), (0, .3, 0), 36)]),
            grating=(lambda m, r: uf.grating(m, r), 1.4, [((.45, .55, .75), (0, 0, 0), 46)]), cover=(lambda m, r: uf.cover(m, r), 1.4, [((.45, .55, .75), (0, 0, 0), 46)]), flaps=(lambda m, r: uf.flaps(m, r), 1.9, [((.9, .8, 1.1), (0, 0, 0), 56)]), pew_back=(p.pew, 2.2, [((1.6, 1.4, -1.1), (.3, .65, -.2), 46), ((-.9, .5, -1.4), (-.5, .7, -.2), 40)]))
def front(seed, peep=False):                                            # a whole house as it stands in its street, turned to face you
    h = next(h for r in town.plots().values() for h in r if h['seed'] == seed); cam = lambda e, at, f: (e, at, f); g = float(town.lies(h['x'], h['z'])) - h['base']
    def f(m, r):
        q = Mesh(); town.house(q, **h); R, t = m.stack[-1]; W = town.rot(-h['yaw']); o = np.array((h['x'], h['base'], h['z']))
        for i in range(len(q.P)): m.P.append((q.P[i] - o) @ W.T @ R.T + t); m.N.append(q.N[i] @ W.T @ R.T); [getattr(m, k).append(getattr(q, k)[i]) for k in 'CKSG']
    d = h['d'] / 2; u = ((h.get('door') or .5) - .5) * h['w']; H = h['n'] * h.get('sh', 2.9)
    if peep:                                                    # nose to a window, by day and with a lantern
        L, k = h['w'], max(1, int((h['w'] - .9) // 2.05)); k -= k > 1 and L / (k + 1) < 2.16; X = [L * (i + 1) / (k + 1) - L / 2 for i in range(k)]; x = max(X, key=lambda q: abs(q - u))
        return f, 12., [cam((x + .15, 1.65, d + 1.3), (x, 1.55, d), 60), cam((x - .45, 1.6, d + .55), (x + .1, 1.4, d - 1.2), 70), (*cam((x - .15, 1.62, d + .75), (x + .05, 1.35, d - 1.2), 70), (x + .28, 1.45, d + .45)), (*cam((x - .15, 1.62, d + .75), (x + .05, 1.35, d - 1.2), 70), (x - .30, 1.75, d + .30))]
    return f, 12., [cam((0, 1.7, d + 7.5), (0, H * .5, d), 62), cam((-h['w'] * .75, 1.7, d + 4.5), (0, H * .55, d), 62), cam((u + .6, 1.65, d + 2.0), (u, 1.6, d), 66), cam((h['w'] * .22, H - 1.6, d + 2.4), (h['w'] * .22, H - 1.2, d), 60)]
SHOW.update({f'front{s}': front(s) for s in (1, 4, 5, 8, 22, 34, 44, 46)}); SHOW.update({f'peep{s}': front(s, True) for s in (1, 4, 5, 8, 22, 34, 35, 44, 46)})
def oldwall(m, r):                                                       # what the gables and backs carry (gables.py)
    import gables as g
    m.quad((-3.6, -1, 0), (3.6, -1, 0), (3.6, 5, 0), (-3.6, 5, 0), '#e2d3b4', PLASTER, (0, 0, 1)); on = rgb('#e2d3b4')
    g.walled_up(m, -2.4, .2, .95, 1.35, np.random.default_rng(1), on); g.walled_up(m, -.6, .2, .95, 1.35, np.random.default_rng(6), on); g.light(m, 1.0, .9, np.random.default_rng(3)); g.doves(m, 2.5, .2, np.random.default_rng(4)); g.hoist(m, 0, 2.5, 4.2, np.random.default_rng(5), on)
SHOW['oldwall'] = (oldwall, 7., [((0, 2, 8.5), (0, 2, 0), 50), ((-1.5, 1.5, 2.6), (-1.5, .85, 0), 60), ((1.7, 1.2, 2.4), (1.8, .75, 0), 66), ((1.6, 3.2, 3), (.1, 3.6, .3), 60)])
if __name__ == '__main__':
    names = sys.argv[1:] or list(SHOW); res, meta = {}, {}
    for i, n in enumerate(names):
        m = Mesh(); f, d, *cams = SHOW[n]; x = 30.0 * (i % 12); z = 30.0 * (i // 12)
        with m.at((x, Y, z)):
            m.quad((-6, 0, 6), (6, 0, 6), (6, 0, -6), (-6, 0, -6), '#8f8a80', PLAIN)
            f(m, np.random.default_rng(5))
        P = np.concatenate(m.P); q = P[2:]; lo, hi = q.min((0, 1)), q.max((0, 1))
        res[n] = finish(m, Scene(P, np.concatenate(m.C)), .5, 48, soft=.25, weld=2e-5 if n[:2] == 't_' else 1e-3); meta[n] = dict(at=[x, Y, z], hi=float(hi[1] - Y), d=d, tris=len(P) - 2, lamp=float(n in LIT), **(dict(cams=cams[0]) if cams else {}))
    write('../build/show.bin', res, meta); print({k: v['tris'] for k, v in meta.items()})
