extends SceneTree
func _initialize() -> void:
	var s: GDScript = load(OS.get_environment("T")); if s == null or not s.can_instantiate(): quit(1); return
	root.add_child(s.new())
