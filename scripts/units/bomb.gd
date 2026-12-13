class_name Bomb
extends Node2D
## Бомба Бомбарды: падает сверху на выбранную точку (тень растёт), взрывается — урон всем в радиусе.

const FALL_TIME: float = 0.9
const HEIGHT: float = 220.0

var damage: float = 50.0
var radius: float = 80.0
var source: Tower
var match_ref: Node
var _t: float = 0.0


func _ready() -> void:
	z_index = 45
	Audio.play("bomb_fall", 0.0)


func _process(delta: float) -> void:
	_t += delta
	queue_redraw()
	if _t >= FALL_TIME:
		match_ref.bomb_explode(global_position, damage, radius, source)
		queue_free()


func _draw() -> void:
	var k: float = clampf(_t / FALL_TIME, 0.0, 1.0)
	# прицел на земле: белый круг сжимается к моменту удара
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.45))
	draw_arc(Vector2.ZERO, radius, 0.0, TAU, 64, Color(1, 0.4, 0.3, 0.35 + 0.4 * k), 1.0)
	draw_circle(Vector2.ZERO, 4.0 + 10.0 * k, Color(0, 0, 0, 0.25 + 0.25 * k))
	draw_set_transform(Vector2.ZERO)
	# сама бомба
	var y: float = -HEIGHT * (1.0 - k * k)
	var p: Vector2 = Vector2(0, y).round()
	draw_circle(p, 5.0, Pal.INK)
	draw_circle(p, 4.0, Color("3a3c48"))
	draw_rect(Rect2(p + Vector2(-2, -3), Vector2(2, 2)), Color("8a8ea0"))
	draw_rect(Rect2(p + Vector2(-1, -7), Vector2(2, 3)), Color("6a4a30"))
	if int(_t * 20.0) % 2 == 0:
		draw_rect(Rect2(p + Vector2(-1, -9), Vector2(2, 2)), Pal.FIRE)
