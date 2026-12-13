extends Node2D
## Матч: собирает карту, держит состояние (монеты, жизни, башни, зомби), связывает волны, постройку и HUD,
## отвечает за «сочность»: эффекты попаданий, смерти, тряску, звук.

const SELL_RATIO: float = 0.7
const MAX_DECALS: int = 60
const GOO: Texture2D = preload("res://assets/sprites/decal_goo.png")
const CRATER: Texture2D = preload("res://assets/sprites/decal_crater.png")

@onready var camera: ShakeCamera = $Camera
@onready var map_sprite: Sprite2D = $Map
@onready var decals: Node2D = $Decals
@onready var world: Node2D = $World
@onready var fx: Node2D = $Fx
@onready var build: BuildController = $Build
@onready var waves: WaveManager = $Waves
@onready var hud: Node = $Hud

var map_id: String
var mode: String = "normal"
var mode_info: Dictionary = {}
var map_info: Dictionary
var curve: Curve2D
var path_points: PackedVector2Array = PackedVector2Array()
var path_width: float = 32.0
var blockers: Array = []
var no_build: Array = []  # Rect2
var grid_rows: Array = []  # сетка «нельзя строить»: строки из 0/1
var grid_cell: int = 4
var base_pos: Vector2
var base_sprite: Sprite2D
var base_flag: Sprite2D

var money: int = 0
var lives: int = 0
var max_lives: int = 0
var game_over: bool = false
var enemies: Array = []
var towers: Array = []
var kills_this_match: int = 0
var _rewarded: Dictionary = {}
## Кратеры Бомбарды: [центр, радиус, до какой волны нельзя строить].
var craters: Array = []
## Зажата ли «Зарядка» Лучемёта кнопкой в панели башни.
var charge_button: bool = false
var _auto_wait: float = 0.0
# ---- общий бой (мультиплеер на одном поле) ----
## coop — общий бой; host — этот ПК ведёт бой; remote — игрок, получающий бой от хоста.
var coop: bool = false
var host: bool = false
var remote: bool = false
var _by_nid: Dictionary = {}    # номер зомби -> Enemy
var _towers_by_id: Dictionary = {}  # номер башни -> Tower
var _next_nid: int = 0
var _next_tid: int = 0
var _sync_t: float = 0.0
var _net_lives: int = -1
var ghosts: Dictionary = {}     # игрок -> [id, позиция, вид, время]
var _ghost_node: Node2D
var _base_anim: float = 0.0


func _process(delta: float) -> void:
	_base_anim += delta * 8.0
	base_flag.frame = int(_base_anim) % 6
	_auto_tick(delta)
	if host:
		_sync_t -= delta
		if _sync_t <= 0.0:
			_sync_t = 0.1
			_send_sync()
	if coop:
		_ghost_node.queue_redraw()


## Auto: следующая волна сама, как только поле пусто (первая — через 3 с). Бонус за досрочный вызов не даётся.
func _auto_tick(delta: float) -> void:
	if remote or not Game.auto_waves or game_over or not waves.can_call_next():
		_auto_wait = 0.0
		return
	if waves.current >= 0 and not enemies.is_empty():
		_auto_wait = 0.0
		return
	_auto_wait += delta
	if _auto_wait >= (3.0 if waves.current < 0 else 1.0):
		_auto_wait = 0.0
		waves.call_next(false)


