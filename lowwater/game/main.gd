class_name Main extends Node3D
## One evening: out on the rope, down with the lake, back before it is.
const HORNS := {0.0: 1, 400.0: 1, 540.0: 2}
const TIDE := [[0, 0.0], [1, -0.03], [2, -0.12], [3, -0.27], [4, -0.48], [75, -17.5], [120, -21.5], [170, -25.0], [200, -27.4], [420, -27.4], [450, -25.0], [540, -21.5], [636, -17.66], [638, -17.5], [640, -17.24], [642, -16.9], [716, -0.44], [717, -0.25], [718, -0.11], [719, -0.03], [720, 0.0]]          # it sets off gently, and comes to rest
const WET := [[0, 0.0], [75, -6.0], [110, -15.5], [213, -18.5], [338, -22.5]]          # the town dries behind the water, from the roofs down
const LATE := [[0, 0.05], [75, 0.20], [420, 0.75], [720, 1.0]]
# Where the Herons go, a set for each day in turn, and by which road each comes in. Never past the boat as you land.
const BEATS := [[["L", "M", "O", "P", "K"], ["B", "D", "F", "H"], ["J2", "R", "J", "E"]], [["S", "T", "R", "J2"], ["M", "N", "G", "K"], ["A", "C", "I", "F"]], [["E", "F", "C", "A"], ["O", "M", "Y", "Q"], ["T", "V", "S", "R"]]]
const DOORS := [["Z", "Z", "X"], ["X", "Z", "Z"], ["Z", "Z", "X"]]
const SAVE := "user://save.json"
const BED := Vector3(-1.6, 1.3, -91.3)
static var it: Main

var world: World
var rig: Rig
var boat: Boat
var letters := Letters.new()
var life: Life
var herons: Array[Heron] = []
var gun: Revolver
var lantern: Lantern
var lamp: OmniLight3D
var loose: Array[Item] = []            # rounds a Heron dropped
var odds: Array[Odd] = []
var clock := -1.0                      # seconds since the first horn; < 0 before
var wait := -1.0                       # the boat has arrived: the horn is coming
var pace := 1.0
var haste := 0.0                       # how much faster, for hands on the rope
var day := 1
var started := false
var health := 3
var heal := 0.0
var swim := 0.0; var ears := 0.0          # how long you have been out of your depth; whether your ears are under
var blown := {}
var vr := false
var hint: Label
var slow := 0.0
var level := 0
var saving := true
var stats := {hurt = 0, swept = 0, hauled = 0}
var sleepy := 0.0
var pulse := 0.0
var veiled := false                    # the dashboard is up
var off := false                       # the headset has been taken off
var wake_to := Vector3.ZERO; var was_up := false
var lag := 0.0                         # how far the sun is behind: hands on the rope hurry the water, not the evening
var unseen := false                    # you were put to bed, or woke, with nobody in the headset
var best := 0.0                        # the highest rate the headset has run at
signal woke

var eye_was := Vector3.INF
func _init() -> void: it = self; name = "Main"

func _ready() -> void:
	var args := OS.get_cmdline_user_args(); var xr := XRServer.find_interface("OpenXR")
	vr = xr != null and xr.is_initialized() and not "--desk" in args
	add_child(Sound.new()); world = World.new(); add_child(world); add_child(Fx.new())
	if vr: xr.connect("session_visible", func() -> void: veiled = true; away(true)); xr.connect("session_focussed", func() -> void: veiled = false; away(off or dozed)); xr.connect("user_presence_changed", worn); for q in ["instance_exiting", "session_loss_pending"]: xr.connect(q, get_tree().quit)          # closed from the dashboard, or SteamVR itself has gone
	if vr: get_viewport().use_xr = true; RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true); DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED); Engine.physics_ticks_per_second = 90
	if vr: var w := Timer.new(); w.process_mode = Node.PROCESS_MODE_ALWAYS; w.wait_time = 0.5; w.autostart = true; w.timeout.connect(watch); add_child(w)
	rig = Rig.new(vr); add_child(rig); boat = Boat.new(); add_child(boat); life = Life.new(); add_child(life); add_child(letters)
	rig.busy = true
	boat.arrived.connect(func() -> void: if clock < 0.0 and wait < 0.0: wait = 3.0)
	boat.grounded.connect(func() -> void: life.strand(); Sound.at("descent", boat.global_position, -8, 1, 30))
	await get_tree().physics_frame; await get_tree().physics_frame
	var s := recall(); day = int(s.day); letters.lost = int(s.lost); letters.start(s.back, s.due)
	odds = Odd.strew(); for a: Array in s.odds: if a[0] < odds.size(): odds[a[0]].lie(Transform3D(Basis(Quaternion(a[4], a[5], a[6], a[7])), Vector3(a[1], a[2], a[3])))
	gun = Revolver.create(); add_child(gun); rig.holster_it(gun); for i in 6: gun.chamber[i] = 1 if i < int(s.gun) else 0
	gun.show_rounds(); rig.ammo = int(s.ammo) - gun.live()
	lantern = Lantern.create(); add_child(lantern); lamp = lantern.lamp; for q in lantern.get_children(): if q.name == "flame": world.reflect(q.mesh, q)          # brightest of all in the water
	await warm()
	if vr: await rig.donned()
	else: add_hint()
	started = true; morning()

