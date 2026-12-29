class_name Rig extends CharacterBody3D
## The player: a body that follows the head, two hands, a gun on the right hip,
## a satchel on the left and rounds in front. Works in a headset or at a desk.
const WALK := 2.3
const RUN := 4.0
const BAG := 4

var vr := false
var touched := 0.0
var origin: XROrigin3D
var cam: Camera3D
var ctrl: Array[XRController3D] = []
var grips: Array[XRController3D] = []
var hands: Array[Hand] = []            # right, left
var belt := Node3D.new()
var holster: MeshInstance3D
var satchel: MeshInstance3D
var pouch: MeshInstance3D
var rounds: MultiMesh               # what shows of them in it
var holstered: Item = null
var bag: Array[Item] = []
var ammo := 18
var dry := true
var carried := Vector3.ZERO            # how fast the thing under your feet is going
var belt_yaw := 0.0
var turned := false
var steps := 0.0
var fall := 0.0
var busy := false                      # faded out
var was_on := false                    # somebody has had the headset on
var flat_yaw := PI
var flat_pitch := 0.0
var flat_at: Array[Transform3D] = [Transform3D.IDENTITY, Transform3D.IDENTITY]
var flat_pull := 0.0                 # how far through a pull on the bell rope
var flat_drag := Vector2.ZERO
var flat_near := false                          # leaning in, to read something
var move_in := Vector2.ZERO            # flat and bots: x right, y forward
var run_in := false
var depth := 0.0                       # water over the feet
var eye_h := 1.65
var low := false                     # crouching, at a desk
var shade: MeshInstance3D
var shades := {}
var tired := 0.0
var aim_at := Vector3.INF               # bots: point the right hand here
var lag := 0.0                         # how far your eyes still have to rise after a step up
var lens := 0.0                        # how much of a Heron's light is on you
var button_was := [false, false, false, false]
var running := false                   # the stick was clicked, and hasn't been let go since
var dark := 0.0                        # the fade; `dim` a head in a wall, `lids` sleep, or too long in the lake
var dim := 0.0
var lids := 0.0
var blinker := 0.0

func _init(use_vr := false) -> void: vr = use_vr; name = "Rig"
func _ready() -> void:
	collision_layer = 8; collision_mask = 1 | Boat.RAIL; floor_max_angle = deg_to_rad(52); floor_snap_length = 0.4; platform_floor_layers = 0; platform_wall_layers = 0; safe_margin = 0.01
	var c := CollisionShape3D.new(); var s := CapsuleShape3D.new(); s.radius = 0.2; s.height = 1.5; c.shape = s; c.position.y = 0.77; add_child(c)
	origin = XROrigin3D.new(); add_child(origin)
	cam = XRCamera3D.new() if vr else Camera3D.new(); cam.near = 0.04; cam.far = 1500; cam.fov = 78; origin.add_child(cam); cam.make_current()
	for s2 in [1.0, -1.0]:
		var h := Hand.new(s2); h.rig = self; hands.append(h); add_child(h)
		if not vr: var arm := World.thing("arm", h.vis); arm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; arm.set_instance_shader_parameter("inside", 1.0)      # out of the picture, not cut off in it
		h.visible = not vr                             # till its controller has been seen
		if vr:
			for pose in ["aim", "grip"]:
				var x := XRController3D.new(); x.tracker = "right_hand" if s2 > 0 else "left_hand"; x.pose = pose; origin.add_child(x)
				(ctrl if pose == "aim" else grips).append(x)
	add_child(belt); var strap := World.thing("belt", belt); strap.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; strap.set_instance_shader_parameter("inside", 0.8); holster = World.thing("holster", belt, Vector3(0.215, 0.0, 0.03)); satchel = World.thing("satchel", belt, Vector3(-0.24, -0.03, 0.04)); pouch = World.thing("cartridge_box", belt, Vector3(0.075, -0.05, -0.190))
	pouch.rotation.x = 0.0; rounds = World.block(pouch)
	for m in [holster, satchel, pouch]: m.set_instance_shader_parameter("inside", 0.8); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# a shell round the eyes: fades, the dark after a blow, the red of a lamp on you
	shade = MeshInstance3D.new(); var q := SphereMesh.new(); q.radius = 0.3; q.height = 0.6; q.flip_faces = true; q.radial_segments = 24; q.rings = 16; shade.mesh = q
	var mat := ShaderMaterial.new(); mat.shader = load("res://shaders/shade.gdshader"); mat.render_priority = 127; shade.material_override = mat; shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; cam.add_child(shade)
	if not vr: cam.position.y = eye_h
	dark = 1.0 if vr else 0.0; shade_to("dark", dark); shade_to("edge", 0.0); shade_to("lens", 0.0)

func shade_to(k: String, v: float) -> void:
	(shade.material_override as ShaderMaterial).set_shader_parameter(k, v); shades[k] = v
	shade.visible = shades.values().max() > 0.003

func fade(to: float, sec: float) -> Tween:
	dark = maxf(dark, maxf(lids, dim)); lids = 0.0; var t := create_tween(); t.tween_property(self, "dark", to, sec); return t

