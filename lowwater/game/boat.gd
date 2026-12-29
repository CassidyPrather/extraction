class_name Boat extends AnimatableBody3D
## The ferry. It hangs on a rope from the jetty to the middle of the square, and you
## pull it along hand over hand. When the lake goes, it goes down with it.
const A := Vector3(0, 0, -62.75)
const B := Vector3(2, 0, 1)
const POST := Vector3(-1.25, 1.33, -67.2)          # on the jetty, where its rope is made fast
const DRAFT := 0.22
const RING := Vector3(0.98, 0.96, 0)
const EAVES := [Vector3(0.0, -2.11, -30.7), Vector3(0.44, -7.70, -17.5)]          # what it lies on, when it lies on the roofs
const RAIL := 16                # a layer that stops you falling out, and nothing else

var s := 0.0                    # 0 at the jetty, 1 over the square
var speed := 0.0
var aboard := false
var aground := false
var plank: Node3D
var plank_a := 0.0              # 0 up, 1 down
var plank_col: CollisionShape3D
var visual := Node3D.new()
var rail := AnimatableBody3D.new()
var delta := Vector3.ZERO
var length := A.distance_to(B)
var by_hand := false             # tests
var pull := [0.0, 0.0]; var at_z := [0.0, 0.0]; var had := [false, false]; var slack := 0.0          # just turned round: your hands came with you, they didn't pull
var pull_in := 0.0; var beat := 0.0; var lifted := 0.0; var lift := 0.0          # desk and bots; where their hands are in it, and how high they have the rope
var corks: MultiMeshInstance3D
var lines: Array[MeshInstance3D] = []
var buoy: MeshInstance3D
var load_ := []                 # what was in it a moment ago
var pools := []                  # itself, in the pools round where it stands
var stays: Array[MeshInstance3D] = []
var mooring: MeshInstance3D       # from under the buoy to the stone in the square
var lap: AudioStreamPlayer3D
var hook := Vector3(-0.28, 1.96, 1.35)
var drift := 0.0
var creak := 3.0; var tug := 0.0
var left := false                # you have been ashore since it came down
var felt := [0.0, 0.0]
var stepped := 9.0; var rock := 0.0          # since you last came over the side, and which way it rolled
signal arrived
signal grounded

func _init() -> void: name = "Boat"
func _ready() -> void:
	sync_to_physics = false; collision_layer = 1; collision_mask = 0; add_child(visual); World.thing("boat", visual); rail.sync_to_physics = false; rail.collision_layer = RAIL; rail.collision_mask = 0; add_child(rail)
	rotation.y = PI
	var wall := func(a: Vector2, b: Vector2) -> void: var m := (a + b) * 0.5; for q: Array in [[0.6, 0.5, self], [0.7, 1.15, rail]]: box(Vector3(0.12, q[0], a.distance_to(b) + 0.1), Transform3D(Basis(Vector3.UP, atan2(b.x - a.x, b.y - a.y)), Vector3(m.x, q[1], m.y)), q[2])
	box(Vector3(1.9, 0.2, 5.0), Transform3D(Basis.IDENTITY, Vector3(0, 0.16, 0)))
	var pts := [Vector2(0.5, 2.75), Vector2(0.98, 1.6), Vector2(1.05, 0.0), Vector2(0.85, -1.6), Vector2(0.0, -2.75)]
	for i in 4: wall.call(pts[i], pts[i + 1]); wall.call(Vector2(-pts[i].x, pts[i].y), Vector2(-pts[i + 1].x, pts[i + 1].y))
	box(Vector3(1.0, 0.1, 1.75), Transform3D(Basis(Vector3.RIGHT, -0.335), Vector3(0, 0.50, 2.02)))      # up the stern steps
	plank = Node3D.new(); visual.add_child(plank); plank.position = Vector3(0, 0.80, 2.82); World.thing("plank", plank)
	plank_col = CollisionShape3D.new(); var ps := BoxShape3D.new(); ps.size = Vector3(1.0, 0.08, 2.7); plank_col.shape = ps; add_child(plank_col)
	buoy = World.thing("buoy", get_parent()); var bb := StaticBody3D.new(); var bc := CollisionShape3D.new(); bc.shape = Item.hull("buoy"); bb.add_child(bc); bb.set_meta("iron", true); buoy.add_child(bb); World.it.reflect(buoy.mesh, buoy)
	corks = MultiMeshInstance3D.new(); var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = load("res://build/things.cork.0.res"); mm.instance_count = 30; corks.multimesh = mm; corks.material_override = World.it.held; corks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; get_parent().add_child(corks)
	for i in 11: var to := lines if i < 9 else stays; to.append(World.thing("line", get_parent()))
	mooring = World.thing("line", get_parent())
	World.it.reflect(World.coarse(load("res://build/things.boat.0.res"), 0.011), visual); pools = World.it.dip([visual.get_child(0), buoy])
	lap = Sound.loop("hull", self, -14.0, 3.0); place()

