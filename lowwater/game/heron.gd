class_name Heron extends Node3D
## A tall wading machine. What its lamp touches it sees; what it can't see it may hear.
## Shoot out the lens and it is blind. Break its knees and it sits down for the night.
enum {WALK, LOOK, PICK, HUNT, SEARCH, STRIKE, BLIND, DOWN, LEAVE, PEEK}
static var NODES := {A = [-30, 43], B = [-8, 41.5], C = [10, 44.3], C2 = [14.25, 43.5], D = [21, 44.2], E = [-41, 23], F = [-20, 23], G = [0, 22], H = [14.25, 26], H2 = [23.3, 26.4], I = [40, 23], Z = [72, 23], J = [-41, 0], K = [-24, 6], K2 = [-18, 11.5], L = [-8, 8], M = [11, 10], M2 = [14.25, 14.6], N = [28, 9.5], O = [28.5, -4], O2 = [14.3, -7], P = [8, -9.5], Q = [-15, -9],
	R = [-41, -41], S = [-20, -41.5], T = [0, -41.5], V = [38, -41.5], J2 = [-41, -20], E2 = [-41, 43], Y = [-34, 1], X = [74, -41.5]}
const LINKS := ["AB", "BC", "CD", "CC2", "C2H", "AE2", "E2E", "EF", "FG", "GH", "HH2", "H2I", "IZ", "HM2", "M2M", "EJ", "JY", "YK", "YQ", "KK2", "K2L", "LM", "MN", "NO", "OO2", "O2P", "PQ", "PL", "QL", "JJ2", "J2R", "RS", "ST", "TV", "VX"]
const HIPS := [Vector3(-0.32, -0.38, -0.40), Vector3(0.32, -0.38, -0.40), Vector3(0, -0.38, 0.62)]
const REST := [Vector3(-1.25, 0, -1.10), Vector3(1.25, 0, -1.10), Vector3(0, 0, 1.75)]
const L1 := 1.95
const L2 := 3.3
const TALL := 4.35
const NECK := 2.1                # five links with bellows between: an eighth shorter or a little longer, no more
const BEAK := Vector3(0, -0.30, -1.42)
const TURN := [0.0, -TAU / 3.0, TAU / 3.0]          # which way each toe points
const PAD := 0.62                # from a toe's hinge out to where it bears
const BY := [Vector3(0, 0, 0.4), Vector3(0, 0, -0.4), Vector3(0.4, 0, 0), Vector3(-0.4, 0, 0), Vector3(0, 0, 0.9), Vector3(0.5, 0, 0.9), Vector3(-0.5, 0, 0.9), Vector3(0.9, 0, 0), Vector3(-0.9, 0, 0), Vector3(1.4, 0, 0.2), Vector3(-1.4, 0, 0.2)]          # where else to try, beside a bad foothold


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
var dark_lens: MeshInstance3D
var legs := []                   # {thigh, shin, foot, at, from, to, k, knee, load, bend and fit: how its toes are and should be}
var hull: StaticBody3D; var throat: StaticBody3D
var lamp := SpotLight3D.new()
var beam: MeshInstance3D
var beam_mat: ShaderMaterial
var alarm := 0.0                 # 0..1, how sure it is that it sees you
var sees := false
var last_seen := Vector3.ZERO
var lost := 0.0; var sulk := 0.0          # it has given you up in there, for now
var strike_at := Vector3.ZERO
var struck := false
var rush := false                # too far to reach from where it stands
var knees := 0
var glare: MeshInstance3D
var blind := false
var gaze := Vector3.ZERO         # where the lamp points
var look_yaw := 0.0
var aim := Vector3.ZERO          # how it means to be going
var next := -1                   # the leg it is taking its weight off
var step := 1.0                  # how far through a step, and how long one takes
var pace := 0.7
var sway_v := Vector3.ZERO       # the body rides on springs over its feet: how fast it is going against the rest of it
var tilt := Vector2.ZERO         # nose up, left down
var tilt_v := Vector2.ZERO
var hold := Vector3.ZERO         # where the head is, before it pecks
var hold_v := Vector3.ZERO
var cock := Transform3D.IDENTITY # where it was when it struck
var whip := 0.0                  # how fast the head is turning
var haste := 2.0
var shy := Vector3.ZERO          # what keeps the head out of a wall
var peck := Vector3.ZERO
var rouse := 0.0
var pane := Vector3.ZERO; var faces := Vector3.ZERO          # the window it looks in at, and which way that faces
var eye_to := Vector3.ZERO       # what of the room it is looking at
var bow := 0.0                   # how far it has stooped to it
var stare := 0.0; var fuss := 0.0          # how long it has looked, and how long it took to get there
var jab := 0.0                   # seconds into putting its beak through
var cue := 0.0                   # it heard something in there
var tried: Array[int] = []       # windows it has looked in at already
var landed := 0.0                # seconds since it hit the ground
var tick := 0
var toes: MultiMeshInstance3D
var yokes: MultiMeshInstance3D
var barrels: MultiMeshInstance3D   # the rams that work hips and knees, and the rods that slide in them
var rods: MultiMeshInstance3D
var far := PackedFloat32Array()  # how far the light gets, all the way round the edge of it
var due := Vector3.INF           # blind, and turning towards a noise to strike at it
var image := []                  # itself, in the pools
var bed := Vector3.ZERO          # what it lies on: how high, and how it slopes
var creel: Array[Item] = []
var lifting: Tween
var prize: MeshInstance3D          # the light on what it took
var whine: AudioStreamPlayer3D
var voice := 6.0
var sway := randf() * 10.0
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
	add_child(head); World.thing("h_head", head); lens = World.thing("h_eye", head); dead_lens = World.thing("h_eye_dead", head); dead_lens.visible = false; dark_lens = World.thing("h_eye_out", head); dark_lens.visible = false
	lid = World.thing("h_lid", head, Vector3(0, 0.02, -0.33))
	jaw_a = World.thing("h_beak", head, Vector3(0, -0.28, -0.30)); jaw_b = World.thing("h_beak", head, Vector3(0, -0.32, -0.30)); jaw_b.scale.y = -1.0
	for i in 3:
		var l := {thigh = World.thing("h_thigh", self), shin = World.thing("h_shin", self), foot = World.thing("h_foot", self), at = Vector3.ZERO, from = Vector3.ZERO, to = Vector3.ZERO, k = 1.0, turn = Basis.IDENTITY, was = Basis.IDENTITY, knee = null, hurt = false, buck = 0.0, load = 1.0, bend = [0.0, 0.0, 0.0], fit = [0.0, 0.0, 0.0], miss = 0.0, tries = 9, top = 0.0, tall = 0.75, spot = Vector3.ZERO, now = Basis.IDENTITY, old = [0.0, 0.0, 0.0], base = 0.0, high = 0.0, fold = 1.0, up = Vector3.UP, blob = blot()}
		l.knee = zone("knee%d" % i, 0.42); l.bar = tubes("leg", 2, 0.12, L1); (l.bar.get_child(1).shape as CapsuleShape3D).height = L2; legs.append(l)
	toes = many("h_toe", 9)
	zone("eye", 0.36, head, Vector3(0, 0.02, -0.38)); zone("body", 0.75, body); hull = tubes("body", 1, 0.48, 2.9, body); hull.get_child(0).transform = Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3(0, 0.05, 0.35)); throat = tubes("neck", 5, 0.12, NECK / 5.0)
	lamp.spot_range = 34.0; lamp.spot_angle = 17.0; lamp.spot_attenuation = 0.7; lamp.light_color = Color(1.0, 0.80, 0.48); lamp.position = Vector3(0, 0.02, -0.5); lamp.shadow_enabled = true; lamp.shadow_blur = 1.5; head.add_child(lamp)
	beam = MeshInstance3D.new(); var c := CylinderMesh.new(); c.top_radius = 0.24; c.bottom_radius = 5.8; c.height = 24.0; c.radial_segments = 28; c.rings = 6; c.cap_top = false; c.cap_bottom = false; beam.mesh = c
	beam_mat = ShaderMaterial.new(); beam_mat.shader = load("res://shaders/beam.gdshader"); beam.material_override = beam_mat; beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	beam.rotation.x = PI / 2; beam.position = Vector3(0, 0.02, -12.45); head.add_child(beam); var core := beam.duplicate() as MeshInstance3D; beam.add_child(core); core.transform = Transform3D(Basis.from_scale(Vector3(0.42, 1, 0.42)))
	for q in find_children("*", "MeshInstance3D", true, false): q.layers = 2        # its own beak must not shade its lamp
	lamp.shadow_caster_mask = 0xFFFFF & ~(2 | World.TOWN); lamp.shadow_normal_bias = 1.5
	glare = Life.halo(Color.WHITE, 4.4, 0.0); glare.position = Vector3(0, 0.02, -0.95); head.add_child(glare)          # what a lamp is when it's pointed at you
	prize = Life.halo(Color(1.0, 0.62, 0.25), 1.5, 0.55); prize.position = Vector3(0, -0.42, -1.15); prize.visible = false; head.add_child(prize)
	whine = Sound.loop("lens", head, -80, 5.0)
	lens.set_instance_shader_parameter("glow", Color(1, 0.75, 0.4, 1)); far.resize(24); far.fill(24.0)
	image = World.it.dip([body.get_child(0), legs[0].thigh, legs[1].thigh, legs[2].thigh, legs[0].shin, legs[1].shin, legs[2].shin, neck[1], neck[3]]) if World.it.pool_mat else []
	yokes = many("h_yoke", 3); barrels = many("h_barrel", 6); rods = many("h_rod", 6)
	set_physics_process(true)

