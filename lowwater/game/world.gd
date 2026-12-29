class_name World extends Node3D
## The town, the lake, the light. Everything here is a function of two numbers:
## how late it is (`evening`, 0 gold to 1 night) and where the water stands.

const FULL := 0.0
const LOW := -27.4

var marks: Dictionary
var stuff: PackedInt32Array             # what is wood, iron, cloth or glass (tools/stuff.py)
var things: Dictionary                # what tools/things.py says about the models: how the glove hangs on its bones
var air: Image; var eyes := 1.0     # baked light in the air, and how far your eyes have opened
const EYES := 13.0
static var glows := {}                            # plain materials that shine, and how bright each is by day
var marks_y := -17.5              # where the boat comes to rest
# street height -> what its pools can see
const POOLS := {-17.5: ["lite_square"], -21.5: ["lite_square", "lite_low"], -25.0: ["lite_square", "lite_low"], -10.5: ["lite_low", "lite_square"]}

var evening := 0.0
var water := FULL
var wet := FULL
var sun: DirectionalLight3D; var sun_power := 1.0
var env: Environment
var lake: MeshInstance3D
var paint: ShaderMaterial
var rings: Array[ShaderMaterial] = []          # the same paint, to be drawn sooner or later: what is near first, or all that it hides is painted for nothing
var mirror: ShaderMaterial
var depth: ShaderMaterial
var mirrored: Array[MeshInstance3D] = []
var globe: ShaderMaterial
var held: ShaderMaterial
var pool_mat: ShaderMaterial
var town: Array[MeshInstance3D] = []
var pooled := []

# keys: evening -> colours (linear)
const KEYS := [
	[0.00, {zen = Color(0.10, 0.25, 0.46), mid = Color(0.42, 0.48, 0.56), hor = Color(0.98, 0.66, 0.40), glow = Color(1.10, 0.50, 0.17), cloud = Color(0.44, 0.36, 0.46), amb = Color(0.44, 0.53, 0.72), bounce = Color(1.25, 0.72, 0.38), sun = Color(1.0, 0.66, 0.36), deep = Color(0.010, 0.085, 0.095), power = 3.4, elev = 15.0, night = 0.0, mist = 0.35}],
	[0.45, {zen = Color(0.10, 0.13, 0.34), mid = Color(0.42, 0.28, 0.45), hor = Color(0.95, 0.42, 0.30), glow = Color(1.15, 0.30, 0.12), cloud = Color(0.33, 0.20, 0.36), amb = Color(0.42, 0.37, 0.58), bounce = Color(0.95, 0.38, 0.24), sun = Color(1.0, 0.40, 0.20), deep = Color(0.012, 0.050, 0.075), power = 2.1, elev = 7.0, night = 0.0, mist = 0.6}],
	[0.64, {zen = Color(0.052, 0.080, 0.215), mid = Color(0.215, 0.180, 0.345), hor = Color(0.74, 0.34, 0.31), glow = Color(0.95, 0.23, 0.12), cloud = Color(0.18, 0.12, 0.24), amb = Color(0.23, 0.23, 0.42), bounce = Color(0.42, 0.18, 0.14), sun = Color(0.95, 0.30, 0.16), deep = Color(0.008, 0.034, 0.056), power = 0.62, elev = 1.6, night = 0.0, mist = 0.74}],
	[0.72, {zen = Color(0.030, 0.050, 0.150), mid = Color(0.12, 0.13, 0.29), hor = Color(0.46, 0.26, 0.33), glow = Color(0.45, 0.13, 0.12), cloud = Color(0.09, 0.08, 0.17), amb = Color(0.13, 0.16, 0.33), bounce = Color(0.10, 0.06, 0.08), sun = Color(0.5, 0.25, 0.3), deep = Color(0.006, 0.025, 0.045), power = 0.0, elev = -1.6, night = 0.10, mist = 0.8}],
	[1.00, {zen = Color(0.010, 0.020, 0.062), mid = Color(0.032, 0.055, 0.125), hor = Color(0.105, 0.130, 0.215), glow = Color(0.055, 0.030, 0.050), cloud = Color(0.022, 0.030, 0.062), amb = Color(0.060, 0.090, 0.190), bounce = Color(0.0, 0.0, 0.0), sun = Color(0.45, 0.6, 1.0), deep = Color(0.002, 0.010, 0.022), power = 0.0, elev = -8.0, night = 1.0, mist = 0.9}],
]

