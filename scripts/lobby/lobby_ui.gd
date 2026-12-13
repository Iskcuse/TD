class_name LobbyUI
extends CanvasLayer
## Интерфейс лобби: кнопки Играть/Магазин/Инвентарь/Индекс, кристаллы, хотбар, окна.

var _root: Control
var _modal_root: Control
var _modal: Control
var _crystal_label: Label
var _coin_label: Label
var _hotbar_box: HBoxContainer
var _toast: Label
var _toast_tw: Tween
var _hotbar_panel: PanelContainer
var _mp_body: VBoxContainer
var _ip_text: String = ""
var _name_first: bool = false


func is_busy() -> bool:
	return _modal != null or get_viewport().gui_get_focus_owner() is LineEdit


func build() -> void:
	_root = Control.new()
	_root.theme = Game.theme
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)
	# слева по центру: меню 2×2 (Играть, Магазин / Инвентарь, Индекс) — равные промежутки,
	# подписи во всплывающих подсказках. Под меню — монеты и кристаллы, без рамки.
	const ICON: float = 44.0
	const GAP: float = 6.0
	var grid: GridContainer = GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", int(GAP))
	grid.add_theme_constant_override("v_separation", int(GAP))
	for item in [["play", "Играть", open_play], ["shop", "Магазин", open_shop],
			["inventory", "Инвентарь", open_inventory], ["index", "Индекс", open_index]]:
		grid.add_child(_menu_button(item[0], item[1], item[2]))
	var grid_h: float = ICON * 2.0 + GAP
	grid.position = Vector2(8, roundf(180.0 - grid_h / 2.0))  # центр сетки — ровно середина экрана
	_root.add_child(grid)
	var wallet: VBoxContainer = UI.vbox(3)
	wallet.position = Vector2(10, grid.position.y + grid_h + 8.0)
	_coin_label = _wallet_row(wallet, "coin", Pal.GOLD, "Монеты — покупка башен в Магазине")
	_crystal_label = _wallet_row(wallet, "crystal", Pal.CYAN, "Кристаллы")
	_root.add_child(wallet)
	# справа снизу: настройки и выход
	var br: HBoxContainer = UI.hbox(6)
	br.add_child(UI.icon_button(Data.ui_tex("btn_settings"), 32.0, "Настройки: профиль, звук, экран [Esc]", open_settings))
	br.add_child(UI.icon_button(Data.ui_tex("btn_exit"), 32.0, "Выйти из игры", _confirm_quit))
	_root.add_child(br)
	br.reset_size()
	var bsize: Vector2 = br.get_combined_minimum_size()
	br.position = Vector2(640 - 6 - bsize.x, 360 - 6 - bsize.y)
	# снизу по центру: башни
	var bar: PanelContainer = UI.panel()
	_hotbar_box = UI.hbox(3)
	bar.add_child(_hotbar_box)
	_root.add_child(bar)
	_hotbar_panel = bar
	_modal_root = Control.new()
	_modal_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_modal_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_modal_root)
	_toast = UI.label("", 10, Pal.GOLD)
	_toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast.position = Vector2(120, 290)
	_toast.size = Vector2(400, 12)
	_toast.modulate.a = 0.0
	_root.add_child(_toast)
	Game.changed.connect(_refresh)
	Net.players_changed.connect(_refresh_mp)
	Net.lobbies_changed.connect(_refresh_mp)
	Net.status_changed.connect(_refresh_mp)
	_refresh()


func toast(text: String) -> void:
	_toast.text = text
	if _toast_tw != null:
		_toast_tw.kill()
	_toast.modulate.a = 1.0
	_toast_tw = create_tween()
	_toast_tw.tween_interval(1.8)
	_toast_tw.tween_property(_toast, "modulate:a", 0.0, 0.4)