## Everything that would first be seen in the middle of an evening is seen now, in the dark, so that nothing has to be fetched or compiled then.
var kept := []
func warm() -> void:
	var c := rig.cam.global_transform; var at := c.origin - c.basis.z * 6.0
	var h := Heron.new(["M"]); add_child(h); h.set_physics_process(false); h.global_position = at; h.head.global_transform = Transform3D(c.basis, at)
	var box := Item.make("cartridge_box"); World.block(box); add_child(box); box.freeze = true; box.global_position = at; box.remove_from_group("items")
	var g := Transform3D(c.basis, c.origin - c.basis.z * 2.0); Fx.smoke(g.origin, Vector3.UP); Fx.ring(g.origin); Fx.tracer(g.origin, at); Fx.casing(g, Vector3.ZERO)
	life.alarm = true; life.open = 1.0; world.lake.visible = true
	for i in 4: await get_tree().process_frame
	life.alarm = false; life.open = 0.0
	for m in h.find_children("*", "GeometryInstance3D", true, false) + box.find_children("*", "GeometryInstance3D", true, false):
		if m is MeshInstance3D: kept.append(m.mesh)
		elif m is MultiMeshInstance3D: kept.append(m.multimesh.mesh)
		if m.material_override is ShaderMaterial: kept.append(m.material_override.shader)
	h.queue_free(); box.queue_free(); await get_tree().process_frame

## ---- the day ----
func morning() -> void:
	clock = -1.0; wait = -1.0; health = 3; swim = 0.0; blown.clear(); life.alarm = false; for b in life.boats: b[0].queue_free()
	for f in life.fish: f.n.visible = false
	life.boats.clear(); life.falling = false; life.rising = false; sleepy = 0.0; haste = 0.0; rig.lids = 0.0
	for h in herons: for i in h.creel: letters.put_back(i)
	for h in herons: h.queue_free()
	herons.clear()
	for i in loose: if is_instance_valid(i): rig.forget(i); i.queue_free()
	loose.clear()
	for f: Item in letters.finds.values():
		if f.where == "shelf": continue
		if f.where == "bag" or letters.back.has(f.part) or brought(f.global_position): letters.shelve(f)      # somebody has tidied up
		else: letters.put_back(f)
	var n := 0
	for o in odds:          # what you put down at home is yours; what you brought and forgot is stood on the bench; the rest goes back
		var here := o.where == "" and o.global_position.z < -87.0 and o.global_position.y > 0.2
		if not here and (o.where == "bag" or o.where == "" and brought(o.global_position) and o.global_position.distance_to(o.home.origin) > 0.05) and n < 7: o.lie(Odd.on(o.part, Odd.TIDY + Vector3(0, 0, 0.27 * n), 0.4 * n, o.flat)); n += 1
		elif not here: o.lie()
	# the last of them home, and nobody has seen its window lit: you wake again the same night, and see it from your bed
	var night := letters.back.size() == Letters.ALL.size() and not letters.due.is_empty(); if night: clock = 760.0; if was_up: day -= 1
	was_up = true; lag = 0.0; letters.sat = 0.0
	var news := letters.post(night)                           # the first new thing on the board, if there is one
	world.which = 0 if night else day - 1; world.set_evening(1.0 if night else 0.05); world.set_wet(-60.0); world.set_water(World.FULL); boat.s = 0.0; boat.speed = 0.0; boat.aground = false; boat.place(); hook_lantern()
	if gun.where != "holster": rig.holster_it(gun)
	rig.ammo = maxi(rig.ammo, 12)
	wake_to = (letters.windows[letters.due[-1]] if night else letters.board[0]).global_position; rig.place(BED, atan2(BED.x - wake_to.x, BED.z - wake_to.z)); unseen = get_tree().paused or not rig.tracked(); rig.move_in = Vector2.ZERO; rig.busy = false; rig.fade(0.0, 2.5); save(); woke.emit()
	if night: return
	await get_tree().create_timer(1.7, false).timeout                 # the board is what you wake to; it stirs, the more so with something new on it
	for i in (3 if news else 1): Sound.at("paper", (news if news else letters.board[0]).slot.origin, 0 if news else -6, 1, 4); await get_tree().create_timer(0.45, false).timeout

