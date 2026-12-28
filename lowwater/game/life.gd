class_name Life extends Node3D
## Gulls, stranded fish, fireflies, the dam's lights and every sound that isn't a thing.
var gulls: Array = []
var fish: Array = []
var flies: MultiMeshInstance3D
var fly_at := PackedVector3Array()
var boats: Array = []
var alarms := Node3D.new()
var loops := {}
var t := 0.0
var alarm := false
var falling := false              # the lake is on the move
var rising := false
var dam: AudioStreamPlayer3D; var edge: AudioStreamPlayer3D          # the gates, and the nearest place where the lake begins
var edge_at := Vector3.INF; var found := Vector3.INF; var seek := 0; var groaned := -9.0; var mewed := -9.0
var cry := 4.0
var spills: Array[MeshInstance3D] = []; var open := 0.0

func _init() -> void: name = "Life"
static var glow_tex: Texture2D
static func halo(c: Color, size: float, k := 0.6) -> MeshInstance3D:
	if glow_tex == null:
		var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
		for y in 64: for x in 64: var r := clampf(1.0 - Vector2(x - 31.5, y - 31.5).length() / 31.5, 0, 1); img.set_pixel(x, y, Color(1, 1, 1, r * r * (0.35 + 0.65 * r * r)))
		glow_tex = ImageTexture.create_from_image(img)
	var m := MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2.ONE * size; m.mesh = q; var s := StandardMaterial3D.new(); s.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; s.blend_mode = BaseMaterial3D.BLEND_MODE_ADD; s.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	s.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED; s.billboard_keep_scale = true; s.albedo_texture = glow_tex; s.albedo_color = Color(c.r, c.g, c.b, k); s.disable_fog = true; World.glows[s] = k; m.material_override = s; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; m.tree_exiting.connect(func() -> void: World.glows.erase(s)); m.tree_entered.connect(func() -> void: World.glows[s] = k); return m

var bell: Node3D; var clapper: Node3D; var swing := 0.0; var swing_t := 0.0
func toll(hard := 1.0) -> void:                              # the bell in the tower: the lake rings it, or you do
	if swing < 0.12: swing_t = asin(clampf(bell.rotation.x / (0.55 * hard), -1.0, 1.0)) / 2.5          # it goes on from where you've drawn it to
	swing = maxf(swing, 0.55 * hard)

## The rope lies in the wheel's rim, 62 cm out: it comes down as the bell turns, and the bell turns as it comes down.
const WHEEL := Vector3(0.70, 0.0, 0.62)
var grip: MeshInstance3D; var fall: MeshInstance3D
func rope(d: float) -> void:
	var drawn := 0.0
	for h in Main.it.rig.hands: if h.tug == "bell" and not h.rung: drawn = clampf(h.pulled - h.global_position.y, 0.0, 0.24)
	if swing <= 0.0: bell.rotation.x = lerpf(bell.rotation.x, drawn / WHEEL.z, 1.0 - exp(-14.0 * d)); clapper.rotation.x = -bell.rotation.x * 0.7
	var by := get_viewport().get_camera_3d().global_position.distance_to(bell.position) < 40.0; grip.visible = by; fall.visible = by
	if by: grip.position = bell.position + Vector3(WHEEL.x, -2.40 - bell.rotation.x * WHEEL.z, WHEEL.z); Boat.span(fall, bell.position + WHEEL, grip.position + Vector3.UP * 0.39)

func hang_bell() -> void:
	grip = World.thing("sally", self); fall = World.thing("line", self); fall.scale = Vector3.ONE
	var at: Array = World.it.marks.rooms.bell; bell = Node3D.new(); add_child(bell); bell.position = Vector3(at[0], at[1], at[2]); clapper = Node3D.new(); clapper.position.y = -0.21
	World.thing("churchbell", bell); bell.add_child(clapper); World.thing("clapper", clapper)
	var b := StaticBody3D.new(); b.set_meta("bell", true); var c := CollisionShape3D.new(); var s := CylinderShape3D.new(); s.radius = 0.48; s.height = 0.95; c.shape = s; c.position.y = -0.62; b.add_child(c); bell.add_child(b)