func _ready() -> void:
	map_id = Game.current_map
	mode = Game.current_mode if Data.MODES.has(Game.current_mode) else "normal"
	mode_info = Data.MODES[mode]
	map_info = Data.MAPS[map_id]
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(map_info["data"]))
	curve = Curve2D.new()
	curve.bake_interval = 2.0
	for p in d["path"]:
		var v: Vector2 = Vector2(p[0], p[1])
		path_points.append(v)
		curve.add_point(v)
	path_width = float(d["path_width"])
	blockers = d["blockers"]
	if d.has("grid"):
		grid_rows = d["grid"]["rows"]
		grid_cell = int(d["grid"]["cell"])
	for r in d.get("no_build", []):
		no_build.append(Rect2(r[0], r[1], r[2], r[3]))
	map_sprite.texture = load(map_info["image"])
	map_sprite.centered = false
	map_sprite.scale = Vector2.ONE * float(d.get("map_scale", 1.0))
	var tp: Array = d["tower"]
	base_pos = Vector2(tp[0], tp[1])
	base_sprite = Sprite2D.new()
	base_sprite.texture = Data.sprite("base_tower")  # текстура вдвое детальнее мира
	base_sprite.scale = Vector2(0.5, 0.5)
	base_sprite.offset = Vector2(0, -base_sprite.texture.get_height() / 2.0 + 3.0)
	base_sprite.position = base_pos
	world.add_child(base_sprite)
	# флаг на Башне: отдельный спрайт поверх, 6 кадров волны
	base_flag = Sprite2D.new()
	base_flag.texture = Data.sprite("base_flag")
	base_flag.hframes = 6
	base_flag.offset = base_sprite.offset
	base_sprite.add_child(base_flag)
	money = money_scaled(int(map_info["money"]))
	lives = int(map_info["lives"])
	max_lives = lives
	build.match_ref = self
	build.selection_changed.connect(func(t: Tower) -> void: hud.show_tower(t))
	build.hint.connect(func(text: String, ok: bool) -> void: hud.set_hint(text, ok))
	waves.setup(map_info["waves"])
	waves.endless = mode == "endless"
	waves.spawn.connect(_spawn)
	waves.wave_started.connect(_on_wave_started)
	waves.wave_cleared.connect(_on_wave_cleared)
	waves.all_cleared.connect(func() -> void: _finish(true))
	hud.setup(self)
	Audio.music("battle")
	coop = Net.coop()
	if coop:
		host = Net.is_host()
		remote = not host
		waves.remote = remote
		_ghost_node = Node2D.new()
		_ghost_node.z_index = 140
		_ghost_node.draw.connect(_draw_ghosts)
		add_child(_ghost_node)
		Net.register_match(self)
		hud._update_toggles()
		hud.refresh()


func _exit_tree() -> void:
	Net.unregister_match(self)


# ---------- волны ----------

func wave_reward(index: int) -> int:
	return money_scaled(15 + index * 3)


## Монеты в бою с учётом режима (Hard — меньше), но не меньше 1.
func money_scaled(v: int) -> int:
	return maxi(1, roundi(v * float(mode_info["money"])))


func call_wave() -> void:
	if game_over or not waves.can_call_next():
		Audio.play("deny", 0.0)
		return
	if remote:
		Net.req("wave", [])
		return
	waves.call_next()


func _on_wave_started(index: int, early_bonus: int) -> void:
	if host:
		Net.broadcast("wave", [index, early_bonus])
		return  # хост применит событие вместе со всеми (net_apply)
	_wave_started_fx(index, early_bonus)


func _wave_started_fx(index: int, early_bonus: int) -> void:
	var expired: Array = craters.filter(func(c: Array) -> bool: return index >= int(c[2]))
	for c in expired:
		craters.erase(c)
	if early_bonus > 0:
		add_money(early_bonus, base_pos + Vector2(0, -60))
		hud.toast("Досрочный вызов! +%d серебра" % early_bonus, Pal.SILVER)
	Audio.play("wave", 0.0)
	var has_boss: bool = false
	for g in waves.wave_def(index):
		if Data.ENEMIES[g[0]].get("boss", false):
			has_boss = true
	if has_boss:
		hud.banner("БОСС!", "Rock Golem идёт к Башне", Pal.RED)
		Audio.play("boss", 0.0)
		camera.add_trauma(0.5)
	else:
		hud.banner("Волна %d" % (index + 1), "нескончаемый режим" if waves.endless else "из %d" % waves.total(), Pal.GOLD)
	hud.refresh()
	Net.send_progress(index + 1, lives, 0 if waves.endless else waves.total())


func _on_wave_cleared(index: int) -> void:
	if host and not _rewarded.has(index):
		_m_cleared_sent(index)
		return
	if not _rewarded.has(index):
		_rewarded[index] = true
		var r: int = wave_reward(index)
		add_money(r, base_pos + Vector2(0, -60))
		hud.toast("Волна %d пройдена! +%d серебра" % [index + 1, r], Pal.GREEN)
	hud.refresh()


func _spawn(enemy_id: String, lane: float, wave: int, nid: int = 0, hp_k: float = -1.0) -> void:
	var e: Enemy = Enemy.new()
	world.add_child(e)
	var k: float = hp_k if hp_k > 0.0 else float(mode_info["hp"]) * waves.hp_mult(wave)
	e.setup(enemy_id, curve, lane, k)
	e.wave = wave
	if host:
		_next_nid += 1
		nid = _next_nid
		Net.broadcast("spawn_remote", [nid, enemy_id, lane, wave, k])
	if coop:
		e.net_id = nid
		e.puppet = remote
		_by_nid[nid] = e
	e.died.connect(_on_enemy_died)
	e.reached.connect(_on_enemy_reached)
	e.hurt.connect(_on_enemy_hurt)
	enemies.append(e)


func _forget(e: Enemy) -> void:
	enemies.erase(e)
	waves.enemy_gone(e.wave)