## No two evenings alike: what each does to the colours above. cloudy: how much more of the sky they cover. The first is the plain one, for whoever sees all this for the first time.
const SKIES := [
	{},
	{zen = Color(0.62, 1.10, 1.30), mid = Color(0.62, 1.08, 1.32), hor = Color(1.02, 1.06, 0.92), glow = Color(0.95, 1.10, 0.9), cloud = Color(1.1, 1.1, 1.05), amb = Color(0.86, 1.04, 1.12), power = 1.15, mist = -0.2, cloudy = -0.13},                       # washed clean
	{zen = Color(1.7, 1.15, 0.90), mid = Color(1.0, 0.98, 0.94), hor = Color(0.66, 0.86, 1.06), glow = Color(0.50, 0.70, 0.9), cloud = Color(1.2, 1.25, 1.2), amb = Color(1.12, 1.12, 1.06), sun = Color(1.0, 1.08, 1.2), power = 0.55, mist = 0.5, haze = 1.0, cloudy = -0.05},      # mist off the water
	{zen = Color(0.60, 0.56, 0.62), mid = Color(0.50, 0.48, 0.60), hor = Color(0.86, 0.74, 0.70), glow = Color(1.25, 0.95, 0.8), cloud = Color(0.40, 0.42, 0.55), amb = Color(0.82, 0.84, 0.92), power = 0.95, mist = 0.1, cloudy = 0.20},      # a lid of cloud, and the sun coming in under it
	{zen = Color(1.3, 0.72, 0.9), mid = Color(1.38, 0.62, 0.74), hor = Color(1.08, 0.66, 0.60), glow = Color(1.30, 0.62, 0.62), cloud = Color(1.45, 0.62, 0.70), amb = Color(1.10, 0.88, 0.94), bounce = Color(1.08, 0.86, 0.80), sun = Color(1.0, 0.76, 0.68), power = 1.0, mist = 0.0, cloudy = 0.08},      # red
	{zen = Color(0.90, 1.05, 0.98), mid = Color(1.02, 1.06, 0.82), hor = Color(1.02, 1.12, 0.92), glow = Color(1.0, 1.15, 1.0), cloud = Color(1.1, 1.1, 0.9), amb = Color(1.02, 1.03, 0.94), power = 0.88, mist = 0.4, haze = 0.32, cloudy = -0.09},             # golden, and hazy with it
]
var which := 0; var haze := 0.0

static var it: World
const TOWN := 16                  # layers: what of the town shades the lantern, what shades the sun, and the lantern, which shades nothing
const PLAIN := 32
const LANTERN := 64

## A part from tools/things.py, lit by the town around it.
## The wooden block in a cartridge box: as many rounds standing in it as you have, or fifteen.
static func block(box: Node3D) -> MultiMesh:
	var r := MultiMeshInstance3D.new(); var k := MultiMesh.new(); k.transform_format = MultiMesh.TRANSFORM_3D; k.mesh = load("res://build/things.cartridge_head.0.res"); k.instance_count = 15; r.multimesh = k; r.material_override = it.held; r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; box.add_child(r)
	for i in 15: k.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(-0.046 + 0.023 * (i / 3), 0.0505, 0.025 - 0.025 * (i % 3))))
	return k

static func thing(part: String, parent: Node = null, at := Vector3.ZERO) -> MeshInstance3D:
	var m := MeshInstance3D.new(); m.mesh = load("res://build/things.%s.0.res" % part); m.material_override = it.globe if part == "lantern_glass" else it.held; m.name = part
	if part.begins_with("h_") or part in ["boat", "plank", "buoy", "gull", "gull_wing", "gull_sit", "churchbell", "clapper"]: m.set_instance_shader_parameter("close", 0.06)
	if parent: parent.add_child(m); m.position = at
	return m

const SMALL := [12.0, 28.0, 55.0, 0.0, 20.0]        # how far off a 5 cm, a 13 cm and a 35 cm thing are drawn, and furniture indoors

func _init() -> void: name = "World"

