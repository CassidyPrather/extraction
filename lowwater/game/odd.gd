class_name Odd extends Item
## A small thing nobody asked for. Pick it up, throw it down a street, take it home. It is back in its place in the morning unless home is where you put it.
const KINDS := {          # what it is called, how it sits in the hand, kilos, what it sounds like, how far a fall is heard, and what it breaks into
	bottle = ["bottle", Vector3(-0.019, -0.011, -0.011), Vector3.ZERO, 0.55, "glass", 5.0, "shard_g"], flask = ["bottle", Vector3(-0.017, -0.008, -0.009), Vector3.ZERO, 0.3, "glass", 4.5, "shard_b"],
	balsam = ["bottle", Vector3(-0.022, 0.0, -0.010), Vector3.ZERO, 0.4, "glass", 4.5, "shard_g"],
	cup = ["cup", Vector3(-0.012, 0.017, 0.007), Vector3(0, -PI / 2, 0), 0.25, "tin", 4.0, ""], cup2 = ["cup", Vector3(-0.012, 0.017, 0.007), Vector3(0, -PI / 2, 0), 0.25, "tin", 4.0, ""],
	dish = ["plate", Vector3(0.014, 0.019, -0.075), Vector3(0, 0, PI / 2), 0.4, "glass", 4.5, "shard_w"], can1 = ["tin", Vector3(-0.062, 0.018, -0.008), Vector3.ZERO, 0.3, "tin", 5.0, ""], can2 = ["tin", Vector3(-0.046, -0.006, -0.010), Vector3.ZERO, 0.3, "tin", 5.0, ""],
	loaftin = ["bread tin", Vector3(-0.049, -0.017, -0.084), Vector3(-0.16, PI / 2, 0), 0.5, "tin", 5.0, ""], spoon = ["spoon", Vector3(0.009, 0.032, 0.000), Vector3(PI / 2, 0, 0), 0.08, "wood", 2.0, ""],
	novel = ["book", Vector3(-0.020, 0.005, -0.049), Vector3(0, 0.4, 0), 0.4, "book", 2.5, ""], novel2 = ["book", Vector3(-0.020, 0.005, -0.049), Vector3(0, 0.4, 0), 0.4, "book", 2.5, ""],
	redball = ["ball", Vector3(-0.049, 0.006, 0.017), Vector3.ZERO, 0.22, "ball", 2.5, ""], yacht = ["boat", Vector3(-0.026, 0.000, -0.012), Vector3(0, 0, 0.35), 0.45, "wood", 2.5, ""],
	stone1 = ["stone", Vector3(-0.015, 0.018, 0.001), Vector3(0, PI / 2, 0.5), 0.12, "hit_stone", 3.0, ""], stone2 = ["stone", Vector3(-0.012, 0.018, -0.016), Vector3(0, 0, -0.5), 0.12, "hit_stone", 3.0, ""], stone3 = ["stone", Vector3(-0.022, 0.006, 0.004), Vector3.ZERO, 0.12, "hit_stone", 3.0, ""]}
