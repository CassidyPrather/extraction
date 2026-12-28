class_name Revolver extends Item
## Break it open, drop the rounds in, flick it shut.
const HINGE := Vector3(0, 0.034, -0.108)
const BORE := 0.0935             # its height over the palm
var barrel := Node3D.new()
var cyl := Node3D.new()
var hammer: MeshInstance3D
var trig: MeshInstance3D
var rounds: Array[Node3D] = []
var chamber := PackedInt32Array([1, 1, 1, 1, 1, 1])      # 0 empty, 1 live, 2 spent
var at := 0
var open := 0.0
var opening := false
var pulled := false
var kick := 0.0
var feed := 0.0
var turn := 0.0
var blaze := 0.0
var flash: OmniLight3D
var shots := 0

static func create() -> Revolver:
	var r := Revolver.new(); r.build("gun_frame", 0.9); r.setup(); return r

func setup() -> void:
	title = "revolver"; soft = "metal"; reach = 0.17; add_child(barrel); barrel.position = HINGE
	World.thing("gun_barrel", barrel); barrel.add_child(cyl); cyl.position = Vector3(0, 0.044, 0.066)
	World.thing("gun_cylinder", cyl); hammer = World.thing("gun_hammer", self, Vector3(0, 0.058, 0.026)); trig = World.thing("gun_trigger", self, Vector3(0, 0.026, -0.036))
	for i in 6:
		var n := Node3D.new(); cyl.add_child(n); var a := deg_to_rad(i * 60.0 + 30.0); n.position = Vector3(cos(a) * 0.0155, sin(a) * 0.0155, 0.0105)
		World.thing("cartridge", n); World.thing("casing", n); rounds.append(n)
	flash = OmniLight3D.new(); flash.omni_range = 9.0; flash.light_color = Color(1.0, 0.72, 0.4); flash.light_energy = 0.0; flash.position = Vector3(0, BORE, -0.26); add_child(flash); Lantern.shade(flash); flash.visible = false
	show_rounds()

func show_rounds() -> void:
	for i in 6: rounds[i].get_child(0).visible = chamber[i] == 1; rounds[i].get_child(1).visible = chamber[i] == 2

func live() -> int: return chamber.count(1)
func muzzle() -> Transform3D: return barrel.global_transform * Transform3D(Basis.IDENTITY, Vector3(0, BORE - HINGE.y, -0.12))
func breech() -> Vector3: return cyl.global_position

func toggle() -> void:
	opening = not opening
	Sound.at("open" if opening else "close", global_position, -4 if opening else -7); if hand: hand.buzz(0.5, 0.05)

func pull() -> void:
	if opening or open > 0.1: return
	at = (at + 1) % 6; turn += 1.0
	if chamber[at] != 1: Sound.at("dry", global_position, -12); if hand: hand.buzz(0.25, 0.03); return
	chamber[at] = 2; show_rounds(); shots += 1; kick = 1.0; blaze = 6.0
	var m := muzzle(); var sunk := m.origin.y < World.it.water - 0.03 and not Main.it.boat.holds(m.origin)
	if sunk: Sound.at("thud", m.origin, 0, 0.7, 6); Sound.at("dip", m.origin, 0, 0.5, 6)
	else: Sound.at("shot", m.origin, 0.0, 0.92, 14.0); Fx.smoke(m.origin, -m.basis.z)
	if hand: hand.buzz(1.0, 0.12)
	if sunk: for i in 12: Fx.mote(m.origin - m.basis.z * randf() * 0.9, Vector3(randf_range(-0.2, 0.2), randf_range(0.3, 0.9), randf_range(-0.2, 0.2)), randf_range(0.02, 0.05), Color(0.8, 0.9, 1.0, 0.5), randf_range(0.5, 1.1), 0.0, 1.5)          # a yard of bubbles, and that is all
	Main.it.noise(m.origin, 20.0 if sunk else 60.0)
	var q := PhysicsRayQueryParameters3D.create(m.origin + m.basis.z * 0.25, m.origin - m.basis.z * (1.2 if sunk else 160.0), 1 | 2 | 4)          # from over the palm, along the bore
	if hand: q.exclude = [hand.rig.get_rid()]
	var h := get_world_3d().direct_space_state.intersect_ray(q)
	Fx.tracer(m.origin, h.position if h else m.origin - m.basis.z * (1.2 if sunk else 90.0))
	var lake := World.it.water; var to: Vector3 = h.position if h else m.origin - m.basis.z * 160.0
	if m.origin.y > lake and to.y < lake and not Main.it.boat.aboard or m.origin.y > lake + 0.05 and to.y < lake - 0.6:          # into the lake, and that's the end of it
		var q_ := m.origin.lerp(to, (m.origin.y - lake) / (m.origin.y - to.y)); Fx.splash(q_, 0.6); Sound.at("dip", q_, 0, 1.2, 8)
	elif h:
		if h.collider.has_meta("heron"): h.collider.get_meta("heron").shot(h.collider.get_meta("zone"), h.position)
		elif h.collider is Odd and Odd.KINDS[h.collider.part][6] != "": h.collider.smash(-m.basis.z * 6.0)
		elif h.collider is Item:
			var i := h.collider as Item; i.where = ""; i.freeze = false; i.still = 0.0; i.set_physics_process(true); i.apply_impulse(-m.basis.z * minf(2.4, i.mass * 3.0), h.position - i.global_position); Sound.at("hit_metal" if i.soft in ["metal", "tin"] else i.soft, h.position, 0, 1.2, 8); Fx.spark(h.position, h.normal)
		elif h.collider.has_meta("bell"): Main.it.life.toll(0.6); Sound.at("churchbell", Main.it.life.bell.global_position, -8, 1, 40); Sound.at("hit_metal", h.position, -4, 1.3, 8); Main.it.noise(h.position, 70.0)
		else: Fx.puff(h.position, h.normal); Sound.at(Rig.stuff(h.collider, h.position), h.position, 0, 1, 8)

