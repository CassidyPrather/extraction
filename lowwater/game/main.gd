class_name Main extends Node3D
## One evening: out on the rope, down with the lake, back before it is.
const HORNS := {0.0: 1, 400.0: 1, 540.0: 2}
const TIDE := [[0, 0.0], [75, -17.5], [120, -21.5], [170, -25.0], [200, -27.4], [420, -27.4], [450, -25.0], [540, -21.5], [640, -17.5], [720, 0.0]]
const LATE := [[0, 0.05], [75, 0.20], [420, 0.75], [720, 1.0]]
const BEATS := [["L", "M", "O", "P", "K"], ["B", "D", "F", "H"], ["J2", "R", "J", "E"]]
const DOORS := ["Z", "Z", "X"]
const BED := Vector3(-1.6, 1.3, -91.3)
static var it: Main

var world: World
var rig: Rig
var boat: Boat
var letters := Letters.new()
var life: Life
var herons: Array[Heron] = []
var gun: Revolver
var lantern: Item
var lamp: OmniLight3D
var loose: Array[Item] = []            # rounds a Heron dropped
var clock := -1.0                      # seconds since the first horn; < 0 before
var wait := -1.0                       # the boat has arrived: the horn is coming
var pace := 1.0
var day := 1
var started := false
var health := 3
var heal := 0.0
var swim := 0.0
var blown := {}
var vr := false
var hint: Label
var slow := 0.0
var level := 0
var saving := true
var stats := {hurt = 0, swept = 0, hauled = 0}
var sleepy := 0.0
signal woke

var eye_was := Vector3.INF
func _init() -> void: it = self; name = "Main"

func _ready() -> void:
	var args := OS.get_cmdline_user_args(); var xr := XRServer.find_interface("OpenXR")
	vr = xr != null and xr.is_initialized() and not "--desk" in args
	add_child(Sound.new()); world = World.new(); add_child(world); add_child(Fx.new())
	if vr: get_viewport().use_xr = true; RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true); DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED); Engine.physics_ticks_per_second = 90
	rig = Rig.new(vr); add_child(rig); boat = Boat.new(); add_child(boat); life = Life.new(); add_child(life); add_child(letters)
	boat.arrived.connect(func() -> void: if clock < 0.0 and wait < 0.0: wait = 3.0)
	boat.grounded.connect(func() -> void: life.strand(); Sound.at("descent", boat.global_position, -8, 1, 30))
	await get_tree().physics_frame; await get_tree().physics_frame
	var s := {}; if saving and FileAccess.file_exists("user://save.json"): var r: Variant = JSON.parse_string(FileAccess.get_file_as_string("user://save.json")); if r is Dictionary: s = r
	day = int(s.get("day", 1)); letters.start(s.get("back", [])); rig.ammo = int(s.get("ammo", 18))
	gun = Revolver.create(); add_child(gun); rig.holster_it(gun)
	lantern = Item.make("lantern", 0.7); lantern.title = "lantern"; lantern.soft = "tin"; lantern.reach = 0.2; add_child(lantern); World.thing("flame", lantern); World.thing("lantern_glass", lantern); lantern.hold = Transform3D(Basis.IDENTITY, Vector3(-0.005, 0.0, -0.02))
	lamp = OmniLight3D.new(); lamp.omni_range = 9.0; lamp.light_color = Color(1.0, 0.70, 0.38); lamp.light_energy = 1.6; lamp.omni_attenuation = 1.3; lamp.position.y = -0.28; lantern.add_child(lamp)
	if not vr: add_hint()
	started = true; morning()

