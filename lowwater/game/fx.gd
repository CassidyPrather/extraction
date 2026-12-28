class_name Fx extends Node3D
## Short-lived things: smoke, dust, splashes, brass, the line a bullet drew.
static var it: Fx
var bits := []           # [node, velocity, gravity, age, life, grow, fade]
var soft: StandardMaterial3D
var quad := QuadMesh.new()
var flat := PlaneMesh.new()
var hoop: StandardMaterial3D
var line: StandardMaterial3D

func _init() -> void: it = self; name = "Fx"
func _ready() -> void:
	var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64: for x in 64: var r := Vector2(x - 31.5, y - 31.5).length() / 31.5; img.set_pixel(x, y, Color(1, 1, 1, pow(clampf(1.0 - r, 0, 1), 1.6)))
	soft = StandardMaterial3D.new(); soft.albedo_texture = ImageTexture.create_from_image(img); soft.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; soft.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	soft.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED; soft.billboard_keep_scale = true; soft.vertex_color_use_as_albedo = false; soft.cull_mode = BaseMaterial3D.CULL_DISABLED

func light_here() -> Color:
	var e := World.it.evening; return Color(0.95, 0.82, 0.74).lerp(Color(0.16, 0.19, 0.3), smoothstep(0.35, 0.95, e))

static func mote(p: Vector3, v: Vector3, size: float, c: Color, life: float, grav := 0.0, grow := 1.0) -> void:
	if it == null or it.bits.size() > 160: return
	var m := MeshInstance3D.new(); m.mesh = it.quad; var mat: StandardMaterial3D = it.soft.duplicate(); mat.albedo_color = c; m.material_override = mat
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; it.add_child(m); m.global_position = p; m.scale = Vector3.ONE * size; it.bits.append([m, v, grav, 0.0, life, grow, c.a])

static func smoke(p: Vector3, dir: Vector3) -> void:
	if it == null: return
	mote(p, dir * 0.4, 0.34, Color(1.0, 0.75, 0.35, 0.95), 0.06)
	for i in 6: mote(p + dir * 0.04 * i, dir * randf_range(0.3, 1.6) + Vector3(randf_range(-.2, .2), randf_range(0.05, 0.4), randf_range(-.2, .2)), randf_range(0.08, 0.16), it.light_here() * Color(1, 1, 1, 0.34), randf_range(0.7, 1.5), -0.1, 5.0)

static func puff(p: Vector3, n: Vector3, c := Color(0.75, 0.68, 0.56, 0.6)) -> void:
	if it == null: return
	for i in 7: mote(p + n * 0.05, n * randf_range(0.4, 2.4) + Vector3(randf_range(-.8, .8), randf_range(0.0, 1.0), randf_range(-.8, .8)), randf_range(0.05, 0.14), c * it.light_here(), randf_range(0.4, 0.9), 2.4, 3.0)

## Steam out of a broken joint, for as long as it lasts.
static func jet(on: Node3D) -> CPUParticles3D:
	var j := CPUParticles3D.new(); var m: StandardMaterial3D = it.soft.duplicate(); m.vertex_color_use_as_albedo = true; m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	var q := QuadMesh.new(); q.material = m; j.mesh = q; j.amount = 44; j.lifetime = 1.1; j.randomness = 0.3; j.local_coords = false; j.spread = 9.0; j.gravity = Vector3(0.5, 0.9, 0.0); j.damping_min = 2.0; j.damping_max = 4.0
	var c := Curve.new(); c.max_value = 1.0; c.add_point(Vector2(0, 0.10)); c.add_point(Vector2(0.3, 0.45)); c.add_point(Vector2(1, 1.0)); j.scale_amount_curve = c; j.scale_amount_min = 0.7; j.scale_amount_max = 1.2
	var g := Gradient.new(); g.set_color(0, Color.WHITE); g.set_color(1, Color(1, 1, 1, 0)); j.color_ramp = g; j.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; on.add_child(j); return j

static func flakes(p: Vector3, n: Vector3) -> void:
	if it: for i in 9: mote(p, n * randf_range(0.4, 2.2) + Vector3(randf_range(-1, 1), randf_range(0.2, 2.0), randf_range(-1, 1)), randf_range(0.03, 0.07), Color(0.92, 0.84, 0.70, 1.0) * it.light_here(), randf_range(0.7, 1.2), 7.0)

## A ring that opens on the water.
static func ring(p: Vector3, size := 1.0) -> void:
	if it == null or it.bits.size() > 160: return
	if it.hoop == null:
		var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
		for y in 64: for x in 64: var r := Vector2(x - 31.5, y - 31.5).length() / 31.5; img.set_pixel(x, y, Color(1, 1, 1, exp(-pow((r - 0.86) / 0.06, 2.0)) + 0.5 * exp(-pow((r - 0.62) / 0.05, 2.0))))
		img.generate_mipmaps(); it.hoop = StandardMaterial3D.new(); it.hoop.albedo_texture = ImageTexture.create_from_image(img); it.hoop.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; it.hoop.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; it.hoop.render_priority = 3; it.flat.size = Vector2.ONE
	var m := MeshInstance3D.new(); m.mesh = it.flat; var mat: StandardMaterial3D = it.hoop.duplicate(); mat.albedo_color = it.light_here() * Color(1, 1, 1, 0.35); m.material_override = mat; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	it.add_child(m); m.global_position = p + Vector3.UP * 0.012; m.scale = Vector3.ONE * 0.08 * size; it.bits.append([m, Vector3.ZERO, 0.0, 0.0, 1.1, 4.5 * size, 0.35])