func _refresh() -> void:
	_crystal_label.text = str(Game.crystals)
	_coin_label.text = str(Game.coins)
	UI.clear(_hotbar_box)
	for i in range(Game.HOTBAR_SIZE):
		var id: String = Game.hotbar[i]
		var b: Button = UI.slot(Data.tower_icon(id) if id != "" else null, open_inventory, 32.0)
		b.tooltip_text = Data.TOWERS[id]["name"] if id != "" else "Пустой слот — откройте инвентарь"
		_hotbar_box.add_child(b)
	# панель башен целиком над нижним краем экрана
	_hotbar_panel.reset_size()
	var hs: Vector2 = _hotbar_panel.get_combined_minimum_size()
	_hotbar_panel.position = Vector2(roundf(320 - hs.x / 2.0), 360 - 6 - hs.y)


func _open(title: String, min_size: Vector2) -> VBoxContainer:
	close_modal()
	var parts: Array = UI.modal(_modal_root, title, min_size, close_modal)
	_modal = parts[0]
	return parts[1]


func close_modal() -> void:
	if _name_first:
		return  # без имени в лобби не пускаем
	if _modal != null:
		_modal.queue_free()
		_modal = null
	_mp_body = null


## Строка кошелька: иконка 16×16 и число с обводкой. Возвращает подпись числа.
func _wallet_row(parent: Control, kind: String, color: Color, tip: String) -> Label:
	var row: HBoxContainer = UI.hbox(5)
	row.mouse_filter = Control.MOUSE_FILTER_PASS
	row.tooltip_text = tip
	row.add_child(UI.money_icon(kind, 16.0))
	var l: Label = UI.label("0", 15, color)
	l.add_theme_constant_override("outline_size", 4)
	l.add_theme_color_override("font_outline_color", Pal.INK)
	row.add_child(l)
	parent.add_child(row)
	return l


## Большая иконка меню (своя рамка уже нарисована на картинке).
func _menu_button(icon_name: String, tip: String, on_press: Callable) -> TextureButton:
	return UI.icon_button(Data.ui_tex("menu_" + icon_name), 44.0, tip, on_press)


## Настройки: профиль (имя и ID), звук, музыка, экран.
func open_settings() -> void:
	var body: VBoxContainer = _open("Настройки", Vector2(240, 0))
	var prof: PanelContainer = UI.card()
	var pc: VBoxContainer = UI.vbox(2)
	prof.add_child(pc)
	pc.add_child(UI.label(Game.player_name if Game.player_name != "" else "Без имени", 15, Pal.GOLD))
	pc.add_child(UI.label("ID: #%s" % Game.player_id, 10, Pal.TEXT_DIM))
	body.add_child(prof)
	body.add_child(UI.button("Сменить имя", func() -> void: open_name(false), Vector2(0, 22)))
	var sfx: Button = UI.button("", func() -> void: pass, Vector2(0, 22))
	var mus: Button = UI.button("", func() -> void: pass, Vector2(0, 22))
	var scr: Button = UI.button("", func() -> void: pass, Vector2(0, 22))
	var upd: Callable = func() -> void:
		sfx.text = "Звуки: %s" % ("вкл" if Game.sfx_on else "выкл")
		mus.text = "Музыка: %s" % ("вкл" if Game.music_on else "выкл")
		var full: bool = DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
		scr.text = "Экран: %s [F11]" % ("полный" if full else "окно")
	sfx.pressed.connect(func() -> void: Game.set_sfx(not Game.sfx_on); upd.call())
	mus.pressed.connect(func() -> void: Game.set_music(not Game.music_on); upd.call())
	scr.pressed.connect(func() -> void: Game.toggle_fullscreen(); upd.call())
	upd.call()
	body.add_child(sfx)
	body.add_child(mus)
	body.add_child(scr)
	body.add_child(UI.label("WASD — ходить · Shift — бег · E — дверь", 10, Pal.TEXT_DIM))


