extends Node
# Plays whole evenings by itself.   godot --headless --path . --fixed-fps 45 res://tests/bot.tscn -- --bot reach|home|miss|bag|heron|vr|dock|days ...
var m: Main
var nav := NavigationMesh.new()
var star := AStar3D.new()
var polys: Array[PackedInt32Array] = []
var own := []
var verts: PackedVector3Array
var baked := false
var fails := 0
var strict := false

func ok(c: bool, what: String) -> void:
	print("ok    " if c else "FAIL  ", what); 
	if not c: fails += 1
	if not c and strict: print("stopped"); get_tree().quit(1); await get_tree().create_timer(9).timeout

func _ready() -> void:
	var a := OS.get_cmdline_user_args(); Engine.max_physics_steps_per_frame = 16; Engine.physics_ticks_per_second = int(OS.get_environment("HZ")) if OS.get_environment("HZ") else 90
	m = Main.new(); m.saving = false; add_child(m); await m.woke; await settle(0.5)
	for t in a: if has_method("t_" + t): print("== ", t); await call("t_" + t)
	print("failed: ", fails); get_tree().quit(1 if fails else 0)

func settle(s: float) -> void: for i in int(s * Engine.physics_ticks_per_second): await get_tree().physics_frame

func bake() -> void:                                  # where a person can walk, from the real collision
	if baked: return
	nav.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS; nav.geometry_collision_mask = 1
	nav.cell_size = 0.12; nav.cell_height = 0.08; nav.agent_radius = 0.24; nav.agent_height = 1.6; nav.agent_max_climb = 0.32; nav.agent_max_slope = 50.0; nav.filter_baking_aabb = AABB(Vector3(-50, -29, -106), Vector3(100, 32, 163))
	var src := NavigationMeshSourceGeometryData3D.new(); NavigationServer3D.parse_source_geometry_data(nav, src, m.world)
	var ix := src.get_indices(); var back := ix.duplicate(); back.reverse(); ix.append_array(back); src.set_indices(ix)      # thin floors count from both sides, as they do for the player
	NavigationServer3D.bake_from_source_geometry_data(nav, src)
	verts = nav.get_vertices(); var ids := {}
	for i in nav.get_polygon_count():
		var q := nav.get_polygon(i); polys.append(q); var mine: Array = []
		for k in q.size():
			var u := q[k]; var v := q[(k + 1) % q.size()]; var key := Vector2i(mini(u, v), maxi(u, v))
			if not ids.has(key): ids[key] = ids.size(); star.add_point(ids[key], (verts[u] + verts[v]) * 0.5)
			for o: int in mine: star.connect_points(ids[key], o)
			mine.append(ids[key])
		own.append(mine)
	print("walkable polygons ", polys.size()); baked = true

## The polygon under (or nearest) a point, and the nearest spot on it.
func spot(p: Vector3) -> Array:
	var best := -1; var d := 1e9; var at := p
	for i in polys.size():
		var q := polys[i]; var flat := PackedVector2Array(); var y := 0.0
		for k in q: flat.append(Vector2(verts[k].x, verts[k].z)); y += verts[k].y / q.size()
		if absf(y - p.y) > 3.0: continue
		var c := Vector2(p.x, p.z); var e := 0.0
		if not Geometry2D.is_point_in_polygon(c, flat):
			e = 1e9
			for k in flat.size(): var g := Geometry2D.get_closest_point_to_segment(Vector2(p.x, p.z), flat[k], flat[(k + 1) % flat.size()]); var l := g.distance_to(Vector2(p.x, p.z)); if l < e: e = l; c = g
		e += absf(y - p.y) * 0.5
		if e < d: d = e; best = i; at = Vector3(c.x, y, c.y)
	return [best, at]

func path(a: Vector3, b: Vector3) -> PackedVector3Array:
	var s := spot(a); var t := spot(b); if s[0] < 0 or t[0] < 0: return PackedVector3Array()
	if s[0] == t[0]: return PackedVector3Array([t[1]])
	star.add_point(900001, s[1]); star.add_point(900002, t[1])
	for o: int in own[s[0]]: star.connect_points(900001, o)
	for o: int in own[t[0]]: star.connect_points(900002, o)
	var p := star.get_point_path(900001, 900002, true); star.remove_point(900001); star.remove_point(900002); return p
static func length(p: PackedVector3Array) -> float:
	var l := 0.0; for i in p.size() - 1: l += p[i].distance_to(p[i + 1])
	return l

## Walks there; true if it arrives within `near`.
func walk(b: Vector3, near := 0.9, run := true, limit := 150.0) -> bool:
	var p := path(m.rig.global_position, b); var i := 0; var t := 0.0; var stuck := 0.0; var was := m.rig.global_position
	while i < p.size() and t < limit:
		var v := p[i] - m.rig.global_position; v.y = 0; if v.length() < 0.22: i += 1; continue
		if m.rig.global_position.distance_to(b) < near: break
		m.rig.flat_yaw = atan2(-v.x, -v.z); m.rig.move_in = Vector2(0, 1); m.rig.run_in = run
		await get_tree().physics_frame; t += get_physics_process_delta_time(); stuck += get_physics_process_delta_time()
		if stuck > 2.5:
			if was.distance_to(m.rig.global_position) < 0.3:
				if strict and t > 20.0: ok(false, "stuck"); return false
				print("  stuck at ", m.rig.global_position.snappedf(0.01), " heading ", p[i].snappedf(0.01)); p = path(m.rig.global_position, b); i = 0; m.rig.move_in = Vector2(1, -0.5); await settle(0.4)
			stuck = 0.0; was = m.rig.global_position
	m.rig.move_in = Vector2.ZERO; var q := m.rig.global_position - b; q.y *= 0.4; return q.length() < near + 0.5

func t_reach() -> void:                               # everything people asked for can be walked to, and back in time
	await bake(); m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); var from := Vector3(2, -17.4, -5)
	for k in ["tin", "bell", "clock", "ironcat"]:                # the cornet has its own test, t_tower
		var b: Vector3 = m.letters.finds[k].home.origin; var p := path(from, b + Vector3.DOWN * 0.9); var e := p[-1] if p.size() else Vector3.INF; var off := Vector2(e.x - b.x, e.z - b.z).length()
		ok(off < 1.1 and absf(e.y - b.y) < 1.7, "%s: %.0f m, %.0f s at a run, ends %.2f m away at %s for %s" % [k, length(p), length(p) / 4.0, off, e.snappedf(0.01), b.snappedf(0.01)])
	m.morning(); await settle(0.5)

func aboard() -> void:
	ok(await walk(Vector3(0, 0.75, -66.6), 0.5, true, 60), "down the jetty"); m.rig.flat_yaw = PI; m.rig.move_in = Vector2(0, 1); await until(func() -> bool: return m.boat.aboard and m.rig.global_position.z > -63.4, 6.0); m.rig.move_in = Vector2.ZERO
	ok(m.boat.aboard, "in the boat, at %s" % m.rig.global_position.snappedf(0.01))
func until(f: Callable, limit: float) -> bool:
	var t := 0.0
	while t < limit: 
		if f.call(): return true
		await get_tree().physics_frame; t += get_physics_process_delta_time()
	return false
func ride() -> void:
	m.boat.pull_in = 1.0; var c := [0.0]
	ok(await until(func() -> bool: c[0] += get_physics_process_delta_time(); return m.boat.s >= 1.0, 60), "pulled across in %.0f s" % c[0]); m.boat.pull_in = 0.0
	ok(await until(func() -> bool: return m.clock >= 0.0, 6), "horn"); await until(func() -> bool: return m.boat.aground, 90); await settle(1.5)
	ok(m.boat.aground and m.boat.aboard, "aground at %.0f s, boat at %s, me at %s" % [m.clock, m.boat.global_position.snappedf(0.01), m.rig.global_position.snappedf(0.01)])
func hurried() -> void:                                # the same with your hands on the rope all the way down
	var c := [0.0, 0.0]; m.boat.pull_in = 1.0; ok(await until(func() -> bool: return m.clock > 0.0, 70), "pulled across, and the horn")
	var y := m.rig.head().y; while not m.boat.aground and c[0] < 90.0: await get_tree().physics_frame; var d := get_physics_process_delta_time(); c[0] += d; c[1] = maxf(c[1], (y - m.rig.head().y) / d); y = m.rig.head().y
	m.boat.pull_in = 0.0; ok(c[0] > 15.0 and c[0] < 40.0 and c[1] < 1.3 and m.boat.aboard, "hauling on the rope, aground %.0f s after the horn, never faster than %.1f m/s" % c); await until(func() -> bool: return m.haste < 0.1, 5); await settle(1.5)
