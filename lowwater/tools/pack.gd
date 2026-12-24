extends SceneTree
# Turns tools/*.py output (build/*.bin) into Godot resources. Run headless.
const LOOPS := ["roar", "lap", "lens", "tick", "wind", "night", "day"]
const OLD := {"step_stone": "footsteps/concrete", "step_wood": "footsteps/wood", "step_water": "footsteps/water", "step_grass": "footsteps/gravel", "wind": "ambience/wind_mountain", "night": "ambience/insects_night", "day": "ambience/rural",
	"shot": "guns/pistol_shot", "far_shot": "guns/distant_shot", "dry": "guns/dry_fire", "round": "guns/shell_insert", "open": "guns/shotgun_open", "close": "guns/shotgun_close", "casing": "guns/casing", "hit_stone": "impacts/concrete", "hit_metal": "impacts/metal", "hit_wood": "impacts/wood", "ricochet": "impacts/ricochet",
	"clank": "machines/clank", "groan": "machines/groan", "servo": "machines/servo", "cloth": "physical/cloth", "catch": "physical/catch", "glass": "physical/glass_break", "wood": "physical/drop_wood", "metal": "physical/drop_metal", "tin": "physical/handle_metal", "whoosh": "physical/whoosh", "creak": "physical/door_creak", "paper": "physical/handle_plastic", "hurt": "physical/body_hit"}

func _init() -> void:
	var only := OS.get_cmdline_user_args()               # -- show: just that one
	if only.size(): for f in only: pack(f)
	if only.size(): quit(); return
	for n in ["noise", "cobble", "ashlar"]:
		var img := Image.load_from_file("res://build/%s.png" % n)
		img.generate_mipmaps()
		ResourceSaver.save(ImageTexture.create_from_image(img), "res://build/%s.res" % n)
	ResourceSaver.save(Image.load_from_file("res://build/probe.png"), "res://build/probe.res")       # headless Godot can't save 3D textures; world.gd slices it
	DirAccess.make_dir_recursive_absolute("res://build/snd")
	for f in DirAccess.get_files_at("res://build/snd"):
		if not f.ends_with(".wav"): continue
		var w := AudioStreamWAV.load_from_file("res://build/snd/" + f, {"compress/mode": 2})
		if f.get_basename() in LOOPS: w.loop_mode = AudioStreamWAV.LOOP_FORWARD; w.loop_end = int(w.get_length() * w.mix_rate)
		ResourceSaver.save(w, "res://build/snd/%s.res" % f.get_basename(), ResourceSaver.FLAG_COMPRESS)
	for k in OLD:                                     # from the first game's CC0 library
		for i in range(1, 9):
			var p: String = "../assets/audio/%s_%d.ogg" % [OLD[k], i]
			if not FileAccess.file_exists(p): break
			var o := AudioStreamOggVorbis.load_from_file(p); o.loop = k in LOOPS
			ResourceSaver.save(o, "res://build/snd/%s_%d.res" % [k, i])
	for f in DirAccess.get_files_at("res://build"):
		if f.ends_with(".bin") and f != "show.bin": pack(f.get_basename())
	quit()