func many(part: String, n: int) -> MultiMeshInstance3D:
	var o := MultiMeshInstance3D.new(); var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = load("res://build/things.%s.0.res" % part); mm.instance_count = n; o.multimesh = mm; o.material_override = World.it.held; o.set_instance_shader_parameter("close", 0.06); o.top_level = true; o.layers = 2; add_child(o); return o

func zone(k: String, r: float, up: Node = self, at := Vector3.ZERO) -> StaticBody3D:
	var b := StaticBody3D.new(); b.collision_layer = 4; b.collision_mask = 0; var c := CollisionShape3D.new(); var s := SphereShape3D.new(); s.radius = r; c.shape = s; b.add_child(c); b.position = at
	b.set_meta("heron", self); b.set_meta("zone", k); up.add_child(b); return b

## What of it a bullet meets, and, where it stands still, you.
func tubes(k: String, n: int, r: float, h: float, up: Node = self) -> StaticBody3D:
	var b := StaticBody3D.new(); b.collision_layer = 4; b.collision_mask = 0; b.set_meta("heron", self); b.set_meta("zone", k); b.top_level = up == self
	for i in n: var c := CollisionShape3D.new(); var s := CapsuleShape3D.new(); s.radius = r; s.height = h; c.shape = s; b.add_child(c)
	up.add_child(b); return b
static func along(b: StaticBody3D, i: int, a: Vector3, c: Vector3) -> void:
	var y := (c - a).normalized(); var x := y.cross(Vector3.RIGHT if absf(y.x) < 0.7 else Vector3.BACK).normalized(); (b.get_child(i) as Node3D).transform = Transform3D(Basis(x, y, x.cross(y)), (a + c) * 0.5)
func firm(b: StaticBody3D, on: bool) -> void:          # it never shoves you: it turns solid once you're clear of it
	if on == (b.collision_layer > 4): return
	if on: for c: CollisionShape3D in b.get_children(): var g := c.global_transform; var s := c.shape as CapsuleShape3D; var p := Main.it.rig.global_position; var l := s.height * 0.5; for q in Geometry3D.get_closest_points_between_segments(p, Main.it.rig.head(), g * Vector3(0, -l, 0), g * Vector3(0, l, 0)).slice(1): if q.distance_to(Vector3(p.x, clampf(q.y, p.y, p.y + 1.8), p.z)) < s.radius + 0.42: return
	b.collision_layer = 4 | (Boat.RAIL if on else 0)

func start(k: String) -> void:
	var p := spot(k); global_position = p; ground_y = p.y
	for i in 3: stand(legs[i], global_transform * REST[i])
	body.global_position = p + Vector3.UP * TALL; hold = p + global_basis * Vector3(0, TALL + 1.52, -1.80); gaze = p - global_basis.z * 9.0; head.global_transform = Transform3D(point(hold, gaze), hold)
	path = route(k, beat[0]) if beat else []; enter(WALK)

func settle() -> void:
	for i in 3: stand(legs[i], global_transform * (REST[i] * [1.0, 1.25, 0.9][i]))
	gaze = look_at_only; body.global_position = global_position + Vector3.UP * TALL
	for i in 90: carry(0.05)
	set_physics_process(false)

## The lake is coming back. Whatever it was doing, it goes: all but the one that has you in its light.
func off_home(now: bool) -> void:
	if state in [DOWN, LEAVE, STRIKE] or not now and (sees or t < 4.0): return
	path = route(nearest(global_position), "Z"); enter(LEAVE)

func enter(s: int) -> void:
	var was := state; state = s; t = 0.0; if s != SEARCH: due = Vector3.INF
	match s:
		HUNT:
			lost = 0.0; if was != STRIKE: Sound.at("heron_see", head.global_position, -9, 1, 14)          # not again after every blow
		WALK: if was == SEARCH: rouse = 1.0          # nothing there: it shakes itself, and goes on
		PICK: peck = World.it.ground(global_position - global_basis.z * 3.0 + Vector3.UP * 0.5)
		STRIKE: struck = false; rush = false; veer = 0.0; Sound.at("servo", head.global_position, -2, 0.7, 10)
		BLIND: Sound.at("heron_hurt", head.global_position, -9, 1, 14)
		DOWN: Sound.at("heron_down", body.global_position, -7, 1, 16); Sound.at("groan", body.global_position, -6, 0.9, 16); empty_creel(); buckle()

## It holds up what it took in the tip of its beak, shining, where you can see it and hear it rattle, until somebody sits it down.
func steal(i: Item) -> void:
	Main.it.rig.forget(i)
	if i.hand: i.hand.item = null
	i.hand = null; i.where = "creel"; i.freeze = true; i.visible = true; i.reparent(head); i.inside(0.0); i.glow(0.18); creel.append(i); prize.visible = true; Sound.at("whoosh", i.global_position, 0, 1, 10); rattle(4.0)
	lifting = create_tween(); lifting.tween_property(i, "transform", Transform3D(Basis.IDENTITY, Vector3(0, -0.30, -1.72 + 0.3 * creel.size())), 0.45)
	await get_tree().create_timer(1.3, false).timeout; if creel: Sound.at("heron_idle", head.global_position, -12, 1.5, 12); rattle(0.0)
func rattle(db: float) -> void:
	if creel: var bell: bool = creel[-1].part == "bell"; Sound.at("handbell" if bell else creel[-1].soft, head.global_position, db - (12.0 if bell else 6.0), 1, 10)

func empty_creel() -> void:
	if lifting: lifting.kill()
	var from := body.global_position; var to := head.global_position - head.global_basis.z * 1.15; var room := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, 1)).is_empty(); rattle(6.0)
	for i in creel: i.dropped(); i.visible = true; i.reparent(get_parent()); i.global_position = (to if room else from) + Vector3(randf_range(-.2, .2), 0.0, 0); i.freeze = false
	creel.clear(); prize.visible = false
	if knees >= 3: Main.it.drop_rounds(body.global_position + global_basis.x * 0.9)

## Where each foot ends up when nothing holds it: outward, as far as there is room.
func buckle() -> void:
	landed = 0.0; next = -1; peck = World.it.ground(global_position + Vector3.UP * 0.5); var y := []; bed.y = peck.y
	for o: Vector3 in [Vector3(0, 0, -0.9), Vector3(0, 0, 0.9), Vector3(-0.5, 0, 0), Vector3(0.5, 0, 0)]: y.append(clampf(World.it.ground(global_position + global_basis * o).y, peck.y - 0.8, peck.y + 0.8)); bed.y = maxf(bed.y, y[-1] - 0.12)
	bed.x = clampf(atan2(y[0] - y[1], 1.8), -0.5, 0.5); bed.z = clampf(atan2(y[3] - y[2], 1.0), -0.5, 0.5); bed.y = maxf(minf(bed.y, (y[0] + y[1]) / 2.0 + 0.35), peck.y)
	for i in 3:
		var l: Dictionary = legs[i]; var v: Vector3 = l.at - global_position; v.y = 0; v = (v if v.length() > 0.4 else global_basis * REST[i]).normalized(); var a := global_position + Vector3.UP * 0.6; var far: float = [3.5, 4.1, 3.4][i]; var r := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, a + v * (far + 0.8), 1))
		if r: far = maxf(a.distance_to(r.position) - 0.9, 1.9)
		l.from = l.at; l.merge(footing(global_position + v * far + Vector3.UP * 0.5, l.turn, l), true); l.k = 1.0; l.high = 0.0

