class_name FloatText
extends Node2D
## Всплывающая надпись над миром: урон, монеты. Подпрыгивает, поднимается и гаснет.

var text: String = ""
var color: Color = Color.WHITE
var life: float = 0.7
var rise: float = 14.0
var _t: float = 0.0
var _x: float = 0.0


static func make(at: Vector2, t: String, c: Color, duration: float = 0.7, up: float = 14.0) -> FloatText:
	var f: FloatText = FloatText.new()
	f.position = at.round()
	f.text = t
	f.color = c
	f.life = duration
	f.rise = up
	f._x = randf_range(-3.0, 3.0)
	return f


func _process(delta: float) -> void:
	_t += delta
	if _t >= life:
		queue_free()
		return
	queue_redraw()


func _draw() -> void:
	var k: float = _t / life
	var pop: float = 0.0 if k > 0.15 else sin(k / 0.15 * PI) * 3.0
	var y: float = -rise * (1.0 - pow(1.0 - k, 2.0)) - pop
	var a: float = 1.0 if k < 0.6 else 1.0 - (k - 0.6) / 0.4
	var font: Font = Game.font
	var w: float = font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x
	var at: Vector2 = Vector2(roundf(_x * k - w / 2.0), roundf(y))
	draw_string_outline(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, 2, Color(Pal.INK, a))
	draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color(color, a))
