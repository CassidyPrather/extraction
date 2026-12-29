class_name Letters extends Node3D
## What people wrote, what they asked for, and which window is theirs.
const ALL := [
	{part = "tin", at = "bakery", home = 12, who = "Ines", mass = 0.5, soft = "tin", hold = [Vector3(-0.076, -0.014, 0.006), Vector3.ZERO],
		text = "To whoever has the boat now,\n\nMy mother's recipes are in a red tin on the bakery counter. Look for the pretzel, on the side of the square where the last sun falls.\n\nPeople keep asking me for the plum loaf and for six years I've said it's a secret. It isn't. I just don't have it.\n\nInes",
		reply = "To whoever has the boat,\n\nI came over while you slept and copied out the plum loaf. The tin looks right where it is, so I left it.\n\nThe secret was lard. Six years of being asked, and it was lard.\n\nInes"},
	{part = "bell", at = "school", home = 18, who = "Miss Adair", mass = 0.6, soft = "metal", hold = [Vector3(0.006, 0.0, 0.0), Vector3(0, 0, 0)],
		text = "Dear ferry,\n\nThe school handbell, please. All the way up Long Hill, on my desk.\n\nI rang it for twenty-two years, so I can tell you it rings whether you want it to or not. Walk as if you were carrying soup.\n\nMiss Adair",
		reply = "Dear ferry,\n\nThank you. Do keep it. I bought another the week we moved and never cared for the tone, but it will do to answer with.\n\nWhen I see your boat go out I shall ring. You needn't line up.\n\nMiss Adair"},
	{part = "clock", at = "blue", home = 8, who = "Tomas", mass = 0.9, soft = "wood", hold = [Vector3(-0.103, 0.039, -0.008), Vector3(-0.25, 0.2, 0)],
		text = "Hello,\n\nThe clock from the front room. Lower street, blue door.\n\nIt never told the right time. Dad set it by the noon bus and the bus was always late. I'd like to be late like that again.\n\nTomas",
		reply = "Hello,\n\nI came to fetch it, wound it, and sat down for a minute to listen. I missed my bus.\n\nSo it still works. I've left it going on your shelf. You'll want to be late for something one day.\n\nTomas"},
	{part = "cornet", at = "belfry", home = 22, who = "Bruno", mass = 0.8, soft = "metal", hold = [Vector3(-0.019, 0.047, -0.006), Vector3(0, 0, 0)],
		text = "I left my cornet at the top of the church tower. I was going to play everyone out on the last night, and then I couldn't.\n\nIt's ninety-six steps. If there's a note left in it, play it once up there. I'll be listening.\n\nBruno",
		reply = "You carried it down ninety-six steps, so it's yours. The fire brigade lent me theirs. It has a dent and so have I.\n\nI'll play a bit at dusk, for whoever's still down there. That's you.\n\nBruno"},
	{part = "ironcat", at = "mill", home = 4, who = "Oskar", mass = 5.0, soft = "metal", hold = [Vector3(-0.051, 0.026, 0.010), Vector3(0, PI + 0.3, 0)],
		text = "The mill cat. He's iron and he held our door open for forty years.\n\nLowest door on the quay: first to flood, and last to come up again. Leave us till late. You will not get him in a bag. We tried, when we left.\n\nBring him if you can. If not, say hello.\n\nOskar",
		reply = "I rowed over to see him. He looked at me the way he always did.\n\nPut him by your door if you like. He'll be back on that shelf by morning. We never worked out how he did it either.\n\nOskar"},
]
const INKS := ["161d38", "45200f", "142a80", "101218", "1c1a22", "1a110a"]           # their hands are in tools/hand.py, which writes these out. Oskar's is a pencil
const SPILT := ["7a4a20", "8a3558", "ffffff", "8fa3ab", "9c7a44", "4a3218"]
const PITCH := 0.0095; const FIRST := 0.0645          # from line to line, and the first line, when they have to be typed
const NOTE := "You've got the boat, then.\n\nPull the rope, hand over hand, out to the red buoy. When the horn goes they open the dam, and you go down with the lake, high streets first.\n\nOne horn later on: start back. Two: lean on that stick and run. Miss the boat and you'll wake up here with an empty bag. If you're early, haul on the rope and they'll hurry the water.\n\nThe Herons only see what their lamp touches. They hear everything. They won't touch you in the boat, I never found out why.\n\nBag's on your left hip. Gun's on your right, for knees. Thumb the catch and it breaks open. Six from your belt, flick it shut.\n\nWhat you bring home goes on the long shelf. Bed's there when you're done, pull the quilt over.\n\nM."
const AGAIN := "Still at it, then.\n\nWhat a Heron takes off you it holds on to. Sit it down, that's three knees, and it lets go. Leave it be and it puts the thing back where you found it. They're tidy like that.\n\nThey don't come in after you, but they'll look in at the window. Get down under the sill.\n\nThere's a rope in the top of the church and it still rings. They all go and look. Be somewhere else. A bottle down a side street does for one.\n\nNothing rots down there, don't ask me how. I had an apple off the stall once. It was fine.\n\nM."          # once something has come home