func _on_enemy_hurt(e: Enemy, amount: float) -> void:
	add_fx(FloatText.make(e.aim_point() + Vector2(0, -8), str(amount).trim_suffix(".0"), Color.WHITE, 0.45, 10.0))


func _on_enemy_died(e: Enemy) -> void:
	enemies.erase(e)
	_by_nid.erase(e.net_id)
	if host:
		Net.broadcast("kill", [e.net_id])
	var reward: int = money_scaled(int(e.info["reward"]))
	Game.add_kill(e.id)
	kills_this_match += 1
	var goo: Color = e.info["goo"]
	var ground: Vector2 = e.global_position
	var cols: Array = [goo, goo.darkened(0.35), goo.lightened(0.2), Color("3a4258")]
	if e.flying:
		# шарик лопнул — ошмётки падают с высоты
		var pop_at: Vector2 = e.aim_point() + Vector2(0, -14)
		add_fx(FxRing.make(pop_at, 7.0, Pal.RED, 0.2, false))
		add_fx(Debris.burst(pop_at, 8, [Pal.RED, Color("f8a0a0")], 40.0, 30.0, 0.5, 0.0, 120.0))
		add_fx(Debris.burst(ground, 12, cols, 30.0, 20.0, 1.0, Enemy.FLY_HEIGHT + 8.0))
	else:
		add_fx(Debris.burst(ground, 14 if not e.boss else 40, cols, 45.0 if not e.boss else 70.0, 70.0, 0.9, 6.0))
	add_fx(FxRing.make(e.aim_point(), 8.0 if not e.boss else 22.0, goo.lightened(0.3), 0.25))
	add_decal(GOO, 2, ground + Vector2(0, -1))
	if e.boss:
		camera.add_trauma(0.6)
		Audio.play("die_big", 0.0)
		hud.banner("Босс повержен!", "+%d серебра" % reward, Pal.GREEN)
	else:
		Audio.play("die")
	add_money(reward, e.aim_point())
	Audio.play("coin", 0.05)
	hud.refresh()
	_forget(e)


func _on_enemy_reached(e: Enemy) -> void:
	enemies.erase(e)
	_by_nid.erase(e.net_id)
	var dmg: int = int(e.info["damage"])
	if remote and _net_lives >= 0:
		lives = _net_lives
	else:
		lives = maxi(lives - dmg, 0)
	if host:
		Net.broadcast("reach", [e.net_id, lives])
	add_fx(FxRing.make(base_pos + Vector2(0, -20), 18.0, Pal.RED, 0.35))
	add_fx(Debris.burst(base_pos + Vector2(0, -6), 10, [Color("646878"), Color("9a9eae"), Pal.RED], 50.0, 60.0, 0.8, 18.0))
	add_fx(FloatText.make(base_pos + Vector2(0, -50), "-%d" % dmg, Pal.RED, 0.9, 16.0))
	camera.add_trauma(0.35 + 0.1 * dmg)
	Audio.play("base_hit", 0.05)
	hud.base_hit()
	var tw: Tween = base_sprite.create_tween()
	base_sprite.scale = Vector2(0.56, 0.45)
	tw.tween_property(base_sprite, "scale", Vector2(0.5, 0.5), 0.3).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	hud.refresh()
	Net.send_progress(waves.current + 1, lives, 0 if waves.endless else waves.total())
	if lives <= 0:
		_finish(false)
	else:
		_forget(e)


# ---------- деньги ----------

func add_money(amount: int, at: Vector2 = Vector2(-1, -1)) -> void:
	money += amount
	if at.x >= 0.0:
		add_fx(FloatText.make(at + Vector2(0, -6), "+%d" % amount, Pal.SILVER, 0.8, 16.0))
	hud.money_bump()


# ---------- выбор цели ----------

func _can_hit(e: Enemy, ground: bool, air: bool) -> bool:
	return is_instance_valid(e) and e.is_alive() and ((e.flying and air) or (not e.flying and ground))


func pick_target(at: Vector2, radius: float, ground: bool, air: bool, mode: String = "first") -> Enemy:
	var best: Enemy = null
	var best_score: float = -INF
	for e in enemies:
		if not _can_hit(e, ground, air):
			continue
		var d: float = e.global_position.distance_to(at)
		if d > radius:
			continue
		var score: float = 0.0
		match mode:
			"first": score = e.progress
			"last": score = -e.progress
			"strong": score = e.hp * 1000.0 + e.progress
			"close": score = -d
		if score > best_score:
			best_score = score
			best = e
	return best


