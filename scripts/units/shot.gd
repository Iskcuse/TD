class_name Shot
extends Node2D
## Снаряд. Ядро Пушки летит по дуге (с тенью на земле), очередь ПВО — прямо, с трассером.
## При попадании наносит урон (по площади, если splash > 0) и просит матч показать эффект.

var target: Enemy
var damage: float = 1.0
var speed: float = 200.0
var splash: float = 0.0
var hits_air: bool = false
var hits_ground: bool = true
var lob: bool = false
var tower_id: String = ""
var source: Tower
var match_ref: Node
var texture: Texture2D

var _start: Vector2
var _start_ground: Vector2
var _end: Vector2
var _end_ground: Vector2
var _t: float = 0.0
var _dist: float = 1.0
var _arc: float = 0.0
var _trail: Array = []
var _sprite: Sprite2D


func launch(from: Vector2, from_ground: Vector2) -> void:
	_start = from
	_start_ground = from_ground
	_update_target()
	_dist = maxf(_start.distance_to(_end), 16.0)
	_arc = clampf(_dist * 0.35, 8.0, 30.0) if lob else 0.0
	global_position = _start
	_sprite = Sprite2D.new()
	_sprite.texture = texture
	add_child(_sprite)


func _update_target() -> void:
	if is_instance_valid(target) and target.is_alive():
		_end = target.aim_point()
		_end_ground = target.global_position


func _process(delta: float) -> void:
	_update_target()
	_t = minf(_t + speed * delta / _dist, 1.0)
	var flat: Vector2 = _start.lerp(_end, _t)
	var prev: Vector2 = global_position
	global_position = flat + Vector2(0, -_arc * sin(PI * _t))
	if lob:
		_sprite.rotation += delta * 12.0
	else:
		_sprite.rotation = (global_position - prev).angle() if prev != global_position else _sprite.rotation
		_trail.push_front(global_position)
		if _trail.size() > 4:
			_trail.pop_back()
	queue_redraw()
	if _t >= 1.0:
		_hit()


func _draw() -> void:
	if lob:
		# тень ядра на земле
		var ground: Vector2 = _start_ground.lerp(_end_ground, _t) - global_position
		draw_set_transform(ground, 0.0, Vector2(1.0, 0.45))
		draw_circle(Vector2.ZERO, 2.5, Color(0, 0, 0, 0.35))
		draw_set_transform(Vector2.ZERO)
	elif _trail.size() > 1:
		for i in range(_trail.size() - 1):
			var a: float = 0.6 * (1.0 - float(i) / _trail.size())
			draw_line(_trail[i] - global_position, _trail[i + 1] - global_position, Color(Pal.FIRE, a), 1.0)


func _hit() -> void:
	var at: Vector2 = _end
	if splash > 0.0:
		for e in match_ref.enemies_near(_end_ground, splash, hits_ground, hits_air):
			_credit(e.take_damage(damage))
	elif is_instance_valid(target) and target.is_alive():
		_credit(target.take_damage(damage))
	match_ref.shot_impact(tower_id, at, _end_ground, splash)
	queue_free()


func _credit(killed: bool) -> void:
	if killed and is_instance_valid(source):
		source.kills += 1