var drops := 0                       # how often the gun has been dropped
## Nobody has it on yet: stay dark until there is a head in it, upright, and never quite still. A button will do too.
func donned(limit := INF) -> bool:
	var was := cam.transform; var good := 0; var t := 0.0
	while t < limit:
		var t0 := Time.get_ticks_msec(); await get_tree().create_timer(0.25, false).timeout; t += maxf(0.25, (Time.get_ticks_msec() - t0) * 0.001)
		var o := cam.transform; var stirs := stirred(was); was = o
		good = good + 1 if stirs and o.basis.y.y > 0.75 and (tracked() or t > 45.0) else maxi(good - 1, 0)
		if good >= 5: return true
		for c in ctrl: if c.is_button_pressed("ax_button") or c.is_button_pressed("by_button") or c.get_float("trigger") > 0.6: return true
	return false
func stirred(was: Transform3D) -> bool: return cam.transform.origin.distance_to(was.origin) > 0.0012 or cam.transform.basis.get_rotation_quaternion().angle_to(was.basis.get_rotation_quaternion()) > 0.004
func facing() -> float: var f := flat_dir(cam.global_basis); return atan2(-f.x, -f.z)
func tracked() -> bool:
	if not vr: return true
	var x := XRServer.primary_interface as OpenXRInterface; var h := XRServer.get_tracker(&"head") as XRPositionalTracker; var p := h.get_pose(&"default") if h else null; return p != null and p.has_tracking_data and (not x or not x.is_user_presence_supported() or x.is_user_present())

func other(h: Hand) -> Hand: return hands[1] if h == hands[0] else hands[0]
func head() -> Vector3: return cam.global_position
func flat_dir(b: Basis) -> Vector3:                    # which way you face, even looking straight down at your belt
	var f := -b.z; var v := Vector3(f.x, 0, f.z) - Vector3(b.y.x, 0, b.y.z) * f.y
	return v.normalized() if v.length() > 0.01 else Vector3.FORWARD

func place(p: Vector3, yaw: float) -> void:
	global_position = p; velocity = Vector3.ZERO; flat_yaw = yaw; flat_pitch = 0.0
	if vr:
		var f := flat_dir(cam.global_basis); origin.rotate_y(wrapf(yaw - atan2(-f.x, -f.z), -PI, PI)); recentre()
	belt_yaw = yaw

func recentre() -> void:
	var o := cam.global_position - global_position; origin.global_position -= Vector3(o.x, 0, o.z); cam_was = cam.position
	for h in hands: h.last = Transform3D.IDENTITY; h.hist.clear(); h.was_at = Vector3.INF
var cam_was := Vector3.INF

func _physics_process(d: float) -> void:
	if busy: return
	if vr:
		follow()
	var mv := move_in; var run := run_in
	if vr:
		var l := stick(1); mv = l if l.length() > 0.15 else Vector2.ZERO
		if ctrl[0 if swap else 1].is_button_pressed("primary_click"): running = true
		elif l.length() < 0.3: running = false
		run = running
		var r := stick(0).x
		if smooth:
			if absf(r) > 0.15: turn(-signf(r) * (absf(r) - 0.15) * 2.0 * d)
		elif absf(r) > 0.6 and not turned: turned = true; turn(-signf(r) * PI / 6)
		elif absf(r) < 0.35: turned = false
	var f := flat_dir(cam.global_basis if vr else Basis(Vector3.UP, flat_yaw)); var side := f.cross(Vector3.UP)
	var sp := RUN if run else WALK
	for h in hands: if h.item and h.item.heavy: sp = minf(sp, 1.9)
	depth = World.it.water - global_position.y; sp *= clampf(1.15 - depth * 0.55, 0.35, 1.0)
	var go := (side * mv.x + f * mv.y).limit_length(1.0) * sp
	velocity.x = lerpf(velocity.x, go.x, 1.0 - exp(-14.0 * d)); velocity.z = lerpf(velocity.z, go.z, 1.0 - exp(-14.0 * d))
	var deep := clampf(depth / draught(), 0.0, 1.0) if not Main.it.boat.aboard else 0.0          # the water takes your weight, and your speed
	velocity.y = 0.0 if is_on_floor() else (velocity.y - 9.8 * (1.0 - deep) * d) * exp(-2.5 * deep * d)
	if deep > 0.0 and dry and velocity.y < -2.2: Sound.at("splash", global_position, clampf(-velocity.y * 1.2 - 12.0, -9, 0)); Fx.splash(Vector3(global_position.x, World.it.water, global_position.z), clampf(-velocity.y * 0.3, 1.0, 2.6))
	dry = deep <= 0.0; if deep >= 1.0: velocity.y = lerpf(velocity.y, clampf((depth - draught()) * 2.0, -1.0, 1.4), 1.0 - exp(-4.0 * d))     # afloat
	var from := global_position; var stood := is_on_floor(); var fell := -velocity.y; move_and_slide(); if fell > 2.6 and is_on_floor(): Sound.at("land", global_position, clampf(fell * 1.6 - 13.0, -9, 0))
	if vr and stood and go.length() < 0.05: var off := global_position - from - velocity * d; origin.global_position -= Vector3(off.x, 0, off.z); lag += off.y          # a wall you lean into shoves your body back, not your eyes
	if stood and go.length() > 0.3: step_up(from, go, d)
	var met := false                                      # what you walk into, you hear, or you'd wonder what holds you: it may well be below where you look
	for k in get_slide_collision_count(): var c := get_slide_collision(k); if absf(c.get_normal().y) < 0.5 and go.length() > 0.8 and -c.get_normal().dot(go.normalized()) > 0.5: met = true; if touched <= 0.0: Sound.at("cloth", c.get_position(), -15); Sound.at(stuff(c.get_collider(), c.get_position()), c.get_position(), -21, 0.8); touched = 0.6
	touched = 0.6 if met else touched - d
	lag = lerpf(lag, 0.0, 1.0 - exp(-11.0 * d)); origin.position.y = -lag
	var went := Vector2(global_position.x - from.x, global_position.z - from.z).length()
	if is_on_floor() and went > 0.002:
		steps += went
		if steps > (1.40 if run else 1.0): steps = 0.0; footstep(run)
	elif depth > draught() - 0.15 and not Main.it.boat.aboard:              # a stroke, each metre or so
		steps += went; if steps > 1.2: steps = 0.0; Sound.at("swim", head() + f * 0.5 - Vector3.UP * 0.2, -11)
	if global_position.y < -45.0: place(World.it.ground(Vector3(2, -10, -4)), 0)

