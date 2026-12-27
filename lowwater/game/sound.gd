class_name Sound extends Node
## Plays build/snd by name; a name with numbered takes picks one at random.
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
	for i in 28:
		var p := AudioStreamPlayer3D.new(); p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE; add_child(p); pool.append(p)

static var low := AudioEffectLowPassFilter.new()
static func muffle(k: float) -> void:                       # ears under the lake
	if AudioServer.get_bus_effect_count(0) == 0: AudioServer.add_bus_effect(0, low)
	AudioServer.set_bus_effect_enabled(0, 0, k > 0.01); low.cutoff_hz = lerpf(7000.0, 420.0, sqrt(k))

static func at(k: String, pos: Vector3, db := 0.0, pitch := 1.0, reach := 6.0) -> void:
	if it == null or not it.takes.has(k): return
	var best: AudioStreamPlayer3D = null
	for p in it.pool:
		if not p.playing: best = p; break
	if best == null: best = it.pool[randi() % it.pool.size()]
	var t: Array = it.takes[k]; var i := randi() % t.size()
	if t.size() > 1 and it.last.get(k, -1) == i: i = (i + 1) % t.size()
	it.last[k] = i
	best.stream = t[i]; best.global_position = pos; best.volume_db = db; best.pitch_scale = pitch * randf_range(0.96, 1.04); best.unit_size = reach; best.max_distance = reach * 40.0; best.play()

## A loop that stays; returns the player so its volume can be moved.
static func loop(k: String, parent: Node, db := -80.0, reach := 0.0) -> Node:
	if it == null or not it.takes.has(k): return null
	var p: Node = AudioStreamPlayer3D.new() if reach > 0.0 else AudioStreamPlayer.new()
	p.stream = it.takes[k][0]; p.volume_db = db
	if reach > 0.0: p.unit_size = reach; p.max_distance = reach * 30.0
	parent.add_child(p); p.play(); return p
