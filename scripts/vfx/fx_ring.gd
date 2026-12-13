class_name FxRing
extends Node2D
## Вспышка/взрыв: залитый круг быстро гаснет, кольцо расширяется.

var radius: float = 6.0
var color: Color = Color.WHITE
var life: float = 0.25
var filled: bool = true
var _t: float = 0.0


static func make(at: Vector2, r: float, c: Color, duration: float, fill: bool = true) -> FxRing:
	var f: FxRing = FxRing.new()
	f.position = at
	f.radius = r
	f.color = c
	f.life = duration
	f.filled = fill
	return f


func _process(delta: float) -> void:
	_t += delta
	if _t >= life:
		queue_free()
		return
	queue_redraw()


func _draw() -> void:
	var k: float = _t / life
	var r: float = radius * (0.35 + 0.65 * (1.0 - pow(1.0 - k, 3.0)))
	if filled:
		draw_circle(Vector2.ZERO, r * (1.0 - k * 0.6), Color(color, 0.55 * (1.0 - k) * (1.0 - k)))
	draw_arc(Vector2.ZERO, r, 0.0, TAU, 20, Color(color, 0.95 * (1.0 - k)), 1.0)