## A blow at p rocks it away from whoever dealt it.
func rock(p: Vector3, hard: float) -> void:
	var v := (p - Main.it.rig.head()).normalized() * hard; sway_v += v; v = v * global_basis; tilt_v += Vector2(v.z, -v.x) * 1.4

func shot(z: String, p: Vector3) -> void:
	sulk = 0.0; Fx.spark(p, (Main.it.rig.head() - p).normalized())
	if state == DOWN: Sound.at("hit_metal", p, 0, 1, 8); return
	if z == "eye" and not blind and (Main.it.rig.head() - head.global_position).normalized().dot(-head.global_basis.z) > 0.0:          # not through the back of its skull
		blind = true; lens.visible = false; dead_lens.visible = true; Sound.at("glass", p, 2, 0.8, 12); enter(BLIND); rock(p, 1.2); hold_v += (p - Main.it.rig.head()).normalized() * 6.0 + Vector3.UP * 3.0
	elif z.begins_with("knee"):
		var l: Dictionary = legs[int(z.right(1))]
		Sound.at("hit_metal", p, 3, 0.8, 10); rock(p, 0.6); knees += int(not l.hurt); l.hurt = true; l.buck = 1.0; l.leak = 0.0; Sound.at("hiss", p, -4, 1, 10, l.knee)
		if knees >= 3: enter(DOWN)
		else: Sound.at("heron_hurt", head.global_position, -11, 1.1, 12); last_seen = Main.it.rig.global_position; if state != BLIND: enter(SEARCH if blind else HUNT)
	else:
		Sound.at("hit_metal", p, 2, 1, 9); rock(p, 1.0); Fx.flakes(p, (Main.it.rig.head() - p).normalized())          # paint, and no more than that
		if not blind and state != HUNT and state != STRIKE: last_seen = Main.it.rig.global_position; enter(SEARCH)

func hear(p: Vector3, r: float) -> void:
	if state in [DOWN, LEAVE, STRIKE] or (Main.it.boat.aboard and r < 30.0): return
	var d := p.distance_to(global_position)
	if d > r: return
	heard = p
	if state == HUNT: return
	last_seen = p
	if state == PEEK and p.distance_to(pane) < 7.0 and not open_air(p + Vector3.UP * 1.3): cue = 1.6; return          # something moved in there
	if blind and d < 9.0 and open_air(p + Vector3.UP * 0.4): due = p; enter(SEARCH)          # not through a roof
	elif state != SEARCH or t > 1.5: enter(SEARCH); if r > 30: Sound.after(randf_range(0.0, 0.9), "heron_idle", head.global_position, -12, 1.2, 10)          # one after another

## How far round it would have to turn.
func off(p: Vector3) -> float: return absf(wrapf(atan2(global_position.x - p.x, global_position.z - p.z) - rotation.y, -PI, PI))

func strike(p: Vector3) -> void: due = Vector3.INF; strike_at = p; enter(STRIKE); rush = Vector2(p.x - global_position.x, p.z - global_position.z).length() > 4.8 and clear_to(p)

## Did the beak touch? You are as wide as your shoulders, and as tall as you stand.
func reached(rig: Rig) -> bool:          # through a window it goes over the head of whoever is down below the sill
	var a := head.global_transform * Vector3(0, -0.30, -0.4); var b := head.global_transform * BEAK; var q := Geometry3D.get_closest_points_between_segments(a, b, rig.global_position + Vector3.UP * 0.2, rig.head() + Vector3.UP * (-0.2 if state == PEEK else 0.1)); return q[0].distance_to(q[1]) < 0.55

func look_for(d: float) -> void:
	sees = false; sulk -= d
	if blind or state in [DOWN, LEAVE] or sulk > 0.0 and not open_air() or Main.it.rig.busy or Main.it.boat.aboard:       # they leave the boat alone
		alarm = move_toward(alarm, 0, d); if state == HUNT and Main.it.boat.aboard: enter(SEARCH)
		return
	var rig := Main.it.rig; var eye := lamp.global_position; var f := -lamp.global_basis.z
	for p in [rig.head(), rig.global_position + Vector3.UP * minf(0.9, (rig.head().y - rig.global_position.y) * 0.55)]:          # crouch, and all of you is behind the wall
		var v: Vector3 = p - eye; var l := v.length()
		if l > 30.0 - 10.0 * World.it.haze or f.angle_to(v) > deg_to_rad(16.0): continue
		var q := PhysicsRayQueryParameters3D.create(eye, p, 1); if get_world_3d().direct_space_state.intersect_ray(q).is_empty(): sees = true; last_seen = rig.global_position; alarm += d * lerpf(1.7, 0.55, l / 30.0) * (1.3 if state in [HUNT, SEARCH] else 1.0); break
	if not sees: alarm -= d * 0.45
	alarm = clampf(alarm, 0.0, 1.0)