static func splash(p: Vector3, size := 1.0) -> void:
	if it == null: return
	ring(Vector3(p.x, World.it.water, p.z), size)
	for i in 9: mote(p, Vector3(randf_range(-1, 1), randf_range(1.5, 3.4), randf_range(-1, 1)) * sqrt(size), randf_range(0.05, 0.13) * size, it.light_here() * Color(1, 1, 1, 0.55), randf_range(0.4, 0.8), 9.0, 2.0)

static func spark(p: Vector3, n: Vector3) -> void:
	for i in 9: mote(p, n * randf_range(1, 4) + Vector3(randf_range(-2, 2), randf_range(-1, 3), randf_range(-2, 2)), 0.035, Color(1.0, 0.75, 0.35, 1), randf_range(0.2, 0.5), 9.0)

static func tracer(a: Vector3, b: Vector3) -> void:
	if it == null: return
	var m := MeshInstance3D.new(); var c := CylinderMesh.new(); c.top_radius = 0.006; c.bottom_radius = 0.006; c.height = 1.0; c.radial_segments = 5; m.mesh = c
	if it.line == null: it.line = StandardMaterial3D.new(); it.line.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; it.line.albedo_color = Color(1, 0.85, 0.55, 0.5); it.line.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA          # one is kept, or its shader is made again at every shot
	var s: StandardMaterial3D = it.line.duplicate(); m.material_override = s
	it.add_child(m); var d := b - a; m.global_transform = Transform3D(Basis(Quaternion(Vector3.UP, d.normalized())) * Basis.from_scale(Vector3(1, d.length(), 1)), (a + b) * 0.5)
	var t := it.create_tween(); t.tween_property(s, "albedo_color:a", 0.0, 0.12); t.tween_callback(m.queue_free)

## What is left of a bottle.
static func shards(part: String, p: Vector3, v: Vector3) -> void:
	if it == null: return
	for i in 9:
		var m := World.thing(part, it); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; m.global_transform = Transform3D(Basis.from_euler(Vector3(randf() * TAU, randf() * TAU, randf() * TAU)) * Basis.from_scale(Vector3.ONE * randf_range(0.5, 1.5)), p + Vector3(randf_range(-0.03, 0.03), randf_range(-0.03, 0.06), randf_range(-0.03, 0.03)))
		it.bits.append([m, v * randf_range(0.05, 0.3) + Vector3(randf_range(-1.3, 1.3), randf_range(0.4, 2.2), randf_range(-1.3, 1.3)), 9.8, 0.0, randf_range(9.0, 14.0), 0.0, -1.0, World.it.ground(p + Vector3.DOWN * 1.45).y + 0.004])

static func casing(g: Transform3D, v: Vector3) -> void:
	if it == null: return
	var m := World.thing("casing", it); m.global_transform = g; it.bits.append([m, v, 9.8, 0.0, 1.4, 0.0, -1.0]); var y := World.it.ground(g.origin).y; var wet := World.it.water > y + 0.02 and not Main.it.boat.holds(g.origin); it.bits[-1].append(-99.0 if wet else y + 0.006); it.bits[-1][4] = 1.4 if wet or Main.it.boat.aboard and absf(Main.it.boat.speed) > 0.05 else 9.0; Sound.after(randf_range(0.55, 0.8), "dip" if wet else "casing", g.origin - Vector3.UP, -14 if wet else -6, 1.8 if wet else 1.0)          # when it lands

func _process(d: float) -> void:
	for i in range(bits.size() - 1, -1, -1):
		var b: Array = bits[i]; b[3] += d; var m: MeshInstance3D = b[0]
		if b[3] > b[4]: m.queue_free(); bits.remove_at(i); continue
		b[1].y -= b[2] * d; m.position += b[1] * d
		if b[6] >= 0.0: m.scale += Vector3.ONE * d * b[5] * 0.12; (m.material_override as StandardMaterial3D).albedo_color.a = b[6] * (1.0 - b[3] / b[4]); b[1] *= 1.0 - d * 1.5
		elif b.size() > 7 and m.position.y < b[7]: m.position.y = b[7]; b[1] = Vector3(b[1].x * 0.4, -b[1].y * 0.3, b[1].z * 0.4); if b[1].y < 0.4: b[1] = Vector3.ZERO; b[2] = 0.0; m.rotation = Vector3(0, m.rotation.y, 0); b[7] = -INF          # it rings, hops, and lies there
		elif b[1] != Vector3.ZERO: m.rotate_x(d * 14.0)
