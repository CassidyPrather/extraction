extends Node3D
# godot --path . res://tools/shot.tscn -- out_dir [name ...]     views from tools/views.json
func _ready() -> void:
	var args := OS.get_cmdline_user_args(); var dir := args[0]; var only := args.slice(1)
	var m := Main.new(); m.saving = false; add_child(m); await m.woke; m.started = false; var w := m.world      # the whole game, held still
	m.rig.set_process(false); m.rig.set_physics_process(false); m.rig.visible = false; m.rig.busy = true; m.hint.get_parent().hide(); m.rig.global_position = Vector3(0, 60, 0)
	for l in m.letters.windows.values(): l.visible = false
	for h in OS.get_environment("HIDE").split(",", false):        # HIDE=lake,mirror,ground: what makes that mark on the picture?
		if h == "lake": w.lake.visible = false
		elif h == "mirror": for q in w.mirrored: q.visible = false
		else: for c in w.get_children(): if c.name.begins_with(h): c.visible = false
	var cam := Camera3D.new(); cam.near = 0.05; cam.far = 1500; add_child(cam); cam.make_current()
	var views: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("VIEWS") if OS.has_environment("VIEWS") else "res://tools/views.json"))
	await get_tree().physics_frame; await get_tree().physics_frame
	var lit := OmniLight3D.new(); add_child(lit); lit.omni_range = m.lamp.omni_range; lit.light_color = m.lamp.light_color; lit.light_energy = m.lamp.light_energy; lit.omni_attenuation = m.lamp.omni_attenuation; lit.visible = false      # the lantern you carry
	print("ready ", Time.get_ticks_msec())
	for n in views:
		if only.size() and not only.has(n): continue
		var v: Dictionary = views[n]
		w.set_evening(v.evening); w.wet = -100; w.set_water(v.water); w.set_wet(v.get("wet", v.water))
		m.boat.s = v.get("boat", 1.0 if v.water < -0.5 else 0.0); m.boat.place(); m.boat.set_physics_process(false); m.boat.plank_a = 1.0 if m.boat.aground or m.boat.s <= 0.0 else 0.0; m.boat.swing()
		for l in m.letters.windows.values(): l.visible = v.get("lit", false)
		m.life.falling = v.get("falling", false); m.life.alarm = v.get("falling", false)
		for f in m.life.fish: f.n.visible = false
		if v.water < -20: m.life.strand()
		for h in m.herons: h.queue_free()
		m.herons.clear()
		for q in v.get("herons", []):          # [x, z, yaw, look x, y, z]
			var h := Heron.new(); add_child(h); m.herons.append(h); Heron.NODES.STAGE = [q[0], q[1]]; h.start("STAGE"); h.rotation.y = deg_to_rad(q[2]); h.look_at_only = Vector3(q[3], q[4], q[5]); h.settle()
		var p := Vector3(v.eye[0], v.eye[1], v.eye[2]); var t := Vector3(v.look[0], v.look[1], v.look[2])
		if v.get("stand", false): p = w.ground(p) + Vector3.UP * 1.65
		w.adapt(p, 0.0); lit.light_energy = m.lamp.light_energy; lit.visible = v.get("lantern", false); lit.position = p + (t - p).normalized() * 0.35 + (t - p).cross(Vector3.UP).normalized() * 0.3 - Vector3.UP * 0.35
		cam.fov = v.get("fov", 62.0); cam.look_at_from_position(p, t)
		for i in 4: await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/%s.png" % [dir, n])
		print(n, "  tris ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), "  draws ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
	get_tree().quit()