func _confirm_quit() -> void:
	var body: VBoxContainer = _open("Выйти из игры?", Vector2(200, 0))
	var row: HBoxContainer = UI.hbox(6)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_child(UI.button("Выйти", func() -> void: get_tree().quit(), Vector2(80, 22)))
	row.add_child(UI.go_button("Остаться", close_modal, Vector2(80, 22)))
	body.add_child(row)


# ---------- окна ----------

func open_play() -> void:
	var body: VBoxContainer = _open("Играть", Vector2(220, 0))
	body.add_child(UI.go_button("Сюжет", open_story, Vector2(200, 26)))
	body.add_child(UI.button("Мультиплеер", open_multiplayer, Vector2(200, 24)))
	body.add_child(UI.button("Дуэли (скоро)", func() -> void: toast("Дуэли — скоро!"), Vector2(200, 24)))



func open_story() -> void:
	var body: VBoxContainer = _open("Сюжет", Vector2(330, 0))
	var row: HBoxContainer = UI.hbox(6)
	body.add_child(row)
	for i in range(Data.MAP_ORDER.size()):
		var id: String = Data.MAP_ORDER[i]
		var mp: Dictionary = Data.MAPS[id]
		var card: PanelContainer = UI.card(Vector2(160, 0))
		var col: VBoxContainer = UI.vbox(3)
		card.add_child(col)
		col.add_child(UI.label("%d. %s" % [i + 1, mp["name"]], 15, Pal.GOLD))
		col.add_child(UI.icon(load(mp["image"]), Vector2(152, 86)))
		var stars: int = int(Game.map_stars.get(id, 0))
		var star_row: HBoxContainer = UI.hbox(2)
		for si in range(3):
			star_row.add_child(UI.pix(Data.ui_tex("icon_star" if si < stars else "icon_star_off")))
		star_row.add_child(UI.label("   Награда:", 10, Pal.TEXT_DIM))
		star_row.add_child(UI.money_icon("crystal"))
		star_row.add_child(UI.label(str(mp["crystals"]), 10, Pal.CYAN))
		col.add_child(star_row)
		var d: Label = UI.label(mp["desc"], 10, Pal.TEXT_DIM)
		d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		d.custom_minimum_size = Vector2(150, 0)
		col.add_child(d)
		col.add_child(UI.go_button("Играть", func() -> void:
			if not Game.start_map(id):
				toast("Наденьте хотя бы одну башню в инвентаре!"), Vector2(0, 24)))
		row.add_child(card)
	var soon: PanelContainer = UI.card(Vector2(150, 0))
	var sc: VBoxContainer = UI.vbox(3)
	soon.add_child(sc)
	sc.add_child(UI.label("2. ???", 15, Pal.TEXT_DIM))
	var lock_box: CenterContainer = CenterContainer.new()
	lock_box.custom_minimum_size = Vector2(142, 86)
	lock_box.add_child(UI.pix(Data.ui_tex("icon_lock"), 2))
	sc.add_child(lock_box)
	sc.add_child(UI.label("Скоро", 10, Pal.TEXT_DIM))
	row.add_child(soon)


