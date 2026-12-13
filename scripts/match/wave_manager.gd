class_name WaveManager
extends Node
## Волны по таймеру: когда волна целиком вышла на поле, запускается отсчёт WAVE_GAP секунд —
## по нулю следующая волна стартует сама. Вызвать раньше можно кнопкой: +1 монета за каждую
## оставшуюся секунду. Сам зомби не создаёт — просит матч через сигнал spawn.

signal spawn(enemy_id: String, lane: float, wave: int)
signal wave_started(index: int, early_bonus: int)
signal wave_cleared(index: int)
signal all_cleared

const GROUP_GAP: float = 1.5
const WAVE_GAP: float = 20.0

var waves: Array = []
## Нескончаемый режим: после списка волны идут по кругу, всё больше и крепче.
var endless: bool = false
## Общий бой у игрока (не хоста): волнами управляет хост, сюда приходит только их состояние.
var remote: bool = false
var remote_spawning: bool = false
var current: int = -1
## Сколько секунд до следующей волны (-1 — таймер не идёт).
var time_left: float = -1.0

var _queue: Array = []  # [время, id, волна]
var _clock: float = 0.0
var _alive: Dictionary = {}  # волна -> сколько её зомби ещё живо
var _cleared: Dictionary = {}
var _done: bool = false


func setup(wave_list: Array) -> void:
	waves = wave_list


func total() -> int:
	return waves.size()


## Состав волны i: из списка карты, а в нескончаемом режиме дальше — по кругу с ростом числа зомби.
func wave_def(i: int) -> Array:
	if i < waves.size():
		return waves[i]
	var n: int = waves.size()
	var cycle: int = (i - n) / n + 1
	var base: Array = waves[i % n]
	var out: Array = []
	for g in base:
		var k: float = 1.0 + Data.ENDLESS_COUNT_STEP * cycle
		out.append([g[0], maxi(1, roundi(float(g[1]) * k)), maxf(0.25, float(g[2]) / (1.0 + 0.2 * cycle))])
	return out


## Множитель здоровья зомби волны i (только сверх списка в нескончаемом режиме).
func hp_mult(i: int) -> float:
	return 1.0 + Data.ENDLESS_HP_STEP * maxi(i - waves.size() + 1, 0) if endless else 1.0


func cleared_count() -> int:
	return _cleared.size()


func spawning() -> bool:
	return remote_spawning if remote else not _queue.is_empty()


func has_next() -> bool:
	return endless or current + 1 < total()


func can_call_next() -> bool:
	return has_next() and not spawning() and not _done


func timer_running() -> bool:
	return time_left >= 0.0


## Бонус за досрочный вызов — по монете за оставшуюся секунду.
func early_bonus() -> int:
	return ceili(time_left) if timer_running() else 0


## Что будет в следующей волне: {id: count}.
func preview(index: int = -1) -> Dictionary:
	var i: int = current + 1 if index < 0 else index
	var out: Dictionary = {}
	if i < 0 or (i >= total() and not endless):
		return out
	for g in wave_def(i):
		out[g[0]] = int(out.get(g[0], 0)) + int(g[1])
	return out


## with_bonus = false — без бонуса за досрочный вызов (режим Auto).
func call_next(with_bonus: bool = true) -> int:
	if not can_call_next():
		return 0
	var bonus: int = early_bonus() if with_bonus else 0
	time_left = -1.0
	current += 1
	_alive[current] = 0
	var t: float = _clock
	for group in wave_def(current):
		for i in range(int(group[1])):
			_queue.append([t, group[0], current])
			t += float(group[2])
		t += GROUP_GAP
	_queue.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	wave_started.emit(current, bonus)
	return bonus


## Матч сообщает, что зомби этой волны умер или дошёл до Башни.
func enemy_gone(wave: int) -> void:
	if remote:
		return
	_alive[wave] = maxi(int(_alive.get(wave, 0)) - 1, 0)
	_check_cleared()


func _wave_spawning(w: int) -> bool:
	for item in _queue:
		if item[2] == w:
			return true
	return false


func _check_cleared() -> void:
	for w in _alive.keys():
		if _cleared.has(w) or int(_alive[w]) > 0 or _wave_spawning(w):
			continue
		_cleared[w] = true
		wave_cleared.emit(w)
	if not has_next() and not spawning() and _cleared.size() == total() and not _done:
		_done = true
		time_left = -1.0
		all_cleared.emit()


func _process(delta: float) -> void:
	if _done or remote:
		return
	_clock += delta
	var spawned: int = 0
	while not _queue.is_empty() and _queue[0][0] <= _clock:
		var item: Array = _queue.pop_front()
		_alive[item[2]] = int(_alive.get(item[2], 0)) + 1
		# полоса: случайный сдвиг поперёк дороги, соседние не совпадают
		spawn.emit(item[1], randf_range(-7.0, 7.0) + (spawned % 2) * 2.0, item[2])
		spawned += 1
	if current >= 0 and _queue.is_empty() and has_next():
		if time_left < 0.0:
			time_left = WAVE_GAP
		time_left -= delta
		if time_left <= 0.0:
			time_left = 0.0
			call_next()
