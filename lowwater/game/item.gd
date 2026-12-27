class_name Item extends RigidBody3D
## Something you can pick up. Origin is where the palm closes round it.
var part := ""
var title := ""
var hand: Hand = null
var where := ""                 # "", "hand", "bag", "holster", "shelf", "creel", "belt"
var still := 0.0                       # how long it has lain on the boat's boards
var hold := Transform3D.IDENTITY    # the item in the hand's holding frame
var reach := 0.15               # how near a hand has to be
var heavy := false              # won't go in the bag
var soft := "wood"              # what it sounds like landing
var mesh: MeshInstance3D
var tri: TriangleMesh
var home := Transform3D.IDENTITY    # where it was, for putting back
var vel_was := Vector3.ZERO
var extras: Array[MeshInstance3D] = []

static func make(p: String, m := 0.4) -> Item:
	var i := Item.new(); i.build(p, m); return i

func build(p: String, m: float) -> void:
	part = p; name = p; mass = m; add_to_group("items"); collision_layer = 2; collision_mask = 1; contact_monitor = true; max_contacts_reported = 1
	continuous_cd = true; linear_damp = 0.4; angular_damp = 1.5; can_sleep = true
	if p == "": return
	mesh = World.thing(p, self); var b := mesh.mesh.get_aabb(); tri = mesh.mesh.generate_triangle_mesh()
	var c := CollisionShape3D.new(); var s := BoxShape3D.new(); s.size = b.size.max(Vector3.ONE * 0.03); c.shape = s; c.position = b.get_center(); add_child(c)
	body_entered.connect(func(_o: Node) -> void: if vel_was.length() > 0.8: Sound.at(soft, global_position, clampf(linear_to_db(vel_was.length() / 5.0) - 4.0, -20, -4)))

func _physics_process(_d: float) -> void:
	vel_was = linear_velocity

func glow(k: float, c := Color(1.0, 0.72, 0.35)) -> void:
	for m in find_children("*", "MeshInstance3D", true, false): m.set_instance_shader_parameter("glow", Color(c.r, c.g, c.b, k))

func inside(k: float) -> void:
	for m in find_children("*", "MeshInstance3D", true, false): m.set_instance_shader_parameter("inside", k)

func taken(h: Hand) -> void: hand = h; where = "hand"; freeze = true; inside(1.0)
func dropped() -> void: hand = null; where = ""; freeze = false; inside(0.0)
func tick(_h: Hand, _d: float) -> void: pass
func can_bag() -> bool: return not heavy and part not in ["lantern", "cartridge_box"]
