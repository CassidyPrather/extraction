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
var skel: Skeleton3D
var joints := []                     # [[a, b, c] ...] thumb last
var curl := PackedFloat32Array([0, 0, 0, 0, 0])
var want := PackedFloat32Array([0, 0, 0, 0, 0])
var dip := 0.0                       # the first finger reaches down to a trigger
var stops := PackedFloat32Array([1, 1, 1, 1, 1])
var item: Item = null
var rope := false                    # pulling the ferry rope
var grip := 0.0
var trigger := 0.0
var gripped := false; var had := false
var near: Item = null
var hist: Array = []
var raw := [Vector3.ZERO, Vector3.ZERO]          # how fast it went in the last frame, and turned
var last := Transform3D.IDENTITY
var vel := Vector3.ZERO
var spin := Vector3.ZERO
var buzz_until := 0.0
var use_a := false                   # the lower button, this frame
var use_b := false
var force := 0.0                     # how hard it squeezes, for controllers that can tell
var hard := false
var squeezed := false                # took hold by squeezing, not by closing
var tug := ""                        # what else it has hold of: "quilt", "bell"
var pulled := 0.0                    # how high it was when it took hold
var rung := false                    # and has tolled the bell since it last went up
var snap := Vector3.INF              # a rope it is drawn round, whatever the last few centimetres say
var felt: Item = null
var was_at := Vector3.INF
var tapped := 0.0
var keep := false
var wet := false
var stir := 0.0

func _init(s := 1.0) -> void:
	side = s; name = "Right" if s > 0 else "Left"
	add_child(vis); vis.scale.x = s
	for f in 5:
		var a: Array = []; var up: Node3D = vis; var thumb := f == 4
		for j in (2 if thumb else 3):
			var n := Node3D.new(); up.add_child(n)
			if j == 0: n.position = Vector3(-0.012, 0.034, 0.012) if thumb else Vector3(0.0, FINGERS[f][0], -0.044 + FINGERS[f][1])
			else: n.position = Vector3(0, 0, -0.036) if thumb else Vector3(0, 0, -LEN[j - 1] * FINGERS[f][2])
			a.append(n); up = n
		joints.append(a)
	# one skin over the joints, with a half-bone at each so the leather bends instead of folding flat
	skel = Skeleton3D.new(); vis.add_child(skel); var skin := Skin.new(); var binds: Array = World.it.things.glove
	for i in binds.size():
		var b: Array = binds[i]; skel.add_bone("b%d" % i)
		skin.add_bind(i, Transform3D(Vector3(b[0], b[1], b[2]), Vector3(b[3], b[4], b[5]), Vector3(b[6], b[7], b[8]), Vector3(b[9], b[10], b[11])))
	var g := World.thing("glove", skel); g.skin = skin; g.skeleton = NodePath(".."); g.custom_aabb = AABB(Vector3(-0.13, -0.12, -0.16), Vector3(0.24, 0.26, 0.40))
	add_child(holder); holder.position = Vector3(HOLD.x * s, HOLD.y, HOLD.z)
	for m in find_children("*", "MeshInstance3D", true, false): m.set_instance_shader_parameter("inside", 1.0); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func full() -> bool: return item != null or rope or tug != ""

func pose(f: int, c: float) -> void:
	var a: Array = joints[f]
	if f == 4:
		a[0].basis = Basis.from_euler(Vector3(0.55 - 1.20 * c, 0.42 + 0.62 * c, 0.0)); a[1].basis = Basis.from_euler(Vector3(-0.05 - 0.35 * c, 0.15 + 0.62 * c, 0))
	elif f == 0 and dip > 0.0:                                         # inside the guard, the pad on the trigger
		a[0].basis = Basis(Vector3.UP, 0.05 + c * 0.3) * Basis(Vector3.RIGHT, -dip); a[1].basis = Basis(Vector3.UP, 0.85 + c * 1.3); a[2].basis = Basis(Vector3.UP, 0.45 + c * 1.1)
	else:
		a[0].basis = Basis(Vector3.UP, 0.08 + c * 1.50) * Basis(Vector3.RIGHT, (1.5 - f) * 0.05 * (1.0 - c)); a[1].basis = Basis(Vector3.UP, 0.12 + c * 1.75); a[2].basis = Basis(Vector3.UP, 0.08 + c * 1.15)