func _physics_process(d: float) -> void:
	t += d; sway += d; voice -= d; look_for(d)
	var rig := Main.it.rig; var want := 0.0; var to := goal; var under := false
	var flat := func(a: Vector3, b: Vector3) -> float: return Vector2(a.x - b.x, a.z - b.z).length()
	match state:
		WALK, LEAVE:
			if path.is_empty() and state == WALK: path = route(nearest(global_position), beat[randi() % beat.size()]); if path.size() < 2: enter(LOOK)
			if path.size():
				var n := spot(path[0]); to = n; want = 1.35 if state == WALK or blind else 2.2
				if flat.call(global_position, n) < roomy(n): path.pop_front(); if state == WALK and randf() < 0.45: enter(PICK if randf() < 0.4 else LOOK)
			look_yaw = curious() + sin(glance(sway * 0.55 + phase)) * 0.75
			gaze_to(global_position + Basis(Vector3.UP, look_yaw) * -global_basis.z * (9.0 + 3.0 * sin(sway * 0.23)), 2.0)
			if alarm > 0.35 and state == WALK: enter(SEARCH)
			if voice < 0: voice = randf_range(14, 34); Sound.at("heron_idle", head.global_position, -16, 1, 10)
		LOOK:
			look_yaw = curious() + sin(glance(maxf(t - 0.6, 0.0))) * 1.35; gaze_to(global_position + Basis(Vector3.UP, look_yaw) * -global_basis.z * 10.0, 3.0)
			if alarm > 0.35: enter(SEARCH)
			elif t > 6.0: enter(WALK)
		PICK:
			gaze_to(peck, 2.0)
			if alarm > 0.35: enter(SEARCH)
			elif t > 4.5: enter(WALK); Sound.at("tin", head.global_position, -6)
		SEARCH:
			if blind and due.is_finite(): gaze_to(due, 5.0); if off(due) < 0.6: strike(due); return
			if not blind: gaze_to(last_seen + Vector3(sin(t * 1.3) * 2.2 * minf(t * 0.3, 1.0), 0.8, cos(t * 0.9) * 1.6 * minf(t * 0.3, 1.0)), 4.0)
			if flat.call(global_position, last_seen) > 8.0: to = last_seen; want = 1.8
			if alarm >= 1.0: enter(HUNT)
			elif not blind and not sees and t > 2.0 and tick % 20 == 0 and peep(): enter(PEEK)
			elif t > 9.0: path = []; tried.clear(); enter(BLIND if blind else WALK)
		HUNT:
			gaze_to(last_seen + Vector3.UP * 1.1, 6.0); lost = 0.0 if sees else lost + d
			var q: float = flat.call(global_position, last_seen)
			if q > 3.6: to = last_seen; want = 3.1
			under = q < 1.4 and t > 1.2 and lost < 2.0 and clear_to(global_position + global_basis.z * 3.0)          # too close to peck at: it backs off you
			if q < 4.6 and lost < 1.0 and t > 1.2 and not under and off(rig.global_position) < 0.6 and open_air(): strike(rig.global_position)
			if sees: tried.clear()
			if (lost > 1.6 or sees and not open_air()) and t > 1.2 and tick % 20 == 0 and peep(): enter(PEEK)
			elif lost > 5.0: enter(SEARCH)
		PEEK:
			var post := pane + faces * 4.15; fuss += d; cue -= d; var near: bool = flat.call(global_position, post) < 0.5
			if not near and bow < 0.1: to = post; want = 1.7; stare = 0.0; gaze_to(pane, 4.0)
			else:
				if off(pane) > 0.12: face(pane, d, 1.6)
				if off(pane) < 0.3 and (near or bow > 0.95): stare += d
				var a := sin(glance(maxf(stare - 1.6, 0.0) * 0.8)) * 0.52; var in_ := Basis(Vector3.UP, a) * -faces + Vector3.DOWN * (0.16 + 0.10 * sin(stare * 0.7))
				if sees or alarm > 0.3 or cue > 0.0: in_ = pane.direction_to(last_seen + Vector3.UP * (1.7 if jab > 0.0 else 1.1)); stare = minf(stare, 4.5)
				eye_to = eye_to.slerp(in_.normalized(), 1.0 - exp(-3.0 * d)) if eye_to != Vector3.ZERO else -faces; gaze = pane + eye_to * 5.0
				if jab > 0.0:
					jab += d
					if jab > 0.62 and jab - d <= 0.62: Sound.at("clank", pane, 0, 0.9, 9); Fx.puff(pane, faces)
					if jab > 0.55 and jab < 1.0 and not struck and reached(rig): struck = true; Main.it.hurt(self)
					if jab > 2.4: jab = 0.0; fuss += 7.0
				elif alarm >= 1.0 and sees and bow > 0.95 and flat.call(last_seen, pane) < 3.4: jab = 0.001; struck = false; Sound.at("heron_see", head.global_position, -7, 1, 14); Sound.at("servo", head.global_position, -2, 0.7, 10)
			if (stare > 8.5 or fuss > 26.0 or (fuss > 12.0 and stare == 0.0)) and jab == 0.0: alarm = 0.0; if not peep(): path = []; tried.clear(); enter(WALK); sulk = 25.0
			if Main.it.rig.busy: path = []; tried.clear(); enter(WALK)
			elif sees and alarm > 0.5 and open_air(): enter(HUNT)          # you came out
		STRIKE:
			if t < 0.55 and not blind and sees: strike_at = rig.global_position
			gaze_to(strike_at, 9.0); face(strike_at, d, 2.0)
			if t > 0.92 and not struck:
				var tip: Vector3 = head.global_transform * BEAK; if flat.call(tip, strike_at) > 0.6: strike_at = World.it.ground(tip)          # as far as its neck goes
				struck = true; Sound.at("clank", strike_at, 2, 0.8, 9); Sound.at("thud", strike_at, -2, 0.9, 9); Fx.puff(strike_at, Vector3.UP); if World.it.water > strike_at.y - 0.1: Fx.splash(strike_at, 2.0)
				if not Main.it.boat.aboard and reached(rig): Main.it.hurt(self)
			if t > 2.3: enter(SEARCH if blind or lost > 1 else HUNT); lost = 0.0
		BLIND:
			if path.is_empty(): path = route(nearest(global_position), beat[randi() % beat.size()])
			if path.size(): to = spot(path[0]); want = 0.8; if flat.call(global_position, to) < roomy(to): path.pop_front()
			gaze_to(global_position + Vector3(sin(sway * 2.1), 0.2 * sin(sway * 3.3), cos(sway * 1.3)) * 6.0 + Vector3.UP * 3.0, 3.0)
	if state != STRIKE and not (state == PEEK and want == 0.0): veer = 0.0
	bow = move_toward(bow, 1.0 if state == PEEK and stare > 0.3 else 0.0, d / 1.5); if state != PEEK: jab = 0.0
	var turn_to := due if blind else last_seen
	if state in [SEARCH, HUNT] and want == 0.0 and turn_to.is_finite() and off(turn_to) > (0.4 if state == HUNT or blind else 0.9): face(turn_to, d, 1.6)          # it can't look behind it, nor strike there
	want *= 0.72 if knees else 1.0; aim = Vector3.ZERO                    # it is heavy: it leans into a walk, and out of one
	if state != DOWN and want > 0.0:
		var steer := way(to); face(steer, d, 1.6); var f := -global_basis.z; var v := steer - global_position; v.y = 0; v = v.normalized()
		aim = (f * 0.4 + v * 0.6) * want * clampf(f.dot(v) + 0.3, 0.05, 1.0)
	if under: aim = global_basis.z * 1.5
	aim = room_for(aim)
	if rush and state == STRIKE and t < 0.70 and flat.call(global_position, strike_at) > 4.4: aim = Vector3(strike_at.x - global_position.x, 0, strike_at.z - global_position.z).normalized() * 6.0
	going = going.move_toward(aim, d * (18.0 if rush and state == STRIKE else 6.0 if state == DOWN else 1.5 + 0.9 * going.length())); speed = going.length(); global_position += going * d
	spin = move_toward(spin, veer, d * (3.0 if state in [HUNT, STRIKE] else 1.6)); rotation.y += spin * d
	stride(d); carry(d)

## Two of them never stand in one place: the one that is farther from where it wants to be waits, and leans away; and one that only does its round makes room for one that is after something.
func roomy(n: Vector3) -> float: return 3.3 if Main.it.herons.any(func(h: Heron) -> bool: return h.state == DOWN and h.global_position.distance_to(n) < 3.0) else 1.1          # there's one lying on it: near enough

func room_for(v: Vector3) -> Vector3:
	var was := v
	for h in Main.it.herons:
		if h == self: continue
		var o: Vector3 = global_position - h.global_position; o.y = 0; var l := o.length(); var wide := 3.5 if h.state == DOWN else 4.0 if state in [HUNT, SEARCH, PEEK] and h.state in [WALK, LOOK, PICK] else 7.5 if state in [HUNT, SEARCH, LOOK, PEEK] or h.state in [HUNT, SEARCH, PEEK] else 5.0; if l > wide or l < 0.1: continue
		o /= l; var mine := global_position.distance_to(last_seen if state in [HUNT, SEARCH] else h.global_position); var its: float = h.global_position.distance_to(h.last_seen if h.state in [HUNT, SEARCH] else global_position)
		var in_ := -v.dot(o); if in_ > 0.0: v += o.cross(Vector3.UP) * in_ * 0.7 * smoothstep(wide, wide - 1.0, l) + o * in_ * (1.0 if mine > its or h.state in [DOWN, STRIKE, PEEK] or mine == its and get_instance_id() > h.get_instance_id() else 0.6) * smoothstep(wide, wide - 1.0, l)
		if state != STRIKE and bow < 0.1: v += o * 0.9 * smoothstep(wide - 0.5, wide - 1.5, l)
	return v if v == was or clear_to(global_position + v.normalized() * 2.5) else was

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

## You went indoors. The nearest window onto the floor you are on, if it can stand before it, and hasn't yet.
func peep() -> bool:
	if open_air(last_seen + Vector3.UP * 1.3): return false
	var all: Array = World.it.marks.panes; var best := -1; var least := 7.5; var space := get_world_3d().direct_space_state
	for i in all.size():
		var q: Array = all[i]; var p := Vector3(q[0], q[1], q[2]); var n := Vector3(q[3], q[4], q[5]) - p; var v := last_seen - p; var l := Vector2(v.x, v.z).length()
		if l > least or i in tried or tried.size() >= 2 or absf(v.y + 1.6) > 0.9 or v.dot(n) > -0.2: continue
		var post := p + n * 4.15; var up := p.y - World.it.ground(post + Vector3.UP * 1.0).y; if up < 0.8 or up > 6.0 or absf(p.y - up - ground_y) > 1.2 or global_position.distance_to(post) > 16.0 or not clear_to(post): continue
		if space.intersect_ray(PhysicsRayQueryParameters3D.create(p + n * 0.6, Vector3(post.x, p.y, post.z) + n * 0.8, 1)): continue
		best = i; least = l; pane = p; faces = n.normalized()
	if best < 0: return false
	tried.append(best); fuss = 0.0; stare = 0.0; eye_to = Vector3.ZERO; jab = 0.0; var w: float = all[best][6]; var side := faces.cross(Vector3.UP); pane += side * w * 0.25 * (1.0 if (last_seen - pane).dot(side) < 0.0 else -1.0) + Vector3.UP * 0.04; return true          # between the bars