## Is it home, or in the boat? Then it stays.
func brought(p: Vector3) -> bool: var q := boat.global_transform.affine_inverse() * p; return p.z < -62.0 and p.y > -0.5 or absf(q.x) < 1.1 and absf(q.z) < 2.8 and q.y > -0.1 and q.y < 1.5

func save() -> void:
	if not saving: return
	var f := FileAccess.open(SAVE + ".new", FileAccess.WRITE); if f == null: push_warning("can't write to " + OS.get_user_data_dir()); return
	var with := letters.finds.values().filter(func(i: Item) -> bool: return clock >= 720.0 and boat.s <= 0.0 and i.where != "creel" and not letters.back.has(i.part) and (i.where == "bag" or brought(i.global_position))).map(func(i: Item) -> String: return i.part)          # home again with it: it's yours, even if you stop here
	var mine := []; for i in odds.size(): var o := odds[i]; var p := o.global_position; if o.where == "" and p.z < -87.0 and p.y > 0.2 and p.distance_to(o.home.origin) > 0.05: var q := o.global_basis.orthonormalized().get_rotation_quaternion(); mine.append([i, p.x, p.y, p.z, q.x, q.y, q.z, q.w])
	var text := JSON.stringify({odds = mine, day = day, lost = letters.lost, back = letters.back + with, due = letters.due + with, ammo = rig.ammo + gun.live() + rig.hands.reduce(func(a: int, h: Hand) -> int: return a + ((h.item as Rounds).n if h.item is Rounds else 0), 0), gun = gun.live()}); f.store_string(text); f.close()
	if FileAccess.get_file_as_string(SAVE + ".new") != text: push_warning("the save was not written"); return
	DirAccess.rename_absolute(SAVE, SAVE + ".old"); DirAccess.rename_absolute(SAVE + ".new", SAVE)          # all of it or none of it, and the one before it is still there

## What was saved, as far as it makes sense. One that doesn't is kept to one side, and never stops the game.
func recall() -> Dictionary:
	var s := {day = 1.0, lost = 0.0, back = [], due = [], odds = [], ammo = 24.0, gun = 6.0}; var r := {}; var bad := false; if not saving: return s
	for p: String in [SAVE, SAVE + ".new", SAVE + ".old"]:          # the machine may have stopped halfway through writing one
		var j := JSON.new(); if FileAccess.file_exists(p) and j.parse(FileAccess.get_file_as_string(p)) == OK and j.data is Dictionary: r = j.data; break
		bad = bad or p == SAVE and FileAccess.file_exists(p)
	if r.is_empty() and not FileAccess.file_exists(SAVE): return s
	for k in s:
		if typeof(r.get(k)) == typeof(s[k]): s[k] = r[k]
		elif k not in ["due", "gun", "lost", "odds"] or r.has(k): bad = true                    # older saves don't have them
	var known := Letters.ALL.map(func(a: Dictionary) -> String: return a.part); var back: Array[String] = []
	for k: Variant in s.back: if k is String and k in known and k not in back: back.append(k)
	s.due = s.due.filter(func(k: Variant) -> bool: return k is String and k in back); s.back = back; s.day = clampf(s.day, 1.0, 1e6); s.ammo = clampf(s.ammo, 0.0, 999.0); s.gun = clampf(s.gun, 0.0, minf(s.ammo, 6.0))
	s.odds = s.odds.filter(func(a: Variant) -> bool: return a is Array and a.size() == 8 and a.all(func(q: Variant) -> bool: return q is float and is_finite(q)) and a[0] >= 0 and a[0] < 200 and Vector3(a[1], a[2] - 1.0, a[3] + 95.0).length() < 40.0 and absf(Quaternion(a[4], a[5], a[6], a[7]).length() - 1.0) < 0.01)
	if bad: DirAccess.copy_absolute(SAVE, SAVE + ".bad")
	return s