const LOST := ["Found you at the waterline, sound asleep.\n\nYou talk. Mostly about soup.\n\nM.", "Waterline again. I turned the bag out to dry and hung it back up.\n\nIf the lake's too slow for you, haul on the rope. They hear it at the dam.\n\nM.", "You're heavier than you look.\n\nM.", "I've stopped asking.\n\nM."]          # after a night that ended badly, over the first note on the board

var lost := 0                         # how many of those
var bad := false                      # the last one was
var back: Array[String] = []          # what has come home, in order
var finds := {}                       # part -> Item
var board: Array[Letter] = []
var scrap: Letter = null
var windows := {}
var known: Array[String] = []         # whose answer has come
var due: Array[String] = []           # whose window is about to be lit
var hush := 0.0

class Letter extends Item:
	var text := ""
	var slot := Transform3D.IDENTITY
	func desk() -> Vector3: return Vector3(-0.20, 0.13, 0.13)
	func can_bag() -> bool: return true
	var lag := Vector2.ZERO                # paper comes after the hand, and flutters
	var flap := Vector2.ZERO
	func tick(h: Hand, d: float) -> void:
		var v := global_basis.inverse() * (h.vel - Main.it.rig.velocity - Main.it.rig.carried); var to := Vector2(0.8, 0.45) + Vector2(v.z, v.z * 0.7).clampf(-1.6, 1.6); var k := minf(d, 0.03)
		flap += ((to - lag) * 260.0 - flap * 13.0) * k; lag += flap * k; var p := transform.affine_inverse() * Vector3.ZERO; set_bend(Vector4(clampf(p.x, -0.075, 0.075), clampf(p.y, -0.105, 0.105), lag.x, lag.y))
	## Until you've had it in your hand, or stood and looked, it swings on its pin and won't lie flat.
	var unread := 0.0
	var looked := 0.0
	func stir(d: float, i: int) -> void:
		var cam := Main.it.rig.cam; var to := global_position - cam.global_position; looked = looked + d if to.length() < 0.8 and to.normalized().dot(-cam.global_basis.z) > 0.94 else 0.0
		if hand or where != "": unread = 0.0; return
		if looked > 1.2 or unread < 1.0: unread = maxf(unread - d * 0.8, 0.0)
		var t := Time.get_ticks_msec() * 0.001 + i * 2.1; var gust := pow(0.5 + 0.5 * sin(t * 0.9) * sin(t * 0.37 + 1.0), 2.0); var pin := Vector3(0.0, 0.092, 0.0)
		if unread > 0.99 and Engine.get_process_frames() % 90 == i * 7 and gust > 0.4: Sound.at("paper", global_position, -14, 1.1, 3)
		var b := Basis(Vector3.BACK, (0.10 * sin(t * 2.3) + 0.05 * sin(t * 3.9)) * (0.3 + gust) * unread) * Basis(Vector3.RIGHT, -(0.10 + 0.22 * gust) * unread); global_transform = slot * Transform3D(b, pin - b * pin); set_bend(Vector4(0.0, 0.092, 0.0, -(0.5 + 1.6 * gust + 0.3 * sin(t * 9.0) * gust) * unread))
	func set_bend(b: Vector4) -> void: mesh.set_instance_shader_parameter("bend", b)
	func dropped() -> void: super(); set_bend(Vector4.ZERO)
	func inside(k: float) -> void: super(k); glow(0.30 if k >= 1.0 else 0.08, Color(0.95, 0.86, 0.68))

