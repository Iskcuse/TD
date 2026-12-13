class_name Data
## Все игровые цифры в одном месте: зомби, башни, карты, волны, коды.
## Мир в пикселях экрана 640×360: скорости в пикс/с, дальности в пикселях.

const ENEMIES: Dictionary = {
	"green": {"name": "Basic Green", "hp": 4.0, "speed": 32.0, "reward": 3, "damage": 5, "flying": false,
		"sprite": "zombie_green", "goo": Color("6a9a3a"), "desc": "Обычный зелёный зомби."},
	"fast": {"name": "Basic Fast Green", "hp": 3.0, "speed": 49.0, "reward": 3, "damage": 5, "flying": false,
		"sprite": "zombie_fast", "goo": Color("6a9a3a"), "desc": "Хилый, но бегает в 1,5 раза быстрее."},
	"rock": {"name": "Basic Rock", "hp": 16.0, "speed": 18.0, "reward": 8, "damage": 10, "flying": false,
		"sprite": "zombie_rock", "goo": Color("878070"), "desc": "Каменная шкура: 16 HP, ходит вдвое медленнее."},
	"golem": {"name": "Rock Golem", "hp": 95.0, "speed": 12.0, "reward": 40, "damage": 25, "flying": false,
		"sprite": "zombie_golem", "goo": Color("878070"), "boss": true, "desc": "Огромная ожившая скала. Босс."},
	"green_fly": {"name": "Basic Flying Green", "hp": 4.0, "speed": 32.0, "reward": 4, "damage": 5, "flying": true,
		"sprite": "zombie_green_fly", "goo": Color("6a9a3a"), "desc": "Зелёный зомби на красном шарике. Летает."},
	"rock_fly": {"name": "Basic Rock Flying", "hp": 16.0, "speed": 18.0, "reward": 10, "damage": 10, "flying": true,
		"sprite": "zombie_rock_fly", "goo": Color("878070"), "desc": "Каменный зомби на двух шариках. Летает."},
}
## Кадров ходьбы в листе зомби (tools/zombies2.py).
const ENEMY_FRAMES: int = 4
const ENEMY_ORDER: Array = ["green", "fast", "rock", "green_fly", "rock_fly", "golem"]

## Классы башен (как в BeaconDefense): секции в Магазине и Инвентаре, цвет рамки слота.
const TIERS: Array = [
	{"id": "starter", "name": "Starter", "hint": "простые и надёжные", "color": Color(0.62, 0.8, 0.5)},
	{"id": "elementary", "name": "Elementary", "hint": "узкие помощники", "color": Color(0.55, 0.75, 0.95)},
	{"id": "intermediate", "name": "Intermediate", "hint": "сильны в связке", "color": Color(0.95, 0.75, 0.4)},
	{"id": "advanced", "name": "Advanced", "hint": "самые универсальные и мощные", "color": Color(0.95, 0.5, 0.45)},
	{"id": "exclusive", "name": "Exclusive", "hint": "особые башни с ручным управлением", "color": Color(0.8, 0.55, 0.95)},
]

