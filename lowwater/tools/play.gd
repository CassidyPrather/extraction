extends "res://tests/bot.gd"
# godot --path . --fixed-fps 30 res://tools/play.tscn -- --bot out_dir seconds test     plays an evening and keeps a picture of what the player sees every so often
var every := 4.0
var since := 0.0
var n := 0
var dir := ""
func _ready() -> void:
	var a := OS.get_cmdline_user_args(); dir = a[1]; every = float(a[2]); RenderingServer.render_loop_enabled = false; Engine.max_physics_steps_per_frame = 16
	m = Main.new(); m.saving = false; add_child(m); await m.woke; await settle(0.5); await call("t_" + a[3]); print("failed: ", fails, ", pictures: ", n); get_tree().quit()
func _process(delta: float) -> void:
	since += delta * (0.12 if m and m.pace > 1.0 else 1.0)
	if since < every or m == null or m.rig == null: return
	since = 0.0; m.hint.get_parent().hide()
	get_viewport().disable_3d = false
	for i in 2: RenderingServer.force_draw(false)
	get_viewport().get_texture().get_image().save_jpg("%s/p%03d.jpg" % [dir, n], 0.9); get_viewport().disable_3d = true
	print("p%03d  clock %.0f  at %s  water %.1f" % [n, m.clock, m.rig.global_position.snappedf(0.1), m.world.water]); n += 1

func t_walk() -> void:                                # a long stroll with nobody about
	await bake(); m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); m.clock = 200.0; m.pace = 0.02; m.rig.place(m.world.ground(Vector3(2, -14, -5)), 0.0); await settle(0.3)
	for b: Vector3 in [m.letters.finds.clock.home.origin, Vector3(34, -17.5, 14), Vector3(0, -21, 40), m.letters.finds.ironcat.home.origin, Vector3(-30, -21, 38), Vector3(-41, -14, -20), Vector3(-34, -10.5, -57.5), Vector3(0, -10.5, -57.3), Vector3(40, -10.5, -57)]:
		m.rig.flat_pitch = -0.12; print("to ", b.snappedf(0.1), " ", await walk(b + Vector3.DOWN * 0.5, 0.8, true, 60)); m.rig.flat_pitch = 0.1; await settle(0.5)

var foe: Heron
func t_hunt() -> void:                                # watch one come, hide from nothing, shoot out its lamp
	m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); m.clock = 330.0; m.rig.place(m.world.ground(Vector3(6, -14, 12)), 0.0); await settle(0.5)
	foe = Heron.new(["L", "M", "P"]); m.add_child(foe); foe.start("P"); m.herons.append(foe); foe.rotation.y = PI; await settle(0.5); foe.path = Heron.route("P", "M"); foe.enter(Heron.WALK)
	await until(func() -> bool: look(foe.head.global_position); return m.stats.hurt > 0, 50); print("hit"); m.rig.desk_draw(); await until(func() -> bool: look(foe.head.global_position); return false, 2.5)
	foe.shot("eye", foe.head.global_position); print("shot"); await until(func() -> bool: look(foe.head.global_position); return false, 6.0)
	for k in 3: foe.shot("knee%d" % k, foe.global_position); await settle(0.5)
	await until(func() -> bool: look(foe.body.global_position); return false, 6.0)

func t_still() -> void:                               # stand and watch: washing, weed, what hangs
	m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); m.clock = 200.0; m.pace = 0.01; every = 0.35
	for v: Array in [[Vector3(-8, -20, 25), Vector3(-9.5, -17.2, 21)], [Vector3(4, -23, 46.5), Vector3(-1.5, -21.5, 48.0)], [Vector3(-17, -16, -4), Vector3(-22, -11, -4)]]:
		m.rig.place(m.world.ground(v[0]), 0.0); await settle(0.3); look(v[1]); await settle(2.6)

