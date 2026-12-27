class_name Heron extends Node3D
## A tall wading machine. What its lamp touches it sees; what it can't see it may hear.
## Shoot out the lens and it is blind. Break its knees and it sits down for the night.
enum {WALK, LOOK, PICK, HUNT, SEARCH, STRIKE, BLIND, DOWN, LEAVE}
static var NODES := {A = [-30, 43], B = [-8, 41.5], C = [10, 43.5], D = [21, 43], E = [-41, 23], F = [-20, 23], G = [0, 22], H = [17, 21.5], I = [40, 23], Z = [72, 23], J = [-41, 0], K = [-27, 9], L = [-8, 8], M = [11, 10], N = [28, 9.5], O = [27.5, -9], P = [8, -9.5], Q = [-15, -9],
	R = [-41, -41], S = [-20, -41.5], T = [0, -41.5], V = [38, -41.5], J2 = [-41, -20], E2 = [-41, 36], Y = [-34, 1], X = [74, -41.5]}
const LINKS := ["AB", "BC", "CD", "CH", "AE2", "E2E", "EF", "FG", "GH", "HI", "IZ", "HM", "EJ", "JY", "YK", "YQ", "KL", "LM", "MN", "NO", "OP", "PQ", "PL", "QL", "JJ2", "J2R", "RS", "ST", "TV", "VX"]
const HIPS := [Vector3(-0.32, -0.38, -0.40), Vector3(0.32, -0.38, -0.40), Vector3(0, -0.38, 0.62)]
const REST := [Vector3(-1.25, 0, -1.10), Vector3(1.25, 0, -1.10), Vector3(0, 0, 1.75)]
const L1 := 1.95
const L2 := 3.3
const TALL := 4.35

static var net := {}
var beat: Array = []             # the nodes it walks between
var path: Array = []
var state := WALK
var t := 0.0
var speed := 0.0
var going := Vector3.ZERO        # which way, and how fast
var climb := 0.0
var veer := 0.0                  # how fast it wants to be turning, and is
var spin := 0.0
var goal := Vector3.ZERO
var ground_y := 0.0
var body: Node3D
var neck: Array[MeshInstance3D] = []
var head := Node3D.new()
var jaw_a: MeshInstance3D
var jaw_b: MeshInstance3D
var lens: MeshInstance3D
var lid: MeshInstance3D
var lift := 0.4                  # how open the eye is
var blink := 3.0
var dead_lens: MeshInstance3D
var legs := []                   # {thigh, shin, foot, at, from, to, k, knee}
var lamp := SpotLight3D.new()
var beam: MeshInstance3D
var beam_mat: ShaderMaterial
var alarm := 0.0                 # 0..1, how sure it is that it sees you
var sees := false
var last_seen := Vector3.ZERO
var lost := 0.0
var strike_at := Vector3.ZERO
var struck := false
var knees := 0
var blind := false
var gaze := Vector3.ZERO         # where the lamp points
var look_yaw := 0.0
var low := 0.0                   # how far it has sat down
var creel: Array[Item] = []
var lifting: Tween
var prize: MeshInstance3D          # the light on what it took
var whine: AudioStreamPlayer3D
var voice := 6.0
var sway := randf() * 10.0
var stagger := 0.0
var heard := Vector3.INF
var phase := randf() * TAU
var look_at_only := Vector3.INF       # pictures: stand still and look there

func _init(route: Array = []) -> void: beat = route; name = "Heron"

static func spot(k: String) -> Vector3:
	var p: Array = NODES[k]; return World.it.ground(Vector3(p[0], -8.0 if p[1] > -30 or p[0] < -36 else -5.0, p[1]))

static func web() -> Dictionary:
	if net.is_empty():
		for l: String in LINKS:
			var a := l.substr(0, 2) if l.length() == 4 or (l.length() == 3 and l[1] == "2") else l.substr(0, 1); var b := l.substr(a.length())
			for q in [[a, b], [b, a]]:
				if not net.has(q[0]): net[q[0]] = []
				net[q[0]].append(q[1])
	return net