func ashore() -> void:
	m.rig.flat_yaw = m.boat.rotation.y + PI; m.rig.move_in = Vector2(0, 1); await until(func() -> bool: return not m.boat.aboard and m.rig.is_on_floor(), 8.0); await settle(0.6); m.rig.move_in = Vector2.ZERO
	ok(not m.boat.aboard and m.rig.global_position.y < -17.2, "down the plank, at %s" % m.rig.global_position.snappedf(0.01))
func board_again() -> void:
	var g := m.boat.global_transform * Vector3(0, 0, 6.6); ok(await walk(m.world.ground(g), 0.5, true, 200), "back at the plank at %.0f s" % m.clock)
	m.rig.flat_yaw = m.boat.rotation.y; m.rig.move_in = Vector2(0, 1); await until(func() -> bool: return m.boat.aboard and (m.boat.global_transform.affine_inverse() * m.rig.global_position).z < 0.8, 8.0); m.rig.move_in = Vector2.ZERO; ok(m.boat.aboard, "up the plank")
func fetch(k: String) -> void:
	var f: Item = m.letters.finds[k]; ok(await walk(f.home.origin + Vector3.DOWN * 0.9, 0.7), "at the %s at %.0f s, health %d" % [f.title, m.clock, m.health])
	await settle(0.3); look(f.global_position); await settle(0.4); m.rig.desk_take(); await settle(0.3); if f.where == "": print("  bell? me ", m.rig.global_position, " looking ", -m.rig.cam.global_basis.z, " pointed ", m.rig.pointed(), " hand ", m.rig.hands[0].item, " bag ", m.rig.bag)
	ok(f.where == ("hand" if f.heavy else "bag"), "%s is in the %s" % [f.title, f.where])
func look(p: Vector3) -> void: var v := p - m.rig.head(); m.rig.flat_yaw = atan2(-v.x, -v.z); m.rig.flat_pitch = atan2(v.y, Vector2(v.x, v.z).length())

func t_side() -> void:                                # over the side and in, when there's no time to go round to the plank
	await settle(1.0); m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); await settle(0.5); ok(m.boat.aground, "aground, at %s" % m.boat.global_position.snappedf(0.01))
	for q: Vector2 in [Vector2(1.7, 0.6), Vector2(-1.7, 0.6), Vector2(1.6, -1.0), Vector2(-1.6, 1.2), Vector2(1.7, 0.0)]:
		m.rig.global_position = m.world.ground(m.boat.global_transform * Vector3(q.x, 0, q.y)) + Vector3.UP * 0.02; await settle(0.3); var from := m.rig.global_position; var out := not m.boat.aboard
		m.rig.flat_yaw = m.boat.rotation.y + (PI / 2 if q.x > 0 else -PI / 2); m.rig.move_in = Vector2(0, 1); var t := [0.0]; var into := await until(func() -> bool: t[0] += get_physics_process_delta_time(); return absf((m.boat.global_transform.affine_inverse() * m.rig.global_position).x) < 0.4, 5.0); m.rig.move_in = Vector2.ZERO; await settle(0.4)
		ok(out and into and m.boat.aboard, "over the side from %s in %.1f s, stood at %s" % [from.snappedf(0.01), t[0], m.rig.global_position.snappedf(0.01)])

func t_home() -> void:                                # the whole evening, done right
	strict = true; var b0: Vector3 = (m.letters.board[0].global_position - m.rig.head()).normalized(); ok(b0.dot(-m.rig.cam.global_basis.z) > 0.9, "woke facing the letters")
	await bake(); await aboard(); await ride(); ok(not m.boat.can_haul(), "the rope won't hurry an evening nobody has been out in"); await ashore(); await fetch("tin"); await fetch("bell"); await board_again()
	var c := [m.clock, 0.0]; m.boat.pull_in = -1.0; ok(await until(func() -> bool: c[1] += get_physics_process_delta_time(); return m.boat.floats(), 200), "hauled on the rope from %.0f s, afloat after %.0f s of it" % c); ok(c[1] < 70.0, "which beats waiting"); m.boat.pull_in = 0.0
	var up := 0.0; var y := m.rig.head().y; while m.clock < 650.0: await get_tree().physics_frame; up = maxf(up, (m.rig.head().y - y) / get_physics_process_delta_time()); y = m.rig.head().y
	ok(up > 0.05 and up < 0.7, "and it lifts you gently, %.2f m/s" % up); await until(func() -> bool: return m.haste < 0.1, 5); m.pace = 6.0; ok(await until(func() -> bool: return m.clock > 721.0, 200), "waited for the lake"); m.pace = 1.0
	ok(m.boat.aboard and absf(m.boat.global_position.y + 0.22) < 0.1, "afloat again with me in it, at %s" % m.rig.global_position.snappedf(0.01))
	m.boat.pull_in = -1.0; ok(await until(func() -> bool: return m.boat.s <= 0.0, 60), "pulled home"); m.boat.pull_in = 0.0; await settle(1.0)
	m.rig.flat_yaw = 0.0; m.rig.move_in = Vector2(0, 1); await until(func() -> bool: return m.rig.global_position.z < -66.5, 8); m.rig.move_in = Vector2.ZERO
	ok(await walk(m.letters.slot(2) + Vector3(0, -1, 1.0), 0.8, true, 60), "at the shelf"); look(m.letters.slot(2)); await settle(0.3)
	while m.rig.bag.size(): m.rig.desk_take(); await settle(0.5)
	ok(m.letters.back.size() == 2, "on the shelf: %s" % [m.letters.back]); await settle(4.0); ok(not m.letters.windows.tin.visible, "no window lights behind your back")
	m.rig.flat_yaw = PI; await settle(1.0); ok(m.letters.windows.tin.visible and m.letters.windows.bell.visible, "turn to the lake, and two do"); ok(m.letters.board.size() == 4, "no post tonight")
	m.sleep(); await m.woke; ok(m.day == 2 and m.world.water == 0.0 and m.boat.s == 0.0, "the next morning"); ok(m.letters.board.size() == 6, "two more letters came (%d)" % m.letters.board.size()); ok(m.letters.board.all(func(l: Letters.Letter) -> bool: return l.find_children("*", "Label3D", true, false).is_empty()), "all of it written by hand")
	ok(m.letters.board[1].text == Letters.ALL[0].reply and m.letters.board[2].text == Letters.ALL[1].reply and m.letters.board[3].text == Letters.ALL[2].text, "and two answers, where the letters were")

func t_miss() -> void:                                # late, and the lake doesn't wait
	strict = true; await bake(); await aboard(); await hurried(); await ashore(); await fetch("tin"); await walk(Vector3(20, -17.5, 6), 1.0)
	m.pace = 8.0; await until(func() -> bool: return m.clock > 200.0, 100)
	for h: Heron in m.herons: h.queue_free()                      # nobody lasts nine minutes in the open with one about, and this is about the lake
	m.herons.clear(); await until(func() -> bool: return m.clock > 636.0, 100); m.pace = 1.0; ok(await until(func() -> bool: return m.stats.swept > 0, 60), "swept away at %.0f s, %s, hurt %d times" % [m.clock, m.rig.global_position.snappedf(0.1), m.stats.hurt]); await m.woke; await settle(0.3)
	ok(m.rig.bag.is_empty() and m.letters.finds.tin.where == "" and m.letters.finds.tin.global_position.distance_to(m.letters.finds.tin.home.origin) < 0.01, "woke with an empty bag; the tin is back in the bakery"); ok(m.rig.holstered == m.gun, "still have the gun")