func t_morning() -> void:                             # the board after a good night, and after a bad one
	every = 0.8; m.letters.shelve(m.letters.finds.bell); m.sleep(false); await m.woke; await settle(3.0); m.rig.place(Vector3(-0.9, 1.3, -93.6), 0.0); await settle(0.8); look(m.letters.board[2].global_position); await settle(3.0)
	m.sleep(true); await m.woke; await settle(3.0); m.rig.place(Vector3(-0.9, 1.3, -93.6), 0.0); await settle(0.4); look(m.letters.scrap.global_position); await settle(3.0)

func t_tower() -> void:                               # at a desk: the cornet off the floor, a note, and the bell
	every = 0.3; m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); m.clock = 330.0; var c: Item = m.letters.finds.cornet; var b := m.life.bell.position + Vector3(0.70, 0, 0.62)
	var at := c.global_position + (Vector3(b.x, c.global_position.y, b.z) - c.global_position).normalized() * 0.9; m.rig.place(at + Vector3.UP * 0.1, 0.0); await settle(0.8); look(c.global_position + Vector3(0.3, 0.3, 0)); await settle(0.8)
	m.rig.desk_take(); print("cornet in hand: ", m.rig.hands[0].item == c); look(at + Vector3(0, 1.5, -20)); await settle(1.2); m.rig.hands[0].trigger = 1.0; await settle(0.5); m.rig.hands[0].trigger = 0.0; await settle(1.0); m.rig.hands[0].drop(false)
	m.rig.place(Vector3(b.x, at.y + 0.1, b.z - 0.75), PI); await settle(0.4); look(Vector3(b.x + 0.1, m.rig.head().y - 0.2, b.z)); await settle(0.6); m.rig.desk_take(); print("rope in hand: ", m.rig.hands[0].tug); await settle(1.6); print("let go: ", m.rig.hands[0].tug == "")

func t_window() -> void:                              # one looks in at the baker's, from inside and from the street
	every = 0.5; m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); m.clock = 330.0; var c := Camera3D.new(); c.fov = 62; m.add_child(c)
	for v: Array in [[Vector3(38.6, -17.0, -3.0), false], [Vector3(38.6, -17.0, -3.0), true], [Vector3(33.9, -17.0, -5.85), false], [Vector3(33.9, -17.0, -5.85), true]]:
		foe = Heron.new(["N", "O"]); m.add_child(foe); foe.start("N"); m.herons.append(foe); m.rig.place(m.world.ground(v[0]), PI / 2); await settle(0.4); foe.last_seen = m.rig.global_position; foe.pane = Vector3(32.7, -15.8, -5.85); foe.enter(Heron.HUNT)
		if v[1]: c.make_current(); c.look_at_from_position(Vector3(27.0, -15.6, -11.0), Vector3(31.5, -15.4, -5.2))
		else: m.rig.cam.make_current()
		since = -99.0; await until(func() -> bool: look(foe.pane + Vector3.UP * 0.2); return foe.bow > 0.6, 25); since = 0.4; await until(func() -> bool: look(foe.pane + Vector3.UP * 0.2); return false, 6.0)
		m.herons.erase(foe); foe.queue_free(); m.health = 3; await settle(0.3)

func t_knees() -> void:                               # what a shot does, from where you'd be standing
	every = 0.25; m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); m.clock = 330.0; m.rig.place(m.world.ground(Vector3(-8, -14, 12)), 0.0); await settle(0.5)
	foe = Heron.new(["L", "M", "P"]); m.add_child(foe); foe.start("M"); m.herons.append(foe); await settle(1.0); look(foe.body.global_position + Vector3.DOWN); foe.shot("body", foe.body.global_position + (m.rig.head() - foe.body.global_position).normalized() * 0.8); await settle(1.0)
	for k in 3: foe.shot("knee%d" % k, foe.legs[k].knee.global_position); await until(func() -> bool: look(foe.body.global_position + Vector3.DOWN); return false, 1.5)