func open_shop() -> void:
	var body: VBoxContainer = _open("Магазин", Vector2(360, 0))
	var tabs: HBoxContainer = UI.hbox(4)
	body.add_child(tabs)
	var bal: HBoxContainer = UI.hbox(4)
	bal.add_child(UI.label("Ваши монеты:", 10, Pal.TEXT_DIM))
	bal.add_child(UI.money_icon("coin"))
	bal.add_child(UI.label(str(Game.coins), 10, Pal.GOLD))
	body.add_child(bal)
	var content: VBoxContainer = UI.vbox(4)
	content.custom_minimum_size = Vector2(0, 110)
	var show_towers: Callable = func() -> void:
		UI.clear(content)
		var grid: GridContainer = GridContainer.new()
		grid.columns = 4
		grid.add_theme_constant_override("h_separation", 4)
		content.add_child(grid)
		for id in Data.TOWER_ORDER:
			var t: Dictionary = Data.TOWERS[id]
			var card: PanelContainer = UI.card(Vector2(84, 0))
			var c: VBoxContainer = UI.vbox(2)
			card.add_child(c)
			var pic: CenterContainer = CenterContainer.new()
			pic.add_child(UI.pix(Data.tower_icon(id)))
			c.add_child(pic)
			var n: Label = UI.label(t["name"], 10, Pal.GOLD)
			n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			c.add_child(n)
			if Game.owned.has(id):
				var st: Label = UI.label("Есть", 10, Pal.GREEN)
				st.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
				c.add_child(st)
			else:
				var price: int = int(t.get("price", 0))
				var buy: Button = UI.go_button("%d" % price, func() -> void:
					var r: Array = Game.buy_tower(id)
					toast(r[1])
					Audio.play("upgrade" if r[0] else "deny", 0.0)
					if r[0]:
						open_shop(), Vector2(0, 20))
				buy.icon = Data.ui_tex("icon_coin")
				buy.add_theme_constant_override("icon_max_width", 12)
				buy.disabled = Game.coins < price
				c.add_child(buy)
			grid.add_child(card)
		for i in range(2):
			var card: PanelContainer = UI.card(Vector2(84, 0))
			var c: VBoxContainer = UI.vbox(2)
			card.add_child(c)
			var lb: CenterContainer = CenterContainer.new()
			lb.custom_minimum_size = Vector2(0, 38)
			lb.add_child(UI.pix(Data.ui_tex("icon_lock"), 2))
			c.add_child(lb)
			var n: Label = UI.label("Скоро", 10, Pal.TEXT_DIM)
			n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			c.add_child(n)
			grid.add_child(card)
	var show_skills: Callable = func() -> void:
		UI.clear(content)
		var c: CenterContainer = CenterContainer.new()
		c.custom_minimum_size = Vector2(0, 100)
		var v: VBoxContainer = UI.vbox(4)
		c.add_child(v)
		var lockc: CenterContainer = CenterContainer.new()
		lockc.add_child(UI.pix(Data.ui_tex("icon_lock"), 2))
		v.add_child(lockc)
		v.add_child(UI.label("Навыки пока закрыты", 10, Pal.TEXT_DIM))
		content.add_child(c)
	tabs.add_child(UI.button("Башни", show_towers, Vector2(70, 20)))
	var skills_btn: Button = UI.button("Навыки", show_skills, Vector2(70, 20))
	skills_btn.icon = Data.ui_tex("icon_lock")
	tabs.add_child(skills_btn)
	body.add_child(content)
	show_towers.call()
	body.add_child(HSeparator.new())
	var codes: HBoxContainer = UI.hbox(4)
	codes.add_child(UI.label("Код:", 10, Pal.TEXT))
	var edit: LineEdit = LineEdit.new()
	edit.placeholder_text = "Введите код"
	edit.custom_minimum_size = Vector2(110, 0)
	codes.add_child(edit)
	var result: Label = UI.label("", 10, Pal.TEXT_DIM)
	var redeem: Callable = func() -> void:
		var r: Array = Game.redeem(edit.text)
		result.text = r[1]
		result.add_theme_color_override("font_color", Pal.GREEN if r[0] else Pal.RED)
		Audio.play("coin" if r[0] else "deny", 0.0)
		edit.text = ""
		edit.release_focus()
	edit.text_submitted.connect(func(_t: String) -> void: redeem.call())
	codes.add_child(UI.button("ОК", redeem, Vector2(30, 0)))
	codes.add_child(result)
	body.add_child(codes)