static func nearest(p: Vector3) -> String:
	var best := "L"; var d := 1e9
	for k in NODES: var q := Vector2(NODES[k][0] - p.x, NODES[k][1] - p.z).length(); if q < d: d = q; best = k
	return best

static func route(a: String, b: String) -> Array:
	var from := {a: a}; var q := [a]; var w := web()
	while q.size():
		var n: String = q.pop_front()
		if n == b: break
		for m in w.get(n, []): if not from.has(m): from[m] = n; q.append(m)
	if not from.has(b): return []
	var out := [b]; while out[0] != a: out.push_front(from[out[0]])
	return out

func _ready() -> void:
	body = Node3D.new(); add_child(body); World.thing("h_body", body)
	for i in 5: neck.append(World.thing("h_neck", self))
	add_child(head); World.thing("h_head", head); lens = World.thing("h_eye", head); dead_lens = World.thing("h_eye_dead", head); dead_lens.visible = false
	lid = World.thing("h_lid", head, Vector3(0, 0.02, -0.33))
	jaw_a = World.thing("h_beak", head, Vector3(0, -0.20, -0.30)); jaw_b = World.thing("h_beak", head, Vector3(0, -0.24, -0.30)); jaw_b.scale.y = -1.0
	for i in 3:
		var l := {thigh = World.thing("h_thigh", self), shin = World.thing("h_shin", self), foot = World.thing("h_foot", self), at = Vector3.ZERO, from = Vector3.ZERO, to = Vector3.ZERO, k = 1.0, turn = Basis.IDENTITY, was = Basis.IDENTITY, knee = null, hurt = false, blob = blot()}
		l.knee = zone("knee%d" % i, 0.34); legs.append(l)
	zone("eye", 0.36, head, Vector3(0, 0.02, -0.38)); zone("body", 0.75, body)
	lamp.spot_range = 34.0; lamp.spot_angle = 17.0; lamp.spot_attenuation = 0.7; lamp.light_color = Color(1.0, 0.80, 0.48); lamp.position = Vector3(0, 0.02, -0.5); lamp.shadow_enabled = true; lamp.shadow_blur = 1.5; head.add_child(lamp)
	beam = MeshInstance3D.new(); var c := CylinderMesh.new(); c.top_radius = 0.24; c.bottom_radius = 7.2; c.height = 24.0; c.radial_segments = 28; c.rings = 6; c.cap_top = false; c.cap_bottom = false; beam.mesh = c
	beam_mat = ShaderMaterial.new(); beam_mat.shader = load("res://shaders/beam.gdshader"); beam.material_override = beam_mat; beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	beam.rotation.x = PI / 2; beam.position = Vector3(0, 0.02, -12.45); head.add_child(beam)
	for q in find_children("*", "MeshInstance3D", true, false): q.layers = 2        # its own beak must not shade its lamp
	lamp.shadow_caster_mask = 0xFFFFF & ~(2 | World.TOWN); lamp.shadow_normal_bias = 1.5
	prize = Life.halo(Color(1.0, 0.62, 0.25), 1.5, 0.55); prize.position = Vector3(0, -0.34, -1.15); prize.visible = false; head.add_child(prize)
	whine = Sound.loop("lens", head, -80, 5.0)
	lens.set_instance_shader_parameter("glow", Color(1, 0.75, 0.4, 1))
	set_physics_process(true)

func zone(k: String, r: float, up: Node = self, at := Vector3.ZERO) -> StaticBody3D:
	var b := StaticBody3D.new(); b.collision_layer = 4; b.collision_mask = 0; var c := CollisionShape3D.new(); var s := SphereShape3D.new(); s.radius = r; c.shape = s; b.add_child(c); b.position = at
	b.set_meta("heron", self); b.set_meta("zone", k); up.add_child(b); return b

