extends Node3D
# Close looks at the models: godot --path . res://tools/look.tscn -- out.png name [name ...]
func _ready() -> void:
	var a := OS.get_cmdline_user_args(); var w := World.new(); add_child(w); w.set_evening(0.12)
	var cam := Camera3D.new(); cam.near = 0.01; cam.fov = 30; add_child(cam); cam.make_current()
	var shots: Array[Image] = []
	for n in a.slice(1):
		var bits := n.split(":"); var o := Node3D.new(); add_child(o); o.position = Vector3(20, 60, 0)
		var maker: Script = load("res://game/%s.gd" % bits[1]) if bits.size() > 1 and bits[1] and not n.begins_with("@") else null
		if n.begins_with("@"): posed(bits[0].substr(1), float(bits[1]) if bits.size() > 1 and bits[1] else 0.0, o); o.position.y = 60
		elif maker: o.add_child(maker.new())
		else: World.thing(bits[0], o)
		for i in 3: await get_tree().process_frame
		var box := AABB(); var first := true
		for m in o.find_children("*", "MeshInstance3D", true, false):
			var b: AABB = o.global_transform.affine_inverse() * m.global_transform * m.mesh.get_aabb()
			if m.name == "glove": b = AABB(o.global_transform.affine_inverse() * m.global_position - Vector3(0.06, 0.05, 0.10), Vector3(0.12, 0.10, 0.20))
			box = b if first else box.merge(b); first = false
		var c := o.position + box.get_center(); var r := box.size.length() * 0.5
		var yaw := deg_to_rad(float(bits[2])) if bits.size() > 2 else -2.3
		cam.look_at_from_position(c + Vector3(sin(yaw), float(bits[3]) if bits.size() > 3 else 0.35, cos(yaw)).normalized() * r / tan(deg_to_rad(15)) * 1.02, c)
		for i in 3: await RenderingServer.frame_post_draw
		shots.append(get_viewport().get_texture().get_image()); o.queue_free()
	var k := ceili(sqrt(shots.size())); var s := shots[0].get_size(); var rows := ceili(shots.size() / float(k))
	var sheet := Image.create(s.x * k, s.y * rows, false, shots[0].get_format())
	for i in shots.size(): sheet.blit_rect(shots[i], Rect2i(Vector2i.ZERO, s), Vector2i(i % k, i / k) * s)
	sheet.save_png(a[0]); get_tree().quit()

# @hand:0.3 a hand closed that far; @hold:gun|lantern|... what a hand looks like holding it; @gun:1 the revolver, open
func posed(what: String, k: float, o: Node3D) -> void:
	if what == "gun":
		var g := Revolver.create(); o.add_child(g); g.freeze = true; g.opening = k > 0.5; g.open = k; g.chamber = PackedInt32Array([1, 1, 2, 1, 0, 1]) if k > 0.5 else g.chamber; g.show_rounds(); g.set_process(false); g.barrel.rotation.x = -k * 0.95; return
	var left := what.begins_with("l_"); if left: what = what.substr(2)
	var h := Hand.new(-1.0 if left else 1.0); o.add_child(h)
	if what == "hand":
		for f in 5: h.pose(f, k)
	else:
		var i: Item = Revolver.create() if what == "gun_" else Item.make(what, 0.5)
		if what == "gun_": pass
		if what == "lantern": World.thing("flame", i); World.thing("lantern_glass", i); i.hold = Transform3D(Basis.IDENTITY, Vector3(-0.005, 0.0, -0.02))
		for q: Dictionary in Letters.ALL: if q.part == what: i.hold = Transform3D(Basis.from_euler(q.hold[1]), q.hold[0])
		h.take(i)
		for f in 5: h.pose(f, h.stops[f] if f or what != "gun_" else 0.26)
	h.bend()
