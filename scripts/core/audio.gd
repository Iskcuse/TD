extends Node
## Автолоад Audio: звуки (пул плееров, ограничение одинаковых звуков за кадр) и музыка по кругу.

const POOL: int = 14
const SFX_DB: Dictionary = {"shot_aa": -8.0, "hit": -6.0, "flak": -6.0, "click": -4.0, "coin": -5.0}

var _players: Array = []
var _next: int = 0
var _cache: Dictionary = {}
var _recent: Dictionary = {}  # звук -> время последнего запуска (мс)
var _music: AudioStreamPlayer
var _track: String = ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for i in range(POOL):
		var p: AudioStreamPlayer = AudioStreamPlayer.new()
		add_child(p)
		_players.append(p)
	_music = AudioStreamPlayer.new()
	_music.volume_db = -10.0
	_music.finished.connect(_on_music_end)
	add_child(_music)


func _on_music_end() -> void:
	if _track != "" and Game.music_on:
		_music.play()


func _stream(path: String) -> AudioStream:
	if not _cache.has(path):
		_cache[path] = load(path) if ResourceLoader.exists(path) else null
	return _cache[path]


## Проиграть звук assets/audio/sfx/<name>.wav. pitch_var — случайный разброс высоты.
func play(name: String, pitch_var: float = 0.08, volume_db: float = 0.0) -> void:
	if not Game.sfx_on:
		return
	var now: int = Time.get_ticks_msec()
	if now - int(_recent.get(name, -1000)) < 35:
		return  # десять одинаковых выстрелов в один кадр звучат как каша
	_recent[name] = now
	var s: AudioStream = _stream("res://assets/audio/sfx/%s.wav" % name)
	if s == null:
		return
	var p: AudioStreamPlayer = _players[_next]
	_next = (_next + 1) % POOL
	p.stream = s
	p.pitch_scale = 1.0 + randf_range(-pitch_var, pitch_var)
	p.volume_db = volume_db + float(SFX_DB.get(name, 0.0))
	p.play()


func music(track: String) -> void:
	if track == _track and _music.playing:
		return
	_track = track
	refresh_music()


func refresh_music() -> void:
	if _track == "" or not Game.music_on:
		_music.stop()
		return
	var s: AudioStream = _stream("res://assets/audio/music/%s.wav" % _track)
	if s == null:
		return
	if _music.stream != s or not _music.playing:
		_music.stream = s
		_music.play()
