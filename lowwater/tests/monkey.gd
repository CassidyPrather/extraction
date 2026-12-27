extends Node
## A monkey plays Low Water at random, and never stops checking. See monkey.sh.
## SEED=n DAYS=n [DESK=1] [PACE=1] [QUIT=0.15]     prints BUG lines; exits 0, or 7 when it "quit" in the middle to be started again on the same save
var m: Main
var r: Rig
var rng := RandomNumberGenerator.new()
var desk := false; var trace := OS.get_environment("TRACE") != ""
var tr: Array[XRControllerTracker] = []
var palm := [Vector3(0.25, 1.1, -0.3), Vector3(-0.25, 1.1, -0.3)]          # in the room
var turnto := [Basis.IDENTITY, Basis.IDENTITY]; var turned := [Basis.IDENTITY, Basis.IDENTITY]
var squeezer := false
var going := Vector3.ZERO; var run := false          # legs: which way, in the world
var turning := 0.0
var head_to := Vector3(0, 1.65, 0); var look_to := Vector2.ZERO; var look_yaw := 0.0
var mood := 0                                  # the rope: -1 home, 1 out, 0 leave it
var want: Item = null
var log_: Array[String] = []
var bugs := {}; var acts := {}; var days := 0; var secs := 0.0
var leave_at := 0.0; var careful := false
var rec := false          # not to be moved: something is being tried out
var t0 := Time.get_ticks_msec()

func env(k: String, d: float) -> float: return float(OS.get_environment(k)) if OS.get_environment(k) else d
func say(s: String) -> void:
	log_.append("%.0f/%.1f %s" % [secs, m.clock if m else 0.0, s]); if log_.size() > 14: log_.pop_front()
	if trace: print("  . %.0f/%.1f %s   %s" % [secs, m.clock if m else 0.0, s, r.global_position.snappedf(0.1) if r else ""])
	var k := s.get_slice(" ", 0); acts[k] = acts.get(k, 0) + 1
func bug(k: String, s: String) -> void:
	bugs[k] = bugs.get(k, 0) + 1
	if bugs[k] > 4: return
	print("BUG %s | %s | seed %d day %d t %.1f clock %.2f water %.2f me %s v %s aboard %s boat.s %.3f hands %s,%s bag %s | %s" % [k, s, int(env("SEED", 1)), m.day, secs, m.clock, m.world.water, r.global_position.snappedf(0.01), r.velocity.snappedf(0.1), m.boat.aboard, m.boat.s, nm(r.hands[0].item), nm(r.hands[1].item), r.bag.map(nm), " ; ".join(log_)])
func nm(i: Variant) -> String: return "-" if typeof(i) == TYPE_NIL else "FREED" if not is_instance_valid(i) else (i as Item).part

func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS; process_physics_priority = 1000; Engine.max_physics_steps_per_frame = 16; Engine.physics_ticks_per_second = int(env("HZ", 90)); rng.seed = int(env("SEED", 1)); seed(rng.seed); desk = env("DESK", 0) > 0
	m = Main.new(); m.process_mode = PROCESS_MODE_PAUSABLE; add_child(m); m.woke.connect(woke); await m.woke; r = m.rig; m.pace = env("PACE", 1.0)
	if env("SILENT", 0) > 0: Sound.it.takes.clear(); for q in m.find_children("*", "", true, false): if q is AudioStreamPlayer or q is AudioStreamPlayer3D: q.stop()          # run this fast on a busy machine, the engine's own mixer trips over itself now and then
	print("loaded in %.1f s real, day %d back %s due %s ammo %d" % [(Time.get_ticks_msec() - t0) * 0.001, m.day, m.letters.back, m.letters.due, r.ammo + m.gun.live()]); reloaded()
	bake(); print("baked at %.1f s" % ((Time.get_ticks_msec() - t0) * 0.001))
	if OS.get_environment("CASE"): await headset(); await call("c_" + OS.get_environment("CASE")); done(0); return
	squeezer = rng.randf() < 0.4
	if not desk: await headset(); arm(0); arm(1)
	else: desk_arms()
	plan(); begun = true; legs(); chaos()

func done(code: int) -> void:
	print("END seed %d days %d played %.0f s in %.0f s, actions %s, bugs %s" % [int(env("SEED", 1)), days, secs, (Time.get_ticks_msec() - t0) * 0.001, acts, bugs]); get_tree().quit(code)

## ---- the pretend headset ----
func headset() -> void:
	r.vr = true; r.set_process(false); r.set_physics_process(false); r.cam.rotation = Vector3.ZERO; r.cam.position = Vector3(0, 1.65, 0)
	for i in 2:
		var t := XRControllerTracker.new(); t.type = XRServer.TRACKER_CONTROLLER; t.name = ["right_hand", "left_hand"][i]; XRServer.add_tracker(t); tr.append(t)
		for pose in ["aim", "grip"]: var x := XRController3D.new(); x.tracker = t.name; x.pose = pose; r.origin.add_child(x); (r.ctrl if pose == "aim" else r.grips).append(x)
		put(i)
	r.place(r.global_position, PI); r.set_process(true); r.set_physics_process(true); await wait(0.3)
func put(i: int) -> void:
	var t := Transform3D(turned[i], palm[i]); for p in ["aim", "grip"]: tr[i].set_pose(p, t, Vector3.ZERO, Vector3.ZERO, XRPose.XR_TRACKING_CONFIDENCE_HIGH)
func squeeze(i: int, on: bool) -> void:
	if on: tr[i].set_input("grip", 1.0); tr[i].set_input("grip_force", 0.5 if squeezer else 0.0)
	else: tr[i].set_input("grip", 0.0); tr[i].set_input("grip_force", 0.0)
func button(i: int, k: String, on: bool) -> void: tr[i].set_input(k, on)
func trigger(i: int, v: float) -> void: tr[i].set_input("trigger", v)
func stick(walk: bool, v: Vector2, click := false) -> void: var i := (0 if r.swap else 1) if walk else (1 if r.swap else 0); tr[i].set_input("primary", v); tr[i].set_input("primary_click", click)
func step() -> void: await get_tree().physics_frame
func wait(s: float) -> void:
	var t := 0.0
	while t < s: await step(); t += dt() if not get_tree().paused else 0.0
func dt() -> float: return 1.0 / Engine.physics_ticks_per_second

## where a hand can get to
func shoulder(i: int) -> Vector3: return r.cam.position + Basis(Vector3.UP, r.cam.rotation.y) * Vector3(0.18 - 0.36 * i, -0.22, 0.0)
func reachable(i: int, w: Vector3) -> Vector3: var l := r.origin.global_transform.affine_inverse() * w; var s := shoulder(i); return s + (l - s).limit_length(0.78)
## moves a palm towards a place in the world, until it's there or time is up
func to(i: int, at: Callable, limit := 1.5, fast := 2.5) -> bool:
	var t := 0.0
	while t < limit:
		await step(); if get_tree().paused: continue
		t += dt(); var w: Vector3 = at.call(); if not w.is_finite(): return false
		var q := reachable(i, w); palm[i] = palm[i].move_toward(q, fast * dt()); if palm[i].distance_to(q) < 0.004: return (r.origin.global_transform * palm[i]).distance_to(w) < 0.03
	return false

## ---- arms ----
func arm(i: int) -> void:
	var h := r.hands[i]
	while true:
		await step()
		if get_tree().paused or r.busy or rec: squeeze(i, false) if rng.randf() < 0.01 else null; continue
		var a := pick(i, h); say("%s%d" % [a, i]) if a != "rope" else null
		turnto[i] = Basis.from_euler(Vector3(rng.randfn(0, 0.5), rng.randfn(0, 0.4) + look_yaw, rng.randfn(0, 0.5)))
		await call("a_" + a, i, h)

func pick(i: int, h: Hand) -> String:
	if mood != 0 and m.boat.aboard and (m.boat.can_go() or m.boat.can_haul()) and (h.item == null or rng.randf() < 0.1): return "rope" if rng.randf() < 0.97 else "idle"
	if is_instance_valid(want) and want != null and want.where in ["", "shelf"] and h.item == null and want.global_position.distance_to(r.head()) < 1.6 and rng.randf() < 0.8: return "take"
	var x := rng.randf(); var f := h.item is Letters.Find
	if careful and r.bag.size() and not near_shelf() and h.item == null and x > 0.5: return "idle"
	if careful and f and not near_shelf(): return "bag" if h.item.can_bag() and x < 0.8 else "idle"
	if f:
		if x < 0.35 and h.item.can_bag(): return "bag"
		if near_shelf() and x < 0.85: return "shelf"
		if x < 0.75: return "idle"
		if x < 0.80: return "throw"
		if x < 0.85: return "drop"
		if x < 0.90: return "swap"
		if x < 0.95: return "flail"
		return "spasm"
	if h.item is Revolver: return ["fire", "fire", "aim", "aim", "breakopen", "feed", "holster", "holster", "drop", "throw", "swap", "idle", "spasm", "flail", "bag"][rng.randi() % 15]
	if h.item is Rounds: return ["gun", "gun", "gun", "drop", "swap", "bag", "idle", "throw"][rng.randi() % 8]
	if h.item: return ["idle", "idle", "drop", "throw", "swap", "bag", "flail", "spasm", "shelf", "holster"][rng.randi() % 10]
	if near_shelf() and r.bag.size() and x < 0.5: return "bag"
	if careful and r.bag.size(): return ["idle", "idle", "take", "holster", "pouch", "lantern", "hold", "fire"][rng.randi() % 8]
	return ["idle", "idle", "idle", "take", "take", "take", "holster", "holster", "pouch", "bag", "swap", "flail", "spasm", "fire", "lantern", "hold"][rng.randi() % 16]
