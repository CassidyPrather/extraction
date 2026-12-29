extends Node3D
# godot --path . res://tools/shot.tscn -- out_dir [name ...]     views from tools/views.json
func _ready() -> void:
	var args := OS.get_cmdline_user_args(); var dir := args[0]; var only := args.slice(1)
	var m := Main.new(); m.saving = false; add_child(m); await m.woke; m.started = false; var w := m.world      # the whole game, held still
	m.rig.set_process(false); m.rig.set_physics_process(false); m.rig.visible = false; m.rig.busy = true; m.hint.get_parent().hide(); m.rig.global_position = Vector3(0, 60, 0)
	for l in m.letters.windows.values(): l.visible = false
	for h in OS.get_environment("HIDE").split(",", false):        # HIDE=lake,mirror,ground: what makes that mark on the picture?
		if h == "lake": w.lake.visible = false
		elif h == "mirror": for q in w.mirrored: q.layers = 0
		elif h == "pool": for q in w.pooled: q[0].layers = 0
		elif h == "life": m.life.visible = false
		else: for c in w.get_children(): if c.name.begins_with(h): c.visible = false; w.town.erase(c)
	var cam := Camera3D.new(); cam.near = 0.05; cam.far = 1500; add_child(cam); cam.make_current()
	var views: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("VIEWS") if OS.has_environment("VIEWS") else "res://tools/views.json"))
	await get_tree().physics_frame; await get_tree().physics_frame
	var lit := OmniLight3D.new(); add_child(lit); lit.omni_range = m.lamp.omni_range; lit.light_color = m.lamp.light_color; lit.light_energy = m.lamp.light_energy; lit.omni_attenuation = m.lamp.omni_attenuation; lit.visible = false      # the lantern you carry
	if OS.get_environment("SHADE") != "0": Lantern.shade(lit)
	print("ready ", Time.get_ticks_msec())
	for n in views:
		if only.size() and not only.has(n): continue
		var v: Dictionary = views[n]
		w.which = v.get("sky", 0); w.set_evening(v.evening); w.wet = -100; w.set_water(v.water); w.set_wet(v.get("wet", v.water))
		m.boat.s = v.get("boat", 1.0 if v.water < -0.5 else 0.0); m.boat.place(); m.boat.set_physics_process(false); m.boat.plank_a = 1.0 if m.boat.aground or m.boat.s <= 0.0 else 0.0; m.boat.swing()
		for l in m.letters.windows.values(): l.visible = v.get("lit", false)
		m.life.falling = v.get("falling", false); m.life.alarm = v.get("falling", false); m.life.open = 1.0 if m.life.falling else 0.0
		for f in m.life.fish: f.n.visible = false
		if v.water < -20: m.life.strand()
		for h in m.herons: h.queue_free()
		m.herons.clear()
		for q in v.get("herons", []):          # [x, z, yaw, look x, y, z, 1 if it is down]
			var h := Heron.new(); add_child(h); m.herons.append(h); Heron.NODES.STAGE = [q[0], q[1]]; h.start("STAGE"); h.rotation.y = deg_to_rad(q[2]); h.look_at_only = Vector3(q[3], q[4], q[5]); h.settle()
			if q.size() > 6: for k in 3: h.shot("knee%d" % k, h.global_position); if k == 2: for f in 240: h._physics_process(1.0 / 60.0)          # sat down for the night
		var p := Vector3(v.eye[0], v.eye[1], v.eye[2]); var t := Vector3(v.look[0], v.look[1], v.look[2])
		if v.get("stand", false): p = w.ground(p) + Vector3.UP * 1.65
		if v.has("down"): t = p + Vector3(t.x - p.x, -v.down, t.z - p.z)
		if not OS.has_environment("ALL"): w.drown(p)
		w.dipped(m.boat.pools, Vector3(m.boat.global_position.x, w.marks_y if m.boat.aground else 99.0, m.boat.global_position.z), p)
		w.adapt(p, 0.0, (t - p).normalized()); lit.light_energy = m.lamp.light_energy; lit.visible = v.get("lantern", false); lit.position = p + (t - p).normalized() * 0.35 + (t - p).cross(Vector3.UP).normalized() * 0.3 - Vector3.UP * 0.35
		RenderingServer.global_shader_parameter_set("g_flame", Vector4(lit.position.x, lit.position.y, lit.position.z, float(lit.visible)))
		cam.fov = v.get("fov", 62.0); cam.look_at_from_position(p, t)
		var own: Node3D = body(v.me, cam) if v.has("me") else null
		for i in 4: await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/%s.png" % [dir, n])
		if own: own.queue_free()
		print(n, "  tris ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), "  draws ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), "  of it shadow ", get_viewport().get_render_info(1, 1), " ", get_viewport().get_render_info(1, 2))
	get_tree().quit()

# "me": {"right": "gun", "left": "lantern"} what you see of yourself: hands, what is in them, and your belt
func body(me: Dictionary, cam: Camera3D) -> Node3D:
	var o := Node3D.new(); add_child(o); o.global_position = cam.global_position; o.rotation.y = cam.global_rotation.y
	for q in [["belt", Vector3.ZERO], ["holster", Vector3(0.215, 0.0, 0.03)], ["satchel", Vector3(-0.24, -0.03, 0.04)], ["cartridge_box", Vector3(0.075, -0.05, -0.155)]]:
		World.thing(q[0], o, q[1] + Vector3(0, -0.72, 0.02)).set_instance_shader_parameter("inside", 0.8)
	for s in [1.0, -1.0]:
		var what: String = me.get("right" if s > 0 else "left", ""); if what == "none": continue
		var h := Hand.new(s); o.add_child(h); var at: Array = me.get("right_at" if s > 0 else "left_at", [0.19 * s, -0.27, -0.44, 8, 6 * s, 0]); h.position = Vector3(at[0], at[1], at[2]); h.rotation_degrees = Vector3(at[3], at[4], at[5])
		for f in 5: h.pose(f, 0.10 + 0.04 * f)
		if what:
			var i: Item = Revolver.create() if what == "gun" else Item.make(what, 0.5)
			if what == "lantern": World.thing("flame", i); World.thing("lantern_glass", i); i.hold = Transform3D(Basis.IDENTITY, Vector3(-0.005, 0.0, -0.02))
			for q: Dictionary in Letters.ALL: if q.part == what: i.hold = Transform3D(Basis.from_euler(q.hold[1]), q.hold[0])
			h.take(i); i.set_physics_process(false)
			if what == "lantern": i.global_rotation = Vector3(0, o.global_rotation.y, 0)
			for f in 5: h.pose(f, h.stops[f] if f or what != "gun" else 0.26)
		h.bend()
	return o
