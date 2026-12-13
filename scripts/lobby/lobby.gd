extends Node2D
## Лобби: двор замка с четырьмя дверями. Игрок ходит, подходит к двери (E — войти).
## Над головой — имя; другие игроки по сети видны со своими именами. Меню — в LobbyUI.

const SPEED: float = 70.0
const SPRINT: float = 1.6
const FEET_R: float = 3.0
## Герой (текстура вдвое детальнее мира): 0 — к нам, 1 — спиной, 2 — профиль стоя,
## 3–6 ходьба, 7–10 бег, 11–14 удар молотом (профиль смотрит вправо, влево — отражение),
## 15–18 ходьба вверх, 19–22 бег вверх, 23–26 ходьба вниз, 27–30 бег вниз.
const TEX_HERO: Texture2D = preload("res://assets/sprites/hero_anim.png")
const HERO_FRAMES: int = 31
const HERO_SCALE: float = 0.5
const F_FRONT: int = 0
const F_BACK: int = 1
const F_SIDE: int = 2
const F_WALK: int = 3
const F_RUN: int = 7
const F_HIT: int = 11
const F_WALK_UP: int = 15
const F_RUN_UP: int = 19
const F_WALK_DOWN: int = 23
const F_RUN_DOWN: int = 27
const BOB: int = 32  # флаг в номере кадра для сети: «покачивается при ходьбе вверх/вниз»

var _info: Dictionary
var _doors: Array = []
var _player: Node2D
var _player_sprite: Sprite2D
var _player_name: Label
var _walk: float = 0.0
var _face: int = F_FRONT  # куда смотрит, когда стоит
var _flip: bool = false
var _hit_t: float = -1.0  # таймер удара молотом (-1 — не бьёт)
var _frame_code: int = 0
var _prompt: Label
var _near_door: int = -1
var _dust_t: float = 0.0
var _lights: Node2D
var _remotes: Dictionary = {}  # peer_id -> {node, sprite, label}
var ui: LobbyUI
var _size: Vector2 = Vector2(640, 360)
var _clouds: Node2D
var _cloud_tex: Texture2D
var _sc: float = 1.0
var _flags: Array = []  # [Sprite2D, кадров]
var _fountain: Node2D
var _t: float = 0.0
var _camera: Camera2D


