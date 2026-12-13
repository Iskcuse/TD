class_name CloudShadows
extends Node2D
## Тени облаков медленно плывут по карте — мир кажется живым.

var _clouds: Array = []  # [pos, size, speed]


func _ready() -> void:
	for i in range(4):
		_clouds.append([Vector2(randf_range(-100, 640), randf_range(20, 340)), Vector2(randf_range(70, 130), randf_range(26, 44)), randf_range(5.0, 9.0)])


func _process(delta: float) -> void:
	for c in _clouds:
		c[0].x += c[2] * delta
		if c[0].x - c[1].x > 680:
			c[0] = Vector2(-c[1].x - 20, randf_range(20, 340))
	queue_redraw()


func _draw() -> void:
	for c in _clouds:
		var p: Vector2 = c[0].round()
		var s: Vector2 = c[1]
		# три слипшихся эллипса, пиксельный край
		draw_set_transform(p, 0.0, Vector2(1.0, s.y / s.x))
		draw_circle(Vector2.ZERO, s.x * 0.5, Color(0, 0, 0, 0.10), true, -1.0, false)
		draw_circle(Vector2(s.x * 0.35, -s.x * 0.15), s.x * 0.35, Color(0, 0, 0, 0.08), true, -1.0, false)
		draw_circle(Vector2(-s.x * 0.4, s.x * 0.1), s.x * 0.3, Color(0, 0, 0, 0.08), true, -1.0, false)
	draw_set_transform(Vector2.ZERO)
