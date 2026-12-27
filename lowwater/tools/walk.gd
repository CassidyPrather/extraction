extends Node3D
# godot --path . res://tools/walk.tscn -- out_dir [act ...]     a Heron doing each thing it does, measured; FILM=1 keeps the pictures too, tools/walk.sh lays them out in strips
const DT := 1.0 / 60.0
const TIP := Vector3(0, -0.119, -0.80); const FLAT := Vector3(4, 0, 2)
# from: a node, or where to stand; yaw; do: [second, what]; shoot: [first, last, how many]; eye: where to look from, about the Heron, turning with it if `with`
var ACTS := {
	setoff = {beat = ["L", "M", "N"], from = "K", secs = 7, shoot = [0.3, 4.4, 12], eye = Vector3(9, 2, 1), with = true},
	walk = {beat = ["L", "M", "N", "O"], from = "K", secs = 30, shoot = [6.0, 9.3, 12], eye = Vector3(9, 2, 1), with = true},
	front = {beat = ["L", "M", "N", "O"], from = "K", secs = 14, shoot = [6.0, 9.3, 12], eye = Vector3(1.5, 0.5, -11), with = true},
	corner = {beat = ["M"], from = "Q", way = ["L", "M"], secs = 22, shoot = [10.5, 17.5, 12], watch = "L", eye = Vector3(8, 1, 6)},
	about = {beat = ["L"], from = "M", yaw = -90, way = ["L"], secs = 8, shoot = [0.2, 6.0, 12], eye = Vector3(3, 3, 9)},
	down_steps = {beat = ["G"], from = "M", way = ["M2", "H", "G"], secs = 34, shoot = [7.0, 14.5, 12], eye = Vector3(-9, 3.5, 1), with = true},
	up_steps = {beat = ["M"], from = "H", way = ["M2", "M"], secs = 16, shoot = [1.2, 7.2, 12], eye = Vector3(8, 5.0, 1), with = true},
	west_hill = {beat = ["E"], from = "J", way = ["E"], secs = 30, shoot = [6.0, 9.3, 12], eye = Vector3(-4, 0, 9), with = true},
	stop = {beat = ["L", "M"], from = "K", secs = 11, do = [[6.0, "look"]], shoot = [5.6, 9.0, 12], eye = Vector3(9, 2, 1), with = true},
	pick = {at = FLAT, yaw = 0, secs = 7, do = [[1.0, "pick"]], shoot = [1.0, 6.6, 12], eye = Vector3(8, 1.5, -3)},
	notice = {at = FLAT, yaw = 0, you = Vector3(1, 0, -15), secs = 9, do = [[0.0, "look"]], shoot = [0.5, 7.0, 12], eye = Vector3(8, 1.5, -5), with = true},
	behind = {at = FLAT, yaw = 0, you = Vector3(0.6, 40, 5), secs = 11, do = [[1.0, "noise"]], shoot = [1.0, 5.0, 12], eye = Vector3(8, 2.5, -3)},
	near = {at = FLAT, yaw = 0, you = Vector3(0.4, 0, -2.2), secs = 5, do = [[1.0, "strike"]], shoot = [0.95, 3.8, 15], eye = Vector3(8, 1.2, -2.5)},
	far = {at = FLAT, yaw = 0, you = Vector3(0.0, 0, -4.5), secs = 5, do = [[1.0, "strike"]], shoot = [0.95, 3.8, 15], eye = Vector3(8.5, 1.2, -2.5)},
	side = {at = FLAT, yaw = 0, you = Vector3(3.4, 0, 1.0), secs = 5, do = [[1.0, "strike"]], shoot = [0.95, 3.8, 15], eye = Vector3(2, 2, -9)},
	groping = {at = FLAT, yaw = 0, blind = true, you = Vector3(1.0, 0, -8.5), secs = 6, do = [[1.0, "noise"]], shoot = [0.95, 3.8, 15], eye = Vector3(11, 1.5, -4)},
	steal = {at = FLAT, yaw = 0, you = Vector3(0.3, 0, -3.2), carry = true, secs = 9, do = [[1.0, "strike"]], shoot = [1.7, 6.5, 12], eye = Vector3(6.5, 0.5, -3.5)},
	knee = {beat = ["L", "M"], from = "K", secs = 14, do = [[6.0, "knee0"]], shoot = [5.9, 8.6, 12], eye = Vector3(-6, 1.5, -8), with = true},
	limp = {beat = ["L", "M"], from = "K", secs = 22, do = [[3.0, "knee0"], [3.4, "calm"]], shoot = [12.0, 16.0, 12], eye = Vector3(-9, 2, -1), with = true},
	eye = {at = FLAT, yaw = 0, secs = 8, do = [[1.0, "eye"]], shoot = [0.95, 6.0, 12], eye = Vector3(6, 1.5, -7)},
	body = {at = FLAT, yaw = 0, secs = 5, do = [[1.0, "body"]], shoot = [0.95, 3.0, 12], eye = Vector3(8, 2, -4)},
	drop = {at = FLAT, yaw = 0, secs = 8, do = [[0.6, "knee0"], [1.4, "knee1"], [2.4, "knee2"]], shoot = [2.35, 4.6, 16], eye = Vector3(8, 0.5, -5)},
	drop_run = {beat = ["L", "M"], from = "K", secs = 11, do = [[4.0, "knee2"], [5.0, "knee0"], [6.0, "knee1"]], shoot = [5.95, 8.8, 16], eye = Vector3(-8, 2, -3), with = true},
	lost = {at = FLAT, yaw = 0, secs = 24, do = [[0.5, "hunt"]], shoot = [5.0, 20.0, 16], eye = Vector3(8, 1.5, -5), with = true},
}
var m: Main; var w: World; var h: Heron; var cam := Camera3D.new(); var film := OS.has_environment("FILM"); var dir := ""