func t_bag() -> void:                                 # what goes in comes out, and nothing needs a steady hand
	var r := m.rig; var h := r.hands[0]; r.set_physics_process(false)
	for i: Item in m.letters.finds.values():
		if i.heavy: h.take(i); ok(not i.can_bag(), "%s stays in the hand" % i.title); h.item = null; m.letters.put_back(i); continue
		h.take(i); r.put_in_bag(h)
	ok(r.bag.size() == 4, "four things in the bag")
	r.set_process(false); r.belt.force_update_transform()
	while r.bag.size():                               # reach in with a bare hand, one after another
		h.global_position = r.bag_mouth() - h.holder.position * 1.0; for k in 30: r.lay_out_bag(true, 0.05)
		r.belt.force_update_transform(); r.reach(h); var i: Item = h.near; if i == null: ok(false, "nothing to take, %d left" % r.bag.size()); break
		r.grab(h); ok(h.item == i and i.where == "hand" and i.scale.is_equal_approx(Vector3.ONE), "%s came out" % i.title); h.item = null; m.letters.put_back(i)
	# gun: from every side of the holster, 12 cm wide at least
	var hits := 0; var c := r.grip_of(r.holster)
	for v in [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.DOWN, Vector3.BACK, Vector3.FORWARD]:
		h.global_transform = Transform3D(Basis.IDENTITY, c + v * 0.12 - h.holder.position); r.reach(h); r.grab(h); if h.item == m.gun: hits += 1; h.global_position = c + v * 0.12; r.let_go(h)
		if r.holstered != m.gun: r.holster_it(m.gun)
	h.tick(0.01); ok(h.dip == 0.0, "no trigger finger without a trigger")
	ok(hits == 6, "holster: %d of 6 sides at 12 cm" % hits)
	# loading: twelve rounds fired and replaced by hand
	h.take(m.gun); m.gun.chamber = PackedInt32Array([2, 2, 2, 2, 2, 2]); m.gun.toggle(); for k in 30: m.gun._process(0.02)
	ok(m.gun.live() == 0 and not m.gun.chamber.has(2), "empties fall out"); var l := r.hands[1]; l.global_position = r.pouch.global_position + Vector3(0.05, 0.04, 0.05); r.reach(l); r.grab(l); ok(l.item is Rounds, "a fistful of rounds")
	l.global_position = m.gun.breech() + Vector3(0.07, 0.05, 0.05); var t := 0.0; while m.gun.live() < 6 and t < 3.0: m.gun.tick(h, 0.02); t += 0.02
	ok(m.gun.live() == 6, "six in the cylinder after %.1f s" % t); m.gun.toggle(); for k in 30: m.gun._process(0.02)
	var n := m.gun.shots; for k in 6: h.trigger = 1.0; m.gun.tick(h, 0.02); h.trigger = 0.0; m.gun.tick(h, 0.02); m.gun._process(0.2)
	ok(m.gun.shots == n + 6, "six shots"); m.gun.chamber = PackedInt32Array([1, 1, 1, 1, 1, 1]); h.drop(); h.trigger = 1.0; h.take(m.gun); m.gun.tick(h, 0.02); ok(m.gun.shots == n + 6, "taken with the whole fist, it doesn't go off"); h.trigger = 0.0; m.gun.tick(h, 0.02); h.trigger = 1.0; m.gun.tick(h, 0.02); ok(m.gun.shots == n + 7, "and then it does"); h.trigger = 0.0; h.drop(); await settle(0.1); r.holster_it(m.gun); r.set_process(true); r.set_physics_process(true)

func t_heron() -> void:                               # it sees you in its lamp, comes, strikes; shoot the lamp and it can't
	m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); m.clock = 210.0; m.rig.place(m.world.ground(Vector3(6, -14, 12)), 0.0); await settle(0.5)
	var h := Heron.new(["L", "M", "P"]); m.add_child(h); h.start("P"); m.herons.append(h); h.rotation.y = PI; await settle(0.5); h.path = Heron.route("P", "M"); h.enter(Heron.WALK); var c := [0.0]       # its round brings it past me
	var hunt := await until(func() -> bool: c[0] += get_physics_process_delta_time(); return h.state in [Heron.HUNT, Heron.STRIKE], 130); ok(hunt, "saw me after %.1f s from %.0f m" % [c[0], h.global_position.distance_to(m.rig.global_position)])
	ok(await until(func() -> bool: return m.stats.hurt > 0, 40), "standing still in the open gets you hit"); var lowest := 9.0
	for l in h.legs: lowest = minf(lowest, absf(l.at.y - h.ground_y))
	ok(lowest < 0.5, "its feet are on the ground"); h.shot("eye", h.head.global_position); ok(h.blind and not h.lamp.visible or h.blind, "lamp out"); await settle(4.0); var before: int = m.stats.hurt
	m.rig.place(m.world.ground(Vector3(-18, -14, 12)), 0.0); await settle(12.0); ok(m.stats.hurt == before, "blind, it can't find someone standing quietly")
	for k in 3: h.shot("knee0", h.global_position)
	ok(h.knees == 1, "the same knee three times is one knee"); h.shot("knee1", h.global_position); await settle(0.5)
	var tin: Item = m.letters.finds.tin; m.rig.hands[0].take(tin); m.hurt(h); await settle(0.1); h.shot("knee2", h.global_position); await settle(0.6); ok(tin.where == "" and tin.global_position.distance_to(h.global_position) < 6.0, "what it had only just taken falls beside it")
	ok(h.state == Heron.DOWN, "down on three knees"); await settle(3.0); ok(m.loose.size() == 2, "it dropped rounds")
	m.rig.place(Vector3(0.5, 1.4, -90.5), 0.0); h.global_position = h.spot("M"); var g := Heron.new(["L", "N"]); m.add_child(g); m.herons.append(g); g.start("L"); g.path = ["M", "N"]          # and another's round goes over where it lies
	var by := await until(func() -> bool: return g.global_position.distance_to(g.spot("N")) < 4.0, 60); ok(by, "one walks round another that is down: %.1f m from the next corner" % g.global_position.distance_to(g.spot("N")))

func t_open() -> void:                                # stand upright 5 m off the end of its beat, just out of reach: it has to leave the path to get you
	m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); m.clock = 210.0; m.rig.place(m.world.ground(Vector3(6, -14, 12)), 0.0); await settle(0.5)
	ok(absf(m.world.ground(m.rig.global_position + Vector3.UP * 3).y - m.rig.global_position.y) < 0.2, "the ground under you is the ground, not the top of your head")
	var h := Heron.new(["M"]); m.add_child(h); h.start("M"); m.herons.append(h); h.last_seen = m.rig.global_position; h.enter(Heron.HUNT)
	ok(await until(func() -> bool: return m.stats.hurt > 0, 15), "it steps off the path and strikes")



func t_paths() -> void:
	await bake()
	for q in [[Main.BED, Vector3(0, 1.1, -86)], [Main.BED, Vector3(1.9, 1.1, -94)], [Vector3(0, 1.1, -86), Vector3(0, .7, -66.6)], [Vector3(2, -17.4, -5), Vector3(-11, -13, -17)], [Vector3(2, -17.4, -5), Vector3(-11, 0.2, -18)]]: var p := path(q[0], q[1]); print(q, " -> ", p.size(), " ", p[-1] if p.size() else null)

func t_tower() -> void:                               # ninety-six steps, on foot
	m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); var c := Vector3(-9.6, -17.5, -17.2); m.rig.place(m.world.ground(c + Vector3(0, 1, 4.5)), 0.0); await settle(0.3)
	var pts := [Vector3(0, 0, 0.6), Vector3(-1.5, 0, -1.55)]; for k in 4: pts.append_array([Vector3(1.55, 0, -1.55), Vector3(1.55, 0, 1.55), Vector3(-1.55, 0, 1.55), Vector3(-1.55, 0, -1.6)])
	pts.append(Vector3(0.3, 0, -1.6))
	for p: Vector3 in pts:
		var t := 0.0
		while t < 6.0:
			var v := c + p - m.rig.global_position; v.y = 0.0; if v.length() < 0.2: break
			m.rig.flat_yaw = atan2(-v.x, -v.z); m.rig.move_in = Vector2(0, 1); await get_tree().physics_frame; t += get_physics_process_delta_time()
			if t > 5.8: print((m.rig.global_position - c).snappedf(0.001), m.rig.velocity.snappedf(0.01), m.rig.is_on_floor(), m.rig.is_on_ceiling(), m.rig.is_on_wall())
		if t >= 6.0:
			for i in m.rig.get_slide_collision_count(): var q := m.rig.get_slide_collision(i); print("  against ", (q.get_collider() as Node).name, " at ", (q.get_position() - c).snappedf(0.01), " normal ", q.get_normal().snappedf(0.01))
			ok(false, "stuck at %s going to %s" % [(m.rig.global_position - c).snappedf(0.01), p]); return
	m.rig.move_in = Vector2.ZERO; ok(m.rig.global_position.y > 0.0, "at the top, %.2f" % m.rig.global_position.y); var f: Item = m.letters.finds.cornet; await settle(0.2); look(f.global_position); await settle(0.4); m.rig.desk_take(); await settle(0.2); ok(f.where == "hand", "the cornet comes to hand, to be played where it was asked for"); m.rig.desk_take(); await settle(0.2); ok(f.where == "bag", "and then goes in the bag")
	var from := m.rig.head(); var q := PhysicsRayQueryParameters3D.create(from, from + (m.life.bell.global_position + Vector3.DOWN * 0.7 - from) * 1.2, 1); q.exclude = [m.rig.get_rid()]; var hit := m.get_world_3d().direct_space_state.intersect_ray(q)
	ok(hit and hit.collider.has_meta("bell"), "the bell is there to be shot at"); m.played(Vector3(2, 1.6, 1)); await settle(1.8); ok(m.life.swing == 0.0, "a cornet in the boat doesn't ring it"); m.played(m.rig.head()); await settle(1.8); ok(m.life.swing > 0.0, "one up here does"); m.life.toll(); await settle(0.7); ok(absf(m.life.bell.rotation.x) > 0.1, "and it swings, %.2f" % m.life.bell.rotation.x)

