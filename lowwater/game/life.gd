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
	s.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED; s.billboard_keep_scale = true; s.albedo_texture = glow_tex; s.albedo_color = Color(c.r, c.g, c.b, k); s.disable_fog = true; World.glows[s] = k; m.material_override = s; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; return m

var bell: Node3D; var clapper: Node3D; var swing := 0.0; var swing_t := 0.0
func toll(hard := 1.0) -> void:                              # the bell in the tower: the lake rings it, or you do
	swing = maxf(swing, 0.55 * hard); swing_t = 0.0; Sound.at("churchbell", bell.global_position, 2.0 if hard >= 1.0 else -3.0, 1, 40)

func hang_bell() -> void:
	var at: Array = World.it.marks.rooms.bell; bell = Node3D.new(); add_child(bell); bell.position = Vector3(at[0], at[1], at[2]); clapper = Node3D.new(); clapper.position.y = -0.21
	World.thing("churchbell", bell); bell.add_child(clapper); World.thing("clapper", clapper)
	var b := StaticBody3D.new(); b.set_meta("bell", true); var c := CollisionShape3D.new(); var s := CylinderShape3D.new(); s.radius = 0.48; s.height = 0.95; c.shape = s; c.position.y = -0.62; b.add_child(c); bell.add_child(b)

func _ready() -> void:
	hang_bell()
	for i in 9:
		var g := Node3D.new(); add_child(g); World.thing("gull", g); var a := World.thing("gull_wing", g); var b := World.thing("gull_wing", g); b.scale.x = -1.0
		g.scale = Vector3.ONE * 1.25; gulls.append({n = g, l = b, r = a, phase = randf() * TAU, rad = randf_range(9, 26), y = randf_range(5, 15), w = randf_range(0.16, 0.3) * (1 if i % 3 else -1), mid = Vector3(randf_range(-22, 6), 0, randf_range(-28, 6))})
	for i in 14: var f := World.thing("fish", self); f.visible = false; fish.append({n = f, at = Vector3.ZERO, t = randf() * 4.0, y = 0.0})
	flies = MultiMeshInstance3D.new(); var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; var hl := halo(Color(0.86, 1.0, 0.45), 0.16, 1.0); mm.mesh = hl.mesh; var fm: StandardMaterial3D = hl.material_override; fm.vertex_color_use_as_albedo = true; mm.instance_count = 90; flies.multimesh = mm; flies.material_override = fm; hl.free()
	flies.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; flies.custom_aabb = AABB(Vector3(-200, -40, -200), Vector3(400, 80, 400)); add_child(flies)
	for i in 90: fly_at.append(Vector3(randf_range(-9, 9), randf_range(0.8, 2.6), randf_range(-93, -72)) if i < 50 else Vector3(randf_range(-22, 22), randf_range(-16.8, -14.5), randf_range(-16, 14)))
	add_child(alarms)
	for d: Array in World.it.marks.dam: var h := halo(Color(1.0, 0.12, 0.05), 26.0, 0.9); alarms.add_child(h); h.position = Vector3(d[0] - 2.0, d[1], d[2])
	alarms.visible = false
	for d: Array in World.it.marks.spill:
		var m := MeshInstance3D.new(); var c := QuadMesh.new(); c.size = Vector2(64, 46); m.mesh = c; var s := ShaderMaterial.new(); s.shader = load("res://shaders/spill.gdshader"); m.material_override = s; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; m.position = Vector3(d[0], d[1] + 12.0, d[2]); m.rotation.y = -PI / 2; m.visible = false; add_child(m); spills.append(m)      # the water leaves on the far side: all you see is the spray
	for k in ["wind", "day", "night", "roar", "lap"]: loops[k] = Sound.loop(k, self)

func strand() -> void:                                # the lake has just left: some of it forgot to go
	for f in fish:
		for tries in 8:
			var p := World.it.ground(Vector3(randf_range(-30, 24), -9, randf_range(-12, 14)))
			if absf(p.y + 17.5) < 0.6: f.at = p + Vector3.UP * 0.05; f.y = randf() * TAU; f.n.visible = true; break

func boats_out() -> void:
	for i in 70:
		var b := Node3D.new(); add_child(b); World.thing("paperboat", b); b.scale = Vector3.ONE * 1.8; b.add_child(halo(Color(1.0, 0.6, 0.25), 1.6, 0.5)); boats.append([b, Vector3(randf_range(-60, 60), 0, 60 + randf_range(0, 170)), randf() * TAU])