func _ready() -> void:
	hang_bell()
	for i in 9: gulls.append(Gull.new(self, i))
	for i in 14: var f := World.thing("fish", self); f.visible = false; fish.append({n = f, at = Vector3.ZERO, t = randf() * 4.0, y = 0.0, tired = 0.0})
	flies = MultiMeshInstance3D.new(); var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; var hl := halo(Color(0.86, 1.0, 0.45), 0.16, 1.0); mm.mesh = hl.mesh; var fm: StandardMaterial3D = hl.material_override; fm.vertex_color_use_as_albedo = true; mm.instance_count = 90; flies.multimesh = mm; flies.material_override = fm; hl.free()
	flies.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; flies.custom_aabb = AABB(Vector3(-200, -40, -200), Vector3(400, 80, 400)); add_child(flies)
	for i in 90: fly_at.append(Vector3(randf_range(-9, 9), randf_range(0.8, 2.6), randf_range(-93, -72)) if i < 50 else Vector3(randf_range(-22, 22), randf_range(-16.8, -14.5), randf_range(-16, 14)))
	add_child(alarms)
	for d: Array in World.it.marks.dam: var h := halo(Color(1.0, 0.12, 0.05), 26.0, 0.9); alarms.add_child(h); h.position = Vector3(d[0] - 2.0, d[1], d[2])
	alarms.visible = false
	for d: Array in World.it.marks.spill:
		var m := MeshInstance3D.new(); var c := QuadMesh.new(); c.size = Vector2(64, 46); m.mesh = c; var s := ShaderMaterial.new(); s.shader = load("res://shaders/spill.gdshader"); m.material_override = s; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; m.position = Vector3(d[0], d[1] + 12.0, d[2]); m.rotation.y = -PI / 2; m.visible = false; add_child(m); spills.append(m)      # the water leaves on the far side: all you see is the spray
	for k in ["wind", "day", "night", "roar", "lap", "under"]: loops[k] = Sound.loop(k, self)
	dam = Sound.loop("flood", self, -70.0, 80.0); edge = Sound.loop("shore", self, -70.0, 3.0)
	if dam: var g: Array = World.it.marks.spill[1]; dam.position = Vector3(g[0], g[1], g[2]); dam.pitch_scale = 0.8

## Roofs come up out of the lake, and complain.
func surfaced(y0: float, y: float) -> void: for a: Array in World.it.marks.perches: if y0 >= a[1] and y < a[1] and t - groaned > 2.0: groaned = t; var p := Vector3(a[0], a[1], a[2]); Sound.at("groan", p, -4, randf_range(0.6, 0.85), 20); Sound.at("splash", p, -4, 0.7, 20); Fx.splash(p, 3.0)

## Where does the water begin? One look a frame, round about and further out each time.
func lap_edge(d: float) -> void:
	seek = (seek + 1) % 48
	if seek == 0: edge_at = found; found = Vector3.INF
	var who := Main.it.rig.global_position; var a := seek * PI / 4.0 + (seek / 8) * 0.4; var r: float = [1.5, 4.0, 8.0, 14.0, 22.0, 34.0][seek / 8]; var w := World.it.water
	if found == Vector3.INF: var p := World.it.ground(who + Vector3(cos(a) * r, 1.0, sin(a) * r)); if p.y < w: found = Vector3(p.x, w, p.z)
	var on := edge_at.is_finite() and not Main.it.boat.floats()
	if on: edge.position = edge_at if edge.volume_db < -60.0 else edge.position.lerp(edge_at, 1.0 - exp(-d * 2.0))
	edge.volume_db = move_toward(edge.volume_db, (-5.0 if rising else -14.0) if on else -70.0, d * 14.0); var g: Array = World.it.marks.spill[1]; var from := Vector3(-190, -20, 57) if rising else Vector3(g[0], g[1], g[2])          # out through the gates; back down the river
	if dam.position != from and dam.volume_db < -60.0: dam.position = from
	dam.volume_db = move_toward(dam.volume_db, (minf(2.0 + Main.it.haste * 0.3, 6.0) if rising else 0.0) if (rising or falling) and dam.position == from else -70.0, d * (14.0 if rising else 20.0))