## The body goes where the head has gone, if it can. Where it can't, the view never jumps: you may lean out over a rail
## as far as you like, and a head in a wall sees less and less.
func follow() -> void:
	if cam_was != Vector3.INF and cam.position.distance_to(cam_was) > 0.4: Main.it.boat.slack = 0.35; recentre()          # nobody steps that far in a tick: the room was centred anew, or the headset lost its place
	cam_was = cam.position
	var o := cam.global_position - global_position; o.y = 0; var was := global_position
	if o.length() > 0.002:
		var hit := move_and_collide(o)
		if hit: var on := hit.get_remainder().slide(hit.get_normal()); on.y = 0; move_and_collide(on)
		if hit and o.length() > 0.15 and is_on_floor(): step_up(was, o, 1.0)
	var got := global_position - was; got.y = 0; origin.global_position -= got; var out := (o - got).length()
	dim = smoothstep(1.0, 1.5, out) if Main.it.boat.aboard else smoothstep(0.30, 0.65, out) * 0.95
	if (o - got).length() > 0.04:                          # and inside something solid it's dark at once, or you'd see through it: the way in and the way back meet the same face
		var eye := cam.global_position; var neck := Vector3(global_position.x, eye.y, global_position.z); var space := get_world_3d().direct_space_state
		var a := space.intersect_ray(PhysicsRayQueryParameters3D.create(neck, eye, 1)); var b := space.intersect_ray(PhysicsRayQueryParameters3D.create(eye, neck, 1)) if a else {}
		if a and b and a.position.distance_to(b.position) < 0.01: dim = maxf(dim, smoothstep(0.0, 0.08, eye.distance_to(a.position)) * 0.97)

# A kerb, a sill, the side of the gangplank: anything up to a stair's height is stepped onto, not bumped into. And over the side of the boat, out or in, once she's aground, if you keep at it.
var shove := 0.0
func step_up(from: Vector3, go: Vector3, d: float) -> void:
	var on := go.normalized(); if (global_position - from).dot(on) > go.length() * d * 0.4 or absf(global_position.y - from.y) > 0.02: shove = 0.0; return
	shove += d if d < 1.0 else 0.0; var at := global_transform; var b := Main.it.boat; var up := Vector3.UP * (0.92 if shove > 0.3 and b.aground and global_position.distance_to(b.global_position) < 3.2 else 0.30); if not is_on_wall() or get_wall_normal().dot(on) > -0.2 or test_move(at, up): return          # with nothing in the way you are only setting off uphill
	at.origin += up; var fwd := on * 0.13; if test_move(at, fwd): return
	at.origin += fwd; var hit := KinematicCollision3D.new(); if not test_move(at, -up, hit): return
	var rise := at.origin.y + hit.get_travel().y - global_position.y; if rise < 0.03 or hit.get_normal().y < 0.7: return
	global_position = at.origin + hit.get_travel() + Vector3.UP * 0.005; lag += rise

## How far down you float: to the chin, whoever you are, sitting or standing.
func draught() -> float: return maxf(head().y - global_position.y - 0.14, 0.45)

## 1 walks, 0 turns. A controller that has gone to sleep isn't pushing anything.
var swap := "--swap-sticks" in OS.get_cmdline_user_args(); var smooth := "--smooth-turn" in OS.get_cmdline_user_args()
func stick(i: int) -> Vector2:
	var c := ctrl[1 - i if swap else i]; var t := XRServer.get_tracker(c.tracker) as XRControllerTracker
	return Vector2.ZERO if t == null or t.profile == "/interaction_profiles/none" else c.get_vector2("primary")