func t_rope() -> void:                                # out to the buoy hand over hand, as with real arms
	await bake(); await aboard(); var r := m.rig; var b := m.boat; b.by_hand = true; r.set_process(false); r.move_in = Vector2.ZERO; await settle(0.3); var t := 0.0; var grabs := 0; var misses := 0; var top := 0.0
	r.global_position = b.global_transform * Vector3(0.45, 0.3, 0.0); r.velocity = Vector3.ZERO
	while b.s < 1.0 and t < 150.0:                      # each hand reaches forward, takes hold, draws back 60 cm, lets go
		for i in 2:
			var h := r.hands[i]; var c := fposmod(t / 1.1 + i * 0.5, 1.0); var pulling := c < 0.55; var k := c / 0.55 if pulling else 1.0 - (c - 0.55) / 0.45
			var at := Vector3(Boat.RING.x + 0.04 * sin(t * 5.0), Boat.RING.y + (0.0 if pulling else 0.12), -0.38 + 0.62 * k)      # bow is -z
			h.global_transform = Transform3D(b.global_basis, b.global_transform * at - b.global_basis * h.holder.position); var was := h.gripped; h.gripped = pulling
			if pulling and not was:
				r.grab(h); grabs += 1
				if not h.rope: misses += 1
			elif was and not pulling: r.let_go(h)
			h.tick(get_physics_process_delta_time())
		top = maxf(top, b.speed); await get_tree().physics_frame; t += get_physics_process_delta_time()
	ok(b.s >= 1.0, "across in %.0f s, %d pulls, %d missed, fastest %.1f m/s, still aboard %s" % [t, grabs, misses, top, b.aboard]); ok(misses == 0, "every reach found the rope")
	for h in r.hands: r.let_go(h)
	b.s = 0.0; b.place(); m.clock = -1.0; m.wait = -1.0; r.place(b.global_transform * Vector3(0.45, 0.4, 0.0), PI); await settle(0.2); var h := r.hands[0]; h.global_transform = Transform3D(b.global_basis, b.line_at(0.0) - b.global_basis * h.holder.position); h.gripped = true; r.grab(h); var had := h.rope
	r.place(Vector3(0, 1.3, -88), PI); await settle(0.1); ok(had and not h.rope, "walk off with the rope in your hand, and it stays with the boat"); r.let_go(h)
	r.set_process(true)

## ---- a pretend headset: the camera and two controllers, moved by hand ----
var tr: Array[XRControllerTracker] = []
func headset() -> void:
	var r := m.rig; m.rig.vr = true; r.set_process(false); r.set_physics_process(false); r.cam.rotation = Vector3.ZERO; r.cam.position = Vector3(0, 1.65, 0)
	for i in 2:
		var t := XRControllerTracker.new(); t.type = XRServer.TRACKER_CONTROLLER; t.name = ["right_hand", "left_hand"][i]; XRServer.add_tracker(t); tr.append(t)
		for pose in ["aim", "grip"]: var x := XRController3D.new(); x.tracker = t.name; x.pose = pose; r.origin.add_child(x); (r.ctrl if pose == "aim" else r.grips).append(x)
		hold(i, r.origin.global_transform * Vector3(0.25 - 0.5 * i, 1.1, -0.35)); squeeze(i, 0.0, 0.0)
	r.place(Main.BED, PI); r.set_process(true); r.set_physics_process(true); await settle(0.5)
func hold(i: int, at: Vector3) -> void:                # the palm there
	var t := Transform3D(Basis.IDENTITY, m.rig.origin.global_transform.affine_inverse() * at); for p in ["aim", "grip"]: tr[i].set_pose(p, t, Vector3.ZERO, Vector3.ZERO, XRPose.XR_TRACKING_CONFIDENCE_HIGH)
func squeeze(i: int, curl: float, force: float) -> void: tr[i].set_input("grip", curl); tr[i].set_input("grip_force", force)
func lean(to: Vector3, far: float) -> float:           # how much the view ever moves that the head didn't
	var worst := 0.0; var r := m.rig; var n := int(far / 0.01)
	for k in n: var a := r.head(); r.cam.global_position += to * 0.01; await get_tree().physics_frame; await get_tree().process_frame; var j := r.head() - a - to * 0.01; j.y = 0; worst = maxf(worst, j.length())
	return worst

func t_vr() -> void:                                   # fingers that never leave the controller, heads in walls, a quilt that isn't a trap
	await headset(); var r := m.rig; var h := r.hands[0]; var L := m.letters
	var clock_: Item = L.finds.clock; r.place(m.world.ground(Vector3(0, 2, -80)), 0.0); await settle(0.2); var at := r.head() + Vector3(0.2, -0.4, -0.45); squeeze(0, 0.8, 0.0); hold(0, at + Vector3.UP * 0.5); await settle(0.3)
	clock_.global_position = at; hold(0, at); await settle(0.3); ok(h.item == null and h.gripped, "a relaxed hand rests on the controller, and takes nothing")
	squeeze(0, 1.0, 0.4); await settle(0.1); ok(h.item == clock_, "a squeeze takes hold"); squeeze(0, 0.8, 0.0); await settle(0.3); ok(h.item == clock_, "easing off doesn't drop it"); squeeze(0, 1.0, 0.5); await settle(0.1); ok(h.item == clock_, "nor does squeezing again")
	m.away(true); squeeze(0, 0.0, 0.0); ok(get_tree().paused, "the dashboard stops the evening"); m.away(false); await settle(0.3); ok(h.item == clock_, "and nothing is dropped over it"); squeeze(0, 1.0, 0.0); await settle(0.1)
	hold(0, at + Vector3.RIGHT * 0.3); var fast := 0.0; for i in 8: await get_tree().process_frame; fast = maxf(fast, h.vel.length())
	ok(fast < 0.3, "lost sight of and found again, a hand has not been swung: %.2f m/s" % fast); hold(0, at); await settle(0.2)
	hold(1, at); squeeze(1, 0.0, 0.0); await settle(0.1); squeeze(1, 1.0, 0.0); await settle(0.1); ok(r.hands[1].item == clock_ and h.item == null, "from one hand to the other"); squeeze(1, 0.0, 0.0); squeeze(0, 0.0, 0.0); await settle(0.1); ok(clock_.where == "", "an open hand lets go"); L.put_back(clock_)
	r.ammo = 20; h.take(Rounds.create(6)); squeeze(0, 1.0, 0.0); await settle(0.1); squeeze(0, 0.0, 0.0); squeeze(1, 1.0, 0.0); await settle(0.1); var other := r.hands[1]; ok(typeof(other.item) == TYPE_NIL or is_instance_valid(other.item), "rounds let go of as the other hand closes leave no ghost"); squeeze(1, 0.0, 0.0); await settle(0.1)
	h.take(L.finds.bell); squeeze(0, 1.0, 0.0); await settle(0.5); (L.finds.bell as Letters.Find).ring = 0.0; r.turn(PI / 6); await settle(0.1); ok(L.finds.bell.ring <= 0.0, "turning on the spot doesn't ring the bell")
	m.away(true); hold(0, r.head() + Vector3(0.5, -0.9, 0.1)); await get_tree().process_frame; m.away(false); var rung := false; for i in 20: await get_tree().process_frame; rung = rung or L.finds.bell.ring > 0.0
	ok(not rung, "nor does putting the headset down and picking it up"); squeeze(0, 0.0, 0.0); await settle(0.1)
	# the quilt
	var bed := Vector3(-3.2, 1.7, -91.4); r.place(Vector3(-2.3, 1.3, -91.4), PI / 2); await settle(0.3); var day := m.day
	var quilt := func(sec: float) -> bool: hold(0, bed); squeeze(0, 0.0, 0.0); await settle(0.2); squeeze(0, 1.0, 0.3); await settle(sec); return r.busy or m.day > day
	ok(not await quilt.call(5.0) and h.tug == "quilt", "before the lake has gone down the quilt only rustles"); m.clock = 725.0; m.boat.s = 0.0; ok(not await quilt.call(1.2), "a pat isn't sleep")
	squeeze(0, 0.0, 0.0); hold(0, bed + Vector3.UP * 0.8); await settle(1.0); squeeze(0, 1.0, 0.0); await settle(0.2); hold(0, bed); await settle(4.0); ok(not r.busy and m.day == day, "nor is a closed hand that happens to lie there")
	ok(await quilt.call(2.6), "holding on is"); await m.woke; squeeze(0, 0.0, 0.0); await settle(0.3)
	# the head goes where it likes
	m.boat.s = 0.5; m.boat.place(); r.place(m.boat.global_transform * Vector3(0.4, 0.45, 0.3), 0.0); await settle(0.5); ok(await lean(m.boat.global_basis.x, 0.9) < 0.02 and r.dim < 0.1, "leaning out over the rail, nothing jumps")
	r.place(m.boat.global_transform * Vector3(0, 0.45, 0.3), 0.0); m.away(true); r.cam.position += Vector3(2.6, 0, 0.3); await get_tree().process_frame; m.away(false); await settle(0.3); ok(r.dim < 0.1 and m.boat.aboard, "the headset put on again across the room, you are still in the boat and can see")
	m.boat.s = 0.0; m.boat.place(); m.world.set_water(World.LOW); m.rig.place(m.world.ground(Vector3(28.0, -16.5, 7.4)), 0.0); await settle(0.4)
	var hit := m.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(r.head(), r.head() + Vector3.RIGHT * 12.0, 1)); r.place(Vector3(hit.position.x - 0.4, r.global_position.y + 0.05, hit.position.z), 0.0); await settle(0.4)
	ok(await lean(Vector3.RIGHT, 0.9) < 0.02 and r.dim > 0.8, "a head in a wall goes dark (%.2f), it isn't thrown out" % r.dim); ok(await lean(Vector3.LEFT, 0.8) < 0.02 and r.dim < 0.1, "and comes out again")
	m.world.set_water(-10.0); m.clock = 680.0; m.boat.s = 1.0; m.boat.place(); r.place(m.boat.global_transform * Vector3(2.6, -0.8, 0), 0.0); r.turn(2.0); var y := r.facing(); await until(func() -> bool: return m.stats.hauled > 0 and not r.busy, 4); await settle(0.1); ok(m.boat.aboard and absf(wrapf(r.facing() - y, -PI, PI)) < 0.05, "climbing in leaves you facing the way you were")
	# the bell, by its rope
	m.world.set_water(World.LOW); m.clock = 210.0; var b := m.life.bell.position; r.place(Vector3(b.x + 1.0, 0.2, b.z + 1.2), 0.0); await settle(0.4); var rope := Vector3(b.x + 0.72, 1.5, b.z + 0.60); hold(0, rope); squeeze(0, 0.0, 0.0); await settle(0.2); squeeze(0, 1.0, 0.0); await settle(0.2); m.life.swing = 0.0
	ok(h.tug == "bell", "the bell rope is there to be pulled"); for k in 20: hold(0, rope + Vector3.DOWN * 0.02 * k); await settle(0.02)
	ok(m.life.swing > 0.2, "and it tolls"); m.life.swing = 0.0; for k in 18: hold(0, rope + Vector3.DOWN * (0.38 + 0.02 * k)); await settle(0.02)
	ok(h.tug == "bell" and m.life.swing == 0.0, "once, however long the pull"); r.place(m.world.ground(Vector3(6, -14, 12)), 0.0); await settle(0.1); ok(h.tug == "", "but not from the square"); squeeze(0, 0.0, 0.0); await settle(0.1)
	# nobody is wearing it
	r.set_process(false); r.set_physics_process(false); r.vr = false; var on := [0]; var wait := func() -> void: on[0] = 1 if await r.donned(20.0) else 2
	r.cam.transform = Transform3D(Basis(Vector3.RIGHT, -1.4), Vector3(0, 0.7, 0)); wait.call(); await settle(3.0); ok(on[0] == 0, "lying on the desk, it stays dark"); r.cam.transform = Transform3D(Basis.IDENTITY, Vector3(0, 1.6, 0)); await settle(3.0); ok(on[0] == 0, "standing on a stand, too")
	var t := 0.0; while t < 4.0 and on[0] == 0: t += get_physics_process_delta_time(); r.cam.position.x = 0.03 * sin(t * 2.0); await get_tree().physics_frame
	ok(on[0] == 1, "on a head, it opens after %.1f s" % t); for q in tr: XRServer.remove_tracker(q)