func sleep(lost := false) -> void:
	if rig.busy: return
	rig.busy = true
	for h in rig.hands: var i := h.item; rig.let_go(h); if not lost and i is Letters.Find and i.where == "": i.where = "bag"          # you still have it when you wake
	Sound.hush("descent", 1.5)
	await rig.fade(1.0, 1.6).finished
	if lost: for i in rig.bag.duplicate(): letters.put_back(i)
	if lost and health <= 0: await carried()
	letters.bad = lost; letters.lost += int(lost)
	day += 1; await get_tree().create_timer(0.8, false).timeout; morning()

## In the dark, after the third blow: you are picked up, and walked down to the water, and put down. They're tidy like that.
func carried() -> void:
	var p := rig.head(); Sound.at("step_mud", p + Vector3.DOWN, 2, 0.7); Sound.after(0.5, "servo", p + Vector3.UP, -4, 0.7); Sound.after(0.9, "creak", p, -6, 0.8)
	for i in 6: Sound.after(1.5 + i * 0.7, "thud", p + Vector3(0.8 - i % 2 * 1.6, -3.0, 0), -5, 0.8); Sound.after(1.5 + i * 0.7, "clank" if i < 3 else "splash", p + Vector3(0.8 - i % 2 * 1.6, -3.0, 0), -8, 0.65); Sound.after(1.85 + i * 0.7, "tin", p + Vector3.UP * 0.5, -20, 0.9)
	Sound.after(5.7, "servo", p + Vector3.UP, -6, 0.6); Sound.after(6.3, "step_mud", p + Vector3.DOWN, -2, 0.8); await get_tree().create_timer(6.8, false).timeout

func swept() -> void:
	if rig.busy: return
	stats.swept += 1; Sound.at("swept", rig.head(), -5); sleep(true)

func hurt(by: Heron) -> void:
	if rig.busy: return
	health -= 1; heal = 0.0; stats.hurt += 1; rig.tired = 1.0; Sound.at("hurt", rig.head(), 0); for h in rig.hands: h.buzz(1.0, 0.25)
	if not vr: rig.velocity += (rig.global_position - by.global_position).normalized() * 5.0          # in a headset the dark after a blow says it
	var i: Item = null
	for j in rig.bag: if j is Letters.Find: i = j
	for h in rig.hands: if h.item is Letters.Find: i = h.item
	if i: by.steal(i)
	if health <= 0: sleep(true)

## The dashboard is up, or the headset is off: the evening waits, and nobody drops anything because their hands went away.
func worn(on: bool) -> void:
	if on or rig.was_on: rig.was_on = true; off = not on; away(off or veiled or dozed)

## Not every headset can tell that it's been taken off. No living head is this still for ten seconds.
var dozed := false; var still := 0; var head_was := Transform3D.IDENTITY
func watch() -> void:
	if not started: return
	var stirs := rig.stirred(head_was); head_was = rig.cam.transform; still = 0 if stirs and not dozed else still + (-1 if stirs else 1)
	if dozed and stirs and still < 18: dozed = false; still = 0; away(off or veiled)
	elif not dozed and still >= 20: dozed = true; away(true)
	still = mini(still, 20)
func away(gone: bool) -> void:
	for h in rig.hands:
		if gone: h.keep = h.item != null
		else: boat.slack = 0.35; h.last = Transform3D.IDENTITY; h.hist.clear(); h.was_at = Vector3.INF          # it was put down and picked up, it didn't swing
	if not gone and unseen and (clock < 0.0 or clock >= 760.0) and rig.global_position.distance_to(BED) < 0.5: unseen = false; rig.place(BED, atan2(BED.x - wake_to.x, BED.z - wake_to.z))          # so you do wake facing the board
	elif not gone and started and Vector2(rig.head().x - rig.global_position.x, rig.head().z - rig.global_position.z).length() > 0.6: rig.recentre()          # put on again somewhere else in the room
	get_tree().paused = gone and started