func start(k: String) -> void:
	var p := spot(k); global_position = p; ground_y = p.y
	for i in 3: legs[i].at = World.it.ground(global_transform * (REST[i] + Vector3.UP * 2)); legs[i].from = legs[i].at; legs[i].to = legs[i].at; legs[i].turn = global_basis
	body.global_position = p + Vector3.UP * TALL; head.global_position = head_rest(); gaze = p - global_basis.z * 9.0
	path = route(k, beat[0]) if beat else []; enter(WALK)

func settle() -> void:
	for i in 3: legs[i].at = World.it.ground(global_transform * (REST[i] * [1.0, 1.25, 0.9][i] + Vector3.UP * 2)); legs[i].k = 1.0; legs[i].turn = global_basis
	gaze = look_at_only; body.global_position = global_position + Vector3.UP * TALL
	for i in 90: carry(0.05)
	set_physics_process(false)

func enter(s: int) -> void:
	var was := state; state = s; t = 0.0
	match s:
		HUNT:
			lost = 0.0; if was != STRIKE: Sound.at("heron_see", head.global_position, -9, 1, 14)          # not again after every blow
		STRIKE: struck = false; veer = 0.0; Sound.at("servo", head.global_position, -2, 0.7, 10)
		BLIND: Sound.at("heron_hurt", head.global_position, -9, 1, 14)
		DOWN: Sound.at("heron_down", body.global_position, -7, 1, 16); Sound.at("groan", body.global_position, -6, 0.9, 16); Sound.after(1.1, "crash", global_position, -2, 0.7, 16); Sound.after(1.1, "thud", global_position, 0, 0.6, 16); empty_creel()

## It holds up what it took in the tip of its beak, shining, where you can see it and hear it rattle, until somebody sits it down.
func steal(i: Item) -> void:
	Main.it.rig.forget(i)
	if i.hand: i.hand.item = null
	i.hand = null; i.where = "creel"; i.freeze = true; i.visible = true; i.reparent(head); i.inside(0.0); i.glow(0.18); creel.append(i); prize.visible = true; Sound.at("whoosh", i.global_position, 0, 1, 10); rattle(4.0)
	lifting = create_tween(); lifting.tween_property(i, "transform", Transform3D(Basis.IDENTITY, Vector3(0, -0.34, -1.5 + 0.3 * creel.size())), 0.45)
	await get_tree().create_timer(1.3).timeout; if creel: Sound.at("heron_idle", head.global_position, -12, 1.5, 12); rattle(0.0)
func rattle(db: float) -> void:
	if creel: var bell: bool = creel[-1].part == "bell"; Sound.at("handbell" if bell else creel[-1].soft, head.global_position, db - (12.0 if bell else 6.0), 1, 10)

func empty_creel() -> void:
	if lifting: lifting.kill()
	var from := body.global_position; var to := head.global_position - head.global_basis.z * 1.15; var room := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, 1)).is_empty(); rattle(6.0)
	for i in creel: i.where = ""; i.visible = true; i.reparent(get_parent()); i.global_position = (to if room else from) + Vector3(randf_range(-.2, .2), 0.0, 0); i.freeze = false
	creel.clear(); prize.visible = false
	if knees >= 3: Main.it.drop_rounds(body.global_position + global_basis.x * 0.9)

func shot(z: String, p: Vector3) -> void:
	Fx.spark(p, (Main.it.rig.head() - p).normalized())
	if state == DOWN: Sound.at("hit_metal", p, 0, 1, 8); return
	if z == "eye" and not blind:
		blind = true; lens.visible = false; dead_lens.visible = true; Sound.at("glass", p, 2, 0.8, 12); enter(BLIND); stagger = 1.0
	elif z.begins_with("knee"):
		var l: Dictionary = legs[int(z.right(1))]
		Sound.at("hit_metal", p, 3, 0.8, 10); stagger = 0.8; knees += 1 if l.hurt else 1; l.hurt = true
		if knees >= 3: enter(DOWN)
		else: Sound.at("heron_hurt", head.global_position, -11, 1.1, 12); last_seen = Main.it.rig.global_position; if state != BLIND: enter(SEARCH if blind else HUNT)
	else:
		Sound.at("hit_metal", p, 2, 1, 9); stagger = 0.3
		if not blind and state != HUNT and state != STRIKE: last_seen = Main.it.rig.global_position; enter(SEARCH)

