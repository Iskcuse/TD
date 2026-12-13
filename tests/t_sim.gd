extends SceneTree
## Бот-прогон: ставит башни в удачные места, улучшает, проходит все волны на x8.
## Запуск: godot --headless -s tests/t_sim.gd
var SPOTS = [["cannon", Vector2(176, 228)], ["cannon", Vector2(170, 252)], ["aa", Vector2(530, 126)], ["cannon", Vector2(224, 120)],
	["aa", Vector2(194, 252)], ["cannon", Vector2(530, 102)], ["cannon", Vector2(506, 120)], ["aa", Vector2(206, 102)]]


func _initialize():
	var g = root.get_node("Game")
	g.persist = false
	g.sfx_on = false
	g.music_on = false
	await process_frame
	g.start_map("beginning")
	await create_timer(0.3).timeout
	var m = current_scene
	var next = 0
	while not m.game_over:
		await create_timer(0.5).timeout
		Engine.time_scale = 8.0
		if next < SPOTS.size() and m.money >= int(Data.tower_level(SPOTS[next][0], 0)["cost"]):
			var why = m.build.can_place(SPOTS[next][1], SPOTS[next][0])
			if why != "":
				print("SPOT ", next, " ", why)
			else:
				m.build_tower(SPOTS[next][0], SPOTS[next][1])
			next += 1
		else:
			for t in m.towers:
				if t.can_upgrade() and m.money >= t.upgrade_cost() + 30:
					m.build.select(t)
					m.upgrade_selected()
		if m.waves.can_call_next() and m.enemies.is_empty():
			print("W", m.waves.current + 2, " lives=", m.lives, " money=", m.money, " towers=", m.towers.size())
			m.call_wave()
	print("SIM won=", m.lives > 0, " lives=", m.lives, " money=", m.money, " towers=", m.towers.map(func(t): return "%s%d" % [t.id, t.level + 1]))
	quit()
