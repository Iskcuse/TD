class_name Tower
extends Node2D
## Башня игрока: выбирает цель по режиму (первый/сильный/ближний/последний) и стреляет.

var id: String
var info: Dictionary
var level: int = 0
var spent: int = 0
var target_mode: int = 0
var match_ref: Node
var selected: bool = false:
	set(v):
		selected = v
		queue_redraw()
var hovered: bool = false:
	set(v):
		if hovered != v:
			hovered = v
			queue_redraw()

var _sprite: Sprite2D
var _spark: Node2D
var _cooldown: float = 0.0
var _recoil: float = 0.0
var kills: int = 0


func setup(tower_id: String, m: Node) -> void:
	id = tower_id
	info = Data.TOWERS[id]
	match_ref = m
	_sprite = Sprite2D.new()
	_sprite.texture = Data.sprite(info["sprite"])
	_sprite.hframes = 3
	_sprite.offset = Vector2(0, -_sprite.texture.get_height() / 2.0 + 3.0)
	add_child(_sprite)
	if id == "cannon":
		# горящий фитиль: искра поверх спрайта
		_spark = Node2D.new()
		_spark.draw.connect(_draw_spark)
		add_child(_spark)
	spent = int(stats()["cost"])
	_cooldown = 0.2
	# появление с «отскоком»
	_sprite.scale = Vector2(0.4, 1.4)
	var tw: Tween = create_tween()
	tw.tween_property(_sprite, "scale", Vector2(1.15, 0.85), 0.08)
	tw.tween_property(_sprite, "scale", Vector2.ONE, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func stats() -> Dictionary:
	return Data.tower_level(id, level)


func next_stats() -> Dictionary:
	return Data.tower_level(id, level + 1) if can_upgrade() else {}


func can_upgrade() -> bool:
	return level < info["levels"].size() - 1


func upgrade_cost() -> int:
	return int(Data.tower_level(id, level + 1)["cost"]) if can_upgrade() else 0


func upgrade() -> void:
	level += 1
	spent += int(stats()["cost"])
	_sprite.frame = level
	_sprite.scale = Vector2(1.3, 0.75)
	var tw: Tween = create_tween()
	tw.tween_property(_sprite, "scale", Vector2.ONE, 0.3).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	queue_redraw()


func sell_value() -> int:
	return int(spent * 0.7)


func mode_name() -> String:
	return Data.TARGET_NAMES[Data.TARGET_MODES[target_mode]]


func cycle_mode() -> void:
	target_mode = (target_mode + 1) % Data.TARGET_MODES.size()


func _process(delta: float) -> void:
	if _spark != null:
		_spark.queue_redraw()
	if _recoil > 0.0:
		_recoil -= delta
		_sprite.position.x = (2.0 if _sprite.flip_h else -2.0) * clampf(_recoil / 0.1, 0.0, 1.0)
		_sprite.position.x = roundf(_sprite.position.x)
	_cooldown -= delta
	if _cooldown > 0.0:
		return
	var s: Dictionary = stats()
	var target: Enemy = match_ref.pick_target(global_position, float(s["range"]), bool(info["ground"]), bool(info["air"]),
		Data.TARGET_MODES[target_mode])
	if target == null:
		_cooldown = 0.05
		return
	_cooldown = float(s["cooldown"])
	_sprite.flip_h = target.global_position.x < global_position.x
	_recoil = 0.12
	var shot: Shot = Shot.new()
	shot.texture = Data.sprite(info["shot"])
	shot.target = target
	shot.damage = float(s["damage"])
	shot.speed = float(info["shot_speed"])
	shot.splash = float(s["splash"])
	shot.hits_air = bool(info["air"])
	shot.hits_ground = bool(info["ground"])
	shot.lob = bool(info["lob"])
	shot.tower_id = id
	shot.source = self
	shot.match_ref = match_ref
	var m: Vector2 = info["muzzle"]
	var muzzle: Vector2 = global_position + Vector2(m.x * (-1.0 if _sprite.flip_h else 1.0), m.y)
	match_ref.add_fx(shot)
	shot.launch(muzzle, global_position)
	match_ref.muzzle_flash(id, muzzle, _sprite.flip_h)


func _draw() -> void:
	draw_set_transform(Vector2(0, 1), 0.0, Vector2(1.0, 0.42))
	draw_circle(Vector2.ZERO, 13.0, Color(0, 0, 0, 0.28))
	draw_set_transform(Vector2.ZERO)
	if selected or hovered:
		var r: float = float(stats()["range"])
		draw_circle(Vector2.ZERO, r, Color(1, 1, 1, 0.07 if selected else 0.04))
		draw_arc(Vector2.ZERO, r, 0.0, TAU, 72, Color(1, 1, 1, 0.6 if selected else 0.3), 1.0)
	if selected:
		draw_arc(Vector2(0, 1), 14.0, 0.0, TAU, 32, Pal.GOLD, 1.0)
	for i in range(level + 1):
		draw_rect(Rect2(-8 + i * 5, 3, 5, 5), Pal.INK)
		draw_rect(Rect2(-7 + i * 5, 4, 3, 3), Pal.GOLD)


## Искра на кончике фитиля (пиксель 6,3 кадра Пушки), мерцает.
func _draw_spark() -> void:
	var t: float = Time.get_ticks_msec() / 1000.0 + position.x * 0.13
	var tip: Vector2 = Vector2(10 if _sprite.flip_h else -11, -32) + _sprite.position
	var hot: bool = fmod(t * 9.0, 1.0) < 0.5
	_spark.draw_rect(Rect2(tip, Vector2(1, 1)), Color("fff2a0") if hot else Color("ff9a30"))
	_spark.draw_rect(Rect2(tip + Vector2(0, -1), Vector2(1, 1)), Color(1.0, 0.55, 0.15, 0.8 if hot else 0.35))
	var e: float = fmod(t * 1.7, 1.0)
	if e < 0.45:
		var side: float = 1.0 if _sprite.flip_h else -1.0
		_spark.draw_rect(Rect2(tip + Vector2(roundf(side * e * 4.0), -2.0 - roundf(e * 7.0)), Vector2(1, 1)),
			Color(1.0, 0.75, 0.3, 1.0 - e * 2.0))
