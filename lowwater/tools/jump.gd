extends "res://tests/bot.gd"
# godot --path . --fixed-fps 30 res://tools/jump.tscn -- --bot out_dir     moves the player across town and keeps the first pictures after it, drawn as the game draws them
func _ready() -> void:
	var dir := OS.get_cmdline_user_args()[1]; m = Main.new(); m.saving = false; add_child(m); await m.woke; await settle(0.5)
	m.world.set_water(World.LOW); m.boat.s = 1.0; m.boat.place(); m.clock = 200.0; m.pace = 0.01
	for j in 3:
		m.rig.place(m.world.ground([Vector3(-8, -20, 25), Vector3(4, -23, 46.5), Vector3(-17, -16, -4)][j]), 0.0)
		for i in 5: await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_jpg("%s/j%d_%d.jpg" % [dir, j, i], 0.9)
	get_tree().quit()
