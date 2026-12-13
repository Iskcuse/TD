class_name UI
## Помощники для сборки интерфейса кодом. Экран 640×360, шрифт Tiny5: 10 — текст, 15 — заголовки, 20 — крупно.


static func label(text: String, size: int = 10, color: Color = Pal.TEXT) -> Label:
	var l: Label = Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", px_size(size))
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
	l.add_theme_constant_override("shadow_offset_x", 1)
	l.add_theme_constant_override("shadow_offset_y", 1)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


## Tiny5 пиксельный с шагом 5: 10, 15, 20 — буквы остаются чёткими.
static func px_size(size: int) -> int:
	return maxi(10, roundi(size / 5.0) * 5)


static func button(text: String, on_press: Callable, min_size: Vector2 = Vector2.ZERO) -> Button:
	var b: Button = Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = min_size
	b.pressed.connect(func() -> void: Audio.play("click"))
	b.pressed.connect(on_press)
	return b


static func go_button(text: String, on_press: Callable, min_size: Vector2 = Vector2.ZERO) -> Button:
	var b: Button = button(text, on_press, min_size)
	b.theme_type_variation = &"GoButton"
	return b


static func icon(tex: Texture2D, size: Vector2 = Vector2.ZERO) -> TextureRect:
	var r: TextureRect = TextureRect.new()
	r.texture = tex
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if size != Vector2.ZERO:
		r.custom_minimum_size = size
		r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	return r


static func panel(min_size: Vector2 = Vector2.ZERO) -> PanelContainer:
	var p: PanelContainer = PanelContainer.new()
	p.custom_minimum_size = min_size
	return p


## Утопленная карточка внутри окна.
static func card(min_size: Vector2 = Vector2.ZERO) -> PanelContainer:
	var p: PanelContainer = PanelContainer.new()
	p.theme_type_variation = &"InnerPanel"
	p.custom_minimum_size = min_size
	return p


## Пиксельная картинка с целым увеличением (чтобы пиксели не плыли).
static func pix(tex: Texture2D, scale: int = 1) -> TextureRect:
	var r: TextureRect = TextureRect.new()
	r.texture = tex
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	r.custom_minimum_size = tex.get_size() * scale
	return r


## Иконка валюты (coin — монеты боя, crystal — кристаллы) размером size×size.
static func money_icon(kind: String, size: float = 12.0) -> TextureRect:
	return icon(Data.ui_tex("icon_" + kind + ("_big" if size > 14.0 else "")), Vector2(size, size))


## Кого бьёт башня: иконки «земля» (комок земли) и «воздух» (шарик); то, что откроется позже, — тусклое с «ур.N».
static func targets_row(id: String, level: int = 0, with_title: bool = true) -> HBoxContainer:
	var r: HBoxContainer = hbox(2)
	r.mouse_filter = Control.MOUSE_FILTER_PASS
	r.tooltip_text = "Цели: " + Data.targets_text(id, level)
	if with_title:
		r.add_child(label("Цели:", 10, Pal.TEXT_DIM))
	var t: Dictionary = Data.TOWERS[id]
	for kind in ["ground", "air"]:
		var now: bool = Data.hits_ground(id, level) if kind == "ground" else Data.hits_air(id, level)
		var from: int = int(t.get("ground_from" if kind == "ground" else "air_from", -1))
		if not now and from < 0:
			continue
		var ic: TextureRect = pix(Data.ui_tex("icon_" + kind))
		r.add_child(ic)
		if not now:
			ic.modulate = Color(1, 1, 1, 0.35)
			r.add_child(label("ур.%d" % (from + 1), 10, Pal.TEXT_DIM))
	return r


## Полоски уровня: белая — прокачано, пустая — ещё нет.
static func level_bars(level: int, total: int, seg: float = 12.0) -> HBoxContainer:
	var r: HBoxContainer = hbox(2)
	for i in range(total):
		var outer: ColorRect = ColorRect.new()
		outer.color = Pal.INK
		outer.custom_minimum_size = Vector2(seg, 5)
		outer.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var inner: ColorRect = ColorRect.new()
		inner.position = Vector2(1, 1)
		inner.size = Vector2(seg - 2, 3)
		inner.color = Color.WHITE if i <= level else Color(1, 1, 1, 0.12)
		inner.mouse_filter = Control.MOUSE_FILTER_IGNORE
		outer.add_child(inner)
		r.add_child(outer)
	return r