func enemies_near(at: Vector2, radius: float, ground: bool, air: bool) -> Array:
	var out: Array = []
	for e in enemies:
		if _can_hit(e, ground, air) and e.global_position.distance_to(at) <= radius:
			out.append(e)
	return out


## Занята ли точка по сетке карты (деревья, камни, обрывы, вода).
func grid_blocked(p: Vector2) -> bool:
	if grid_rows.is_empty():
		return false
	var cx: int = int(p.x) / grid_cell
	var cy: int = int(p.y) / grid_cell
	if cy < 0 or cy >= grid_rows.size() or cx < 0:
		return true
	var row: String = grid_rows[cy]
	return cx >= row.length() or row[cx] == "1"


func dist_to_path(p: Vector2) -> float:
	var best: float = INF
	for i in range(path_points.size() - 1):
		var c: Vector2 = Geometry2D.get_closest_point_to_segment(p, path_points[i], path_points[i + 1])
		best = minf(best, p.distance_to(c))
	return best


# ---------- эффекты ----------

func add_fx(node: Node2D) -> void:
	fx.add_child(node)


func add_decal(tex: Texture2D, frames: int, at: Vector2) -> void:
	var s: Sprite2D = Sprite2D.new()
	s.texture = tex
	s.hframes = frames
	s.frame = randi() % frames
	s.position = at.round()
	s.flip_h = randf() < 0.5
	decals.add_child(s)
	var tw: Tween = s.create_tween()
	tw.tween_interval(8.0)
	tw.tween_property(s, "modulate:a", 0.0, 2.0)
	tw.tween_callback(s.queue_free)
	if decals.get_child_count() > MAX_DECALS:
		decals.get_child(0).queue_free()


func muzzle_flash(tower_id: String, at: Vector2, flipped: bool) -> void:
	var dir: float = -1.0 if flipped else 1.0
	if tower_id == "lipun":
		add_fx(Debris.burst(at, 4, [Color("8fca5c"), Color("5a9a3a")], 18.0, 8.0, 0.35, 0.0, 40.0))
		Audio.play(Data.TOWERS[tower_id]["sfx"])
		return
	if tower_id == "salut":
		add_fx(Debris.burst(at, 6, [Pal.SMOKE, Color(0.85, 0.82, 0.75, 0.7)], 12.0, 6.0, 0.7, 0.0, -25.0))
		add_fx(FxRing.make(at, 4.0, Pal.FIRE, 0.1))
		Audio.play(Data.TOWERS[tower_id]["sfx"])
		return
	if tower_id == "bombard":
		add_fx(FxRing.make(at, 8.0, Pal.FIRE, 0.15))
		add_fx(Debris.burst(at, 12, [Pal.SMOKE, Color(0.7, 0.68, 0.62, 0.8)], 20.0, 30.0, 1.0, 0.0, -30.0))
		camera.add_trauma(0.2)
		Audio.play("bomb_fire", 0.0)
		return
	if tower_id == "cannon":
		add_fx(FxRing.make(at, 5.0, Pal.FIRE, 0.1))
		add_fx(Debris.burst(at, 5, [Pal.SMOKE, Color(0.85, 0.82, 0.75, 0.7)], 14.0, 8.0, 0.6, 0.0, -20.0))
		camera.add_trauma(0.04)
	else:
		add_fx(FxRing.make(at + Vector2(dir * 2.0, 0), 3.0, Pal.FIRE, 0.06))
	Audio.play(Data.TOWERS[tower_id]["sfx"])


func shot_impact(tower_id: String, at: Vector2, ground: Vector2, splash: float) -> void:
	if tower_id == "lipun" or tower_id == "salut":
		return  # свои эффекты: slime_splat и salut_burst
	if tower_id == "cannon":
		var r: float = maxf(splash, 8.0)
		add_fx(FxRing.make(ground + Vector2(0, -3), r, Pal.ORANGE, 0.3))
		add_fx(Debris.burst(ground, 8 if splash <= 0.0 else 16, [Color("8a6440"), Color("6a4a30"), Pal.FIRE], 40.0, 70.0, 0.7, 2.0))
		add_fx(Debris.burst(ground + Vector2(0, -4), 4, [Color(0.6, 0.58, 0.55, 0.7)], 10.0, 6.0, 0.7, 2.0, -25.0))
		add_decal(CRATER, 3, ground + Vector2(0, 1))
		camera.add_trauma(0.08 if splash <= 0.0 else 0.15)
		Audio.play("explode", 0.12, -4.0 if splash <= 0.0 else 0.0)
	else:
		add_fx(FxRing.make(at, 4.0, Color("fff0b0"), 0.15))
		add_fx(Debris.burst(at + Vector2(0, 20), 3, [Pal.FIRE, Color.WHITE], 25.0, 10.0, 0.3, 20.0, 60.0))
		Audio.play("flak")