func _ready() -> void:
	var a := OS.get_cmdline_user_args(); dir = a[0]; m = Main.new(); m.saving = false; add_child(m); await m.woke; m.started = false; w = m.world; m.health = 99
	m.rig.set_process(false); m.rig.set_physics_process(false); m.rig.visible = false; m.hint.get_parent().hide(); w.set_evening(0.3); w.wet = -100; w.set_water(-27.0); w.set_wet(-18.0); m.boat.s = 1.0; m.boat.place(); m.boat.set_physics_process(false)
	for q in m.herons: q.queue_free()
	m.herons.clear(); cam.fov = 54; cam.near = 0.05; cam.far = 1500; add_child(cam); cam.make_current(); RenderingServer.render_loop_enabled = false; await get_tree().physics_frame; await get_tree().physics_frame
	if a.size() > 1 and a[1] == "roads": roads(); get_tree().quit(); return
	if a.size() > 1 and a[1] == "sees": await sees(); get_tree().quit(); return
	for n: String in ACTS: if a.size() < 2 or n in a: await act(n, ACTS[n])
	get_tree().quit()

func roads() -> void:                                 # how steep each is
	for l: String in Heron.LINKS:
		var a := l.substr(0, 2) if l.length() == 4 or (l.length() == 3 and l[1] == "2") else l.substr(0, 1); var b := l.substr(a.length()); var p := Heron.spot(a); var q := Heron.spot(b); var n := int(p.distance_to(q)); var s := ""
		for i in n + 1: s += "%.1f " % w.ground(p.lerp(q, i / float(n)) + Vector3.UP * 2).y
		print(l, "  ", s)

func sees() -> void:                                  # how long somebody who stands still in the square stays unseen, on its rounds and from where it stops to look
	var on := []; var by := []
	for i in 36:
		var walks := i < 24; seed(i); h = Heron.new(["L", "M", "O", "P", "K"]); add_child(h); m.herons.append(h); h.set_physics_process(false); m.rig.busy = false
		var p := Heron.spot(["K", "M", "P"][i % 3]); Heron.NODES.STAGE = [p.x, p.z]; h.rotation.y = i * 2.1; h.start(["K", "M", "P"][i % 3]); if not walks: h.enter(Heron.LOOK)
		m.rig.place(w.ground(Vector3(randf_range(-20, 20), -16, randf_range(-7, 7)) if walks else h.global_transform * Vector3(0, 2, -6.0 - 1.5 * (i - 24)).rotated(Vector3.UP, 0.4 * sin(i))), 0.0)
		var s := 0.0; var first := -1.0
		while s < (90.0 if walks else 6.0) and h.state not in [Heron.HUNT, Heron.STRIKE]: h._physics_process(DT); s += DT; if first < 0.0 and h.alarm > 0.35: first = s
		(on if walks else by).append("%.1f/%.1f" % [first, s if h.state == Heron.HUNT else -1.0]); m.herons.clear(); h.queue_free(); await get_tree().process_frame
	print("walking: turned to look / came after me, s\n   ", " ".join(on), "\nstanding\n   ", " ".join(by))