func _process(d: float) -> void:
	if swing > 0.0: swing_t += d; swing = maxf(swing - d * (0.02 + swing * 0.22), 0.0); bell.rotation.x = sin(swing_t * 2.5) * swing; clapper.rotation.x = -bell.rotation.x * 0.7 + sin(swing_t * 2.5 - 0.9) * swing * 0.5
	t += d; var w := World.it; var e := w.evening; var night := smoothstep(0.6, 0.95, e)
	for g in gulls:
		var n: Node3D = g.n; n.visible = e < 0.8; if not n.visible: continue
		var a: float = g.phase + t * g.w; var p: Vector3 = g.mid + Vector3(cos(a) * g.rad, maxf(w.water, -9.0) * 0.6 + g.y + sin(a * 2.3) * 1.5, sin(a) * g.rad); var was := n.position; n.position = p
		var v := p - was; if v.length() > 1e-4: n.basis = Basis.looking_at(v.normalized(), Vector3.UP) * Basis(Vector3.BACK, 0.35 * signf(g.w)) * Basis.from_scale(Vector3.ONE * 1.25)
		var beat := sin(t * 7.0 + g.phase) * smoothstep(-0.1, 0.7, sin(t * 0.5 + g.phase * 3.0)); g.r.rotation.z = 0.12 + beat * 0.6; g.l.rotation.z = -(0.12 + beat * 0.6)
	for f in fish:
		if not f.n.visible: continue
		f.t -= d; if f.t < -0.45: f.t = randf_range(1.0, 7.0); f.y += randf_range(-1, 1)
		var k: float = clampf(-f.t / 0.45, 0, 1); f.n.position = f.at + Vector3.UP * sin(k * PI) * 0.16; f.n.basis = Basis(Vector3.UP, f.y + sin(k * 14.0) * 0.5) * Basis(Vector3.BACK, PI / 2)
		if w.water > f.at.y: f.n.visible = false
	flies.visible = e > 0.55
	if flies.visible:
		for i in 90:
			var p := fly_at[i] + Vector3(sin(t * 0.5 + i * 1.7) * 1.2, sin(t * 0.7 + i * 2.3) * 0.5, cos(t * 0.43 + i * 0.9) * 1.2); var k := smoothstep(0.5, 0.75, e) * pow(maxf(sin(t * 1.1 + i * 5.1), 0.0), 3.0)
			if p.y < w.water + 0.3: k = 0.0
			flies.multimesh.set_instance_transform(i, Transform3D(Basis.IDENTITY, p)); flies.multimesh.set_instance_color(i, Color(k, k, k, 1))
	for b in boats:
		b[1] += Vector3(sin(b[2]) * 0.1, 0, -0.55) * d; b[2] += d * 0.2; b[0].position = Vector3(b[1].x, w.water + 0.02 + sin(t + b[2] * 3.0) * 0.02, maxf(b[1].z, -54.0 + 12.0 * sin(b[2] * 7.0))); b[0].rotation.y = b[2]
	alarms.visible = alarm
	if alarm: for i in alarms.get_child_count(): (alarms.get_child(i) as MeshInstance3D).scale = Vector3.ONE * (0.4 + 0.7 * pow(maxf(sin(t * 2.6 + i * 0.7), 0.0), 2.0))
	open = move_toward(open, 1.0 if falling else 0.0, d * 0.25)
	for s in spills: s.visible = open > 0.0; (s.material_override as ShaderMaterial).set_shader_parameter("open", open)
	# what the air sounds like
	var lake := w.water > -2.0; var set_db := func(k: String, db: float) -> void: if loops[k]: loops[k].volume_db = move_toward(loops[k].volume_db, db, d * 14.0)
	set_db.call("wind", -21.0 if w.water < -10 else -26.0); set_db.call("day", lerpf(-24.0, -70.0, night)); set_db.call("night", lerpf(-70.0, -20.0, smoothstep(0.45, 0.9, e))); set_db.call("roar", -13.0 if falling else -70.0); set_db.call("lap", -24.0 if lake else -70.0)
	cry -= d
	if cry < 0 and e < 0.7: cry = randf_range(5, 16)
