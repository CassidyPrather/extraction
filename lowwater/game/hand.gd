class_name Hand extends Node3D
## A gloved hand. Fingers close until they touch whatever is held.
## Local frame: fingers along -z, thumb up; the right palm faces -x.
const FINGERS := [[0.033, 0.00, 1.00], [0.011, -0.004, 1.10], [-0.011, -0.002, 1.02], [-0.031, 0.004, 0.82]]   # y, z, length
const LEN := [0.040, 0.025, 0.019]
const HOLD := Vector3(-0.030, 0.0, -0.028)

var side := 1.0
var rig: Rig
var vis := Node3D.new()              # mirrored for the left hand
var holder := Node3D.new()
var joints := []                     # [[a, b, c] ...] thumb last
var curl := PackedFloat32Array([0, 0, 0, 0, 0])
var want := PackedFloat32Array([0, 0, 0, 0, 0])
var stops := PackedFloat32Array([1, 1, 1, 1, 1])
var item: Item = null
var rope := false                    # pulling the ferry rope
var grip := 0.0
var trigger := 0.0
var gripped := false
var near: Item = null
var hist: Array = []
var last := Transform3D.IDENTITY
var vel := Vector3.ZERO
var spin := Vector3.ZERO
var buzz_until := 0.0
var use_a := false                   # the lower button, this frame
var use_b := false

func _init(s := 1.0) -> void:
	side = s; name = "Right" if s > 0 else "Left"
	add_child(vis); vis.scale.x = s
	World.thing("palm", vis)
	for f in 5:
		var a: Array = []; var up: Node3D = vis
		var thumb := f == 4
		for j in (2 if thumb else 3):
			var n := Node3D.new(); up.add_child(n)
			var m := World.thing(["thumb_a", "thumb_b"][j] if thumb else ["finger_a", "finger_b", "finger_c"][j], n)
			if not thumb: m.scale = Vector3(1, 1, FINGERS[f][2]) if f != 3 else Vector3(0.88, 0.88, FINGERS[f][2])
			if j == 0: n.position = Vector3(-0.012, 0.034, 0.012) if thumb else Vector3(0.0, FINGERS[f][0], -0.044 + FINGERS[f][1])
			else: n.position = Vector3(0, 0, -0.036) if thumb else Vector3(0, 0, -LEN[j - 1] * FINGERS[f][2])
			a.append(n); up = n
		joints.append(a)
	add_child(holder); holder.position = Vector3(HOLD.x * s, HOLD.y, HOLD.z)
	for m in find_children("*", "MeshInstance3D", true, false): m.set_instance_shader_parameter("inside", 1.0); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func pose(f: int, c: float) -> void:
	var a: Array = joints[f]
	if f == 4:
		a[0].basis = Basis.from_euler(Vector3(0.55 - 0.75 * c, 0.42 + 0.75 * c, 0.0)); a[1].basis = Basis.from_euler(Vector3(-0.05 - 0.2 * c, 0.15 + 0.75 * c, 0))
	else:
		a[0].basis = Basis(Vector3.UP, 0.08 + c * 1.50) * Basis(Vector3.RIGHT, (1.5 - f) * 0.05 * (1.0 - c)); a[1].basis = Basis(Vector3.UP, 0.12 + c * 1.75); a[2].basis = Basis(Vector3.UP, 0.08 + c * 1.15)

func tip(f: int) -> Vector3:
	var a: Array = joints[f]; var n: Node3D = a[-1]
	return n.global_transform * Vector3(-0.007, 0, -0.022 if f == 4 else -0.019 * FINGERS[f][2])

## Close each finger in small steps and stop where its pads meet the item.
func fit(i: Item) -> void:
	for f in 5:
		stops[f] = 1.0
		if i.tri == null: continue
		var before: Array = []; var inv := i.mesh.global_transform.affine_inverse()
		for s in 22:
			var c := s / 21.0; pose(f, c)
			var now := [inv * tip(f), inv * ((joints[f][-1] as Node3D).global_transform * Vector3(-0.0085, 0, 0))]
			if s > 0:
				var hit := false
				for k in 2:
					if i.tri.intersect_segment(before[k], now[k]): hit = true
				if hit: stops[f] = maxf(c - 0.045, 0.0); break
			before = now
		pose(f, curl[f])

func take(i: Item) -> void:
	if item: drop()
	if i.hand: i.hand.item = null
	if i.where in ["bag", "holster", "shelf"]: rig.forget(i)
	item = i; i.taken(self)
	if i.get_parent(): i.reparent(holder, true)
	else: holder.add_child(i)
	var h := i.hold; if side < 0: h = Transform3D(Basis.FLIP_X, Vector3.ZERO) * h * Transform3D(Basis.FLIP_X, Vector3.ZERO)
	i.transform = h; i.force_update_transform(); fit(i)
	Sound.at("catch" if i.mass < 1.0 else "metal", global_position, -12); buzz(0.35, 0.04)

func drop(throw := true) -> Item:
	var i := item; item = null
	if i == null: return null
	i.reparent(rig.get_parent(), true); i.dropped()
	if throw: i.linear_velocity = vel + rig.carried; i.angular_velocity = spin * 0.6
	return i

func buzz(amp: float, sec: float) -> void:
	if rig and rig.vr: rig.ctrl[0 if side > 0 else 1].trigger_haptic_pulse("haptic", 0.0, amp, sec, 0.0)

func tick(d: float) -> void:
	var g := global_transform
	if d > 0.0 and last != Transform3D.IDENTITY:
		hist.append([(g.origin - last.origin) / d, (g.basis * last.basis.inverse()).orthonormalized().get_euler() / d])
		if hist.size() > 6: hist.pop_front()
		vel = Vector3.ZERO; spin = Vector3.ZERO
		for h in hist: vel += h[0] / hist.size(); spin += h[1] / hist.size()
	last = g
	var closing := gripped or item != null or rope
	for f in 5:
		var w := (stops[f] if item else (0.86 if rope else 1.0)) if closing else 0.10 + 0.04 * f
		if f == 0 and not item: w = maxf(w * (1.0 if closing else 1.0), trigger) if not (closing and trigger < 0.1 and rig.vr and not rope) else 0.12
		if f == 0 and item is Revolver: w = lerpf(0.26, 0.42, trigger)
		if not closing and near: w = lerpf(w, 0.38, 0.6)
		want[f] = w
		curl[f] = move_toward(curl[f], want[f], d * 9.0); pose(f, curl[f])
	if item: item.tick(self, d)
