extends Node
## Автолоад Game: прогресс игрока, сохранение, настройки, тема интерфейса, переходы между сценами.

signal changed

const SAVE_PATH: String = "user://save.cfg"
const HOTBAR_SIZE: int = 5

var crystals: int = 0
## Монеты — покупка башен в Магазине (в бою свои монеты на постройку).
var coins: int = 100
var owned: Dictionary = {}
var hotbar: Array = []
var kills: Dictionary = {}
var map_stars: Dictionary = {}
var codes_used: Dictionary = {}
var current_map: String = "beginning"
## Режим боя: normal — монеты за победу; hard — больше HP, меньше монет в бою, за победу кристаллы;
## endless — волны без конца, пока Башня не падёт.
var current_mode: String = "normal"
## Лучший результат в нескончаемом режиме: карта -> волн пройдено.
var endless_best: Dictionary = {}
## Общий бой в мультиплеере (одно поле на всех).
var mp_match: bool = false
var persist: bool = true
# настройки
var sfx_on: bool = true
var music_on: bool = true
var auto_waves: bool = false
# свёрнуты ли в лобби левое меню и панель башен
var ui_left_hidden: bool = false
var ui_bar_hidden: bool = false
# профиль: постоянный ID и имя (видно другим игрокам в лобби)
var player_id: String = ""
var player_name: String = ""

var theme: Theme
var font: FontFile


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_reset()
	load_save()
	if player_id == "":
		player_id = Crypto.new().generate_random_bytes(4).hex_encode().to_upper()
		save()
	_build_theme()
	get_tree().root.theme = theme


func _unhandled_input(event: InputEvent) -> void:
	var key: InputEventKey = event as InputEventKey
	if key != null and key.pressed and not key.echo and key.physical_keycode == KEY_F11:
		toggle_fullscreen()


func toggle_fullscreen() -> void:
	var full: bool = DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)


func _reset() -> void:
	crystals = 0
	coins = 100
	owned = {}
	for id in Data.START_TOWERS:
		owned[id] = true
	hotbar = ["cannon", "aa", "", "", ""]
	kills = {}
	map_stars = {}
	endless_best = {}
	codes_used = {}


# ---------- прогресс ----------

func add_coins(amount: int) -> void:
	coins += amount
	save()
	changed.emit()


## Купить башню за монеты. Ответ: [успех, текст].
func buy_tower(id: String) -> Array:
	if owned.has(id):
		return [false, "Уже есть"]
	var price: int = int(Data.TOWERS[id].get("price", 0))
	var price_c: int = int(Data.TOWERS[id].get("price_crystals", 0))
	if coins < price:
		return [false, "Не хватает монет: нужно %d" % price]
	if crystals < price_c:
		return [false, "Не хватает кристаллов: нужно %d" % price_c]
	coins -= price
	crystals -= price_c
	owned[id] = true
	var free: int = hotbar.find("")
	if free >= 0:
		hotbar[free] = id
	save()
	changed.emit()
	return [true, "Куплено: %s!" % Data.TOWERS[id]["name"]]


## Монеты за поражение (обычный и Hard): по 3 за каждую дошедшую волну.
func match_coins(won: bool, stars: int, waves_reached: int) -> int:
	var c: int = 3 * maxi(waves_reached, 0)
	coins += c
	save()
	changed.emit()
	return c


func add_crystals(amount: int) -> void:
	crystals += amount
	save()
	changed.emit()


func equip_toggle(id: String) -> bool:
	var at: int = hotbar.find(id)
	if at >= 0:
		hotbar[at] = ""
	else:
		var free: int = hotbar.find("")
		if free < 0 or not owned.has(id):
			return false
		hotbar[free] = id
	save()
	changed.emit()
	return true


func unequip_slot(slot: int) -> void:
	hotbar[slot] = ""
	save()
	changed.emit()


func equipped() -> Array:
	return hotbar.filter(func(id: String) -> bool: return id != "")


func add_kill(enemy_id: String) -> void:
	kills[enemy_id] = int(kills.get(enemy_id, 0)) + 1


## Ключ звёзд: карта в обычном режиме — "beginning", в Hard — "beginning:hard".
func stars_of(map_id: String, mode: String = "normal") -> int:
	return int(map_stars.get(map_id if mode == "normal" else map_id + ":" + mode, 0))


## Награда за победу: [монеты, кристаллы]. Обычный режим — золотые монеты, Hard — голубые кристаллы.
## Сколько дадут: полная награда карты × звёзды / 3 (меньше звёзд — меньше награда).
## Первая победа в этом режиме — всё, повторные — 25% (Hard — 30%).
func finish_map(map_id: String, mode: String, stars: int) -> Array:
	var key: String = map_id if mode == "normal" else map_id + ":" + mode
	var first: bool = not map_stars.has(key)
	var full: int = int(Data.MAPS[map_id]["coins" if mode == "normal" else "crystals"])
	var reward: int = roundi(full * stars / 3.0)
	if not first:
		reward = maxi(1, roundi(reward * float(Data.REPEAT_SHARE.get(mode, 0.25))))
	map_stars[key] = maxi(int(map_stars.get(key, 0)), stars)
	if mode == "hard":
		crystals += reward
	else:
		coins += reward
	save()
	changed.emit()
	return [reward if mode != "hard" else 0, reward if mode == "hard" else 0, first]