func hear(p: Vector3, r: float) -> void:
	if state in [DOWN, LEAVE, STRIKE] or (Main.it.boat.aboard and r < 30.0): return
	var d := p.distance_to(global_position)
	if d > r: return
	heard = p
	if state == HUNT: return
	last_seen = p
	if blind and d < 9.0: strike(p)
	elif state != SEARCH or t > 1.5: enter(SEARCH); if r > 30: Sound.after(randf_range(0.0, 0.9), "heron_idle", head.global_position, -12, 1.2, 10)          # one after another

func strike(p: Vector3) -> void: strike_at = p; enter(STRIKE)

func head_rest() -> Vector3: return body.global_transform * Vector3(0, 1.45, -1.70)

func look_for(d: float) -> void:
	sees = false
	if blind or state in [DOWN, LEAVE] or Main.it.rig.busy or Main.it.boat.aboard:       # they leave the boat alone
		alarm = move_toward(alarm, 0, d); if state == HUNT and Main.it.boat.aboard: enter(SEARCH)
		return
	var rig := Main.it.rig; var eye := lamp.global_position; var f := -lamp.global_basis.z
	for p in [rig.head(), rig.global_position + Vector3.UP * 0.9]:
		var v: Vector3 = p - eye; var l := v.length()
		if l > 30.0 or f.angle_to(v) > deg_to_rad(16.0): continue
		var q := PhysicsRayQueryParameters3D.create(eye, p, 1); if get_world_3d().direct_space_state.intersect_ray(q).is_empty(): sees = true; last_seen = rig.global_position; alarm += d * lerpf(1.7, 0.55, l / 30.0) * (1.3 if state in [HUNT, SEARCH] else 1.0); break
	if not sees: alarm -= d * 0.45
	alarm = clampf(alarm, 0.0, 1.0)