func open_air(p := Main.it.rig.head()) -> bool:
	for r in World.it.indoors: if r.has_point(p): return false          # a hole in the roof doesn't make it a street
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(p, p + Vector3.UP * 9.0, 1)).is_empty()

func face(p: Vector3, d: float, rate: float) -> void:
	var v := p - global_position; if Vector2(v.x, v.z).length() < 0.2: return
	rate *= 0.7 if state != HUNT else 1.0; veer = clampf(wrapf(atan2(-v.x, -v.z) - rotation.y, -PI, PI) * 3.0, -rate, rate)

func gaze_to(p: Vector3, rate: float) -> void: gaze = p; haste = rate

## A sweep taken in glances: it looks, and then it looks somewhere else, as a bird does.
static func glance(x: float) -> float: var u := x * 2.0; return (floorf(u) + smoothstep(0.0, 0.55, u - floorf(u))) * 0.5

static func sprung(v: Vector3, off: Vector3, w: float, z: float, d: float) -> Vector3: return v + (off * w - v * 2.0 * z) * w * d

## How a foot would stand there: how far each toe bends to meet the ground, and how badly it fits.
func footing(p: Vector3, turn: Basis, me: Variant = null) -> Dictionary:
	var at := World.it.ground(p); var r := [0.0, 0.0, 0.0]; var up := 0.0; var miss := 0.15 * absf(at.y - ground_y) + 6.0 * maxf(absf(at.y - ground_y) - 1.3, 0.0); var q := []; var a := global_position + Vector3.UP * 3.2
	for j in 3: q.append(at + turn * Basis(Vector3.UP, TURN[j]) * Vector3(0, 0, -PAD - 0.07)); q[j] = World.it.ground(q[j] - Vector3.UP * 0.6); r[j] = q[j].y - at.y; up = maxf(up, r[j] - 0.26)
	for j in 3: r[j] -= up; miss += absf(r[j]) + 2.0 * maxf(-0.42 - r[j], 0.0); r[j] = asin(clampf(r[j], -0.42, 0.26) / PAD)
	if get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, at + Vector3.UP * (up + 0.5), 1)): miss += 3.0          # the other side of a wall
	for l in legs: if l != me and l.k >= 1.0: miss += 3.0 * maxf(1.2 - Vector2(l.at.x - at.x, l.at.z - at.z).length(), 0.0)          # not on its own feet
	var n: Vector3 = (q[1] - q[0]).cross(q[2] - q[0]).normalized(); return {to = at + Vector3.UP * up, fit = r, miss = miss + up * 2.0, up = n if n.y > 0.7 else Vector3.UP}

func stand(l: Dictionary, p: Vector3) -> void:
	p.y = ground_y + 0.5; l.merge(footing(p, global_basis, l), true)
	for o: Vector3 in BY: if l.miss > 0.35: var f := footing(p + global_basis * o, global_basis, l); if f.miss < l.miss: l.merge(f, true)
	l.at = l.to; l.from = l.to; l.base = l.to.y; l.turn = global_basis; l.bend = l.fit.duplicate(); l.k = 1.0; l.load = 1.0

func stride(d: float) -> void:
	step += d
	if state == DOWN:                                      # the knees go outward and the feet with them
		for l in legs: l.at = l.from.lerp(l.to, smoothstep(0.1, 1.15, t)); l.base = l.at.y; for j in 3: l.bend[j] = lerpf(l.bend[j], l.fit[j], 1.0 - exp(-6.0 * d))
		return
	var air := 0; var clear := true; var sore := false; var brace := state == STRIKE and t > 0.72 and t < 1.5 and speed < 1.5
	for l in legs: air += int(l.k < 1.0); clear = clear and l.k > 0.8; sore = sore or l.hurt
	var fast := clampf(absf(spin) * 2.2, speed, 3.1); var swing := 0.63 - 0.075 * fast if speed < 3.5 else 0.30; var shift := maxf(0.24 - 0.07 * fast, 0.02); var rest := swing + 0.5 * (2.0 * swing + 3.0 * shift)          # half of a foot's time on the ground is ahead of the body
	var v := going.lerp(aim, 0.5) * rest; var lead := Basis(Vector3.UP, clampf(spin * rest, -0.9, 0.9)) * global_basis
	if next < 0 and not brace and (air == 0 or fast > 2.4 and clear):
		var far := 0.40 + speed * 0.1
		for i in 3: var g: Vector3 = global_position + v + lead * REST[i] - legs[i].at; var q := Vector2(g.x, g.z).length(); if legs[i].k >= 1.0 and q > far: far = q; next = i
	if not brace and air < 2:                          # one stretched straight can't wait its turn
		var most := 0.5
		for i in 3: var g: Vector3 = global_transform * REST[i] - legs[i].at; var q := Vector2(g.x, g.z).length(); if legs[i].k >= 1.0 and q > most and (legs[i].at as Vector3).distance_to(body.global_transform * HIPS[i]) > L1 + L2 - 0.2: most = q; next = i
		if most > 0.5: legs[next].load = 0.0
	if next >= 0 and (brace or legs[next].load < 0.15):
		var l: Dictionary = legs[next]; next = -1
		if not brace:
			l.spot = global_position + v + lead * REST[legs.find(l)]; l.spot.y = ground_y + 1.8; l.now = lead.orthonormalized(); l.was = l.turn; l.from = l.at; l.old = l.bend.duplicate(); l.merge(footing(l.spot, l.now, l), true); l.k = 0.0; l.tries = 0; l.top = -99.0; l.tall = 0.75; step = 0.0; pace = swing + shift
			if randf() < 0.5: Sound.at("servo", l.at + Vector3.UP * 3, -10, 0.75, 6)
	var y := 0.0
	for i in 3:
		var l: Dictionary = legs[i]; l.load = move_toward(l.load, 0.0 if i == next or l.k < 1.0 else 1.0, d / (shift if i == next else 0.22)); l.buck = move_toward(l.buck, 0.0, d * 0.9)
		if l.k < 1.0:
			if l.tries < BY.size() and l.miss > 0.35:                          # a kerb, a step, a wall: feel beside it for somewhere flatter
				var o: Vector3 = BY[l.tries]; l.tries += 1; var f := footing(l.spot + l.now * o, l.now, l); if f.miss + 0.35 * o.length() < l.miss: l.merge(f, true)
			if l.k < 0.09: var m: Vector3 = l.from.lerp(l.to, 0.2 + l.k * 7.0); l.top = maxf(l.top, World.it.ground(Vector3(m.x, ground_y + 0.6, m.z)).y)          # and what lies between: a bench, a wall, the side of a stair
			l.k = minf(l.k + d / (swing * (1.35 if l.hurt else 0.8 if sore else 1.0)), 1.0); var k: float = l.k; var e := smoothstep(0.08, 0.95, k); var by: Vector3 = l.to - l.from
			l.base = lerpf(l.from.y, l.to.y, smoothstep(0.04, 0.5, k) if by.y > 0.0 else smoothstep(0.5, 0.98, k)); l.tall = move_toward(l.tall, maxf(0.75 + absf(by.y) * 0.25, l.top + 0.95 - (l.from.y + l.to.y) / 2.0 if l.top > maxf(l.from.y, l.to.y) + 0.15 else 0.0), d * 5.0); l.high = l.tall * clampf(0.35 + 0.4 * Vector2(by.x, by.z).length(), 0.4, 1.0) * (0.45 if l.hurt else 1.0) * sin(PI * pow(k, 0.85)); l.high = minf(l.high, maxf(body.global_position.y - 2.9 - l.base, 0.3))          # no higher than the leg folds
			l.at = Vector3(l.from.x + by.x * e, l.base + l.high, l.from.z + by.z * e); l.turn = (l.was as Basis).slerp(l.now, e)        # a foot turns in the air, never on the ground
			for j in 3: l.bend[j] = lerpf(lerpf(l.old[j], -asin(clampf(l.high / 0.9, 0.0, 0.8)), smoothstep(0.0, 0.25, k)), l.fit[j] + 0.22, smoothstep(0.55, 0.9, k))          # the toes peel off, hang, and open again to land
			if l.k >= 1.0:
				l.at = l.to; l.high = 0.0; sway_v.y -= 0.32 + 0.08 * speed; tilt_v += Vector2(HIPS[i].z * 0.35, -HIPS[i].x * 0.5)
				var wet: bool = World.it.water > l.at.y - 0.05; Sound.at("clank", l.at, -3, 0.62, 9)
				rattle(-6.0); var near: float = l.at.distance_to(Main.it.rig.global_position)
				if near < 8.0: Sound.at("thud", l.at, lerpf(-3.0, -14.0, near / 8.0), 0.8, 6); for h in Main.it.rig.hands: h.buzz(0.35 * (1.0 - near / 8.0), 0.05)          # in the ground, and in you
				if wet: Sound.at("splash", l.at + Vector3.UP * 0.2, -4, 0.8, 7); Fx.splash(Vector3(l.at.x, World.it.water, l.at.z), 1.6)
				else: Fx.puff(l.at, Vector3.UP * 0.4)
		else: for j in 3: l.bend[j] = lerpf(l.bend[j], l.fit[j], 1.0 - exp(-28.0 * d))
		y += (l.to.y if l.k < 1.0 else l.at.y) / 3.0
	climb = lerpf(climb, (y - ground_y) * 2.8, 1.0 - exp(-7.0 * d)); ground_y += climb * d; global_position.y = ground_y

