extends CanvasLayer
## Интерфейс матча: монеты/жизни/волна, превью следующей волны, панель башен, кнопки скорости/авто/паузы,
## панель выбранной башни, баннеры, тосты, красная вспышка при уроне, окна паузы и итога.

var m: Node  # матч

var _root: Control
var _money: Label
var _lives: Label
var _wave: Label
var _preview_row: HBoxContainer
var _preview_box: PanelContainer
var _slots: HBoxContainer
var _slot_buttons: Array = []
var _slot_costs: Array = []
var _start: Button
var _speed: Button
var _auto: Button
var _live: Label
var _live_tower: Tower
var _live_t: float = 0.0
var _hint: Label
var _toaster: Toaster
var _banner: VBoxContainer
var _banner_title: Label
var _banner_sub: Label
var _banner_tw: Tween
var _vignette: ColorRect
var _info: PanelContainer
var _allies: VBoxContainer
var _modal: Control


func setup(match_node: Node) -> void:
	m = match_node
	process_mode = Node.PROCESS_MODE_ALWAYS
	_build()
	refresh()


# ---------- сборка ----------

func _build() -> void:
	_root = Control.new()
	_root.theme = Game.theme
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)

	_vignette = ColorRect.new()
	_vignette.set_anchors_preset(Control.PRESET_FULL_RECT)
	_vignette.color = Color(0.9, 0.1, 0.1, 0.0)
	_vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_vignette)

	# верх слева: монеты, жизни, волна
	var top: PanelContainer = UI.panel()
	top.position = Vector2(4, 4)
	var row: HBoxContainer = UI.hbox(4)
	top.add_child(row)
	var silver: TextureRect = UI.money_icon("silver")
	silver.tooltip_text = "Серебро — постройка и улучшение башен в этом бою"
	silver.mouse_filter = Control.MOUSE_FILTER_PASS
	row.add_child(silver)
	_money = UI.label("0", 10, Pal.SILVER)
	_money.custom_minimum_size = Vector2(30, 0)
	row.add_child(_money)
	row.add_child(UI.pix(Data.ui_tex("icon_heart")))
	_lives = UI.label("0", 10, Pal.RED)
	_lives.custom_minimum_size = Vector2(20, 0)
	row.add_child(_lives)
	_wave = UI.label("", 10, Pal.TEXT)
	row.add_child(_wave)
	_root.add_child(top)

	# превью следующей волны
	_preview_box = UI.card()
	_preview_box.position = Vector2(4, 31)
	var prow: HBoxContainer = UI.hbox(3)
	prow.add_child(UI.label("Далее:", 10, Pal.TEXT_DIM))
	_preview_row = UI.hbox(5)
	prow.add_child(_preview_row)
	_preview_box.add_child(prow)
	_root.add_child(_preview_box)

	# союзники в общем бою: имя, волна, жизни
	_allies = UI.vbox(1)
	_allies.position = Vector2(4, 56)
	_root.add_child(_allies)
	Net.players_changed.connect(_refresh_allies)
	_refresh_allies()

	# верх справа в ряд: скорость, волна с таймером, настройки
	var right: HBoxContainer = UI.hbox(3)
	_speed = UI.button("x1", cycle_speed, Vector2(28, 22))
	_speed.tooltip_text = "Скорость игры [F]"
	right.add_child(_speed)
	_auto = UI.button("Auto", toggle_auto, Vector2(36, 22))
	_auto.tooltip_text = "Auto [A]: следующая волна начинается сама, как только поле пусто.\nБонус за досрочный вызов не даётся."
	right.add_child(_auto)
	_start = UI.go_button("Начать волну", func() -> void: m.call_wave(), Vector2(122, 22))
	right.add_child(_start)
	right.add_child(UI.icon_button(Data.ui_tex("btn_settings_small"), 22.0, "Меню и настройки [Esc]", open_pause))
	right.position = Vector2(640 - 4 - (28 + 36 + 122 + 22 + 9), 4)
	_root.add_child(right)

	# низ по центру: башни
	var bar: PanelContainer = UI.panel()
	_slots = UI.hbox(3)
	bar.add_child(_slots)
	_root.add_child(bar)
	for i in range(Game.HOTBAR_SIZE):
		var id: String = Game.hotbar[i]
		var col: VBoxContainer = UI.vbox(0)
		var tex: Texture2D = Data.tower_icon(id) if id != "" else null
		var b: Button = UI.slot(tex, func() -> void: pick_slot(i), 30.0)
		col.add_child(b)
		var cost: Label = UI.label(" ", 10, Pal.SILVER)
		cost.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		col.add_child(cost)
		if id != "":
			var t: Dictionary = Data.TOWERS[id]
			var lv: Dictionary = Data.tower_level(id, 0)
			b.tooltip_text = "[%d] %s — %d серебра\n%s · цели: %s\n%s" % [i + 1, t["name"], int(lv["cost"]),
				Data.tier(id)["name"], Data.targets_text(id), t["desc"]]
			cost.text = str(int(lv["cost"]))
			# полоска цвета класса под иконкой
			var stripe: ColorRect = ColorRect.new()
			stripe.color = Data.tier(id)["color"]
			stripe.position = Vector2(4, 26)
			stripe.size = Vector2(22, 1)
			stripe.mouse_filter = Control.MOUSE_FILTER_IGNORE
			b.add_child(stripe)
		else:
			b.disabled = true
		var key: Label = UI.label(str(i + 1), 10, Pal.TEXT_DIM)
		key.position = Vector2(3, 1)
		b.add_child(key)
		_slots.add_child(col)
		_slot_buttons.append(b)
		_slot_costs.append(cost)
	bar.reset_size()
	bar.position = Vector2(roundf(320 - bar.get_combined_minimum_size().x / 2.0), 360 - 4 - bar.get_combined_minimum_size().y)

	# подсказка и тост
	_hint = UI.label("", 10, Pal.TEXT)
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.position = Vector2(120, 302)
	_hint.size = Vector2(400, 12)
	_root.add_child(_hint)
	_toaster = Toaster.new()
	_root.add_child(_toaster)

	# баннер
	_banner = UI.vbox(0)
	_banner.position = Vector2(0, 110)
	_banner.size = Vector2(640, 40)
	_banner_title = UI.label("", 20, Pal.GOLD)
	_banner_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_banner_title.add_theme_constant_override("outline_size", 4)
	_banner_title.add_theme_color_override("font_outline_color", Pal.INK)
	_banner.add_child(_banner_title)
	_banner_sub = UI.label("", 10, Pal.TEXT)
	_banner_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_banner_sub.add_theme_constant_override("outline_size", 3)
	_banner_sub.add_theme_color_override("font_outline_color", Pal.INK)
	_banner.add_child(_banner_sub)
	_banner.modulate.a = 0.0
	_banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_banner)

	# панель башни
	_info = UI.panel(Vector2(134, 0))
	_info.position = Vector2(640 - 4 - 134, 30)
	_info.visible = false
	_root.add_child(_info)
	_update_toggles()


