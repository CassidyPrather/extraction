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
SHOW.update(stand=(lambda m, r: town.bandstand(m, 0, 0, 0, r), 9.5), hull=(lambda m, r: town.hull(m, 5.2, 1.7, .75, BLUE, r), 5.2), wheel=(lambda m, r: m.at((0, 3.4, 0)).__enter__() and (p.waterwheel(m, r), m.stack.pop()), 9.0), seat=(lambda m, r: p.treebench(m, r), 6.0), oven=(p.oven, 3.6), dresser=(p.dresser, 3.0), desk=(p.desk, 2.4), rack=(p.bread_rack, 3.0), sack=(p.sack, 1.4), hopper=(p.hopper, 2.4), font=(p.font, 2.0))
SHOW.update(works=(lambda m, r: (church.clock_works(m, .9), church.clock_weights(m, .7, r)), 2.0), worksb=(lambda m, r: m.at((0, 0, 0), yaw=180).__enter__() and (church.clock_works(m, .9), m.stack.pop()), 1.6), pair=(lambda m, r: town.leaves(m, 0, .8, 0, 2.1, .3, town.SAGE, 0, r), 2.6))
G = ['#d9a441', '#c98a35', '#7f8c45']
SHOW.update(poplar=(lambda m, r: town.leaf_tree(m, 0, 0, 0, 1, 3, G, True, 2), 13.0), oak=(lambda m, r: town.leaf_tree(m, 0, 0, 0, 1, 4, G, False, 2), 9.0), oak1=(lambda m, r: town.leaf_tree(m, 0, 0, 0, 1, 7, G, False, 1), 9.0), oak0=(lambda m, r: town.leaf_tree(m, 0, 0, 0, 1, 8, G, False, 0), 9.0), poplar0=(lambda m, r: town.leaf_tree(m, 0, 0, 0, 1, 3, G, True, 0), 13.0), rock=(lambda m, r: town.rock(m, 0, .3, 0, 1, 5), 3.6))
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
if __name__ == '__main__':
    names = sys.argv[1:] or list(SHOW); res, meta = {}, {}
    for i, n in enumerate(names):
        m = Mesh(); f, d = SHOW[n]; x = 30.0 * (i % 12); z = 30.0 * (i // 12)
        with m.at((x, Y, z)):
            m.quad((-6, 0, 6), (6, 0, 6), (6, 0, -6), (-6, 0, -6), '#8f8a80', PLAIN)
            f(m, np.random.default_rng(5))
        P = np.concatenate(m.P); q = P[2:]; lo, hi = q.min((0, 1)), q.max((0, 1))
        res[n] = finish(m, Scene(P, np.concatenate(m.C)), .5, 48, soft=.25); meta[n] = dict(at=[x, Y, z], hi=float(hi[1] - Y), d=d, tris=len(P) - 2)
    write('../build/show.bin', res, meta); print({k: v['tris'] for k, v in meta.items()})