func turn(a: float) -> void:
	Main.it.boat.slack = 0.35
	var p := cam.global_position; origin.global_transform = Transform3D(Basis(Vector3.UP, a), Vector3.ZERO) * origin.global_transform
	origin.global_position += Vector3(p.x - cam.global_position.x, 0, p.z - cam.global_position.z); belt_yaw = wrapf(belt_yaw + a, -PI, PI)
	var r := Basis(Vector3.UP, a); var t := Transform3D(r, p - r * p)          # the hands were carried round, they didn't swing
	for h in hands:
		h.last = t * h.last if h.last != Transform3D.IDENTITY else h.last; h.was_at = t * h.was_at
		for e in h.hist: e[0] = r * e[0]

static func on_boards(p: Vector3) -> bool:                    # the boat and its plank, the jetty and home, the belfry, and any house but the church
	var q := Main.it.boat.global_transform.affine_inverse() * p
	if Main.it.boat.aboard or absf(q.x) < 0.6 and absf(q.y) < 1.6 and q.z > 2.8 and q.z < 5.6: return true
	if p.y > 0.0 and absf(p.x + 9.6) < 2.2 and absf(p.z + 17.2) < 2.2: return true
	for i in range(1, World.it.indoors.size()): if World.it.indoors[i].grow(0.05).has_point(p + Vector3.UP * 0.3): return not (p.y < World.it.indoors[i].position.y + 1.0 and (Vector2(p.x - 36.5, p.z + 3.6).length() < 7.0 or Vector2(p.x - 2.4, p.z - 31.2).length() < 7.0))          # the bakery is tiled, and the apothecary, up to the stair
	return false

const POOLS := [Vector3(1.0, -7.5, 5.0), Vector3(8.5, 6.0, 3.6), Vector3(-13.0, -3.0, 3.4), Vector3(-14.0, 22.5, 3.2), Vector3(4.0, 23.5, 3.6), Vector3(-12.0, 41.5, 4.5), Vector3(-41.0, -40.0, 2.6)]          # as in basin() in paint.gdshaderinc

## What is it that you stand on? The ground is paving, or what the lake left on it, or turf above where the lake came to.
static func underfoot(p: Vector3) -> String:
	if on_boards(p): return "step_wood"
	var h := Main.it.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3.UP * 0.3, p + Vector3.DOWN * 0.5, 1))
	return on(h.collider, p) if h else "step_stone"
static func on(c: Node, p: Vector3) -> String:
	if not c.name.contains("ground"): return "step_wood" if World.it.made(p) == 0 else "step_stone"
	if p.z < -62.0 or absf(p.x) > 60.0 or p.z > 62.0: return "step_grass" if p.y > 0.6 else "step_mud"
	for q: Vector3 in POOLS: if Vector2(p.x - q.x, p.z - q.y).length() < q.z * 0.5: return "step_water"
	return "step_mud" if World.it.marks.mud[clampi(roundi(p.z) + 62, 0, 124)][clampi(roundi(p.x) + 60, 0, 120)] == "1" else "step_stone"

func footstep(run: bool) -> void:
	var y := global_position.y; var k := "step_water" if depth > 0.04 else underfoot(global_position)
	Sound.at(k, Vector3(global_position.x, y, global_position.z), {step_stone = -1.0, step_wood = -8.0, step_grass = -9.0, step_mud = -8.0, step_water = -7.0}[k] + (6.0 if run else 0.0))          # recorded at different levels; heard at the same
	if run: for i in bag + hands.map(func(h: Hand) -> Item: return h.item): if i and i.part == "bell": Main.it.noise(global_position, 22.0); if randf() < 0.6: Sound.at("handbell", i.global_position, randf_range(-23, -15), 1, 9, i)      # like carrying soup
	if Main.it.lantern: Main.it.lantern.nudge(1.0 if run else 0.45)
	if depth > 0.04: Fx.splash(global_position + Vector3.UP * depth, 0.4)
	Main.it.noise(global_position, 13.0 if run else 5.0 if cam.position.y > 1.2 else 2.5)