func near_shelf() -> bool: return r.head().distance_to(m.letters.slot(2)) < 2.4

func a_idle(i: int, _h: Hand) -> void: var o := Vector3(rng.randf_range(0.0, 0.5) * (1 - 2 * i), rng.randf_range(-1.0, -0.2), rng.randf_range(-0.6, 0.2)); await to(i, func() -> Vector3: return r.head() + Basis(Vector3.UP, r.facing()) * o, rng.randf_range(0.3, 2.0), 1.5)
func a_take(i: int, h: Hand) -> void:
	var c := get_tree().get_nodes_in_group("items").filter(func(q: Item) -> bool: return q.where in ["", "shelf", "belt"] and q.is_visible_in_tree() and q.global_position.distance_to(r.head()) < 1.7)
	var q: Item = want if is_instance_valid(want) and want in c and rng.randf() < 0.9 else c.pick_random() if c else null
	if c.size(): q = q if q == want else c[rng.randi() % c.size()]
	if q == null: await a_idle(i, h); return
	squeeze(i, false); if q.global_position.y < r.global_position.y + 0.6: head_to.y = 0.9
	await to(i, func() -> Vector3: return q.global_position if is_instance_valid(q) else Vector3.INF, 2.0); squeeze(i, true); await wait(0.15); head_to.y = 1.65
	if h.item == null and rng.randf() < 0.7: squeeze(i, false)
func a_holster(i: int, h: Hand) -> void: var had := h.item != null; squeeze(i, had); await to(i, func() -> Vector3: return r.grip_of(r.holster) + Vector3.UP * 0.03, 1.2); squeeze(i, not had); await wait(0.1)
func a_pouch(i: int, _h: Hand) -> void: squeeze(i, false); await to(i, func() -> Vector3: return r.pouch.global_position + Vector3.UP * 0.03, 1.2); squeeze(i, true); await wait(0.1)
func a_gun(i: int, _h: Hand) -> void:
	if not m.gun.opening and m.gun.hand and rng.randf() < 0.8: var k := r.hands.find(m.gun.hand); button(k, "ax_button", true); await wait(0.06); button(k, "ax_button", false)
	await to(i, func() -> Vector3: return m.gun.breech(), 1.0); await wait(rng.randf_range(0.0, 0.9)); if rng.randf() < 0.3: squeeze(i, false)
func a_feed(i: int, h: Hand) -> void:
	if h.item is Revolver and not h.item.opening: await a_breakopen(i, h)
	await to(i, func() -> Vector3: return r.pouch.global_position + (h.holder.global_position - m.gun.breech()).limit_length(0.3), 1.2); await wait(rng.randf_range(0, 1.2))
func a_bag(i: int, h: Hand) -> void:
	var had := h.item != null; if not had: squeeze(i, false)
	await to(i, func() -> Vector3: return r.bag_mouth() + (Vector3.ZERO if had else Vector3(rng.randf_range(-.1, .1), 0.1, rng.randf_range(-.2, .2))), 1.2); squeeze(i, not had); await wait(0.2)
func a_drop(i: int, _h: Hand) -> void: squeeze(i, false); await wait(0.2)
func a_throw(i: int, _h: Hand) -> void: var v := Vector3(rng.randfn(0, 1), rng.randfn(0.4, 0.6), rng.randfn(0, 1)).normalized() * 0.6; await to(i, func() -> Vector3: return r.head() - v * 0.6 + Vector3.DOWN * 0.3, 0.6); to(i, func() -> Vector3: return r.head() + v, 0.3, 6.0); await wait(0.12); squeeze(i, false); await wait(0.25)
func a_swap(i: int, h: Hand) -> void:
	var o := r.other(h); var k := 1 - i
	if h.item == null and o.item: squeeze(i, false); await to(i, func() -> Vector3: return o.holder.global_position, 1.0); squeeze(i, true); await wait(0.1); if rng.randf() < 0.7: squeeze(k, false)
	elif h.item: await to(i, func() -> Vector3: return r.head() + Basis(Vector3.UP, r.facing()) * Vector3(0, -0.4, -0.4), 0.7)
	await wait(0.1)
func a_flail(i: int, _h: Hand) -> void: for k in 4: var o := Vector3(rng.randfn(0, 0.5), rng.randfn(-0.4, 0.5), rng.randfn(0, 0.5)); await to(i, func() -> Vector3: return r.head() + o, 0.25, 7.0)
func a_spasm(i: int, _h: Hand) -> void:
	for k in 12: squeeze(i, rng.randf() < 0.5); trigger(i, rng.randf()); button(i, "by_button", rng.randf() < 0.3); await wait(rng.randf_range(0.01, 0.12))
	button(i, "by_button", false); trigger(i, 0.0)
func a_fire(i: int, _h: Hand) -> void: for k in rng.randi_range(1, 7): trigger(i, 1.0); await wait(0.07); trigger(i, 0.0); await wait(0.07)
func a_aim(i: int, h: Hand) -> void:
	var c: Array[Vector3] = []; for q in m.herons: c.append(q.head.global_position); for z in q.legs: c.append((z.knee as Node3D).global_position)
	for q: Item in get_tree().get_nodes_in_group("items"): if q.where in ["", "shelf"] and q.global_position.distance_to(r.head()) < 25.0: c.append(q.global_position)
	c.append(m.life.bell.global_position); var p := c[rng.randi() % c.size()]; await to(i, func() -> Vector3: return r.head() + (p - r.head()).normalized() * 0.5 + Vector3.DOWN * 0.1, 0.8)
	for k in 3:
		var a := h.global_position + Vector3.UP * Revolver.BORE; if a.distance_to(p) > 0.3: turnto[i] = r.origin.global_basis.inverse() * Basis.looking_at(p - a, Vector3.UP if absf((p - a).normalized().y) < 0.98 else Vector3.RIGHT); turned[i] = turnto[i]
		await wait(0.06)
	await a_fire(i, h)
func a_breakopen(i: int, _h: Hand) -> void: button(i, "ax_button", true); await wait(0.05); button(i, "ax_button", false); await wait(rng.randf_range(0.05, 0.4))
func a_shelf(i: int, _h: Hand) -> void: var k := rng.randi() % 5; await to(i, func() -> Vector3: return m.letters.slot(k) + Vector3.UP * 0.15, 1.5); squeeze(i, false); await wait(0.2)
func a_lantern(i: int, h: Hand) -> void: want = m.lantern; await a_take(i, h); want = null
func a_hold(i: int, _h: Hand) -> void:          # the quilt, the bell rope, whatever is there
	squeeze(i, false); var b := m.life.bell.position; var p := Vector3(-3.0, 1.75, -91.5) if r.global_position.z < -60 else Vector3(b.x + 0.70, 1.6, b.z + 0.62) if r.global_position.y > -1.0 else r.head() + Vector3(rng.randfn(0, 0.5), -0.5, rng.randfn(0, 0.5))
	await to(i, func() -> Vector3: return p, 1.0); squeeze(i, true); await to(i, func() -> Vector3: return p + Vector3.DOWN * 0.4 if p.z > -60 else p, 0.6); await wait(rng.randf_range(0.2, 3.0)); squeeze(i, false)
func a_rope(i: int, h: Hand) -> void:          # hand over hand, often badly
	var b := m.boat; var s := float(mood) if b.can_go() else -1.0; if h.item: squeeze(i, false); await wait(0.1)
	var z0 := -0.38 * s + rng.randfn(0, 0.05); var z1 := 0.28 * s; squeeze(i, false)
	await to(i, func() -> Vector3: return b.global_transform * Vector3(Boat.RING.x, Boat.RING.y + 0.08, z0), 0.8, 3.0); await to(i, func() -> Vector3: return b.global_transform * Vector3(Boat.RING.x, Boat.RING.y, z0), 0.3); squeeze(i, true); await wait(0.04)
	await to(i, func() -> Vector3: return b.global_transform * Vector3(Boat.RING.x, Boat.RING.y, z1), 0.9, rng.randf_range(0.8, 1.8)); if rng.randf() < 0.95: squeeze(i, false)