func _ready() -> void:
	marks = JSON.parse_string(FileAccess.get_file_as_string("res://build/town.json")); things = JSON.parse_string(FileAccess.get_file_as_string("res://build/things.json")); stuff = FileAccess.get_file_as_bytes("res://build/stuff.bin").to_int32_array()
	paint = ShaderMaterial.new(); paint.shader = load("res://shaders/paint.gdshader")
	for i in 8: var o: ShaderMaterial = paint.duplicate(); o.render_priority = i; rings.append(o)
	globe = ShaderMaterial.new(); globe.shader = load("res://shaders/lampglass.gdshader")
	held = ShaderMaterial.new(); held.shader = load("res://shaders/held.gdshader"); 
	var g: Dictionary = marks.probe; var atlas: Image = load("res://build/probe.res"); air = atlas; var slices: Array[Image] = []; var h := atlas.get_height() / int(g.n[1])
	for i in int(g.n[1]): slices.append(atlas.get_region(Rect2i(0, i * h, atlas.get_width(), h)))
	var vol := ImageTexture3D.new(); vol.create(atlas.get_format(), atlas.get_width(), h, slices.size(), false, slices); held.set_shader_parameter("probe", vol)
	held.set_shader_parameter("probe_lo", Vector3(g.lo[0], g.lo[1], g.lo[2])); held.set_shader_parameter("probe_size", Vector3(g.step[0] * g.n[0], g.step[1] * g.n[1], g.step[2] * g.n[2]))
	var room: Array[Vector4] = [Vector4(1.2, -17.6, 7.35, 4.1), Vector4(-9.6, -17.2, 2.1, 2.1)]; var ends: Array[Vector4] = []; var tall: Array[Vector3] = [Vector3(-17.6, -8.0, 0), Vector3(-17.6, 3.0, 0)]
	for l: Array in marks.lots:
		for k: String in ["school", "bakery", "blue", "apothecary", "mill"]:
			var o: Array = marks.rooms[k]
			if absf(o[0] - l[0]) + absf(o[2] - l[1]) < 0.1: var turned := absf(fmod(l[5], 180.0)) > 45.0; room.append(Vector4(l[0], l[1], (l[4] if turned else l[3]) / 2.0 - 0.35, (l[3] if turned else l[4]) / 2.0 - 0.35)); tall.append(Vector3(l[2] - 0.1, l[2] + (8.7 if k == "mill" else 6.5), 0))
	for i in room.size(): if i != 1: indoors.append(AABB(Vector3(room[i].x - room[i].z, tall[i].x, room[i].y - room[i].w), Vector3(room[i].z * 2.0, tall[i].y - tall[i].x, room[i].w * 2.0)))          # not the tower: that goes up into the belfry
	for r in room:
		var e := Vector4()
		for a in 2:
			var lo: float = g.lo[a * 2]; var st: float = g.step[a * 2]; e[a] = lo + (ceilf((r[a] - r[a + 2] + 0.15 - lo) / st - 0.5) + 0.5) * st; e[a + 2] = lo + (floorf((r[a] + r[a + 2] - 0.15 - lo) / st - 0.5) + 0.5) * st
		ends.append(e)
	for i in tall.size(): tall[i].z = g.lo[1] + (ceilf((tall[i].x + 0.2 - g.lo[1]) / g.step[1] - 0.5) + 0.5) * g.step[1]
	held.set_shader_parameter("room", room); held.set_shader_parameter("room_y", tall); held.set_shader_parameter("room_at", ends)
	it = self
	var pane := ShaderMaterial.new(); pane.shader = load("res://shaders/pane.gdshader")
	for q: Array in marks.get("glazed", []):               # the boathouse has glass you can see out through
		var a: Array[Vector3] = []; for p: Array in q: a.append(Vector3(p[0], p[1], p[2]))
		var g_ := MeshInstance3D.new(); var f := QuadMesh.new(); f.size = Vector2(a[0].distance_to(a[1]), a[0].distance_to(a[3])); g_.mesh = f; g_.material_override = pane; g_.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; g_.visibility_range_end = 60.0; add_child(g_)
		var x_ := a[0].direction_to(a[1]); var y_ := a[0].direction_to(a[3]); g_.transform = Transform3D(Basis(x_, y_, x_.cross(y_)), (a[0] + a[2]) * 0.5)
	mirror = ShaderMaterial.new(); mirror.shader = load("res://shaders/mirror.gdshader"); mirror.render_priority = 2; mirror.set_shader_parameter("depth_only", false); mirror.set_shader_parameter("shade", load("res://build/shade.res"))
	for y: float in STREETS:          # and the sky in the pools, wherever none of the town is
		var o := MeshInstance3D.new(); var f := PlaneMesh.new(); var z: Vector2 = STREETS[y]; f.size = Vector2(84.0, z.y - z.x + 1.0); o.mesh = f; o.position = Vector3(5.5, y + 0.03, (z.x + z.y) * 0.5); o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var s_ := ShaderMaterial.new(); s_.shader = load("res://shaders/poolsky.gdshader"); s_.render_priority = 2; o.material_override = s_; add_child(o)
	depth = ShaderMaterial.new(); depth.shader = load("res://shaders/mirror_depth.gdshader"); depth.render_priority = -1; depth.set_shader_parameter("depth_only", true); depth.next_pass = mirror
	var both := StandardMaterial3D.new(); both.cull_mode = BaseMaterial3D.CULL_DISABLED; both.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; var film := ShaderMaterial.new(); film.shader = load("res://shaders/sits.gdshader"); film.set_shader_parameter("taken", load("res://build/sits.res")); film.render_priority = -2          # before the lake and what is mirrored in it
	for f in ResourceLoader.list_directory("res://build"):
		if f.begins_with("sits.") and f != "sits.res": var q := MeshInstance3D.new(); q.mesh = load("res://build/" + f); q.material_override = film; q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; q.visibility_range_end = 17.0; add_child(q); q.name = f.replace(".", "_"); continue
		if not f.begins_with("town.") or not f.ends_with(".res"): continue
		var r := load("res://build/" + f)
		if r is Shape3D:
			var b := StaticBody3D.new(); var c := CollisionShape3D.new(); c.shape = r; b.add_child(c); b.name = f.replace(".", "_"); add_child(b)
		else:
			var part: String = f.split(".")[1]
			var m := MeshInstance3D.new(); m.mesh = r; m.material_override = rings[6 if part == "ground" else 7 if part == "shore" else 0]; m.name = part; add_child(m, true)
			if part not in ["ground", "shore", "shade"] and not part.begins_with("lite"): town.append(m); hall(r, part)
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if "~" in part: var k := int(part.right(1)); m.visibility_range_end = SMALL[k] + (14.0 if k == 2 else 8.5)       # its middle may be that much further off than its edge
			if part == "meadow": m.visibility_range_end = 95.0; m.visibility_range_end_margin = 6.0
			if part == "shore": m.lod_bias = 0.75          # never closer than the river
			if part.begins_with("cast"):          # the town as plain shapes, seen by the sun alone. Both sides stop light, or it comes in behind a wall
				m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY; m.lod_bias = 1.0 if "~" in part else 0.12; m.material_override = both; m.layers = PLAIN
			if part == "shade": m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY; m.layers = TOWN; m.material_override = both          # as plain, but all of it, for the lantern
			if part.begins_with("lite"):          # the light version of the town: what the pools see
				m.visible = false
				for street in POOLS: if part in POOLS[street] and r.get_aabb().end.y > street + 0.3: pool(r, street)
				var plain := reflect(r); plain.lod_bias = 0.3; plain.name = "lite_%d" % mirrored.size()
			if (r.get_aabb().end.y > 0.1 or part == "ground") and part in ["shore", "civic", "boathouse", "ground"]: var seen := reflect(coarse(r, {shore = 0.22, civic = 0.021, boathouse = 0.011, ground = 0.21 if r.get_aabb().end.y > 0.1 else 0.5}[part])); seen.set_instance_shader_parameter("front", 1.03)          # where the plain town stands in the same place, this is the one you see
	for q: Array in [[93.5, 0.0, 1.0, 230.0], [-93.5, 0.0, 1.0, 230.0], [0.0, 88.5, 190.0, 1.0], [0.0, -123.5, 190.0, 1.0]]:          # past here the hills are only to look at. Nothing but you is stopped
		var b := StaticBody3D.new(); b.collision_layer = Boat.RAIL; b.collision_mask = 0; var c := CollisionShape3D.new(); var x := BoxShape3D.new(); x.size = Vector3(q[2], 90.0, q[3]); c.shape = x; b.add_child(c); b.position = Vector3(q[0], 0, q[1]); add_child(b)
	sun = DirectionalLight3D.new(); sun.shadow_enabled = true; sun.shadow_caster_mask = 0xFFFFF & ~(TOWN | LANTERN)
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 130.0; sun.directional_shadow_split_1 = 0.07; sun.directional_shadow_blend_splits = true          # or a line goes over the street as you turn your head
	add_child(sun); sun.shadow_blur = 1.0; sun.shadow_normal_bias = 3.0; sun.shadow_bias = 0.045          # any less and a low sun stripes every board and page with its own shadow; it's the short first split that keeps shadows at the feet that cast them
	env = Environment.new(); env.background_mode = Environment.BG_SKY; env.sky = Sky.new()
	env.sky.radiance_size = Sky.RADIANCE_SIZE_32; env.sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	var sm := ShaderMaterial.new(); sm.shader = load("res://shaders/sky.gdshader"); env.sky.sky_material = sm
	env.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED; env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC; env.tonemap_white = 2.6; env.tonemap_exposure = 1.0
	env.glow_enabled = true; env.glow_intensity = 0.5; env.glow_bloom = 0.04; env.glow_hdr_threshold = 1.1
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)
	lake = MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(1800, 1800); lake.mesh = pm
	var wm := ShaderMaterial.new(); wm.shader = load("res://shaders/water.gdshader"); lake.material_override = wm
	lake.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(lake); set_evening(0.0); set_water(FULL)