func open_inventory() -> void:
	var body: VBoxContainer = _open("Инвентарь", Vector2(300, 0))
	body.add_child(UI.label("Надетые башни (нажмите, чтобы снять):", 10, Pal.TEXT_DIM))
	var slots: HBoxContainer = UI.hbox(4)
	body.add_child(slots)
	for i in range(Game.HOTBAR_SIZE):
		var id: String = Game.hotbar[i]
		var b: Button = UI.slot(Data.tower_icon(id) if id != "" else null, func() -> void:
			if Game.hotbar[i] != "":
				Game.unequip_slot(i)
				open_inventory(), 36.0)
		b.tooltip_text = Data.TOWERS[id]["name"] if id != "" else "Пусто"
		slots.add_child(b)
	body.add_child(HSeparator.new())
	body.add_child(UI.label("Ваши башни (нажмите, чтобы надеть/снять):", 10, Pal.TEXT_DIM))
	var grid: GridContainer = GridContainer.new()
	grid.columns = 4
	grid.add_theme_constant_override("h_separation", 6)
	body.add_child(grid)
	for id in Data.TOWER_ORDER:
		if not Game.owned.has(id):
			continue
		var t: Dictionary = Data.TOWERS[id]
		var on: bool = Game.hotbar.has(id)
		var b: Button = UI.slot(Data.tower_icon(id), func() -> void:
			if not Game.equip_toggle(id):
				toast("Все 5 слотов заняты")
			open_inventory(), 48.0)
		b.add_theme_constant_override("icon_max_width", 34)
		b.tooltip_text = "%s — %s\n%s" % [t["name"], "надета" if on else "не надета", t["desc"]]
		var col: VBoxContainer = UI.vbox(1)
		col.add_child(b)
		col.add_child(UI.label(t["name"] + ("  (надета)" if on else ""), 10, Pal.GREEN if on else Pal.TEXT))
		grid.add_child(col)


func open_index() -> void:
	var body: VBoxContainer = _open("Индекс зомби", Vector2(330, 0))
	var grid: GridContainer = GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 4)
	grid.add_theme_constant_override("v_separation", 4)
	body.add_child(grid)
	var found: int = 0
	for id in Data.ENEMY_ORDER:
		var e: Dictionary = Data.ENEMIES[id]
		var n: int = int(Game.kills.get(id, 0))
		var card: PanelContainer = UI.card(Vector2(106, 0))
		var c: VBoxContainer = UI.vbox(1)
		card.add_child(c)
		var pic_box: CenterContainer = CenterContainer.new()
		pic_box.custom_minimum_size = Vector2(0, 48)
		var pic: TextureRect = UI.pix(Data.enemy_icon(id), 1)
		pic_box.add_child(pic)
		if n == 0:
			pic.modulate = Color(0, 0, 0, 0.85)
		c.add_child(pic_box)
		c.add_child(UI.label(e["name"] if n > 0 else "???", 10, Pal.GOLD if n > 0 else Pal.TEXT_DIM))
		if n > 0:
			found += 1
			c.add_child(UI.label("HP %s · %s" % [str(e["hp"]).trim_suffix(".0"), "летает" if e["flying"] else "ходит"], 10, Pal.TEXT))
			c.add_child(UI.label("Убито: %d" % n, 10, Pal.GREEN))
		else:
			c.add_child(UI.label("Не встречен", 10, Pal.TEXT_DIM))
		grid.add_child(card)
	body.add_child(UI.label("Найдено: %d / %d" % [found, Data.ENEMY_ORDER.size()], 10, Pal.TEXT_DIM))


# ---------- профиль ----------

