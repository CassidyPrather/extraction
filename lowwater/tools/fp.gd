extends Node3D
# What the player sees of their own hands.  xvfb-run godot --path . res://tools/fp.tscn -- --bot out_dir pose ...
func _ready() -> void:
	var a := OS.get_cmdline_user_args(); var dir := a[1]; var m := Main.new(); m.saving = false; add_child(m); await m.woke; m.hint.get_parent().hide(); var r := m.rig; if OS.has_environment("BARE"): m.world.hide(); m.life.hide()
	for n in a.slice(2):
		var side := n.ends_with("+"); var k := n.trim_suffix("+"); r.place(m.world.ground(Vector3(-0.4, 1.4, -84.1)), PI - 0.5); r.flat_pitch = -0.18; r.cam.fov = 62
		for h in r.hands:
			if h.item is Revolver: r.stow(h)
			elif h.item: r.let_go(h)
		if k.trim_suffix("back").left(-1) in ["letter", "reply"] and k.trim_suffix("back")[-1].is_valid_int():          # letter0 to letter5, and reply0 to reply5: anybody's; with back, turned over
			var L := m.letters; var i := int(k.trim_suffix("back")[-1]); while L.board.size() <= i: L.pin(Letters.ALL[L.board.size() - 1].text, L.board.size())
			L.pin((Letters.NOTE if i == 0 else Letters.ALL[i - 1].text) if k.begins_with("letter") else Letters.AGAIN if i == 0 else Letters.ALL[i - 1].reply, i); r.hands[0].take(L.board[i])
			if k.ends_with("back"): L.board[i].transform *= Transform3D(Basis(Vector3.UP, PI), Vector3.ZERO)
		else: match k:
			"gun": r.desk_draw()
			"open": r.desk_draw(); await wait(3); m.gun.toggle(); r.hands[1].take(Rounds.create(6))
			"letter": r.hands[0].take(m.letters.board[1])
			"note": r.hands[0].take(m.letters.board[0])
			"lantern": m.lantern_to_hand()
			"belt": r.flat_pitch = -1.15
			"wall": r.place(Vector3(3.62, 1.2, -89.25), -PI / 2)          # as close as you can stand to it
			"wallgun": r.place(Vector3(3.62, 1.2, -89.25), -PI / 2); r.desk_draw()
			"bagged": r.flat_pitch = -1.15; r.hands[0].take(m.letters.finds.tin); r.put_in_bag(r.hands[0])
			"empty": pass
			"shelf": for f: Item in m.letters.finds.values(): m.letters.shelve(f)
			_ when k.begins_with("haul"): r.place(m.boat.global_transform * Vector3(0.55, 0.45, 0.5), 0.0 if k.ends_with("b") else PI); r.flat_pitch = -0.35; m.boat.pull_in = 1.0; await wait(20 + 9 * int(k.substr(4, 1)))
			_ when k.begins_with("lit:"): var q := k.substr(4).split_floats(","); r.place(Vector3(q[0], q[1], q[2]), deg_to_rad(q[3])); r.flat_pitch = deg_to_rad(q[4]); m.world.set_water(-27.4); await wait(4); r.hands[1].take(m.lantern)
			_ when k.begins_with("at:"): var q := k.substr(3).split_floats(","); r.place(Vector3(q[0], q[1], q[2]), deg_to_rad(q[3])); r.flat_pitch = deg_to_rad(q[4]); m.world.set_water(q[5] if q.size() > 5 else World.LOW); r.set_physics_process(false)          # stand here and look there
			_: r.hands[0].take(m.letters.finds[k] if m.letters.finds.has(k) else m.odds.filter(func(q: Odd) -> bool: return q.part == k)[0])
		if k == "shelf": r.place(Vector3(1.9, 1.3, -93.6), 0.0); r.flat_pitch = -0.32; r.cam.fov = 75
		for h in r.hands: h.gripped = h.item != null; h.grip = 1.0 if h.item else 0.0
		await wait(12)
		if side:                                      # and from the side, close
			var c := Camera3D.new(); c.near = 0.01; c.fov = 28; add_child(c); c.make_current(); var p := r.hands[0].holder.global_position; var b := r.hands[0].global_basis; c.look_at_from_position(p + b * Vector3(-0.42, 0.12, 0.10), p); await shot(dir, k + "_side"); c.look_at_from_position(p + b * Vector3(0.36, 0.2, -0.22), p); await shot(dir, k + "_far"); r.cam.make_current(); c.queue_free()
		await shot(dir, k)
		var l := r.hands[0].item
		if l is Letters.Letter:                       # and as sharp as a headset, at 1600x1200
			var c := Camera3D.new(); c.near = 0.01; c.fov = 33; add_child(c); c.make_current(); c.look_at_from_position(r.cam.global_position, l.global_position); await shot(dir, k + "_eye"); r.cam.make_current(); c.queue_free()
	get_tree().quit()
func wait(n: int) -> void: for i in n: await get_tree().process_frame
func shot(dir: String, k: String) -> void:
	for i in 3: await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [dir, k.replace(":", "_")])
