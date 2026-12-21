class_name Rounds extends Item
## A fistful of cartridges out of the pouch.
var n := 6
static func create(k: int) -> Rounds:
	var r := Rounds.new(); r.n = k; r.build("cartridge", 0.1); r.soft = "casing"
	r.hold = Transform3D(Basis.IDENTITY, Vector3(-0.012, 0.03, -0.052))
	for i in range(1, k): r.extras.append(World.thing("cartridge", r, Vector3([0.013, -0.013, 0.007, -0.007, 0.02][i - 1], [0.001, 0.002, 0.012, 0.012, 0.011][i - 1], [0.004, -0.002, 0.003, 0.0, -0.003][i - 1])))
	return r
func spend(g: Revolver) -> bool:
	if n <= 0 or not g.load_one(): return false
	n -= 1
	if n <= 0: hand.item = null; queue_free()
	else: extras[n - 1].visible = false
	return true
func can_bag() -> bool: return false
