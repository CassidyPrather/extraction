extends Node3D
# godot --path . res://tools/shot.tscn -- out_dir [name ...]     views from tools/views.json
func _ready() -> void:
	var args := OS.get_cmdline_user_args(); var dir := args[0]; var only := args.slice(1)
	var w := World.new(); add_child(w)
	for h in OS.get_environment("HIDE").split(",", false):        # HIDE=lake,mirror,ground: what makes that mark on the picture?
		if h == "lake": w.lake.visible = false
		elif h == "mirror": for m in w.mirrored: m.visible = false
		else: for c in w.get_children(): if c.name.begins_with(h): c.visible = false
	var cam := Camera3D.new(); cam.near = 0.05; cam.far = 1500; add_child(cam); cam.make_current()
	var views: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tools/views.json"))
	var stage: Node = null
	if ResourceLoader.exists("res://game/stage.gd"): stage = load("res://game/stage.gd").new(); add_child(stage)
	await get_tree().physics_frame; await get_tree().physics_frame
	for n in views:
		if only.size() and not only.has(n): continue
		var v: Dictionary = views[n]
		w.set_evening(v.evening); w.wet = -100; w.set_water(v.water); w.set_wet(v.get("wet", v.water))
		if stage: stage.show_for(v, w)
		var p := Vector3(v.eye[0], v.eye[1], v.eye[2]); var t := Vector3(v.look[0], v.look[1], v.look[2])
		if v.get("stand", false): p = w.ground(p) + Vector3.UP * 1.65
		cam.fov = v.get("fov", 62.0); cam.look_at_from_position(p, t)
		for i in 4: await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/%s.png" % [dir, n])
		print(n, "  tris ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), "  draws ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
	get_tree().quit()
