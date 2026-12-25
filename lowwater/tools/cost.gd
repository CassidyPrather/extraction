extends Node3D
# godot --path . res://tools/cost.tscn -- --bot      what a picture costs with and without the Herons about
var m: Main
func _ready() -> void:
	m = Main.new(); m.saving = false; add_child(m); await m.woke; m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); m.clock = 210.0
	get_viewport().get_viewport_rid(); RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	for spot: Array in [[Vector3(-39, -10, -33), 0.0], [Vector3(-4, -16, -4), 1.5], [Vector3(6, -14, 12), 0.0]]:
		m.rig.place(m.world.ground(spot[0]), spot[1]); await go(4); await say("%s none" % spot[0])
		var hs: Array[Heron] = []
		for d: String in ["P", "M"]: var h := Heron.new([d]); m.add_child(h); h.start(d); hs.append(h)
		await go(6); await say("  two herons")
		for h in hs: h.lamp.shadow_enabled = false
		await go(4); await say("  no lamp shadows")
		for h in hs: h.lamp.visible = false; h.lamp.light_energy = 0.0; h.beam.hide()
		await say("  no lamps")
		for h in hs: h.queue_free()
	get_tree().quit()
func go(n: int) -> void: for i in n: await get_tree().process_frame
func say(t: String) -> void:
	await go(3); var v := get_viewport(); var a := Time.get_ticks_msec(); await go(3); var ms := (Time.get_ticks_msec() - a) / 3
	print(t, "  %d ms a frame;  seen %d tris %d draws;  shadows %d tris %d draws" % [ms, v.get_render_info(0, 1), v.get_render_info(0, 2), v.get_render_info(1, 1), v.get_render_info(1, 2)])