## Where the head has to be for the tip of the beak to be on p, and which way it looks from h.
func over(p: Vector3) -> Vector3: var v := p - global_position; v.y = 0; return p - v.normalized() * 0.70 + Vector3.UP * 1.22
func point(h: Vector3, p: Vector3) -> Basis: var v := (p - h).normalized(); return Basis.looking_at(v, Vector3.UP if absf(v.y) < 0.98 else -global_basis.z) * Basis(Vector3.RIGHT, 0.208)

func collar() -> Vector3: return body.global_transform * Vector3(0, 0.12, -0.98)
func tethered(p: Vector3) -> Vector3: var n := collar(); return n + (p - n).normalized() * clampf(p.distance_to(n), 1.35, NECK)

## The body over its feet: its weight goes onto the legs that stay before one lifts, and it leans into whatever it is about to do.
func ride(d: float) -> void:
	var me := global_basis; var on := Vector3.ZERO; var sum := 0.01
	for l in legs: on += (l.at - global_position) * l.load; sum += l.load
	on = (on / sum) * me; var push := (aim - going).limit_length(1.8) * me; var k := clampf(step / pace, 0.0, 1.0); var still := 1.0 - minf(speed, 1.0)
	var off := Vector3(on.x * 0.5 + 0.10 * still * sin(sway * 0.45), 0.02 * sin(sway * 1.7) + 0.07 * sin(PI * k), on.z * 0.42 + push.z * 0.16); var lean := Vector2(push.z * 0.07 + clampf(climb * 0.10, -0.12, 0.12), -on.x * 0.14 + spin * speed * 0.05); var w := 7.0; var z := 0.75
	var rise := 0.0; var out := 0.0; var bob := 0.22 * (smoothstep(0.0, 0.35, k) - k) * minf(speed, 1.6)                    # the head goes on ahead, waits for the body, and goes on again
	match state:
		LOOK: rise = 0.15
		SEARCH: rise = 0.32; off.y += 0.10
		HUNT: var s := smoothstep(0.35, 0.9, t); rise = lerpf(0.45, -0.45, s); out = 0.45 * s; off.y += lerpf(0.12, -0.35, s); lean.x -= 0.08 * s                                         # up on its toes to be sure of you, then low
		BLIND: rise = -0.25; out = 0.2; off.y -= 0.12
		PEEK: off += Vector3(0, clampf(pane.y - ground_y + 0.80 - TALL, -1.8, 0.4), 0) * smoothstep(0.0, 1.0, bow) + Vector3(0, 0, 0.35 * smoothstep(0.0, 0.4, jab) - 1.35 * smoothstep(0.45, 0.62, jab) * (1.0 - smoothstep(1.1, 1.9, jab)) - 0.35 * smoothstep(1.1, 1.9, jab)); w = 14.0 if jab > 0.0 and jab < 1.2 else 5.0; z = 0.9
		PICK: var q := smoothstep(0.15, 1.3, t) - smoothstep(3.3, 4.4, t); off += Vector3(0, -1.75, -0.45) * q; lean.x -= 0.42 * q
		STRIKE:
			var v := (strike_at - global_position) * me; var far := Vector2(v.x, v.z).length(); v.y = 0; v = v.normalized(); var a := smoothstep(0.0, 0.45, t); var b := smoothstep(0.44, 0.84, t); var c := 1.0 - smoothstep(1.3, 2.1, t)
			off += (v * lerpf(-0.45 * a, clampf(far - 2.9, -0.7, 2.0), b) + Vector3.UP * lerpf(-0.65 * a, clampf(strike_at.y - ground_y, -0.6, 0.8) - 1.5, b)) * c; lean.x += lerpf(0.20 * a, -0.42, b) * c; w = 14.0 if t < 1.3 else 5.0; z = 0.9
	for i in 3:
		var l: Dictionary = legs[i]; if not l.hurt: continue
		var x: float = 1.0 - l.buck; var f := smoothstep(0.0, 0.18, x) * (1.0 - smoothstep(0.3, 1.0, x)) + 0.9 * maxf(l.load / sum - 0.34, 0.0)          # the knee gives, and it favours it after
		off += Vector3(HIPS[i].x, -0.55, HIPS[i].z * 0.6) * f; lean += Vector2(HIPS[i].z * 0.5, -HIPS[i].x * 0.7) * f
	var seat := global_position + Vector3.UP * TALL + me * off
	for i in 3: if i != next: var l: Dictionary = legs[i]; var hip: Vector3 = seat + me * HIPS[i]; seat.y = minf(seat.y, l.to.y + 0.55 + sqrt(maxf(24.0 - Vector2(hip.x - l.to.x, hip.z - l.to.z).length_squared(), 1.0)))          # it stoops to reach a lower step
	seat.y = maxf(seat.y, global_position.y + minf(TALL - 1.0, TALL + off.y)); sway_v += (sprung(sway_v, seat - body.global_position, w, z, d) - sway_v).limit_length((60.0 if state == STRIKE else 14.0) * d); body.global_position += (sway_v + going + Vector3.UP * climb) * d
	var tv := sprung(Vector3(tilt_v.x, tilt_v.y, 0), Vector3(lean.x - tilt.x, lean.y - tilt.y, 0), w * 0.85, 0.6, d); tilt_v = Vector2(tv.x, tv.y); tilt += tilt_v * d
	body.basis = Basis.from_euler(Vector3(tilt.x, 0, tilt.y + 0.075 * sin(PI * rouse) * sin(rouse * 24.0)))
	for n in 2: for i in 3: if legs[i].k >= 1.0: var v: Vector3 = legs[i].at + Vector3.UP * 0.17 - body.global_transform * HIPS[i]; body.global_position += v.normalized() * maxf(v.length() - L1 - L2 + 0.04, 0.0)          # a leg is as long as it is
	# the head is steadier than what carries it
	var g := (gaze - head.global_position) * me; var yaw := clampf(atan2(-g.x, -g.z), -1.9, 1.9); var pitch := clampf(atan2(g.y, Vector2(g.x, g.z).length()), -1.3, 0.8); var low := body.global_position.y - ground_y - TALL
	var h := global_position + me * (Vector3(off.x * 0.4, TALL + low * (1.0 if state in [PICK, STRIKE] else 0.6), off.z * 0.4) + Basis(Vector3.UP, yaw * 0.35) * Vector3(0, 1.52 + rise, -1.80 - out - bob)); var hw := 8.0; var turn := me * Basis.from_euler(Vector3(pitch, yaw, (0.28 * sin(glance(t * 0.5 + 0.5) * 3.0) if state in [SEARCH, BLIND] else 0.0) + 0.5 * sin(PI * rouse) * sin(rouse * 24.0 + 0.8)))
	var tip := 0.0
	if state == PICK:
		h = h.lerp(over(peck) + Vector3.UP * 0.22, smoothstep(0.2, 1.4, t) - smoothstep(3.3, 4.4, t)); if t > 0.7 and t < 3.4: turn = point(head.global_position, peck)
		for q: float in [1.6, 2.0, 2.9]: tip = maxf(tip, clampf((t - q) / 0.07, 0.0, 1.0) * exp(-6.0 * maxf(t - q - 0.07, 0.0)))
	elif state == STRIKE:
		var v := strike_at - global_position; v.y = 0; h = h.lerp(body.global_position + v.normalized() * 0.62 + Vector3.UP * 1.62, 1.0 - smoothstep(1.4, 2.1, t)); if t > 1.32: hw = 4.5
	if bow > 0.0:
		var by := (0.30 * smoothstep(0.0, 0.4, jab) - 1.62 * smoothstep(0.47, 0.62, jab)) * (1.0 - smoothstep(1.1, 1.9, jab)); h = h.lerp(pane - (eye_to if eye_to != Vector3.ZERO else -faces) * (1.80 + by), smoothstep(0.0, 1.0, bow)); if jab > 0.45 and jab < 1.1: hw = 22.0
	if tick % 2 == 0:                                      # it knows where its head is
		var to := h + (-turn.z) * 1.5; var space := get_world_3d().direct_space_state; var a := space.intersect_ray(PhysicsRayQueryParameters3D.create(body.global_position + Vector3.UP * 0.7, h, 1)); var b := space.intersect_ray(PhysicsRayQueryParameters3D.create(h, to, 1)) if a.is_empty() and state not in [PICK, STRIKE] and bow < 0.05 else {}
		shy = shy.lerp(a.position + a.normal * 0.35 - h if a else (b.position as Vector3) - to if b else Vector3.ZERO, 1.0 - exp(-14.0 * d))
	hold_v = sprung(hold_v, h + shy - hold, hw, 0.85, d); hold = tethered(hold + (hold_v + going + Vector3.UP * climb) * d)
	if state == STRIKE and t > 0.74 and t < 1.32:                                            # it falls on what it is after, quicker all the way, and stops dead
		if cock == Transform3D.IDENTITY: cock = head.global_transform
		var u := pow(clampf((t - 0.74) / 0.175, 0.0, 1.0), 2.2); hold = tethered(cock.origin.lerp(over(strike_at), u)); hold_v = Vector3.ZERO; whip = 0.0; var b := point(hold, strike_at)
		head.global_basis = Basis(cock.basis.get_rotation_quaternion().slerp(b.get_rotation_quaternion(), minf(u * 1.6, 1.0))); tip = -0.6 * sin(PI * clampf((t - 0.93) / 0.16, 0.0, 1.0))
	else:
		cock = Transform3D.IDENTITY; look_along(turn, d)
	head.global_position = tethered(hold + head.global_basis * BEAK.normalized() * 0.24 * tip)