## Окно имени. first — при первом входе: закрыть нельзя, пока имя не задано.
func open_name(first: bool) -> void:
	_name_first = false
	var body: VBoxContainer = _open("Добро пожаловать!" if first else "Ваш профиль", Vector2(250, 0))
	_name_first = first
	if first:
		_modal.get_child(0).get_child(0).get_child(0).get_child(0).get_child(1).visible = false  # кнопка «x»
	var info: Label = UI.label("Ваш ID: #%s\nДругие игроки в лобби увидят ваше имя." % Game.player_id, 10, Pal.TEXT_DIM)
	body.add_child(info)
	var edit: LineEdit = LineEdit.new()
	edit.placeholder_text = "Имя (3–16 символов)"
	edit.max_length = 16
	edit.text = Game.player_name
	edit.custom_minimum_size = Vector2(230, 0)
	body.add_child(edit)
	var err: Label = UI.label("", 10, Pal.RED)
	body.add_child(err)
	var ok: Callable = func() -> void:
		var e: String = Game.check_name(edit.text)
		if e != "":
			err.text = e
			Audio.play("deny", 0.0)
			return
		Game.set_player_name(edit.text)
		Net.announce()
		_name_first = false
		close_modal()
		toast("Привет, %s!" % Game.player_name)
	edit.text_submitted.connect(func(_t: String) -> void: ok.call())
	body.add_child(UI.go_button("Готово", ok, Vector2(0, 24)))
	edit.call_deferred("grab_focus")


# ---------- мультиплеер ----------

func open_multiplayer() -> void:
	var body: VBoxContainer = _open("Мультиплеер — общее лобби", Vector2(300, 0))
	_mp_body = UI.vbox(5)
	body.add_child(_mp_body)
	_refresh_mp()


func _refresh_mp() -> void:
	if _mp_body == null or not is_instance_valid(_mp_body):
		return
	UI.clear(_mp_body)
	var st: Label = UI.label(Net.status, 10, Pal.GREEN if Net.online() else Pal.TEXT_DIM)
	st.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	st.custom_minimum_size = Vector2(280, 0)
	_mp_body.add_child(st)
	if Net.online() or Net.connecting():
		_mp_body.add_child(UI.label("Игроки (%d):" % (Net.players.size() + 1), 10, Pal.GOLD))
		var lst: VBoxContainer = UI.vbox(1)
		lst.add_child(UI.label("• %s #%s (вы)" % [Game.player_name, Game.player_id.left(4)], 10, Pal.GOLD))
		for pid in Net.players.keys():
			var p: Dictionary = Net.players[pid]
			var where: String = "" if p.get("scene", "lobby") == "lobby" else "  — в бою"
			lst.add_child(UI.label("• %s #%s%s" % [p.get("name", "?"), str(p.get("id", "")).left(4), where], 10, Pal.CYAN))
		_mp_body.add_child(lst)
		_mp_body.add_child(UI.button("Выйти из лобби", func() -> void: Net.leave(), Vector2(0, 22)))
		return
	_mp_body.add_child(UI.go_button("Создать лобби", func() -> void: Net.host(), Vector2(0, 24)))
	_mp_body.add_child(HSeparator.new())
	_mp_body.add_child(UI.label("Лобби в вашей сети:", 10, Pal.GOLD))
	if Net.lobbies.is_empty():
		_mp_body.add_child(UI.label("Поиск… (сеть или Radmin VPN)", 10, Pal.TEXT_DIM))
	for ip in Net.lobbies.keys():
		var l: Dictionary = Net.lobbies[ip]
		_mp_body.add_child(UI.button("Войти: %s (%d) — %s" % [l["name"], int(l["count"]), ip],
			func() -> void: Net.join(ip), Vector2(0, 22)))
	_mp_body.add_child(HSeparator.new())
	var row: HBoxContainer = UI.hbox(4)
	var edit: LineEdit = LineEdit.new()
	edit.placeholder_text = "IP хоста"
	edit.text = _ip_text
	edit.custom_minimum_size = Vector2(170, 0)
	edit.text_changed.connect(func(t: String) -> void: _ip_text = t)
	edit.text_submitted.connect(func(t: String) -> void: Net.join(t))
	row.add_child(edit)
	row.add_child(UI.button("Подключиться", func() -> void: Net.join(_ip_text), Vector2(0, 22)))
	_mp_body.add_child(row)
	_mp_body.add_child(UI.label("Игроки видят друг друга в одной сети (дома, Radmin VPN).", 10, Pal.TEXT_DIM))