## Lay the skin over the joints. Half-bones sit on a joint, turned half way.
func bend() -> void:
	var i := 1
	for a: Array in joints:
		var up := Transform3D.IDENTITY
		for n: Node3D in a:
			var t := up * n.transform; var h := Transform3D(Basis(up.basis.get_rotation_quaternion().slerp(t.basis.get_rotation_quaternion(), 0.5)), t.origin)
			for q: Transform3D in [h, t]:
				skel.set_bone_pose_position(i, q.origin); skel.set_bone_pose_rotation(i, q.basis.get_rotation_quaternion()); i += 1
			up = t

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
			var c := s / 21.0 if f < 4 else s / 13.0 - 0.6; pose(f, c)          # a thumb can stand further out than it lies
			var now := [inv * tip(f), inv * ((joints[f][-1] as Node3D).global_transform * Vector3(-0.0085, 0, 0))]
			if s > 0:
				var hit := false
				for k in 2:
					if i.tri.intersect_segment(before[k] * 100.0, now[k] * 100.0): hit = true
				if hit: stops[f] = maxf(c - 0.07, 0.0 if f < 4 else -0.6); break
			before = now
		pose(f, curl[f])

func take(i: Item) -> void:
	if item: drop()
	if i.hand: i.hand.item = null
	if i.where in ["bag", "holster", "shelf"]: rig.forget(i)
	item = i; tug = ""; i.taken(self)
	if i.get_parent(): i.reparent(holder, true)
	else: holder.add_child(i)
	var h := i.hold; if side < 0: h = Transform3D(Basis.FLIP_X, Vector3.ZERO) * h * Transform3D(Basis.FLIP_X, Vector3.ZERO)
	i.transform = h; i.force_update_transform(); dip = 0.52 if i is Revolver else 0.0; fit(i)
	var k := i.soft if i.soft in ["paper", "lantern"] else "catch" if i.mass < 1.0 else "metal"; Sound.at(k, global_position, {paper = -4, lantern = -7, catch = -2, metal = -10}[k]); buzz(0.35, 0.04)

func drop(throw := true) -> Item:
	var i := item; item = null; dip = 0.0
	if i == null: return null
	i.reparent(rig.get_parent(), true); i.dropped()
	i.clear(rig.head()); i.linear_velocity = vel if throw else rig.carried; if throw: i.angular_velocity = spin * 0.6
	return i

func buzz(amp: float, sec: float) -> void:
	if rig and rig.vr: rig.ctrl[0 if side > 0 else 1].trigger_haptic_pulse("haptic", 0.0, amp, sec, 0.0)

func tick(d: float) -> void:
	var g := global_transform
	if d > 0.0 and last != Transform3D.IDENTITY:
		var v := (g.origin - last.origin) / d; var w := (g.basis * last.basis.inverse()).orthonormalized().get_euler() / d
		if rig and rig.vr and (v.distance_to(raw[0]) > 300.0 * maxf(d, 0.006) or w.distance_to(raw[1]) > 30.0): hist.clear()          # no arm does that: it was lost sight of, and found again
		else: hist.append([v, w])
		raw = [v, w]
		while hist.size() > maxi(2, roundi(0.067 / d)): hist.pop_front()
		vel = Vector3.ZERO; spin = Vector3.ZERO
		for h in hist: vel += h[0] / hist.size(); spin += h[1] / hist.size()
	last = g
	var off := (global_transform.affine_inverse() * snap - holder.position).limit_length(0.4) if snap.is_finite() else Vector3.ZERO; vis.position = vis.position.lerp(off, 1.0 - exp(-30.0 * d))
	if item == null: dip = 0.0
	var closing := gripped or item != null or rope
	for f in 5:
		var w := (stops[f] if item else (0.86 if rope else 1.0)) if closing else 0.10 + 0.04 * f
		if rig and rig.vr and not full(): w = lerpf(0.10 + 0.04 * f, 1.0, maxf(grip, force))      # as far as your own are
		if f == 0 and not item: w = maxf(w * (1.0 if closing else 1.0), trigger) if not (closing and trigger < 0.1 and rig.vr and not rope) else 0.12
		if f == 0 and item is Revolver: w = lerpf(0.26, 0.42, trigger)
		if not closing and near: w = lerpf(w, 0.38, 0.6)
		want[f] = w
		curl[f] = move_toward(curl[f], want[f], d * 9.0); pose(f, curl[f])
	bend()
	if item: item.tick(self, d)