class Find extends Item:
	var ring := -1.0
	var v0 := Vector3.ZERO
	var note := 0                      # on the cornet; 0 when it isn't at your lips
	func taken(h: Hand) -> void:
		super(h); glow(0.0)
		if part == "bell" and ring < 0.0: ring = 0.5; Sound.at("handbell", global_position, -19, 1, 6, self); Main.it.noise(global_position, 5.0)          # whether you want it to or not
	func tick(h: Hand, d: float) -> void:
		ring -= d; var v := h.vel - Main.it.rig.velocity - Main.it.rig.carried; var jerk := (v - v0).length() * 90.0; v0 = v0.lerp(v, 1.0 - exp(-20.0 * d))      # what your arm does, not your legs
		if part == "bell" and ring < 0.0 and jerk > 26.0 and v.length() > 0.5:
			ring = 0.28; Sound.at("handbell", global_position, clampf(-22.0 + v.length() * 7.0, -20, -4), 1, 9, self); Main.it.noise(global_position, clampf(v.length() * 9.0, 6, 28)); h.buzz(0.5, 0.04)
		if part == "cornet":
			var r := Main.it.rig; var far := (global_transform * Vector3(0, 0, 0.24)).distance_to(r.cam.global_transform * Vector3(0, -0.075, -0.03)) if r.vr else 0.0
			var press := h.trigger > 0.6 or h.use_a; var n := 1 + clampi(int((0.5 - global_basis.z.y) * 4.0), 0, 3)       # lift the bell of it for a higher note
			if ring < 0.0 and (press and far < 0.17 or r.vr and far < 0.12 and n != note):          # at your lips it sounds by itself
				ring = 0.55; note = n; Sound.at("cornet_%d" % n, global_position, -6, 1, 14); Main.it.noise(global_position, 70.0); h.buzz(0.6, 0.3)
				Main.it.played(global_position)
			if far > 0.16: note = 0
	func desk() -> Vector3: return Vector3(-0.2, 0.16, 0.05) if part == "cornet" and hand and (hand.trigger > 0.3 or ring > -0.3) else Vector3(-0.06, 0.03, -0.02)

var hands: Array[MeshInstance3D] = []          # the mantel clock's
func _init() -> void: name = "Letters"

func start(done: Array, unseen := []) -> void:
	for k in done: back.append(k)
	for k in unseen: due.append(k)                          # you left before you had looked up: they light this morning instead
	for i in ALL.size():
		var a: Dictionary = ALL[i]; window(a)
		var f := Find.new(); f.build(a.part, a.mass); f.title = {tin = "recipe tin", bell = "school bell", clock = "clock", cornet = "cornet", ironcat = "iron cat"}[a.part]; f.soft = a.soft; f.heavy = a.part == "ironcat"; f.reach = 0.16
		f.hold = Transform3D(Basis.from_euler(a.hold[1]), a.hold[0]); add_child(f); finds[a.part] = f; var m: Array = World.it.marks.finds[a.at]; f.home = rest(f, Vector3(m[0], m[1], m[2]), deg_to_rad(m[3]) + 0.3)
		if a.part == "clock": for k in 2: hands.append(World.thing(["clock_hour", "clock_minute"][k], f.mesh, Vector3(0, 0.0230, 0.0504 + 0.0012 * k)))
		if back.has(a.part): shelve(f)
		else: put_back(f)

func rest(f: Item, p: Vector3, yaw: float) -> Transform3D:
	var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 0.35, p + Vector3.DOWN * 1.5, 1); var h := get_world_3d().direct_space_state.intersect_ray(q)
	var b := Basis(Vector3.UP, yaw) if f.part != "cornet" else Basis(Vector3.UP, yaw + 1.2) * Basis(Quaternion(Vector3(-0.98, -0.17, 0.13).normalized(), Vector3.DOWN)); var low := INF; for v in f.pts: low = minf(low, (b * v).y)          # a cornet is laid on its side
	return Transform3D(b, Vector3(p.x, (h.position.y if h else p.y) - low + 0.002, p.z))