## A knee that has been hit lets its steam go: hard at first, then in wisps for the rest of the evening. You can count them.
func weep(l: Dictionary, kn: Vector3, out: Vector3, d: float) -> void:
	if not l.has("jet"): l.jet = Fx.jet(l.knee)
	l.leak += d; var k := exp(-l.leak / 6.0); var j: CPUParticles3D = l.jet; j.global_position = kn + out * 0.2; j.direction = out + Vector3.UP * 0.2; j.emitting = kn.y > World.it.water
	j.initial_velocity_min = lerpf(0.4, 4.0, k); j.initial_velocity_max = lerpf(0.7, 5.5, k); j.color = Fx.it.light_here().lerp(Color.WHITE, 0.35) * Color(1, 1, 1, lerpf(0.16, 0.50, k))

func look_along(b: Basis, d: float) -> void:
	var q := head.global_basis.get_rotation_quaternion(); var to := b.get_rotation_quaternion(); var a := q.angle_to(to); var top := 0.9 + haste * 0.6
	whip = minf(whip + top * 6.0 * d, minf(a * 7.0, top)); if a > 1e-4: head.global_basis = Basis(q.slerp(to, minf(whip * d / a, 1.0)))

## Three knees gone: the body drops as anything heavy does, and the head comes down after it.
func fall(d: float) -> void:
	var side := 1.0 if legs[0].buck > legs[1].buck else -1.0; var give := smoothstep(0.05, 0.4, t); var p := body.global_position; var low := bed.y + 0.60
	if give < 1.0: tilt_v += Vector2(-0.6, 1.4 * side) * d
	sway_v.y -= 9.8 * give * d; var drag := exp(-(1.0 if landed == 0.0 else 7.0) * d); sway_v.x *= drag; sway_v.z *= drag; p += (sway_v + going) * d
	if p.y < low:
		p.y = low
		if landed == 0.0:
			landed = 1e-4; tilt_v += Vector2(-1.4, -2.2 * side); hold_v += -global_basis.z * 1.3 + global_basis.x * 0.8 * side; Sound.at("crash", global_position, -2, 0.7, 16); Sound.at("thud", global_position, 0, 0.6, 16)
			for q in 5: Fx.puff(peck + Vector3(cos(q * 1.26), 0.1, sin(q * 1.26)) * 0.9, Vector3.UP * 0.5)
			if World.it.water > peck.y: Fx.splash(Vector3(p.x, World.it.water, p.z), 3.0)
		sway_v.y = -0.2 * sway_v.y if sway_v.y < -1.0 else 0.0
	if landed > 0.0: landed += d
	body.global_position = p; var tv := sprung(Vector3(tilt_v.x, tilt_v.y, 0), Vector3(bed.x - 0.07 - tilt.x, bed.z + 0.17 * side - tilt.y, 0) * smoothstep(0.0, 0.7, t), 6.5, 0.32, d); tilt_v = Vector2(tv.x, tv.y); tilt += tilt_v * d; body.basis = Basis.from_euler(Vector3(tilt.x, 0, tilt.y))
	var was := hold; var bottom := World.it.ground(Vector3(hold.x, peck.y - 0.5, hold.z)).y + 0.33
	if landed == 0.0: hold_v = sprung(hold_v, body.global_transform * Vector3(0, 1.75, -1.35) - hold, 5.0, 0.7, d)
	else: hold_v.y -= 9.8 * d
	hold = tethered(hold + hold_v * d)
	if hold.y < bottom: hold.y = bottom; hold_v = Vector3(hold_v.x * 0.7, -0.22 * hold_v.y if hold_v.y < -1.0 else 0.0, hold_v.z * 0.7)
	elif landed > 0.0: hold_v = (hold - was) / d
	head.global_position = hold; haste = 5.0; look_along(global_basis * (Basis.from_euler(Vector3(-0.035, -0.45 * side, 0.42 * side)) if landed > 0.0 else Basis.from_euler(Vector3(0.35, 0.0, 0.2 * side))), d)

