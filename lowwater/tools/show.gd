extends Node3D
# godot --path . res://tools/show.tscn -- out_dir     what tools/show.py built, each from two sides
func _ready() -> void:
	var dir := OS.get_cmdline_user_args()[0]; var w := World.new(); add_child(w); w.set_evening(0.12); w.set_water(-27.0); w.set_wet(-27.0)
	RenderingServer.global_shader_parameter_set("g_lamp", 0.0)
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://build/show.json"))
	var cam := Camera3D.new(); cam.near = 0.05; cam.fov = 38; add_child(cam); cam.make_current(); RenderingServer.global_shader_parameter_set("g_boat", Vector4(0, 500, 0, 0))
	for n in meta:
		var m := MeshInstance3D.new(); m.mesh = load("res://build/show.%s.0.res" % n); m.material_override = w.paint; add_child(m)
	for n in meta:
		var v: Dictionary = meta[n]; var at := Vector3(v.at[0], v.at[1], v.at[2]); var h := float(v.hi); var d := float(v.d)
		for s in v.cams.size() if v.has("cams") else 2:          # entries may bring their own cameras: where, what they look at, how wide
			var a := [0.55, -2.2][s % 2] as float; var mid := at + Vector3.UP * h * 0.5
			cam.look_at_from_position(mid + Vector3(sin(a) * d * 1.15, h * 0.25 + d * 0.28, cos(a) * d * 1.15), mid)
			if v.has("cams"): var q: Array = v.cams[s]; cam.fov = q[2]; cam.look_at_from_position(at + Vector3(q[0][0], q[0][1], q[0][2]), at + Vector3(q[1][0], q[1][1], q[1][2]))
			else: cam.fov = 38
			RenderingServer.global_shader_parameter_set("g_lamp", v.get("lamp", 0.0))
			for i in 3: await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/%s_%d.png" % [dir, n, s])
	get_tree().quit()