## ---- the day ----
func morning() -> void:
	clock = -1.0; wait = -1.0; health = 3; swim = 0.0; blown.clear(); life.alarm = false; life.falling = false; sleepy = 0.0
	for h in herons: for i in h.creel: letters.put_back(i)
	for h in herons: h.queue_free()
	herons.clear()
	for i in loose: if is_instance_valid(i): i.queue_free()
	loose.clear()
	for k in letters.finds: var f: Item = letters.finds[k]; if f.where != "shelf" and f.where != "bag": letters.put_back(f)
	world.set_evening(0.05); world.set_wet(-60.0); world.set_water(World.FULL); boat.s = 0.0; boat.speed = 0.0; boat.aground = false; boat.place(); hook_lantern()
	if gun.where != "holster": rig.holster_it(gun)
	rig.ammo = maxi(rig.ammo, 12)
	rig.place(BED, PI); rig.move_in = Vector2.ZERO; rig.busy = false; rig.fade(0.0, 2.5); save(); woke.emit()

func save() -> void:
	if not saving: return
	var f := FileAccess.open("user://save.json", FileAccess.WRITE); f.store_string(JSON.stringify({day = day, back = letters.back, ammo = rig.ammo + gun.live()}))

func sleep(lost := false) -> void:
	if rig.busy: return
	rig.busy = true; for h in rig.hands: if h.item: rig.let_go(h)
	await rig.fade(1.0, 1.6).finished
	if lost: for i in rig.bag.duplicate(): letters.put_back(i)
	day += 1; await get_tree().create_timer(0.8).timeout; morning()

func swept() -> void:
	if rig.busy: return
	stats.swept += 1; Sound.at("roar", rig.head(), -6); Sound.at("splash", rig.head(), 2); sleep(true)

func hurt(by: Heron) -> void:
	if rig.busy: return
	health -= 1; heal = 0.0; stats.hurt += 1; rig.tired = 1.0; Sound.at("hurt", rig.head(), 2); for h in rig.hands: h.buzz(1.0, 0.25)
	rig.velocity += (rig.global_position - by.global_position).normalized() * 5.0
	var i: Item = null
	for h in rig.hands: if h.item is Letters.Find: i = h.item; h.item = null
	if i == null and rig.bag.size(): i = rig.bag[-1]
	if i: rig.forget(i); i.hand = null; i.where = "creel"; i.freeze = true; i.reparent(by.body); i.position = Vector3(0, 0.55, 0.55); i.scale = Vector3.ONE; i.visible = true; by.creel.append(i); Sound.at("tin", rig.head(), 0)
	if health <= 0: sleep(true)

func ending() -> void:
	await get_tree().create_timer(3.0).timeout; life.boats_out()
	for i in 5: Sound.at("window_%d" % (i + 1), Vector3(-20 + i * 12, 4, 60), 8, 1, 80); await get_tree().create_timer(0.9).timeout

func played(p: Vector3) -> void:                          # the cornet, at the top of the tower
	if p.y > -2.0 and p.z > -30.0 and not blown.has("bruno"): blown.bruno = true; await get_tree().create_timer(1.6).timeout; life.toll()

## ---- what the rest asks for ----
func may_sail() -> bool: return clock < 0.0 or clock >= 720.0
func noise(p: Vector3, r: float) -> void:
	life.startle(p, r)
	for h in herons: h.hear(p, r)
func at_shelf() -> bool: return rig.head().distance_to(letters.slot(2)) < 2.6
func at_bed() -> bool: return Vector2(rig.global_position.x + 3.2, rig.global_position.z + 91.6).length() < 1.7 and rig.global_position.y > 0.6
func shelve(h: Hand, i: Item) -> bool:
	if i is Letters.Letter: h.item = null; letters.hang(i); Sound.at("paper", i.global_position, -8); return true
	if i == lantern: h.item = null; hook_lantern() if boat.aboard else belt_lantern(); return true
	if i is Letters.Find:
		var near := false
		for k in 5: near = near or i.global_position.distance_to(letters.slot(k) + Vector3.UP * 0.12) < 0.5
		if near or (not vr and at_shelf()): letters.shelve(i); save(); return true
	return false