func carry(d: float) -> void:
	tick += 1; rouse = move_toward(rouse, 0.0, d * 0.8)
	if state == DOWN: fall(d)
	else: ride(d)
	var gape := 0.09 if creel else 0.05 + (0.30 * smoothstep(0.1, 0.5, t) if state == STRIKE and t < 0.9 else 0.0) + (0.22 * absf(sin(t * 7.0)) if state == PICK and t > 1.4 and t < 3.4 else 0.0) + 0.10 * alarm
	blink -= d
	if blink < 0.0: blink = randf_range(2.5, 7.0)
	var open := 0.42 + 0.05 * sin(sway * 0.8) + 0.55 * alarm                  # half asleep until it thinks it has seen you
	if state in [HUNT, STRIKE]: open = 1.05
	elif state in [SEARCH, PEEK]: open = 0.75
	elif state == PICK: open = 0.30
	elif state == BLIND: open = 0.15
	elif state == DOWN: open = -0.55
	if blink < 0.16 and state not in [HUNT, STRIKE, DOWN]: open = -0.6
	lift = lerpf(lift, open, 1.0 - exp(-(26.0 if blink < 0.3 or state == HUNT else 7.0) * d)); lid.rotation.x = lift
	jaw_a.rotation.x = gape; jaw_b.rotation.x = -gape
	crane()
	if tick % 9 == 0: World.it.dipped(image, Vector3(global_position.x, ground_y, global_position.z), Main.it.rig.head())
	for i in 3:
		var l: Dictionary = legs[i]; var hip: Vector3 = body.global_transform * HIPS[i]; var ank: Vector3 = l.at + Vector3.UP * 0.17
		var a := ank - hip; var dist := clampf(a.length(), absf(L2 - L1) + 0.05, L1 + L2 - 0.02); var dir := a.normalized(); ank = hip + dir * dist
		var out: Vector3 = (global_basis * REST[i]).normalized() + Vector3.UP * 0.85; out = (out - dir * out.dot(dir)).normalized(); var pin := dir.cross(out)
		if state == DOWN: var f: float = [0.95, -0.80, 0.75][i] * smoothstep(0.1, 1.2, t) * l.fold; out = out * cos(f) + pin * sin(f); pin = dir.cross(out)
		var x := (L1 * L1 - L2 * L2 + dist * dist) / (2.0 * dist); var kn := hip + dir * x + out * sqrt(maxf(L1 * L1 - x * x, 0.0))
		if state == DOWN and l.fold > 0.0 and t < 6.0 and kn.y < World.it.ground(kn).y + 0.24: l.fold = maxf(l.fold - d * 2.5, 0.0)          # as flat as the ground lets it
		limb(l.thigh, hip, kn, L1, -1.0, pin); limb(l.shin, kn, ank, L2, -1.0, pin); l.foot.global_transform = Transform3D(l.turn, ank); l.knee.global_position = kn; if l.hurt: weep(l, kn, out, d)
		along(l.bar, 0, hip, kn); along(l.bar, 1, kn, ank); firm(l.bar, l.k >= 1.0)
		for j in 3: var b: Basis = l.turn * Basis(Vector3.UP, TURN[j]); toes.multimesh.set_instance_transform(i * 3 + j, Transform3D(b * Basis(Vector3.RIGHT, l.bend[j]), ank + b * Vector3(0, -0.055, -0.069)))
		var s := 1.0 - smoothstep(0.0, 0.5, l.high); l.blob.visible = s > 0.02; if s > 0.02: l.blob.global_transform = Transform3D(Basis(Quaternion(Vector3.UP, l.up)).scaled(Vector3.ONE * s), Vector3(l.at.x, l.base + 0.035, l.at.z))
		var seat := hip.direction_to(body.global_transform * Vector3(0, -0.38, 0.05)); var px := pin.normalized(); var pz := (seat - px * seat.dot(px)).normalized(); yokes.multimesh.set_instance_transform(i, Transform3D(Basis(px, pz.cross(px), pz), hip))
		var th: Transform3D = l.thigh.global_transform; var sh: Transform3D = l.shin.global_transform
		ram(i, body.global_transform * (HIPS[i] * Vector3(0.45, 1, 0.45) + Vector3(0, -0.20, 0)), th * Vector3(0, -0.70, 0.24), px); ram(i + 3, th * Vector3(0, -0.90, 0.24), sh * Vector3(0, -0.28, 0.25), px)
	var e := World.it.evening; var on := 0.0 if blind or state == DOWN else 1.0; var hot := 1.0 if state in [HUNT, STRIKE] else smoothstep(0.1, 1.0, alarm) * 0.7
	if head.global_position.y < World.it.water + 0.1: on = 0.0          # a lamp doesn't burn under water
	var c := Color(1.0, 0.70, 0.32).lerp(Color(1.0, 0.25, 0.08), hot); var to_you := Main.it.rig.head() - lamp.global_position; var at_you := to_you.normalized().dot(-head.global_basis.z); var within := smoothstep(0.935, 0.975, at_you) * smoothstep(27.0, 21.0, to_you.length()); lamp.light_color = c; var shut := smoothstep(-0.55, 0.05, lift) * (0.45 if state == LEAVE else 1.0); lamp.light_energy = lerpf(1.0, 0.4, bow) * World.it.eyes * on * shut * lerpf(9.0, 23.0, smoothstep(0.3, 0.8, e)); lamp.visible = on > 0; lens.visible = on > 0; dark_lens.visible = on == 0.0 and not blind
	if on > 0.0:                                          # a wall stops the haze as it stops the light
		var o := lamp.global_position; for j in 3: var i := (tick % 8) + 8 * j; var a := i * TAU / 24.0; var r := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(o, o + head.global_basis * Vector3(cos(a) * 0.24, -sin(a) * 0.24, -1.0) * 24.0, 1)); far[i] = o.distance_to(r.position) / 1.028 if r else 24.0
	beam.visible = on > 0; beam_mat.set_shader_parameter("far", far); beam_mat.set_shader_parameter("floor_y", ground_y); beam_mat.set_shader_parameter("tint", Vector3(c.r, c.g, c.b) * lerpf(0.20, 0.55, smoothstep(0.1, 0.8, e)) * (1.0 + hot) * shut * lerpf(1.0, 0.28, within) * (1.0 - 0.9 * bow));          # from inside it you see the lamp, not the haze
	glare.visible = on > 0.0 and at_you > 0.80; glare.scale = Vector3.ONE * lerpf(1.0, 0.3, bow); if glare.visible: (glare.material_override as StandardMaterial3D).albedo_color = Color(c.r, c.g * 1.15, c.b * 1.3, 0.95 * shut * World.it.eyes * pow(smoothstep(0.80, 0.99, at_you), 2.0))
	lens.set_instance_shader_parameter("glow", Color(c.r, c.g * 0.9, c.b * 0.7, 1.35))
	if whine: whine.volume_db = lerpf(-60.0, -8.0, sqrt(alarm)) if on > 0 else -80.0; whine.pitch_scale = 0.7 + alarm * 0.7

## Five links of one length between body and head: the nearer the head, the deeper the S.
func crane() -> void:
	var a := collar(); var z := head.global_position + head.global_basis.z * 0.02; var u := (body.global_basis * Vector3(0, 0.75, -0.75)).normalized(); var v := (head.global_basis.z * 0.75 + Vector3.DOWN * (0.6 if state != DOWN else -0.4)).normalized(); var long := clampf(a.distance_to(z) * 1.07, 1.84, NECK * 1.04); var lo := 0.0; var hi := 2.8; var p := PackedVector3Array(); p.resize(6)
	for n in 8:
		var k := (lo + hi) / 2.0; var l := 0.0
		for i in 6: p[i] = a.bezier_interpolate(a + u * k, z + v * k, z, i / 5.0); if i: l += p[i].distance_to(p[i - 1])
		if l > long: hi = k
		else: lo = k
	for n in 3:
		p[5] = z; for i in [4, 3, 2, 1]: p[i] = p[i + 1] + (p[i] - p[i + 1]).normalized() * long / 5.0; if state == DOWN: p[i].y = maxf(p[i].y, peck.y + 0.16)
		p[0] = a; for i in 5: p[i + 1] = p[i] + (p[i + 1] - p[i]).normalized() * long / 5.0
	p[5] = z; for i in 5: limb(neck[i], p[i], p[i + 1], NECK / 5.0, 1.0, body.global_basis.x.lerp(head.global_basis.x, i / 4.0)); along(throat, i, p[i], p[i + 1])
	firm(hull, state == DOWN and t > 2.5); firm(throat, state == DOWN and t > 2.5)

## The dark under a foot that is down.
func blot() -> MeshInstance3D:
	var q := MeshInstance3D.new(); var p := PlaneMesh.new(); p.size = Vector2(1.9, 1.9); q.mesh = p; q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; q.top_level = true
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/blot.gdshader"); q.material_override = m; add_child(q); return q

func ram(i: int, a: Vector3, b: Vector3, pin: Vector3) -> void:
	var y := a.direction_to(b); var x := (pin - y * pin.dot(y)).normalized(); barrels.multimesh.set_instance_transform(i, Transform3D(Basis(x, y, x.cross(y)), a)); rods.multimesh.set_instance_transform(i, Transform3D(Basis(x, -y, -x.cross(y)), b))

## Lay a part between two points, its pin along x. `s` is +1 if it is modelled up +y, -1 if down.
func limb(m: Node3D, a: Vector3, b: Vector3, l: float, s: float, x: Vector3) -> void:
	var y := (b - a) * s; var n := y.length(); y /= maxf(n, 1e-4); x = (x - y * x.dot(y)).normalized(); m.global_transform = Transform3D(Basis(x, y * (n / l), x.cross(y)), a)
