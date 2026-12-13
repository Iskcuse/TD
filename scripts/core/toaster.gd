class_name Toaster
extends VBoxContainer
## Сообщения по центру экрана: всплывают (без рамки, текст с обводкой) и сами исчезают.
## Новые — снизу, до 3 одновременно; одинаковое сообщение не дублируется, а «подпрыгивает».

const LIFE: float = 2.4
const MAX_ITEMS: int = 3


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	alignment = BoxContainer.ALIGNMENT_CENTER
	add_theme_constant_override("separation", 3)
	position = Vector2(0, 160)
	size = Vector2(640, 0)
	z_index = 50


func push(text: String, color: Color = Pal.GOLD) -> void:
	for c in get_children():
		if c.has_meta("text") and c.get_meta("text") == text and not c.is_queued_for_deletion():
			_restart(c as Control)
			UI.bump(c as Control, 1.12)
			return
	var row: CenterContainer = CenterContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.set_meta("text", text)
	# без рамки: крупный текст с тёмной обводкой, читается на любом фоне
	var l: Label = UI.label(text, 15, color)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_constant_override("outline_size", 4)
	l.add_theme_color_override("font_outline_color", Pal.INK)
	row.add_child(l)
	add_child(row)
	while get_child_count() > MAX_ITEMS:
		var old: Node = get_child(0)
		remove_child(old)
		old.queue_free()
	# появление: выпрыгивает чуть увеличенным
	row.pivot_offset = Vector2(320, 8)
	row.scale = Vector2(1.25, 1.25)
	row.modulate.a = 0.0
	var tw: Tween = row.create_tween().set_parallel(true)
	tw.tween_property(row, "scale", Vector2.ONE, 0.18).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(row, "modulate:a", 1.0, 0.12)
	_restart(row)


func _restart(row: Control) -> void:
	if row.has_meta("tw"):
		var old: Tween = row.get_meta("tw")
		if old != null and old.is_valid():
			old.kill()
	row.modulate.a = 1.0
	var tw: Tween = row.create_tween()
	tw.tween_interval(LIFE)
	tw.tween_property(row, "modulate:a", 0.0, 0.45)
	tw.tween_callback(row.queue_free)
	row.set_meta("tw", tw)