func desk_arms() -> void:
	while true:
		await wait(rng.randf_range(0.1, 1.2)); 
		var k: String = ["take", "take", "take", "take", "draw", "draw", "reload", "reload", "g", "lantern", "fire", "fire", "aim", "quick"][rng.randi() % 14]; say("desk_" + k)
		if want and is_instance_valid(want) and want.where == "" and want.global_position.distance_to(r.head()) < 2.4 and rng.randf() < 0.7: k = "take"
		match k:
			"take":
				var c := get_tree().get_nodes_in_group("items").filter(func(q: Item) -> bool: return q.where in ["", "shelf"] and q.global_position.distance_to(r.head()) < 2.4)
				if c and rng.randf() < 0.8: var q: Item = want if want in c else c[rng.randi() % c.size()]; look(q.global_position); await wait(0.1)
				key(KEY_E)
			"draw": key(KEY_1)
			"reload": key(KEY_R)
			"g": key(KEY_G)
			"lantern": key(KEY_F)
			"fire": for n in rng.randi_range(1, 8): r.hands[0].trigger = 1.0; await wait(0.06); r.hands[0].trigger = 0.0; await wait(0.06)
			"aim": if m.herons: look(m.herons[rng.randi() % m.herons.size()].head.global_position)
			"quick": key(KEY_1); key(KEY_R); await wait(rng.randf_range(0, 0.8)); key(KEY_1); key(KEY_E)
func key(k: Key) -> void: var e := InputEventKey.new(); e.keycode = k; e.pressed = true; r._unhandled_input(e)
func look(p: Vector3) -> void: var v := p - r.head(); r.flat_yaw = atan2(-v.x, -v.z); r.flat_pitch = atan2(v.y, Vector2(v.x, v.z).length())

## ---- legs ----
func plan() -> void:          # what sort of evening
	leave_at = [rng.randf_range(215, 330), rng.randf_range(215, 330), rng.randf_range(330, 600), rng.randf_range(560, 640), 9999.0][rng.randi() % 5]; careful = rng.randf() < 0.65; mood = 0; say("plan back at %.0f" % leave_at)
func boat_at(p: Vector3) -> Vector3: return m.boat.global_transform * p
func legs() -> void:
	var lazy := 0.0
	while true:
		await step(); going = Vector3.ZERO; want = null; if get_tree().paused or r.busy or rec: continue
		var x := rng.randf(); var c := m.clock; var home := r.global_position.z < -61.0 and not m.boat.aboard; var t := secs
		if m.boat.aboard:
			if m.boat.s <= 0.0 and (c >= 0.0): mood = 0; say("disembark"); await direct(boat_at(Vector3(0, 0, 6.5)), 5.0); continue
			if m.wait >= 0.0: mood = 0
			elif c < 0.0: mood = 1 if x < 0.93 else 0 if x < 0.97 else -1
			elif c >= 720.0: mood = -1 if x < 0.95 else 1
			elif m.boat.aground and c > leave_at: mood = -1
			else: mood = 0
			if x < (0.0015 if c >= 0.0 and c < 720.0 else 0.008) and m.boat.s > 0.02: say("overboard"); mood = 0; await direct(boat_at(Vector3(rng.randf_range(-0.3, 0.3), 0, 6.5)), 4.0); await direct(r.global_position + rand_dir() * 9.0, rng.randf_range(0, 11)); continue
			if m.boat.aground and c < leave_at and c >= 74.0: say("ashore"); await direct(boat_at(Vector3(0, 0, 6.8)), 6.0); continue
			var p := Vector3(rng.randf_range(0.2, 0.65), 0, rng.randf_range(-0.6, 0.6)) if mood else Vector3(rng.randf_range(-0.8, 0.8), 0, rng.randf_range(-2.4, 2.4)); await direct(boat_at(p), 1.0, true); await wait(rng.randf_range(0.5, 4)); continue
		mood = 0
		if home:
			if c >= 200.0 and (c >= 720 or x < 0.7):          # a thing or two to put away, then bed
				if x < 0.5 and (r.bag.size() or r.hands.any(func(h: Hand) -> bool: return h.item is Letters.Find)): say("shelf"); await go(m.letters.slot(rng.randi() % 5) + Vector3(0, -1, 0.75), 0.4, 40); await wait(5.0)
				elif x < 0.8: say("bed"); await go(Vector3(-2.3, 1.3, -91.5), 0.35, 60); if (rng.randf() < 0.6 or desk) and m.at_bed() and m.late(): m.sleep()
				else: await go(Vector3(-2.3, 1.3, -91.5), 0.35, 60); if not desk: rec = true; await quilt(); rec = false
				if x > 0.55: await wait(4.0)
				continue
			if c < 0.0 and (x < 0.75 or lazy > 120.0): say("toboat"); await go(Vector3(0, 0.75, -66.6), 0.5, 60); await direct(boat_at(Vector3(0, 0, rng.randf_range(-0.5, 1.0))), 6.0)
			elif x < 0.85: say("potter"); await go([m.letters.slot(2) + Vector3(0, -1, 0.8), Vector3(-0.9, 1.3, -94.5), Main.BED, Vector3(0, 1.1, -86), Vector3(0, 0.75, -70), Vector3(6, 0, -84), Vector3(-7, 0, -92)][rng.randi() % 7], 0.5, 30); await wait(rng.randf_range(0, 4))
			else: say("wander"); await direct(r.global_position + rand_dir() * 30.0, rng.randf_range(1, 8))
			lazy += secs - t; continue
		lazy = 0.0
		if c >= 0.0 and c > leave_at and c < 640.0: say("back"); await go(m.world.ground(boat_at(Vector3(0, 0, 6.6))), 0.6, 60); await direct(boat_at(Vector3(0, 0, 0.5)), 7.0); continue
		if x < 0.45:          # after something
			var f: Array = m.letters.finds.values().filter(func(q: Item) -> bool: return q.where == ""); if f.is_empty(): continue
			var q: Item = f[rng.randi() % f.size()]; say("fetch " + q.part); await go(q.global_position + Vector3.DOWN * 0.9, 0.6, 90); if q.where == "" and r.head().distance_to(q.global_position) < 1.8: want = q; if desk: look(q.global_position)
			await wait(4.0 if want else 0.2); want = null
		elif x < 0.50: say("tower"); await tower()
		elif x < 0.60: say("walk"); await go(Heron.spot(Heron.NODES.keys()[rng.randi() % Heron.NODES.size()]), 1.0, 45)
		elif x < 0.72: say("spot"); await go(verts[rng.randi() % verts.size()], 0.5, 60)
		elif x < 0.76 and m.herons: say("heron"); var h := m.herons[rng.randi() % m.herons.size()]; await go(h.global_position, 1.0, 20)
		elif x < 0.78 and c > 200: say("homeward"); await go(Vector3(0, 1.1, -86), 1.0, 200)
		elif x < 0.95: say("wander"); await direct(r.global_position + rand_dir() * 30.0, rng.randf_range(1, 10))
		else: say("stand"); await wait(rng.randf_range(0, 6))

func rand_dir() -> Vector3: var a := rng.randf() * TAU; return Vector3(cos(a), 0, sin(a))
func quilt() -> void:
	say("quilt"); await to(0, func() -> Vector3: return Vector3(-3.0, 1.75, -91.5), 1.0); squeeze(0, false); await wait(0.2); squeeze(0, true); await wait(rng.randf_range(1.0, 3.5)); squeeze(0, false)
func tower() -> void:
	var c := Vector3(-9.6, -17.5, -17.2); if not await go(m.world.ground(c + Vector3(0, 1, 4.5)), 0.4, 90): return
	var pts := [Vector3(0, 0, 0.6), Vector3(-1.5, 0, -1.55)]; for k in 4: pts.append_array([Vector3(1.55, 0, -1.55), Vector3(1.55, 0, 1.55), Vector3(-1.55, 0, 1.55), Vector3(-1.55, 0, -1.6)])
	pts.append(Vector3(0.3, 0, -1.6))
	for p: Vector3 in pts: if not await direct(c + p, 6.0, true): return
	say("top"); var f: Item = m.letters.finds.cornet; if f.where == "": await direct(f.global_position, 2.0); want = f; if desk: look(f.global_position)
	await wait(rng.randf_range(2, 9)); want = null
	if rng.randf() < 0.5: await direct(r.global_position + rand_dir() * 9.0, 5.0)

## straight there, whatever is in the way
func direct(p: Vector3, limit: float, exact := false) -> bool:
	var t := 0.0; run = rng.randf() < 0.6
	while t < limit:
		await step(); if get_tree().paused: continue
		t += dt(); var v := p - r.global_position; v.y = 0; if v.length() < (0.18 if exact else 0.3): going = Vector3.ZERO; return true
		going = v.normalized(); if r.busy: break
	going = Vector3.ZERO; return false
func go(b: Vector3, near := 0.9, limit := 60.0) -> bool:
	var p := path(r.global_position, b); var i := 0; var t := 0.0; var still := 0.0; var was := r.global_position; run = rng.randf() < 0.75; var day := m.day
	while i < p.size() and t < limit:
		await step(); if get_tree().paused: continue
		if r.busy or m.day != day or m.boat.aboard: break
		t += dt(); still += dt(); var v := p[i] - r.global_position; v.y = 0; if v.length() < 0.22: i += 1; continue
		if r.global_position.distance_to(b) < near: break
		going = v.normalized()
		if still > 2.5:
			if was.distance_to(r.global_position) < 0.3: say("stuck %s" % r.global_position.snappedf(0.1)); await direct(r.global_position + rand_dir() * 3.0, 0.8); p = path(r.global_position, b); i = 0
			still = 0.0; was = r.global_position
	going = Vector3.ZERO; var q := r.global_position - b; q.y *= 0.4; return q.length() < near + 0.6

