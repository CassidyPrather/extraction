extends Node
# Under Monado's pretend headset: does VR start, do poses arrive, does a frame come out?
func _ready() -> void:
	var m := Main.new(); m.saving = false; add_child(m); await m.woke; var t0 := Time.get_ticks_msec(); var n := Engine.get_frames_drawn()
	for i in 40: await get_tree().process_frame
	print("vr ", m.vr, "  head ", (m.rig.head() - m.rig.global_position).snappedf(0.01), "  hands ", (m.rig.hands[0].global_position - m.rig.head()).snappedf(0.01), " ", (m.rig.hands[1].global_position - m.rig.head()).snappedf(0.01))
	for i in 2: print(m.rig.ctrl[i].tracker, " tracking ", m.rig.ctrl[i].get_has_tracking_data(), " ", m.rig.grips[i].get_has_tracking_data())
	print("eye ", XRServer.primary_interface.get_render_target_size() if XRServer.primary_interface else null, "  ms a frame ", (Time.get_ticks_msec() - t0) / maxf(1, Engine.get_frames_drawn() - n), "  gpu ", m.slow, " level ", m.level)
	print("belt ", (m.rig.belt.global_position - m.rig.global_position).snappedf(0.01), " floor ", m.rig.is_on_floor(), " at ", m.rig.global_position.snappedf(0.01))
	await RenderingServer.frame_post_draw; var a := OS.get_cmdline_user_args(); if a.size(): get_viewport().get_texture().get_image().save_png(a[0])
	get_tree().quit()