func toe_tips(i: int) -> Array:                       # the underside of each toe's end
	var out := []; var l: Dictionary = h.legs[i]
	for k in 3:
		var b: Basis = l.turn * Basis(Vector3.UP, [0.0, -TAU / 3.0, TAU / 3.0][k])
		out.append(l.foot.global_position + b * (Vector3(0, -0.055, -0.069) + Basis(Vector3.RIGHT, l.bend[k] if l.has("bend") else 0.0) * TIP))
	return out

static func apart(a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> float: var q := Geometry3D.get_closest_points_between_segments(a, b, c, d); return q[0].distance_to(q[1])

func hits(a: Vector3, b: Vector3) -> bool: return not get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, b, 1)).is_empty()

func cue(s: String) -> void:
	match s:
		"look": h.enter(Heron.LOOK)
		"pick": h.enter(Heron.PICK)
		"hunt": h.last_seen = h.global_position - h.global_basis.z * 3.4; h.enter(Heron.HUNT)
		"calm": h.path = []; h.enter(Heron.WALK)
		"strike": h.last_seen = m.rig.global_position; h.gaze = m.rig.global_position; h.strike(m.rig.global_position)
		"noise": h.hear(w.ground(Vector3(m.rig.global_position.x, h.global_position.y, m.rig.global_position.z)), 25.0)
		_:
			if m.rig.busy: m.rig.global_position = w.ground(h.global_transform * Vector3(4, 2, -11))
			h.shot(s, h.head.global_position if s == "eye" else h.body.global_position if s == "body" else h.legs[int(s.right(1))].knee.global_position)

