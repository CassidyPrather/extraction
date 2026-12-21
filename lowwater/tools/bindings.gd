extends SceneTree
# Writes openxr_action_map.tres: Godot's defaults, plus the Index, Vive and WMR controllers, which they leave out.
const COMMON := {default_pose = "input/aim/pose", aim_pose = "input/aim/pose", grip_pose = "input/grip/pose", haptic = "output/haptic"}
const MORE := {
	"/interaction_profiles/valve/index_controller": {trigger = "input/trigger/value", trigger_click = "input/trigger/click", trigger_touch = "input/trigger/touch", grip = "input/squeeze/value", grip_force = "input/squeeze/force", primary = "input/thumbstick", primary_click = "input/thumbstick/click", primary_touch = "input/thumbstick/touch",
		secondary = "input/trackpad", secondary_touch = "input/trackpad/touch", ax_button = "input/a/click", ax_touch = "input/a/touch", by_button = "input/b/click", by_touch = "input/b/touch"},
	"/interaction_profiles/htc/vive_controller": {trigger = "input/trigger/value", trigger_click = "input/trigger/click", grip = "input/squeeze/click", grip_click = "input/squeeze/click", primary = "input/trackpad", primary_click = "input/trackpad/click", primary_touch = "input/trackpad/touch", by_button = "input/menu/click"},
	"/interaction_profiles/microsoft/motion_controller": {trigger = "input/trigger/value", grip = "input/squeeze/click", grip_click = "input/squeeze/click", primary = "input/thumbstick", primary_click = "input/thumbstick/click", secondary = "input/trackpad", by_button = "input/menu/click"},
}
func _init() -> void:
	var m := OpenXRActionMap.new(); m.create_default_action_sets(); var acts := {}
	for s: OpenXRActionSet in m.action_sets: for a: OpenXRAction in s.actions: acts[a.resource_name] = a
	for path in MORE:
		var p := OpenXRInteractionProfile.new(); p.interaction_profile_path = path; var all: Dictionary = MORE[path].duplicate(); all.merge(COMMON); var out := []
		for k in all:
			for h in ["left", "right"]: var b := OpenXRIPBinding.new(); b.action = acts[k]; b.binding_path = "/user/hand/%s/%s" % [h, all[k]]; out.append(b)
		p.bindings = out; m.add_interaction_profile(p)
	print(ResourceSaver.save(m, "res://openxr_action_map.tres"), " ", m.interaction_profiles.size(), " kinds of controller"); quit()
