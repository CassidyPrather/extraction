class_name Item extends RigidBody3D
## Something you can pick up. Origin is where the palm closes round it.
var part := ""
var title := ""
var hand: Hand = null
var where := ""                 # "", "hand", "bag", "holster", "shelf", "creel", "belt"
var still := 0.0                       # how long it has lain on the boat's boards
var hold := Transform3D.IDENTITY    # the item in the hand's holding frame
var reach := 0.15               # how near a hand has to be
var heavy := false              # won't go in the bag
var soft := "wood"              # what it sounds like landing
var mesh: MeshInstance3D
var tri: TriangleMesh                # what fingers feel, in centimetres: in metres the engine takes a small triangle for nothing at all
static var felt := {}
var home := Transform3D.IDENTITY    # where it was, for putting back
var vel_was := Vector3.ZERO
var mid := Vector3.ZERO; var half := 0.1; var pts := PackedVector3Array()          # its middle, and the points it can rest on
const FLOATS := ["tin", "clock", "bottle", "flask", "balsam", "spoon", "redball", "yacht"]          # a shut box, a case of thin wood
var above := false                    # the water, just now
var extras: Array[MeshInstance3D] = []

static func make(p: String, m := 0.4) -> Item: var i := Item.new(); i.build(p, m); return i

func build(p: String, m: float) -> void:
	part = p; name = p; mass = m; add_to_group("items"); collision_layer = 2; collision_mask = 1 | 2; contact_monitor = true; max_contacts_reported = 4
	continuous_cd = true; linear_damp = 0.4; angular_damp = 1.5; can_sleep = true
	if p == "": return
	mesh = World.thing(p, self); var b := mesh.mesh.get_aabb(); tri = skin(p)
	var c := CollisionShape3D.new(); mid = b.get_center(); half = b.size.y * 0.5; c.shape = hull(p); add_child(c)
	if c.shape == null: var s := BoxShape3D.new(); s.size = b.size.max(Vector3.ONE * 0.03); c.shape = s; c.position = mid; for k in 8: pts.append(b.get_endpoint(k))
	else: pts = (c.shape as ConvexPolygonShape3D).points
	body_entered.connect(func(_o: Node) -> void: if vel_was.length() > 0.8: Sound.at(soft, global_position, clampf(linear_to_db(vel_was.length() / 5.0) - 4.0, -20, -4) - (14.0 if global_position.y < World.it.water - 0.1 and not Main.it.boat.aboard else 0.0)))

var dry := Vector3.INF          # where its middle was

func _physics_process(_d: float) -> void:
	if freeze: dry = Vector3.INF
	elif not sleeping:          # once in a hundred falls a thin floor lets a thin thing through: its middle never crosses anything
		var w := to_global(mid); if dry != Vector3.INF and dry.distance_squared_to(w) < 1.0 and get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(dry, w, 1)): w = dry + Vector3.UP * 0.004; global_position += w - to_global(mid); linear_velocity = -linear_velocity * 0.2
		dry = w
	vel_was = linear_velocity; var over := global_position.y - World.it.water; var fell := over < 0.0 and above; above = over > 0.05 or above and over >= 0.0
	if fell and where == "" and not freeze and vel_was.y < -0.8: Sound.at("dip" if mass < 2.0 else "splash", global_position, clampf(linear_to_db(-vel_was.y / 5.0), -14, 0), 1.0, 5); Fx.splash(global_position, clampf(mass, 0.3, 1.2))
	var k := 0.0 if freeze or Main.it.boat.holds(global_position) else clampf(0.5 - (to_global(mid).y - World.it.water) / (2.0 * half), 0.0, 1.0)          # how much of it is under
	if k > 0.0 or gravity_scale < 1.0:
		var light := part in FLOATS; gravity_scale = 1.0 - k * (1.7 if light else 0.2); linear_damp = 0.4 + k * (3.0 if light else 4.5); angular_damp = 1.5 + 3.0 * k; if light and k > 0.0: sleeping = false

static func skin(p: String) -> TriangleMesh:
	if not felt.has(p):
		var f := (load("res://build/things.%s.0.res" % p) as Mesh).get_faces(); for i in f.size(): f[i] *= 100.0
		felt[p] = TriangleMesh.new(); felt[p].create_from_faces(f)
	return felt[p]