# where they were left, besides what the tables are laid with: kind, place, which way round, and how far over
const PLACES := [
	["spoon", 35.93, -16.513, -4.52, 12, 0], ["cup2", 36.2, -16.521, -5.42, 200, 0], ["bottle", 33.5, -16.6, -7.16, 60, 0],
	["novel", -20.3, -9.5, -54.32, 35, 90], ["cup", -20.72, -9.5, -54.22, 120, 0], ["novel2", -22.26, -9.491, -54.34, 200, 90], ["novel", -24.29, -9.613, -50.39, 310, 90],
	["bottle", -15.2, -20.621, 32.16, 190, 0], ["can1", -15.11, -20.62, 31.87, 80, 0], ["yacht", -17.55, -18.504, 32.72, 140, 24], ["redball", -21.6, -18.521, 32.6, 30, 60],
	["flask", 2.32, -20.534, 30.70, 170, 0], ["flask", 2.46, -20.534, 30.95, 205, 0], ["flask", 3.55, -20.532, 31.04, 160, 0], ["novel2", 2.90, -20.534, 30.88, 110, 90], ["flask", 2.99, -19.9, 34.15, 180, 0], ["can2", 6.42, -21.015, 30.42, 80, 0],
	["cup", 31.72, -24.108, 43.62, 300, 0], ["can1", 32.42, -24.109, 42.80, 20, 0], ["cup2", 33.96, -24.335, 46.98, 100, 0], ["bottle", 34.22, -24.335, 46.76, 90, 0],
	["novel", -5.18, -16.187, -18.45, 10, 90], ["novel2", -1.66, -17.005, -19.9, 80, 90], ["novel", 1.35, -17.005, -20.2, 95, 90], ["novel2", 2.84, -17.005, -15.1, 100, 90],
	["bottle", -10.95, 0.15, -18.95, 130, 0], ["cup", -10.66, 0.15, -18.98, 70, 0], ["bottle", 22.18, -20.506, 22.66, 120, 0], ["cup2", 22.46, -20.506, 22.24, 10, 0],
	["novel", -3.38, 2.002, -94.46, 230, 90], ["cup", -3.45, 2.02, -89.44, 220, 0], ["can2", 3.74, 2.095, -92.62, 200, 0], ["cup2", 3.5, 2.096, -91.7, 200, 0], ["novel2", 3.45, 2.170, -92.185, 280, 90], ["redball", -3.62, 1.15, -93.5, 40, 50],
	["bottle", 1.14, 1.087, -84.88, 90, 0], ["can1", 1.14, 1.054, -84.45, 90, 0], ["bottle", -1.16, 1.076, -84.7, 270, 0],
	["stone1", 4.62, 1.133, -98.1, 20, 0], ["stone3", 4.72, 1.133, -98.02, 200, 0], ["stone2", 4.60, 1.131, -97.55, 80, 0], ["stone1", 6.9, 0.3, -98.0, 10, 0], ["stone2", 7.5, 0.3, -97.7, 50, 0], ["stone3", 8.3, 0.3, -98.3, 130, 0], ["stone3", -6.2, 0.3, -98.0, 0, 0], ["stone1", -7.1, 0.3, -98.3, 70, 0], ["stone2", -8.0, 0.3, -98.6, 160, 0], ["stone1", -0.9, 1.125, -85.95, 30, 0], ["stone3", -1.05, 1.125, -85.96, 100, 0]]
const TIDY := Vector3(3.62, 2.095, -92.30)          # what came home in the boat or the bag is stood along the bench
var skips := 0
var flat := 0.0                 # which way over it lies, stood down again
var from_hand := false          # the click that throws, and not the one before it

static func put(kind: String, at: Transform3D) -> Odd:
	var k: Array = KINDS[kind]; var o := Odd.new(); o.build(kind, k[3]); o.title = k[0]; o.soft = k[4]; o.hold = Transform3D(Basis.from_euler(k[2]), k[1]); o.mesh.visibility_range_end = 18.0
	if kind == "redball": var s := SphereShape3D.new(); s.radius = 0.066; (o.get_child(-1) as CollisionShape3D).shape = s
	if kind == "yacht": o.mid = Vector3(0, -0.012, 0); o.half = 0.03; o.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM; o.center_of_mass = Vector3(0, -0.04, 0)
	if kind.begins_with("stone"): o.linear_damp = 0.05; o.angular_damp = 0.3
	o.home = at; o.body_entered.connect(o.landed); o.sleeping_state_changed.connect(func() -> void: if o.where == "" and not o.freeze and not kind in FLOATS: o.set_physics_process(not o.sleeping)); return o

## Stood on a spot, turned as it says.
static func on(kind: String, p: Vector3, yaw: float, lies := 0.0) -> Transform3D:
	var b := Basis(Vector3.UP, yaw) * Basis(Vector3.BACK, lies); var low := INF; for q: Array in World.it.things.hulls[kind]: low = minf(low, (b * Vector3(q[0], q[1], q[2])).y)
	return Transform3D(b, p - Vector3.UP * low)

static func strew() -> Array[Odd]:
	var all: Array[Odd] = []; var space := World.it.get_world_3d().direct_space_state
	var set_out := PLACES.duplicate()          # and what the rooms' own tables are laid with
	for n: String in World.it.marks.get("odds", {}): var q: Array = World.it.marks.odds[n]; set_out.append([n.get_slice("~", 0), q[0], q[1], q[2], q[3], 0])
	for a: Array in set_out:
		var p := Vector3(a[1], a[2], a[3]); var t := on(a[0], p, deg_to_rad(a[4]), deg_to_rad(a[5]))
		if (a[0] as String).begins_with("stone"): var h := space.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3.UP * 0.8, p + Vector3.DOWN, 1)); if h: t = on(a[0], h.position, deg_to_rad(a[4])); t.basis = Basis(Quaternion(Vector3.UP, h.normal)) * t.basis          # on a beach
		var o := put(a[0], t); o.flat = deg_to_rad(a[5]); all.append(o); Main.it.add_child(o); o.lie()
	return all