# ---------- обновление ----------

func refresh() -> void:
	if m == null:
		return
	_money.text = str(m.money)
	_lives.text = str(m.lives)
	var w: WaveManager = m.waves
	if w.endless:
		_wave.text = "Волна %d · рекорд %d" % [maxi(w.current + 1, 0), int(Game.endless_best.get(m.map_id, 0))]
	else:
		_wave.text = "Волна %d/%d%s" % [maxi(w.current + 1, 0), w.total(), " · Hard" if m.mode == "hard" else ""]
	_wave.add_theme_color_override("font_color", Pal.RED if m.mode == "hard" else (Pal.CYAN if w.endless else Pal.TEXT))
	for i in range(_slot_buttons.size()):
		var id: String = Game.hotbar[i]
		if id == "":
			continue
		var cost: int = int(Data.tower_level(id, 0)["cost"])
		var can: bool = m.money >= cost
		_slot_buttons[i].modulate = Color.WHITE if can else Color(0.6, 0.6, 0.6)
		_slot_costs[i].add_theme_color_override("font_color", Pal.SILVER if can else Pal.TEXT_DIM)
	_refresh_start()
	_refresh_preview()
	if is_instance_valid(m.build.selected):
		show_tower(m.build.selected)


func _refresh_start() -> void:
	var w: WaveManager = m.waves
	_start.disabled = m.game_over or not w.can_call_next()
	if not w.has_next():
		_start.text = "Последняя волна"
		_start.tooltip_text = ""
	elif w.current < 0:
		_start.text = "Начать волну"
		_start.tooltip_text = "Первая волна [Space]"
	elif w.spawning():
		_start.text = "Волна %d идёт" % (w.current + 1)
		_start.tooltip_text = "Таймер следующей волны начнётся, когда выйдут все зомби"
	else:
		var sec: int = ceili(w.time_left)
		_start.text = "Волна %d · %d:%02d" % [w.current + 2, sec / 60, sec % 60]
		_start.tooltip_text = "Следующая волна начнётся сама по таймеру.\nНажмите [Space], чтобы вызвать сейчас: +%d серебра" % w.early_bonus()