# How much baked light there is in the air at a point.
func lit(at: Vector3) -> float:
	var g: Dictionary = marks.probe; var q := (at - Vector3(g.lo[0], g.lo[1], g.lo[2])) / Vector3(g.step[0], g.step[1], g.step[2]) - Vector3.ONE * 0.5; var s := 0.0
	if not (q.x > 0 and q.y > 0 and q.z > 0 and q.x < g.n[0] - 1 and q.y < g.n[1] - 1 and q.z < g.n[2] - 1): return 1.0
	var b := Vector3i(q.floor()); var f := q - Vector3(b)
	for i in 8:
		var o := Vector3i(i & 1, (i >> 1) & 1, i >> 2); var c := air.get_pixel(b.x + o.x, (b.y + o.y) * int(g.n[2]) + b.z + o.z); var w := (f.x if o.x else 1.0 - f.x) * (f.y if o.y else 1.0 - f.y) * (f.z if o.z else 1.0 - f.z)
		s += (c.r * c.r + 0.5 * c.g * c.g + c.b * c.b) * w
	return s

# How much of the sky can be seen from here, 0 to 1. The baked air is too coarse to ask: beside a wall it mixes in the far side.
var squint := 1.0; var sky := 1.0; var indoors: Array[AABB] = []
func sky_seen(at: Vector3, turn: int) -> float:
	var space := get_world_3d().direct_space_state; var n := 0
	for i in 24:
		var y := -0.12 + 1.12 * (float(i) + 0.5) / 24.0; var a := float(i) * 2.39996 + float(turn % 5) * 0.5; var r := sqrt(1.0 - y * y)
		if space.intersect_ray(PhysicsRayQueryParameters3D.create(at, at + Vector3(r * cos(a), y, r * sin(a)) * 30.0, 1)).is_empty(): n += 1
	return float(n) / 24.0