static func flat(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = c; m.roughness = 0.9; m.emission_enabled = true; m.emission = c * 0.25; return m

func box(size: Vector3, t: Transform3D, to: Node = self) -> void:
	var c := CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = size; c.shape = b; c.transform = t; to.add_child(c)

func floats() -> bool: return World.it.water > World.it.marks_y - 0.1
func can_go() -> bool: return World.it.water > -0.25 and Main.it.may_sail()
func can_haul() -> bool: return aboard and (aground and left and Main.it.clock >= 0.0 or going_down())          # they hear the rope at the dam, and send the water sooner, or let it go faster
func going_down() -> bool: return floats() and Main.it.clock > 3.0 and Main.it.clock < 72.0
func line_at(z: float) -> Vector3:                     # the rope over the rail, in the world; past the rings it goes down to the lake
	var up := lift * clampf((1.07 - absf(z + 0.07)) / 0.62, 0.0, 1.0); return visual.global_transform * Vector3(RING.x - 0.12 * up, RING.y + 0.47 * up - maxf(absf(z + 0.07) - 1.07, 0.0) * 0.3, z)

func rope_near(h: Hand) -> bool:
	if not aboard or not (can_go() or can_haul()): return false
	var p := global_transform.affine_inverse() * h.holder.global_position
	return absf(p.x - RING.x) < 0.24 and absf(p.y - RING.y) < 0.26 and absf(p.z) < 1.7

## At a desk: where a hand is, hand over hand, as fast as the rope goes by, overhand and with its elbow out. They lift the rope off the rail.
func hauling(i: int, head: Vector3, ahead: Vector3) -> Transform3D:
	var b := visual.global_basis; var p := visual.global_transform.affine_inverse() * head; var way := signf((b.inverse() * ahead).z); var k := fposmod(beat + 0.5 * i, 1.0); var back := smoothstep(0.62, 1.0, k)
	var h: Hand = Main.it.rig.hands[i]; h.rope = k < 0.62; h.grip = 1.0 if h.rope else 0.35; lifted = 0.12
	var at := line_at(clampf(p.z + way * 0.45 + (0.26 - 0.52 * minf(k / 0.62, 1.0) + 0.52 * back) * -signf(pull_in), -0.62, 0.55)); var arm := b * Vector3((0.24 if i == 0 else -0.40) * way, 0.16 + 0.22 * i, 0.20 * way)
	return Transform3D(Basis.looking_at(arm, b.z * -way), at - arm * 0.3 * sin(PI * back))

func _physics_process(d: float) -> void:
	var rig := Main.it.rig; var w := World.it
	var was := global_position
	var p := global_transform.affine_inverse() * rig.global_position
	var on := aboard; aboard = absf(p.x) < 1.15 and absf(p.z) < 3.0 and p.y > 0.1 and p.y < 1.6; stepped += d
	if aboard != on and Main.it.started and not rig.busy:          # it takes your weight, and you feel it
		if stepped > 0.5: Sound.at("wood", global_transform * Vector3(p.x, 0.2, p.z), -3 if aboard else -9, 0.75); Sound.at("creak", global_position, -9 if aboard else -15); if floats(): Sound.at("dip", global_transform * Vector3(-0.9, 0.0, 0.0), -12, 0.7)
		if aboard and stepped > 0.5: for h in rig.hands: h.buzz(0.35, 0.09)
		stepped = 0.0; rock = 1.0 if p.x >= 0.0 else -1.0
	# hand over hand: the boat goes the other way to your hands
	var want := 0.0; var held := false
	for h in rig.hands: h.snap = Vector3.INF
	for i in 2:                                            # measured in the boat, so its own speed never counts
		var h: Hand = rig.hands[i]; var z := (global_transform.affine_inverse() * h.global_position).z
		if h.rope and (not aboard or h.holder.global_position.distance_to(line_at(z)) > 0.7): h.rope = false          # you can't take it home with you
		pull[i] = lerpf(pull[i], (z - at_z[i]) / d if h.rope and had[i] and slack <= 0.0 else 0.0, 1.0 - exp(-25.0 * d)); at_z[i] = z; had[i] = h.rope
		if h.rope:
			held = true; h.snap = line_at(z); felt[i] += absf(pull[i]) * d
			if felt[i] > 0.07: felt[i] = 0.0; h.buzz(0.14, 0.01)          # its strands go through the hand
			if (rig.vr or by_hand) and absf(pull[i]) * 1.9 > absf(want): want = pull[i] * 1.9
	var work := can_haul(); lifted -= d; lift = move_toward(lift, 1.0 if lifted > 0.0 else 0.0, d * 3.0); beat += d * maxf(absf(speed), 0.55) * 1.03; if pull_in != 0.0 and aboard and (can_go() or work): held = true; want = pull_in * 2.2
	if held: speed = lerpf(speed, clampf(want, -3.2, 3.2), 1.0 - exp(-5.0 * d))
	else:
		speed *= exp(-0.32 * d); var to := 0.0 if Main.it.clock >= 0.0 or s < 0.5 else 1.0          # it drifts in by itself, over the last few metres
		if can_go() and not aboard and s < 1.0 and Main.it.clock < 0.0: speed = move_toward(speed, -1.2, d * 0.6)          # nobody in it: it goes home
		elif can_go() and absf(s - to) * length < 4.0 and (Main.it.clock >= 0.0 or to > 0.5 or speed < -0.05): speed = move_toward(speed, 0.6 if to > 0.5 else -0.6, d * 0.6)
	var haste := minf(minf(absf(want), 2.2) * 7.0, maxf(640.0 - Main.it.clock, 0.0) * 0.35) if held and work else 0.0          # less as it nears the keel: it lifts you, it doesn't throw you
	if work and going_down(): haste = minf(haste * 0.24, (72.0 - Main.it.clock) * 0.25)
	if haste > 3.0 and Main.it.haste == 0.0: Sound.at("groan", Vector3(268, 6, 58), 0, 0.5, 160)          # the gates answer
	Main.it.haste = move_toward(Main.it.haste, haste, d * (12.0 if haste > Main.it.haste else 6.0))
	tug -= d; if held and absf(want) > 0.6 and tug < 0.0:          # each new hold sounds in rig.gd; at a desk there are none
		tug = randf_range(0.8, 1.05); if pull_in != 0.0: Sound.at("rope", line_at(0), -14)
		if randf() < 0.3: Sound.at("strain", line_at(-1.0), -6)
	if not can_go() or Main.it.wait >= 0.0: speed = 0.0          # and once it has come to the buoy it stays for the horn
	var left_ := (1.0 - s if speed > 0.0 else s) * length; speed = signf(speed) * minf(absf(speed), 0.14 + sqrt(2.4 * left_))          # it comes in gently, however hard you pull
	var s0 := s; s = clampf(s + speed * d / length, 0.0, 1.0)
	if s in [0.0, 1.0]:
		if absf(speed) > 0.1 and s != s0: Sound.at("wood", global_position, 0)
		speed = 0.0
	drift += d; place()
	left = aground and (left or not aboard); if lap: lap.volume_db = move_toward(lap.volume_db, -14.0 if floats() else -80.0, d * 20.0)
	delta = global_position - was; var riding := aboard or absf(p.x) < 0.6 and p.z >= 3.0 and p.z < 5.6 and absf(p.y - plank.position.y - sin(-plank.rotation.x) * (p.z - 2.82)) < 0.3; riding = riding and delta.length() < 0.5; slack -= d; rig.carried = delta / d if riding else Vector3.ZERO          # on the plank too
	if riding and delta != Vector3.ZERO: rig.global_position += delta
	var with := cargo()                                    # what falls into the boat takes its speed; what goes over the side keeps it
	for i: Item in with: if not i.freeze and not i in load_ and delta.length() < 0.5: i.linear_velocity -= delta / d
	for i in load_: if is_instance_valid(i) and i.where == "" and not i.freeze and not i in with and delta.length() < 0.5: i.linear_velocity += delta / d
	load_ = with
	for i: Item in with:
		i.global_position += delta
		i.still = i.still + d if not i.freeze and absf(i.linear_velocity.y) < 0.05 and self in i.get_colliding_bodies() and minf(i.linear_velocity.length(), (i.linear_velocity - delta / d).length()) < 1.5 else 0.0
		if i.still > 0.15: i.still = 0.0; i.freeze = true          # and once put down, it stays put: the moving boards would drag it
	if s >= 1.0 and s0 < 1.0: arrived.emit()
	if s <= 0.0 and s0 > 0.0 and Main.it.clock >= 720.0: Main.it.save()
	var down := (s <= 0.0) or aground
	if plank_a == (0.0 if down else 1.0): Sound.at("creak", global_position, -8)
	var a0 := plank_a; plank_a = move_toward(plank_a, 1.0 if down else 0.0, d * 1.1)
	if a0 < 1.0 and plank_a >= 1.0: Sound.at("thud", plank.global_position, -4)
	swing(); creak -= d
	if creak < 0.0:
		creak = randf_range(5, 14) * (0.6 if work else 1.0)
		if floats() and aboard: Sound.at("creak", global_position, -14, 0.7)
		if work and not held: lifted = 0.18; Sound.at("rope", line_at(0), -9)          # it gives a jump on the rail: there is somebody at the other end

## Loose things in the boat: they come along.
func cargo() -> Array:
	return get_tree().get_nodes_in_group("items").filter(func(i: Item) -> bool: return i.where == "" and i.get_parent() == get_parent() and holds(i.global_position))
func holds(at: Vector3) -> bool: var q := global_transform.affine_inverse() * at; return absf(q.x) < 1.1 and absf(q.z) < 2.8 and q.y > 0.0 and q.y < 1.5
func go_home() -> void: var with := cargo(); var was := global_position; s = 0.0; speed = 0.0; place(); for i: Item in get_tree().get_nodes_in_group("items"): i.sleeping = i.sleeping and i.freeze; i.global_position += global_position - was if i in with else Vector3.ZERO          # what lay on its rail wakes, and falls

func swing() -> void:
	var tilt := -0.16 * (1.0 - plank_a * plank_a) + plank_a * plank_a * plank_down()
	plank.rotation.x = tilt
	for i in 2:                                            # the stays it hangs from
		var x := 0.36 * (i * 2 - 1); var a := visual.global_transform * Vector3(x * 1.25, 1.72, 2.42); var b := plank.global_transform * Vector3(x, 0.03, 2.45)
		span(stays[i], a, b)
	plank_col.transform = Transform3D(Basis(Vector3.RIGHT, tilt), Vector3(0, 0.80, 2.82)) * Transform3D(Basis.IDENTITY, Vector3(0, -0.02, 1.3))

func plank_down() -> float:
	if s <= 0.0: return -asin(clampf((0.70 - (global_position.y + 0.80)) / 2.5, -0.5, 0.5))
	return asin(clampf(0.78 / 2.6, 0, 0.6))

func place() -> void:
	if pools and Main.it and Main.it.rig: World.it.dipped(pools, Vector3(global_position.x, World.it.marks_y if aground else 99.0, global_position.z), Main.it.rig.head())
	var w := World.it; var p := A.lerp(B, s); var y := w.water - DRAFT
	var bed: float = w.marks_y + 0.03
	var g := s > 0.9 and y <= bed
	if g and not aground and is_inside_tree() and Main.it and Main.it.started: grounded.emit(); Sound.at("thud", global_position, 0)
	aground = g; rail.collision_layer = 0 if g else RAIL
	global_position = Vector3(p.x, maxf(y, bed) if s > 0.9 else y, p.z)
	RenderingServer.global_shader_parameter_set("g_boat", Vector4(p.x, global_position.y, p.z, 0))
	var k := 0.0 if g else 1.0
	var roll := exp(-1.1 * stepped) * sin(stepped * 4.2) * (0.045 if aboard else 0.025); visual.rotation = Vector3(sin(drift * 1.1) * 0.010 + roll * 0.35, 0, sin(drift * 0.83) * 0.018 - roll * rock) * k; visual.position.y = sin(drift * 1.4) * 0.015 * k
	if buoy == null: return
	var tip := smoothstep(0.0, 0.4, w.marks_y + 0.47 - w.water)          # aground it goes over on its side, its eye towards the boat
	buoy.position = Vector3(B.x - 0.6, maxf(w.water, w.marks_y + 0.47), B.z + 4.2 + 0.7 * tip); buoy.rotation = Vector3(0.05 * sin(drift), 0, 0.05 * cos(drift * 0.8)).lerp(Vector3(-1.2, -0.3, 0), tip)
	var hung := smoothstep(-1.0, -3.4, w.water); var dir := (B - A).normalized(); var wy := w.water + 0.02
	var r1 := visual.global_transform * Vector3(RING.x, RING.y, 1.0); var r0 := visual.global_transform * Vector3(RING.x, RING.y, -1.15)
	var stone := Vector3(0.1, w.marks_y + 0.45, 4.75); mooring.visible = w.water > w.marks_y + 1.2; span(mooring, buoy.transform * Vector3(0, -0.50, 0), stone)
	var back := POST; var front := buoy.transform * Vector3(0, 0.97, 0)
	var d1 := r1 - dir * 4.4; d1.y = wy; var d0 := r0 + dir * 4.4; d0.y = wy
	if (d1 - A).dot(dir) < -2.0: d1 = back
	if (d0 - B).dot(dir) > 2.0: d0 = front
	var b1 := back; var b0 := front                       # from the post, and from the buoy, it goes down to the water within a few steps, and lies on it with its corks
	if d1 != back: b1 = back + dir * minf(3.0, (d1 - back).dot(dir) * 0.5); b1.y = wy
	if d0 != front: b0 = front - dir * minf(2.5, (front - d0).dot(dir) * 0.5); b0.y = wy
	var k1 := line_at(0.38); var k0 := line_at(-0.52); var pts := [back, b1, d1, r1, k1, k0, r0, d0, b0, front]
	if hung > 0.0:                                         # the lake is going from under it: it comes to hang over the roofs, from the jetty to the boat, or from the boat to the buoy
		var e0 := EAVES[0] as Vector3; var e1 := EAVES[1] as Vector3; var home := r1.z < e0.z; var b := front if home else r1
		if r1.z < e1.z and not home or e0.lerp(b, (e1.z - e0.z) / (b.z - e0.z)).y > e1.y: e1 = e0
		var up := [back, back, back, r1, k1, k0, r0, e0, e1, front] if home else [back, e0, e1, r1, k1, k0, r0, front, front, front]
		for i in 10: pts[i] = (pts[i] as Vector3).lerp(up[i], hung)
	for i in 30:
		var q := A.lerp(B, i / 29.0) + Vector3(-RING.x, 0, 0); q.y = wy; var s_ := (q - A).dot(dir); var off := (q - global_position).dot(dir)
		if hung > 0.0:
			for j in 9: var a: float = (pts[j] - A).dot(dir); var b: float = (pts[j + 1] - A).dot(dir); if s_ >= a and s_ < b: q = q.lerp((pts[j] as Vector3).lerp(pts[j + 1], (s_ - a) / maxf(b - a, 0.01)), hung)
		if hung < 1.0: q.y += sin(drift * 1.7 + i * 1.9) * 0.012 * (1.0 - hung)
		var lie := Basis.looking_at(dir + Vector3.UP * 0.10 * sin(drift * 1.7 + i * 1.9 + 1.2)) * Basis(Vector3.BACK, i * 2.4)
		corks.multimesh.set_instance_transform(i, Transform3D(lie if absf(off) > 5.4 else Basis.from_scale(Vector3.ONE * 0.001), q))
	for i in 9:                                            # its twist stays where it is in the world: you see, and feel, that you go along it
		lines[i].visible = true; span(lines[i], pts[i], pts[i + 1]); lines[i].set_instance_shader_parameter("lay", Vector2((pts[i] - A).dot(dir) * 5.952, (pts[i + 1] - pts[i]).dot(dir)))

static func span(m: MeshInstance3D, a: Vector3, b: Vector3) -> void:
	var v := b - a; var l := v.length(); m.visible = m.visible and l > 0.01
	if l < 0.01: return
	m.set_instance_shader_parameter("lay", Vector2(0, l)); m.global_transform = Transform3D(Basis(Quaternion(Vector3.UP, v / l)) * Basis.from_scale(Vector3(1, l, 1)), (a + b) * 0.5)