## Нескончаемый режим: 4 монеты за каждую пройденную волну, рекорд по карте. Ответ: [монеты, рекорд, новый ли].
func finish_endless(map_id: String, cleared: int) -> Array:
	var c: int = 4 * maxi(cleared, 0)
	coins += c
	var best: int = int(endless_best.get(map_id, 0))
	var record: bool = cleared > best
	if record:
		endless_best[map_id] = cleared
	save()
	changed.emit()
	return [c, maxi(best, cleared), record]


## Ответ: [успех, текст].
func redeem(raw: String) -> Array:
	var code: String = raw.strip_edges().to_upper()
	if code == Data.DEV_CODE:
		if not OS.has_feature("editor"):
			return [false, "Неизвестный код"]
		add_crystals(1000)
		return [true, "+1000 кристаллов (dev)"]
	if not Data.CODES.has(code):
		return [false, "Неизвестный код"]
	if codes_used.has(code):
		return [false, "Этот код уже использован"]
	codes_used[code] = true
	add_crystals(int(Data.CODES[code]))
	return [true, "+%d кристаллов!" % int(Data.CODES[code])]


## Имя: 3–16 символов, буквы/цифры/пробел/_/-. Возвращает текст ошибки или "".
func check_name(raw: String) -> String:
	var n: String = raw.strip_edges()
	if n.length() < 3:
		return "Минимум 3 символа"
	if n.length() > 16:
		return "Максимум 16 символов"
	var re: RegEx = RegEx.new()
	re.compile("^[\\p{L}0-9 _\\-]+$")
	if re.search(n) == null:
		return "Только буквы, цифры, пробел, _ и -"
	return ""


func set_player_name(raw: String) -> void:
	player_name = raw.strip_edges()
	save()
	changed.emit()


func set_sfx(on: bool) -> void:
	sfx_on = on
	save()


func set_music(on: bool) -> void:
	music_on = on
	Audio.refresh_music()
	save()


# ---------- сохранение ----------

func save() -> void:
	if not persist:
		return
	var cfg: ConfigFile = ConfigFile.new()
	cfg.set_value("p", "crystals", crystals)
	cfg.set_value("p", "coins", coins)
	cfg.set_value("p", "owned", owned.keys())
	cfg.set_value("p", "hotbar", hotbar)
	cfg.set_value("p", "kills", kills)
	cfg.set_value("p", "map_stars", map_stars)
	cfg.set_value("p", "endless_best", endless_best)
	cfg.set_value("p", "codes", codes_used.keys())
	cfg.set_value("s", "sfx", sfx_on)
	cfg.set_value("s", "music", music_on)
	cfg.set_value("s", "auto", auto_waves)
	cfg.set_value("s", "ui_left_hidden", ui_left_hidden)
	cfg.set_value("s", "ui_bar_hidden", ui_bar_hidden)
	cfg.set_value("profile", "id", player_id)
	cfg.set_value("profile", "name", player_name)
	cfg.save(SAVE_PATH)


func load_save() -> void:
	var cfg: ConfigFile = ConfigFile.new()
	if cfg.load(SAVE_PATH) != OK:
		return
	crystals = int(cfg.get_value("p", "crystals", 0))
	coins = int(cfg.get_value("p", "coins", 100))
	for id in cfg.get_value("p", "owned", []):
		if Data.TOWERS.has(id):
			owned[id] = true
	var hb: Array = cfg.get_value("p", "hotbar", hotbar)
	for i in range(HOTBAR_SIZE):
		hotbar[i] = str(hb[i]) if i < hb.size() and Data.TOWERS.has(str(hb[i])) else ""
	kills = cfg.get_value("p", "kills", {})
	map_stars = cfg.get_value("p", "map_stars", {})
	endless_best = cfg.get_value("p", "endless_best", {})
	for c in cfg.get_value("p", "codes", []):
		codes_used[c] = true
	sfx_on = bool(cfg.get_value("s", "sfx", true))
	music_on = bool(cfg.get_value("s", "music", true))
	auto_waves = bool(cfg.get_value("s", "auto", false))
	ui_left_hidden = bool(cfg.get_value("s", "ui_left_hidden", false))
	ui_bar_hidden = bool(cfg.get_value("s", "ui_bar_hidden", false))
	player_id = str(cfg.get_value("profile", "id", ""))
	player_name = str(cfg.get_value("profile", "name", ""))


# ---------- сцены ----------