## Башни. kind: "shot" — снаряд, "beam" — луч (Лучемёт), "bomb" — бомба вручную (Бомбарда).
## air_from / ground_from — с какого уровня (0 — первый) башня начинает бить воздух / землю.
## max — сколько можно поставить за бой (0 — без ограничения).
## Доп. поля уровня: slow (доля замедления), slow_time, slow_radius — Липун;
## rear (радиус салюта), rear_mult, puddle (урон/с огненной лужи), puddle_time, stun — Салютница;
## fire_time / reload — заряд Лучемёта; damage у Лучемёта — урон в секунду, splash — радиус лампы.
const TOWERS: Dictionary = {
	"cannon": {"name": "Пушка", "tier": "starter", "kind": "shot", "ground": true, "air": false, "sprite": "tower_cannon", "shot": "shot_cannon",
		"price": 0, "shot_speed": 170.0, "lob": true, "sfx": "shot_cannon", "desc": "Стреляет ядрами по наземным зомби.",
		"muzzle": Vector2(12, -24),
		"levels": [
			{"cost": 50, "damage": 1.0, "cooldown": 0.8, "range": 66.0, "splash": 0.0},
			{"cost": 70, "damage": 2.0, "cooldown": 0.9, "range": 72.0, "splash": 0.0},
			{"cost": 120, "damage": 3.0, "cooldown": 0.8, "range": 78.0, "splash": 13.0},
		]},
	"aa": {"name": "Зенитница", "tier": "starter", "kind": "shot", "ground": false, "air": true, "sprite": "tower_aa", "shot": "shot_aa",
		"price": 0, "shot_speed": 260.0, "lob": false, "sfx": "shot_aa", "desc": "Сбивает летающих зомби. По земле не стреляет.",
		"muzzle": Vector2(12, -30),
		"levels": [
			{"cost": 60, "damage": 1.0, "cooldown": 0.55, "range": 84.0, "splash": 0.0},
			{"cost": 80, "damage": 2.0, "cooldown": 0.55, "range": 90.0, "splash": 0.0},
			{"cost": 140, "damage": 3.0, "cooldown": 0.45, "range": 96.0, "splash": 0.0},
		]},
	"lipun": {"name": "Липун", "tier": "advanced", "kind": "shot", "ground": true, "air": false, "air_from": 2, "max": 6,
		"sprite": "tower_lipun", "shot": "shot_slime", "shot_frames": 8, "price": 100, "shot_speed": 220.0, "lob": false,
		"sfx": "shot_slime", "hit_sfx": "slime_hit", "muzzle": Vector2(8, -24), "tint": Color(0.56, 0.86, 0.36),
		"desc": "Плюётся липкой слизью: каждое попадание замедляет цель. С 3-го уровня бьёт и летающих, а слизь растекается и замедляет врагов рядом (урон по соседям не идёт). Не больше 6.",
		"levels": [
			{"cost": 50, "damage": 1.5, "cooldown": 1.0, "range": 70.0, "splash": 0.0, "slow": 0.1, "slow_time": 1.5},
			{"cost": 65, "damage": 2.5, "cooldown": 0.8, "range": 75.0, "splash": 0.0, "slow": 0.1, "slow_time": 1.5},
			{"cost": 135, "damage": 4.5, "cooldown": 0.7, "range": 80.0, "splash": 0.0, "slow": 0.2, "slow_time": 1.5, "slow_radius": 10.0},
			{"cost": 265, "damage": 9.0, "cooldown": 0.6, "range": 90.0, "splash": 0.0, "slow": 0.25, "slow_time": 1.5, "slow_radius": 15.0},
		]},
	"salut": {"name": "Салютница", "tier": "advanced", "kind": "shot", "ground": false, "air": true, "ground_from": 2, "max": 2,
		"sprite": "tower_salut", "shot": "shot_rocket", "shot_dirs": 8, "price": 150, "shot_speed": 150.0, "lob": false,
		"sfx": "shot_rocket", "hit_sfx": "rocket_hit", "muzzle": Vector2(12, -24),
		"desc": "Запускает ракету-фейерверк. Позади цели взрывается салют: искры бьют и землю, и воздух (50% урона). Со 2-го уровня оставляет огненную лужу, с 3-го целится и в наземных, на 4-м оглушает на 1 с. Не больше 2.",
		"levels": [
			{"cost": 135, "damage": 10.0, "cooldown": 3.0, "range": 50.0, "splash": 0.0, "rear": 15.0, "rear_mult": 0.5},
			{"cost": 165, "damage": 20.0, "cooldown": 3.0, "range": 60.0, "splash": 0.0, "rear": 20.0, "rear_mult": 0.5, "puddle": 1.7, "puddle_time": 3.0},
			{"cost": 200, "damage": 30.0, "cooldown": 3.0, "range": 70.0, "splash": 0.0, "rear": 25.0, "rear_mult": 0.5, "puddle": 1.7, "puddle_time": 3.0},
			{"cost": 235, "damage": 47.0, "cooldown": 4.0, "range": 80.0, "splash": 0.0, "rear": 25.0, "rear_mult": 0.5, "puddle": 1.7, "puddle_time": 3.0, "stun": 1.0},
		]},
	"beamer": {"name": "Лучемёт", "tier": "advanced", "kind": "beam", "ground": true, "air": true, "max": 1,
		"sprite": "tower_beamer", "shot": "", "price": 250, "price_crystals": 50, "shot_speed": 0.0, "lob": false, "sfx": "beam",
		"muzzle": Vector2(6, -25),
		"desc": "Непрерывный луч света по земле и воздуху. Вокруг цели загорается лампа: остальные враги в круге получают 50% урона луча. Заряд тратится при стрельбе, потом перезарядка. Зажмите C или «Зарядка» — перезарядка вдвое быстрее. Только один.",
		"levels": [
			{"cost": 200, "damage": 8.0, "cooldown": 0.1, "range": 125.0, "splash": 10.0, "fire_time": 5.0, "reload": 10.0},
			{"cost": 265, "damage": 13.0, "cooldown": 0.1, "range": 125.0, "splash": 15.0, "fire_time": 6.0, "reload": 10.0},
			{"cost": 335, "damage": 20.0, "cooldown": 0.1, "range": 130.0, "splash": 20.0, "fire_time": 7.0, "reload": 10.0},
			{"cost": 500, "damage": 25.0, "cooldown": 0.1, "range": 140.0, "splash": 25.0, "fire_time": 7.0, "reload": 10.0},
		]},
	"bombard": {"name": "Бомбарда", "tier": "exclusive", "kind": "bomb", "ground": true, "air": true,
		"sprite": "tower_bombard", "shot": "", "price": 400, "price_crystals": 100, "shot_speed": 0.0, "lob": false, "sfx": "bomb_fire",
		"muzzle": Vector2(10, -23),
		"desc": "Не стреляет сама: выберите башню и нажмите «Бомба» или B, затем укажите место на карте. Бомба бьёт всех в радиусе (земля и воздух) и оставляет кратер на 2 волны, где нельзя строить. Перезарядка 45 с.",
		"levels": [
			{"cost": 500, "damage": 50.0, "cooldown": 45.0, "range": 0.0, "splash": 80.0},
			{"cost": 665, "damage": 83.0, "cooldown": 45.0, "range": 0.0, "splash": 100.0},
		]},
}
const TOWER_ORDER: Array = ["cannon", "aa", "lipun", "salut", "beamer", "bombard"]
const START_TOWERS: Array = ["cannon", "aa"]