func lie(at := home) -> void:                             # as they left it
	if hand: hand.item = null
	Main.it.rig.forget(self); dropped(); reparent(Main.it, false); scale = Vector3.ONE; global_transform = at; visible = true; glow(0.0); skips = 0; shaded(at.origin.y > 0.0 and at.origin.z > -88.0); rest()          # indoors there is no sun to stand in
func shaded(on_: bool) -> void: mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if on_ else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
func rest() -> void: linear_velocity = Vector3.ZERO; angular_velocity = Vector3.ZERO; freeze = true; set_physics_process(false)
func can_bag() -> bool: return Main.it.vr and part not in ["loaftin", "redball", "yacht", "dish"]
func taken(h: Hand) -> void: super(h); shaded(true); set_physics_process(true); from_hand = false; skips = 0
func dropped() -> void: super(); set_physics_process(true)

func landed(_o: Node) -> void:
	var v := vel_was.length(); if freeze or where != "" or v < 1.2: return
	var r := minf(v * (KINDS[part][5] as float), 30.0) * (0.3 if global_position.y < World.it.water else 1.0)
	if part == "redball":
		var c := to_global(mid); var h := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(c, c + vel_was.normalized() * 0.3, 1)); if h: linear_velocity = (vel_was - h.normal * vel_was.dot(h.normal)) * 0.85 - h.normal * vel_was.dot(h.normal) * 0.74
	if KINDS[part][6] != "" and v > 3.6 and global_position.y > World.it.water: smash(vel_was)
	elif r > 5.0: Main.it.noise(global_position, r)

func smash(v := Vector3.ZERO) -> void:
	var p := to_global(mid); where = "gone"; visible = false; collision_layer = 0; rest.call_deferred(); Sound.at("glass", p, 0, 1.0, 7); Fx.shards(KINDS[part][6], p, v); Main.it.noise(p, 26.0)

## At a desk: set down on what you are looking at.
func set_down(h: Hand) -> void:
	var c := Main.it.rig.cam; var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(c.global_position, c.global_position - c.global_basis.z * 2.1, 1)); h.drop(false)
	if hit and hit.normal.y > 0.7: global_transform = on(part, hit.position + Vector3.UP * 0.006, c.global_rotation.y, flat); Sound.at(soft, global_position, -14)

## At a desk a click throws it, a little upwards.
func tick(h: Hand, _d: float) -> void:
	if Main.it.vr: return
	if h.trigger < 0.3: from_hand = true
	elif from_hand and not Main.it.rig.busy: var c := Main.it.rig.cam.global_basis; h.drop(); linear_velocity = Main.it.rig.carried - c.z * 9.5 + Vector3.UP * (0.6 if part.begins_with("stone") else 1.8); angular_velocity = c.y * -14.0 if part.begins_with("stone") else c.x * -7.0

func _physics_process(d: float) -> void:
	var w := World.it.water; var v := linear_velocity; var along := Vector2(v.x, v.z).length()
	if part.begins_with("stone") and above and not freeze and global_position.y < w + 0.01 and v.y < 0.0 and along > 3.2 and -v.y < along * 0.55 and not Main.it.boat.holds(global_position):          # flat and quick, and it skips
		skips += 1; linear_velocity = Vector3(v.x * 0.84, maxf(-v.y * 0.5, 1.15), v.z * 0.84); global_position.y = w + 0.015; Fx.splash(global_position, 0.35); Sound.at("dip", global_position, clampf(-2.0 - skips, -10, 0), 1.2 + 0.09 * skips, 9); vel_was = linear_velocity; return
	super(d)
	if part == "yacht" and not freeze and to_global(mid).y < w + 0.03: angular_velocity += global_basis.y.cross(Vector3.UP) * d * 20.0; var f := -global_basis.z; linear_velocity += Vector3(f.x, 0, f.z) * d * 0.9          # what wind there is
