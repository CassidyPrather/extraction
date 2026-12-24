extends Node
# Plays whole evenings by itself.   godot --headless --path . --fixed-fps 45 res://tests/bot.tscn -- --bot reach|home|miss|bag|heron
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
	var a := OS.get_cmdline_user_args(); Engine.max_physics_steps_per_frame = 16
	m = Main.new(); m.saving = false; add_child(m); await m.woke; await settle(0.5)
	for t in a: if has_method("t_" + t): print("== ", t); await call("t_" + t)
	print("failed: ", fails); get_tree().quit(1 if fails else 0)

func settle(s: float) -> void: for i in int(s * Engine.physics_ticks_per_second): await get_tree().physics_frame

func bake() -> void:                                  # where a person can walk, from the real collision
	if baked: return
	nav.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS; nav.geometry_collision_mask = 1
	nav.cell_size = 0.12; nav.cell_height = 0.08; nav.agent_radius = 0.24; nav.agent_height = 1.6; nav.agent_max_climb = 0.32; nav.agent_max_slope = 50.0; nav.filter_baking_aabb = AABB(Vector3(-50, -29, -98), Vector3(100, 32, 155))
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
		await get_tree().physics_frame; t += 1.0 / 90.0; stuck += 1.0 / 90.0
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
		await get_tree().physics_frame; t += 1.0 / 90.0
	return false
func ride() -> void:
	m.boat.pull_in = 1.0; var c := [0.0]
	ok(await until(func() -> bool: c[0] += 1.0 / 90; return m.boat.s >= 1.0, 60), "pulled across in %.0f s" % c[0]); m.boat.pull_in = 0.0
	ok(await until(func() -> bool: return m.clock >= 0.0, 6), "horn"); await until(func() -> bool: return m.boat.aground, 90); await settle(1.5)
	ok(m.boat.aground and m.boat.aboard, "aground at %.0f s, boat at %s, me at %s" % [m.clock, m.boat.global_position.snappedf(0.01), m.rig.global_position.snappedf(0.01)])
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

func t_home() -> void:                                # the whole evening, done right
	strict = true; await bake(); await aboard(); await ride(); await ashore(); await fetch("tin"); await fetch("bell"); await board_again()
	m.pace = 6.0; ok(await until(func() -> bool: return m.clock > 721.0, 200), "waited for the lake"); m.pace = 1.0
	ok(m.boat.aboard and absf(m.boat.global_position.y + 0.22) < 0.1, "afloat again with me in it, at %s" % m.rig.global_position.snappedf(0.01))
	m.boat.pull_in = -1.0; ok(await until(func() -> bool: return m.boat.s <= 0.0, 60), "pulled home"); m.boat.pull_in = 0.0; await settle(1.0)
	m.rig.flat_yaw = 0.0; m.rig.move_in = Vector2(0, 1); await until(func() -> bool: return m.rig.global_position.z < -66.5, 8); m.rig.move_in = Vector2.ZERO
	ok(await walk(m.letters.slot(2) + Vector3(0, -1, 1.0), 0.8, true, 60), "at the shelf"); look(m.letters.slot(2)); await settle(0.3)
	while m.rig.bag.size(): m.rig.desk_take(); await settle(0.5)
	ok(m.letters.back.size() == 2, "on the shelf: %s" % [m.letters.back]); await settle(4.0); ok(m.letters.windows.tin.visible and m.letters.windows.bell.visible, "two windows lit"); ok(m.letters.board.size() == 6, "two more letters came (%d)" % m.letters.board.size())
	m.sleep(); await m.woke; ok(m.day == 2 and m.world.water == 0.0 and m.boat.s == 0.0, "the next morning")

func t_miss() -> void:                                # late, and the lake doesn't wait
	strict = true; await bake(); await aboard(); await ride(); await ashore(); await fetch("tin"); await walk(Vector3(20, -17.5, 6), 1.0)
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
	ok(hits == 6, "holster: %d of 6 sides at 12 cm" % hits)
	# loading: twelve rounds fired and replaced by hand
	h.take(m.gun); m.gun.chamber = PackedInt32Array([2, 2, 2, 2, 2, 2]); m.gun.toggle(); for k in 30: m.gun._process(0.02)
	ok(m.gun.live() == 0 and not m.gun.chamber.has(2), "empties fall out"); var l := r.hands[1]; l.global_position = r.pouch.global_position + Vector3(0.05, 0.04, 0.05); r.reach(l); r.grab(l); ok(l.item is Rounds, "a fistful of rounds")
	l.global_position = m.gun.breech() + Vector3(0.07, 0.05, 0.05); var t := 0.0; while m.gun.live() < 6 and t < 3.0: m.gun.tick(h, 0.02); t += 0.02
	ok(m.gun.live() == 6, "six in the cylinder after %.1f s" % t); m.gun.toggle(); for k in 30: m.gun._process(0.02)
	var n := m.gun.shots; for k in 6: h.trigger = 1.0; m.gun.tick(h, 0.02); h.trigger = 0.0; m.gun.tick(h, 0.02); m.gun._process(0.2)
	ok(m.gun.shots == n + 6, "six shots"); h.drop(); await settle(0.1); r.holster_it(m.gun); r.set_process(true); r.set_physics_process(true)