func _refresh_preview() -> void:
	UI.clear(_preview_row)
	var p: Dictionary = m.waves.preview()
	_preview_box.visible = not p.is_empty()
	for id in p.keys():
		var icon: TextureRect = UI.icon(Data.enemy_icon(id), Vector2(12, 14))
		icon.tooltip_text = Data.ENEMIES[id]["name"]
		icon.mouse_filter = Control.MOUSE_FILTER_PASS
		_preview_row.add_child(icon)
		var c: Label = UI.label("x%d" % int(p[id]), 10, Pal.RED if Data.ENEMIES[id].get("boss", false) else Pal.TEXT)
		_preview_row.add_child(c)
	_preview_box.reset_size()


func _process(delta: float) -> void:
	if m != null and not m.game_over:
		_refresh_start()
		# живая строка в панели башни: заряд Лучемёта, перезарядка Бомбарды
		_live_t -= delta
		if _live_t <= 0.0 and _live != null and is_instance_valid(_live) and is_instance_valid(_live_tower):
			_live_t = 0.1
			_live.text = _live_text(_live_tower)


func _refresh_allies() -> void:
	if _allies == null or not is_instance_valid(_allies):
		return
	UI.clear(_allies)
	if not Net.online():
		return
	for pid in Net.players.keys():
		var p: Dictionary = Net.players[pid]
		var pr: Array = p.get("prog", [])
		var txt: String = "%s: %s" % [p.get("name", "?"), "в лобби" if p.get("scene", "lobby") == "lobby" else (
			("волна %d/%d · %d жизней" % [pr[0], pr[2], pr[1]] if int(pr[2]) > 0 else "волна %d · %d жизней" % [pr[0], pr[1]]) if pr.size() == 3 else "в бою")]
		var dead: bool = pr.size() == 3 and int(pr[1]) <= 0
		_allies.add_child(UI.label(txt + (" — Башня пала" if dead else ""), 10, Pal.RED if dead else Pal.CYAN))


func money_bump() -> void:
	_money.text = str(m.money)
	UI.bump(_money, 1.35)


func set_hint(text: String, ok: bool) -> void:
	_hint.text = text
	_hint.add_theme_color_override("font_color", Pal.TEXT if ok else Pal.RED)


func toast(text: String, color: Color = Pal.GREEN) -> void:
	_toaster.push(text, color)


