extends Node3D
# godot --path . res://tools/walk.tscn -- out_dir     films a Heron from the side on its round, and measures what a leg must not do
func _ready() -> void:
	var dir := OS.get_cmdline_user_args()[0]; var m := Main.new(); m.saving = false; add_child(m); await m.woke; m.started = false; var w := m.world
	m.rig.set_process(false); m.rig.set_physics_process(false); m.rig.visible = false; m.rig.busy = true; m.hint.get_parent().hide(); m.rig.global_position = Vector3(0, 60, 0)
	w.set_evening(0.3); w.wet = -100; w.set_water(-27.0); w.set_wet(-18.0); m.boat.s = 1.0; m.boat.place(); m.boat.set_physics_process(false)
	for h in m.herons: h.queue_free()
	m.herons.clear(); seed(4)
	var h := Heron.new(["L", "M", "N", "O"]); add_child(h); m.herons.append(h); h.start("K")
	var cam := Camera3D.new(); cam.fov = 52; cam.near = 0.05; cam.far = 1500; add_child(cam); cam.make_current()
	var was := []; var stretch := 0.0; var under := 0.0; var turn := 0.0; var few := 3; var slide := 0.0; var bob := [9.0, -9.0]; var gone := h.global_position; var shots := 0; var tick := 0; var jerk := 0.0; var v0 := Vector3.ZERO; var y0 := h.body.global_position
	for l in h.legs: was.append([l.at, l.foot.global_basis, l.k])
	RenderingServer.render_loop_enabled = false
	h.set_physics_process(false); await get_tree().physics_frame; await get_tree().physics_frame; var film := OS.has_environment("FILM")
	while tick < 60 * 90:
		h._physics_process(1.0 / 60.0); tick += 1
		for q in [h] + h.find_children("*", "Node3D", true, false): q.force_update_transform()
		var down := 0
		for i in 3:
			var l: Dictionary = h.legs[i]
			if l.k >= 1.0:
				down += 1
				if was[i][2] >= 1.0: slide = maxf(slide, was[i][0].distance_to(l.at)); turn += rad_to_deg((was[i][1] as Basis).get_rotation_quaternion().angle_to(l.foot.global_basis.get_rotation_quaternion()))
				under = maxf(under, absf(w.ground(l.at + Vector3.UP * 1.0).y - l.at.y))
			stretch = maxf(stretch, maxf(l.shin.global_basis.y.length(), l.thigh.global_basis.y.length())); was[i] = [l.at, l.foot.global_basis, l.k]
		few = mini(few, down); var b := h.body.global_position.y - h.ground_y; bob = [minf(bob[0], b), maxf(bob[1], b)]
		var v := (h.body.global_position - y0) * 60.0; y0 = h.body.global_position; if tick > 60 and (v - v0).length() * 60.0 > 12.0 and OS.has_environment("JOLT"): print("jolt at %.2f s: state %d, t %.2f, %s" % [tick / 60.0, h.state, h.t, (v - v0) * 60.0])
		if tick > 60: jerk = maxf(jerk, (v - v0).length() * 60.0)
		v0 = v
		var side := h.global_basis.x * 9.5 + h.global_basis.z * 1.0 + Vector3.UP * 2.0; cam.global_position = h.global_position + side; cam.look_at(h.global_position + Vector3.UP * 2.6)
		if film and tick >= 60 * 3 and tick % 9 == 0 and shots < 24: RenderingServer.force_draw(false); get_viewport().get_texture().get_image().save_png("%s/w%02d.png" % [dir, shots]); shots += 1
	print("walked %.1f m; longest a leg was pulled %.3f of its length; planted feet slid %.3f m and turned %.0f degrees in all; %.2f m off the ground; never fewer than %d down; body %.2f to %.2f high; hardest push %.1f m/s2" % [gone.distance_to(h.global_position), stretch, slide, turn, under, few, bob[0], bob[1], jerk])
	get_tree().quit()
