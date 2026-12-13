class_name Shot
extends Node2D
## Снаряд. Ядро Пушки летит по дуге (с тенью на земле), очередь Зенитницы — прямо, с трассером.
## Слизь Липуна — анимированный комок (замедляет), ракета Салютницы — 8 направлений, взрывается салютом.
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
## Характеристики уровня башни (замедление, салют, лужа, оглушение).
var stats: Dictionary = {}
var anim_frames: int = 1   # кадры анимации полёта (слизь)
var dir_frames: int = 1    # кадры по направлениям (ракета: 8)

var _start: Vector2
var _start_ground: Vector2
var _end: Vector2
var _end_ground: Vector2
var _t: float = 0.0
var _dist: float = 1.0
var _arc: float = 0.0
var _trail: Array = []
var _sprite: Sprite2D
var _anim: float = 0.0


func launch(from: Vector2, from_ground: Vector2) -> void:
	_start = from
	_start_ground = from_ground
	_update_target()
	_dist = maxf(_start.distance_to(_end), 16.0)
	_arc = clampf(_dist * 0.35, 8.0, 30.0) if lob else (clampf(_dist * 0.15, 3.0, 10.0) if dir_frames > 1 else 0.0)
	global_position = _start
	_sprite = Sprite2D.new()
	_sprite.texture = texture
	_sprite.hframes = maxi(anim_frames, dir_frames)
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
	var v: Vector2 = global_position - prev
	if lob:
		_sprite.rotation += delta * 12.0
	elif dir_frames > 1:
		# ракета: кадр по направлению (0 — вправо, по часовой), сзади искры
		if v.length_squared() > 0.0001:
			_sprite.frame = posmod(roundi(v.angle() / (TAU / dir_frames)), dir_frames)
			_trail.push_front(global_position - v.normalized() * 5.0)
		if _trail.size() > 7:
			_trail.pop_back()
	elif anim_frames > 1:
		_anim += delta * 14.0
		_sprite.frame = int(_anim) % anim_frames
	else:
		_sprite.rotation = v.angle() if v != Vector2.ZERO else _sprite.rotation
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
	elif dir_frames > 1:
		for i in range(_trail.size()):
			var a: float = 1.0 - float(i) / _trail.size()
			var c: Color = Pal.FIRE if i < 3 else Color(0.9, 0.9, 0.9, 0.5)
			var jitter: Vector2 = Vector2(randf_range(-1, 1), randf_range(-1, 1)).round()
			draw_rect(Rect2((_trail[i] - global_position).round() + jitter, Vector2(1, 1) * (2.0 if i < 2 else 1.0)), Color(c, a))
	elif _trail.size() > 1:
		for i in range(_trail.size() - 1):
			var a: float = 0.6 * (1.0 - float(i) / _trail.size())
			draw_line(_trail[i] - global_position, _trail[i + 1] - global_position, Color(Pal.FIRE, a), 1.0)


func _hit() -> void:
	var at: Vector2 = _end
	var alive: bool = is_instance_valid(target) and target.is_alive()
	var dir: Vector2 = target.path_dir() if alive else Vector2.RIGHT
	if splash > 0.0:
		for e in match_ref.enemies_near(_end_ground, splash, hits_ground, hits_air):
			_credit(e.take_damage(damage))
	elif alive:
		_credit(target.take_damage(damage))
	# Липун: слизь замедляет цель, с 3-го уровня — и соседей рядом (без урона)
	if float(stats.get("slow", 0.0)) > 0.0:
		var tint: Color = Data.TOWERS[tower_id].get("tint", Color(0.6, 0.85, 1.0))
		var slowed: Array = []
		if is_instance_valid(target) and target.is_alive():
			slowed.append(target)
		var sr: float = float(stats.get("slow_radius", 0.0))
		if sr > 0.0:
			for e in match_ref.enemies_near(_end_ground, sr, true, true):
				if not slowed.has(e):
					slowed.append(e)
		for e in slowed:
			e.apply_slow(float(stats["slow"]), float(stats.get("slow_time", 1.5)), tint)
		match_ref.slime_splat(at, _end_ground, sr)
	# Салютница: салют позади цели (земля и воздух), оглушение, огненная лужа
	var rear: float = float(stats.get("rear", 0.0))
	if rear > 0.0:
		var back: Vector2 = dir * -10.0
		var center: Vector2 = _end_ground + back
		var mult: float = float(stats.get("rear_mult", 0.5))
		for e in match_ref.enemies_near(center, rear, true, true):
			if e != target:
				_credit(e.take_damage(damage * mult))
		if float(stats.get("stun", 0.0)) > 0.0 and is_instance_valid(target) and target.is_alive():
			target.stun(float(stats["stun"]))
		if float(stats.get("puddle", 0.0)) > 0.0:
			match_ref.fire_puddle(center, float(stats["puddle"]), float(stats.get("puddle_time", 3.0)), source)
		match_ref.salut_burst(at + back, rear)
	match_ref.shot_impact(tower_id, at, _end_ground, splash)
	queue_free()


func _credit(killed: bool) -> void:
	if killed and is_instance_valid(source):
		source.kills += 1
