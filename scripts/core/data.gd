class_name Data
## Все игровые цифры в одном месте: зомби, башни, карты, волны, коды.
## Мир в пикселях экрана 640×360: скорости в пикс/с, дальности в пикселях.

const ENEMIES: Dictionary = {
	"green": {"name": "Basic Green", "hp": 4.0, "speed": 32.0, "reward": 3, "damage": 1, "flying": false,
		"sprite": "zombie_green", "goo": Color("6a9a3a"), "desc": "Обычный зелёный зомби."},
	"fast": {"name": "Basic Fast Green", "hp": 3.0, "speed": 49.0, "reward": 3, "damage": 1, "flying": false,
		"sprite": "zombie_fast", "goo": Color("6a9a3a"), "desc": "Хилый, но бегает в 1,5 раза быстрее."},
	"rock": {"name": "Basic Rock", "hp": 16.0, "speed": 18.0, "reward": 8, "damage": 2, "flying": false,
		"sprite": "zombie_rock", "goo": Color("878070"), "desc": "Каменная шкура: 16 HP, ходит вдвое медленнее."},
	"golem": {"name": "Rock Golem", "hp": 95.0, "speed": 12.0, "reward": 40, "damage": 5, "flying": false,
		"sprite": "zombie_golem", "goo": Color("878070"), "boss": true, "desc": "Огромная ожившая скала. Босс."},
	"green_fly": {"name": "Basic Flying Green", "hp": 4.0, "speed": 32.0, "reward": 4, "damage": 1, "flying": true,
		"sprite": "zombie_green_fly", "goo": Color("6a9a3a"), "desc": "Зелёный зомби на красном шарике. Летает."},
	"rock_fly": {"name": "Basic Rock Flying", "hp": 16.0, "speed": 18.0, "reward": 10, "damage": 2, "flying": true,
		"sprite": "zombie_rock_fly", "goo": Color("878070"), "desc": "Каменный зомби на двух шариках. Летает."},
}
const ENEMY_ORDER: Array = ["green", "fast", "rock", "green_fly", "rock_fly", "golem"]

const TOWERS: Dictionary = {
	"cannon": {"name": "Пушка", "ground": true, "air": false, "sprite": "tower_cannon", "shot": "shot_cannon",
		"price": 0, "shot_speed": 170.0, "lob": true, "sfx": "shot_cannon", "desc": "Стреляет ядрами по наземным зомби.",
		"muzzle": Vector2(12, -24),
		"levels": [
			{"cost": 50, "damage": 1.0, "cooldown": 0.8, "range": 66.0, "splash": 0.0},
			{"cost": 70, "damage": 2.0, "cooldown": 0.9, "range": 72.0, "splash": 0.0},
			{"cost": 120, "damage": 3.0, "cooldown": 0.8, "range": 78.0, "splash": 13.0},
		]},
	"aa": {"name": "ПВО", "ground": false, "air": true, "sprite": "tower_aa", "shot": "shot_aa",
		"price": 0, "shot_speed": 260.0, "lob": false, "sfx": "shot_aa", "desc": "Сбивает летающих зомби. По земле не стреляет.",
		"muzzle": Vector2(12, -30),
		"levels": [
			{"cost": 60, "damage": 1.0, "cooldown": 0.55, "range": 84.0, "splash": 0.0},
			{"cost": 80, "damage": 2.0, "cooldown": 0.55, "range": 90.0, "splash": 0.0},
			{"cost": 140, "damage": 3.0, "cooldown": 0.45, "range": 96.0, "splash": 0.0},
		]},
}
const TOWER_ORDER: Array = ["cannon", "aa"]
const START_TOWERS: Array = ["cannon", "aa"]

## Режимы выбора цели башней.
const TARGET_MODES: Array = ["first", "strong", "close", "last"]
const TARGET_NAMES: Dictionary = {"first": "Первый", "strong": "Сильный", "close": "Ближний", "last": "Последний"}

const MAPS: Dictionary = {
	"beginning": {"name": "Beginning", "desc": "Зелёный холм. Первая встреча с зомби.",
		"image": "res://assets/maps/beginning.png", "data": "res://assets/maps/beginning.json",
		"money": 150, "lives": 20, "crystals": 30,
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
}
const MAP_ORDER: Array = ["beginning"]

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
	return frame_icon(ENEMIES[id]["sprite"], 2)


static func tower_icon(id: String, level: int = 0) -> Texture2D:
	return frame_icon(TOWERS[id]["sprite"], 3, level)