func _physics_process(d: float) -> void:
	t += d; sway += d; voice -= d; look_for(d)
	var rig := Main.it.rig; var want := 0.0; var to := goal
	var flat := func(a: Vector3, b: Vector3) -> float: return Vector2(a.x - b.x, a.z - b.z).length()
	match state:
		WALK, LEAVE:
			if path.is_empty() and state == WALK: path = route(nearest(global_position), beat[randi() % beat.size()]); if path.size() < 2: enter(LOOK)
			if path.size():
				var n := spot(path[0]); to = n; want = 1.35 if state == WALK else 2.2
				if flat.call(global_position, n) < 1.0: path.pop_front(); if state == WALK and randf() < 0.45: enter(PICK if randf() < 0.4 else LOOK)
			look_yaw = curious() + sin(sway * 0.55 + phase) * 0.75
			gaze_to(global_position + Basis(Vector3.UP, look_yaw) * -global_basis.z * (9.0 + 3.0 * sin(sway * 0.23)), d, 2.0)
			if alarm > 0.35 and state == WALK: enter(SEARCH)
			if voice < 0: voice = randf_range(14, 34); Sound.at("heron_idle", head.global_position, -16, 1, 10)
		LOOK:
			look_yaw = curious() + sin(t * 1.0) * 1.35; gaze_to(global_position + Basis(Vector3.UP, look_yaw) * -global_basis.z * 10.0, d, 2.0)
			if alarm > 0.35: enter(SEARCH)
			elif t > 6.0: enter(WALK)
		PICK:
			gaze_to(global_position - global_basis.z * 3.0, d, 2.0)
			if alarm > 0.35: enter(SEARCH)
			elif t > 4.5: enter(WALK); Sound.at("tin", head.global_position, -6)
		SEARCH:
			if not blind: gaze_to(last_seen + Vector3(sin(t * 1.3) * 2.2 * minf(t * 0.3, 1.0), 0.8, cos(t * 0.9) * 1.6 * minf(t * 0.3, 1.0)), d, 4.0)
			if flat.call(global_position, last_seen) > 8.0: to = last_seen; want = 1.8
			if alarm >= 1.0: enter(HUNT)
			elif t > 9.0: path = []; enter(BLIND if blind else WALK)
		HUNT:
			gaze_to(last_seen + Vector3.UP * 1.1, d, 6.0); lost = 0.0 if sees else lost + d
			var q: float = flat.call(global_position, last_seen)
			if q > 3.6: to = last_seen; want = 3.1
			if q < 4.6 and lost < 1.0 and t > 1.2 and open_air(): strike(rig.global_position)
			if lost > 5.0: enter(SEARCH)
		STRIKE:
			if t < 0.55 and not blind and sees: strike_at = rig.global_position
			gaze_to(strike_at, d, 9.0); face(strike_at, d, 2.0)
			if t > 0.92 and not struck:
				struck = true; Sound.at("clank", strike_at, 2, 0.8, 9); Sound.at("thud", strike_at, -2, 0.9, 9); Fx.puff(strike_at, Vector3.UP); if World.it.water > strike_at.y - 0.1: Fx.splash(strike_at, 2.0)
				if not Main.it.boat.aboard and flat.call(rig.global_position, strike_at) < 1.15 and absf(rig.global_position.y - strike_at.y) < 2.0: Main.it.hurt(self)
			if t > 2.3: enter(SEARCH if blind or lost > 1 else HUNT); lost = 0.0
		BLIND:
			if path.is_empty(): path = route(nearest(global_position), beat[randi() % beat.size()])
			if path.size(): to = spot(path[0]); want = 0.8; if flat.call(global_position, to) < 1.2: path.pop_front()
			gaze_to(global_position + Vector3(sin(sway * 2.1), 0.2 * sin(sway * 3.3), cos(sway * 1.3)) * 6.0 + Vector3.UP * 3.0, d, 3.0)
	if state != STRIKE: veer = 0.0
	want *= 0.72 if knees else 1.0; var aim := Vector3.ZERO                    # it is heavy: it leans into a walk, and out of one
	if state != DOWN and want > 0.0:
		var steer := way(to); face(steer, d, 1.6); var f := -global_basis.z; var v := steer - global_position; v.y = 0; v = v.normalized()
		aim = (f * 0.4 + v * 0.6) * want * clampf(f.dot(v) + 0.3, 0.05, 1.0)
	going = going.move_toward(aim, d * (6.0 if state == DOWN else 1.5 + 0.9 * going.length())); speed = going.length(); global_position += going * d
	spin = move_toward(spin, veer, d * (3.0 if state in [HUNT, STRIKE] else 1.6)); rotation.y += spin * d
	stride(d); carry(d)

## Off the network it walks along it as far as it can, so it never tries a wall.
func way(to: Vector3) -> Vector3:
	if absf(World.it.ground(to + Vector3.UP * 3).y - ground_y) < 1.2 and Vector2(to.x - global_position.x, to.z - global_position.z).length() < 14.0 and clear_to(to): return to
	var r := route(nearest(global_position), nearest(to))
	if r.is_empty(): return to
	var a := spot(r[0]); if r.size() > 1 and Vector2(a.x - global_position.x, a.z - global_position.z).length() < 1.6: a = spot(r[1])
	elif r.size() > 1 and Vector2(spot(r[1]).x - global_position.x, spot(r[1]).z - global_position.z).length() < a.distance_to(spot(r[1])): a = spot(r[1])
	return a