func banner(title: String, sub: String, color: Color) -> void:
	_banner_title.text = title
	_banner_title.add_theme_color_override("font_color", color)
	_banner_sub.text = sub
	if _banner_tw != null:
		_banner_tw.kill()
	_banner.position.y = 96
	_banner.modulate.a = 0.0
	_banner_title.pivot_offset = Vector2(320, 10)
	_banner_title.scale = Vector2(1.6, 1.6)
	_banner_tw = create_tween().set_parallel(true)
	_banner_tw.tween_property(_banner, "modulate:a", 1.0, 0.15)
	_banner_tw.tween_property(_banner, "position:y", 110.0, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_banner_tw.tween_property(_banner_title, "scale", Vector2.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_banner_tw.chain().tween_interval(1.2)
	_banner_tw.chain().tween_property(_banner, "modulate:a", 0.0, 0.4)


func base_hit() -> void:
	_vignette.color.a = 0.28
	create_tween().tween_property(_vignette, "color:a", 0.0, 0.4)
	UI.bump(_lives, 1.5)


# ---------- кнопки ----------

func pick_slot(i: int) -> void:
	if m.game_over:
		return
	var id: String = Game.hotbar[i]
	if id == "":
		return
	var cost: int = int(Data.tower_level(id, 0)["cost"])
	var lim: int = int(Data.TOWERS[id].get("max", 0))
	if lim > 0 and m.count_towers(id) >= lim:
		Audio.play("deny", 0.0)
		toast("%s: не больше %d за бой" % [Data.TOWERS[id]["name"], lim], Pal.RED)
		return
	if m.money < cost:
		Audio.play("deny", 0.0)
		toast("Не хватает серебра: нужно %d" % cost, Pal.RED)
		UI.bump(_slot_costs[i], 1.6)
		return
	m.build.begin(id)


func cycle_speed() -> void:
	if m.coop:
		toast("В общем бою скорость обычная", Pal.TEXT_DIM)
		return
	var s: float = Engine.time_scale
	Engine.time_scale = 2.0 if s < 1.5 else (3.0 if s < 2.5 else 1.0)
	_update_toggles()


func toggle_auto() -> void:
	if m.remote:
		toast("Волнами в общем бою управляет хост", Pal.TEXT_DIM)
		return
	Game.auto_waves = not Game.auto_waves
	Game.save()
	_update_toggles()
	toast("Auto: волны сами, без бонуса" if Game.auto_waves else "Auto выключен", Pal.GREEN if Game.auto_waves else Pal.TEXT_DIM)


func _update_toggles() -> void:
	_speed.text = "x%d" % int(Engine.time_scale)
	_speed.disabled = m != null and m.coop
	_auto.disabled = m != null and m.remote
	_auto.text = "Auto"
	_auto.theme_type_variation = &"GoButton" if Game.auto_waves else &""
	_auto.modulate = Color.WHITE if Game.auto_waves else Color(0.8, 0.8, 0.8)


# ---------- панель башни ----------

func show_tower(t: Tower) -> void:
	_info.visible = is_instance_valid(t)
	_live = null
	_live_tower = null
	if not _info.visible:
		return
	UI.clear(_info)
	var s: Dictionary = t.stats()
	var n: Dictionary = t.next_stats()
	var col: VBoxContainer = UI.vbox(2)
	_info.add_child(col)
	var head: HBoxContainer = UI.hbox(4)
	head.add_child(UI.pix(Data.tower_icon(t.id, t.level)))
	var hc: VBoxContainer = UI.vbox(0)
	hc.add_child(UI.label(t.info["name"], 15, Pal.GOLD))
	var tr: Dictionary = Data.tier(t.id)
	hc.add_child(UI.label(tr["name"], 10, tr["color"]))
	head.add_child(hc)
	col.add_child(head)
	var lv: HBoxContainer = UI.level_bars(t.level, Data.tower_levels(t.id), roundf(112.0 / Data.tower_levels(t.id)) - 2.0)
	lv.tooltip_text = "Уровень %d из %d" % [t.level + 1, Data.tower_levels(t.id)]
	lv.mouse_filter = Control.MOUSE_FILTER_PASS
	col.add_child(lv)
	match t.kind:
		"beam":
			col.add_child(_stat("Урон/с", s["damage"], n.get("damage", null)))
			col.add_child(_stat("Лампа", s["splash"], n.get("splash", null)))
			col.add_child(_stat("Заряд, с", s["fire_time"], n.get("fire_time", null)))
			col.add_child(_stat("Дальность", s["range"], n.get("range", null)))
		"bomb":
			col.add_child(_stat("Урон бомбы", s["damage"], n.get("damage", null)))
			col.add_child(_stat("Радиус", s["splash"], n.get("splash", null)))
			col.add_child(_stat("Перезарядка", s["cooldown"], n.get("cooldown", null), true))
		_:
			col.add_child(_stat("Урон", s["damage"], n.get("damage", null)))
			col.add_child(_stat("Перезарядка", s["cooldown"], n.get("cooldown", null), true))
			col.add_child(_stat("Дальность", s["range"], n.get("range", null)))
			if float(s["splash"]) > 0.0 or float(n.get("splash", 0.0)) > 0.0:
				col.add_child(_stat("Взрыв", s["splash"], n.get("splash", null)))
			if s.has("slow"):
				col.add_child(_stat("Замедл., %", float(s["slow"]) * 100.0, float(n["slow"]) * 100.0 if n.has("slow") else null))
				if float(s.get("slow_radius", 0.0)) > 0.0 or float(n.get("slow_radius", 0.0)) > 0.0:
					col.add_child(_stat("Растекание", s.get("slow_radius", 0.0), n.get("slow_radius", null)))
			if s.has("rear"):
				col.add_child(_stat("Салют", s["rear"], n.get("rear", null)))
				if float(s.get("puddle", 0.0)) > 0.0 or float(n.get("puddle", 0.0)) > 0.0:
					col.add_child(_stat("Лужа, ур/с", s.get("puddle", 0.0), n.get("puddle", null)))
				if float(s.get("stun", 0.0)) > 0.0 or float(n.get("stun", 0.0)) > 0.0:
					col.add_child(_stat("Оглушение", s.get("stun", 0.0), n.get("stun", null)))
	col.add_child(UI.targets_row(t.id, t.level))
	if not m.is_mine(t):
		# чужая башня: только смотреть
		col.add_child(UI.label("Башня игрока %s" % Net.player_name(t.owner_peer), 10, Pal.CYAN))
		col.add_child(UI.label("Чужие башни нельзя улучшать", 10, Pal.TEXT_DIM))
		_info.reset_size()
		return
	col.add_child(UI.label("Убито: %d" % t.kills, 10, Pal.TEXT_DIM))
	if t.kind == "beam" or t.kind == "bomb":
		_live = UI.label(_live_text(t), 10, Pal.FIRE)
		_live_tower = t
		col.add_child(_live)
	if t.kind == "bomb":
		col.add_child(UI.go_button("Бомба [B]", func() -> void: m.begin_bomb(t), Vector2(0, 22)))
	else:
		col.add_child(UI.button("Цель: %s [T]" % t.mode_name(), func() -> void: m.cycle_selected_mode(), Vector2(0, 20)))
	if t.kind == "beam":
		var ch: Button = UI.button("Зарядка (держать) [C]", func() -> void: pass, Vector2(0, 20))
		ch.button_down.connect(func() -> void: m.charge_button = true)
		ch.button_up.connect(func() -> void: m.charge_button = false)
		col.add_child(ch)
	if t.can_upgrade():
		var cost: int = t.upgrade_cost()
		var up: Button = UI.go_button("Улучшить: %d [U]" % cost, func() -> void: m.upgrade_selected(), Vector2(0, 22))
		up.icon = Data.ui_tex("icon_silver")
		up.add_theme_constant_override("icon_max_width", 12)
		up.disabled = m.money < cost
		col.add_child(up)
	else:
		col.add_child(UI.label("Макс. уровень", 10, Pal.GREEN))
	col.add_child(UI.button("Продать: +%d [X]" % t.sell_value(), func() -> void: m.sell_selected(), Vector2(0, 20)))
	_info.reset_size()


func _live_text(t: Tower) -> String:
	if t.kind == "beam":
		return ("Перезарядка %d%%" if t.reloading else "Заряд %d%%") % roundi(t.charge * 100.0)
	if t.kind == "bomb":
		return "Бомба готова!" if t.bomb_ready() else "Бомба через %d с" % ceili(t.bomb_left)
	return ""


## Строка характеристики: «Урон 2 → 3» (зелёным, если станет лучше).
func _stat(title: String, now: Variant, next: Variant, lower_better: bool = false) -> HBoxContainer:
	var r: HBoxContainer = UI.hbox(3)
	var l: Label = UI.label(title, 10, Pal.TEXT_DIM)
	l.custom_minimum_size = Vector2(62, 0)
	r.add_child(l)
	r.add_child(UI.label(_fmt(now), 10, Pal.TEXT))
	if next != null and float(next) != float(now):
		var better: bool = (float(next) < float(now)) if lower_better else (float(next) > float(now))
		r.add_child(UI.label("> " + _fmt(next), 10, Pal.GREEN if better else Pal.RED))
	return r


func _fmt(v: Variant) -> String:
	var f: float = float(v)
	if is_equal_approx(f, roundf(f)):
		return str(int(f))
	return ("%.2f" % f).trim_suffix("0")


# ---------- окна ----------

func _close_modal() -> void:
	if _modal != null:
		_modal.queue_free()
		_modal = null


func open_pause() -> void:
	if m.game_over or _modal != null:
		return
	get_tree().paused = not m.coop  # в общем бою игра не останавливается
	var parts: Array = UI.modal(_root, "Меню", Vector2(180, 0))
	_modal = parts[0]
	var body: VBoxContainer = parts[1]
	body.add_child(UI.go_button("Продолжить", _resume, Vector2(0, 24)))
	var sfx: Button = UI.button("", func() -> void: pass, Vector2(0, 22))
	var mus: Button = UI.button("", func() -> void: pass, Vector2(0, 22))
	var upd: Callable = func() -> void:
		sfx.text = "Звуки: %s" % ("вкл" if Game.sfx_on else "выкл")
		mus.text = "Музыка: %s" % ("вкл" if Game.music_on else "выкл")
	sfx.pressed.connect(func() -> void: Game.set_sfx(not Game.sfx_on); upd.call())
	mus.pressed.connect(func() -> void: Game.set_music(not Game.music_on); upd.call())
	upd.call()
	body.add_child(sfx)
	body.add_child(mus)
	if not m.coop:
		body.add_child(UI.button("Заново", func() -> void: m.leave(); get_tree().reload_current_scene(), Vector2(0, 22)))
	body.add_child(UI.button("Выйти в лобби", func() -> void: m.leave(); Game.go_lobby(), Vector2(0, 22)))
	body.add_child(UI.label("Esc — продолжить · F11 — полный экран", 10, Pal.TEXT_DIM))


func _resume() -> void:
	_close_modal()
	get_tree().paused = false


## Esc — всегда меню: открыть (сбросив постройку и выбор) или закрыть, если уже открыто.
## Ловим в _input, чтобы клавишу не перехватили кнопки и окна.
func _input(event: InputEvent) -> void:
	var key: InputEventKey = event as InputEventKey
	if key == null or not key.pressed or key.echo or key.physical_keycode != KEY_ESCAPE or m == null or m.game_over:
		return
	get_viewport().set_input_as_handled()
	if _modal != null:
		_resume()
	else:
		m.build.cancel()
		m.build.select(null)
		open_pause()


func show_result(won: bool, stars: int, coins: int, crystals: int, note: String = "") -> void:
	_close_modal()
	_info.visible = false
	var title: String = "Победа!" if won else "Башня пала…"
	if m.mode == "hard" and won:
		title = "Hard пройден!"
	var parts: Array = UI.modal(_root, title, Vector2(200, 0))
	_modal = parts[0]
	var body: VBoxContainer = parts[1]
	if won:
		var srow: HBoxContainer = UI.hbox(4)
		srow.alignment = BoxContainer.ALIGNMENT_CENTER
		for si in range(3):
			var star: TextureRect = UI.pix(Data.ui_tex("icon_star" if si < stars else "icon_star_off"), 2)
			srow.add_child(star)
			if si < stars:
				star.pivot_offset = star.custom_minimum_size / 2.0
				star.scale = Vector2.ZERO
				var tw: Tween = star.create_tween()
				tw.tween_interval(0.2 + si * 0.25)
				tw.tween_property(star, "scale", Vector2.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		body.add_child(srow)
	elif note == "":
		var s: Label = UI.label("Дошли до волны %d из %d" % [m.waves.current + 1, m.waves.total()], 10)
		s.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		body.add_child(s)
	if note != "":
		# нескончаемый режим: сколько продержались и рекорд — крупно
		for line in note.split(" · "):
			var small: bool = line.begins_with("Повтор")
			var nl: Label = UI.label(line, 10 if small else 15, Pal.TEXT_DIM if small else (Pal.GOLD if line.begins_with("рекорд") else Pal.TEXT))
			nl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			body.add_child(nl)
	# награда: золотые монеты (обычный, нескончаемый, поражение) или голубые кристаллы (Hard)
	if crystals > 0:
		var r: HBoxContainer = UI.hbox(4)
		r.alignment = BoxContainer.ALIGNMENT_CENTER
		r.add_child(UI.label("+%d" % crystals, 15, Pal.CYAN))
		r.add_child(UI.money_icon("crystal", 16.0))
		r.tooltip_text = "Кристаллы — за победы в Hard"
		body.add_child(r)
	if coins > 0 or crystals == 0:
		var cr: HBoxContainer = UI.hbox(4)
		cr.alignment = BoxContainer.ALIGNMENT_CENTER
		cr.add_child(UI.label("+%d" % coins, 15, Pal.GOLD))
		cr.add_child(UI.money_icon("coin", 16.0))
		cr.tooltip_text = "Монеты — покупка башен в Магазине"
		body.add_child(cr)
	var k: Label = UI.label("Убито зомби: %d" % m.kills_this_match, 10, Pal.TEXT_DIM)
	k.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(k)
	if not m.coop:
		body.add_child(UI.go_button("Ещё раз", func() -> void: m.leave(); get_tree().reload_current_scene(), Vector2(0, 24)))
	body.add_child(UI.button("В лобби", func() -> void: m.leave(); Game.go_lobby(), Vector2(0, 22)))