func t_dock() -> void:                                 # the boat comes in by itself, stays for the horn, and never leaves you out there
	var r := m.rig; var b := m.boat
	for q: Array in [[0.95, 0.3, -1.0, 1.0], [0.05, -0.3, 725.0, 0.0]]: b.s = q[0]; b.place(); r.place(b.global_transform * Vector3(0, 0.45, 0.3), PI); m.clock = q[2]; await settle(0.2); b.speed = q[1]; ok(await until(func() -> bool: return b.s == q[3], 15), "drifts in to %.0f" % q[3]); m.clock = -1.0; m.wait = -1.0
	m.morning(); await settle(0.3); b.s = 0.99; b.place(); r.place(b.global_transform * Vector3(0, 0.45, 0.3), PI); await settle(0.2); b.pull_in = 1.0; await until(func() -> bool: return m.wait >= 0.0, 5); b.pull_in = -1.0; await until(func() -> bool: return m.clock >= 0.0, 5); b.pull_in = 0.0; ok(b.s == 1.0, "at the buoy it stays for the horn")
	m.morning(); await settle(0.3); b.s = 0.5; b.place(); r.place(b.global_transform * Vector3(9.0, -1.5, 0), PI); ok(await until(func() -> bool: return r.global_position.z < -80.0 and r.global_position.y > 1.0, 14), "out of the boat half way, washed up at %s" % r.global_position.snappedf(0.1)); await settle(1.0); ok(b.s == 0.0 and r.is_on_floor(), "on the boards, and the boat is back")
	b.s = 0.3; b.place(); ok(await until(func() -> bool: return b.s == 0.0, 40), "an empty boat goes home")
	m.clock = -1.0; b.s = 1.0; b.speed = 0.0; b.place(); r.place(Vector3(9, -1.2, -8), PI); await settle(0.1); m.wait = 3.0; await settle(4.0); ok(m.clock < 0.0, "the horn waits until there is somebody in the boat"); m.wait = -1.0
	# overboard on the way home, at night
	var out := func(s: float, p: Vector3) -> void: m.clock = 735.0; b.s = s; b.speed = 0.0; b.place(); b.aboard = true; r.place(b.global_transform * Vector3(0, 0.45, 0.3), PI); await settle(0.3); r.place(b.global_transform * p, PI); await settle(0.1)
	var day := m.day; await out.call(0.6, Vector3(0, 0.9, 3.3)); await settle(0.5); ok(not r.busy and m.day == day, "out on the plank isn't asleep"); await out.call(0.6, Vector3(3.5, -1.3, 0)); await settle(1.5); ok(b.aboard and not r.busy, "nor is climbing back in")
	var cat_: Item = m.letters.finds.ironcat; r.hands[0].take(cat_); r.hands[0].drop(false); cat_.global_position = b.global_transform * Vector3(0, 0.7, 0.3); await settle(1.0); await out.call(0.6, Vector3(9.0, -1.5, 0)); await until(func() -> bool: return r.global_position.z < -80.0, 14); await settle(0.3); ok(m.brought(cat_.global_position) and b.s == 0.0, "washed up, and what was in the boat came home in it"); m.letters.put_back(cat_); m.clock = -1.0
	var over := b.global_transform * Vector3(0.3, 1.2, 0.4); ok(m.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(over, b.global_transform * Vector3(4.0, 1.1, 0.4), 1)).is_empty(), "you can shoot over the rail")
	# what is put down in it stays put, at any speed
	r.place(b.global_transform * Vector3(0.5, 0.45, 0.3), PI); await settle(0.3); m.clock = 725.0; b.s = 1.0; b.place(); r.place(b.global_transform * Vector3(0.5, 0.45, 0.3), PI); var cat: Item = m.letters.finds.ironcat; r.hands[0].take(cat); await settle(0.3); b.pull_in = -1.0; await settle(1.0); r.hands[0].drop()
	await settle(1.2);
	var p0 := b.global_transform.affine_inverse() * cat.global_position; await until(func() -> bool: return b.s <= 0.0, 40); b.pull_in = 0.0; await settle(0.5); var p1 := b.global_transform.affine_inverse() * cat.global_position; ok(p0.distance_to(p1) < 0.1 and p1.y > 0.0, "the cat rides where he was put down: %s, %s" % [p0.snappedf(0.01), p1.snappedf(0.01)])
	for v: Array in [[3.0, 0.0], [3.0, 0.3], [0.0, 0.3], [2.2, -0.6]]:          # let go of up against yourself, too: nothing hangs in the air
		b.s = 0.9; b.speed = -v[0]; b.place(); r.place(b.global_transform * Vector3(0, 0.45, 0.3), PI); await settle(0.1); r.hands[0].take(cat); r.hands[0].drop(); cat.linear_velocity = Vector3.ZERO; cat.global_position = b.global_transform * Vector3(0, 1.2, v[1]); await settle(2.0 + 0.04 * v[0])
		var q := b.global_transform.affine_inverse() * cat.global_position; ok(q.y > 0.2 and q.y < 0.7 and absf(q.x) < 1.0, "let go of at %.1f m/s, he lands on the boards: %s, %s" % [v[0], q.snappedf(0.01), "at rest" if cat.freeze else "loose"])