func _process(d: float) -> void:
	var a := [false, false]; var b := [false, false]
	if vr:
		for i in 2:
			var g := grips[i].global_transform; var r := ctrl[i].global_basis.orthonormalized()
			hands[i].global_transform = Transform3D(r, g.origin - r * hands[i].holder.position); hands[i].visible = hands[i].visible or grips[i].get_has_tracking_data();          # what you hold is where the handle is
			hands[i].grip = ctrl[i].get_float("grip"); hands[i].force = ctrl[i].get_float("grip_force"); hands[i].trigger = ctrl[i].get_float("trigger")
			a[i] = ctrl[i].is_button_pressed("ax_button"); b[i] = ctrl[i].is_button_pressed("by_button")
	else: flat_hands(d)
	for i in 2:
		var h := hands[i]
		if vr: h.use_a = a[i] and not button_was[i]; h.use_b = b[i] and not button_was[i + 2]; button_was[i] = a[i]; button_was[i + 2] = b[i]
		feel(h); h.tick(d); h.use_a = false; h.use_b = false
		if vr: touch(h, d)
	# the belt hangs under the head and only comes round when you have really turned
	var y := head().y - global_position.y
	var f := flat_dir(cam.global_basis); var yaw := atan2(-f.x, -f.z); var off := wrapf(yaw - belt_yaw, -PI, PI)
	if absf(off) > 0.6: belt_yaw = wrapf(belt_yaw + (off - signf(off) * 0.6), -PI, PI)
	if Vector2(velocity.x, velocity.z).length() > 0.5: belt_yaw = lerp_angle(belt_yaw, yaw, 1.0 - exp(-4.0 * d))
	belt.global_transform = Transform3D(Basis(Vector3.UP, belt_yaw), Vector3(head().x, global_position.y + clampf(y * 0.56, 0.4, 1.1), head().z) + f * -0.02)
	blinker = move_toward(blinker, 0.4 * clampf(stick(1).length() + (absf(stick(0).x) if smooth else 0.0), 0, 1) if vr else 0.0, d * 1.6)       # a little less at the sides while the stick moves you
	var hot := false; var filling := false
	for h in hands: hot = hot or h.global_position.distance_to(grip_of(holster)) < 0.22; filling = filling or ammo > 0 and (near_pouch(h) if h.item == null else h.item is Revolver and (h.item as Revolver).opening and (h.item as Revolver).breech().distance_to(pouch.global_position) < 0.24)
	var bagging := near_bag(hands[0]) or near_bag(hands[1])
	rounds.visible_instance_count = mini(ammo, 15)
	for q in [[holster, 0.25 if hot and vr else 0.0], [satchel, 0.22 if bagging and vr else 0.0], [pouch, 0.22 if filling and vr else 0.0]]: q[0].set_instance_shader_parameter("glow", Color(1, 0.6, 0.2, q[1]))
	lay_out_bag(bagging, d); shade_to("dark", maxf(dark, maxf(dim, lids)))
	tired = move_toward(tired, 0.0, d * 0.07); shade_to("edge", maxf(clampf(tired, 0, 1) * 0.9, blinker)); shade_to("lens", lens * (0.80 + 0.20 * maxf(Main.it.pulse, 0.0)))

func grip_of(_n: Node3D) -> Vector3: return belt.global_transform * Vector3(0.215, 0.05, 0.05)
func bag_mouth() -> Vector3: return belt.global_transform * Vector3(-0.24, 0.03, 0.04)
func near_bag(h: Hand) -> bool: return h.global_position.distance_to(bag_mouth()) < 0.24
func near_pouch(h: Hand) -> bool: return (h.global_transform * Vector3(0, 0, -0.03)).distance_to(pouch.global_position) < 0.16

## What the bag holds fans out over its mouth when a hand comes near.
func lay_out_bag(show: bool, d: float) -> void:
	for i in bag.size():
		var it := bag[i]; it.visible = true
		var k: float = move_toward(it.get_meta("out", 0.0), 1.0 if show else 0.0, d * 5.0); it.set_meta("out", k)
		var to := Vector3(-0.24 - 0.05 * k, lerpf(-0.10, 0.14, k), 0.04 + (i - (bag.size() - 1) * 0.5) * lerpf(0.05, 0.17, k))
		it.transform = Transform3D(Basis.from_scale(Vector3.ONE * lerpf(0.4, 0.62, k)), to); it.visible = k > 0.03

func reach(h: Hand) -> void:
	h.near = null
	if h.full(): h.felt = null; return
	var p := h.holder.global_position; var best := 1e9
	for i: Item in get_tree().get_nodes_in_group("items"):
		if i.is_queued_for_deletion() or i.where == "creel" or i.where == "hand" and (i.hand == null or i is Revolver) or not i.is_inside_tree() or not i.visible: continue
		if i.where == "bag" and i.get_meta("out", 0.0) < 0.5 or i is Odd and i.global_position.distance_squared_to(p) > 1.0: continue
		var c := i.global_position; var r := i.reach
		if i.mesh and i.where != "holster": var bx := i.mesh.mesh.get_aabb(); var l := i.global_transform.affine_inverse() * p; c = i.global_transform * l.clamp(bx.position, bx.end)
		if i.where == "holster": c = grip_of(holster); r = 0.20
		if i.where == "bag": r = 0.13
		if i.where == "belt": c = i.global_position; r = 0.09          # by its bail, or it's in the way of everything else you carry
		if i.where == "hand": r *= 0.7                                   # out of your other hand
		if i == h.felt: r += 0.02
		var q := p.distance_to(c)
		if q < r and q < best: best = q; h.near = i
	if h.near == null and not vr and h.side > 0: h.near = pointed()
	if h.near and h.near != h.felt and h.near.where != "holster": h.buzz(0.15, 0.01)      # something is there
	h.felt = h.near