## Липун: брызги слизи и зелёное пятно.
func slime_splat(at: Vector2, ground: Vector2, radius: float) -> void:
	add_fx(Debris.burst(at, 6, [Color("8fca5c"), Color("5a9a3a"), Color("c8f08a")], 22.0, 14.0, 0.5, 0.0, 60.0))
	if radius > 0.0:
		add_fx(FxRing.make(ground, radius, Color("8fca5c"), 0.3, false))
	Audio.play("slime_hit", 0.1)


## Салютница: разноцветный салют в воздухе.
func salut_burst(at: Vector2, radius: float) -> void:
	var cols: Array = [Pal.GOLD, Pal.CYAN, Pal.RED, Color("c08ae8"), Pal.GREEN]
	var c: Color = cols[randi() % cols.size()]
	add_fx(FxRing.make(at, radius, c, 0.35, false))
	add_fx(Debris.burst(at, 18, [c, c.lightened(0.4), Color.WHITE], 60.0, 20.0, 0.8, 18.0, 50.0))
	camera.add_trauma(0.1)
	Audio.play("rocket_hit", 0.08)


func fire_puddle(at: Vector2, dps: float, time: float, source: Tower) -> void:
	var p: FirePuddle = FirePuddle.new()
	p.position = at.round()
	p.dps = dps
	p.life = time
	p.source = source
	p.match_ref = self
	decals.add_child(p)


func beam_charge_held() -> bool:
	return charge_button or Input.is_physical_key_pressed(KEY_C)


# ---------- Бомбарда ----------

func begin_bomb(t: Tower = null) -> void:
	if t == null:
		for tw in towers:
			if tw.bomb_ready() and is_mine(tw):
				t = tw
				break
		if t == null:
			for tw in towers:
				if tw.kind == "bomb" and is_mine(tw):
					t = tw
	if t == null or t.kind != "bomb" or not is_mine(t):
		return
	if not t.bomb_ready():
		Audio.play("deny", 0.0)
		hud.toast("Бомба перезаряжается: %d с" % ceili(t.bomb_left), Pal.RED)
		return
	build.begin_bomb(t)


func drop_bomb(t: Tower, at: Vector2) -> void:
	if not is_instance_valid(t) or not t.bomb_ready():
		return
	if coop:
		Net.req("bomb", [t.net_id, at])
		return
	_bomb(t, at)


func _bomb(t: Tower, at: Vector2) -> void:
	t.launch_bomb(at)
	var s: Dictionary = t.stats()
	var b: Bomb = Bomb.new()
	b.position = at.round()
	b.damage = float(s["damage"])
	b.radius = float(s["splash"])
	b.source = t
	b.match_ref = self
	add_fx(b)
	hud.refresh()


func bomb_explode(at: Vector2, damage: float, radius: float, source: Tower) -> void:
	for e in enemies_near(at, radius, true, true):
		if e.take_damage(damage) and is_instance_valid(source):
			source.kills += 1  # у игроков (не хоста) урон пустой — его считает хост
	add_fx(FxRing.make(at, radius, Color(1.0, 0.6, 0.3), 0.45, false))
	add_fx(FxRing.make(at + Vector2(0, -6), 24.0, Pal.FIRE, 0.3))
	add_fx(Debris.burst(at, 40, [Color("8a6440"), Color("6a4a30"), Pal.FIRE, Pal.ORANGE], 110.0, 120.0, 1.1, 2.0))
	add_fx(Debris.burst(at + Vector2(0, -8), 14, [Color(0.6, 0.58, 0.55, 0.8), Pal.SMOKE], 30.0, 20.0, 1.4, 4.0, -30.0))
	for i in range(3):
		add_decal(CRATER, 3, at + Vector2(randf_range(-10, 10), randf_range(-4, 4)))
	camera.add_trauma(0.9)
	Audio.play("bomb_boom", 0.0)
	craters.append([at, 20.0, waves.current + 2])


## Сколько таких башен у этого игрока (в общем бою лимит у каждого свой).
func count_towers(id: String) -> int:
	var n: int = 0
	for t in towers:
		if t.id == id and is_mine(t):
			n += 1
	return n


# ---------- постройка ----------

## Поставить башню: одному — сразу, в общем бою — запросом хосту.
func place_tower(id: String, p: Vector2) -> void:
	if coop:
		Net.req("build", [id, p])
		money -= int(Data.tower_level(id, 0)["cost"])  # списываем сразу; если хост откажет — вернём
		hud.refresh()
		return
	build_tower(id, p)