func ending() -> void:
	await get_tree().create_timer(2.76, false).timeout; if clock < 0.0: return
	life.boats_out()          # on the beat
	for i in 5: Sound.at("window_%d" % (i + 1), Vector3(-20 + i * 12, 4, 60), -2, 1, 80); await get_tree().create_timer(0.92, false).timeout          # two beats apart, so they make a round

func played(p: Vector3) -> void:                          # the cornet, at the top of the tower
	if p.y > -2.0 and Vector2(p.x - life.bell.position.x, p.z - life.bell.position.z).length() < 4.0 and not blown.has("bruno"): blown.bruno = true; await get_tree().create_timer(1.6, false).timeout; life.toll()

## ---- what the rest asks for ----
func may_sail() -> bool: return clock < 0.0 or clock >= 720.0
func noise(p: Vector3, r: float) -> void:
	for g: Life.Gull in life.gulls: if g.perch >= 0 and g.p.distance_to(p) < r * 0.6: g.up_from(p)
	for h in herons: h.hear(p, r)
func at_shelf() -> bool: return rig.head().distance_to(letters.slot(2)) < 2.6
## What a hand can hold that isn't a thing: the quilt, the rope of the church bell.
func tug_at(h: Hand) -> String:
	var p := h.holder.global_position; var b := life.bell.position
	if absf(p.x + 3.2) < 0.65 and absf(p.z + 91.6) < 1.15 and p.y > 1.2 and p.y < 2.05: return "quilt"
	return "bell" if Vector2(p.x - b.x - 0.70, p.z - b.z - 0.62).length() < 0.2 and p.y < b.y and p.y > b.y - 3.9 else ""
func late() -> bool: return clock >= 200.0                # the lake has been down: there is an evening to sleep off
func at_bed() -> bool: return Vector2(rig.global_position.x + 3.2, rig.global_position.z + 91.6).length() < 1.7 and rig.global_position.y > 0.6
func shelve(h: Hand, i: Item) -> bool:
	if i is Letters.Letter: h.item = null; letters.hang(i); Sound.at("paper", i.global_position, -4); h.buzz(0.2, 0.03); return true
	if i == lantern:
		h.item = null; if boat.aboard: hook_lantern(); Sound.at("lantern", lantern.global_position, -6)
		else: belt_lantern()
		return true
	if i is Letters.Find:
		var near := false
		for k in 5: near = near or i.global_position.distance_to(letters.slot(k) + Vector3.UP * 0.12) < 0.5
		if near or (not vr and at_shelf()): letters.shelve(i); h.buzz(0.5, 0.06); save(); return true
	return false
func hook_lantern() -> void:
	rig.forget(lantern); if lantern.hand: lantern.hand.item = null
	lantern.taken(null); lantern.where = ""; lantern.visible = true; lantern.reparent(boat.visual, false); lantern.transform = Transform3D(Basis(Vector3.UP, PI / 2), boat.hook)
func belt_lantern() -> void: lantern.taken(null); lantern.where = "belt"; lantern.reparent(rig.belt, false); lantern.transform = Transform3D(Basis.IDENTITY, Vector3(-0.09, 0.0, -0.135)); Sound.at("lantern", lantern.global_position, -8)
func lantern_to_hand() -> void:
	var h := rig.hands[1]
	if h.item == lantern: shelve(h, lantern)
	elif h.item == null and (lantern.where == "belt" or lantern.global_position.distance_to(rig.head()) < 2.6): h.take(lantern); h.grip = 1.0; h.gripped = true
func drop_rounds(p: Vector3) -> void:
	for k in 2:
		var b := Item.make("cartridge_box", 0.3); b.title = "rounds"; b.soft = "tin"; World.block(b.mesh).visible_instance_count = 6; add_child(b); b.global_position = p + Vector3(0.25 * k, 0.3, 0); loose.append(b)

## ---- time ----
static func along(t: Array, x: float) -> float:
	for i in t.size() - 1: if x < t[i + 1][0]: var k: float = clampf((x - t[i][0]) / (t[i + 1][0] - t[i][0]), 0, 1); return lerpf(t[i][1], t[i + 1][1], k)
	return t[-1][1]