## At a desk, what you look at within arm's length and a bit counts as in reach.
func pointed() -> Item:
	var best: Item = null; var score := 0.36          # how far off the middle of your view, as a slope: twenty degrees
	for i: Item in get_tree().get_nodes_in_group("items"):
		if i.where not in ["", "shelf"]: continue
		var v := i.global_position - cam.global_position; var l := v.length()
		if l > 2.4: continue
		var off := (v - -cam.global_basis.z * v.dot(-cam.global_basis.z)).length()
		if v.dot(-cam.global_basis.z) > 0 and off / l * (2.4 if i is Odd else 1.0) < score: score = off / l * (2.4 if i is Odd else 1.0); best = i          # what somebody asked for comes first
	return best

## At a desk: the bell rope in front of you, near enough to take. Vector3.INF when it isn't.
func rope_ahead() -> Vector3:
	var b := Main.it.life.bell.position + Vector3(0.70, 0, 0.62); var v := b - cam.global_position; var y := cam.global_position.y - 0.02; v.y = 0.0; var f := -cam.global_basis.z; f.y = 0.0
	return Vector3(b.x, y, b.z) if y < b.y and y > b.y - 3.4 and v.length() < 1.25 and f.normalized().dot(v.normalized()) > 0.80 else Vector3.INF

## A hand takes hold as it closes, or, when its fingers are always round the controller, as they squeeze.
## Things stay held until it opens. A rope that was taken by squeezing is let go by easing off, or hand over hand couldn't work.
func feel(h: Hand) -> void:
	if h.keep: h.keep = h.item != null and h.grip < 0.55 and h.force < 0.2; if h.keep: h.gripped = true; return          # back from the dashboard: held till you take hold again
	if busy: return
	var was := h.gripped; var hard := h.force > (0.1 if h.hard else 0.2); var squeeze := hard and not h.hard; h.hard = hard
	h.gripped = hard or h.grip > (0.35 if was else 0.55)
	reach(h)
	if h.gripped and (squeeze or not was) and not h.full(): h.squeezed = was; grab(h)
	elif was and not h.gripped or h.squeezed and not hard and h.item == null: h.squeezed = false; let_go(h)
	if h.tug == "bell":                                    # a good pull down tolls it; then up again for the next
		var y := h.global_position.y; var b := Main.it.life.bell.position; var off := h.holder.global_position - b - Vector3(0.70, 0, 0.62)
		if Vector2(off.x, off.z).length() > 0.7 or off.y < -4.4: h.tug = ""; return          # walked away from
		if h.rung: h.pulled = minf(h.pulled, y); h.rung = y < h.pulled + 0.10
		else: h.pulled = maxf(h.pulled, y)
		h.snap = Vector3(b.x + 0.70, y, b.z + 0.62)
		if not h.rung and y < h.pulled - 0.22: h.pulled = y; h.rung = true; Main.it.life.toll(0.7); Main.it.noise(b, 70.0); h.buzz(0.6, 0.12)

## Hands meet things: a tap off a wall, a finger in the lake.
func touch(h: Hand, d: float) -> void:
	var p := h.holder.global_position; var from := h.was_at + carried * d; var to := p - from; h.was_at = p; h.tapped -= d
	if d <= 0.0 or not to.is_finite() or to.length() > 0.5 or busy: return
	var tip := h.tip(1); var b := Main.it.boat; var q := b.global_transform.affine_inverse() * tip; var w := World.it.water
	var under := tip.y < w and not (b.floats() and absf(q.x) < 1.05 and absf(q.z) < 2.75)
	if under:
		h.stir += to.length()
		if not h.wet or h.stir > 0.14: Fx.ring(Vector3(tip.x, w, tip.z), 0.5); Sound.at("step_water" if h.wet else "dip", tip, -12.0 if h.wet else -4.0, 1.5 if h.wet else 1.0, 3); h.buzz(0.15 if h.wet else 0.3, 0.02); h.stir = 0.0
	h.wet = under
	if h.rope or h.tug or h.tapped > 0.0 or to.length() / d < 0.5: return
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, p + to.normalized() * 0.05, 1))
	if hit: h.tapped = 0.25; var k: String = h.item.soft if h.item else stuff(hit.collider, hit.position); var bell := k == "churchbell"; Sound.at(k, hit.position, clampf(-16.0 + to.length() / d * 4.0, -14, -4) - (14.0 if bell else 0.0), 1.0 if bell else 1.15, 3); h.buzz(0.4, 0.02)

## What a thing sounds like, by what is painted there: a table in a stone house is a table.
static func stuff(c: Node, p: Vector3) -> String:
	if c.has_meta("bell"): return "churchbell"
	if c is Boat or c.has_meta("iron"): return "hit_wood" if c is Boat else "hit_metal"
	var m := World.it.made(p); if m >= 0: return ["hit_wood", "hit_metal", "cloth", "hit_glass"][m]
	var k := on(c, p); return "hit_stone" if k == "step_stone" else k