## Room to walk straight there: nothing taller than a cart in the way of its legs.
func clear_to(to: Vector3) -> bool:
	var a := global_position + Vector3.UP * 2.4; var b := Vector3(to.x, a.y, to.z); var side := (b - a).cross(Vector3.UP).normalized() * 0.8
	for o: Vector3 in [Vector3.ZERO, side, -side]: if get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a + o, b + o, 1)): return false
	return true

## Within earshot it leans a little towards you without knowing why. Keeps a quiet street from staying quiet.
func curious() -> float:
	var v := Main.it.rig.global_position - global_position; var l := Vector2(v.x, v.z).length()
	if l > 30.0 or Main.it.boat.aboard: return 0.0
	return clampf(wrapf(atan2(-v.x, -v.z) - rotation.y, -PI, PI), -1.3, 1.3) * 0.55 * smoothstep(30.0, 12.0, l)

func open_air() -> bool:
	var p := Main.it.rig.head(); return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(p, p + Vector3.UP * 9.0, 1)).is_empty()

func face(p: Vector3, d: float, rate: float) -> void:
	var v := p - global_position; if Vector2(v.x, v.z).length() < 0.2: return
	rate *= 0.7 if state != HUNT else 1.0; veer = clampf(wrapf(atan2(-v.x, -v.z) - rotation.y, -PI, PI) * 3.0, -rate, rate)

func gaze_to(p: Vector3, d: float, rate: float) -> void: gaze = gaze.lerp(p, 1.0 - exp(-rate * d))

func stride(d: float) -> void:
	var moving := 0
	for l in legs: if l.k < 1.0: moving += 1
	var worst := -1; var far := 0.55 + speed * 0.12
	for i in 3:
		var l: Dictionary = legs[i]
		if l.k >= 1.0:
			var rest: Vector3 = global_transform * (REST[i] * (1.0 + low * 0.5)); var q := Vector2(rest.x - l.at.x, rest.z - l.at.z).length()
			if q > far: far = q; worst = i
	if worst >= 0 and moving < (2 if speed > 2.4 else 1) and state != DOWN:
		var l: Dictionary = legs[worst]; var rest: Vector3 = global_transform * REST[worst] - global_basis.z * minf(speed * 0.55, 1.3)
		l.was = l.turn; l.from = l.at; l.to = World.it.ground(Vector3(rest.x, ground_y + 2.6, rest.z)); l.k = 0.0
		if absf(l.to.y - ground_y) > 3.0: l.to.y = ground_y
		if randf() < 0.5: Sound.at("servo", l.at + Vector3.UP * 3, -10, 0.75, 6)
	var y := 0.0
	for i in 3:
		var l: Dictionary = legs[i]
		if l.k < 1.0:
			l.k = minf(l.k + d / clampf(0.95 - speed * 0.17, 0.42, 0.95), 1.0); var e: float = smoothstep(0.0, 1.0, l.k)
			l.at = (l.from as Vector3).lerp(l.to, e) + Vector3.UP * sin(PI * l.k) * (0.75 + absf(l.to.y - l.from.y) * 0.5)
			l.turn = (l.was as Basis).slerp(global_basis.orthonormalized(), e)        # a foot turns in the air, never on the ground
			if l.k >= 1.0:
				var wet: bool = World.it.water > l.at.y - 0.05; Sound.at("clank", l.at, -3, 0.62, 9)
				rattle(-6.0); var by: float = l.at.distance_to(Main.it.rig.global_position)
				if by < 8.0: Sound.at("thud", l.at, lerpf(-3.0, -14.0, by / 8.0), 0.8, 6); for h in Main.it.rig.hands: h.buzz(0.35 * (1.0 - by / 8.0), 0.05)          # in the ground, and in you
				if wet: Sound.at("splash", l.at + Vector3.UP * 0.2, -4, 0.8, 7); Fx.splash(Vector3(l.at.x, World.it.water, l.at.z), 1.6)
				else: Fx.puff(l.at, Vector3.UP * 0.4)
		y += (l.to.y if l.k < 1.0 else l.at.y) / 3.0
	climb = lerpf(climb, (y - ground_y) * 2.8, 1.0 - exp(-7.0 * d)); ground_y += climb * d; global_position.y = ground_y

