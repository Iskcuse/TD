extends SceneTree
## Скриншоты лобби и боя в /tmp (нужен запуск с окном, не headless): godot -s tests/t_shots.gd
func _initialize():
	var g = root.get_node("Game")
	g.persist = false
	await process_frame
	change_scene_to_file("res://scenes/lobby.tscn")
	await create_timer(0.6).timeout
	root.get_texture().get_image().save_png("/tmp/z1.png")
	current_scene.ui.open_story()
	await create_timer(0.4).timeout
	root.get_texture().get_image().save_png("/tmp/z2.png")
	g.start_map("beginning")
	await create_timer(0.6).timeout
	var m = current_scene
	m.money = 2000
	for s in [["cannon", Vector2(176, 228)], ["cannon", Vector2(224, 120)], ["aa", Vector2(530, 126)], ["cannon", Vector2(506, 120)]]:
		m.build_tower(s[0], s[1])
	m.call_wave()
	await create_timer(12.0).timeout
	m.build.select(m.towers[0])
	await create_timer(0.3).timeout
	root.get_texture().get_image().save_png("/tmp/z3.png")
	quit()