func grab(h: Hand) -> void:
	if h.full(): return
	if Main.it.boat.rope_near(h): h.rope = true; Sound.at("rope", h.global_position, -14); h.buzz(0.4, 0.05); return
	if near_pouch(h) and ammo > 0 and (h.near == null or h.near.where in ["holster", "belt"]): var n := mini(6, ammo); ammo -= n; h.take(Rounds.create(n)); return
	if h.near: h.take(h.near); return
	h.tug = Main.it.tug_at(h); h.pulled = h.global_position.y; h.rung = false
	if h.tug == "bell": Sound.at("rope", h.global_position, -12)
	if h.tug == "quilt": Sound.at("cloth", h.global_position, -8); h.buzz(0.2, 0.05)

func let_go(h: Hand) -> void:
	h.rope = false; h.tug = ""
	if h.item == null: return
	var i := h.item
	if i is Rounds: ammo += (i as Rounds).n; h.item = null; i.queue_free(); return      # never spill rounds: they go back
	if i is Revolver and (h.global_position.distance_to(grip_of(holster)) < 0.24): stow(h); return
	if near_bag(h) and i.can_bag() and bag.size() < BAG and not i is Revolver: put_in_bag(h); return
	if Main.it.shelve(h, i): return
	h.drop()
	if i is Revolver and holstered == null: holstered = null; drops += 1; var n := drops; get_tree().create_timer(6.0, false).timeout.connect(func() -> void: if n == drops and is_instance_valid(i) and i.where == "": holster_it(i))   # a lost gun finds its way back

func stow(h: Hand) -> void:
	var i := h.item; h.item = null; holster_it(i); h.buzz(0.4, 0.05)
func holster_it(i: Item) -> void:
	if i.hand: i.hand.item = null
	i.taken(null); i.where = "holster"; holstered = i; i.reparent(belt, false); i.transform = Transform3D(Basis(Vector3.RIGHT, -PI / 2 - 0.04), Vector3(0.215, 0.05, 0.0975)); Sound.at("cloth", global_position + Vector3.UP, -10)
	if i is Revolver and (i as Revolver).opening: (i as Revolver).toggle()
func put_in_bag(h: Hand) -> void:
	var i := h.item; h.item = null; bag.append(i); i.hand = null; i.where = "bag"; i.reparent(belt, false); Sound.at("cloth", bag_mouth(), -8); h.buzz(0.4, 0.05)
func forget(i: Item) -> void:
	bag.erase(i); i.scale = Vector3.ONE
	if holstered == i: holstered = null

## ---- at a desk ----
func flat_hands(d: float) -> void:
	for h: Hand in hands:                                      # whatever left a hand, however it went, the hand is open now
		if h.had and h.item == null: h.grip = 0.0; h.gripped = false
		h.had = h.item != null
	var turned := Vector2(angle_difference(cam.rotation.y, flat_yaw), flat_pitch - cam.rotation.x) / maxf(d, 0.001); flat_drag = flat_drag.lerp((turned * 0.012).limit_length(0.05), 1.0 - exp(-14.0 * d))      # they trail a turn a little, never enough to show where a sleeve ends
	eye_h = lerpf(eye_h, 0.92 if low else 1.65, 1.0 - exp(-9.0 * d)); cam.rotation = Vector3(flat_pitch, flat_yaw, 0); cam.position.y = eye_h
	if flat_near or cam.fov < 77.9 and not cam.top_level: cam.fov = lerpf(cam.fov, 36.0 if flat_near else 78.0, 1.0 - exp(-9.0 * d))
	for i in 2:
		var h := hands[i]; var s := h.side; var at := Vector3(0.20 * s, -0.24, -0.46); var b := Basis(Vector3.UP, 0.06 * s)
		if h.item is Revolver: at = Vector3(0.13 * s, -0.19, -0.50); b = Basis.IDENTITY
		if h.item is Revolver and (h.item as Revolver).opening: at = Vector3(0.10 * s, -0.17, -0.36); b = Basis(Vector3.FORWARD, 0.3 * s) * Basis(Vector3.RIGHT, 0.5)
		if h.item and h.item.has_method("desk"): at += h.item.desk()
		var ask := PhysicsRayQueryParameters3D.create(cam.global_transform * Vector3(at.x * 0.5, at.y * 0.5, 0.0), cam.global_transform * Vector3(at.x, at.y, at.z - 0.26), 1); var wall := get_world_3d().direct_space_state.intersect_ray(ask)
		if wall: var back := minf(ask.to.distance_to(wall.position), 0.36); at += Vector3(-0.05 * s, -0.35, 1.0) * back          # up against a wall you fold your arms in
		ask = PhysicsRayQueryParameters3D.create(cam.global_transform * Vector3(0, at.y * 0.8, at.z * 0.6), cam.global_transform * Vector3(at.x + 0.11 * s, at.y, at.z), 1); wall = get_world_3d().direct_space_state.intersect_ray(ask)
		if wall: at.x -= s * minf(ask.to.distance_to(wall.position), 0.2)          # and beside one, your elbows
		var t := cam.global_transform * Transform3D(b, at)
		if i == 0 and aim_at != Vector3.INF: t.basis = Basis.looking_at(aim_at - (t.origin + Vector3.UP * Revolver.BORE), Vector3.UP)
		elif h.item is Revolver and not (h.item as Revolver).opening: t.basis = Basis.looking_at(cam.global_position - cam.global_basis.z * 30.0 - (t.origin + cam.global_basis.y * Revolver.BORE), Vector3.UP)
		if i == 0 and h.tug == "bell":                          # up, and a good pull down
			flat_pull += d * 1.25; var to := rope_ahead(); var dip := 0.42 * smoothstep(0.30, 0.62, flat_pull) * (1.0 - smoothstep(0.75, 1.1, flat_pull))
			if flat_pull > 0.62 and not h.rung: h.rung = true; Main.it.life.toll(0.7); Main.it.noise(to if to != Vector3.INF else t.origin, 70.0)
			if to == Vector3.INF or flat_pull > 1.1: h.tug = ""; h.grip = 0.0
			else: t = Transform3D(cam.global_basis * Basis(Vector3.RIGHT, 0.35), to - Vector3.UP * dip)
		var boat := Main.it.boat
		if boat.pull_in != 0.0 and h.item == null and h.tug == "" and boat.aboard and (boat.can_go() or boat.can_haul()) and absf((boat.global_transform.affine_inverse() * head()).z) < 1.7: t = boat.hauling(i, head(), -cam.global_basis.z)
		elif h.rope: h.rope = false; h.grip = 0.0
		var l := cam.global_transform.affine_inverse() * t; flat_at[i] = flat_at[i].interpolate_with(l, 1.0 - exp(-22.0 * d)) if h.last != Transform3D.IDENTITY else l
		h.global_transform = cam.global_transform * Transform3D(Basis.from_euler(Vector3(-flat_drag.y, -flat_drag.x, 0)), Vector3.ZERO) * flat_at[i]