## Своя ли башня (в общем бою чужие нельзя улучшать, продавать, переключать).
func is_mine(t: Tower) -> bool:
	return not coop or t.owner_peer == Net.my_id()


func build_tower(id: String, p: Vector2, owner: int = 0, tid: int = 0, pay: bool = true) -> void:
	var t: Tower = Tower.new()
	t.position = p
	t.owner_peer = owner if coop else 0
	t.net_id = tid
	world.add_child(t)
	t.setup(id, self)
	towers.append(t)
	if tid > 0:
		_towers_by_id[tid] = t
	if pay:
		money -= int(Data.tower_level(id, 0)["cost"])
	add_fx(Debris.burst(p, 12, [Color("c09058"), Color("9a6e42"), Pal.SMOKE], 40.0, 30.0, 0.6, 0.0))
	add_fx(FxRing.make(p, 14.0, Color("e8dcc0"), 0.25, false))
	camera.add_trauma(0.1)
	Audio.play("build")
	hud.refresh()


func upgrade_selected() -> void:
	var t: Tower = build.selected
	if is_instance_valid(t) and not is_mine(t):
		Audio.play("deny", 0.0)
		hud.toast("Это башня игрока %s" % Net.player_name(t.owner_peer), Pal.RED)
		return
	if not is_instance_valid(t) or not t.can_upgrade() or money < t.upgrade_cost():
		Audio.play("deny", 0.0)
		return
	if coop:
		Net.req("upgrade", [t.net_id])
		return
	_upgrade(t, true)


func _upgrade(t: Tower, pay: bool) -> void:
	if pay:
		money -= t.upgrade_cost()
	t.upgrade()
	add_fx(Debris.burst(t.position + Vector2(0, -14), 14, [Pal.GOLD, Color.WHITE, Pal.FIRE], 35.0, 90.0, 0.8, 8.0))
	add_fx(FxRing.make(t.position + Vector2(0, -10), 18.0, Pal.GOLD, 0.35, false))
	Audio.play("upgrade", 0.0)
	hud.refresh()
	hud.show_tower(t)


func sell_selected() -> void:
	var t: Tower = build.selected
	if not is_instance_valid(t):
		return
	if not is_mine(t):
		Audio.play("deny", 0.0)
		hud.toast("Это башня игрока %s" % Net.player_name(t.owner_peer), Pal.RED)
		return
	if coop:
		Net.req("sell", [t.net_id])
		return
	_sell(t, true)


func _sell(t: Tower, pay: bool) -> void:
	var v: int = t.sell_value() if pay else 0
	_towers_by_id.erase(t.net_id)
	if build.selected == t:
		build.select(null)
	towers.erase(t)
	add_fx(Debris.burst(t.position, 14, [Color("646878"), Color("b25e28"), Pal.SMOKE], 45.0, 50.0, 0.7, 4.0))
	if v > 0:
		add_money(v, t.position + Vector2(0, -20))
	t.queue_free()
	Audio.play("sell", 0.0)
	hud.refresh()


func cycle_selected_mode() -> void:
	var t: Tower = build.selected
	if not is_instance_valid(t):
		return
	if not is_mine(t):
		Audio.play("deny", 0.0)
		return
	if coop:
		Net.req("mode", [t.net_id, (t.target_mode + 1) % Data.TARGET_MODES.size()])
		return
	t.cycle_mode()
	hud.show_tower(t)


# ---------- общий бой: события по сети ----------

func _m_cleared_sent(index: int) -> void:
	Net.broadcast("cleared", [index])


## Хост: запрос игрока. Проверяем и рассылаем всем.
func host_request(sender: int, action: String, args: Array) -> void:
	if not host or game_over:
		return
	match action:
		"build":
			var id: String = str(args[0])
			var p: Vector2 = args[1]
			if not Data.TOWERS.has(id) or build.can_place(p, id, false) != "" or not _under_limit(id, sender):
				Net.broadcast("build_denied", [sender, id])
				return
			_next_tid += 1
			Net.broadcast("tower", [_next_tid, sender, id, p])
		"upgrade", "sell", "bomb", "mode":
			var t: Tower = _towers_by_id.get(int(args[0]), null)
			if t == null or t.owner_peer != sender:
				return
			if action == "upgrade" and not t.can_upgrade():
				return
			if action == "bomb" and not t.bomb_ready():
				return
			Net.broadcast(action, args)
		"wave":
			if waves.can_call_next():
				waves.call_next()


func _under_limit(id: String, owner: int) -> bool:
	var lim: int = int(Data.TOWERS[id].get("max", 0))
	if lim <= 0:
		return true
	var n: int = 0
	for t in towers:
		if t.id == id and t.owner_peer == owner:
			n += 1
	return n < lim