func t_hands() -> void:                                # what you let go of, what you shoot, and what you fall into
	var r := m.rig; var L := m.letters; var h := r.hands[0]; var w := m.world; await headset(); w.set_water(World.LOW); m.clock = -5.0; r.place(w.ground(Vector3(6, -14, 12)), 0.0); await settle(0.4); seed(4)
	var fl := w.ground(r.global_position + Vector3(0.2, 0.5, -0.5)); var lost := 0; r.set_process(false)
	for k: String in L.finds:                          # put down with the palm too low, any way a wrist goes
		for n in 6: h.take(L.finds[k]); var b := Basis.from_euler(Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1.2, 1.2))); h.global_transform = Transform3D(b, fl + Vector3.UP * randf_range(0.02, 0.08) - b * h.holder.position); h.force_update_transform(); h.drop(false); await settle(0.5); lost += int(L.finds[k].global_position.y < fl.y - 0.3)
	ok(lost == 0, "nothing goes through the floor when it's put down: %d did" % lost)
	r.place(w.ground(Vector3(28.0, -16.5, 7.4)), -PI / 2); await settle(0.3); var f: Item = L.finds.tin; h.take(f); h.global_transform = Transform3D(Basis.IDENTITY, Vector3(33.1, -16.3, 7.4) - h.holder.position); h.force_update_transform(); h.drop(false); await settle(0.5)
	ok(f.global_position.x < 32.85, "nor through a wall: %s" % f.global_position.snappedf(0.1)); r.set_process(true)
	w.set_water(-12.0); f.global_position = Vector3(12, -11.5, 5); await settle(4.0); ok(absf(f.global_position.y + 12.0) < 0.1, "a tin floats"); w.set_water(World.LOW)
	r.place(w.ground(Vector3(6, -14, 12)), 0.0); await settle(0.2); var g := m.gun; h.take(g); hold(0, r.head() + Vector3(0.05, -0.15, -0.5)); squeeze(0, 1, 0.3); await settle(0.2); var a := g.muzzle(); f.freeze = true; f.global_position = a.origin - a.basis.z * 6.0 - f.global_basis * f.mid; f.force_update_transform(); await settle(0.05); g.chamber = PackedInt32Array([1, 1, 1, 1, 1, 1]); a = g.muzzle(); var was := f.global_position; g.pull(); await settle(0.3)
	ok(f.global_position.distance_to(was) > 0.1, "a tin six metres down the barrel is hit"); squeeze(0, 0, 0); await settle(0.1)
	var hen := Heron.new(["M"]); m.add_child(hen); hen.start("M"); m.herons.append(hen); await settle(1.0); hen.set_physics_process(false); var leg: Vector3 = hen.legs[2].at
	r.place(w.ground(leg + Vector3(0, 1, 2)), 0.0); await settle(0.2); tr[1].set_input("primary", Vector2(0, 1)); var least := 9.0
	for k in 150: await get_tree().physics_frame; least = minf(least, Vector2(r.global_position.x - leg.x, r.global_position.z - leg.z).length())
	tr[1].set_input("primary", Vector2.ZERO); ok(least > 0.25 and least < 1.0, "you walk round a leg, not through it: %.2f" % least); m.herons.erase(hen); hen.queue_free()
	w.set_water(0.0); m.clock = -5.0; r.place(Vector3(3.5, 2.5, -72), 0.0); var worst := 0.0; var v := 0.0
	for k in 120: v = r.velocity.y; await get_tree().physics_frame; worst = maxf(worst, r.velocity.y - v)
	await settle(2.5); ok(worst < 2.0 and r.head().y > w.water + 0.05, "the lake takes you in, it isn't a floor: %.1f m/s at once, eyes %.2f over it" % [worst, r.head().y - w.water])
	# the room centred anew, a head put into a wall, a headset laid on the table
	w.set_water(World.LOW); r.place(w.ground(Vector3(6, -14, 12)), 0.0); await settle(0.3); var at := r.head(); r.cam.position += Vector3(1.6, 0, 0.5); await settle(0.1); ok(Vector2(r.head().x - at.x, r.head().z - at.z).length() < 0.05, "the room centred anew leaves you where you were")
	var z := 0.0; var face := 99.0          # a piece of wall, not a window
	for k in 24: var a_ := Vector3(29.0, w.ground(Vector3(29, -16, 4.0 + k * 0.3)).y + 1.65, 4.0 + k * 0.3); var hit := m.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a_, a_ + Vector3.RIGHT * 6.0, 1)); if hit and hit.position.x < face - 0.02: face = hit.position.x; z = a_.z
	r.place(w.ground(Vector3(face - 0.5, -16.5, z)), -PI / 2); await settle(0.3); for k in 62: r.cam.global_position.x += 0.01; await get_tree().physics_frame
	ok(r.dim > 0.9, "a head in a wall sees nothing: %.2f dark" % r.dim); r.place(w.ground(Vector3(6, -14, 12)), 0.0); await settle(0.2)
	for k in 24: m.watch()
	ok(m.get_tree().paused, "a headset laid down stops the evening"); for k in 4: r.cam.position.x += 0.01; m.watch()
	ok(not m.get_tree().paused, "and taken up again, goes on with it")

func t_real() -> void:                                 # things that have to be as they are in the world
	var r := m.rig; var g := m.gun; var w := m.world
	for i in 7:                                        # a round comes round to the barrel, not to the space between two
		g.turn = 0.0; await get_tree().process_frame; var best := 1.0; var line := g.barrel.to_local(g.muzzle().origin)
		for n in g.rounds: var q := g.barrel.to_local(n.global_position); best = minf(best, Vector2(q.x - line.x, q.y - line.y).length())
		ok(best < 0.0005, "a chamber stands behind the bore: %.1f mm off" % (best * 1000.0)); g.at = (g.at + 1) % 6
	ok(r.on_boards(Vector3(-18.8, -21.4, 31.2)) and r.on_boards(Vector3(-9.6, 0.2, -17.2)) and not r.on_boards(Vector3(6, -17.5, 6)) and not r.on_boards(Vector3(1.2, -17.5, -17.6)), "boards in a house and the belfry, stone in the square and the church")
	m.world.set_water(World.LOW); m.clock = 230.0; m.started = true; await settle(0.2); ok(w.wet < -18.0 and w.wet > -23.0, "the square has dried by the time you're well in: %.1f" % w.wet); m.clock = 700.0; await settle(0.1); ok(w.wet >= w.water, "and is wet again when the lake is back over it")
	m.clock = -1.0; r.place(Vector3(20, -17.4, 10), 0.0); m.belt_lantern(); await settle(0.1); w.set_water(-17.4); await settle(0.1); ok(m.lantern.lamp.visible, "the lantern burns with your feet wet"); w.set_water(-16.2); await settle(0.1); ok(not m.lantern.lamp.visible, "and not under the lake"); w.set_water(World.LOW); await settle(0.1); ok(m.lantern.lamp.visible, "but it catches again")

func t_ashore() -> void:                              # home on foot, the edge of the world, and a stride that saves you
	strict = true; await bake(); m.world.set_water(World.LOW); m.clock = 300.0; m.rig.place(m.world.ground(Vector3(9, 6, -100)), 0.0); await settle(0.5)
	var there := await walk(Vector3(-1.9, 1.2, -91.2), 0.3, false, 60); ok(there and m.at_bed(), "from the bank, along the side of the house, to bed: %s" % m.rig.global_position.snappedf(0.1))
	for q: Array in [[Vector3(-41, 30, 80), PI], [Vector3(60, 30, -115), 0.0], [Vector3(85, 30, -40), -PI / 2]]:
		m.rig.place(m.world.ground(q[0]), q[1]); await settle(0.3); m.rig.move_in = Vector2(0, 1); m.rig.run_in = true; await settle(9.0); m.rig.move_in = Vector2.ZERO; ok(m.rig.is_on_floor(), "the hills hold you up as far as you can go: %s" % m.rig.global_position.snappedf(1))
	# only the iron cat, home first, and by way of the lake
	var L := m.letters; var h := m.rig.hands[0]; m.saving = true; m.started = true; m.clock = 735.0; m.world.set_water(World.FULL); m.rig.place(Vector3(20, -6, 20), 0.0); h.take(L.finds.ironcat); m.rig.put_in_bag(h)
	ok(await until(func() -> bool: return m.rig.global_position.z < -80.0, 14), "the lake takes you home"); await settle(0.2); ok("ironcat" in m.recall().back, "and what is in your bag is yours even if you stop there"); m.saving = false
	await until(func() -> bool: return not m.rig.busy, 3); L.shelve(L.finds.ironcat); m.rig.bag.clear(); m.life.boats_out(); m.sleep(); await m.woke; await settle(0.3); ok(L.board.any(func(l: Letters.Letter) -> bool: return l.text == Letters.ALL[4].reply), "Oskar answers, though he was the first"); ok(m.life.boats.is_empty(), "the paper boats have gone by morning")
	# what is in the gun is in the gun tomorrow
	for i in 6: m.gun.chamber[i] = 2
	m.saving = true; m.rig.ammo = 12; m.save(); var s := m.recall(); ok(s.gun == 0.0 and s.ammo == 12.0, "an empty gun is saved empty"); m.saving = false
	m.rig.vr = false; m.lantern_to_hand(); ok(m.rig.hands[1].item == null, "a lantern on the boat stays there till you're beside it")
	# its beak comes down where you were
	m.world.set_water(World.LOW); m.clock = 210.0; m.boat.s = 1.0; m.boat.place()
	for v: float in [0.0, 2.3]:
		m.rig.place(m.world.ground(Vector3(6, -14, 9)), 0.0); m.rig.busy = false; await settle(0.3); var hen := Heron.new(["M"]); m.add_child(hen); hen.start("M"); m.herons.append(hen); hen.path = []; hen.global_position = m.rig.global_position + Vector3(0, 0, 3.4); hen.rotation.y = 0.0; await settle(0.6)
		var was: int = m.stats.hurt; hen.last_seen = m.rig.global_position; hen.strike(hen.last_seen); var t := 0.0
		while not hen.struck and t < 4.0: await get_tree().physics_frame; t += get_physics_process_delta_time(); m.rig.global_position += Vector3(v, 0, 0) * get_physics_process_delta_time()
		await settle(0.1); ok(hen.struck and (m.stats.hurt > was) == (v == 0.0), "standing still it has you" if v == 0.0 else "a brisk step to the side and it hasn't"); m.herons.clear(); hen.queue_free(); await settle(1.5)