func put_back(f: Item) -> void:                       # where they left it
	if f is Letter: hang(f); return
	if f is Odd: f.lie(); return
	if f.hand: f.hand.item = null
	Main.it.rig.forget(f); f.dropped(); f.reparent(self); f.scale = Vector3.ONE; f.global_transform = f.home; f.freeze = true; f.visible = true; f.glow(0.0)

func slot(i: int) -> Vector3: var s: Array = World.it.marks.shelf[i]; return Vector3(s[0], s[1], s[2])

func shelve(f: Item) -> void:
	var i := 0
	for k in ALL.size(): if ALL[k].part == f.part: i = k
	if f.hand: f.hand.item = null
	Main.it.rig.forget(f); f.hand = null; f.reparent(self); f.scale = Vector3.ONE; f.global_transform = rest(f, slot(i), 0.25 * (i - 2) * 0.4); f.freeze = true; f.where = "shelf"; f.visible = true; f.inside(0.4); f.glow(0.0)
	if not back.has(f.part): back.append(f.part); lit(f.part)
	elif not due.has(f.part): windows[f.part].visible = true

func lit(part: String) -> void: due.append(part); hush = 0.0; var p: Vector3 = finds[part].global_position; var v: Array = {tin = ["tin", 0.9], bell = ["handbell", 1.0], clock = ["handbell", 1.7], cornet = ["cornet_1", 1.0], ironcat = ["thud", 1.2]}[part]; Sound.at("wood", p, -4); Sound.after(0.35, v[0], p, -13, v[1]); for i in 6: Fx.mote(p, Vector3(randf_range(-0.3, 0.3), randf_range(0.02, 0.16), randf_range(0.05, 0.3)), 0.025, Color(0.80, 0.72, 0.60, 0.22) * Fx.it.light_here(), randf_range(0.9, 1.8), 0.05, 4.0)          # the dust gets up, and each says a word as it's set down

## A window waits to be seen: it lights when you turn to the lake, or after ten seconds if you don't. Several share one tune.
var sat := 0.0          # how long you've stayed at home this morning
func _process(d: float) -> void:
	for i in board.size(): if board[i].unread > 0.0: board[i].stir(d, i)
	if scrap and scrap.unread > 0.0: scrap.stir(d, 6)
	if Main.it.clock < 0.0: sat += d
	var hour := 17.8 + (sat + maxf(Main.it.clock, 0.0)) / 3600.0 if hands and finds.clock.has_meta("goes") else 10.17          # stopped at ten past ten till it's home and wound; then it keeps time
	for k in hands.size(): hands[k].rotation.z = -hour * TAU / [12.0, 1.0][k]
	if due.is_empty() or Main.it.rig.busy: return
	hush += d; var cam := Main.it.rig.cam; var n: Node3D = windows[due[-1]]
	var last := back.size() == ALL.size(); if last and (World.it.evening < 0.9 or World.it.water < -1.0): return          # the last of all is for the dark, with the lake there to carry it, and never behind your back
	if hush < 1.2 or (last or hush < 10.0) and (n.global_position - cam.global_position).normalized().dot(-cam.global_basis.z) < 0.7: return
	Sound.at("window_%d" % back.size(), n.global_position, 5, 1, 120)          # three hundred metres off
	for k in due.size():
		n = windows[due[k]]; n.visible = true
		for m in n.get_children(): m.scale = Vector3.ONE * 0.01; var t := create_tween(); t.tween_interval(k * 0.9 + 0.01); t.tween_property(m, "scale", Vector3.ONE, 1.8).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	due.clear(); Main.it.save()
	if last: Main.it.ending()