# Eyes get used to the dark: how open to the sky is it here?
func adapt(at: Vector3, dt: float, facing := Vector3.ZERO) -> void:
	if dt <= 0.0: sky = 0.0; for k in 5: sky += sky_seen(at, k) / 5.0
	else: sky = lerpf(sky, sky_seen(at, Engine.get_process_frames()), 1.0 - exp(-dt * 9.0))          # a few looks a frame, evened out over the next ones
	if absf(at.x + 9.6) < 3.4 and absf(at.z + 17.2) < 3.4: sky = maxf(sky, 0.3 * smoothstep(-0.6, 0.7, at.y))          # up among the bells: the piers hide the sky from most places, and yet it's all light
	var room := AABB()
	for r in indoors: if r.has_point(at): room = r
	var open := minf(sky, 0.1) if room.size.x > 0.0 else sky; var inside := open < 0.12;          # the church has holes in its roof
	var s := minf(lit(at), 0.05 + open * 1.5) if open < 0.3 else lit(at)
	s = maxf(s, 0.5 * smoothstep(0.13, 0.28, open))          # a belfry has a roof, but it's no cellar
	if absf(at.x) < 4.0 and at.y > 1.1 and at.z > -95.5 and at.z < -88.5: s = maxf(s, 0.31)          # nor has the boathouse a fourth wall
	if s < 0.31 and room.size.x == 0.0 and open > 0.04:          # between two houses, or under an eave, there is little of the sky, but it is right overhead
		for q: Vector3 in [Vector3.UP, Vector3(0.6, 1, 0), Vector3(-0.6, 1, 0), Vector3(0, 1, 0.6), Vector3(0, 1, -0.6)]:
			if get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(at, at + q * 30.0, 1)).is_empty(): s = 0.31; break
	if facing != Vector3.ZERO:                             # looking out from under a roof, it is the brightness out there that counts
		var side := facing.cross(Vector3.UP).normalized(); var rise := side.cross(facing); var space := get_world_3d().direct_space_state; var out := 0.0; var glare := 0.0; var sunny := 0.0; var to_sun := sun.global_basis.z
		for q: Vector2 in [Vector2.ZERO, Vector2(-0.30, 0.04), Vector2(0.30, 0.04), Vector2(-0.14, 0.18), Vector2(0.14, 0.18), Vector2(-0.14, -0.14), Vector2(0.14, -0.14)]:       # most of the view, not one pane of a window across the room
			var to := (facing + side * q.x + rise * q.y).normalized(); var h := space.intersect_ray(PhysicsRayQueryParameters3D.create(at, at + to * 14.0, 1)); var far := 14.0 if h.is_empty() else at.distance_to(h.position) - 2.4       # light leaks through walls in the baked air, so keep clear of them
			if inside and to_sun.y > 0.0 and not h.is_empty() and h.normal.dot(to_sun) > 0.05 and space.intersect_ray(PhysicsRayQueryParameters3D.create(h.position + h.normal * 0.05, h.position + to_sun * 60.0, 1)).is_empty(): sunny += 1.0 / 7.0
			if far > (11.0 if inside else 6.5) or far > 1.0 and not room.has_point(h.position) and (space.intersect_ray(PhysicsRayQueryParameters3D.create(h.position + h.normal * 0.3, h.position + h.normal * 0.3 + Vector3.UP * 30.0, 1)).is_empty() or space.intersect_ray(PhysicsRayQueryParameters3D.create(at + to * far * 0.7, at + to * far * 0.7 + Vector3.UP * 30.0, 1)).is_empty()):
				out += 1.0 / 7.0
				for k: float in [0.35, 0.7, 1.0]: glare = maxf(glare, lit(at + to * far * k) * 0.62)
		s = lerpf(s, maxf(s, glare), smoothstep(0.40, 0.75, out))
		s = lerpf(s, maxf(s, 0.34), smoothstep(0.08, 0.45, sunny) * smoothstep(0.62, 0.40, evening))          # and in a room with the sun lying in it, that
	var want := lerpf(EYES, 1.0, smoothstep(0.02, 0.34, s))
	eyes = want if dt <= 0.0 else lerpf(eyes, want, 1.0 - exp(-dt * (1.1 if want > eyes else 3.8))); RenderingServer.global_shader_parameter_set("g_eyes", eyes); var out := pow(eyes, 0.55); RenderingServer.global_shader_parameter_set("g_out", out); sun.light_energy = sun_power * out          # what's outside brightens less, or a window is a white hole
	for m: StandardMaterial3D in glows: m.albedo_color.a = glows[m] * out
	var flame := Main.it.lamp.global_position if Main.it.lamp.is_inside_tree() else Vector3.ZERO; RenderingServer.global_shader_parameter_set("g_flame", Vector4(flame.x, flame.y, flame.z, float(Main.it.lamp.visible) * (1.0 + Main.it.lamp.light_energy)))
	var near := 0.7          # held up to a wall it would burn a white hole in it: eyes draw in
	if Main.it.lamp.visible: for q: Vector3 in [Vector3.LEFT, Vector3.RIGHT, Vector3.FORWARD, Vector3.BACK, Vector3.UP, Vector3.DOWN]: var h := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(flame, flame + q * 0.7, 1)); if h: near = minf(near, flame.distance_to(h.position))
	squint = lerpf(squint, maxf(near / 0.7, 0.28), 1.0 if dt <= 0.0 else 1.0 - exp(-dt * 7.0)); Main.it.lamp.light_energy = 1.55 * squint * maxf(minf(eyes, 1.9), 1.0 + 1.2 * smoothstep(0.62, 0.95, evening))            # the lantern shouldn't dazzle eyes that are used to the dark