func hook_lantern() -> void:
	rig.forget(lantern); if lantern.hand: lantern.hand.item = null
	lantern.taken(null); lantern.where = ""; lantern.reparent(boat.visual, false); lantern.transform = Transform3D(Basis.IDENTITY, boat.hook)
func belt_lantern() -> void: lantern.taken(null); lantern.where = ""; lantern.reparent(rig.belt, false); lantern.transform = Transform3D(Basis.IDENTITY, Vector3(-0.17, 0.02, -0.16)); Sound.at("tin", lantern.global_position, -12)
func lantern_to_hand() -> void:
	var h := rig.hands[1]
	if h.item == lantern: shelve(h, lantern)
	elif h.item == null: h.take(lantern); h.grip = 1.0; h.gripped = true
func drop_rounds(p: Vector3) -> void:
	for k in 2:
		var b := Item.make("cartridge_box", 0.3); b.title = "rounds"; b.soft = "tin"; add_child(b); b.global_position = p + Vector3(0.25 * k, 0.3, 0); loose.append(b)

## ---- time ----
static func along(t: Array, x: float) -> float:
	for i in t.size() - 1: if x < t[i + 1][0]: var k: float = clampf((x - t[i][0]) / (t[i + 1][0] - t[i][0]), 0, 1); return lerpf(t[i][1], t[i + 1][1], k)
	return t[-1][1]

func horn(n: int) -> void:
	for i in n: Sound.at("horn", Vector3(240, 6, 58), 14, 1, 160); if n > 1: await get_tree().create_timer(4.5).timeout

func _physics_process(d: float) -> void:
	if not started: return
	if wait >= 0.0: wait -= d; if wait < 0.0: clock = 0.0
	if clock >= 0.0:
		var was := clock; clock += d * pace; if was < 0.001: was = -1.0
		for t in HORNS: if was < t and clock >= t: horn(HORNS[t])
		var y0 := world.water; var y := along(TIDE, clock); world.set_water(y); world.set_evening(along(LATE, clock)); life.falling = y < y0 - 1e-5; life.alarm = clock < 200.0 or clock > 400.0 and clock < 722.0
		if y0 >= -0.6 and y < -0.6 or y0 < -0.6 and y >= -0.6: life.toll()
		for i in mini(3, 1 + day): if was < 88.0 + i * 22.0 and clock >= 88.0 + i * 22.0: var h := Heron.new(BEATS[i]); add_child(h); h.start(DOORS[i]); herons.append(h)
		if was < 560.0 and clock >= 560.0: for h in herons: if h.state != Heron.DOWN: h.path = Heron.route(Heron.nearest(h.global_position), "Z"); h.enter(Heron.LEAVE)
		for h in herons.duplicate():
			if world.water > h.global_position.y + 6.5:
				for i in h.creel: letters.put_back(i)
				herons.erase(h); h.queue_free()
	lake(d)
	heal += d; if health < 3 and heal > 45.0: heal = 0.0; health += 1
	rig.lens = 0.0; for h in herons: rig.lens = maxf(rig.lens, h.alarm)
	# to bed: a hand on the blanket, held there
	var bed := false
	if vr: for h in rig.hands: bed = bed or (h.gripped and h.item == null and Vector2(h.global_position.x + 3.2, h.global_position.z + 91.6).length() < 1.1 and h.global_position.y < 2.4)
	sleepy = sleepy + d if bed and at_bed() else 0.0
	if sleepy > 1.0: sleepy = 0.0; sleep()
	for i: Item in loose.duplicate(): if is_instance_valid(i) and i.where == "hand": rig.ammo += 6; i.hand.item = null; loose.erase(i); i.queue_free(); Sound.at("round", rig.head(), -4)
	if lantern.where == "" and lantern.get_parent() == self: belt_lantern()