## What ought to be on the board this morning: M.'s note, the letters so far, and an answer from whoever has had theirs. The newest, if any has come.
func post(night := false) -> Letter:
	var new: Letter = null; var had := board.size(); known = back.filter(func(k: String) -> bool: return not (night and due.has(k)))
	var last := 0
	for k in ALL.size(): if known.has(ALL[k].part): last = k + 1
	for i in mini(maxi(4 + back.size(), last + 1), ALL.size() + 1):          # whoever has had theirs answers, in whatever order they were found
		var text: String = (NOTE if back.is_empty() else AGAIN) if i == 0 else ALL[i - 1].reply if known.has(ALL[i - 1].part) else ALL[i - 1].text
		if i < board.size():
			hang(board[i]); if board[i].text == text: continue
			board[i].queue_free()
		pin(text, i); if had: board[i].unread = 1.0; new = board[i] if new == null or i > 0 and known.has(ALL[i - 1].part) else new          # an answer before a new request
	if scrap: Main.it.rig.forget(scrap); scrap.queue_free(); scrap = null
	if bad and lost <= LOST.size(): pin(LOST[lost - 1], -1); new = scrap
	bad = false
	if known.has("clock") and not finds.clock.has_meta("goes"): finds.clock.set_meta("goes", true); Sound.loop("tick", finds.clock, -4.0, 2.0)
	return new

## The far shore, once it has its things back: a bell when it sees you go out, a tune when the light goes.
func far() -> void:
	var m := Main.it; var say := ""
	if known.has("bell") and m.clock < 0.0 and m.boat.s > 0.25 and m.boat.aboard: say = "bell"
	if known.has("cornet") and m.clock > 330.0 and m.clock < 720.0: say = "cornet"
	if say == "" or m.blown.has("far_" + say): return
	m.blown["far_" + say] = true; var p: Vector3 = windows[say].global_position
	for k: String in (["handbell", "handbell", "handbell"] if say == "bell" else ["cornet_1", "cornet_2", "cornet_3", "cornet_2", "cornet_4"]): Sound.at(k, p, -5 if say == "bell" else -10, 1, 120); await get_tree().create_timer(0.62, false).timeout

func pin(text: String, n: int) -> void:
	var i := maxi(n, 0)
	var l := Letter.new(); l.build("letter%d" % i, 0.05); l.text = text; l.title = "letter"; l.soft = "paper"; l.reach = 0.12; l.hold = Transform3D(Basis.from_euler(Vector3(-0.35, 0.25, 0.0)), Vector3(-0.050, 0.122, -0.018)); add_child(l)
	l.mesh.visibility_range_end = 25.0; var path := "res://build/ink.%s.res" % text.md5_text().left(8)          # named after the words: change them and it is typed until tools/hand.py has been run again
	if ResourceLoader.exists(path):
		var p: ShaderMaterial = World.it.held.duplicate(); p.shader = load("res://shaders/paper.gdshader"); p.set_shader_parameter("ink", load(path)); p.set_shader_parameter("ink_colour", Color(INKS[i])); p.set_shader_parameter("spilt", Color(SPILT[i])); p.set_shader_parameter("lead", 1.0 if i == 5 else 0.0); l.mesh.material_override = p
	else: type(l, text, i)
	var m: Array = World.it.marks.rooms.letters; var b := Basis(Vector3.UP, deg_to_rad(m[3])); var row := i / 3; var col := i % 3
	l.slot = Transform3D(b * Basis(Vector3.BACK, [0.04, -0.06, 0.05, -0.03, 0.07, -0.05][i]), Vector3(m[0], m[1], m[2]) + b * Vector3((col - 1) * 0.40, 0.208 - row * 0.40, [-0.0105, -0.0075, -0.0105, -0.0075, -0.0105, -0.0105][i])); 
	if n < 0: l.slot = Transform3D(b * Basis(Vector3.BACK, -0.13), l.slot.origin + b * Vector3(-0.085, -0.115, 0.009)); l.unread = 1.0; scrap = l
	hang(l)          # flat to the cork, as near as its folds let it
	if n < 0: return
	if i < board.size(): board[i] = l
	else: board.append(l)

