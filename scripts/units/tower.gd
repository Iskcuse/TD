class_name Tower
extends Node2D
## Башня игрока: выбирает цель по режиму (первый/сильный/ближний/последний) и стреляет.
## Виды (Data.TOWERS[id].kind): shot — снаряды; beam — луч Лучемёта с зарядом; bomb — Бомбарда, бомба вручную.

const BEAM_TICK: float = 0.1
const BEAM_LAMP_MULT: float = 0.5
const BEAM_CHARGE_BOOST: float = 2.0
const BEAM_FIRING_CHARGE: float = 0.15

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
## Общий бой: чья башня (номер игрока в сети, 0 — одиночная игра) и её номер.
var owner_peer: int = 0
var net_id: int = 0
var kind: String = "shot"
# Лучемёт
var charge: float = 1.0
var reloading: bool = false
var _beam_target: Enemy
var _beam_tick: float = 0.0
var _beam_node: Node2D
var _beam_sfx: float = 0.0
# Бомбарда
var bomb_left: float = 0.0


func setup(tower_id: String, m: Node) -> void:
	id = tower_id
	info = Data.TOWERS[id]
	match_ref = m
	_sprite = Sprite2D.new()
	_sprite.texture = Data.sprite(info["sprite"])
	_sprite.hframes = Data.tower_levels(id)
	kind = info.get("kind", "shot")
	if kind == "beam":
		_beam_node = Node2D.new()
		_beam_node.z_index = 40
		_beam_node.draw.connect(_draw_beam)
		add_child(_beam_node)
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
	if kind == "beam":
		_tick_beam(delta)
		return
	if kind == "bomb":
		bomb_left = maxf(bomb_left - delta, 0.0)
		queue_redraw()
		return
	_cooldown -= delta
	if _cooldown > 0.0:
		return
	var s: Dictionary = stats()
	var target: Enemy = match_ref.pick_target(global_position, float(s["range"]), Data.hits_ground(id, level), Data.hits_air(id, level),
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
	shot.hits_air = Data.hits_air(id, level)
	shot.hits_ground = Data.hits_ground(id, level)
	shot.lob = bool(info["lob"])
	shot.stats = s
	shot.anim_frames = int(info.get("shot_frames", 1))
	shot.dir_frames = int(info.get("shot_dirs", 1))
	shot.speed = float(s.get("shot_speed", info["shot_speed"]))
	shot.tower_id = id
	shot.source = self
	shot.match_ref = match_ref
	var muzzle: Vector2 = muzzle_pos()
	match_ref.add_fx(shot)
	shot.launch(muzzle, global_position)
	match_ref.muzzle_flash(id, muzzle, _sprite.flip_h)


func muzzle_pos() -> Vector2:
	var m: Vector2 = info["muzzle"]
	return global_position + Vector2(m.x * (-1.0 if _sprite.flip_h else 1.0), m.y)


# ---------- Лучемёт ----------

func beam_fire_time() -> float:
	return float(stats().get("fire_time", 5.0))


func beam_reload_time() -> float:
	return float(stats().get("reload", 10.0))


func _tick_beam(delta: float) -> void:
	var held: bool = match_ref.beam_charge_held() and match_ref.is_mine(self)
	if reloading:
		_beam_target = null
		charge = minf(charge + delta * (BEAM_CHARGE_BOOST if held else 1.0) / beam_reload_time(), 1.0)
		if charge >= 1.0:
			reloading = false
			Audio.play("beam_ready", 0.0)
			match_ref.add_fx(FxRing.make(global_position + Vector2(0, -16), 12.0, Color("fff0b0"), 0.3, false))
		_beam_node.queue_redraw()
		queue_redraw()
		return
	var s: Dictionary = stats()
	var t: Enemy = _beam_target
	if not is_instance_valid(t) or not t.is_alive() or t.global_position.distance_to(global_position) > float(s["range"]):
		t = match_ref.pick_target(global_position, float(s["range"]), true, true, Data.TARGET_MODES[target_mode])
	_beam_target = t
	if t == null:
		# не атакует — сразу подзаряжается, даже если заряд не израсходован
		if charge < 1.0:
			charge = minf(charge + delta * (BEAM_CHARGE_BOOST if held else 1.0) / beam_reload_time(), 1.0)
			queue_redraw()
		_beam_node.queue_redraw()
		return
	_sprite.flip_h = t.global_position.x < global_position.x
	charge -= delta / beam_fire_time()
	if held:
		charge += delta * BEAM_FIRING_CHARGE / beam_reload_time()
	_beam_sfx -= delta
	if _beam_sfx <= 0.0:
		_beam_sfx = 0.22
		Audio.play("beam", 0.04, -2.0)
	_beam_tick -= delta
	if _beam_tick <= 0.0:
		_beam_tick += BEAM_TICK
		var dmg: float = float(s["damage"]) * BEAM_TICK
		var lamp: float = float(s["splash"])
		for e in match_ref.enemies_near(t.global_position, lamp, true, true):
			if e != t and e.take_damage(dmg * BEAM_LAMP_MULT, true):
				kills += 1
		if t.take_damage(dmg, true):
			kills += 1
	if charge <= 0.0:
		charge = 0.0
		reloading = true
		_beam_target = null
	_beam_node.queue_redraw()
	queue_redraw()


## Откуда идёт луч: центр башни (середина спрайта).
func beam_origin() -> Vector2:
	return _sprite.position + _sprite.offset + Vector2(0, -2)


func _draw_beam() -> void:
	var t: Enemy = _beam_target
	if reloading or not is_instance_valid(t) or not t.is_alive():
		return
	var from: Vector2 = beam_origin().round()
	var to: Vector2 = (t.aim_point() - global_position).round()
	var foot: Vector2 = (t.global_position - global_position).round()
	var time: float = Time.get_ticks_msec() / 1000.0
	var w: float = 1.0 + 0.5 * sin(time * 40.0)
	# лампа вокруг цели
	var lamp: float = float(stats()["splash"])
	_beam_node.draw_set_transform(foot, 0.0, Vector2(1.0, 0.45))
	_beam_node.draw_circle(Vector2.ZERO, lamp, Color(1.0, 0.95, 0.6, 0.16))
	_beam_node.draw_arc(Vector2.ZERO, lamp, 0.0, TAU, 32, Color(1.0, 0.95, 0.7, 0.45), 1.0)
	_beam_node.draw_set_transform(Vector2.ZERO)
	_beam_node.draw_line(from, to, Color(1.0, 0.85, 0.4, 0.25), 5.0 + w)
	_beam_node.draw_line(from, to, Color(1.0, 0.93, 0.6, 0.7), 2.0 + w * 0.5)
	_beam_node.draw_line(from, to, Color(1.0, 1.0, 0.92, 1.0), 1.0)
	_beam_node.draw_circle(to, 3.0 + w, Color(1.0, 0.97, 0.8, 0.85))
	_beam_node.draw_circle(from, 2.0 + w * 0.5, Color(1.0, 0.97, 0.8, 0.9))


# ---------- Бомбарда ----------

func bomb_ready() -> bool:
	return kind == "bomb" and bomb_left <= 0.0


func launch_bomb(at: Vector2) -> void:
	bomb_left = float(stats()["cooldown"])
	_sprite.flip_h = at.x < global_position.x
	_recoil = 0.2
	match_ref.muzzle_flash(id, muzzle_pos(), _sprite.flip_h)
	queue_redraw()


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
	if kind == "beam":
		# заряд: жёлтый — стреляет, голубой — перезарядка
		if charge < 0.999:
			draw_rect(Rect2(-9, 4, 18, 3), Pal.INK)
			draw_rect(Rect2(-8, 5, roundf(16 * charge), 1), Pal.CYAN if reloading else Pal.FIRE)
	elif kind == "bomb":
		if bomb_left > 0.0:
			var k: float = 1.0 - bomb_left / float(stats()["cooldown"])
			draw_rect(Rect2(-9, 4, 18, 3), Pal.INK)
			draw_rect(Rect2(-8, 5, roundf(16 * k), 1), Pal.ORANGE)
		else:
			var blink: bool = fmod(Time.get_ticks_msec() / 1000.0, 1.0) < 0.6
			if blink:
				draw_rect(Rect2(-2, -40, 4, 4), Pal.INK)
				draw_rect(Rect2(-1, -39, 2, 2), Pal.RED)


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
