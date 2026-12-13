class_name Debris
extends Node2D
## Пиксельные осколки с «высотой»: летят вверх, падают на землю, подпрыгивают, гаснут.
## Подходит для ошмётков зомби, искр, щепок, дыма (gravity < 0 — дым поднимается).

var parts: Array = []  # [pos: Vector2, vel: Vector2, h: float, vh: float, color: Color, size: int, life: float]
var gravity: float = 260.0
var max_life: float = 0.9
var _t: float = 0.0


## power — разлёт, up — подброс вверх.
static func burst(at: Vector2, count: int, colors: Array, power: float = 50.0, up: float = 80.0,
		life: float = 0.9, height: float = 10.0, grav: float = 260.0) -> Debris:
	var d: Debris = Debris.new()
	d.position = at
	d.gravity = grav
	d.max_life = life
	for i in range(count):
		var a: float = randf() * TAU
		var v: Vector2 = Vector2(cos(a), sin(a) * 0.55) * power * randf_range(0.3, 1.0)
		var col: Color = colors[randi() % colors.size()]
		d.parts.append([Vector2.ZERO, v, height * randf_range(0.6, 1.2), up * randf_range(0.5, 1.2), col,
			1 + int(randf() < 0.35), life * randf_range(0.6, 1.0)])
	return d


func _process(delta: float) -> void:
	_t += delta
	if _t >= max_life:
		queue_free()
		return
	for p in parts:
		p[3] -= gravity * delta
		p[2] += p[3] * delta
		if p[2] < 0.0 and gravity > 0.0:
			p[2] = 0.0
			p[3] = -p[3] * 0.35
			p[1] *= 0.5
		p[0] += p[1] * delta
		p[1] *= 1.0 - minf(delta * 2.0, 0.5)
	queue_redraw()


func _draw() -> void:
	for p in parts:
		var life: float = p[6]
		if _t > life:
			continue
		var a: float = clampf((life - _t) / (life * 0.4), 0.0, 1.0)
		var s: int = p[5]
		var at: Vector2 = (p[0] - Vector2(0, p[2])).round()
		draw_rect(Rect2(at, Vector2(s, s)), Color(p[4], p[4].a * a))