## With nobody to write it out, a letter is typed.
func type(l: Letter, text: String, i: int) -> void:
	var t := Label3D.new(); var f := SystemFont.new(); f.font_names = PackedStringArray(["Ink Free", "Segoe Print", "Bradley Hand", "Noteworthy", "Liberation Serif", "serif"]); t.font = f; t.font_size = 64
	var left := -0.054 if i == 2 else -0.066; var right := 0.066; var room: int = [18, 17, 17, 16, 13, 16][i]
	var parts := text.split("\n\n"); var line := ""
	for k in parts.size(): line += ("" if k == 0 else "\n") + ("\u00a0".repeat(16) if k == parts.size() - 1 else "" if k == 0 else "\u00a0".repeat(5)) + parts[k]
	var px := 0.0100 / 64
	while px > 0.0055 / 64:                               # as large as the page allows
		if f.get_multiline_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, (right - left) / px, 64).y <= f.get_height(64) * (room + 0.5): break
		px *= 0.97
	t.visibility_range_end = 9.0
	t.text = line; t.pixel_size = px; t.width = (right - left) / px; t.line_spacing = PITCH / px - f.get_height(64); t.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; t.autowrap_trim_flags = 0; t.modulate = Color(INKS[i]); t.outline_size = 0
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT; t.vertical_alignment = VERTICAL_ALIGNMENT_TOP; t.position = Vector3(left, FIRST + f.get_ascent(64) * px, 0.013); t.shaded = false; t.double_sided = false; t.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC; l.add_child(t)

func hang(l: Letter) -> void:
	if l.hand: l.hand.item = null
	Main.it.rig.forget(l); l.hand = null; l.reparent(self) if l.get_parent() != self else null; l.global_transform = l.slot; l.freeze = true; l.where = ""; l.visible = true; l.inside(0.3); l.set_bend(Vector4.ZERO)          # not as it curled in the hand: it would go into the cork

## Their windows: a warm square or two on the far shore, its glow, and the lake's copy of it.
func window(a: Dictionary) -> void:
	var homes: Array = World.it.marks.homes; var v := func(i: int) -> Vector3: return Vector3(homes[i][0], homes[i][1], homes[i][2])
	var here: Vector3 = v.call(a.home); var next: Vector3 = v.call(int(a.home) ^ 1); var n := Node3D.new(); add_child(n); n.position = here; n.visible = false; windows[a.part] = n
	var out := (next - here).cross(Vector3.UP).normalized(); if out.z > 0.0: out = -out          # along the front of the house, and out of it, towards the lake
	n.basis = Basis(Vector3.UP.cross(out), Vector3.UP, out); var over := n.to_local(next).x
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var k := int(a.home) / 2; var warm := Color(1.0, 0.62 + 0.05 * (k % 4), 0.24 + 0.05 * (k % 3))          # nobody's lamp is quite like next door's
	var lit_: Array[Rect2] = [Rect2(-0.54, -0.66, 1.08, 1.33), Rect2(over - 0.54, -0.66, 1.08, 1.33), Rect2(over * 0.5 - 0.56, -2.14, 1.12, 2.46)]          # one window, or both, or the door as well, standing open
	for r in lit_.slice(0, 1 + k % 3):
		for q in [Vector2(0, 0), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0), Vector2(0, 1), Vector2(1, 1)]: st.set_color(warm); st.set_normal(Vector3.BACK); st.set_uv(Vector2.ONE); st.set_uv2(Vector2(8, 0)); st.add_vertex(Vector3(r.position.x + r.size.x * q.x, r.position.y + r.size.y * q.y, 0.10))
	var mesh := st.commit(); var m := MeshInstance3D.new(); m.mesh = mesh; m.material_override = World.it.paint; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.add_child(m); World.it.reflect(mesh, n).set_instance_shader_parameter("front", 1.4)
	var glow := Life.halo(Color(1.0, 0.60, 0.22), 24.0, 0.8); glow.position.z = 1.6; glow.material_override.use_z_clip_scale = true; glow.material_override.z_clip_scale = 1.0 - 0.04 / 162.0; glow.material_override.render_priority = 2; n.add_child(glow)          # it hangs in the air this side of the grass: nothing cuts it off flat, not even the lake. As if a third as far as it is; a scale of depth, not of distance: at 0.22 it shone through every wall in town