## Событие боя (у всех, включая хоста).
func net_apply(action: String, args: Array) -> void:
	match action:
		"spawn_remote":
			if remote:
				_spawn(str(args[1]), float(args[2]), int(args[3]), int(args[0]), float(args[4]))
		"kill":
			if remote and _by_nid.has(int(args[0])):
				_by_nid[int(args[0])].net_die()
		"reach":
			if remote:
				_net_lives = int(args[1])
				if _by_nid.has(int(args[0])):
					_by_nid[int(args[0])].net_reach()
				else:
					lives = _net_lives
					hud.refresh()
		"wave":
			waves.current = maxi(waves.current, int(args[0]))
			_wave_started_fx(int(args[0]), int(args[1]))
		"cleared":
			if not _rewarded.has(int(args[0])):
				_rewarded[int(args[0])] = true
				var r: int = wave_reward(int(args[0]))
				add_money(r, base_pos + Vector2(0, -60))
				hud.toast("Волна %d пройдена! +%d серебра" % [int(args[0]) + 1, r], Pal.GREEN)
				hud.refresh()
		"finish":
			if remote:
				_finish(bool(args[0]))
		"tower":
			var owner: int = int(args[1])
			build_tower(str(args[2]), args[3], owner, int(args[0]), false)
		"build_denied":
			if int(args[0]) == Net.my_id():
				money += int(Data.tower_level(str(args[1]), 0)["cost"])
				hud.toast("Здесь уже нельзя строить", Pal.RED)
				hud.refresh()
		"upgrade":
			var t: Tower = _towers_by_id.get(int(args[0]), null)
			if t != null and t.can_upgrade():
				_upgrade(t, t.owner_peer == Net.my_id())
		"sell":
			var t: Tower = _towers_by_id.get(int(args[0]), null)
			if t != null:
				_sell(t, t.owner_peer == Net.my_id())
		"mode":
			var t: Tower = _towers_by_id.get(int(args[0]), null)
			if t != null:
				t.target_mode = int(args[1]) % Data.TARGET_MODES.size()
				if build.selected == t:
					hud.show_tower(t)
		"bomb":
			var t: Tower = _towers_by_id.get(int(args[0]), null)
			if t != null:
				_bomb(t, args[1])


## Хост: положение зомби и состояние волн.
func _send_sync() -> void:
	var data: PackedFloat32Array = PackedFloat32Array()
	for e in enemies:
		if is_instance_valid(e) and e.is_alive():
			data.append(float(e.net_id))
			data.append(e.progress)
			data.append(e.hp)
	Net.send_sync([waves.current, waves.time_left, waves.spawning(), lives], data)


func net_sync(state: Array, data: PackedFloat32Array) -> void:
	if not remote:
		return
	waves.current = maxi(waves.current, int(state[0]))
	waves.time_left = float(state[1])
	waves.remote_spawning = bool(state[2])
	if int(state[3]) != lives:
		lives = int(state[3])
		hud.refresh()
	for i in range(0, data.size() - 2, 3):
		var e: Enemy = _by_nid.get(int(data[i]), null)
		if e != null and is_instance_valid(e):
			e.net_sync(data[i + 1], data[i + 2])


func net_ghost(peer: int, id: String, pos: Vector2, kind: int) -> void:
	if kind == 0:
		ghosts.erase(peer)
	else:
		ghosts[peer] = [id, pos, kind, Time.get_ticks_msec()]


## «Призраки»: что собираются поставить другие игроки (полупрозрачная башня, радиус, имя).
func _draw_ghosts() -> void:
	var now: int = Time.get_ticks_msec()
	for peer in ghosts.keys():
		var g: Array = ghosts[peer]
		if now - int(g[3]) > 800:
			continue
		var id: String = g[0]
		var p: Vector2 = g[1]
		var col: Color = Color(0.45, 0.85, 1.0)
		if int(g[2]) == 2:
			var r0: float = float(Data.tower_level(id, 0)["splash"])
			_ghost_node.draw_set_transform(p, 0.0, Vector2(1.0, 0.45))
			_ghost_node.draw_arc(Vector2.ZERO, r0, 0.0, TAU, 64, Color(col, 0.8), 1.0)
			_ghost_node.draw_set_transform(Vector2.ZERO)
		else:
			var r: float = float(Data.tower_level(id, 0)["range"])
			_ghost_node.draw_circle(p, r, Color(col, 0.05))
			_ghost_node.draw_arc(p, r, 0.0, TAU, 64, Color(col, 0.5), 1.0)
			var tex: Texture2D = Data.sprite(Data.TOWERS[id]["sprite"])
			var w: float = tex.get_width() / float(Data.tower_levels(id))
			var h: float = tex.get_height()
			_ghost_node.draw_texture_rect_region(tex, Rect2(p.x - roundf(w / 2.0), p.y - h + 3.0, w, h), Rect2(0, 0, w, h), Color(0.7, 0.9, 1.0, 0.55))
		var name: String = Net.player_name(peer)
		_ghost_node.draw_string(Game.font, p + Vector2(-40, -44), name, HORIZONTAL_ALIGNMENT_CENTER, 80, 10, col)