## A gull. It wheels over the town, comes down on a chimney or a post for a while, and goes when you come too near.
class Gull:
	var life: Life; var n := Node3D.new(); var l: MeshInstance3D; var r: MeshInstance3D; var sits: MeshInstance3D; var body: MeshInstance3D
	var p := Vector3.ZERO; var v := Vector3.ZERO; var mid: Vector3; var rad: float; var high: float; var way := 1.0; var phase: float; var beat := 0.0; var work := 0.0; var bank := 0.0; var nose := 0.0
	var perch := -1; var goal := -1; var until := 0.0; var yaw := 0.0; var look := 0.0
	const SPIRE := Vector2(-9.6, -17.2)
	const SIZE := 0.85               # of the model: a metre and a third across, on the glide
	static func spots() -> Array: return World.it.marks.get("perches", [])
	static func spot(i: int) -> Vector3: var a: Array = spots()[i]; return Vector3(a[0], a[1], a[2])

	func _init(to: Life, i: int) -> void:
		life = to; to.add_child(n); n.scale = Vector3.ONE * SIZE; body = World.thing("gull", n); r = World.thing("gull_wing", n); l = World.thing("gull_wing", n); l.scale.x = -1.0; sits = World.thing("gull_sit", n); sits.visible = false
		phase = randf() * TAU; rad = randf_range(10, 26); high = randf_range(5, 15); way = 1.0 if i % 3 else -1.0; mid = Vector3(randf_range(-22, 6), 0, randf_range(-28, 6)); until = randf_range(15, 90)
		p = mid + Vector3(cos(phase) * rad, high, sin(phase) * rad); v = Vector3(-sin(phase), 0, cos(phase)) * way * 8.0
		if i < 4: goal = pick(); if goal >= 0: p = spot(goal); settle()

	func free_(i: int, water: float) -> bool:
		if spot(i).y < water + 0.7: return false
		for g: Gull in life.gulls: if g != self and (g.perch == i or g.goal == i or (g.perch >= 0 and spot(g.perch).distance_to(spot(i)) < 0.9)): return false
		return true
	func pick() -> int:
		var ok := []; var w := World.it.water; var who := Main.it.rig.head() if Main.it and Main.it.rig else Vector3(0, 2, -92)
		for i in spots().size(): if free_(i, w) and spot(i).distance_to(who) > 9.0: ok.append(i)
		return ok.pick_random() if ok else -1
	func settle() -> void:
		perch = goal; goal = -1; p = spot(perch); v = Vector3.ZERO; until = randf_range(20, 90); yaw = n.rotation.y; look = yaw; body.visible = false; l.visible = false; r.visible = false; sits.visible = true; n.transform = Transform3D(Basis(Vector3.UP, yaw) * Basis.from_scale(Vector3.ONE * SIZE), p)
	func up_from(q: Vector3) -> void:
		var out := p - q; out.y = 0; out = out.normalized() if out.length() > 0.1 else Vector3.FORWARD; perch = -1; goal = -1; until = randf_range(25, 80); v = out * 2.6 + Vector3.UP * 3.2; work = 1.0; beat = 0.0; bank = 0.0; nose = 0.5
		body.visible = true; l.visible = true; r.visible = true; sits.visible = false; Sound.at("wings", p, 0, 0.8, 10); if life.t - life.mewed > 5.0: life.mewed = life.t; Sound.at("gull", p, -12.0, randf_range(0.95, 1.12), 10, n)          # one speaks for them all

	func fly(d: float, t: float, e: float) -> void:
		if d <= 0.0: return
		d = minf(d, 0.05); until -= d; var w := World.it.water
		if perch >= 0:
			var who := Main.it.rig.head(); if p.distance_to(who) < 4.5: up_from(who); return
			if w > p.y - 0.15: up_from(p + Vector3(randf() - 0.5, 0, randf() - 0.5)); return
			if until < 0.0 and e < 0.80: up_from(p + Vector3(randf() - 0.5, 0, randf() - 0.5)); return
			if randf() < d * 0.25: look = yaw + randf_range(-1.3, 1.3)
			var turn := wrapf(look - n.rotation.y, -PI, PI); if absf(turn) > 0.01: n.transform = Transform3D(Basis(Vector3.UP, n.rotation.y + clampf(turn, -d * 5.0, d * 5.0)) * Basis.from_scale(Vector3.ONE * SIZE), p)
			return
		var gone := smoothstep(0.62, 0.84, e); n.visible = gone < 1.0; if not n.visible: return          # at dusk they leave for the sea
		if until < 0.0 and goal < 0: goal = pick() if gone <= 0.0 else -1; until = randf_range(20, 50)
		var to: Vector3; var fast := 8.0
		if goal >= 0:
			if not free_(goal, w): goal = -1; return
			to = spot(goal); var flat := Vector2(to.x - p.x, to.z - p.z).length(); if flat < 0.22 and absf(to.y - p.y) < 0.22: settle(); return
			to.y += clampf(flat * 0.35 - 0.3, 0.0, 3.0); fast = clampf(p.distance_to(to) * 1.3, 0.9, 8.0)
		else:
			var a := atan2(p.z - mid.z, p.x - mid.x) + way * 0.7; var out := rad + gone * 160.0; to = mid + Vector3(cos(a) * out, maxf(w, -9.0) * 0.6 + high + sin(t * 0.21 + phase) * 2.0 + gone * 45.0, sin(a) * out)
		var push := ((to - p).normalized() * fast - v) * (2.6 if goal >= 0 else 1.5)
		var off := Vector2(p.x, p.z) - SPIRE; if p.y < 15.0 and off.length() < 8.0: push += Vector3(off.x, 0, off.y).normalized() * (8.0 - off.length()) * 7.0
		push = push.limit_length(11.0); v += push * d; p += v * d
		var level := Vector3(v.x, 0, v.z); var pace := level.length(); var ahead := level / pace if pace > 0.05 else -n.global_basis.z; ahead.y = 0; ahead = ahead.normalized()
		bank = lerpf(bank, atan2(push.dot(ahead.cross(Vector3.UP)), 9.8), 1.0 - exp(-d * 4.0)); nose = lerpf(nose, atan2(v.y, maxf(pace, 2.0)) * 0.7 + (0.75 if goal >= 0 and pace < 2.5 else 0.0), 1.0 - exp(-d * 5.0))          # it leans into the turn
		# it works to climb, to brake and to get going; the rest it glides
		work = lerpf(work, clampf(v.y * 0.45 + maxf(6.0 - pace, 0.0) * 0.28 + smoothstep(0.35, 0.8, sin(t * 0.43 + phase * 3.0)) * 0.7 - 0.05, 0.0, 1.0), 1.0 - exp(-d * 3.0))
		beat += d * TAU * lerpf(2.2, 3.4, work); var s := sin(beat); var rise := maxf(cos(beat), 0.0); var arm := 0.13 + s * 0.66 * work + 0.05 * work; var hand := 0.26 + work * (rise * 0.95 - 0.12)
		r.rotation = Vector3(-cos(beat) * -0.16 * work, 0, arm); l.rotation = Vector3(-cos(beat) * -0.16 * work, 0, -arm); var b := Vector2(hand, 0.16 + 0.34 * rise * work); r.set_instance_shader_parameter("bend", b); l.set_instance_shader_parameter("bend", b)
		n.transform = Transform3D(Basis.looking_at(ahead, Vector3.UP) * Basis(Vector3.RIGHT, nose) * Basis(Vector3.BACK, -bank) * Basis.from_scale(Vector3.ONE * SIZE), p - Vector3.UP * s * 0.035 * work)