## One of a mesh's plainer versions, for good: the engine never picks one while you stand on it.
static func coarse(m: ArrayMesh, off: float) -> ArrayMesh:
	var s := RenderingServer.mesh_get_surface(m.get_rid(), 0); var best := PackedByteArray()
	for q: Dictionary in s.get("lods", []): if q.edge_length <= off: best = q.index_data
	if best.is_empty(): return m
	var i := PackedInt32Array(); var wide: bool = s.vertex_count > 65536; i.resize(best.size() / (4 if wide else 2)); for k in i.size(): i[k] = best.decode_u32(k * 4) if wide else best.decode_u16(k * 2)
	var a := m.surface_get_arrays(0); a[Mesh.ARRAY_INDEX] = i; var c := ArrayMesh.new(); c.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); return c

func doubled(b: AABB, y: float) -> AABB: return b.expand(Vector3(b.position.x, 2.0 * y - b.end.y, b.position.z))          # a thing and its reflection. Not a margin all round: that brings it nearer, and it's drawn as if you stood in it
func reflect(m: Mesh, at: Node3D = null) -> MeshInstance3D:
	var r := MeshInstance3D.new(); r.mesh = m; r.material_override = depth; r.lod_bias = 0.8          # there are ripples on it
	r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; r.custom_aabb = doubled(m.get_aabb(), -30.0)
	(at if at else self).add_child(r); mirrored.append(r)
	return r