# ---------- ввод ----------

func _unhandled_input(event: InputEvent) -> void:
	if game_over:
		return
	var mb: InputEventMouseButton = event as InputEventMouseButton
	if mb != null and mb.pressed:
		var p: Vector2 = get_global_mouse_position().round()
		if mb.button_index == MOUSE_BUTTON_RIGHT:
			build.cancel()
			build.select(null)
		elif mb.button_index == MOUSE_BUTTON_LEFT:
			if build.bomb_tower != null:
				var bt: Tower = build.bomb_tower
				build.cancel()
				drop_bomb(bt, p)
			elif build.placing != "":
				build.try_place(p)
			else:
				var t: Tower = build.tower_at(p)
				if t != null:
					Audio.play("click")
				build.select(t)
		return
	var key: InputEventKey = event as InputEventKey
	if key == null or not key.pressed or key.echo:
		return
	match key.physical_keycode:
		KEY_Q:
			# отмена: выбранная для постройки башня или выделение
			build.cancel()
			build.select(null)
		KEY_SPACE:
			call_wave()
		KEY_U:
			upgrade_selected()
		KEY_X, KEY_DELETE:
			sell_selected()
		KEY_T:
			cycle_selected_mode()
		KEY_F:
			hud.cycle_speed()
		KEY_B:
			begin_bomb(build.selected if is_instance_valid(build.selected) and build.selected.kind == "bomb" else null)
		KEY_A:
			hud.toggle_auto()
		KEY_1, KEY_2, KEY_3, KEY_4, KEY_5:
			var slot: int = key.physical_keycode - KEY_1
			hud.pick_slot(slot)


# ---------- конец ----------

func leave() -> void:
	get_tree().paused = false
	Engine.time_scale = 1.0
	Game.save()


func _finish(won: bool) -> void:
	if game_over:
		return
	if host:
		Net.broadcast("finish", [won])
	game_over = true
	build.cancel()
	build.select(null)
	Engine.time_scale = 1.0
	var stars: int = 0
	var got: Array = [0, 0, false]  # монеты, кристаллы, первая победа
	var note: String = ""
	if won:
		stars = 3 if lives > Data.STARS_3_HP else (2 if lives > Data.STARS_2_HP else 1)
		got = Game.finish_map(map_id, mode, stars)
		if not bool(got[2]):
			note = "Повторная победа: %d%% награды" % roundi(float(Data.REPEAT_SHARE.get(mode, 0.25)) * 100.0)
		Audio.play("victory", 0.0)
		_fireworks()
	else:
		Game.save()
		Audio.play("defeat", 0.0)
		camera.add_trauma(1.0)
		add_fx(Debris.burst(base_pos + Vector2(0, -10), 50, [Color("646878"), Color("9a9eae"), Color("3a3c48"), Pal.ORANGE], 80.0, 110.0, 1.6, 20.0))
		base_sprite.modulate = Color(0.45, 0.45, 0.5)
		for e in enemies:
			if is_instance_valid(e):
				e.set_process(false)
	await get_tree().create_timer(1.1).timeout
	if mode == "endless":
		var r: Array = Game.finish_endless(map_id, waves.cleared_count())
		got = [r[0], 0]
		note = "Пройдено волн: %d · рекорд: %d%s" % [waves.cleared_count(), r[1], " — новый!" if r[2] else ""]
	elif not won:
		got = [Game.match_coins(false, 0, waves.current + 1), 0]
	hud.show_result(won, stars, int(got[0]), int(got[1]), note)


func _fireworks() -> void:
	for i in range(6):
		var at: Vector2 = Vector2(randf_range(120, 520), randf_range(70, 220))
		var c: Color = [Pal.GOLD, Pal.CYAN, Pal.GREEN, Pal.RED, Color("c08ae8")][i % 5]
		add_fx(FxRing.make(at, 26.0, c, 0.6, false))
		add_fx(Debris.burst(at, 24, [c, c.lightened(0.4), Color.WHITE], 90.0, 40.0, 1.2, 40.0, 60.0))
		await get_tree().create_timer(0.18).timeout
