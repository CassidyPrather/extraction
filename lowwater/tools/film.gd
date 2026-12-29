extends Node3D
# tools/film.sh OUT shot ...   a film of the game itself, with its own clock, light, Herons and sound; only the camera is on rails. The shots are in tools/film.json
var m: Main; var shot := {}; var t := 0.0; var ways := []

func _ready() -> void:
	var a := OS.get_cmdline_user_args(); shot = JSON.parse_string(FileAccess.get_file_as_string("res://tools/film.json"))[a[0]]; seed(int(shot.get("seed", 1)))
	m = Main.new(); m.saving = false; add_child(m); await m.woke; m.hint.get_parent().hide(); m.day = int(shot.get("day", 1)); m.health = 99
	var r := m.rig; r.busy = true; r.set_physics_process(false); r.set_process(false); r.dark = 0.0; r.lids = 0.0
	if not shot.get("hands", false): for h in r.hands: h.visible = false
	r.belt.visible = false; r.cam.fov = shot.get("fov", 60.0); r.cam.top_level = true
	if shot.get("lantern", false): m.lantern.reparent(r.cam, false); m.lantern.where = "film"; m.lantern.transform = Transform3D(Basis.IDENTITY, Vector3(0.42, -0.42, -0.55))
	for k in ["eye", "look"]: ways.append(PackedVector3Array(shot[k].map(func(q: Array) -> Vector3: return Vector3(q[0], q[1], q[2]))))
	if shot.has("clock"):          # the lake has gone down that far already, and the Herons have been about since they were due
		m.rig.global_position = Vector3(0, 60, -200); m.boat.s = 1.0; m.boat.place(); m.clock = minf(87.0, shot.clock)
		if shot.clock > 88.0: for i: int in int((minf(shot.clock, 600.0) - 87.0) * 20.0):
			m._physics_process(0.05)
			for h: Heron in m.herons: h._physics_process(0.05)
		m.clock = shot.clock - shot.get("pre", 2.0)
	if shot.has("peer"):            # one at a window, looking for whoever has the camera
		var h := Heron.new(["N", "O"]); m.add_child(h); h.start("N"); m.herons.append(h); var w: Array = shot.peer; r.busy = false; h.last_seen = Vector3(w[0] + 3.0, w[1] - 1.7, w[2]); h.pane = Vector3(w[0], w[1], w[2]); h.enter(Heron.HUNT)
	if shot.has("walks"): var h := Heron.new(shot.walks); m.add_child(h); h.start(shot.walks[0]); m.herons.append(h)          # one that comes by when it's wanted
	m.haste = 0.0; var n := 0; for q in m.letters.windows.values(): q.visible = n < int(shot.get("lit", 0)); n += 1
	m.world.which = int(shot.get("sky", 0))
	if shot.has("evening"): m.world.set_evening(shot.evening)
	t = -float(shot.get("pre", 2.0)); set_process(true); m.world.adapt(where(0.0)[0], 0.0, where(0.0)[1])

func where(k: float) -> Array:
	var out := []
	for w: PackedVector3Array in ways:
		var n := w.size() - 1; var x := clampf(k, 0.0, 1.0) * n; var i := mini(int(x), maxi(n - 1, 0)); var f := x - i
		out.append(w[0] if n == 0 else w[i].cubic_interpolate(w[i + 1], w[maxi(i - 1, 0)], w[mini(i + 2, n)], f))
	return [out[0], (out[1] - out[0]).normalized()]

func _process(d: float) -> void:
	if ways.size() < 2: return
	t += d; var k := t / float(shot.secs); k = lerpf(k, smoothstep(0.0, 1.0, k), shot.get("ease", 0.5)); var p := where(k)
	if t > 0.0: m.pace = shot.get("pace", 1.0)
	m.rig.dark = 0.0; m.rig.lids = 0.0; m.rig.cam.global_transform = Transform3D(Basis.looking_at(p[1]), p[0]); m.rig.global_position = p[0] - Vector3.UP * 1.6 if not shot.get("alone", false) else Vector3(0, 60, -200)
	if t >= float(shot.secs) + 0.3: get_tree().quit()