func load_one() -> bool:
	for k in 6:
		var i := (at + 1 + k) % 6
		if chamber[i] == 0: chamber[i] = 1; show_rounds(); Sound.at("round", global_position, -8, 1.0 + 0.03 * live()); if hand: hand.buzz(0.3, 0.03); return true
	return false

func _process(d: float) -> void:
	open = move_toward(open, 1.0 if opening else 0.0, d * (6.5 if opening else 9.0))
	var e := open * open * (3.0 - 2.0 * open)
	barrel.rotation.x = -e * 0.95
	turn = move_toward(turn, 0.0, d * 12.0); cyl.rotation.z = -(at - turn - 1.0) * TAU / 6.0          # the round that's next stands at the top, behind the bore
	kick = move_toward(kick, 0.0, d * 6.0); blaze = move_toward(blaze, 0.0, d * 90.0); flash.light_energy = blaze * World.it.eyes; flash.visible = blaze > 0.0
	hammer.rotation.x = -0.26 + 1.0 * (hand.trigger if hand and not opening and not pulled else 0.0) ; trig.rotation.x = -0.35 * (hand.trigger if hand else 0.0)
	if open > 0.75 and chamber.has(2):
		for i in 6: if chamber[i] == 2: chamber[i] = 0; Fx.casing(rounds[i].global_transform, global_basis * Vector3(randf_range(-0.4, 0.4), 1.5, 0.9))
		show_rounds()

func taken(h: Hand) -> void: super(h); pulled = true          # drawn with the whole fist: it fires at the next pull, not at this one
func tick(h: Hand, d: float) -> void:
	transform = hold if h.side > 0 else Transform3D(Basis.FLIP_X, Vector3.ZERO) * hold * Transform3D(Basis.FLIP_X, Vector3.ZERO)
	var k := kick * kick; transform = Transform3D(Basis(Vector3.RIGHT, k * 0.36), Vector3(0, k * 0.012, k * 0.05)) * transform
	if h.use_a or h.use_b: toggle()
	if opening and open > 0.95 and (h.spin.dot(global_basis.x) > 5.5): toggle()          # a flick up shuts it
	if h.trigger > 0.55 and not pulled: pulled = true; pull()
	elif h.trigger < 0.35: pulled = false
	feed -= d
	if open > 0.8 and feed <= 0.0 and live() < 6:
		var o := h.rig.other(h)
		if o.item is Rounds and o.item.global_position.distance_to(breech()) < 0.16: if o.item.spend(self): feed = 0.11
		elif h.rig.ammo > 0 and breech().distance_to(h.rig.pouch.global_position) < 0.19: if load_one(): h.rig.ammo -= 1; feed = 0.16   # or push the open gun into the pouch