func pack(name: String) -> void:
	for f in DirAccess.get_files_at("res://build"):         # what an earlier, larger build left would be drawn too
		if f.begins_with(name + ".") and f.ends_with(".res"): DirAccess.remove_absolute("res://build/" + f)
	var f := FileAccess.open("res://build/%s.bin" % name, FileAccess.READ)
	var n := f.get_32()
	var head: Dictionary = JSON.parse_string(f.get_buffer(n).get_string_from_utf8())
	var base := 4 + n
	var out := FileAccess.open("res://build/%s.json" % name, FileAccess.WRITE)
	out.store_string(JSON.stringify(head.meta)); out.close()
	for part in head.parts:
		var h: Dictionary = head.parts[part]
		var get_f := func(k: String) -> PackedFloat32Array:
			f.seek(base + int(h[k][0])); return f.get_buffer(int(h[k][1])).to_float32_array()
		var p: PackedFloat32Array = get_f.call("p"); var nn: PackedFloat32Array = get_f.call("n")
		var c: PackedFloat32Array = get_f.call("c"); var u: PackedFloat32Array = get_f.call("uv"); var w: PackedFloat32Array = get_f.call("uv2")
		f.seek(base + int(h.i[0])); var idx := f.get_buffer(int(h.i[1])).to_int32_array()
		var cnt := p.size() / 3; var boned := h.has("bi"); var bi := PackedInt32Array(); var bw := PackedFloat32Array()
		if boned: f.seek(base + int(h.bi[0])); bi = f.get_buffer(int(h.bi[1])).to_int32_array(); bw = get_f.call("bw")
		var V := PackedVector3Array(); var N := PackedVector3Array(); var C := PackedColorArray(); var U := PackedVector2Array(); var W := PackedVector2Array()
		V.resize(cnt); N.resize(cnt); C.resize(cnt); U.resize(cnt); W.resize(cnt)
		for i in cnt:
			V[i] = Vector3(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]); N[i] = Vector3(nn[i * 3], nn[i * 3 + 1], nn[i * 3 + 2])
			C[i] = Color(sqrt(c[i * 4]), sqrt(c[i * 4 + 1]), sqrt(c[i * 4 + 2]), sqrt(minf(c[i * 4 + 3], 4.0) / 4.0))
			U[i] = Vector2(u[i * 2], u[i * 2 + 1]); W[i] = Vector2(w[i * 2], w[i * 2 + 1])
		# cut into tiles so what is behind you isn't drawn
		var small: bool = "~" in part
		var cell := 1000.0 if name != "town" else 160.0 if part.begins_with("shore") or part == "meadow" else 40.0 if not small else 20.0 if part.ends_with("2") else 12.0
		var bins := {}
		for t in range(0, idx.size(), 3):
			var m := V[idx[t]]
			var key := Vector2i(int(floor(m.x / cell)), int(floor(m.z / cell))) if name == "town" else Vector2i.ZERO
			if not bins.has(key): bins[key] = PackedInt32Array()
			bins[key].append_array(idx.slice(t, t + 3))
		var am := ArrayMesh.new()
		var meshes: Array[ArrayMesh] = []
		for key in bins:
			var remap := PackedInt32Array(); remap.resize(cnt); remap.fill(-1)
			var a := []; a.resize(Mesh.ARRAY_MAX)
			var vv := PackedVector3Array(); var vn := PackedVector3Array(); var vc := PackedColorArray(); var vu := PackedVector2Array(); var vw := PackedVector2Array(); var ni := PackedInt32Array(); var vi := PackedInt32Array(); var vq := PackedFloat32Array()
			for q in bins[key]:
				if remap[q] < 0:
					remap[q] = vv.size(); vv.append(V[q]); vn.append(N[q]); vc.append(C[q]); vu.append(U[q]); vw.append(W[q])
					if boned: vi.append_array(bi.slice(q * 4, q * 4 + 4)); vq.append_array(bw.slice(q * 4, q * 4 + 4))
				ni.append(remap[q])
			a[Mesh.ARRAY_VERTEX] = vv; a[Mesh.ARRAY_NORMAL] = vn; a[Mesh.ARRAY_COLOR] = vc; a[Mesh.ARRAY_TEX_UV] = vu; a[Mesh.ARRAY_TEX_UV2] = vw; a[Mesh.ARRAY_INDEX] = ni
			if boned: a[Mesh.ARRAY_BONES] = vi; a[Mesh.ARRAY_WEIGHTS] = vq
			if part == "ground" or small or boned or ni.size() < 900:
				var one := ArrayMesh.new(); one.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); meshes.append(one)
			else:
				var im := ImporterMesh.new(); im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a); im.generate_lods(25.0, 60.0, []); meshes.append(im.get_mesh())
		var i := 0
		for one in meshes:
			ResourceSaver.save(one, "res://build/%s.%s.%d.res" % [name, part, i], ResourceSaver.FLAG_COMPRESS); i += 1
		if h.has("col"):
			var q: PackedFloat32Array = get_f.call("col"); var faces := PackedVector3Array(); faces.resize(q.size() / 3)
			for j in faces.size(): faces[j] = Vector3(q[j * 3], q[j * 3 + 1], q[j * 3 + 2])
			var s := ConcavePolygonShape3D.new(); s.set_faces(faces); s.backface_collision = true
			ResourceSaver.save(s, "res://build/%s.%s.col.res" % [name, part], ResourceSaver.FLAG_COMPRESS)
	print("packed ", name, " ", head.parts.size())
