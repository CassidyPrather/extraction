class_name Letters extends Node3D
## What people wrote, what they asked for, and which window is theirs.
const ALL := [
	{part = "tin", at = "bakery", home = 12, who = "Ines", mass = 0.5, soft = "tin", hold = [Vector3(-0.02, 0, -0.03), Vector3(0, PI / 2, 0)],
		text = "To whoever has the boat now,\n\nMy mother's recipes are in a red tin on the bakery counter. The bakery is on the east side of the square, up the few steps.\n\nPeople keep asking me for the plum loaf and for six years I've said it's a secret. It isn't. I just don't have it.\n\nInes"},
	{part = "bell", at = "school", home = 18, who = "Miss Adair", mass = 0.6, soft = "metal", hold = [Vector3(0.006, 0.0, 0.0), Vector3(0, 0, 0)],
		text = "Dear ferry,\n\nThe school handbell, please. All the way up Long Hill, on my desk.\n\nI rang it for twenty-two years, so I can tell you it rings whether you want it to or not. Walk as if you were carrying soup.\n\nMiss Adair"},
	{part = "clock", at = "blue", home = 8, who = "Tomas", mass = 0.9, soft = "wood", hold = [Vector3(-0.10, 0.02, -0.02), Vector3(-0.25, 0.2, 0)],
		text = "Hello,\n\nThe clock from the front room. Lower street, blue door.\n\nIt never told the right time. Dad set it by the noon bus and the bus was always late. I'd like to be late like that again.\n\nTomas"},
	{part = "cornet", at = "belfry", home = 22, who = "Bruno", mass = 0.8, soft = "metal", hold = [Vector3(-0.012, 0.035, 0.0), Vector3(0, 0, 0)],
		text = "I left my cornet at the top of the church tower. I was going to play everyone out on the last night, and then I couldn't.\n\nIt's ninety-six steps. If there's a note left in it, play it once up there. I'll be listening.\n\nBruno"},
	{part = "ironcat", at = "mill", home = 4, who = "Oskar", mass = 5.0, soft = "metal", hold = [Vector3(-0.07, 0.05, -0.02), Vector3(0, PI + 0.3, 0)],
		text = "The mill cat. He's iron and he held our door open for forty years.\n\nLowest door on the quay, so it's the first to flood. You will not get him in a bag. We tried, when we left.\n\nBring him if you can. If not, say hello.\n\nOskar"},
]
const HANDS := [["Ink Free", 1.0, "1d2433"], ["Segoe Print", 1.0, "4a2a22"], ["Segoe Script", 1.0, "1f2c5c"], ["Bradley Hand ITC", 1.0, "20242c"], ["Ink Free", 1.0, "2b2a33"], ["Segoe Print", 1.0, "2a1c10"]]      # every writer has a hand and an ink
const PITCH := 0.0095; const FIRST := 0.0645          # from line to line, and the first line: ruled so in tools/things.py
const NOTE := "You've got the boat, then.\n\nPull the rope, hand over hand, out to the red buoy. When the horn goes they open the dam, and you go down with the lake.\n\nOne horn later on: start back. Two: run. Miss the boat and you'll wake up here with an empty bag.\n\nThe Herons only see what their lamp touches. They hear everything. They leave the boat alone, I never found out why.\n\nNothing rots down there, don't ask me how. I had an apple off the stall once. It was fine.\n\nBed's there when you're done.\n\nM."

var back: Array[String] = []          # what has come home, in order
var finds := {}                       # part -> Item
var board: Array[Letter] = []
var windows := {}

class Letter extends Item:
	var slot := Transform3D.IDENTITY
	func desk() -> Vector3: return Vector3(-0.20, 0.13, 0.13)
	func can_bag() -> bool: return true
	func inside(k: float) -> void: super(k); glow(0.30 if k >= 1.0 else 0.08, Color(0.95, 0.86, 0.68))

