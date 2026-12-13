class_name FirePuddle
extends Node2D
## Огненная лужа Салютницы: горит несколько секунд и жжёт наземных зомби внутри.

const RADIUS: float = 12.0
const TICK: float = 0.25

var dps: float = 1.7
var life: float = 3.0
var source: Tower
var match_ref: Node
var _t: float = 0.0
var _tick: float = 0.0


func _ready() -> void:
	z_index = 0


func _process(delta: float) -> void:
	_t += delta
	_tick -= delta
	if _tick <= 0.0:
		_tick = TICK
		for e in match_ref.enemies_near(global_position, RADIUS, true, false):
			if e.take_damage(dps * TICK, true) and is_instance_valid(source):
				source.kills += 1
	if randf() < delta * 10.0:
		match_ref.add_fx(Debris.burst(global_position + Vector2(randf_range(-8, 8), randf_range(-3, 3)), 1,
			[Pal.FIRE, Pal.ORANGE], 4.0, 4.0, 0.4, 0.0, -30.0))
	if _t >= life:
		queue_free()
	queue_redraw()


func _draw() -> void:
	var fade: float = clampf((life - _t) / 0.6, 0.0, 1.0) * clampf(_t / 0.15, 0.0, 1.0)
	var flick: float = 0.85 + 0.15 * sin(_t * 23.0)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.45))
	draw_circle(Vector2.ZERO, RADIUS, Color(0.55, 0.12, 0.05, 0.45 * fade))
	draw_circle(Vector2.ZERO, RADIUS * 0.75 * flick, Color(1.0, 0.45, 0.1, 0.55 * fade))
	draw_circle(Vector2(2, -1), RADIUS * 0.4 * flick, Color(1.0, 0.85, 0.35, 0.7 * fade))
	draw_set_transform(Vector2.ZERO)
