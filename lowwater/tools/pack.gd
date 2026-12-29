extends SceneTree
# Turns tools/*.py output (build/*.bin) into Godot resources. Run headless.
const LOOPS := ["roar", "flood", "lap", "hull", "shore", "under", "lens", "tick", "wind", "night", "day"]
const OLD := {"step_stone": "footsteps/concrete", "step_wood": "footsteps/wood", "step_water": "footsteps/water", "step_grass": "footsteps/grass", "step_mud": "footsteps/mud", "wind": "ambience/wind_mountain", "night": "ambience/insects_night", "day": "ambience/rural",
	"dry": "guns/dry_fire", "round": "guns/shell_insert", "close": "guns/shotgun_close", "casing": "guns/casing", "hit_stone": "impacts/concrete", "hit_metal": "impacts/metal", "hit_wood": "impacts/wood", "ricochet": "impacts/ricochet",
	"clank": "machines/clank", "groan": "machines/groan", "servo": "machines/servo", "cloth": "physical/cloth", "catch": "physical/catch", "glass": "physical/glass_break", "wood": "physical/drop_wood", "metal": "physical/drop_metal", "tin": "physical/handle_metal", "whoosh": "physical/whoosh", "creak": "physical/door_creak", "paper": "lake/paper", "hurt": "physical/body_hit",
	"gull": "lake/gull", "wings": "lake/wings", "flop": "lake/flop", "lap": "lake/lap", "hull": "lake/hull", "shore": "lake/shore", "roar": "lake/roar", "flood": "lake/flood", "under": "lake/under", "splash": "lake/splash", "dip": "lake/dip", "swim": "lake/swim", "land": "lake/land", "rope": "lake/rope", "strain": "lake/strain", "lantern": "lake/lantern", "handbell": "lake/handbell", "crash": "lake/crash"}
const LATE := {"clank": [1, 2, 6, 7, 8], "servo": [4], "dry": [2, 6], "step_stone": [5], "step_grass": [5], "step_mud": [6], "tin": [7]}          # takes that keep you waiting for the hit

func _init() -> void:
	var only := OS.get_cmdline_user_args()               # -- show: just that one; -- snd: just what you hear; -- ink: just the letters
	for f in only:
		if f in ["touch", "sits", "shade"]: continue
		if f == "snd": sounds()
		elif f == "ink": ink()
		else: pack(f)
	if "town" in only or "touch" in only: picture("touch")
	if "town" in only or "shade" in only: picture("shade")
	if "town" in only or "sits" in only: sits()
	if "town" in only: ResourceSaver.save(Image.load_from_file("res://build/probe.png"), "res://build/probe.res")
	if only.size(): quit(); return
	for n in ["noise", "cobble", "sett", "ashlar", "grit", "drift", "mud", "leaf", "turf", "touch", "shade", "clouds"]: picture(n)
	ResourceSaver.save(Image.load_from_file("res://build/probe.png"), "res://build/probe.res")       # headless Godot can't save 3D textures; world.gd slices it
	sounds(); ink(); sits()
	for f in DirAccess.get_files_at("res://build"):
		if f.ends_with(".bin") and f not in ["show.bin", "town_thin.bin", "stuff.bin"]: pack(f.get_basename())
	quit()

func picture(n: String) -> void:
	var img := Image.load_from_file("res://build/%s.png" % n); img.generate_mipmaps()
	ResourceSaver.save(ImageTexture.create_from_image(img), "res://build/%s.res" % n, ResourceSaver.FLAG_COMPRESS if n == "touch" else 0)

func sits() -> void:                                      # what tools/sits.py found: a film for the furniture of each room
	picture("sits"); var all: Array = JSON.parse_string(FileAccess.get_file_as_string("res://build/sits.json")); for f in DirAccess.get_files_at("res://build"): if f.begins_with("sits.") and f.get_extension() == "res" and f != "sits.res": DirAccess.remove_absolute("res://build/" + f)
	for n in all.size():
		var p := PackedVector3Array(); var uv := PackedVector2Array(); var i := PackedInt32Array(); var m := ArrayMesh.new(); var a := []; a.resize(Mesh.ARRAY_MAX)
		for q: Array in all[n]: i.append_array([0, 1, 2, 0, 2, 3].map(func(k: int) -> int: return k + p.size())); for c: Array in q: p.append(Vector3(c[0], c[1], c[2])); uv.append(Vector2(c[3], c[4]))
		a[Mesh.ARRAY_VERTEX] = p; a[Mesh.ARRAY_TEX_UV] = uv; a[Mesh.ARRAY_INDEX] = i; m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); ResourceSaver.save(m, "res://build/sits.%d.res" % n)
	print("packed sits ", all.size())

func ink() -> void:                                       # what tools/hand.py wrote
	for f in DirAccess.get_files_at("res://build"):
		if not (f.begins_with("ink.") and f.ends_with(".png")): continue
		var img := Image.load_from_file("res://build/" + f); img.convert(Image.FORMAT_RG8); img.generate_mipmaps()
		ResourceSaver.save(ImageTexture.create_from_image(img), "res://build/%s.res" % f.get_basename(), ResourceSaver.FLAG_COMPRESS)

