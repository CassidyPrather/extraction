extends Node
# Under Monado's pretend headset: does VR start, do poses arrive, does a frame come out?
func _ready() -> void:
	get_viewport().scaling_3d_scale = float(OS.get_environment("SCALE")) if OS.get_environment("SCALE") else 0.5; get_viewport().msaa_3d = Viewport.MSAA_DISABLED      # a pretend GPU too
	var m := Main.new(); m.saving = false; add_child(m); print("vr built ", Time.get_ticks_msec()); var on := ["no"]; var see := func() -> void: on[0] = "yes" if m.rig.tracked() else "no"
	get_tree().create_timer(1.0).timeout.connect(see); await m.woke; print("vr woke ", Time.get_ticks_msec(), ", head tracked while waiting: ", on[0], " state ", (XRServer.primary_interface as OpenXRInterface).get_session_state()); var t0 := Time.get_ticks_msec(); var n := Engine.get_frames_drawn()
	for i in 12: await get_tree().process_frame; if i < 3: print("vr frame ", Time.get_ticks_msec())
	print("vr ", m.vr, "  head ", (m.rig.head() - m.rig.global_position).snappedf(0.01), "  hands ", (m.rig.hands[0].global_position - m.rig.head()).snappedf(0.01), " ", (m.rig.hands[1].global_position - m.rig.head()).snappedf(0.01))
	for i in 2: print(m.rig.ctrl[i].tracker, " tracking ", m.rig.ctrl[i].get_has_tracking_data(), " ", m.rig.grips[i].get_has_tracking_data())
	print("eye ", XRServer.primary_interface.get_render_target_size() if XRServer.primary_interface else null, "  ms a frame ", (Time.get_ticks_msec() - t0) / maxf(1, Engine.get_frames_drawn() - n), "  gpu ", m.slow, " level ", m.level)
	print("belt ", (m.rig.belt.global_position - m.rig.global_position).snappedf(0.01), " floor ", m.rig.is_on_floor(), " at ", m.rig.global_position.snappedf(0.01))
	var a := OS.get_cmdline_user_args()               # the window shows an eye; photograph the screen
	if a.size(): await RenderingServer.frame_post_draw; OS.execute("import", ["-window", "root", a[0]])
	get_tree().quit()
