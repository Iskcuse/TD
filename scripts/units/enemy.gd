class_name Enemy
extends Node2D
## Зомби: идёт по дороге к Башне. Летающие висят на шарике выше дороги.
## Каждый идёт по своей «полосе» (сдвиг поперёк дороги), чтобы толпа не шла гуськом.

signal died(enemy: Enemy)
signal reached(enemy: Enemy)
signal hurt(enemy: Enemy, amount: float)

const FLY_HEIGHT: float = 16.0
const FLASH_SHADER: Shader = preload("res://shaders/flash.gdshader")

var id: String
var info: Dictionary
var hp: float
var max_hp: float
var progress: float = 0.0
var flying: bool = false
var boss: bool = false
var lane: float = 0.0
var wave: int = 0
## Общий бой: номер зомби в сети; puppet — копия у игрока (урон, смерть и выход к Башне решает хост).
var net_id: int = 0
var puppet: bool = false
var _net_progress: float = -1.0

var _curve: Curve2D
var _length: float
var _sprite: Sprite2D
var _mat: ShaderMaterial
var _bar: Node2D
var _dir: Vector2 = Vector2.RIGHT
var _anim: float = 0.0
var _flash: float = 0.0
var _alive: bool = true
var _show_bar: float = 0.0
var _height: float
# замедление (Липун) и оглушение (Салютница)
var _slow: float = 0.0
var _slow_left: float = 0.0
var _slow_tint: Color = Color(0.6, 0.85, 1.0)
var _stun_left: float = 0.0


## hp_mult — множитель здоровья (Hard, нескончаемый режим).
func setup(enemy_id: String, curve: Curve2D, lane_offset: float, hp_mult: float = 1.0) -> void:
	id = enemy_id
	info = Data.ENEMIES[id]
	hp = float(info["hp"]) * hp_mult
	max_hp = hp
	flying = bool(info["flying"])
	boss = bool(info.get("boss", false))
	lane = lane_offset
	_curve = curve
	_length = curve.get_baked_length()
	_sprite = Sprite2D.new()
	_sprite.texture = Data.sprite(info["sprite"])
	_sprite.hframes = Data.ENEMY_FRAMES
	_height = _sprite.texture.get_height()
	_sprite.centered = true
	_sprite.offset = Vector2(0, -_height / 2.0 + 1.0 - (FLY_HEIGHT if flying else 0.0))
	_mat = ShaderMaterial.new()
	_mat.shader = FLASH_SHADER
	_sprite.material = _mat
	add_child(_sprite)
	_bar = Node2D.new()
	_bar.z_index = 60
	_bar.draw.connect(_draw_bar)
	add_child(_bar)
	_anim = randf() * 2.0
	_place()
	_dir = _tangent()
	# появление: проступает из земли
	modulate.a = 0.0
	create_tween().tween_property(self, "modulate:a", 1.0, 0.35)


func is_alive() -> bool:
	return _alive


## Точка, куда целиться (центр тела).
func aim_point() -> Vector2:
	return global_position + Vector2(0, -(FLY_HEIGHT + _height * 0.45 if flying else _height * 0.45))


## Текущая скорость с учётом замедления и оглушения.
func cur_speed() -> float:
	if _stun_left > 0.0:
		return 0.0
	return float(info["speed"]) * (1.0 - (_slow if _slow_left > 0.0 else 0.0))


## Замедлить: factor — доля (0.1 = на 10%). Сильнее — заменяет, равное — продлевает. Боссы — втрое слабее.
func apply_slow(factor: float, duration: float, tint: Color) -> void:
	if boss:
		factor *= 0.35
	if factor > _slow + 0.001 or _slow_left <= 0.0:
		_slow = factor
		_slow_left = duration
	else:
		_slow_left = maxf(_slow_left, duration)
	_slow_tint = tint


func stun(duration: float) -> void:
	_stun_left = maxf(_stun_left, duration * (0.35 if boss else 1.0))


func is_stunned() -> bool:
	return _stun_left > 0.0


## Направление движения по дороге.
func path_dir() -> Vector2:
	return _dir


## Где зомби будет через t секунд (для упреждения выстрела).
func future_point(t: float) -> Vector2:
	var p: float = minf(progress + cur_speed() * t, _length)
	var off: Vector2 = Vector2(-_dir.y, _dir.x) * lane
	return _curve.sample_baked(p) + off + Vector2(0, aim_point().y - global_position.y)


func _tangent() -> Vector2:
	var a: Vector2 = _curve.sample_baked(progress)
	var b: Vector2 = _curve.sample_baked(minf(progress + 6.0, _length))
	return (b - a).normalized() if a.distance_squared_to(b) > 0.01 else _dir


func _place() -> void:
	var normal: Vector2 = Vector2(-_dir.y, _dir.x)
	position = _curve.sample_baked(progress) + normal * lane