## The water takes you, unless the boat is there to be climbed into.
func lake(d: float) -> void:
	if rig.busy or boat.aboard: swim = 0.0; return
	var deep := world.water - rig.global_position.y
	swim = swim + d if deep > 1.05 else maxf(swim - d, 0.0)
	if swim > 0.3 and rig.global_position.distance_to(boat.global_position) < 4.6 and (boat.s >= 1.0 or boat.s <= 0.0): haul()
	elif swim > 9.0:
		if clock < 0.0 or clock > 730: rig.place(world.ground(Vector3(0, 2, -84)), PI); swim = 0.0
		else: swept()
	if clock >= 722.0 and not boat.aboard and rig.global_position.z > -50.0 and swim <= 0.0:       # dry, on top of the tower
		sleep()
func haul() -> void: stats.hauled += 1; swim = 0.0; Sound.at("splash", rig.global_position, 0); rig.place(boat.global_transform * Vector3(0, 0.45, 0.3), rig.flat_yaw)

## ---- desk help, and keeping up with a headset ----
func add_hint() -> void:
	var c := CanvasLayer.new(); add_child(c); hint = Label.new(); c.add_child(hint); hint.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE, 60); hint.grow_horizontal = Control.GROW_DIRECTION_BOTH; hint.add_theme_font_size_override("font_size", 22); hint.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.6)); hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var dot := ColorRect.new(); dot.size = Vector2(4, 4); dot.color = Color(1, 1, 1, 0.55); c.add_child(dot); dot.set_anchors_and_offsets_preset(Control.PRESET_CENTER)

func _process(d: float) -> void:
	if not started: return
	world.adapt(rig.cam.global_position, d, -rig.cam.global_basis.z)
	var eye := rig.cam.global_position
	if Engine.get_process_frames() % 7 == 0 or eye.distance_squared_to(eye_was) > 4.0: world.drown(eye)      # at once, when something has carried you off
	eye_was = eye
	if not vr:
		var mv := Vector2(Input.get_axis("ui_left", "ui_right"), 0) if false else Vector2(float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)), float(Input.is_physical_key_pressed(KEY_W)) - float(Input.is_physical_key_pressed(KEY_S)))
		if DisplayServer.get_name() != "headless" and rig.aim_at == Vector3.INF and not "--bot" in OS.get_cmdline_user_args():
			rig.move_in = mv; rig.run_in = Input.is_physical_key_pressed(KEY_SHIFT); boat.pull_in = (1.0 if Input.is_physical_key_pressed(KEY_SPACE) else 0.0) * (1.0 if clock < 0.0 else -1.0)
			if at_bed() and Input.is_physical_key_pressed(KEY_B): sleep()
		var i := rig.pointed(); var held := rig.hands[0].item
		hint.text = "Space  pull the rope" if boat.aboard and boat.can_go() and (boat.s < 1.0 if clock < 0.0 else boat.s > 0.0) else "E  " + i.title if i and i.title != "" and held == null else "E  put on the shelf" if held is Letters.Find and at_shelf() or rig.bag.size() and at_shelf() else "B  sleep" if at_bed() else ""
	if vr:
		var hz := (XRServer.primary_interface as OpenXRInterface).display_refresh_rate          # walking judders if the world steps at another rate than the headset
		if hz > 40.0 and Engine.physics_ticks_per_second != roundi(hz): Engine.physics_ticks_per_second = roundi(hz)
		slow = lerpf(slow, RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()), 0.02)
		if Engine.get_process_frames() % 180 == 179: quality(level + 1 if slow > 870.0 / Engine.physics_ticks_per_second else level - 1 if slow < 480.0 / Engine.physics_ticks_per_second else level)

func quality(l: int) -> void:
	l = clampi(l, 0, 4); if l == level: return
	level = l
	for p in world.pooled: p[0].layers = 1 if l < 1 else 0
	get_viewport().scaling_3d_scale = [1.0, 1.0, 0.88, 0.8, 0.72][l]
	for m in world.mirrored: m.layers = 1 if l < 4 else 0