const SILLS := [-15.2, -28.2, -16.9]
func strand() -> void:                                # the lake has just left: some of it forgot to go
	for f in fish:
		for tries in 8:
			var p := World.it.ground(Vector3(randf_range(-30, 24), -9, randf_range(-12, 14)))
			if absf(p.y + 17.5) < 0.6: f.at = p + Vector3.UP * 0.05; f.y = randf() * TAU; f.tired = randf(); f.n.visible = true; break

func boats_out() -> void:
	for i in 70:
		var b := Node3D.new(); add_child(b); var near := World.thing("paperboat", b); near.visibility_range_end = 30.0; var plain := World.thing("paperboat_far", b); plain.visibility_range_begin = 30.0; b.scale = Vector3.ONE * 1.8; b.add_child(halo(Color(1.0, 0.6, 0.25), 1.6, 0.5)); boats.append([b, Vector3(randf_range(-60, 60), 0, 60 + randf_range(0, 145)), randf() * TAU, -54.0 + 12.0 * sin(i * 2.4)])          # and where along the shore it comes to rest

func _process(d: float) -> void:
	rope(d)
	if swing > 0.0:
		var stroke := floori(swing_t * 2.5 / PI - 0.5); swing_t += d; swing = maxf(swing - d * (0.02 + swing * 0.22), 0.0); bell.rotation.x = sin(swing_t * 2.5) * swing; clapper.rotation.x = -bell.rotation.x * 0.7 + sin(swing_t * 2.5 - 0.9) * swing * 1.36
		if floori(swing_t * 2.5 / PI - 0.5) > stroke and swing > 0.12: Sound.at("churchbell", bell.global_position, -4.0 + 1.5 * linear_to_db(swing / 0.55), 1, 40)          # it speaks at the end of each swing, where the clapper catches it up
	t += d; if Engine.get_process_frames() % 20 == 0: get_tree().call_group("items", "lies")
	var w := World.it; var e := w.evening; var night := smoothstep(0.6, 0.95, e)
	for g: Gull in gulls: g.fly(d, t, e)
	for f in fish:
		if not f.n.visible: continue
		f.t -= d; if f.t < -0.45: f.t = randf_range(1.0, 7.0) * (1.0 + f.tired); f.tired += 0.35; f.y += randf_range(-1, 1); Sound.at("flop", f.at, -4.0 - minf(f.tired, 6.0), 1, 3)
		var k: float = clampf(-f.t / 0.45, 0, 1); f.n.position = f.at + Vector3.UP * sin(k * PI) * 0.16 / (1.0 + f.tired * 0.2); f.n.basis = Basis(Vector3.UP, f.y + sin(k * 14.0) * 0.5) * Basis(Vector3.BACK, PI / 2)
		if rising and w.water > f.at.y: f.n.visible = false          # not while it falls: they lie there before it has quite gone
	flies.visible = e > 0.55
	if flies.visible:
		for i in 90:
			var p := fly_at[i] + Vector3(sin(t * 0.5 + i * 1.7) * 1.2, sin(t * 0.7 + i * 2.3) * 0.5, cos(t * 0.43 + i * 0.9) * 1.2); var k := smoothstep(0.5, 0.75, e) * pow(maxf(sin(t * 1.1 + i * 5.1), 0.0), 3.0)
			if p.y < w.water + 0.3: k = 0.0
			flies.multimesh.set_instance_transform(i, Transform3D(Basis.IDENTITY, p)); flies.multimesh.set_instance_color(i, Color(k, k, k, 1))
	if not boats.is_empty() and Main.it.clock >= 0.0 and w.water < -0.6:
		for b in boats: b[0].queue_free()
		boats.clear()
	for b in boats:
		b[1] += Vector3(sin(b[2]) * 0.1, 0, -0.55 * smoothstep(0.0, 2.0, b[1].z - b[3])) * d; b[2] += d * 0.2; var by: Vector3 = b[1] - Main.it.boat.global_position; if absf(by.z) < 5.0 and absf(by.x) < 1.6: b[1].x += (1.7 * signf(by.x + 0.001) - by.x) * minf(d * 2.5, 1.0)          # and the bow wave puts them aside
		if absf(b[1].x + 9.6) < 3.6 and b[1].z > -21.0 and b[1].z < 6.0: b[1].x = move_toward(b[1].x, -9.6 + 3.7 * signf(b[1].x + 9.6 + 0.001), d * 0.5)          # round the tower
		b[0].position = Vector3(b[1].x, w.water + 0.02 + sin(t + b[2] * 3.0) * 0.02, b[1].z); b[0].rotation.y = b[2]
	alarms.visible = alarm
	if alarm: for i in alarms.get_child_count(): (alarms.get_child(i) as MeshInstance3D).scale = Vector3.ONE * (0.4 + 0.7 * pow(maxf(sin(t * 2.6 + i * 0.7), 0.0), 2.0))
	open = move_toward(open, 1.0 if falling else 0.0, d * 0.25)
	for i in spills.size(): var o := open * smoothstep(SILLS[i], SILLS[i] + 2.0, w.water); spills[i].visible = o > 0.0; (spills[i].material_override as ShaderMaterial).set_shader_parameter("open", o)          # a gate the lake has sunk below runs dry
	# what the air sounds like
	var lake := w.water > -2.0; var set_db := func(k: String, db: float) -> void: if loops[k]: loops[k].volume_db = move_toward(loops[k].volume_db, db, d * 14.0)
	var shut := 0.0          # walls keep the weather out, but the church has holes in its roof
	if Main.it: for i in w.indoors.size(): if w.indoors[i].has_point(Main.it.rig.head()): shut = 6.0 if i == 0 else 12.0
	set_db.call("wind", (-21.0 if w.water < -10 else -26.0) - 7.0 * w.haze + 25.0 * float(World.SKIES[w.which % World.SKIES.size()].get("cloudy", 0.0)) - shut); set_db.call("day", lerpf(-24.0, -70.0, night) - shut); set_db.call("night", lerpf(-70.0, -20.0, smoothstep(0.45, 0.9, e)) - shut); set_db.call("roar", (-20.0 if falling else -70.0) - shut); set_db.call("lap", -19.0 if lake else -70.0)
	if loops.under and Main.it: loops.under.volume_db = linear_to_db(0.0003 + 0.25 * Main.it.ears)
	if edge and dam and Main.it and Main.it.started: lap_edge(d)
	cry -= d
	if cry < 0 and e < 0.7:
		cry = randf_range(5, 16); var g: Gull = gulls.pick_random(); if g.n.visible: Sound.at("gull", g.p, -10.0, randf_range(0.92, 1.08), 14, g.n)