func horn(n: int) -> void:
	for i in n: Sound.at("horn", Vector3(240, 6, 58), 0, 1, 160); if n > 1: await get_tree().create_timer(6.0, false).timeout; if clock < 0.0: return          # and by then it may be another day

func _physics_process(d: float) -> void:
	if not started: return
	if wait >= 0.0 and boat.aboard: wait -= d; if wait < 0.0: clock = 0.0
	if clock >= 0.0:
		var was := clock; clock += d * (pace + haste); if was < 0.001: was = -1.0
		for t in HORNS: if was < t and clock >= t: horn(HORNS[t])
		var y0 := world.water; var y := along(TIDE, clock); world.set_water(y); lag = maxf(lag + d * haste - d * pace * 0.6, 0.0); world.set_evening(along(LATE, clock - lag))
		if clock < 420.0: world.set_wet(maxf(y, along(WET, clock)))
		life.falling = y < y0 - 1e-5; life.rising = y > y0 + 1e-5; life.surfaced(y0, y); life.alarm = clock < 200.0 or clock > 400.0 and clock < 722.0
		if y0 >= -0.6 and y < -0.6 or y0 < -0.6 and y >= -0.6: life.toll()          # its rope hangs down the tower into the lake: when that moves, it pulls
		if y0 >= -3.2 and y < -3.2: life.toll(0.8)
		var set_ := (day - 1) % BEATS.size()
		for i in mini(3, 1 + day): if was < 88.0 + i * 22.0 and clock >= 88.0 + i * 22.0: var h := Heron.new(BEATS[set_][i]); add_child(h); h.start(DOORS[set_][i]); herons.append(h)
		if clock >= 560.0: for h in herons: h.off_home(was < 560.0)
		for h in herons.duplicate():
			if world.water > h.global_position.y + 6.5:
				for i in h.creel: letters.put_back(i)
				herons.erase(h); h.queue_free()
	lake(d)
	heal += d; if health < 3 and heal > 45.0: heal = 0.0; health += 1
	rig.lens = 0.0; for h in herons: rig.lens = maxf(rig.lens, h.alarm)
	pulse -= d * lerpf(0.9, 2.8, rig.lens)                   # your own heart, in both hands
	if pulse < 0.0 and rig.lens > 0.08: pulse = 1.0; for h in rig.hands: h.buzz(0.08 + 0.35 * rig.lens, 0.06)
	# to bed: a hand that took hold of the quilt, and keeps hold while your eyes close
	var bed := false; for h in rig.hands: bed = bed or h.tug == "quilt" and tug_at(h) == "quilt"
	if rig.busy: return
	sleepy = sleepy + d if bed and late() else maxf(sleepy - d * 3.0, 0.0)
	rig.lids = maxf(smoothstep(0.0, 2.2, sleepy) * 0.9, smoothstep(2.0, 9.0, swim) * 0.85); ears = smoothstep(-0.02, 0.08, world.water - rig.head().y); Sound.muffle(ears)
	if sleepy > 2.2: sleepy = 0.0; sleep()
	letters.far()
	for i: Item in loose.duplicate(): if is_instance_valid(i) and i.where == "hand": rig.ammo += 6; i.hand.item = null; loose.erase(i); i.queue_free(); Sound.at("round", rig.head(), -6)
	if lantern.where == "" and lantern.get_parent() == self: belt_lantern()

## The water takes you, unless the boat is there to be climbed into.
func lake(d: float) -> void:
	if rig.busy or boat.aboard: swim = 0.0; return
	var deep := world.water - rig.global_position.y
	swim = swim + d if deep > rig.draught() - 0.1 else maxf(swim - d, 0.0); if swim > 2.5 and fmod(swim, 2.1) < d: Sound.at("strain", rig.head(), swim - 11.0); Sound.at("dip", rig.head(), swim - 9.0); for h in rig.hands: h.buzz(0.05 * swim, 0.12)          # you hear yourself tire
	if swim > 0.3 and rig.global_position.distance_to(boat.global_position) < 4.6 and boat.floats(): haul()
	elif swim > 9.0:
		if clock < 0.0 or clock > 730: wait = -1.0; boat.go_home(); pulled_out(self, Vector3(0, 1.3, -86), PI, 2.0)      # washed up at home, and the boat with you
		else: swept()
	if clock >= 722.0 and not boat.aboard and rig.global_position.z > -50.0 and swim <= 0.0 and rig.is_on_floor() and rig.global_position.distance_to(boat.global_position) > 7.0:       # dry, on top of the tower: not on the plank, or just out of the lake
		sleep()