static func hull(p: String) -> ConvexPolygonShape3D:
	if not World.it.things.hulls.has(p): return null
	var s := ConvexPolygonShape3D.new(); var o := PackedVector3Array(); for q: Array in World.it.things.hulls[p]: o.append(Vector3(q[0], q[1], q[2]))
	s.points = o; return s

## Your hand can go into a table; what it lets go of can't. It starts from where it would have been stopped, clear of everything.
func clear(eye: Vector3) -> void:
	var space := get_world_3d().direct_space_state; var cast := func(a: Vector3, b: Vector3) -> Dictionary: return space.intersect_ray(PhysicsRayQueryParameters3D.create(a, b, 1))
	var at := to_global(mid); var hit: Dictionary = cast.call(eye, at)
	if hit:                                                # behind something? Not if you reached over it
		var over := Vector3(at.x, maxf(eye.y, at.y + 0.3), at.z); if cast.call(eye, over).is_empty(): hit = cast.call(over, at)
	if hit:
		var out := 0.0; for q in pts: out = maxf(out, -hit.normal.dot(global_basis * (q - mid)))
		global_position += hit.position + hit.normal * (out + 0.004) - at
	for n in 6:
		at = to_global(mid); var push := Vector3.ZERO; var most := 0.002
		for q in pts: var to := to_global(q); var h: Dictionary = cast.call(at, to); if h: var deep: float = (h.position - to).dot(h.normal); if deep > most: most = deep; push = h.normal * (deep + 0.003)
		if push == Vector3.ZERO: break
		global_position += push

func glow(k: float, c := Color(1.0, 0.72, 0.35)) -> void:
	for m in find_children("*", "MeshInstance3D", true, false): m.set_instance_shader_parameter("glow", Color(c.r, c.g, c.b, k))

func inside(k: float) -> void:
	for m in find_children("*", "MeshInstance3D", true, false): m.set_instance_shader_parameter("inside", k)

func taken(h: Hand) -> void:
	for o in get_colliding_bodies(): if o is Item: o.sleeping = false          # what lay on it falls
	hand = h; where = "hand"; freeze = true; collision_layer = 0; inside(1.0)
func dropped() -> void: dry = Vector3.INF; hand = null; where = ""; freeze = false; collision_layer = 2; inside(0.0)
func tick(_h: Hand, _d: float) -> void: pass

## What lies still darkens what it lies on: the light in the town was reckoned without it. Asked a few times a second.
var blot: MeshInstance3D; var laid := Transform3D.IDENTITY; var lain := false; static var dark := ShaderMaterial.new()
func lies() -> void:
	var on := (freeze or sleeping) and where in ["", "shelf"] and is_visible_in_tree(); if on == lain and (not on or global_transform.is_equal_approx(laid)): return
	lain = on; laid = global_transform; if blot: blot.visible = false
	var c := to_global(mid); var h := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(c, c + Vector3.DOWN * 0.6, 1)) if on else {}; if h.is_empty(): return
	var best := INF; var box := Vector4.ZERO; var off := Vector2.ZERO; var at := Transform3D.IDENTITY
	for k in 12:                                           # the smallest box round it
		var e := Basis(Quaternion(Vector3.UP, h.normal)) * Basis(Vector3.UP, k * PI / 24.0); var lo := Vector2.INF; var hi := -lo; var a := lo; var b := hi
		for q in pts: var p: Vector3 = (to_global(q) - h.position) * e; var v := Vector2(p.x, p.z); lo = lo.min(v); hi = hi.max(v); if p.y < 0.025: a = a.min(v); b = b.max(v)
		var s := (hi - lo) * 0.5; if a.x < INF and s.x * s.y < best: best = s.x * s.y; var m := (lo + hi) * 0.5; box = Vector4((b.x - a.x) * 0.5, (b.y - a.y) * 0.5, s.x, s.y); off = (a + b) * 0.5 - m; at = Transform3D(e * Basis.from_scale(Vector3(s.x + 0.08, 1, s.y + 0.08)), h.position + e * Vector3(m.x, 0.003, m.y))
	if blot == null and best < INF: dark.shader = load("res://shaders/lies.gdshader"); dark.render_priority = -2; blot = MeshInstance3D.new(); blot.mesh = PlaneMesh.new(); blot.material_override = dark; blot.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(blot)
	if best < INF: blot.visible = true; blot.global_transform = at; blot.set_instance_shader_parameter("box", box); blot.set_instance_shader_parameter("off", off)
func can_bag() -> bool: return not heavy and part not in ["lantern", "cartridge_box"]