func chaos() -> void:
	while true:
		await wait(rng.randf_range(2, 40)); if rec: continue
		var x := rng.randf()
		if x < 0.15: await pause()
		elif desk: r.eye_h = rng.randf_range(0.9, 1.9) if x < 0.3 else 1.65
		elif x < 0.30: say("recentred"); var o := Vector3(rng.randfn(0, 1), 0, rng.randfn(0, 1)); r.cam.position += o; head_to += o; for i in 2: palm[i] += o
		elif x < 0.45: say("lost"); var i := rng.randi() % 2; var was: Vector3 = palm[i]; palm[i] += Vector3(rng.randfn(0, 1), rng.randfn(0, 1), rng.randfn(0, 1)); await wait(rng.randf_range(0.02, 1.0)); palm[i] = was
		elif x < 0.75: head_to = Vector3(rng.randf_range(-0.9, 0.9), rng.randf_range(0.5, 1.9) if rng.randf() < 0.4 else 1.65, rng.randf_range(-0.9, 0.9)); say("lean")
		else: turning = [-1.0, 1.0][rng.randi() % 2]; await wait(rng.randf_range(0.1, 1.2)); turning = 0.0
		if rng.randf() < env("QUIT", 0.0) * 0.05: quit_()
func pause() -> void:
	say("pause"); var off := rng.randf() < 0.5 and "was_on" in r
	if off: m.worn(false)
	else: dash(true)
	for k in rng.randi_range(1, 60): await get_tree().process_frame
	if not desk and rng.randf() < 0.5: for i in 2: palm[i] = Vector3(rng.randfn(0, 0.5), rng.randf_range(0, 1.5), rng.randfn(0, 0.5)); if rng.randf() < 0.5: squeeze(i, rng.randf() < 0.5)
	if not desk and rng.randf() < 0.3: r.cam.position += Vector3(rng.randfn(0, 1), 0, rng.randfn(0, 1)); head_to = r.cam.position; head_to.y = 1.65
	for k in 3: await get_tree().process_frame
	if off: m.worn(true)
	dash(false)
	if get_tree().paused: bug("paused", "still paused after everything is back")
func dash(on: bool) -> void: m.veiled = on; m.away(on or m.off or m.dozed)
func quit_() -> void: print("QUIT ", JSON.stringify(expected())); done(7)
## what ought to be there when it's started again
func expected() -> Dictionary: return {day = m.day, back = m.letters.back, clock = m.clock}

func _physics_process(d: float) -> void:
	if not begun or m == null: return
	if get_tree().paused: return
	secs += d
	if desk:
		if going != Vector3.ZERO: r.flat_yaw = lerp_angle(r.flat_yaw, atan2(-going.x, -going.z), 0.3) if not is_instance_valid(want) else r.flat_yaw
		r.run_in = run; var f := r.flat_dir(Basis(Vector3.UP, r.flat_yaw)); r.move_in = Vector2(going.dot(f.cross(Vector3.UP)), going.dot(f)); m.boat.pull_in = float(mood)
	else:
		r.cam.position = r.cam.position.move_toward(head_to, 1.0 * d); if rng.randf() < d * 0.3: look_to = Vector2(rng.randfn(0, 1.2), rng.randfn(-0.2, 0.4)) if rng.randf() < 0.6 else Vector2(r.cam.rotation.y, -1.2)
		if rng.randf() < d * 0.03: head_to = Vector3(rng.randf_range(-0.3, 0.3), 1.65, rng.randf_range(-0.3, 0.3))
		r.cam.rotation = Vector3(move_toward(r.cam.rotation.x, clampf(look_to.y, -1.4, 1.2), 3.0 * d), rotate_toward(r.cam.rotation.y, look_to.x, 3.0 * d), 0); look_yaw = r.cam.rotation.y
		for i in 2: turned[i] = (turned[i] as Basis).orthonormalized().slerp((turnto[i] as Basis).orthonormalized(), 1.0 - exp(-8.0 * d)); put(i)
		var f := r.flat_dir(r.cam.global_basis); stick(true, Vector2(going.dot(f.cross(Vector3.UP)), going.dot(f)), run and going != Vector3.ZERO); stick(false, Vector2(turning, 0))
	check(d)