## Режимы выбора цели башней.
const TARGET_MODES: Array = ["first", "strong", "close", "last"]
const TARGET_NAMES: Dictionary = {"first": "Первый", "strong": "Сильный", "close": "Ближний", "last": "Последний"}

const MAPS: Dictionary = {
	"beginning": {"name": "Beginning", "desc": "Зелёный холм. Первая встреча с зомби.",
		"image": "res://assets/maps/beginning.png", "data": "res://assets/maps/beginning.json",
		"money": 150, "lives": 100, "coins": 60, "crystals": 30,
		## Группа: [зомби, сколько, интервал в секундах]
		"waves": [
			[["green", 6, 1.2]],
			[["green", 8, 1.0], ["fast", 2, 0.8]],
			[["green", 6, 0.9], ["fast", 5, 0.7]],
			[["green", 8, 0.9], ["green_fly", 3, 1.2]],
			[["rock", 4, 1.6], ["green", 6, 0.8]],
			[["fast", 10, 0.6], ["green_fly", 4, 1.0]],
			[["rock", 6, 1.3], ["green", 8, 0.7], ["green_fly", 3, 1.0]],
			[["rock_fly", 2, 2.0], ["rock", 6, 1.2], ["fast", 8, 0.5]],
			[["green", 10, 0.6], ["fast", 6, 0.5], ["rock_fly", 4, 1.5], ["green_fly", 5, 0.8]],
			[["golem", 1, 1.0], ["rock", 8, 1.0], ["green_fly", 6, 0.8], ["fast", 8, 0.5]],
		]},
	"river": {"name": "River", "desc": "Петли дороги и мост через ручей.",
		"image": "res://assets/maps/river.png", "data": "res://assets/maps/river.json",
		"money": 150, "lives": 100, "coins": 90, "crystals": 45,
		"waves": [
			[["green", 8, 1.0]],
			[["green", 8, 0.9], ["fast", 4, 0.7]],
			[["fast", 8, 0.6], ["green_fly", 3, 1.0]],
			[["rock", 4, 1.4], ["green", 8, 0.8]],
			[["green_fly", 6, 0.8], ["fast", 8, 0.5]],
			[["rock", 6, 1.2], ["fast", 6, 0.5], ["rock_fly", 2, 1.8]],
			[["green", 12, 0.5], ["rock", 6, 1.0], ["green_fly", 5, 0.8]],
			[["golem", 1, 1.0], ["rock", 6, 1.0], ["fast", 8, 0.5]],
			[["rock_fly", 4, 1.4], ["rock", 8, 0.9], ["green_fly", 6, 0.7]],
			[["fast", 14, 0.4], ["rock", 8, 0.9], ["rock_fly", 4, 1.2]],
			[["golem", 2, 4.0], ["rock", 8, 0.8], ["green_fly", 8, 0.6]],
			[["golem", 3, 3.0], ["rock_fly", 6, 1.0], ["rock", 10, 0.7], ["fast", 10, 0.4]],
		]},
	"meadow": {"name": "Meadow", "desc": "Самая длинная змейка. Големы идут толпой.",
		"image": "res://assets/maps/meadow.png", "data": "res://assets/maps/meadow.json",
		"money": 150, "lives": 100, "coins": 120, "crystals": 60,
		"waves": [
			[["green", 10, 0.9]],
			[["green", 8, 0.8], ["fast", 6, 0.6]],
			[["fast", 10, 0.5], ["green_fly", 4, 0.9]],
			[["rock", 6, 1.2], ["green", 10, 0.7]],
			[["green_fly", 8, 0.7], ["fast", 10, 0.45]],
			[["rock", 8, 1.0], ["fast", 8, 0.45], ["rock_fly", 3, 1.5]],
			[["golem", 1, 1.0], ["green", 14, 0.45], ["green_fly", 6, 0.7]],
			[["rock", 10, 0.8], ["rock_fly", 4, 1.2], ["fast", 10, 0.4]],
			[["golem", 2, 3.5], ["rock", 8, 0.8], ["green_fly", 8, 0.6]],
			[["fast", 18, 0.35], ["rock_fly", 6, 1.0], ["rock", 8, 0.8]],
			[["golem", 3, 3.0], ["rock", 10, 0.7], ["green_fly", 10, 0.5]],
			[["rock_fly", 8, 0.9], ["fast", 16, 0.35], ["rock", 12, 0.6]],
			[["golem", 4, 2.5], ["rock_fly", 8, 0.8], ["rock", 12, 0.6]],
			[["golem", 5, 2.0], ["rock_fly", 10, 0.7], ["rock", 14, 0.5], ["fast", 16, 0.3]],
		]},
}
const MAP_ORDER: Array = ["beginning", "river", "meadow"]