func act(n: String, v: Dictionary) -> void:
	if v.has("way"): v.way = v.way.filter(func(k): return Heron.NODES.has(k))
	seed(7); h = Heron.new(v.get("beat", ["L", "M"])); add_child(h); m.herons.append(h); h.set_physics_process(false)
	var p := Heron.spot(v.from) if v.has("from") else w.ground(v.at + Vector3(0, -14, 0)); Heron.NODES.STAGE = [p.x, p.z]; m.rig.busy = not v.has("you")
	if v.has("way"): h.rotation.y = deg_to_rad(v.yaw) if v.has("yaw") else atan2(p.x - Heron.spot(v.way[0]).x, p.z - Heron.spot(v.way[0]).z)
	elif v.has("from"): var q := Heron.spot(Heron.route(v.from, v.beat[0])[1]); h.rotation.y = atan2(p.x - q.x, p.z - q.z)
	else: h.rotation.y = deg_to_rad(v.yaw)
	h.start(v.from if v.has("from") else "STAGE"); if v.has("way"): h.path = v.way.duplicate()
	if v.has("at"): h.enter(Heron.LOOK)
	if v.get("blind", false): h.blind = true; h.lens.visible = false; h.enter(Heron.BLIND); h.path = []
	if v.has("you"): m.rig.place((w.ground(h.global_transform * Vector3(v.you.x, 2, v.you.z)) if v.you.y < 9.0 else h.global_transform * Vector3(v.you.x, 0, v.you.z)) + Vector3.UP * v.you.y, 0.0)
	else: m.rig.global_position = Vector3(0, 60, 0)
	var tin: Item = null
	if v.get("carry", false): tin = m.letters.finds.clock; m.rig.hands[0].take(tin)
	h.voice = 1e9; h.sway = 0.0; h.phase = 0.0; var stay := h.global_position; var from := h.global_position; var yaw := h.rotation.y; var todo: Array = v.get("do", []).duplicate(); var was := []; var r := {slide = 0.0, turn = 0.0, leg = [9.0, 0.0], neck = [9.0, 0.0], bend = 0.0, up = 0.0, sunk = 0.0, off = 0.0, drag = 0.0, cross = 9.0, shin = 0.0, thigh = 0.0, wall = 0, reach = 0.0, few = 3, lean = 0.0, bob = [99.0, -99.0], push = 0.0, whip = 0.0, land = 99.0}
	for l in h.legs: was.append([l.at, l.foot.global_basis, l.k, Vector3.ZERO, Vector3.ZERO, 0])
	var b0 := h.body.global_position; var v0 := Vector3.ZERO; var h0 := h.head.global_basis.get_rotation_quaternion(); var shots := 0; var feet := 0; var loud := OS.has_environment("JOLT"); var ticks := int(v.secs / DT)
	for tick in ticks:
		var now := tick * DT; while todo.size() and now >= todo[0][0]: cue(todo.pop_front()[1])
		if h.beat.size() < 2 and h.path.is_empty() and h.state == Heron.WALK: h.enter(Heron.LOOK)
		if tin and h.creel.size() and h.lifting: h.lifting.custom_step(DT)
		h._physics_process(DT)
		for q in [h] + h.find_children("*", "Node3D", true, false): q.force_update_transform()
		var down := []; var on := Vector3.ZERO
		for i in 3:
			var l: Dictionary = h.legs[i]; var tips := toe_tips(i)
			if l.k >= 1.0:
				down.append(l.at)
				if was[i][2] >= 1.0 and h.state != Heron.DOWN: r.slide += was[i][0].distance_to(l.at); r.turn += rad_to_deg((was[i][1] as Basis).get_rotation_quaternion().angle_to(l.foot.global_basis.get_rotation_quaternion()))
				was[i][5] += 1; if was[i][5] == 12 or tick == ticks - 1:
					for q: Vector3 in tips: var g := q.y - w.ground(q - Vector3.UP * 0.9).y; feet += 1; r.off += absf(g); r.up = maxf(r.up, g); r.sunk = maxf(r.sunk, -g); if loud and absf(g) > 0.3: print("   %.2f s: toe %.2f over at %s" % [now, g, q.snappedf(0.1)])
			else:
				was[i][5] = 0
				for q: Vector3 in tips: var g := w.ground(q - Vector3.UP * 0.5).y - q.y; if g < 0.9: r.drag = maxf(r.drag, g); if loud and g > 0.15: print("   %.2f s: toe %.2f through something at %s" % [now, g, q.snappedf(0.1)])
			for part in [l.thigh, l.shin]: var s: float = part.global_basis.y.length(); r.leg = [minf(r.leg[0], s), maxf(r.leg[1], s)]
			var hip: Vector3 = l.thigh.global_position; var kn: Vector3 = l.shin.global_position; var ank: Vector3 = kn - l.shin.global_basis.y * Heron.L2; var gap := ank.distance_to(l.foot.global_position)
			if loud and tick > 5 and rad_to_deg((kn - hip).angle_to(was[i][3])) / DT > 450.0: print("   %.2f s: leg %d swings its thigh %.0f deg/s, step %.2f done, hip to foot %.2f" % [now, i, rad_to_deg((kn - hip).angle_to(was[i][3])) / DT, l.k, hip.distance_to(l.foot.global_position)])
			if tick > 5: r.reach = maxf(r.reach, gap); r.thigh = maxf(r.thigh, rad_to_deg((kn - hip).angle_to(was[i][3])) / DT); r.shin = maxf(r.shin, rad_to_deg((ank - kn).angle_to(was[i][4])) / DT)
			if hits(hip, kn) or hits(kn, l.foot.global_position + Vector3.UP * 0.25): r.wall += 1
			for j in i: var o: Dictionary = h.legs[j]; r.cross = minf(r.cross, apart(kn, ank, o.shin.global_position, o.shin.global_position - o.shin.global_basis.y * Heron.L2))
			was[i] = [l.at, l.foot.global_basis, l.k, kn - hip, ank - kn, was[i][5]]
		var beak := h.head.global_transform * Vector3(0, -0.22, -1.40); if hits(h.body.global_position, h.head.global_position) or hits(h.head.global_position, beak): r.wall += 1
		if h.state != Heron.DOWN: r.few = mini(r.few, down.size())
		if down.size() == 2:                                 # how far its weight is from over the two feet that carry it
			var c := Vector2(h.body.global_position.x, h.body.global_position.z); r.lean += c.distance_to(Geometry2D.get_closest_point_to_segment(c, Vector2(down[0].x, down[0].z), Vector2(down[1].x, down[1].z))); on.x += 1; r.n = r.get("n", 0) + 1
		if loud and tick % 30 == 0: print("   %.1f s: state %d at %s facing %.0f, body %.2f up, feet %s, looking at %s, %d in walls" % [now, h.state, h.global_position.snappedf(0.1), rad_to_deg(h.rotation.y), h.body.global_position.y - h.ground_y, h.legs.map(func(l): return (l.at as Vector3).snappedf(0.1)), h.gaze.snappedf(0.1), r.wall])
		for i in 5:
			var s := h.neck[i].global_basis.y.length(); r.neck = [minf(r.neck[0], s), maxf(r.neck[1], s)]; if i: r.bend = maxf(r.bend, rad_to_deg(h.neck[i].global_basis.y.angle_to(h.neck[i - 1].global_basis.y)))
		var y := h.body.global_position.y - h.ground_y; if h.state != Heron.DOWN: r.bob = [minf(r.bob[0], y), maxf(r.bob[1], y)]
		var vel := (h.body.global_position - b0) / DT; b0 = h.body.global_position; var hq := h.head.global_basis.get_rotation_quaternion(); var spin := rad_to_deg(hq.angle_to(h0)) / DT; h0 = hq
		if tick > 30:
			if loud and (vel - v0).length() / DT > 25.0: print("   jolt %.2f s: %s" % [now, (vel - v0) / DT])
			r.push = maxf(r.push, (vel - v0).length() / DT); r.whip = maxf(r.whip, spin)
		v0 = vel; r.land = minf(r.land, minf(beak.y - w.ground(beak + Vector3.UP * 0.2).y, h.head.global_position.y - w.ground(h.head.global_position).y - 0.3))
		if v.has("watch"): stay = Heron.spot(v.watch); yaw = 0.0
		elif v.get("with", false): stay = h.global_position; yaw = lerp_angle(yaw, h.rotation.y, 0.03) if tick else h.rotation.y
		cam.global_position = stay + Basis(Vector3.UP, yaw) * v.eye; cam.look_at(stay + Vector3.UP * 2.5 + (Basis(Vector3.UP, yaw) * Vector3(0, 0, -0.6) if n != "front" else Vector3.ZERO)); cam.force_update_transform()
		if film and shots < v.shoot[2] and now >= lerpf(v.shoot[0], v.shoot[1], shots / float(v.shoot[2] - 1)) - 1e-4:
			for i in 2 if shots == 0 else 1: RenderingServer.force_draw(false)
			get_viewport().get_texture().get_image().save_png("%s/%s_%05.2f.png" % [dir, n, now]); shots += 1
	print("%-10s went %.1f m | feet: slid %.3f m turned %.0f deg, toe ends off %.3f m on average, %.2f over, %.2f under; dragged %.2f deep; %d down at least | legs %.2f to %.2f long, %.2f m short of the foot, thigh %.0f shin %.0f deg/s, shins %.2f apart | neck %.2f to %.2f long, bent %.0f a joint, head %.0f deg/s, lowest %.2f | body %.2f to %.2f up, %.0f m/s2, %.2f m from over its feet | %d in walls" % [n, from.distance_to(h.global_position), r.slide, r.turn, r.off / maxi(feet, 1), r.up, r.sunk, r.drag, r.few, r.leg[0], r.leg[1], r.reach, r.thigh, r.shin, r.cross, r.neck[0], r.neck[1], r.bend, r.whip, r.land, r.bob[0], r.bob[1], r.push, r.lean / r.get("n", 1), r.wall])
	if tin: h.empty_creel(); m.letters.put_back(tin)
	m.rig.hands[0].item = null; m.herons.clear(); h.queue_free(); await get_tree().process_frame