## ---- what must always be so ----
var where_was := {}; var begun := false; var tick := 0
var was := {}; var idle := {}; var hang_ := {}; var me_was := Vector3.INF; var placed := 0; var loop_ := {}; var mov := Vector3.ZERO; var still := 0.0; var pushed := 0.0; var gone := 0.0; var out_ := 0.0; var phony := 0.0; var in_t := 0.0; var count := {}; var ammo_was := -1; var shots := 0; var hs := {}; var late_ := 0.0
func ray(a: Vector3, b: Vector3, mask := 1) -> Dictionary: return m.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, b, mask))
func check(d: float) -> void:
	tick += 1; var p := r.global_position; var b := m.boat; var w := m.world
	if not (p.is_finite() and r.velocity.is_finite() and b.global_position.is_finite() and is_finite(m.clock)): bug("nan", "%s %s" % [p, r.velocity]); return
	# hands and what they hold
	for h in r.hands:
		if typeof(h.item) != TYPE_NIL and not is_instance_valid(h.item): bug("ghost", "a freed thing in the hand"); continue
		if h.item and (h.item.hand != h or h.item.where != "hand" or h.item.get_parent() != h.holder): bug("hand", "%s in %s: hand %s where %s parent %s" % [h.item.part, h.name, h.item.hand, h.item.where, h.item.get_parent()])
		if h.item and h.global_position.distance_to(r.head()) < 3.0 and h.item.global_position.distance_to(h.global_position) > 0.6: bug("far", "%s is %.1f m from the hand" % [h.item.part, h.item.global_position.distance_to(h.global_position)])
		if h.item and h.item.scale.distance_to(Vector3.ONE) > 0.02: bug("scale", "%s scale %s" % [h.item.part, h.item.scale])
	var items := get_tree().get_nodes_in_group("items"); var n := {}
	for i: Item in items:
		if i.is_queued_for_deletion(): continue
		n[i.part] = n.get(i.part, 0) + 1
		if not i.global_position.is_finite(): bug("nan_item", i.part); continue
		if i.where == "hand" and (i.hand == null or i.hand.item != i): bug("orphan", "%s thinks a hand has it" % i.part)
		if (i.where == "bag") != (i in r.bag) and not r.busy: bug("bag", "%s where '%s' in bag %s" % [i.part, i.where, i in r.bag])
		if i.where == "holster" and r.holstered != i or i == r.holstered and i.where != "holster": bug("holster", "%s where %s" % [i.part, i.where])
		if i.where == "creel" and not m.herons.any(func(h: Heron) -> bool: return i in h.creel): bug("creel", i.part)
		if i.where == "":
			var q := i.to_global(i.mid); var o: Variant = was.get(i)
			if o != null and (o as Vector3).distance_to(q) < 1.5 and not i.freeze: var hit := ray(o, q); if hit and hit.collider != b and not hit.collider is AnimatableBody3D and q.distance_to(hit.position) > 0.01 and (q - hit.position).dot(hit.normal) < 0.0: _through(i, hit)
			was[i] = q
			if q.y < -35.0: bug("fell", "%s is at %s" % [i.part, q.snappedf(0.1)])
			var rest := not i.freeze and i.linear_velocity.length() < 0.03
			var set_ := i is Letters.Letter or i == m.lantern or i.global_position.distance_to(i.home.origin) < 0.02
			hang_[i] = hang_.get(i, 0.0) + d if not set_ and (rest or i.freeze) and not (q.y < w.water + 0.3) else 0.0
			if hang_[i] > 1.5:
				hang_[i] = 0.0; var under_ := INF
				under_ = low(i)
				var hit := ray(Vector3(q.x, under_ + 0.05, q.z), Vector3(q.x, under_ - 0.12, q.z), 1 | 2); if hit.is_empty() and i.get_colliding_bodies().is_empty() and not touching(i): bug("hover", "%s hangs at %s, frozen %s asleep %s" % [i.part, q.snappedf(0.01), i.freeze, i.sleeping])
		else: was.erase(i)
	for k in m.letters.finds: var ww: String = m.letters.finds[k].where; if where_was.get(k, "") != ww: where_was[k] = ww; say("=%s:%s" % [k, ww])
	for k in Letters.ALL: if n.get(k.part, 0) != 1: bug("lost", "%s: there are %d" % [k.part, n.get(k.part, 0)])
	if n.get("gun_frame", 0) != 1 or n.get("lantern", 0) != 1: bug("lost", "gun %s lantern %s" % [n.get("gun_frame"), n.get("lantern")])
	if r.bag.size() > Rig.BAG: bug("bagfull", str(r.bag.size()))
	# rounds: none from nowhere, none gone
	var a := r.ammo + m.gun.live(); for i: Item in items: if i is Rounds and not i.is_queued_for_deletion(): a += i.n
	if ammo_was >= 0 and a != ammo_was: var df := a - ammo_was; if df != -(m.gun.shots - shots) and df + (m.gun.shots - shots) != 6 and not (df > 0 and a == 12 + m.gun.live() or woke_now < 0.2): bug("ammo", "%d to %d with %d shots" % [ammo_was, a, m.gun.shots - shots])
	ammo_was = a; shots = m.gun.shots; woke_now += d
	# time, tide and boat
	if m.clock >= 0.0 and absf(w.water - Main.along(Main.TIDE, m.clock)) > 0.02: bug("tide", "%.2f for %.2f" % [w.water, m.clock])
	if b.s < 0.0 or b.s > 1.0 or m.clock >= 0.0 and m.clock < 720.0 and b.s < 1.0: bug("boat", "s %.3f" % b.s)
	if absf(b.global_position.y - (maxf(w.water - Boat.DRAFT, w.marks_y + 0.03) if b.s > 0.9 else w.water - Boat.DRAFT)) > 0.1: bug("boat_y", "%.2f" % b.global_position.y)
	# me
	if tick % 9 == 0:
		if me_was.is_finite() and me_was.distance_to(p) < 1.6: var hit := ray(me_was + Vector3.UP * 0.8, p + Vector3.UP * 0.8); if hit and hit.collider != b and (p + Vector3.UP * 0.8).distance_to(hit.position) > 0.05: bug("wall", "went through %s at %s from %s" % [hit.collider.name, hit.position.snappedf(0.01), me_was.snappedf(0.01)])
		me_was = p; var under := ray(p + Vector3.UP * 0.4, p + Vector3.DOWN * 80.0); gone = gone + d * 9 if under.is_empty() else 0.0; if gone > 0.6: bug("under", "nothing below me"); gone = -20.0
		out_ = out_ + d * 9 if absf(p.x) > 94 or p.z > 89 or p.z < -124 else 0.0; if out_ > 0.6: bug("outside", ""); out_ = -20.0
		if b.aboard and b.aground: var g := ray(p + Vector3.UP * 0.3, p + Vector3.DOWN * 0.6); phony = phony + d * 9 if g and g.collider != b else 0.0; if phony > 0.5: bug("phony", "counted as aboard while standing on %s, %s in the boat" % [g.collider.name, (b.global_transform.affine_inverse() * p).snappedf(0.01)]); phony = -1e6
	if going != Vector3.ZERO and not r.busy and not rec: pushed += d
	still += d
	if p.distance_to(mov) > 1.0: mov = p; still = 0.0; pushed = 0.0
	if pushed > 14.0 and still > 20.0 and not r.busy and not rec and not b.aboard: pushed = 0.0; still = 0.0; escape()
	# Herons
	for h: Heron in m.herons:
		if not h.is_inside_tree(): bug("heron_gone", ""); continue
		var hp := h.global_position; if not (hp.is_finite() and h.head.global_position.is_finite() and h.body.global_position.is_finite()): bug("nan_heron", ""); continue
		if tick % 30: continue
		var s: Array = hs.get_or_add(h, [hp, 0.0, 0.0]); if (s[0] as Vector3).distance_to(hp) > 1.0 or h.state == Heron.DOWN: s[0] = hp; s[1] = 0.0
		else: s[1] += d * 30
		if s[1] > 75.0 and not (h.state == Heron.LEAVE and Vector2(hp.x - 72, hp.z - 23).length() < 8.0): bug("heron_stuck", "state %d at %s for %.0f s, path %s knees %d blind %s" % [h.state, hp.snappedf(0.1), s[1], h.path, h.knees, h.blind]); s[1] = -200.0
		var g := w.ground(hp + Vector3.UP * 0.5).y; s[2] = s[2] + d * 30 if absf(g - hp.y) > 1.6 else 0.0; if s[2] > 8.0: bug("heron_ground", "at %s, the ground is at %.2f, state %d" % [hp.snappedf(0.1), g, h.state]); s[2] = -100.0
		if h.head.global_position.y < g - 0.3 and ray(h.head.global_position + Vector3.UP * 0.1, h.head.global_position + Vector3.UP * 3.0): bug("heron_head", "head %s under the ground, state %d" % [h.head.global_position.snappedf(0.1), h.state])
		for o in m.herons: if o != h and o.global_position.distance_to(hp) < 2.0: bug("heron_stack", "%.1f m apart at %s, states %d %d" % [o.global_position.distance_to(hp), hp.snappedf(0.1), h.state, o.state])
		for q: Item in h.creel: if h.t > 1.0 and q.global_position.distance_to(h.head.global_position) > 3.0: bug("creel_far", q.part)
	# sounds that don't stop
	if tick % 90 == 0:
		for s in Sound.it.pool:
			if not s.playing: loop_.erase(s); continue
			var k: Array = loop_.get_or_add(s, [s.what, Time.get_ticks_msec(), s.stream, 0.0])
			var pos: float = s.get_playback_position(); if k[0] != s.what or k[2] != s.stream or pos < k[3]: loop_[s] = [s.what, Time.get_ticks_msec(), s.stream, pos]; continue
			k[3] = pos
			var long: float = (Time.get_ticks_msec() - k[1]) * 0.001; if long > s.stream.get_length() / 0.4 + 5.0: bug("sound", "%s has been playing for %.0f real s" % [s.what, long]); k[1] = 1 << 60          # sound goes by the real clock, however fast the game is run
	in_t += d if m.clock >= 0.0 else 0.0
	if in_t > 1500.0: in_t = -3000.0; bug("endless", "the evening has gone on for 1500 s")
	late_ = late_ + d if r.busy else 0.0; if late_ > 8.0: late_ = -999.0; bug("asleep", "busy for 8 s")
	if m.health < 1 or m.health > 3: if not r.busy: bug("health", str(m.health))

func touching(i: Item) -> bool:
	var s := i.get_world_3d().direct_space_state; for c in i.get_children(): if c is CollisionShape3D: var q := PhysicsShapeQueryParameters3D.new(); q.shape = c.shape; q.transform = c.global_transform; q.margin = 0.04; q.collision_mask = 3; q.exclude = [i.get_rid()]; return not s.intersect_shape(q, 1).is_empty()
	return false
func _through(i: Item, hit: Dictionary) -> void:
	await wait(0.4); if not is_instance_valid(i) or i.where != "" or i.freeze: return
	var q := i.to_global(i.mid); if (q - (hit.position as Vector3)).dot(hit.normal) < -0.12: bug("through", "%s went through %s at %s normal %s, now %s" % [i.part, hit.collider.name, (hit.position as Vector3).snappedf(0.01), (hit.normal as Vector3).snappedf(0.1), q.snappedf(0.01)])

## Really stuck? Every way, for a while.
func escape() -> void:
	rec = true; var from := r.global_position; var far := 0.0; say("escape"); var day := m.day
	for k in 16:
		await direct(r.global_position + Vector3(cos(k * TAU / 16 * 5), 0, sin(k * TAU / 16 * 5)) * 9.0, 1.2); far = maxf(far, r.global_position.distance_to(from)); if far > 1.0 or r.busy or m.day != day: break
	if far < 1.0 and not r.busy and m.day == day: bug("STUCK", "%s, only %.2f m in 16 directions, floor %s, depth %.2f, swim %.1f" % [from.snappedf(0.01), far, r.is_on_floor(), r.depth, m.swim])
	rec = false

var woke_now := 0.0
func woke() -> void:          # every morning everything is somewhere sensible
	woke_now = 0.0; in_t = 0.0; if not begun: return
	days += 1; say("woke"); hs.clear(); me_was = Vector3.INF; plan(); await step(); await step()
	var L := m.letters
	if r.global_position.distance_to(Main.BED) > 1.0: bug("bed", "woke at %s" % r.global_position)
	if m.herons.size() or m.loose.size() or r.bag.size(): bug("morning", "herons %d loose %d bag %s" % [m.herons.size(), m.loose.size(), r.bag.map(nm)])
	for k: String in L.finds:
		var f: Item = L.finds[k]
		if L.back.has(k):
			var s := L.slot(Letters.ALL.map(func(q: Dictionary) -> String: return q.part).find(k)); if f.where != "shelf" or f.global_position.distance_to(s) > 0.4: bug("notshelved", "%s is home but where '%s' at %s" % [k, f.where, f.global_position.snappedf(0.01)])
		elif f.where != "" or f.global_position.distance_to(f.home.origin) > 0.02: bug("notback", "%s where '%s' at %s" % [k, f.where, f.global_position.snappedf(0.01)])
	for l in L.board: if l.global_position.distance_to(l.slot.origin) > 0.01 or l.where != "": bug("board", "%s at %s where '%s'" % [l.part, l.global_position, l.where])
	if r.holstered != m.gun: bug("nogun", m.gun.where)
	if r.ammo < 12: bug("noammo", str(r.ammo))
	var s := m.recall(); if s.day != m.day or s.back != Array(L.back, TYPE_STRING, "", null) and s.back.size() != L.back.size() or s.ammo != r.ammo + m.gun.live(): bug("save", "%s but day %d back %s ammo %d" % [s, m.day, L.back, r.ammo + m.gun.live()])
	var nodes := int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)); print("DAY %d hurt %d swept %d hauled %d back %s due %s nodes %d objects %d orphans %d mem %.0f MB t %.0f real %.0f" % [m.day, m.stats.hurt, m.stats.swept, m.stats.hauled, L.back, L.due, nodes, Performance.get_monitor(Performance.OBJECT_COUNT), Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT), Performance.get_monitor(Performance.MEMORY_STATIC) / 1e6, secs, (Time.get_ticks_msec() - t0) * 0.001])
	if days >= int(env("DAYS", 2)) and OS.get_environment("CASE") == "": done(0)
	elif rng.randf() < env("QUIT", 0.0): await wait(rng.randf_range(0, 5)); quit_()