## Звёзды за победу по оставшимся HP Башни (из 100): больше 84 — три, больше 49 — две, иначе одна.
const STARS_3_HP: int = 84
const STARS_2_HP: int = 49
## Повторная победа: доля награды (обычный режим / Hard).
const REPEAT_SHARE: Dictionary = {"normal": 0.25, "hard": 0.3}

## Режимы боя. hp — множитель здоровья зомби, money — множитель монет в бою (старт, награды за зомби и волны).
## Hard и нескончаемый открываются после победы на карте в обычном режиме.
const MODES: Dictionary = {
	"normal": {"name": "Обычный", "hp": 1.0, "money": 1.0},
	"hard": {"name": "Hard", "hp": 1.6, "money": 0.8},
	"endless": {"name": "Нескончаемый", "hp": 1.0, "money": 1.0},
}
## Нескончаемый режим: после волн карты они повторяются по кругу — зомби больше и крепче с каждой волной.
const ENDLESS_HP_STEP: float = 0.12    # +12% здоровья за каждую волну сверх списка
const ENDLESS_COUNT_STEP: float = 0.3  # +30% зомби за каждый новый круг

## Коды в магазине: код -> кристаллы (каждый один раз).
const CODES: Dictionary = {"67": 67, "68": 68, "69": 69}
const DEV_CODE: String = "DEV1000"


