extends Node3D
# godot --path . res://tools/weigh.tscn        what every kind of mesh in the game costs: triangles, how many there are, whether each casts a shadow
func _ready() -> void:
	var m := Main.new(); m.saving = false; add_child(m); await m.woke; m.started = false; var by := {}
	var h := Heron.new(["A"]); m.add_child(h); h.start("A"); await get_tree().physics_frame
	var go := func(n: Node, me: Callable) -> void:
		var q: Mesh = n.mesh if n is MeshInstance3D else n.multimesh.mesh if n is MultiMeshInstance3D and n.multimesh else null
		if q and n.is_visible_in_tree():
			var t := 0; for s: int in q.get_surface_count(): var a: int = q.surface_get_array_index_len(s) if q is ArrayMesh else 0; t += a / 3
			var k: String = q.resource_path.get_file().get_slice(".", 1) if q.resource_path.contains("things.") else q.resource_path.get_file().get_slice(".", 0) + ":" + String(n.name).get_slice("@", 0).get_slice("~", 0).rstrip("0123456789_")
			if not by.has(k): by[k] = [0, 0, 0]
			by[k][0] += t; by[k][1] += 1; by[k][2] += t if n.cast_shadow != 0 else 0
		for c in n.get_children(): me.call(c, me)
	go.call(self, go); var ks := by.keys(); ks.sort_custom(func(a: String, b: String) -> bool: return by[a][0] > by[b][0])
	for k in ks.slice(0, 34): print("%-34s %8d tris in %4d   casting %8d" % [k, by[k][0], by[k][1], by[k][2]])
	get_tree().quit()