func reloaded() -> void:
	var f := FileAccess.get_file_as_string(Main.SAVE); var j: Variant = JSON.parse_string(f) if f else null
	if j is Dictionary: if int(j.day) != m.day and int(j.day) != m.day + 1 or (j.back as Array).size() != m.letters.back.size() or int(j.ammo) != r.ammo + m.gun.live() and r.ammo > 12: bug("reload", "%s became day %d back %s ammo %d" % [f, m.day, m.letters.back, r.ammo + m.gun.live()])

## ---- where a person can walk (as in tests/bot.gd), kept between runs ----
var nav := NavigationMesh.new(); var star := AStar3D.new(); var polys: Array[PackedInt32Array] = []; var own := []; var mids := PackedVector3Array(); var verts: PackedVector3Array
func bake() -> void:
	var key := OS.get_environment("NAV") + "/nav_%d.res" % FileAccess.get_modified_time("res://build/town.ground.col.res")
	if FileAccess.file_exists(key): nav = load(key)
	else:
		nav.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS; nav.geometry_collision_mask = 1; nav.cell_size = 0.12; nav.cell_height = 0.08; nav.agent_radius = 0.24; nav.agent_height = 1.6; nav.agent_max_climb = 0.32; nav.agent_max_slope = 50.0; nav.filter_baking_aabb = AABB(Vector3(-50, -29, -106), Vector3(100, 32, 163))
		var src := NavigationMeshSourceGeometryData3D.new(); NavigationServer3D.parse_source_geometry_data(nav, src, m.world); var ix := src.get_indices(); var back := ix.duplicate(); back.reverse(); ix.append_array(back); src.set_indices(ix); NavigationServer3D.bake_from_source_geometry_data(nav, src); ResourceSaver.save(nav, key)
	verts = nav.get_vertices(); var ids := {}
	for i in nav.get_polygon_count():
		var q := nav.get_polygon(i); polys.append(q); var mine: Array = []
		for k in q.size():
			var u := q[k]; var v := q[(k + 1) % q.size()]; var e := Vector2i(mini(u, v), maxi(u, v)); if not ids.has(e): ids[e] = ids.size(); star.add_point(ids[e], (verts[u] + verts[v]) * 0.5)
			for o: int in mine: star.connect_points(ids[e], o)
			mine.append(ids[e])
		own.append(mine)
func spot(p: Vector3) -> Array:
	var best := -1; var d := 1e9; var at := p; var c := Vector2(p.x, p.z)
	for i in polys.size():
		var q := polys[i]; var v0 := verts[q[0]]; if absf(v0.x - p.x) + absf(v0.z - p.z) > 14.0 and d < 6.0: continue
		var flat := PackedVector2Array(); var y := 0.0
		for k in q: flat.append(Vector2(verts[k].x, verts[k].z)); y += verts[k].y / q.size()
		if absf(y - p.y) > 3.0: continue
		var e := 0.0; var g0 := c
		if not Geometry2D.is_point_in_polygon(c, flat):
			e = 1e9; for k in flat.size(): var g := Geometry2D.get_closest_point_to_segment(c, flat[k], flat[(k + 1) % flat.size()]); var l := g.distance_to(c); if l < e: e = l; g0 = g
		e += absf(y - p.y) * 0.5; if e < d: d = e; best = i; at = Vector3(g0.x, y, g0.y)
	return [best, at]
func path(a: Vector3, b: Vector3) -> PackedVector3Array:
	var s := spot(a); var t := spot(b); if s[0] < 0 or t[0] < 0: return PackedVector3Array()
	if s[0] == t[0]: return PackedVector3Array([t[1]])
	star.add_point(900001, s[1]); star.add_point(900002, t[1])
	for o: int in own[s[0]]: star.connect_points(900001, o)
	for o: int in own[t[0]]: star.connect_points(900002, o)
	var p := star.get_point_path(900001, 900002, true); star.remove_point(900001); star.remove_point(900002); return p

## ---- one thing at a time: CASE=name ./monkey.sh 1 1 ----
func still_(a: bool) -> void: r.set_process(a); r.set_physics_process(a)
func c_presence() -> void:
	m.worn(true); m.worn(false); print("CASE headset taken off: paused ", get_tree().paused, " off ", m.off); m.worn(true)
	m.veiled = true; m.away(true); print("CASE dashboard: paused ", get_tree().paused); m.veiled = false; m.away(false)
func c_shelfshot() -> void:          # a save with the tin home; shoot it off its shelf, sleep
	m.letters.back.append("tin"); var f: Item = m.letters.finds.tin; m.letters.put_back(f); m.letters.shelve(f); m.save(); print("CASE on the shelf, layer ", f.collision_layer, " ", f.global_position.snappedf(0.01))
	r.place(Vector3(-0.6, 1.3, -94.6), -PI / 2); await wait(0.5); var h := r.hands[0]; h.take(m.gun); squeeze(0, true); var p := f.to_global(f.mid); palm[0] = Vector3(0.0, 1.0, -0.4)
	for k in 5:
		put(0); await wait(0.1); var a := h.global_position + Vector3.UP * Revolver.BORE; p = f.to_global(f.mid); turned[0] = r.origin.global_basis.inverse() * Basis.looking_at(p - a, Vector3.UP); put(0); await wait(0.1); m.gun.pull(); await wait(1.0)
		print("CASE shot ", k, ": where '", f.where, "' at ", f.global_position.snappedf(0.01), " frozen ", f.freeze)
	m.clock = 740.0; m.sleep(); await m.woke; await wait(0.5); print("CASE next morning: where '", f.where, "' at ", f.global_position.snappedf(0.01), ", its place is ", m.letters.slot(0).snappedf(0.01)); m.clock = 740.0; m.sleep(); await m.woke; await wait(0.5); print("CASE and the next: ", f.global_position.snappedf(0.01))
func c_bow() -> void:          # walk round the boat where it stands in the square
	m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); m.clock = 210.0; var n := 0; var c := m.boat.global_position
	for k in 72:
		var a := k * TAU / 72.0; r.place(m.world.ground(c + Vector3(cos(a) * 4.5, 2, sin(a) * 4.5)) + Vector3.UP * 0.05, 0.0); begun = false
		for q in 200: var v := c - r.global_position; v.y = 0; stick(true, Vector2(v.normalized().dot(r.flat_dir(r.cam.global_basis).cross(Vector3.UP)), v.normalized().dot(r.flat_dir(r.cam.global_basis)))); await step()
		var l := m.boat.global_transform.affine_inverse() * r.global_position; var g := ray(r.global_position + Vector3.UP * 0.3, r.global_position + Vector3.DOWN * 0.6)
		if m.boat.aboard: n += 1; print("CASE from %d deg: aboard %s, at %s in the boat, on %s" % [k * 5, m.boat.aboard, l.snappedf(0.01), g.collider.name if g else &"?"])
	stick(true, Vector2.ZERO); print("CASE aboard from ", n, " of 72 sides")
func low(q: Item) -> float:
	var y := INF
	for k in q.pts: y = minf(y, (q.global_transform * k).y)
	return y
func high(q: Item) -> float:
	var y := -INF
	for k in q.pts: y = maxf(y, (q.global_transform * k).y)
	return y
func c_stack() -> void:          # one thing put down on another, and the lower one taken away
	m.world.set_water(World.LOW); m.clock = 210.0; m.boat.s = 1.0; m.boat.place(); begun = false; var f := m.letters.finds;
	for pair: Array in [["clock", "tin"], ["ironcat", "bell"], ["tin", "bell"], ["tin", "clock"], ["ironcat", "tin"]]:
		for boat in 2:
			var a: Item = f[pair[0]]; var b: Item = f[pair[1]]; r.place(m.boat.global_transform * Vector3(0, 0.45, -0.9) if boat else m.world.ground(Vector3(6, -14, 12)) + Vector3.UP * 0.05, 0.0); await wait(0.3)
			var at := m.boat.global_transform * Vector3(0.0, 0.27, 0.6) if boat else m.world.ground(r.global_position + Vector3(0.0, 0.5, -0.8))
			r.hands[0].take(a); r.hands[0].drop(false); a.global_transform = Transform3D(Basis.IDENTITY, at); a.global_position.y += at.y + 0.01 - low(a); await wait(1.5); var top: float = high(a)
			r.hands[0].take(b); r.hands[0].drop(false); b.global_transform = Transform3D(Basis.IDENTITY, Vector3.ZERO); b.global_position = Vector3.ZERO; var d := a.to_global(a.mid) - b.to_global(b.mid); b.global_position = Vector3(d.x, top + 0.01 - low(b), d.z); await wait(3.0)
			var y: float = low(b); r.hands[1].take(a); await wait(2.0); print("CASE %s on %s in the %s: top of the lower %.2f, bottom of the upper %.2f over the floor; lower one taken: %.2f, frozen %s asleep %s" % [pair[1], pair[0], "boat" if boat else "square", top - at.y, y - at.y, low(b) - at.y, b.freeze, b.sleeping]); m.letters.put_back(a); m.letters.put_back(b)