func pool(m: Mesh, street: float) -> void:
	if pool_mat == null:
		var b: ShaderMaterial = mirror.duplicate(); b.set_shader_parameter("pools", true)
		pool_mat = depth.duplicate(); pool_mat.render_priority = 1; pool_mat.set_shader_parameter("pools", true); pool_mat.next_pass = b
	var r := MeshInstance3D.new(); r.mesh = m; r.material_override = pool_mat; r.lod_bias = 0.4; r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; r.custom_aabb = doubled(m.get_aabb(), street - 0.1)
	add_child(r); r.set_instance_shader_parameter("level", street + 0.05); pooled.append([r, street])

## A flooded room has itself in its water, not the sky. In all it has, and only while you are in it or at its door.
var halls := []
func hall(m: Mesh, part: String) -> void: for r in indoors: if not part.begins_with("cast") and r.grow(0.4).intersects(m.get_aabb()) and m.get_aabb().size.length() < 40.0: var q := reflect(m); mirrored.pop_back(); q.visible = false; q.lod_bias = 1.0; q.set_instance_shader_parameter("front", 1.04); q.set_instance_shader_parameter("flooded", 1.0); halls.append([q, r]); break
## The same for something that moves: its parts, each mirrored in whatever street it stands on. Say where it is, and they show or don't.
func dip(parts: Array) -> Array:
	var out := []
	for p: MeshInstance3D in parts: var r := MeshInstance3D.new(); r.mesh = p.mesh; r.material_override = pool_mat; r.lod_bias = 0.4; r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; r.extra_cull_margin = 14.0; r.visible = false; p.add_child(r); out.append(r)
	return out
func dipped(parts: Array, foot: Vector3, eye: Vector3) -> void:
	var on := INF
	for s in POOLS: if absf(foot.y - s) < 0.5 and water < s and eye.y > s and Vector2(eye.x - foot.x, eye.z - foot.z).length() < 26.0: on = s
	for r in parts: r.visible = is_finite(on); if r.visible: r.set_instance_shader_parameter("level", on + 0.05)

const STREETS := {-17.5: Vector2(-22.9, 16.6), -21.5: Vector2(16.6, 35.6), -25.0: Vector2(35.6, 51.0), -10.5: Vector2(-59.0, -36.5)}          # as in mirror.gdshader
func lands(b: AABB, level: float, eye: Vector3) -> bool:          # does its reflection fall on the street at all? You see it part of the way towards it: less, the taller it stands
	var he := eye.y - level; var a := he / (he + maxf(b.end.y - level, 0.0)); var c := he / (he + maxf(b.position.y - level, 0.0)); var lo := Vector2.INF; var hi := -Vector2.INF
	for i in 8:
		var q := b.get_endpoint(i); var s := Vector2(eye.x, eye.z).lerp(Vector2(q.x, q.z), a if i & 1 else c); lo = lo.min(s); hi = hi.max(s)
		s = Vector2(eye.x, eye.z).lerp(Vector2(q.x, q.z), c if i & 1 else a); lo = lo.min(s); hi = hi.max(s)
	return hi.x > -36.0 and lo.x < 47.0 and hi.y > STREETS[level].x and lo.y < STREETS[level].y

func set_water(y: float) -> void:
	water = y; wet = maxf(wet, y); lake.position.y = y
	for q in mirrored:
		if q.get_parent() != self: continue
		var b := q.get_aabb(); var plain := q.name.begins_with("lite")                 # falling, the whole town, plainly, and the tower and the shore as they are. Down, only what the river sees. None of it comes or goes at a stroke
		var there := 1.0 if b.end.z > (47.0 if plain else 56.0 if b.end.y < 0.1 else 90.0) or b.end.x > 200.0 else smoothstep(-21.45, -20.2, y)
		if plain: there *= smoothstep(-1.2, -3.2, y)
		q.visible = there > 0.0 and b.end.y > y + 0.3
		if q.get_meta("there", 1.0) != there: q.set_meta("there", there); q.set_instance_shader_parameter("there", there)
	RenderingServer.global_shader_parameter_set("g_water", y); RenderingServer.global_shader_parameter_set("g_wet", wet)