static func tower_level(id: String, level: int) -> Dictionary:
	return TOWERS[id]["levels"][level]


static func sprite(name: String) -> Texture2D:
	return load("res://assets/sprites/%s.png" % name)


static func ui_tex(name: String) -> Texture2D:
	return load("res://assets/ui/%s.png" % name)


## Кадр листа спрайтов (для иконок).
static func frame_icon(name: String, frames: int, frame: int = 0) -> Texture2D:
	var tex: Texture2D = sprite(name)
	var atlas: AtlasTexture = AtlasTexture.new()
	atlas.atlas = tex
	var w: float = tex.get_width() / float(frames)
	atlas.region = Rect2(w * frame, 0, w, tex.get_height())
	return atlas


static func enemy_icon(id: String) -> Texture2D:
	return frame_icon(ENEMIES[id]["sprite"], ENEMY_FRAMES)


static func tower_icon(id: String, level: int = 0) -> Texture2D:
	return frame_icon(TOWERS[id]["sprite"], tower_levels(id), level)


static func tower_levels(id: String) -> int:
	return TOWERS[id]["levels"].size()


static func tier(id: String) -> Dictionary:
	var tid: String = TOWERS[id].get("tier", "starter")
	for t in TIERS:
		if t["id"] == tid:
			return t
	return TIERS[0]


static func towers_of_tier(tier_id: String) -> Array:
	return TOWER_ORDER.filter(func(id: String) -> bool: return TOWERS[id].get("tier", "starter") == tier_id)


static func hits_air(id: String, level: int) -> bool:
	var t: Dictionary = TOWERS[id]
	return bool(t["air"]) or (int(t.get("air_from", -1)) >= 0 and level >= int(t.get("air_from", -1)))


static func hits_ground(id: String, level: int) -> bool:
	var t: Dictionary = TOWERS[id]
	return bool(t["ground"]) or (int(t.get("ground_from", -1)) >= 0 and level >= int(t.get("ground_from", -1)))


## «земля», «воздух», «земля и воздух» + «(воздух с ур. 3)».
static func targets_text(id: String, level: int = 0) -> String:
	var g: bool = hits_ground(id, level)
	var a: bool = hits_air(id, level)
	var s: String = "земля и воздух" if g and a else ("воздух" if a else "земля")
	var t: Dictionary = TOWERS[id]
	if not a and int(t.get("air_from", -1)) >= 0:
		s += " (воздух с ур. %d)" % (int(t["air_from"]) + 1)
	if not g and int(t.get("ground_from", -1)) >= 0:
		s += " (земля с ур. %d)" % (int(t["ground_from"]) + 1)
	return s