func c_layer() -> void:          # what a Heron took and let fall
	m.world.set_water(World.LOW); m.clock = 210.0; r.place(m.world.ground(Vector3(6, -14, 12)) + Vector3.UP * 0.05, 0.0); await wait(0.3); var h := Heron.new(["M"]); m.add_child(h); h.start("M"); m.herons.append(h); await wait(0.5); var f: Item = m.letters.finds.tin; r.hands[0].take(f); squeeze(0, true); m.hurt(h); await wait(1.0); print("CASE stolen: ", f.where)
	for k in 3: h.shot("knee%d" % k, h.global_position)
	await wait(3.0); print("CASE let fall: where '", f.where, "' at ", f.global_position.snappedf(0.01), " collision layer ", f.collision_layer, " (2 is what a bullet finds) rounds ", m.loose.size())
func c_lateboats() -> void:          # the last window lights, and you go straight to bed
	for q: Item in m.letters.finds.values(): m.letters.shelve(q)
	m.letters.due.assign(["bell"]); m.letters.windows.bell.visible = false; m.clock = 750.0; m.sleep(); await m.woke; print("CASE night: clock ", m.clock, " due ", m.letters.due); var t := 0.0
	r.cam.rotation = Vector3.ZERO
	while not m.letters.due.is_empty() and t < 20.0: await step(); t += dt()
	print("CASE lit after ", snappedf(t, 0.1)); m.sleep(); await m.woke; print("CASE morning, clock ", m.clock, " evening ", m.world.evening); await wait(8.0); print("CASE paper boats on the morning lake: ", m.life.boats.size())
func c_roundsave() -> void:
	r.ammo = 30; print("CASE have ", r.ammo + m.gun.live()); r.hands[1].take(Rounds.create(6)); r.ammo -= 6; m.save(); print("CASE saved with six in the hand: ", m.recall().ammo)
func c_plank() -> void:          # things left on the gangplank, on the side of the boat and on the buoy, when the lake comes back
	begun = false; m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); m.clock = 560.0; for i in 120: await step()
	r.place(m.world.ground(Vector3(6, -14, 12)) + Vector3.UP * 0.05, 0.0); var f := m.letters.finds; var put_ := {tin = Vector3(0, 0.5, 4.2), bell = Vector3(0.1, 0.4, 5.0), clock = Vector3(1.0, 1.0, 0.3), cornet = Vector3(0.1, 1.05, 2.72)}
	for k: String in put_: r.hands[0].take(f[k]); r.hands[0].drop(false); f[k].global_position = m.boat.global_transform * put_[k] + Vector3.UP * 0.5
	await wait(4.0); for k: String in put_: print("CASE ", k, " lies at ", (m.boat.global_transform.affine_inverse() * f[k].global_position).snappedf(0.01), " in the boat's frame, frozen ", f[k].freeze, " asleep ", f[k].sleeping)
	m.clock = 634.0; r.place(m.boat.global_transform * Vector3(0, 0.45, 0.0), 0.0); await wait(26.0)
	for k: String in put_: var q: Item = f[k]; var g := m.world.ground(q.global_position).y; print("CASE clock %.0f water %.2f boat %.2f: %s at %s, %.2f over the ground, in the boat's frame %s, frozen %s asleep %s" % [m.clock, m.world.water, m.boat.global_position.y, k, q.global_position.snappedf(0.01), q.global_position.y - g, (m.boat.global_transform.affine_inverse() * q.global_position).snappedf(0.01), q.freeze, q.sleeping])
func c_wake() -> void:          # the fix for things that hang: wake what lay on it
	begun = false; m.world.set_water(World.LOW); m.clock = 210.0; r.place(m.world.ground(Vector3(6, -14, 12)) + Vector3.UP * 0.05, 0.0); await wait(0.3); var a: Item = m.letters.finds.tin; var b: Item = m.letters.finds.bell; var at := m.world.ground(r.global_position + Vector3(0.0, 0.5, -0.8))
	r.hands[0].take(a); r.hands[0].drop(false); a.global_transform = Transform3D(Basis.IDENTITY, at); a.global_position.y += at.y + 0.01 - low(a); await wait(1.5); r.hands[0].take(b); r.hands[0].drop(false); b.global_transform = Transform3D(Basis.IDENTITY, a.global_position + Vector3.UP * 0.2); await wait(3.0); print("CASE bell on tin ", low(b) - at.y, " asleep ", b.sleeping, " the tin touches ", a.get_colliding_bodies())
	r.hands[1].take(a); await wait(3.0); print("CASE tin taken ", low(b) - at.y); b.sleeping = false; await wait(1.0); print("CASE woken ", low(b) - at.y)
func c_storm() -> void:          # things thrown about everywhere a person can stand
	begun = false; m.clock = 210.0; m.world.set_water(World.LOW); m.set_physics_process(false); r.set_physics_process(false); var parts := ["tin", "bell", "clock", "cornet", "ironcat", "cartridge_box"]; var ok_ := PackedInt32Array(); var a: int = own[spot(Vector3(2, -17.4, -5))[0]][0]; var seen := {a: true}; var q := [a]
	while q.size(): var n: int = q.pop_back(); for o in star.get_point_connections(n): if not seen.has(o): seen[o] = true; q.append(o)
	var from := seen.keys(); var c: Array[Item] = []; var st := []; var thrown := 0; var bad := {}
	for i in 48: var f := Item.make(parts[i % 6], [0.5, 0.6, 0.9, 0.8, 5.0, 0.3][i % 6]); m.add_child(f); f.collision_mask = 1; f.collision_layer = 0; c.append(f); st.append([Vector3.ZERO, Vector3.ZERO])
	for round_ in int(env("ROUNDS", 60)):
		for i in c.size(): var f := c[i]; var p: Vector3 = star.get_point_position(from[rng.randi() % from.size()]) + Vector3.UP * rng.randf_range(0.5, 1.7); f.freeze = false; f.sleeping = false; f.global_transform = Transform3D(Basis.from_euler(Vector3(rng.randf() * 6, rng.randf() * 6, 0)), p); f.clear(p); f.linear_velocity = Vector3(rng.randfn(0, 1), rng.randfn(-0.2, 1), rng.randfn(0, 1)).normalized() * rng.randf_range(0, 9); f.angular_velocity = Vector3(rng.randfn(0, 4), rng.randfn(0, 4), rng.randfn(0, 4)); st[i] = [f.global_position, f.linear_velocity]; thrown += 1
		await wait(5.0)
		for i in c.size():
			var f := c[i]; var w := f.to_global(f.mid); var under := ray(w + Vector3.UP * 0.1, w + Vector3.DOWN * 60.0).is_empty(); var hang := f.linear_velocity.length() < 0.02 and not touching(f)
			if under or w.y < -35.0 or hang: var k := "%s %s" % [f.part, "hangs" if hang else "under"]; bad[k] = bad.get(k, 0) + 1; if bad[k] < 4: print("CASE %s at %s, thrown from %s at %s" % [k, w.snappedf(0.01), (st[i][0] as Vector3).snappedf(0.01), (st[i][1] as Vector3).snappedf(0.01)])
	print("CASE thrown ", thrown, " bad ", bad)
func c_herons() -> void:          # whole evenings of them, with somebody turning up here and there, noises, and a shot now and then
	var a: int = own[spot(Vector3(2, -17.4, -5))[0]][0]; var seen := {a: true}; var q := [a]
	while q.size(): var n: int = q.pop_back(); for o in star.get_point_connections(n): if not seen.has(o): seen[o] = true; q.append(o)
	var from := seen.keys().filter(func(k: int) -> bool: return star.get_point_position(k).y < -8.0); begun = true; rec = true; var hits := 0; var log2 := {}
	for day in int(env("DAYS", 3)):
		m.day = 1 + (day + int(env("SEED", 1))) % 3; m.boat.s = 1.0; m.boat.place(); m.clock = 80.0; hs.clear(); var next_ := 0.0; var ns := 0.0
		while m.clock < 636.0:
			await step(); m.health = 3; m.swim = 0.0; hits = m.stats.hurt
			if m.boat.aboard or m.clock > next_: next_ = m.clock + rng.randf_range(5, 50); r.place(star.get_point_position(from[rng.randi() % from.size()]) + Vector3.UP * 0.1, rng.randf() * 6); me_was = Vector3.INF
			if m.clock > ns and m.clock > 90: ns = m.clock + rng.randf_range(3, 60); m.noise(star.get_point_position(from[rng.randi() % from.size()]), [5.0, 13.0, 22.0, 60.0, 70.0][rng.randi() % 5]); if m.herons and rng.randf() < 0.25: var h: Heron = m.herons[rng.randi() % m.herons.size()]; h.shot(["eye", "knee0", "knee1", "knee2", "body"][rng.randi() % 5], h.head.global_position)
			for h in m.herons: var k := "%d" % h.state; log2[k] = log2.get(k, 0) + 1
		print("CASE evening of day %d: %d Herons at %s, hits %d" % [m.day, m.herons.size(), m.herons.map(func(h: Heron) -> String: return "%s s%d k%d" % [h.global_position.snappedf(0.1), h.state, h.knees]), hits]); var t := 0.0
		while m.herons and t < 200.0: await step(); m.health = 3; m.swim = 0.0; r.place(Main.BED, 0.0); t += dt()
		print("CASE gone after %.0f s, clock %.0f" % [t, m.clock]); m.morning(); await wait(3.0)
	print("CASE states ", log2)