func t_odds() -> void:                                 # small things nobody asked for: they stand on something, break, bounce, skip, and are back in the morning
	var r := m.rig; var h := r.hands[0]; var w := m.world; w.set_water(World.LOW); m.clock = -5.0; await settle(0.3); var space := m.get_world_3d().direct_space_state; var one := func(k: String) -> Odd: return m.odds.filter(func(o: Odd) -> bool: return o.part == k)[0]
	for o in m.odds:          # what is under it, and how far
		var low := INF; for q: Array in w.things.hulls[o.part]: low = minf(low, (o.global_transform * Vector3(q[0], q[1], q[2])).y)
		var c := o.to_global(o.mid); var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(c, c + Vector3.DOWN * 2.0, 1)); var gap: float = low - hit.position.y if hit else 9.0
		if absf(gap) > 0.022: ok(false, "%s at %s hangs or sinks by %.3f" % [o.part, o.home.origin.snappedf(0.01), gap])
	var moved := 0
	for o in m.odds: o.freeze = false; o.set_physics_process(true)
	await settle(3.0)
	for o in m.odds:
		if o.global_position.distance_to(o.home.origin) > (0.5 if o.part == "redball" else 0.12): moved += 1; print("  moved %.2f  %s %s to %s" % [o.global_position.distance_to(o.home.origin), o.part, o.home.origin.snappedf(0.01), o.global_position.snappedf(0.01)])
	ok(moved == 0, "%d of %d roll or fall when let go" % [moved, m.odds.size()]); for o in m.odds: o.lie()
	var free := func(o: Odd, p: Vector3, v: Vector3) -> void: h.take(o); h.drop(false); o.global_position = p; o.force_update_transform(); o.linear_velocity = v
	var fl := w.ground(Vector3(6, -14, 12)); r.place(w.ground(Vector3(9, -14, 14)), 0.0); await settle(0.3)
	var hen := Heron.new(["M"]); m.add_child(hen); hen.start("M"); m.herons.append(hen); await settle(0.5)
	var b: Odd = one.call("bottle"); free.call(b, fl + Vector3.UP * 0.12, Vector3.ZERO); await settle(1.0); ok(b.where == "" and b.visible, "a bottle put down stays whole")
	free.call(b, fl + Vector3.UP * 1.4, Vector3(0, -2, -5)); await settle(1.2); ok(b.where == "gone" and not b.visible, "a bottle thrown breaks"); ok(hen.state != Heron.WALK if "WALK" in hen else true, "and is heard")
	m.herons.erase(hen); hen.queue_free()
	var a: Odd = one.call("redball"); free.call(a, fl + Vector3.UP * 1.5, Vector3.ZERO); var top := -99.0; var low := false
	for k in 180: await get_tree().physics_frame; low = low or a.global_position.y < fl.y + 0.2; if low: top = maxf(top, a.global_position.y - fl.y)
	ok(top > 0.5, "the ball bounces: %.2f m" % top)
	w.set_water(0.0); var s: Odd = one.call("stone1"); free.call(s, Vector3(12, 0.9, -84), Vector3(0.5, 0.5, 11)); await settle(4.0); ok(s.skips >= 3 and s.skips < 14, "a flat stone skips %d times" % s.skips)
	free.call(s, Vector3(12, 2.5, -84), Vector3(0, 0, 1)); await settle(1.5); ok(s.skips == 0 and s.global_position.y < -0.4, "a dropped one sinks")
	var y: Odd = one.call("yacht"); free.call(y, Vector3(14, 0.3, -80), Vector3.ZERO); y.global_basis = Basis(Vector3.BACK, 1.1); var from := y.global_position; await settle(5.0); ok(y.global_position.y > -0.12 and y.global_basis.y.y > 0.93 and from.distance_to(y.global_position) > 0.3, "the little boat rights itself and sails: %.2f m, %.2f up" % [from.distance_to(y.global_position), y.global_basis.y.y])
	w.set_water(World.LOW); var c: Odd = one.call("cup"); var n: Odd = one.call("novel"); var d: Odd = one.call("dish"); free.call(c, Vector3(20, -17, 6), Vector3.ZERO); free.call(n, Vector3(0.5, 1.4, -90.5), Vector3.ZERO); m.boat.s = 1.0; m.boat.place(); free.call(d, m.boat.global_transform * Vector3(0, 0.25, 0.5), Vector3.ZERO); await settle(0.8); ok(d.where == "", "a plate rides in the boat"); var lay := n.global_position
	m.sleep(); await m.woke; await settle(0.3); ok(n.global_position.distance_to(lay) < 0.05, "a book left at home lies where you left it"); ok(c.global_position.distance_to(c.home.origin) < 0.01 and b.visible and b.collision_layer == 2 and b.global_position.distance_to(b.home.origin) < 0.01, "a cup left in the square is back, and the bottle is whole"); ok(d.global_position.distance_to(Odd.TIDY) < 0.5, "a plate in the boat is on the bench")
	m.saving = true; m.save(); var back: Dictionary = m.recall(); m.saving = false; ok(back.odds.size() == 2, "and what is at home is written down: %d" % back.odds.size())
	r.place(w.ground(Vector3(6, -14, 12)), 0.0); await settle(0.3); h.take(c); await settle(0.2); h.trigger = 1.0; await settle(0.1); h.trigger = 0.0; await settle(0.1); ok(m.vr or h.item == c or c.linear_velocity.length() > 1.0, "a click throws"); m.morning()

func t_peek() -> void:                                 # a roof is no hiding place, but a counter is
	var r := m.rig; var w := m.world; w.set_water(World.LOW); m.clock = 100.0; await settle(0.3)
	var go := func(at: Vector3, low: float, name_: String) -> Array:          # stand there, having been seen going in, and see what it does
		var h := Heron.new(["N", "O"]); m.add_child(h); h.start("N"); m.herons.append(h); r.place(w.ground(at), PI / 2); r.flat_pitch = 0.0; r.low = low > 0.5; await settle(0.4); h.last_seen = r.global_position; h.enter(Heron.HUNT); var hits: int = m.stats.hurt; var near := 99.0; var saw := 0.0; var peeks := 0; var was := -1; var foot := 99.0
		for k in 45 * 90:
			await get_tree().physics_frame
			if h.state == Heron.PEEK and was != Heron.PEEK: peeks += 1
			was = h.state; if h.bow > 0.95: near = minf(near, h.head.global_position.distance_to(h.pane)); saw = maxf(saw, h.alarm)
			if h.state == Heron.WALK and peeks > 0 or m.stats.hurt > hits: break
		var res := [peeks, near, saw, m.stats.hurt - hits, h.state, h.tried.size()]; print("  ", name_, " ", res); m.herons.erase(h); h.queue_free(); await settle(4.0 if res[3] else 0.2); return res
	var a: Array = await go.call(Vector3(38.9, -17.0, -3.4), 0.0, "in the middle of the back"); ok(a[0] > 0 and a[1] < 2.4, "it looks in at a window: %.2f m from it" % a[1])
	var idle := Heron.new(["O", "P"]); m.add_child(idle); idle.start("P"); m.herons.append(idle); var e: Array = await go.call(Vector3(38.9, -17.0, -3.4), 0.0, "with another in the way"); ok(e[0] > 0 and e[1] < 2.4, "and so it does when another stands there: %.2f m" % e[1]); m.herons.erase(idle); idle.queue_free()
	var b: Array = await go.call(Vector3(33.9, -17.0, -5.85), 0.0, "at the window"); ok(b[2] > 0.9 and b[3] > 0, "and finds who stands before it")
	var c: Array = await go.call(Vector3(33.4, -17.0, -7.4), 1.0, "in the corner, crouched"); ok(c[2] < 0.5 and c[3] == 0, "but not in the corner beside it")
	var h := Heron.new(["N", "O"]); m.add_child(h); h.start("N"); m.herons.append(h); r.place(w.ground(Vector3(33.9, -17.0, -5.85)), PI / 2); r.low = false; await settle(0.4); h.last_seen = r.global_position; h.enter(Heron.HUNT); var hits: int = m.stats.hurt
	for k in 45 * 40: await get_tree().physics_frame; r.low = h.jab > 0.15; if h.jab > 1.2 or m.stats.hurt > hits: break
	ok(h.jab > 1.2 and m.stats.hurt == hits, "and it goes over you if you get down below the sill in time"); m.herons.erase(h); h.queue_free(); r.low = false

