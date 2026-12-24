extends Node3D
# godot --path . res://tools/birds.tscn -- out_dir     lets the gulls fly for some minutes at three heights of the lake, and measures what a bird must not do; FILM=1 takes pictures
func _ready() -> void:
	var dir := OS.get_cmdline_user_args()[0] if OS.get_cmdline_user_args() else "."; var m := Main.new(); m.saving = false; add_child(m); await m.woke; m.started = false; var w := m.world; m.process_mode = Node.PROCESS_MODE_DISABLED
	m.hint.get_parent().hide(); m.rig.visible = false; m.rig.global_position = Vector3(30, 60, 200); w.set_evening(0.12)
	var cam := Camera3D.new(); cam.fov = 40; cam.near = 0.05; cam.far = 1500; add_child(cam); cam.make_current(); cam.process_mode = Node.PROCESS_MODE_ALWAYS
	var film := OS.has_environment("FILM"); RenderingServer.render_loop_enabled = false; seed(5); var out := 0; var turns := 0; var hit := 0; var wet := 0; var lands := 0; var fast := 0.0; var jolt := 0.0; var shot := 0; var sat := 0; var ticks := 0
	for level: float in [0.0, -12.0, -27.0]:
		w.set_water(level); var was := []
		for g: Life.Gull in m.life.gulls: was.append([g.perch, g.v])
		for tick in 60 * 240:
			for i in m.life.gulls.size():
				var g: Life.Gull = m.life.gulls[i]; g.fly(1.0 / 60.0, tick / 60.0, 0.12); ticks += 1
				if g.perch >= 0:
					sat += 1; if was[i][0] < 0 and tick > 0: lands += 1
					if tick > 5 and g.p.y < level: wet += 1
				else:
					var a := (g.v - (was[i][1] as Vector3)) * 60.0; var side := a.dot(g.v.normalized().cross(Vector3.UP)); fast = maxf(fast, g.v.length())
					if was[i][0] < 0:
						jolt = maxf(jolt, a.length())
						if absf(side) > 1.5: turns += 1; if signf(side) * g.n.global_basis.x.y > 0.02: out += 1          # turning right, the right wing must be the low one
					if Vector2(g.p.x + 9.6, g.p.z + 17.2).length() < 3.0 and g.p.y < 13.0: hit += 1
				was[i] = [g.perch, g.v]
			if film and level == -12.0 and tick >= 600 and tick % 5 == 0 and shot < 24:
				var g: Life.Gull = m.life.gulls[8]; g.goal = -1; if shot == 0: g.until = 99.0
				g.n.force_update_transform(); cam.global_position = g.p + Vector3(1.6, 0.9, 2.2) * 1.3; cam.look_at(g.p); cam.force_update_transform(); draw(m); get_viewport().get_texture().get_image().save_png("%s/f%02d.png" % [dir, shot]); shot += 1
			if film and level == -12.0 and shot >= 24 and shot < 28 and tick % 60 == 0:
				for g: Life.Gull in m.life.gulls:
					if g.perch >= 0 and shot < 28: cam.global_position = g.p + Vector3(1.4, 0.7, 1.9).rotated(Vector3.UP, g.n.rotation.y + 2.6) * 1.1; cam.look_at(g.p + Vector3.UP * 0.15); cam.force_update_transform(); draw(m); get_viewport().get_texture().get_image().save_png("%s/s%02d.png" % [dir, shot]); shot += 1
	print("%d landings; sat %.0f%% of the time; fastest %.1f m/s; hardest pull %.1f m/s2; leaned the wrong way %.2f%% of its turning; %d ticks inside the spire, %d on a drowned perch" % [lands, 100.0 * sat / ticks, fast, jolt, 100.0 * out / maxi(turns, 1), hit, wet])
	get_tree().quit()

func draw(m: Main) -> void:
	for g: Life.Gull in m.life.gulls: for q: Node3D in [g.n, g.body, g.l, g.r, g.sits]: q.force_update_transform()
	RenderingServer.force_draw(false)