static func vbox(sep: int = 4) -> VBoxContainer:
	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", sep)
	return v


static func hbox(sep: int = 4) -> HBoxContainer:
	var h: HBoxContainer = HBoxContainer.new()
	h.add_theme_constant_override("separation", sep)
	return h


static func clear(node: Node) -> void:
	for c in node.get_children():
		node.remove_child(c)
		c.queue_free()


## Квадратная кнопка-слот с иконкой.
static func slot(tex: Texture2D, on_press: Callable, size: float = 30.0) -> Button:
	var b: Button = Button.new()
	b.theme_type_variation = &"Slot"
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(size, size)
	b.icon = tex
	b.expand_icon = true
	b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.vertical_icon_alignment = VERTICAL_ALIGNMENT_CENTER
	b.add_theme_constant_override("icon_max_width", int(size - 6))
	b.pressed.connect(func() -> void: Audio.play("click"))
	b.pressed.connect(on_press)
	return b


## Кнопка-картинка (рамка уже нарисована на текстуре): подсветка и лёгкое увеличение при наведении.
static func icon_button(tex: Texture2D, size: float, tip: String, on_press: Callable) -> TextureButton:
	var b: TextureButton = TextureButton.new()
	b.texture_normal = tex
	b.ignore_texture_size = true
	b.stretch_mode = TextureButton.STRETCH_KEEP_ASPECT_CENTERED
	b.custom_minimum_size = Vector2(size, size)
	b.size = Vector2(size, size)
	b.tooltip_text = tip
	b.focus_mode = Control.FOCUS_NONE
	b.pivot_offset = Vector2(size, size) / 2.0
	b.mouse_entered.connect(func() -> void:
		b.modulate = Color(1.15, 1.1, 1.0)
		b.create_tween().tween_property(b, "scale", Vector2(1.08, 1.08), 0.08))
	b.mouse_exited.connect(func() -> void:
		b.modulate = Color.WHITE
		b.create_tween().tween_property(b, "scale", Vector2.ONE, 0.08))
	b.pressed.connect(func() -> void: Audio.play("click"))
	b.pressed.connect(on_press)
	return b


## Короткий «пинок» масштабом — для чисел, которые изменились.
static func bump(c: Control, amount: float = 1.25) -> void:
	if c == null or not c.is_inside_tree():
		return
	c.pivot_offset = c.size / 2.0
	var tw: Tween = c.create_tween()
	tw.tween_property(c, "scale", Vector2(amount, amount), 0.05)
	tw.tween_property(c, "scale", Vector2.ONE, 0.12)


## Затемнение + окно по центру. Возвращает [затемнение, контейнер для содержимого].
static func modal(parent: Control, title: String, min_size: Vector2, closable: Callable = Callable()) -> Array:
	var shade: ColorRect = ColorRect.new()
	shade.color = Color(0, 0, 0, 0.55)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_STOP
	parent.add_child(shade)
	var center: CenterContainer = CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shade.add_child(center)
	# клик мимо окна — закрыть (если окно можно закрыть)
	if closable.is_valid():
		shade.gui_input.connect(func(ev: InputEvent) -> void:
			var mb: InputEventMouseButton = ev as InputEventMouseButton
			if mb != null and mb.pressed and (mb.button_index == MOUSE_BUTTON_LEFT or mb.button_index == MOUSE_BUTTON_RIGHT):
				closable.call())
	var p: PanelContainer = panel(min_size)
	center.add_child(p)
	var col: VBoxContainer = vbox(6)
	p.add_child(col)
	var head: HBoxContainer = hbox(6)
	var t: Label = label(title, 15, Pal.GOLD)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(t)
	if closable.is_valid():
		head.add_child(icon_button(Data.ui_tex("btn_back_small"), 22.0, "Назад [Esc]", closable))
	col.add_child(head)
	var body: VBoxContainer = vbox(6)
	col.add_child(body)
	# окно «выпрыгивает»
	p.pivot_offset = Vector2(min_size.x / 2.0, 40)
	p.scale = Vector2(0.85, 0.85)
	p.modulate.a = 0.0
	var tw: Tween = p.create_tween().set_parallel(true).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(p, "scale", Vector2.ONE, 0.18)
	tw.tween_property(p, "modulate:a", 1.0, 0.1)
	return [shade, body]