func haul() -> void: stats.hauled += 1; pulled_out(boat, Vector3(0, 0.45, 0.3))
## Out of the water by your own arms: your eyes shut, a heave, boards under your knees, the lake running off you.
func pulled_out(onto: Node3D, p: Vector3, yaw := INF, slow := 1.0) -> void:
	swim = 0.0; rig.busy = true; Sound.at("splash", rig.global_position, -2); await rig.fade(1.0, 0.35).finished
	rig.place(onto.global_transform * p, rig.facing() if yaw == INF else yaw); if onto == self: save()
	Sound.at("creak", rig.global_position, -4); Sound.at("cloth", rig.global_position, -6)
	await get_tree().create_timer(0.45, false).timeout; Sound.at("thud", rig.global_position, -9); Sound.at("splash", rig.global_position, -13); rig.busy = false; rig.fade(0.0, slow); for h in rig.hands: h.buzz(0.4, 0.08)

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
		var mv := Vector2(float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)), float(Input.is_physical_key_pressed(KEY_W)) - float(Input.is_physical_key_pressed(KEY_S)))
		if DisplayServer.get_name() != "headless" and rig.aim_at == Vector3.INF and not "--bot" in OS.get_cmdline_user_args():
			rig.low = Input.is_physical_key_pressed(KEY_C) or Input.is_physical_key_pressed(KEY_CTRL); rig.move_in = mv * (0.55 if rig.low else 1.0); rig.run_in = Input.is_physical_key_pressed(KEY_SHIFT) and not rig.low; boat.pull_in = (1.0 if Input.is_physical_key_pressed(KEY_SPACE) else 0.0) * (1.0 if clock < 0.0 and rig.cam.global_basis.z.z < 0.3 else -1.0)      # out, unless you look back at the jetty
			if at_bed() and late() and Input.is_physical_key_pressed(KEY_B): sleep()
		var i := rig.pointed(); var held := rig.hands[0].item
		hint.text = "R  load" if gun.where == "hand" and gun.live() == 0 and rig.ammo > 0 and not herons.any(func(h: Heron) -> bool: return h.state == Heron.PEEK) else "C  get down" if not rig.low and herons.any(func(h: Heron) -> bool: return h.state == Heron.PEEK and h.stare > 0.0) else "Space  pull the rope" if boat.aboard and boat.can_go() and (boat.s < 1.0 if clock < 0.0 else boat.s > 0.0) else ("Space  haul on the rope, to have the water gone sooner" if boat.going_down() else "Space  haul on the rope, to have the water back sooner") if boat.can_haul() else "E  " + i.title if i and i.title != "" and held == null else "click  throw      E  put down" if held is Odd else "E  put on the shelf" if held is Letters.Find and at_shelf() or rig.bag.size() and at_shelf() else "E  pull the bell rope" if held == null and rig.rope_ahead() != Vector3.INF else "B  sleep" if at_bed() and late() else ""
	if vr:
		var x := XRServer.primary_interface as OpenXRInterface; var hz := x.display_refresh_rate if x else 0.0; var fps := Engine.get_frames_per_second()
		if hz <= 40.0 and fps > 66.0: for r: float in [72.0, 75.0, 80.0, 90.0, 120.0, 144.0]: if absf(r - fps) < 2.0: hz = r          # it won't say: go by what we see
		# walking judders if the world steps at another rate than the headset
		if hz > 40.0 and Engine.physics_ticks_per_second != roundi(hz): Engine.physics_ticks_per_second = roundi(hz)
		best = maxf(best, maxf(hz, 72.0)); slow = lerpf(slow, RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()), 0.02)
		if Engine.get_process_frames() % 180 == 179: quality(level + 1 if slow > 870.0 / best else level - 1 if slow < 480.0 / best else level)

func quality(l: int) -> void:
	l = clampi(l, 0, 4); if l == level: return
	level = l
	for p in world.pooled: p[0].layers = 1 if l < 1 else 0
	get_viewport().scaling_3d_scale = [1.0, 1.0, 0.88, 0.8, 0.72][l]
	for m in world.mirrored: m.layers = 1 if l < 4 else 0
	lamp.shadow_enabled = l < 3