class Find extends Item:
	var ring := 0.0
	var v0 := Vector3.ZERO
	func tick(h: Hand, d: float) -> void:
		ring -= d; var jerk := (h.vel - v0).length() / maxf(d, 0.001); v0 = v0.lerp(h.vel, 1.0 - exp(-20.0 * d))
		if part == "bell" and ring < 0.0 and jerk > 26.0 and h.vel.length() > 0.5:
			ring = 0.28; Sound.at("handbell", global_position, clampf(-16.0 + h.vel.length() * 7.0, -16, 2), 1, 9); Main.it.noise(global_position, clampf(h.vel.length() * 9.0, 6, 28)); h.buzz(0.5, 0.04)
		if part == "cornet":
			var mouth := global_transform * Vector3(0, 0, 0.24); var face := Main.it.rig.head() - Vector3.UP * 0.07
			var press := h.trigger > 0.6 or h.use_a
			if press and ring < 0.0 and (mouth.distance_to(face) < 0.17 or not Main.it.rig.vr):
				ring = 0.55; var up := -global_basis.z.y; var n := 1 + clampi(int((up + 0.5) * 4.0), 0, 3); Sound.at("cornet_%d" % n, global_position, 2, 1, 14); Main.it.noise(global_position, 70.0); h.buzz(0.6, 0.3)
				Main.it.played(global_position)
	func desk() -> Vector3: return Vector3(-0.2, 0.16, 0.05) if part == "cornet" else Vector3(-0.06, 0.03, -0.02)

func _init() -> void: name = "Letters"

func start(done: Array) -> void:
	for k in done: back.append(k)
	pin(NOTE, 0)
	for i in ALL.size():
		var a: Dictionary = ALL[i]; window(a)
		if i < 3 + back.size(): pin(a.text, i + 1)
		var f := Find.new(); f.build(a.part, a.mass); f.title = {tin = "recipe tin", bell = "school bell", clock = "clock", cornet = "cornet", ironcat = "iron cat"}[a.part]; f.soft = a.soft; f.heavy = a.part == "ironcat"; f.reach = 0.16
		f.hold = Transform3D(Basis.from_euler(a.hold[1]), a.hold[0]); add_child(f); finds[a.part] = f; f.home = where_it_was(a, f)
		if back.has(a.part): shelve(f)
		else: put_back(f)

func where_it_was(a: Dictionary, f: Item) -> Transform3D:
	var m: Array = World.it.marks.finds[a.at]; return rest(f, Vector3(m[0], m[1], m[2]), deg_to_rad(m[3]) + 0.3)

func rest(f: Item, p: Vector3, yaw: float) -> Transform3D:
	var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 0.35, p + Vector3.DOWN * 1.5, 1); var h := get_world_3d().direct_space_state.intersect_ray(q)
	var y: float = h.position.y if h else p.y; return Transform3D(Basis(Vector3.UP, yaw), Vector3(p.x, y - f.mesh.mesh.get_aabb().position.y + 0.002, p.z))

func put_back(f: Item) -> void:                       # where they left it
	if f.hand: f.hand.item = null
	Main.it.rig.forget(f); f.dropped(); f.reparent(self); f.scale = Vector3.ONE; f.global_transform = f.home; f.freeze = true; f.visible = true

func slot(i: int) -> Vector3: var s: Array = World.it.marks.shelf[i]; return Vector3(s[0], s[1], s[2])

func shelve(f: Item) -> void:
	var i := 0
	for k in ALL.size(): if ALL[k].part == f.part: i = k
	if f.hand: f.hand.item = null
	Main.it.rig.forget(f); f.hand = null; f.reparent(self); f.scale = Vector3.ONE; f.global_transform = rest(f, slot(i), 0.25 * (i - 2) * 0.4); f.freeze = true; f.where = "shelf"; f.visible = true; f.inside(0.4)
	if not back.has(f.part): back.append(f.part); lit(f.part)
	else: windows[f.part].visible = true

func lit(part: String) -> void:
	var n: Node3D = windows[part]; Sound.at("wood", finds[part].global_position, -6)
	await get_tree().create_timer(1.2).timeout
	n.visible = true; Sound.at("window_%d" % back.size(), n.global_position, 10, 1, 120)
	for m in n.get_children(): m.scale = Vector3.ONE * 0.01; create_tween().tween_property(m, "scale", Vector3.ONE, 1.8).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	if 3 + back.size() <= ALL.size() + 0 and 2 + back.size() < ALL.size(): pin(ALL[2 + back.size()].text, 3 + back.size()); Sound.at("paper", board[-1].global_position, -4)
	if back.size() == ALL.size(): Main.it.ending()

