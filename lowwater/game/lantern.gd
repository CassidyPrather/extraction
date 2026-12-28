class_name Lantern extends Item
## It hangs from its bail: the hand moves, and it follows when it's ready.
var lamp := OmniLight3D.new()
var lean := Vector3.ZERO         # how far the foot of it swings out, and how fast
var rate := Vector3.ZERO
var v0 := Vector3.ZERO
var hush := 0.0
var step := 1.0
var out := false                 # under water

static func create() -> Lantern:
	var l := Lantern.new(); l.build("lantern", 0.7); l.title = "lantern"; l.soft = "lantern"; l.reach = 0.2; World.thing("flame", l); World.thing("lantern_glass", l); l.hold = Transform3D(Basis.IDENTITY, Vector3(-0.005, 0.0, -0.02))
	l.lamp.omni_range = 9.0; l.lamp.light_color = Color(1.0, 0.70, 0.38); l.lamp.light_energy = 1.55; l.lamp.omni_attenuation = 0.85; l.lamp.position.y = -0.28; l.add_child(l.lamp); shade(l.lamp); for q in l.find_children("*", "MeshInstance3D", true, false): q.layers = World.LANTERN
	return l

## What stands in its light throws a shadow.
static func shade(o: OmniLight3D) -> void: o.shadow_enabled = true; o.shadow_caster_mask = 0xFFFFF & ~(World.PLAIN | World.LANTERN); o.shadow_bias = 0.04; o.shadow_normal_bias = 1.0; o.shadow_blur = 1.0

func _process(_d: float) -> void:
	var under := global_position.y - 0.30 < World.it.water and visible
	if under == out: return
	out = under; lamp.visible = not out; World.it.globe.set_shader_parameter("lit", 0.0 if out else 1.0); for q in get_children(): if q.name == "flame": q.visible = not out
	Sound.at("dip" if out else "lantern", global_position, -4)

func nudge(k: float) -> void:
	if where == "hand": step = -step; rate += Main.it.rig.velocity.cross(Vector3.UP).normalized() * step * k          # a footstep; on the belt it hangs against you

func tick(h: Hand, d: float) -> void:
	d = minf(d, 0.03); if d <= 0.0: return
	var push := ((h.vel - v0) / d).limit_length(30.0); v0 = h.vel; push.y = 0.0; var fast := rate.length()
	rate += (lean * -39.0 - rate * 1.8 - push * 3.0) * d; lean = (lean + rate * d).limit_length(0.9)
	var up := Vector3(-lean.x, 1.0, -lean.z).normalized(); var f := -h.global_basis.z; f.y = 0.0
	global_basis = Basis(Quaternion(Vector3.UP, up)) * Basis(Vector3.UP, atan2(-f.x, -f.z))
	hush -= d; if fast < 1.5 and rate.length() >= 1.5 and hush < 0.0: hush = 0.7; Sound.at("creak", global_position, -16, 1.9, 2)