func _ready() -> void:
	# камера отдалена (масштаб ≈0.7): сглаживаем при уменьшении, иначе пиксели «рвутся»
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_info = JSON.parse_string(FileAccess.get_file_as_string("res://assets/maps/lobby.json"))
	var bg: Sprite2D = Sprite2D.new()
	bg.texture = load(_info["image"])
	bg.centered = false
	bg.scale = Vector2.ONE * float(_info.get("map_scale", 1.0))
	bg.z_index = -100
	add_child(bg)
	if _info.has("size"):
		_size = Vector2(_info["size"][0], _info["size"][1])
	var sc: float = float(_info.get("map_scale", 1.0))
	_sc = sc
	# облака плывут по небу, стена и башни (передний план верхней полосы) закрывают их
	if _info.has("clouds"):
		_cloud_tex = load(_info["clouds"])
		_clouds = Node2D.new()
		_clouds.z_index = -99
		_clouds.draw.connect(_draw_clouds)
		add_child(_clouds)
	if _info.has("front"):
		var fr: Sprite2D = Sprite2D.new()
		fr.texture = load(_info["front"])
		fr.centered = false
		fr.scale = Vector2.ONE * sc
		fr.z_index = -98
		add_child(fr)
	for key in _info.get("flags", {}).keys():
		var fl: Dictionary = _info["flags"][key]
		var f: Sprite2D = Sprite2D.new()
		f.texture = load(fl["texture"])
		f.hframes = int(fl["frames"])
		f.centered = false
		f.scale = Vector2.ONE * sc
		f.position = Vector2(fl["pos"][0], fl["pos"][1])
		f.z_index = -97
		add_child(f)
		_flags.append([f, int(fl["frames"])])
	if _info.has("fountain"):
		_fountain = Node2D.new()
		_fountain.z_index = -60
		_fountain.draw.connect(_draw_fountain)
		add_child(_fountain)
	_lights = Node2D.new()
	_lights.z_index = -50
	_lights.draw.connect(_draw_lights)
	add_child(_lights)
	_doors = _info["doors"]
	for door in _doors:
		var l: Label = _outlined(door["label"], 10, Pal.GOLD)
		l.position = Vector2(float(door["cx"]) - 60.0, float(_info.get("label_y", 38)))  # над аркой двери
		l.size = Vector2(120, 12)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.z_index = 5
		add_child(l)
	var world: Node2D = Node2D.new()
	world.y_sort_enabled = true
	world.name = "World"
	add_child(world)
	var made: Array = _make_avatar(Pal.GOLD)
	_player = made[0]
	_player_sprite = made[1]
	_player_name = made[2]
	var sp: Array = _info["spawn"]
	_player.position = Vector2(sp[0], sp[1])
	world.add_child(_player)
	# камера идёт за игроком и не выходит за края лобби; отдалена так, что видно ≈80% площади
	_camera = Camera2D.new()
	var z: float = sqrt(640.0 * 360.0 / (0.8 * _size.x * _size.y))
	_camera.zoom = Vector2(z, z)
	_camera.limit_left = 0
	_camera.limit_top = 0
	_camera.limit_right = int(_size.x)
	_camera.limit_bottom = int(_size.y)
	_camera.position_smoothing_enabled = true
	_camera.position_smoothing_speed = 7.0
	_player.add_child(_camera)
	_camera.make_current()
	_prompt = _outlined("", 10, Color.WHITE)
	_prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt.size = Vector2(160, 12)
	_prompt.z_index = 20
	add_child(_prompt)
	ui = LobbyUI.new()
	add_child(ui)
	ui.build()
	Game.changed.connect(_refresh_name)
	_refresh_name()
	Net.set_scene("lobby")
	Audio.music("lobby")
	if Game.player_name == "":
		ui.open_name(true)


func _exit_tree() -> void:
	Net.set_scene("match")


func _outlined(text: String, size: int, color: Color) -> Label:
	var l: Label = UI.label(text, size, color)
	l.theme = Game.theme
	l.add_theme_constant_override("outline_size", 4)
	l.add_theme_color_override("font_outline_color", Pal.INK)
	return l


## Аватар: [узел, спрайт, подпись имени]. Тень рисуется самим узлом.
func _make_avatar(name_color: Color) -> Array:
	var n: Node2D = Node2D.new()
	n.draw.connect(func() -> void:
		n.draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.4))
		n.draw_circle(Vector2.ZERO, 8.0, Color(0, 0, 0, 0.3))
		n.draw_set_transform(Vector2.ZERO))
	var s: Sprite2D = Sprite2D.new()
	s.texture = TEX_HERO
	s.hframes = HERO_FRAMES
	s.offset = Vector2(0, -TEX_HERO.get_height() / 2.0 + 2.0)
	s.scale = Vector2.ONE * HERO_SCALE
	n.add_child(s)
	var l: Label = _outlined("", 10, name_color)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.size = Vector2(120, 12)
	l.position = Vector2(-60, -TEX_HERO.get_height() * HERO_SCALE - 12.0)
	l.z_index = 30
	n.add_child(l)
	return [n, s, l]


func _refresh_name() -> void:
	_player_name.text = Game.player_name


# ---------- движение и столкновения ----------