func carry(d: float) -> void:
	low = move_toward(low, 1.0 if state == DOWN else 0.0, d * 0.75); stagger = move_toward(stagger, 0, d * 0.8)
	var sit := smoothstep(0.0, 1.0, low); var lean := Vector3.ZERO
	for l in legs: lean += (l.at - global_position) / 3.0
	var up := TALL - 3.35 * sit + sin(sway * 1.7) * 0.04 - (0.5 if state == PICK else 0.0) * sin(clampf(t / 4.5, 0, 1) * PI)
	var tgt := global_position + Vector3(lean.x, 0, lean.z) * 0.55 + Vector3.UP * up
	body.global_position = body.global_position.lerp(tgt, 1.0 - exp(-5.0 * d))
	var tilt := 0.10 * sit + 0.03 * sin(sway * 1.2) + stagger * 0.22 * sin(t * 17.0) + (0.22 if state == STRIKE and t < 0.8 else (-0.3 if state == STRIKE and t < 1.5 else 0.0))
	body.basis = body.basis.slerp(Basis.from_euler(Vector3(tilt, 0, 0.05 * sin(sway * 0.9) + 0.12 * sit)), 1.0 - exp(-6.0 * d))
	# head: rides over the body, comes down to pick things up, stabs
	var h := head_rest() + Vector3(0, 0.07 * sin(sway * 1.3), 0); var rate := 4.0; var aim := gaze
	if state == PICK: h = h.lerp(global_position - global_basis.z * 2.7 + Vector3.UP * 0.9, smoothstep(0.0, 0.35, t / 4.5) * (1.0 - smoothstep(0.7, 1.0, t / 4.5))); aim = h + Vector3(0, -1, 0) - global_basis.z * 0.5 if t > 0.9 and t < 3.6 else gaze
	if state == STRIKE:
		if t < 0.75: h += Vector3.UP * 0.5 + global_basis.z * 0.9
		elif t < 1.45: h = strike_at + (head_rest() - strike_at).normalized() * 1.35 + Vector3.UP * 0.1; rate = 26.0
	if state == DOWN: h = body.global_position - global_basis.z * 1.9 + Vector3(0.3, -0.55, 0); aim = h - global_basis.z * 3 + Vector3.DOWN * 1.2
	head.global_position = head.global_position.lerp(h, 1.0 - exp(-rate * d))
	var v := aim - head.global_position
	if v.length() > 0.3:
		var b := Basis.looking_at(v.normalized(), Vector3.UP if absf(v.normalized().y) < 0.98 else global_basis.z); head.global_basis = Basis(head.global_basis.get_rotation_quaternion().slerp(b.get_rotation_quaternion(), 1.0 - exp(-(8.0 if state != STRIKE else 14.0) * d)))
	var gape := 0.05 + (0.30 if state == STRIKE and t < 0.9 else 0.0) + (0.22 * absf(sin(t * 7.0)) if state == PICK and t > 1.4 and t < 3.4 else 0.0) + 0.10 * alarm
	blink -= d
	if blink < 0.0: blink = randf_range(2.5, 7.0)
	var open := 0.42 + 0.05 * sin(sway * 0.8) + 0.55 * alarm                  # half asleep until it thinks it has seen you
	if state in [HUNT, STRIKE]: open = 1.05
	elif state == SEARCH: open = 0.75
	elif state == PICK: open = 0.30
	elif state == BLIND: open = 0.15
	elif state == DOWN: open = -0.55
	if blink < 0.16 and state not in [HUNT, STRIKE, DOWN]: open = -0.6
	lift = lerpf(lift, open, 1.0 - exp(-(26.0 if blink < 0.3 or state == HUNT else 7.0) * d)); lid.rotation.x = lift
	jaw_a.rotation.x = gape; jaw_b.rotation.x = -gape
	var n0: Vector3 = body.global_transform * Vector3(0, 0.12, -0.98); var n3 := head.global_position + head.global_basis.z * 0.02
	var span := n0.distance_to(n3); var n1 := n0 + (body.global_basis * Vector3(0, 0.75, -0.75)).normalized() * span * 0.55; var n2 := n3 + (head.global_basis.z * 0.75 + Vector3.DOWN * 0.6).normalized() * span * 0.45
	var p0 := n0
	for i in 5:
		var p1 := n0.bezier_interpolate(n1, n2, n3, (i + 1) / 5.0); limb(neck[i], p0, p1, 0.42, 1.0); p0 = p1
	for i in 3:
		var l: Dictionary = legs[i]; var hip: Vector3 = body.global_transform * HIPS[i]; var ank: Vector3 = l.at + Vector3.UP * 0.17
		var a := ank - hip; var dist := clampf(a.length(), absf(L2 - L1) + 0.05, L1 + L2 - 0.02); var dir := a.normalized()
		var out: Vector3 = (global_basis * REST[i]).normalized() + Vector3.UP * 0.85; out = (out - dir * out.dot(dir)).normalized()
		var x := (L1 * L1 - L2 * L2 + dist * dist) / (2.0 * dist); var kn := hip + dir * x + out * sqrt(maxf(L1 * L1 - x * x, 0.0))
		limb(l.thigh, hip, kn, L1 + 0.05, -1.0); limb(l.shin, kn, ank, L2, -1.0); l.foot.global_transform = Transform3D(l.turn, ank); l.knee.global_position = kn
		var b: MeshInstance3D = l.blob; b.global_position = l.at + Vector3.UP * 0.035; b.visible = l.k >= 1.0 or l.k < 0.12
	var e := World.it.evening; var on := 0.0 if blind or state == DOWN else 1.0; var hot := 1.0 if state in [HUNT, STRIKE] else smoothstep(0.1, 1.0, alarm) * 0.7
	var c := Color(1.0, 0.70, 0.32).lerp(Color(1.0, 0.18, 0.08), hot); lamp.light_color = c; lamp.light_energy = World.it.eyes * on * lerpf(9.0, 23.0, smoothstep(0.3, 0.8, e)); lamp.visible = on > 0
	beam.visible = on > 0; beam_mat.set_shader_parameter("floor_y", ground_y); beam_mat.set_shader_parameter("tint", Vector3(c.r, c.g, c.b) * lerpf(0.20, 0.55, smoothstep(0.1, 0.8, e)) * (1.0 + hot)); lens.set_instance_shader_parameter("glow", Color(c.r, c.g * 0.9, c.b * 0.7, 1.35))
	if whine: whine.volume_db = lerpf(-60.0, -8.0, sqrt(alarm)) if on > 0 else -80.0; whine.pitch_scale = 0.7 + alarm * 0.7

## The dark under a foot that is down.
func blot() -> MeshInstance3D:
	var q := MeshInstance3D.new(); var p := PlaneMesh.new(); p.size = Vector2(1.9, 1.9); q.mesh = p; q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; q.top_level = true
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/blot.gdshader"); q.material_override = m; add_child(q); return q

## Lay a part between two points. `s` is +1 if it is modelled up +y, -1 if down.
func limb(m: Node3D, a: Vector3, b: Vector3, l: float, s: float) -> void:
	var y := (b - a) * s; var n := y.length(); y /= maxf(n, 1e-4); var x := y.cross(global_basis.z); if x.length() < 0.05: x = global_basis.x
	x = x.normalized(); m.global_transform = Transform3D(Basis(x, y * (n / l), x.cross(y)), a)
