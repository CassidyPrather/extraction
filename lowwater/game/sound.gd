class_name Sound extends Node
## Plays build/snd by name; a name with numbered takes picks one at random.
## The dB is what you hear anywhere within reach (metres); beyond it each doubling takes off 6.
const TUNED := ["cornet", "window", "churchbell", "handbell", "horn", "descent"]          # these are in tune with one another; the rest never sound the same twice
static var it: Sound
var takes := {}
var pool: Array[AudioStreamPlayer3D] = []
var last := {}

func _init() -> void: it = self; name = "Sound"
func _ready() -> void:
	for f in ResourceLoader.list_directory("res://build/snd"):
		if not f.ends_with(".res"): continue
		var b := f.get_basename(); var k := b.rstrip("0123456789").trim_suffix("_") if not (b.begins_with("cornet") or b.begins_with("window")) else b
		if not takes.has(k): takes[k] = []
		takes[k].append(load("res://build/snd/" + f))
	if AudioServer.get_bus_effect_count(0) == 0: AudioServer.add_bus_effect(0, low); AudioServer.set_bus_effect_enabled(0, 0, false); var top := AudioEffectHardLimiter.new(); top.ceiling_db = -1.0; AudioServer.add_bus_effect(0, top)
	for i in 28: var p := Near.new(); add_child(p); pool.append(p)

static var low := AudioEffectLowPassFilter.new()
static func muffle(k: float) -> void:                       # ears under the lake
	AudioServer.set_bus_effect_enabled(0, 0, k > 0.01); low.cutoff_hz = lerpf(7000.0, 420.0, sqrt(k))

## From far off it comes late, and with the edge taken off it. With `on` it goes where that goes.
static func at(k: String, pos: Vector3, db := 0.0, pitch := 1.0, reach := 6.0, on: Node3D = null, now := false) -> void:
	if it == null or not it.has(k): return
	var far := pos.distance_to(Main.it.rig.head()) if Main.it and Main.it.rig else 0.0
	if far > 15.0 and not now: it.get_tree().create_timer(far / 343.0, false).timeout.connect(func() -> void: Sound.at(k, pos, db, pitch, reach, on if is_instance_valid(on) else null, true)); return
	if k.begins_with("cornet"): for p: Near in it.pool: if p.playing and p.what.begins_with("cornet") and p.global_position.distance_to(pos) < 3.0: p.fade(0.06)          # one horn, one note
	var best: AudioStreamPlayer3D = null; var left := INF
	for p in it.pool:
		if not p.playing: best = p; break
		var l := p.stream.get_length() - p.get_playback_position()          # all busy: cut off whoever is nearly done
		if l < left: left = l; best = p
	var t: Array = it.takes[k]; var i := randi() % t.size()
	if t.size() > 1 and it.last.get(k, -1) == i: i = (i + 1) % t.size()
	it.last[k] = i
	best.fresh(k, on); best.attenuation_filter_cutoff_hz = clampf(6e5 / maxf(far, 1.0), 1200.0, 20500.0) if far > 60.0 else 20500.0; best.stream = t[i]; best.global_position = pos; best.volume_db = db; best.max_db = db; best.pitch_scale = pitch * (1.0 if k.get_slice("_", 0) in TUNED else randf_range(0.96, 1.04)); best.unit_size = reach; best.max_distance = reach * 40.0; best.play()
	if k == "shot": after(maxf(pos.distance_to(Vector3(268, 6, 58)) * 2.0 / 343.0 - 30.0 / 343.0, 0.05), "far_shot", pos + (Vector3(268, 6, 58) - pos).limit_length(30.0), db - 12.0, 1.0, 30.0)          # the dam answers

## The same, in a moment.
static func after(s: float, k: String, pos: Vector3, db := 0.0, pitch := 1.0, reach := 6.0) -> void:
	if it: it.get_tree().create_timer(s, false).timeout.connect(func() -> void: Sound.at(k, pos, db, pitch, reach))

## Whatever is playing under that name dies away.
static func hush(k: String, s := 1.0) -> void:
	if it: for p: Near in it.pool: if p.playing and p.what == k: p.fade(s)

func has(k: String) -> bool:
	if not takes.has(k) and takes.size(): push_warning("no sound called " + k)
	return takes.has(k)

## A loop that stays; returns the player so its volume can be moved.
static func loop(k: String, parent: Node, db := -80.0, reach := 0.0) -> Node:
	if it == null or not it.has(k): return null
	var p: Node = Near.new() if reach > 0.0 else AudioStreamPlayer.new()
	p.stream = it.takes[k].pick_random(); p.volume_db = db
	if reach > 0.0: p.unit_size = reach; p.max_distance = reach * 30.0; p.stays = true
	parent.add_child(p); p.play(randf() * p.stream.get_length() if p.stream.get_length() > 4.0 else 0.0); return p

## Left alone Godot makes anything within reach louder still, up to +3 dB whatever was asked, and takes the treble off whatever is quiet.
class Near extends AudioStreamPlayer3D:
	var what := ""; var stays := false; var on: Node3D; var going: Tween
	func _init() -> void: attenuation_model = ATTENUATION_INVERSE_DISTANCE; attenuation_filter_cutoff_hz = 20500.0
	func _ready() -> void: set_process(stays)
	func _process(_d: float) -> void:
		if stays: max_db = volume_db
		elif playing and is_instance_valid(on): global_position = on.global_position
		else: on = null; set_process(false)
	func fresh(k: String, o: Node3D) -> void:
		what = k; on = o; set_process(o != null)
		if going: going.kill(); going = null
	func fade(s: float) -> void: going = create_tween(); going.tween_property(self, "volume_db", -60.0, s); going.tween_callback(stop)