func _blocked(p: Vector2) -> bool:
	var b: Array = _info["bounds"]
	if p.x < b[0] or p.y < b[1] or p.x > b[2] or p.y > b[3]:
		return true
	# сетка «где можно ходить» из картинки лобби (дорожки и площадь)
	if _info.has("grid"):
		var g: Dictionary = _info["grid"]
		var c: float = float(g["cell"])
		var rows: Array = g["rows"]
		for off in [Vector2(-FEET_R, 0), Vector2(FEET_R, 0), Vector2(0, -FEET_R * 0.5), Vector2(0, FEET_R * 0.5)]:
			var q: Vector2 = p + off
			var cy: int = int(q.y / c)
			var cx: int = int(q.x / c)
			if cy < 0 or cy >= rows.size() or cx < 0 or cx >= str(rows[cy]).length() or str(rows[cy])[cx] == "1":
				return true
	for c in _info["circles"]:
		if p.distance_to(Vector2(c[0], c[1])) < float(c[2]) + FEET_R:
			return true
	for r in _info["rects"]:
		if Rect2(r[0], r[1], r[2], r[3]).grow(FEET_R).has_point(p):
			return true
	return false


func _process(delta: float) -> void:
	var dir: Vector2 = Vector2.ZERO
	if not ui.is_busy() and _hit_t < 0.0:
		dir = Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
		if Input.is_physical_key_pressed(KEY_A): dir.x -= 1
		if Input.is_physical_key_pressed(KEY_D): dir.x += 1
		if Input.is_physical_key_pressed(KEY_W): dir.y -= 1
		if Input.is_physical_key_pressed(KEY_S): dir.y += 1
	dir = dir.limit_length(1.0)
	var running: bool = Input.is_physical_key_pressed(KEY_SHIFT)
	var step: Vector2 = dir * SPEED * (SPRINT if running else 1.0) * delta
	# скольжение вдоль препятствий: сначала по X, потом по Y
	var p: Vector2 = _player.position
	if not _blocked(p + Vector2(step.x, 0)):
		p.x += step.x
	if not _blocked(p + Vector2(0, step.y)):
		p.y += step.y
	var moving: bool = p.distance_squared_to(_player.position) > 0.0001
	_player.position = p
	var side: bool = absf(dir.x) >= absf(dir.y) * 0.6
	if dir != Vector2.ZERO:
		if side:
			_face = F_SIDE
			_flip = dir.x < 0.0
		else:
			_face = F_FRONT if dir.y > 0.0 else F_BACK
	var frame: int = _face
	var bob: bool = false
	if _hit_t >= 0.0:
		# удар молотом: 4 кадра, на третьем — искры и звук
		var prev: int = int(_hit_t * 10.0)
		_hit_t += delta
		var k: int = int(_hit_t * 10.0)
		if prev < 2 and k >= 2:
			_hammer_fx()
		if k >= 5:
			_hit_t = -1.0
		frame = F_HIT + mini(k, 3)
		_face = F_SIDE
	elif moving and side:
		_walk += delta * (12.0 if running else 8.0)
		frame = (F_RUN if running else F_WALK) + int(_walk) % 4
	elif moving:
		_walk += delta * (12.0 if running else 8.0)
		if _face == F_BACK:
			frame = (F_RUN_UP if running else F_WALK_UP) + int(_walk) % 4
		else:
			frame = (F_RUN_DOWN if running else F_WALK_DOWN) + int(_walk) % 4
	else:
		_walk = 0.0
	if moving:
		_dust_t -= delta
		if running and _dust_t <= 0.0:
			_dust_t = 0.12
			add_child(Debris.burst(p, 2, [Color(0.75, 0.62, 0.45, 0.7)], 10.0, 10.0, 0.4, 0.0, -10.0))
	_player_sprite.frame = frame
	_player_sprite.flip_h = _flip and frame >= F_SIDE and frame < F_WALK_UP
	_animate(_player_sprite, _walk, bob)
	Net.send_state(_player.position, _player_sprite.flip_h, frame + (BOB if bob else 0))
	_t += delta
	for f in _flags:
		f[0].frame = int(_t * 8.0 + f[0].position.x * 0.01) % int(f[1])
	if _clouds != null:
		_clouds.queue_redraw()
	if _fountain != null:
		_fountain.queue_redraw()
	_update_remotes(delta)
	_update_door_prompt()
	_lights.queue_redraw()