func _process(delta: float) -> void:
	if not _alive:
		return
	var prev_x: float = position.x
	if _slow_left > 0.0:
		_slow_left -= delta
	if _stun_left > 0.0:
		_stun_left -= delta
	var speed: float = cur_speed()
	progress += speed * delta
	if puppet:
		# подтягиваемся к положению у хоста, к Башне сами не доходим
		if _net_progress >= 0.0:
			_net_progress += speed * delta
			progress = lerpf(progress, _net_progress, minf(1.0, delta * 5.0)) if absf(progress - _net_progress) < 24.0 else _net_progress
		progress = minf(progress, _length - 0.5)
	if progress >= _length:
		_alive = false
		reached.emit(self)
		queue_free()
		return
	_dir = _dir.lerp(_tangent(), minf(1.0, delta * 6.0)).normalized()
	_place()
	if absf(position.x - prev_x) > 0.02:
		_sprite.flip_h = position.x < prev_x
	_anim += delta * (speed / 3.5)
	_sprite.frame = int(_anim) % Data.ENEMY_FRAMES
	if flying:
		_sprite.position.y = roundf(sin(_anim * 1.3) * 1.5)
	else:
		_sprite.position.y = 0.0  # покачивание уже нарисовано в кадрах
	if _flash > 0.0:
		_flash = maxf(_flash - delta * 8.0, 0.0)
		_mat.set_shader_parameter("flash", _flash)
	# липкий — зеленеет (шейдер перекрашивает с сохранением светотени), оглушённый — желтеет
	var slimed: float = 0.0
	if _slow_left > 0.0 and _slow > 0.0:
		slimed = clampf(0.45 + _slow * 1.6, 0.0, 0.85) * clampf(_slow_left / 0.3, 0.0, 1.0)
	_mat.set_shader_parameter("tint", slimed)
	_mat.set_shader_parameter("tint_color", _slow_tint)
	if slimed > 0.0 and randf() < delta * 4.0:
		# капли слизи
		var drip: Vector2 = aim_point() + Vector2(randf_range(-4, 4), randf_range(-2, 4))
		get_parent().add_child(Debris.burst(drip, 1, [_slow_tint, _slow_tint.darkened(0.3)], 4.0, 2.0, 0.5, 0.0, 30.0))
	_sprite.self_modulate = Color(1.0, 0.95, 0.6) if _stun_left > 0.0 else Color.WHITE
	if _show_bar > 0.0:
		_show_bar -= delta
	_bar.queue_redraw()


## Возвращает true, если удар убил. quiet — без цифры и «сплющивания» (луч, огонь: частые мелкие тики).
func take_damage(amount: float, quiet: bool = false) -> bool:
	if not _alive:
		return false
	if not puppet:
		hp -= amount
	_show_bar = 2.5
	if quiet:
		_flash = maxf(_flash, 0.45)
		_mat.set_shader_parameter("flash", _flash)
	else:
		_flash = 1.0
		_mat.set_shader_parameter("flash", 1.0)
		hurt.emit(self, amount)
		# «сплющило» от удара
		_sprite.scale = Vector2(1.2, 0.8)
		var tw: Tween = create_tween()
		tw.tween_property(_sprite, "scale", Vector2.ONE, 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	if hp <= 0.0 and not puppet:
		_alive = false
		died.emit(self)
		queue_free()
		return true
	return false


## Общий бой: положение и здоровье от хоста.
func net_sync(p: float, new_hp: float) -> void:
	_net_progress = p
	if new_hp < hp - 0.01:
		_show_bar = 2.5
	hp = new_hp


func net_die() -> void:
	if not _alive:
		return
	_alive = false
	died.emit(self)
	queue_free()


func net_reach() -> void:
	if not _alive:
		return
	_alive = false
	reached.emit(self)
	queue_free()


func _draw() -> void:
	# тень (у летающих меньше и бледнее)
	var w: float = 7.0 if not boss else 15.0
	draw_set_transform(Vector2(0, 0), 0.0, Vector2(1.0, 0.4))
	draw_circle(Vector2.ZERO, w * (0.6 if flying else 1.0), Color(0, 0, 0, 0.18 if flying else 0.3))
	draw_set_transform(Vector2.ZERO)


func _draw_bar() -> void:
	if _stun_left > 0.0:
		var top_s: float = -_height - (FLY_HEIGHT if flying else 0.0) - 7.0
		var t: float = Time.get_ticks_msec() / 1000.0 * 6.0
		for i in range(3):
			var a: float = t + i * TAU / 3.0
			_bar.draw_rect(Rect2(Vector2(roundf(cos(a) * 6.0) - 1.0, top_s + roundf(sin(a) * 2.0)), Vector2(2, 2)), Pal.FIRE)
	if not boss and (hp >= max_hp or _show_bar <= 0.0):
		return
	var top: float = -_height - (FLY_HEIGHT if flying else 0.0) - 3.0
	var w: float = 14.0 if not boss else 28.0
	var x: float = -roundf(w / 2.0)
	var k: float = clampf(hp / max_hp, 0.0, 1.0)
	_bar.draw_rect(Rect2(x - 1, top - 1, w + 2, 4), Pal.INK)
	_bar.draw_rect(Rect2(x, top, w, 2), Color("3a1a1a"))
	_bar.draw_rect(Rect2(x, top, roundf(w * k), 2), Pal.GREEN if k > 0.35 else Pal.RED)
	_bar.draw_rect(Rect2(x, top, roundf(w * k), 1), Color(1, 1, 1, 0.25))