func c_deskghost() -> void:          # at a desk: swept away beside a Heron's rounds, and E pressed in the dark
	still_(false); r.vr = false; r.origin.transform = Transform3D.IDENTITY; r.cam.position = Vector3(0, 1.65, 0)
	r.set_process(true); r.set_physics_process(true); m.world.set_water(World.LOW); m.clock = 210.0; r.place(m.world.ground(Vector3(6, -14, 12)) + Vector3.UP * 0.05, 0.0); await wait(0.3); m.drop_rounds(r.global_position + Vector3(0, 0.2, -0.7)); await wait(1.0); look(m.loose[0].global_position); await wait(0.2); print("CASE sees ", nm(r.pointed()), " ammo ", r.ammo)
	m.swept(); await wait(0.6); key(KEY_E); print("CASE in the dark, took ", nm(r.hands[0].item)); await m.woke; await wait(0.5); var h := r.hands[0]; print("CASE morning: the hand has ", nm(h.item), ", counts as full ", h.full()); r.desk_draw(); await wait(0.2); print("CASE drew the gun: ", nm(h.item), " holstered ", r.holstered != null); r.desk_take(); await wait(0.3); print("CASE after E: ", nm(h.item), " full ", h.full())
func c_gate() -> void:          # how far has one got from the gate when the next comes through it?
	begun = false; var bad := 0
	for n in int(env("ROUNDS", 12)):
		for day in [1, 2, 3]:
			for h in m.herons: h.queue_free()
			m.herons.clear(); m.day = day; m.boat.s = 1.0; m.boat.place(); r.place(m.boat.global_transform * Vector3(0, 0.45, 0.0), 0.0); m.clock = 87.5; var line := []; var had := 0; var t := 0.0
			while m.clock < 133.0:
				await step(); t += dt(); m.health = 3; if n % 3 == 1 and int(t) % 7 == 0: m.noise(Vector3(2, -17, 0), 70.0)
				if m.herons.size() > had: had = m.herons.size(); var new: Heron = m.herons[-1]; for h in m.herons: if h != new: line.append(snappedf(h.global_position.distance_to(new.global_position), 0.1))
			var least: float = line.min() if line else 99.0; if least < 3.0: bad += 1
			print("CASE day %d%s: metres from the new one to the others %s" % [day, " with gunshots" if n % 3 == 1 else "", line])
	print("CASE born within 3 m of another: ", bad)
func c_drops() -> void:          # let go of with the hand anywhere it can be: in the floor, in a wall, behind a corner
	begun = false; m.clock = 210.0; m.world.set_water(World.LOW); m.set_physics_process(false); r.set_physics_process(false); var parts := ["tin", "bell", "clock", "cornet", "ironcat", "gun_frame"]; var a: int = own[spot(Vector3(2, -17.4, -5))[0]][0]; var seen := {a: true}; var q := [a]
	while q.size(): var n: int = q.pop_back(); for o in star.get_point_connections(n): if not seen.has(o): seen[o] = true; q.append(o)
	var from := seen.keys(); var at_ := OS.get_environment("AT").split_floats(",") if OS.get_environment("AT") else PackedFloat64Array(); if at_: from = from.filter(func(k: int) -> bool: return star.get_point_position(k).distance_to(Vector3(at_[0], at_[1], at_[2])) < 6.0); print("CASE places ", from.size())
	var c: Array[Item] = []; var st := []; var n_ := 0; var bad := {}
	for i in 60: var f := Item.make(parts[i % 6], [0.5, 0.6, 0.9, 0.8, 5.0, 0.9][i % 6]); m.add_child(f); f.collision_mask = 1; f.collision_layer = 0; c.append(f); st.append([])
	for round_ in int(env("ROUNDS", 60)):
		for i in c.size():
			var f := c[i]; var foot: Vector3 = star.get_point_position(from[rng.randi() % from.size()]); var g := ray(foot + Vector3.UP * 1.0, foot + Vector3.DOWN * 1.0); if g: foot = g.position
			var head := foot + Vector3.UP * (1.65 if rng.randf() < 0.6 else rng.randf_range(0.6, 1.6)); var lean := Vector3(rng.randfn(0, 0.15), 0, rng.randfn(0, 0.15)); if ray(head, head + lean * 1.4).is_empty(): head += lean
			var hand := head + Vector3(0, -0.22, 0) + Vector3(rng.randfn(0, 1), rng.randfn(-0.6, 1), rng.randfn(0, 1)).normalized() * rng.randf_range(0.2, 0.95); f.freeze = false; f.sleeping = false; f.linear_velocity = Vector3.ZERO; f.angular_velocity = Vector3.ZERO
			f.global_transform = Transform3D(Basis.from_euler(Vector3(rng.randf() * 6, rng.randf() * 6, rng.randf() * 6)), hand); var before := f.to_global(f.mid); f.clear(head); f.linear_velocity = Vector3(rng.randfn(0, 1), rng.randfn(0, 1), rng.randfn(0, 1)) * (0.0 if rng.randf() < 0.5 else 1.5); st[i] = [foot, head, before, f.global_transform, f.to_global(f.mid), f.linear_velocity]; n_ += 1
		var ways := {}; for i in c.size(): ways[i] = []
		for k in int(3.0 / get_physics_process_delta_time()):
			await step(); for i in c.size(): ways[i].append([c[i].to_global(c[i].mid), c[i].linear_velocity])
		for i in c.size():
			var f := c[i]; var w := f.to_global(f.mid); if ray(w + Vector3.UP * 0.1, w + Vector3.DOWN * 60.0).is_empty() or w.y < -35.0:
				bad[f.part] = bad.get(f.part, 0) + 1; if bad[f.part] < 8: print("CASE %s fell out of the world: feet %s head %s hand %s, cleared to %s, v %s" % [f.part, st[i][0].snappedf(0.01), st[i][1].snappedf(0.01), st[i][2].snappedf(0.01), st[i][4].snappedf(0.01), st[i][5].snappedf(0.1)])
	print("CASE dropped ", n_, " bad ", bad)
func c_holes() -> void:          # straight down everywhere: where is there nothing under you?
	begun = false; var n := 0; var cells := {}; var near_ := {}; var s := env("STEP", 0.1); var x := -50.0
	while x < 50.0:
		var z := -60.0
		while z < 56.0:
			var p := Vector3(x + rng.randf() * 0.01, 30.0, z + rng.randf() * 0.01); var h := ray(p, p + Vector3.DOWN * 90.0)
			if h.is_empty(): n += 1; var k := Vector2(snappedf(x, 1.0), snappedf(z, 1.0)); cells[k] = cells.get(k, 0) + 1
			else:          # and under the floors of things: is there a bottom?
				var y: float = h.position.y; var last: Dictionary = h
				for k in 12:
					var g := ray(Vector3(p.x, y - 0.02, p.z), p + Vector3.DOWN * 90.0)
					if g.is_empty(): break
					y = g.position.y; last = g
				if not String(last.collider.name).contains("ground"): var k := Vector2(snappedf(x, 1.0), snappedf(z, 1.0)); near_[k] = [near_.get(k, [0])[0] + 1, last.collider.name, snappedf(y, 0.01)]
			z += s
		x += s
	print("CASE rays that meet nothing: ", n, " ", cells); print("CASE last thing met isn't the ground: ", near_.size(), " ", near_)
func c_fall() -> void:          # the three places where c_drops lost something, many times over, with the way it took
	begun = false; m.clock = 210.0; m.world.set_water(World.LOW); m.set_physics_process(false); r.set_physics_process(false)
	for w in [["cornet", 0.8, Vector3(-35.26, -23.79, 41.77)], ["tin", 0.5, Vector3(-35.13, -23.67, 41.34)], ["gun_frame", 0.9, Vector3(-39.47, -24.01, 43.01)]]:
		var g := ray(w[2], w[2] + Vector3.DOWN * 40.0); print("CASE %s under the hand: %s" % [w[0], "%s %s n %s" % [g.collider.name, g.position.snappedf(0.01), g.normal.snappedf(0.01)] if g else "NOTHING"])
		var around := ""; for a in 8: var d := Vector3(cos(a * PI / 4), 0, sin(a * PI / 4)); var q := ray(w[2], w[2] + d * 1.5); around += " %.2f" % (w[2].distance_to(q.position) if q else 9.0)
		print("CASE   walls round it", around)
		var lost := 0; var way := ""
		for n in 120:
			var f := Item.make(w[0], w[1]); m.add_child(f); f.collision_mask = 1; f.collision_layer = 0; f.global_transform = Transform3D(Basis.from_euler(Vector3(rng.randf() * 6, rng.randf() * 6, rng.randf() * 6)), w[2]); f.freeze = false
			var tr := ""
			for k in 100:
				await step()
				if k % 6 == 0: tr += " " + str(f.to_global(f.mid).snappedf(0.01))
			if f.to_global(f.mid).y < -26.5: lost += 1; if way == "": way = tr
			f.queue_free()
		print("CASE   lost ", lost, " of 120; one way: ", way.left(900))