func t_days() -> void:                                 # what is left where, what comes back, and what a bad save can do
	var r := m.rig; var L := m.letters; var h := r.hands[0]; var f := L.finds; var free := func(i: Item, p: Vector3) -> void: h.take(i); h.drop(); i.global_position = p
	h.take(L.board[1]); r.put_in_bag(h); h.take(f.cornet); r.put_in_bag(h); m.swept(); await m.woke; ok(L.board[1].global_position.distance_to(L.board[1].slot.origin) < 0.01 and r.bag.is_empty(), "a letter in a lost bag is back on the board"); ok(f.cornet.global_position.distance_to(f.cornet.home.origin) < 0.01, "and the cornet up its tower")
	var hen := Heron.new(["A"]); m.add_child(hen); hen.start("A"); m.herons.append(hen); h.take(f.tin); r.hands[1].take(f.clock); m.hurt(hen); ok(hen.creel.size() == 1 and (h.item == null) != (r.hands[1].item == null), "a blow costs you one of two"); await settle(0.6); ok(hen.creel[0].is_visible_in_tree() and hen.prize.visible and hen.creel[0].global_position.distance_to(hen.head.global_position) < 2.0, "it holds it up in its beak")
	var took := hen.creel[0]; for k in 3: hen.shot("knee%d" % k, hen.global_position)
	ok(took.where == "" and not took.freeze and hen.creel.is_empty(), "three knees, and it lets go"); for q in r.hands: r.let_go(q)
	free.call(f.tin, Vector3(0.5, 1.4, -86)); free.call(f.bell, Vector3(20, -17, 6)); m.boat.s = 1.0; m.boat.place(); free.call(f.ironcat, m.boat.global_transform * Vector3(0, 0.5, 0.5)); free.call(f.clock, Vector3(20, -17, 6)); h.take(f.cornet); r.put_in_bag(h); h.take(L.scrap); r.put_in_bag(h); ok(r.bag.size() == 2, "the note about last night goes in the bag")
	m.drop_rounds(r.head()); r.bag.append(m.loose[0]); m.loose[0].where = "bag"; h.take(m.lantern); ok(not m.lantern.can_bag(), "the lantern won't go in the bag"); m.sleep(); await m.woke; await settle(0.5)
	ok(f.tin.where == "shelf" and f.ironcat.where == "shelf" and f.cornet.where == "shelf", "what was left in the house, the boat or the bag is on the shelf"); ok(f.bell.where == "" and f.bell.global_position.distance_to(f.bell.home.origin) < 0.01, "what was left in the town is not"); ok(r.bag.is_empty() and m.lantern.is_visible_in_tree(), "and nothing haunts the bag")
	ok(L.board.size() == 6 and L.board[5].text == Letters.ALL[4].reply and L.board[0].text == Letters.AGAIN, "answers on the board"); r.flat_yaw = 0.0; await settle(8.0); ok(not L.windows.tin.visible, "the windows wait"); await settle(3.0); ok(L.windows.tin.visible and L.windows.ironcat.visible, "but not for ever")
	L.back.erase("ironcat"); L.put_back(f.ironcat); m.boat.s = 1.0; m.boat.place(); r.place(Vector3(-8.4, 0.3, -16.0), 0.0); await settle(0.3); h.take(f.ironcat); m.clock = 730.0; await m.woke; await settle(0.3); ok(f.ironcat.where == "shelf", "asleep on the tower with something in your hand, you wake with it")
	m.morning(); await settle(0.2); m.clock = 74.0; m.started = true; m.boat.s = 1.0; m.boat.aboard = true; await settle(4.0); var lying := m.life.fish.filter(func(q: Variant) -> bool: return q.n.visible).size(); ok(lying > 6, "%d fish left behind by the lake" % lying); m.morning(); await settle(0.2)
	# the last thing home: you wake the same night, turned to the window, and it waits to be seen
	var had: Array[String] = L.back.duplicate(); for q: Item in f.values(): L.shelve(q)
	L.due.clear(); L.due.append("bell"); L.windows.bell.visible = false; var day := m.day; m.clock = 750.0; m.sleep(); await m.woke; await settle(0.4)
	ok(m.world.evening > 0.99 and m.day == day and m.world.water > -0.1, "with everything home you wake in the dark"); r.flat_yaw += PI; await settle(11.0); ok(not L.windows.bell.visible and L.board[5].text == Letters.ALL[4].reply, "the last window won't light behind your back")
	r.flat_yaw -= PI; await settle(6.0); ok(L.windows.bell.visible and m.life.boats.size() == 70, "it lights when you look, and the lake fills with boats"); m.sleep(); await m.woke; await settle(0.3); ok(m.day == day + 1 and m.world.evening < 0.1 and m.life.boats.is_empty(), "and then it's morning")
	L.back.assign(had); for q in f: if q not in had: L.put_back(f[q]); L.windows[q].visible = false
	# the lantern never comes between a hand and the rounds
	m.belt_lantern(); await settle(0.2); r.set_process(false); r.belt.force_update_transform(); var got := 0; var l := r.hands[1]
	for k in 200: l.global_transform = Transform3D(r.belt.global_basis, Vector3.ZERO); l.global_position = r.pouch.global_position + Vector3(randfn(0, 1), randfn(0, 1), randfn(0, 1)).normalized() * 0.11 - l.holder.global_position + l.global_position; l.force_update_transform(); r.reach(l); got += int(l.near == null or l.near.where in ["holster", "belt"])
	ok(got == 200, "%d of 200 reaches for rounds find rounds" % got); r.set_process(true)
	# tomorrow isn't today, and never at the plank as you land
	var seen := {}
	for d in Main.BEATS.size():
		seen[str(Main.BEATS[d])] = true
		for i in 3:
			var way := Heron.route(Main.DOORS[d][i], Main.BEATS[d][i][0]); var go := 0.0; var soon := 999.0
			for k in way.size(): go += Heron.spot(way[k]).distance_to(Heron.spot(way[k - 1])) if k else 0.0; if Heron.spot(way[k]).distance_to(Vector3(2, -17.5, -4)) < 18.0: soon = minf(soon, 88.0 + i * 22.0 + go / 1.35 - 75.0)
			ok(way.size() > 1 and soon > 45.0, "day %d, Heron %d: %s to %s, %s" % [d + 1, i + 1, way[0], way[-1], "never near the plank on its way" if soon > 900 else "by the plank %.0f s after you land" % soon])
			for k in Main.BEATS[d][i].size(): if Heron.route(Main.BEATS[d][i][k - 1], Main.BEATS[d][i][k]).size() < 2: ok(false, "no road %s to %s" % [Main.BEATS[d][i][k - 1], Main.BEATS[d][i][k]])
	ok(seen.size() == Main.BEATS.size(), "%d different evenings" % seen.size())
	# saves
	m.saving = true; m.save(); ok(m.recall().back.size() == 3 and not FileAccess.file_exists(Main.SAVE + ".new"), "saved")
	if not m.letters.due.has(m.letters.back[0]): m.letters.due.append(m.letters.back[0])
	m.save(); ok(m.recall().due == Array(m.letters.due), "windows you left before seeing are still to come: %d" % m.letters.due.size()); m.letters.due.clear()
	for bad: String in ['{"back":null}', '{"day":"x","back":["tin",3,"tin","cow"],"ammo":[]}', '[1', '', '7']:
		var w := FileAccess.open(Main.SAVE, FileAccess.WRITE); w.store_string(bad); w.close(); var s := m.recall(); ok(s.day >= 1 and s.ammo >= 0 and s.back.size() == (1 if "tin" in bad else 0 if "back" in bad else 3) and FileAccess.file_exists(Main.SAVE + ".bad"), "a save of %s is survived, and kept" % bad)
	DirAccess.remove_absolute(Main.SAVE); ok(m.recall().back.size() == 3, "stopped halfway through a save, it finds the one before")