func pin(text: String, i: int) -> void:
	var l := Letter.new(); l.build("letter%d" % i, 0.05); l.title = "letter"; l.soft = "paper"; l.reach = 0.12; l.hold = Transform3D(Basis.from_euler(Vector3(-0.35, 0.25, 0.0)), Vector3(-0.055, 0.105, -0.05)); add_child(l)
	var t := Label3D.new(); var f := SystemFont.new(); f.font_names = PackedStringArray([HANDS[i][0], "Ink Free", "Segoe Print", "Bradley Hand", "Noteworthy", "Liberation Serif", "serif"]); t.font = f; t.font_size = 64
	var left := -0.054 if i == 2 else -0.066; var right := 0.066; var room: int = [18, 17, 17, 16, 13, 16][i]       # Bruno needs the foot of the page for his tune
	var parts := text.split("\n\n"); var line := ""
	for k in parts.size(): line += ("" if k == 0 else "\n") + ("\u00a0".repeat(16) if k == parts.size() - 1 else "" if k == 0 else "\u00a0".repeat(5)) + parts[k]
	var px := 0.0100 / 64
	while px > 0.0055 / 64:                               # as large as the page allows
		if f.get_multiline_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, (right - left) / px, 64).y <= f.get_height(64) * (room + 0.5): break
		px *= 0.97
	l.mesh.visibility_range_end = 9.0; t.visibility_range_end = 9.0
	t.text = line; t.pixel_size = px; t.width = (right - left) / px; t.line_spacing = PITCH / px - f.get_height(64); t.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; t.autowrap_trim_flags = 0; t.modulate = Color(HANDS[i][2]); t.outline_size = 0
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT; t.vertical_alignment = VERTICAL_ALIGNMENT_TOP; t.position = Vector3(left, FIRST + f.get_ascent(64) * px, 0.0016); t.shaded = false; t.double_sided = false; t.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC; l.add_child(t)
	var m: Array = World.it.marks.rooms.letters; var b := Basis(Vector3.UP, deg_to_rad(m[3])); var row := i / 3; var col := i % 3
	l.slot = Transform3D(b * Basis(Vector3.BACK, [0.04, -0.06, 0.05, -0.03, 0.07, -0.05][i]), Vector3(m[0], m[1], m[2]) + b * Vector3((col - 1) * 0.40, 0.22 - row * 0.40, 0.012 + 0.002 * i)); board.append(l); hang(l)

func hang(l: Letter) -> void:
	if l.hand: l.hand.item = null
	l.hand = null; l.reparent(self) if l.get_parent() != self else null; l.global_transform = l.slot; l.freeze = true; l.where = ""; l.visible = true; l.inside(0.3)

## Their window: a warm square on the far shore, its glow, and the lake's copy of it.
func window(a: Dictionary) -> void:
	var h: Array = World.it.marks.homes[a.home]; var n := Node3D.new(); add_child(n); n.position = Vector3(h[0], h[1], h[2]); n.visible = false; windows[a.part] = n
	var to := Vector3(0, 2, -70) - n.position; n.rotation.y = atan2(to.x, to.z)
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for q in [Vector2(-1.7, -2.0), Vector2(1.7, 2.0), Vector2(1.7, -2.0), Vector2(-1.7, -2.0), Vector2(-1.7, 2.0), Vector2(1.7, 2.0)]: st.set_color(Color(1.0, 0.86, 0.58, 1)); st.set_normal(Vector3.BACK); st.set_uv(Vector2.ONE); st.set_uv2(Vector2(8, 0)); st.add_vertex(Vector3(q.x, q.y, 0.8))
	var mesh := st.commit(); var m := MeshInstance3D.new(); m.mesh = mesh; m.material_override = World.it.paint; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.add_child(m); World.it.reflect(mesh, n)
	n.add_child(Life.halo(Color(1.0, 0.60, 0.22), 24.0, 0.8))
