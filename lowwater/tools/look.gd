extends Node3D
# Close looks at the models: godot --path . res://tools/look.tscn -- out.png name [name ...]
func _ready() -> void:
	var a := OS.get_cmdline_user_args(); var w := World.new(); add_child(w); w.set_evening(0.12)
	var cam := Camera3D.new(); cam.near = 0.01; cam.fov = 30; add_child(cam); cam.make_current()
	var shots: Array[Image] = []
	for n in a.slice(1):
		var bits := n.split(":"); var o := Node3D.new(); add_child(o); o.position = Vector3(20, 60, 0)
		var maker: Script = load("res://game/%s.gd" % bits[1]) if bits.size() > 1 and bits[1] else null
		if maker: o.add_child(maker.new())
		else: World.thing(bits[0], o)
		for i in 3: await get_tree().process_frame
		var box := AABB(); var first := true
		for m in o.find_children("*", "MeshInstance3D", true, false):
			var b: AABB = o.global_transform.affine_inverse() * m.global_transform * m.mesh.get_aabb()
			box = b if first else box.merge(b); first = false
		var c := o.position + box.get_center(); var r := box.size.length() * 0.5
		var yaw := deg_to_rad(float(bits[2])) if bits.size() > 2 else -2.3
		cam.look_at_from_position(c + Vector3(sin(yaw), 0.35, cos(yaw)).normalized() * r / tan(deg_to_rad(15)) * 1.02, c)
		for i in 3: await RenderingServer.frame_post_draw
		shots.append(get_viewport().get_texture().get_image()); o.queue_free()
	var k := ceili(sqrt(shots.size())); var s := shots[0].get_size(); var rows := ceili(shots.size() / float(k))
	var sheet := Image.create(s.x * k, s.y * rows, false, shots[0].get_format())
	for i in shots.size(): sheet.blit_rect(shots[i], Rect2i(Vector2i.ZERO, s), Vector2i(i % k, i / k) * s)
	sheet.save_png(a[0]); get_tree().quit()