func go_lobby() -> void:
	get_tree().paused = false
	Engine.time_scale = 1.0
	get_tree().change_scene_to_file("res://scenes/lobby.tscn")


func start_map(map_id: String, mode: String = "normal", mp: bool = false) -> bool:
	if equipped().is_empty():
		return false
	current_map = map_id
	current_mode = mode
	mp_match = mp
	get_tree().paused = false
	Engine.time_scale = 1.0
	get_tree().change_scene_to_file("res://scenes/match.tscn")
	return true


# ---------- тема ----------

func _font(base: String) -> FontFile:
	var latin: FontFile = load("res://assets/fonts/tiny5-latin-%s-normal.woff2" % base)
	var cyr: FontFile = load("res://assets/fonts/tiny5-cyrillic-%s-normal.woff2" % base)
	for f in [latin, cyr]:
		f.antialiasing = TextServer.FONT_ANTIALIASING_NONE
		f.hinting = TextServer.HINTING_NONE
		f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	latin.fallbacks = [cyr]
	return latin


## 9-slice рамка из пиксельной картинки assets/ui/<name>.png.
func tex_box(name: String, edge: int = 4, pad: int = 4) -> StyleBoxTexture:
	var sb: StyleBoxTexture = StyleBoxTexture.new()
	sb.texture = load("res://assets/ui/%s.png" % name)
	sb.set_texture_margin_all(edge)
	sb.set_content_margin_all(pad)
	sb.axis_stretch_horizontal = StyleBoxTexture.AXIS_STRETCH_MODE_STRETCH
	sb.axis_stretch_vertical = StyleBoxTexture.AXIS_STRETCH_MODE_STRETCH
	return sb


func _build_theme() -> void:
	font = _font("400")
	theme = Theme.new()
	theme.default_font = font
	theme.default_font_size = 10
	for type in ["Button", "Label", "LineEdit", "TooltipLabel", "RichTextLabel", "CheckBox"]:
		theme.set_font("font", type, font)
		theme.set_font_size("font_size", type, 10)
	ThemeDB.fallback_font = font
	ThemeDB.fallback_font_size = 10
	theme.set_stylebox("normal", "Button", tex_box("btn", 4, 5))
	theme.set_stylebox("hover", "Button", tex_box("btn_hover", 4, 5))
	theme.set_stylebox("pressed", "Button", tex_box("btn_down", 4, 5))
	theme.set_stylebox("disabled", "Button", tex_box("btn_off", 4, 5))
	theme.set_stylebox("focus", "Button", StyleBoxEmpty.new())
	theme.set_constant("h_separation", "Button", 3)
	theme.set_constant("outline_size", "Button", 3)
	theme.set_color("font_outline_color", "Button", Pal.INK)
	theme.set_type_variation("Slot", "Button")
	theme.set_stylebox("normal", "Slot", tex_box("slot", 4, 2))
	theme.set_stylebox("hover", "Slot", tex_box("slot_hover", 4, 2))
	theme.set_stylebox("pressed", "Slot", tex_box("slot_hover", 4, 2))
	theme.set_stylebox("disabled", "Slot", tex_box("slot", 4, 2))
	theme.set_stylebox("focus", "Slot", StyleBoxEmpty.new())
	theme.set_type_variation("GoButton", "Button")
	theme.set_stylebox("normal", "GoButton", tex_box("btn_green", 4, 5))
	theme.set_stylebox("hover", "GoButton", tex_box("btn_green_hover", 4, 5))
	theme.set_stylebox("pressed", "GoButton", tex_box("btn_down", 4, 5))
	theme.set_stylebox("disabled", "GoButton", tex_box("btn_off", 4, 5))
	theme.set_type_variation("InnerPanel", "PanelContainer")
	theme.set_stylebox("panel", "InnerPanel", tex_box("panel_inner", 4, 4))
	theme.set_color("font_color", "Button", Pal.TEXT)
	theme.set_color("font_hover_color", "Button", Color.WHITE)
	theme.set_color("font_pressed_color", "Button", Pal.TEXT)
	theme.set_color("font_disabled_color", "Button", Pal.TEXT_DIM)
	theme.set_stylebox("panel", "PanelContainer", tex_box("panel", 6, 8))
	theme.set_stylebox("panel", "Panel", tex_box("panel", 6, 8))
	theme.set_color("font_color", "Label", Pal.TEXT)
	theme.set_stylebox("normal", "LineEdit", tex_box("slot", 4, 4))
	theme.set_stylebox("focus", "LineEdit", tex_box("slot_hover", 4, 4))
	theme.set_color("font_color", "LineEdit", Pal.TEXT)
	theme.set_stylebox("panel", "TooltipPanel", tex_box("panel_inner", 4, 4))
	theme.set_color("font_color", "TooltipLabel", Pal.TEXT)
	var sep: StyleBoxLine = StyleBoxLine.new()
	sep.color = Color("1a1a22")
	sep.thickness = 1
	theme.set_stylebox("separator", "HSeparator", sep)
