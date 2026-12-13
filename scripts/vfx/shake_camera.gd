class_name ShakeCamera
extends Camera2D
## Камера с тряской: add_trauma(0..1). Сдвиг целыми пикселями, чтобы пиксель-арт не размазывался.

const MAX_OFFSET: float = 6.0
const DECAY: float = 1.8

var trauma: float = 0.0


func _ready() -> void:
	position = Vector2(320, 180)
	process_mode = Node.PROCESS_MODE_ALWAYS


func add_trauma(amount: float) -> void:
	trauma = clampf(trauma + amount, 0.0, 1.0)


func _process(delta: float) -> void:
	if get_tree().paused:
		return
	if trauma <= 0.0:
		offset = Vector2.ZERO
		return
	trauma = maxf(trauma - DECAY * delta / maxf(Engine.time_scale, 1.0), 0.0)
	var k: float = trauma * trauma * MAX_OFFSET
	offset = Vector2(randf_range(-k, k), randf_range(-k, k)).round()