func sounds() -> void:
	DirAccess.make_dir_recursive_absolute("res://build/snd")
	for f in DirAccess.get_files_at("res://build/snd"): if f.ends_with(".res"): DirAccess.remove_absolute("res://build/snd/" + f)
	for f in DirAccess.get_files_at("res://build/snd"):
		if not f.ends_with(".wav"): continue
		var w := AudioStreamWAV.load_from_file("res://build/snd/" + f, {"compress/mode": 2})
		if f.get_basename() in LOOPS: w.loop_mode = AudioStreamWAV.LOOP_FORWARD; w.loop_end = int(w.get_length() * w.mix_rate)
		ResourceSaver.save(w, "res://build/snd/%s.res" % f.get_basename(), ResourceSaver.FLAG_COMPRESS)
	for k in OLD:                                     # recorded; ../CREDITS.md says by whom
		for i in range(1, 9):
			var p: String = "../assets/audio/%s_%d.ogg" % [OLD[k], i]
			if not FileAccess.file_exists(p): break
			if i in LATE.get(k, []): continue
			var o := AudioStreamOggVorbis.load_from_file(p); o.loop = k in LOOPS
			ResourceSaver.save(o, "res://build/snd/%s_%d.res" % [k, i])

func pack(name: String) -> void:
	for f in DirAccess.get_files_at("res://build"):         # what an earlier, larger build left would be drawn too
		if f.begins_with(name + ".") and f.ends_with(".res"): DirAccess.remove_absolute("res://build/" + f)
	var f := FileAccess.open("res://build/%s.bin" % (name if name != "town" else "town_thin"), FileAccess.READ)      # tools/thin.py has cut the town up already
	var n := f.get_32()
	var head: Dictionary = JSON.parse_string(f.get_buffer(n).get_string_from_utf8())
	var base := 4 + n
	var out := FileAccess.open("res://build/%s.json" % name, FileAccess.WRITE)
	out.store_string(JSON.stringify(head.meta)); out.close()
	for part in head.parts:
		var h: Dictionary = head.parts[part]
		if int(h.i[1]) == 0 and not h.has("col"): continue          # so far off that nothing was left of it
		var get_f := func(k: String) -> PackedFloat32Array:
			f.seek(base + int(h[k][0])); return f.get_buffer(int(h[k][1])).to_float32_array()
		if not h.has("n"):                                    # shape alone, for shadows
			var q: PackedFloat32Array = get_f.call("p"); var at := PackedVector3Array(); at.resize(q.size() / 3); f.seek(base + int(h.i[0])); var s := []; s.resize(Mesh.ARRAY_MAX); s[Mesh.ARRAY_INDEX] = f.get_buffer(int(h.i[1])).to_int32_array()
			for i in at.size(): at[i] = Vector3(q[i * 3], q[i * 3 + 1], q[i * 3 + 2]).snappedf(1.0 / 1024.0)
			s[Mesh.ARRAY_VERTEX] = at; var bare := ArrayMesh.new(); bare.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, s); ResourceSaver.save(bare, "res://build/%s.%s.res" % [name, part]); continue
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
		if name == "town":                                    # a quarter of a millimetre is fine enough, and round numbers zip small
			for i in cnt: V[i] = V[i].snappedf(1.0 / 4096.0); U[i] = U[i].snappedf(1.0 / 4096.0); W[i] = W[i].snappedf(1.0 / 4096.0)
		var a := []; a.resize(Mesh.ARRAY_MAX); var mesh := ArrayMesh.new()
		a[Mesh.ARRAY_VERTEX] = V; a[Mesh.ARRAY_NORMAL] = N; a[Mesh.ARRAY_COLOR] = C; a[Mesh.ARRAY_TEX_UV] = U; a[Mesh.ARRAY_TEX_UV2] = W; a[Mesh.ARRAY_INDEX] = idx
		if boned: a[Mesh.ARRAY_BONES] = bi; a[Mesh.ARRAY_WEIGHTS] = bw
		if h.has("errs"):
			var lods := {}; for l in h.errs.size(): f.seek(base + int(h["l%d" % l][0])); lods[float(h.errs[l])] = f.get_buffer(int(h["l%d" % l][1])).to_int32_array()
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], lods)
		elif boned or idx.size() < 900: mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		else: var im := ImporterMesh.new(); im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a); im.generate_lods(25.0, 60.0, []); mesh = im.get_mesh()
		ResourceSaver.save(mesh, "res://build/%s.%s%s.res" % [name, part, "" if name == "town" else ".0"], 0 if name == "town" else ResourceSaver.FLAG_COMPRESS)          # Godot squeezes in 4 KB blocks, which only gets in the zip's way
		if h.has("col"):
			var q: PackedFloat32Array = get_f.call("col"); var faces := PackedVector3Array(); faces.resize(q.size() / 3)
			for j in faces.size(): faces[j] = Vector3(q[j * 3], q[j * 3 + 1], q[j * 3 + 2])
			var s := ConcavePolygonShape3D.new(); s.set_faces(faces); s.backface_collision = true
			ResourceSaver.save(s, "res://build/%s.%s.col.res" % [name, part.get_slice(".", 0)], ResourceSaver.FLAG_COMPRESS)
	print("packed ", name, " ", head.parts.size())