# ---------- другие игроки ----------

func _update_remotes(delta: float) -> void:
	for pid in _remotes.keys():
		var gone: bool = not Net.players.has(pid) or Net.players[pid].get("scene", "lobby") != "lobby"
		if gone:
			_remotes[pid]["node"].queue_free()
			_remotes.erase(pid)
	for pid in Net.players.keys():
		var p: Dictionary = Net.players[pid]
		if p.get("scene", "lobby") != "lobby":
			continue
		if not _remotes.has(pid):
			var made: Array = _make_avatar(Pal.CYAN)
			made[0].position = p["pos"]
			get_node("World").add_child(made[0])
			_remotes[pid] = {"node": made[0], "sprite": made[1], "label": made[2]}
		var r: Dictionary = _remotes[pid]
		var n: Node2D = r["node"]
		n.position = n.position.lerp(p["pos"], minf(1.0, delta * 12.0))
		var f: int = int(p["frame"])
		var bob: bool = f >= BOB
		r["walk"] = float(r.get("walk", 0.0)) + delta * 8.0 if bob else 0.0
		r["sprite"].frame = clampi(f % BOB, 0, HERO_FRAMES - 1)
		r["sprite"].flip_h = bool(p["flip"])
		_animate(r["sprite"], r["walk"], bob)
		r["label"].text = "%s #%s" % [p.get("name", "Игрок"), str(p.get("id", "")).left(4)]


## Ходьба вверх/вниз: кадров нет — подпрыгивание и лёгкое покачивание одного кадра.
func _animate(s: Sprite2D, walk: float, moving: bool) -> void:
	if moving:
		s.position.y = -roundf(absf(sin(walk * PI * 0.5)) * 2.0)
		s.rotation = sin(walk * PI * 0.5) * 0.05
	else:
		s.position.y = 0.0
		s.rotation = lerpf(s.rotation, 0.0, 0.3)


# ---------- двери ----------

func _update_door_prompt() -> void:
	_near_door = -1
	if not ui.is_busy():
		for i in range(_doors.size()):
			var d: Dictionary = _doors[i]
			if _player.position.y < float(_info["door_y"]) + 16.0 and _player.position.x > float(d["x0"]) and _player.position.x < float(d["x1"]):
				_near_door = i
	_prompt.visible = _near_door >= 0
	if _near_door >= 0:
		_prompt.text = "[E] %s" % _doors[_near_door]["label"]
		_prompt.position = (_player.position + Vector2(-80, -66)).round()


func _unhandled_input(event: InputEvent) -> void:
	var key: InputEventKey = event as InputEventKey
	if key == null or not key.pressed or key.echo:
		return
	if key.physical_keycode == KEY_ESCAPE:
		if ui.is_busy():
			ui.close_modal()
		else:
			ui.open_settings()
	elif key.physical_keycode == KEY_Q and not ui.is_busy() and _hit_t < 0.0:
		_hit_t = 0.0  # удар молотом (видят и другие игроки)
	elif key.physical_keycode == KEY_E and _near_door >= 0 and not ui.is_busy():
		Audio.play("click")
		match _doors[_near_door]["id"]:
			"story":
				ui.open_story()
			"multiplayer":
				ui.open_multiplayer()
			_:
				ui.toast("%s — скоро!" % _doors[_near_door]["label"])


## Искры и пыль от удара молотом о землю.
func _hammer_fx() -> void:
	var at: Vector2 = _player.position + Vector2(-12.0 if _flip else 12.0, -1.0)
	add_child(Debris.burst(at, 10, [Color("ffd070"), Color("fff2a0"), Color("ff9a30")], 40.0, 60.0, 0.5, 2.0))
	add_child(Debris.burst(at, 6, [Color(0.75, 0.62, 0.45, 0.8)], 25.0, 20.0, 0.6, 0.0, -15.0))
	Audio.play("build")