func drown(eye: Vector3) -> void:       # looking along the lake you see the sky in it, not the streets below: don't draw them
	var up := maxf(eye.y - water, 0.0); for h: Array in halls: h[0].visible = up > 0.0 and water > h[1].position.y + 0.1 and h[1].grow(2.5).has_point(eye) and h[0].mesh.get_aabb().end.y > water
	for p in pooled: p[0].visible = water < p[1] and eye.y > p[1] and lands(p[0].mesh.get_aabb(), p[1], eye)          # a pool overhead can't be seen, nor what it would mirror
	for m in town:
		var b := m.get_aabb(); var p := Vector2(clampf(eye.x, b.position.x, b.end.x) - eye.x, clampf(eye.z, b.position.z, b.end.z) - eye.z)
		m.visible = b.end.y > water - 0.05 or p.length() < 18.0 + up * 8.0
		if m.layers == 1: var o := rings[clampi(int(p.length() / 10.0), 0, 5)]; if m.material_override != o: m.material_override = o

func set_wet(y: float) -> void:
	wet = y; RenderingServer.global_shader_parameter_set("g_wet", y)

func set_evening(e: float) -> void:
	evening = clampf(e, 0, 1)
	var a: Array = KEYS[0]; var b: Array = KEYS[-1]
	for i in KEYS.size() - 1:
		if evening >= KEYS[i][0]: a = KEYS[i]; b = KEYS[i + 1]
	var t := clampf((evening - float(a[0])) / maxf(float(b[0]) - float(a[0]), 0.001), 0, 1)
	var k := {}
	for q in a[1]: k[q] = lerp(a[1][q], b[1][q], t)
	var s: Dictionary = SKIES[which % SKIES.size()]; var f := 1.0 - 0.6 * float(k.night)          # the dark evens them out
	for q in s:
		if q == "mist": k[q] += s[q] * f
		elif q == "power": k[q] *= lerpf(1.0, s[q], f)
		elif k.has(q): k[q] *= Color.WHITE.lerp(s[q], f)
	RenderingServer.global_shader_parameter_set("g_cloudy", float(s.get("cloudy", 0.0))); haze = s.get("haze", 0.0); RenderingServer.global_shader_parameter_set("g_haze", haze)
	for q in ["zen", "mid", "hor", "glow", "cloud", "amb", "bounce", "deep"]:
		RenderingServer.global_shader_parameter_set("g_" + q, Vector3(k[q].r, k[q].g, k[q].b))
	var el := deg_to_rad(float(k.elev)); var h := Vector2(-0.88, 0.39).normalized().rotated(-deg_to_rad(maxf(float(k.elev), 0.0))) * cos(el)          # it comes down sideways, from the south
	var d := Vector3(h.x, sin(el), h.y)
	RenderingServer.global_shader_parameter_set("g_sun", d); RenderingServer.global_shader_parameter_set("g_night", float(k.night))
	RenderingServer.global_shader_parameter_set("g_mist", float(k.mist))
	sun.look_at_from_position(d * 100.0, Vector3.ZERO); sun.light_color = (k.sun as Color).linear_to_srgb(); sun_power = k.power * smoothstep(-0.1, 0.8, float(k.elev)); RenderingServer.global_shader_parameter_set("g_sunlight", Vector3(k.sun.r, k.sun.g, k.sun.b) * sun_power); sun.light_energy = sun_power * pow(eyes, 0.55); sun.visible = sun_power > 0.02

## What the town is made of just there: 0 wood, 1 iron, 2 cloth or rope, 3 glass, -1 stone, or nothing known.
func made(p: Vector3) -> int:
	for o: Vector3 in [Vector3.ZERO, Vector3.UP, Vector3.DOWN, Vector3.LEFT, Vector3.RIGHT, Vector3.FORWARD, Vector3.BACK]:
		var q := Vector3i((p + o * 0.05 + Vector3(60, 30, 105)) / 0.16); var k := ((q.x * 1044 + q.z) * 300 + q.y) * 8; var i := stuff.bsearch(k)
		if i < stuff.size() and stuff[i] >> 3 == k >> 3: return stuff[i] & 7
	return -1

func ground(p: Vector3) -> Vector3:
	var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 1.5, p + Vector3.DOWN * 40, 1)      # the world only, not whoever is standing there
	var r := get_world_3d().direct_space_state.intersect_ray(q)
	return r.position if r else p
