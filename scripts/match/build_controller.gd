class_name BuildController
extends Node2D
## Постройка: «призрак» башни под мышкой, проверка места, установка, выбор/наведение на башни.

signal selection_changed(tower: Tower)
signal hint(text: String, ok: bool)

const TOWER_SPACING: float = 24.0

var match_ref: Node
var placing: String = ""
var selected: Tower
var _hovered: Tower
var _last_hint: String = "~"


func _ready() -> void:
	z_index = 150


# ---------- проверка места ----------

func can_place(p: Vector2, id: String) -> String:
	var m: Node = match_ref
	if p.x < 10 or p.x > 630 or p.y < 34 or p.y > 354:
		return "Слишком близко к краю"
	for r in m.no_build:
		if r.has_point(p):
			return "Здесь панель башен"
	if m.dist_to_path(p) < m.path_width / 2.0 + 9.0:
		return "Нельзя строить на дороге"
	for off in [Vector2.ZERO, Vector2(-7, 0), Vector2(7, 0), Vector2(0, -5), Vector2(0, 3)]:
		if m.grid_blocked(p + off):
			return "Место занято"
	for b in m.blockers:
		if p.distance_to(Vector2(b[0], b[1])) < float(b[2]) + 6.0:
			return "Место занято"
	if p.distance_to(m.base_pos) < 30.0:
		return "Слишком близко к Башне"
	for t in m.towers:
		if p.distance_to(t.position) < TOWER_SPACING:
			return "Мешает другая башня"
	if m.money < int(Data.tower_level(id, 0)["cost"]):
		return "Не хватает монет"
	return ""


# ---------- режим постройки ----------

func begin(id: String) -> void:
	select(null)
	placing = id
	queue_redraw()


func cancel() -> void:
	placing = ""
	_emit_hint("", true)
	queue_redraw()


func try_place(p: Vector2) -> bool:
	if placing == "" or can_place(p, placing) != "":
		Audio.play("deny", 0.0)
		return false
	var id: String = placing
	match_ref.build_tower(id, p)
	if not Input.is_physical_key_pressed(KEY_SHIFT) or match_ref.money < int(Data.tower_level(id, 0)["cost"]):
		cancel()
	return true


# ---------- выбор ----------

func tower_at(p: Vector2) -> Tower:
	for t in match_ref.towers:
		if Rect2(t.position + Vector2(-13, -30), Vector2(26, 34)).has_point(p):
			return t
	return null


func select(t: Tower) -> void:
	if is_instance_valid(selected):
		selected.selected = false
	selected = t
	if t != null:
		t.selected = true
	selection_changed.emit(t)


func _process(_delta: float) -> void:
	var p: Vector2 = get_global_mouse_position().round()
	var h: Tower = tower_at(p) if placing == "" else null
	if h != _hovered:
		if is_instance_valid(_hovered):
			_hovered.hovered = false
		_hovered = h
		if h != null:
			h.hovered = true
	if placing != "":
		queue_redraw()


func _emit_hint(text: String, ok: bool) -> void:
	if text != _last_hint:
		_last_hint = text
		hint.emit(text, ok)


func _draw() -> void:
	if placing == "":
		return
	var p: Vector2 = get_global_mouse_position().round()
	var why: String = can_place(p, placing)
	var ok: bool = why == ""
	_emit_hint("ЛКМ — поставить · Shift — ещё · ПКМ — отмена" if ok else why, ok)
	var r: float = float(Data.tower_level(placing, 0)["range"])
	var col: Color = Color(1, 1, 1) if ok else Color(1.0, 0.35, 0.35)
	draw_circle(p, r, Color(col, 0.07))
	draw_arc(p, r, 0.0, TAU, 72, Color(col, 0.75), 1.0)
	draw_set_transform(p + Vector2(0, 1), 0.0, Vector2(1.0, 0.42))
	draw_circle(Vector2.ZERO, 13.0, Color(0, 0, 0, 0.3))
	draw_set_transform(Vector2.ZERO)
	var tex: Texture2D = Data.sprite(Data.TOWERS[placing]["sprite"])
	var w: float = tex.get_width() / 3.0
	var hgt: float = tex.get_height()
	draw_texture_rect_region(tex, Rect2(p.x - roundf(w / 2.0), p.y - hgt + 3.0, w, hgt), Rect2(0, 0, w, hgt),
		Color.WHITE if ok else Color(1, 0.45, 0.45, 0.8))