func desk_event(e: InputEvent) -> void:
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED: var m := 0.0022 * cam.fov / 78.0; flat_yaw -= e.relative.x * m; flat_pitch = clampf(flat_pitch - e.relative.y * m, -1.4, 1.4)
	var r := hands[0]
	if e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_LEFT: r.trigger = 1.0 if e.pressed else 0.0
		if e.button_index == MOUSE_BUTTON_RIGHT: flat_near = e.pressed
		if e.pressed: Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if e is InputEventKey and e.pressed and not e.echo and not busy:
		match e.keycode:
			KEY_E: desk_take()
			KEY_1: desk_draw()
			KEY_R: desk_reload()
			KEY_G: if r.item: desk_put(r)
			KEY_F: Main.it.lantern_to_hand()
			KEY_ESCAPE: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func desk_take() -> void:                              # E: pick up, or put away what's held
	var r := hands[0]
	if r.item and not r.item is Revolver: desk_put(r); return
	reach(r); var i := pointed()
	if i:
		if r.item: stow(r)
		if i is Letters.Find and i.can_bag() and bag.size() < BAG and i.where == "" and i.part != "cornet": r.take(i); put_in_bag(r)
		else: r.take(i)
		r.gripped = r.item != null; r.grip = 1.0 if r.item else 0.0          # what went into the bag has left the hand
	elif bag.size() > 0 and Main.it.at_shelf():
		if r.item: stow(r)
		var j: Item = bag[-1]; r.take(j); Main.it.shelve(r, j)
	elif rope_ahead() != Vector3.INF and r.tug == "":
		if r.item: stow(r)
		r.tug = "bell"; r.rung = false; r.pulled = cam.global_position.y - 0.02; r.grip = 1.0; flat_pull = 0.0; Sound.at("rope", r.global_position, -12)
	elif r.item == null and r.tug == "":                 # nothing there to take: the hand shuts on it all the same, and opens
		Sound.at("cloth", r.global_position, -15); r.grip = 0.9; await get_tree().create_timer(0.22, false).timeout; if r.item == null and r.tug == "" and not r.rope: r.grip = 0.0
func desk_put(h: Hand) -> void:
	if h.item is Revolver: stow(h)
	elif not Main.it.shelve(h, h.item):
		if h.item.can_bag() and bag.size() < BAG: put_in_bag(h)
		elif h.item is Odd: h.item.set_down(h)
		else: h.drop(false)
	h.grip = 0.0; h.gripped = false
func desk_draw() -> void:
	var r := hands[0]
	if r.item is Revolver: desk_put(r)
	elif holstered and r.item == null: r.take(holstered); r.grip = 1.0; r.gripped = true
func desk_reload() -> void:
	var g := hands[0].item as Revolver
	if g == null or g.opening: return
	g.toggle(); await get_tree().create_timer(0.45, false).timeout
	while ammo > 0 and g.live() < 6 and g.hand and g.opening: g.load_one(); ammo -= 1; await get_tree().create_timer(0.12, false).timeout
	if g.opening: g.toggle()

func _unhandled_input(e: InputEvent) -> void:
	if not vr: desk_event(e)