# ---------- огни ----------

func _draw_lights() -> void:
	var t: float = Time.get_ticks_msec() / 1000.0
	var cols: Dictionary = {"warm": Color(1.0, 0.8, 0.4), "fire": Color(1.0, 0.55, 0.2), "violet": Color(0.75, 0.4, 1.0)}
	var i: int = 0
	for l in _info["lights"]:
		i += 1
		var c: Color = cols.get(l[2], cols["warm"])
		var flick: float = 0.85 + 0.15 * sin(t * (7.0 if l[2] == "fire" else 2.3) + i * 1.7) * (1.0 if l[2] == "fire" else 0.6)
		var at: Vector2 = Vector2(l[0], l[1])
		for k in range(3):
			_lights.draw_circle(at, (12.0 - k * 3.5) * flick, Color(c, 0.07 + k * 0.05))


# ---------- небо и вода ----------

## Облака: слой во всю ширину лобби медленно едет вправо и заворачивается.
func _draw_clouds() -> void:
	var w: float = _size.x
	var h: float = _cloud_tex.get_height() * _sc
	var off: float = fmod(_t * 5.0, w)
	_clouds.draw_texture_rect(_cloud_tex, Rect2(off, 0, w, h), false)
	_clouds.draw_texture_rect(_cloud_tex, Rect2(off - w, 0, w, h), false)


## Фонтан: блики на воде, расходящиеся круги и капли, падающие со струи.
func _draw_fountain() -> void:
	var f: Dictionary = _info["fountain"]
	var c: Vector2 = Vector2(f["center"][0], f["center"][1])
	var r: Vector2 = Vector2(f["radius"][0], f["radius"][1])
	var sp: Vector2 = Vector2(f["spout"][0], f["spout"][1])
	# круги на воде
	for k in range(3):
		var ph: float = fmod(_t * 0.5 + k / 3.0, 1.0)
		var rr: Vector2 = r * (0.35 + 0.6 * ph)
		_fountain.draw_set_transform(c + Vector2(0, 2), 0.0, Vector2(1.0, rr.y / rr.x))
		_fountain.draw_arc(Vector2.ZERO, rr.x, 0.0, TAU, 40, Color(0.85, 0.97, 1.0, 0.35 * (1.0 - ph)), 1.0)
	_fountain.draw_set_transform(Vector2.ZERO)
	# блики: мерцающие пиксели в чаше
	for i in range(22):
		var cycle: float = floorf(_t * 2.0 + i * 0.37)
		var a: float = fmod(sin(i * 12.9898 + cycle * 78.233) * 43758.5453, 1.0)
		var d: float = fmod(sin(i * 4.1414 + cycle * 17.17) * 24634.6345, 1.0)
		var ang: float = absf(a) * TAU
		var rad: float = sqrt(absf(d)) * 0.9
		var p: Vector2 = c + Vector2(cos(ang) * r.x * rad, sin(ang) * r.y * rad)
		var life: float = fmod(_t * 2.0 + i * 0.37, 1.0)
		var al: float = sin(life * PI)
		_fountain.draw_rect(Rect2(p.round(), Vector2(1, 1)), Color(1, 1, 1, 0.8 * al))
	# капли со струи: падают дугами в чашу
	for i in range(14):
		var ph2: float = fmod(_t * 0.9 + i / 14.0, 1.0)
		var dir: float = -1.0 if i % 2 == 0 else 1.0
		var spread: float = 10.0 + float(i % 4) * 4.0
		var pos: Vector2 = sp + Vector2(dir * spread * ph2, -6.0 * ph2 + 34.0 * ph2 * ph2)
		_fountain.draw_rect(Rect2(pos.round(), Vector2(1, 1)), Color(0.8, 0.95, 1.0, 0.85 * (1.0 - ph2 * 0.6)))