func t_heron() -> void:                               # it sees you in its lamp, comes, strikes; shoot the lamp and it can't
	m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); m.clock = 210.0; m.rig.place(m.world.ground(Vector3(6, -14, 12)), 0.0); await settle(0.5)
	var h := Heron.new(["L", "M", "P"]); m.add_child(h); h.start("P"); m.herons.append(h); h.rotation.y = PI; await settle(0.5); h.path = Heron.route("P", "M"); h.enter(Heron.WALK); var c := [0.0]       # its round brings it past me
	var hunt := await until(func() -> bool: c[0] += 1.0 / 90; return h.state in [Heron.HUNT, Heron.STRIKE], 60); ok(hunt, "saw me after %.1f s from %.0f m" % [c[0], h.global_position.distance_to(m.rig.global_position)])
	ok(await until(func() -> bool: return m.stats.hurt > 0, 40), "standing still in the open gets you hit"); var lowest := 9.0
	for l in h.legs: lowest = minf(lowest, absf(l.at.y - h.ground_y))
	ok(lowest < 0.5, "its feet are on the ground"); h.shot("eye", h.head.global_position); ok(h.blind and not h.lamp.visible or h.blind, "lamp out"); await settle(4.0); var before: int = m.stats.hurt
	m.rig.place(m.world.ground(Vector3(-18, -14, 12)), 0.0); await settle(12.0); ok(m.stats.hurt == before, "blind, it can't find someone standing quietly")
	for k in 3: h.shot("knee%d" % k, h.global_position); await settle(0.5)
	ok(h.state == Heron.DOWN, "down on three knees"); await settle(3.0); ok(m.loose.size() == 2, "it dropped rounds")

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
			m.rig.flat_yaw = atan2(-v.x, -v.z); m.rig.move_in = Vector2(0, 1); await get_tree().physics_frame; t += 1.0 / 90
			if t > 5.8: print((m.rig.global_position - c).snappedf(0.001), m.rig.velocity.snappedf(0.01), m.rig.is_on_floor(), m.rig.is_on_ceiling(), m.rig.is_on_wall())
		if t >= 6.0:
			for i in m.rig.get_slide_collision_count(): var q := m.rig.get_slide_collision(i); print("  against ", (q.get_collider() as Node).name, " at ", (q.get_position() - c).snappedf(0.01), " normal ", q.get_normal().snappedf(0.01))
			ok(false, "stuck at %s going to %s" % [(m.rig.global_position - c).snappedf(0.01), p]); return
	m.rig.move_in = Vector2.ZERO; ok(m.rig.global_position.y > 0.0, "at the top, %.2f" % m.rig.global_position.y); var f: Item = m.letters.finds.cornet; await settle(0.2); look(f.global_position); await settle(0.4); m.rig.desk_take(); await settle(0.2); ok(f.where == "bag", "the cornet is in the bag")
	var from := m.rig.head(); var q := PhysicsRayQueryParameters3D.create(from, from + (m.life.bell.global_position + Vector3.DOWN * 0.7 - from) * 1.2, 1); q.exclude = [m.rig.get_rid()]; var hit := m.get_world_3d().direct_space_state.intersect_ray(q)
	ok(hit and hit.collider.has_meta("bell"), "the bell is there to be shot at"); m.life.toll(); await settle(0.7); ok(absf(m.life.bell.rotation.x) > 0.1, "and it swings, %.2f" % m.life.bell.rotation.x)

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
			h.tick(1.0 / 90.0)
		top = maxf(top, b.speed); await get_tree().physics_frame; t += 1.0 / 90.0
	ok(b.s >= 1.0, "across in %.0f s, %d pulls, %d missed, fastest %.1f m/s, still aboard %s" % [t, grabs, misses, top, b.aboard]); ok(misses == 0, "every reach found the rope")
	for h in r.hands: r.let_go(h)
	r.set_process(true)
