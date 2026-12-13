extends Node
## Автолоад Net: общее лобби по локальной сети (или виртуальной, например Radmin VPN).
## Один игрок «создаёт лобби» (ENet-сервер), остальные находят его автоматически
## (широковещательные пакеты UDP) или подключаются по IP. Все видят друг друга в ангаре:
## имя, ID, позицию, анимацию. Связь «все со всеми» идёт через сервер (server relay Godot).

signal players_changed
signal lobbies_changed
signal status_changed
## Хост выбрал карту / запустил бой для всех.
signal map_changed

const PORT: int = 24680
const DISCOVERY_PORT: int = 24681
const SEND_RATE: float = 1.0 / 15.0
const MAX_PLAYERS: int = 16

## peer_id -> {id, name, pos, flip, frame, scene}
var players: Dictionary = {}
## ip -> {name, count, seen}
var lobbies: Dictionary = {}
var status: String = "Офлайн"
var hosting: bool = false
var scene: String = "lobby"
## Карта, которую выбрал хост для общего боя.
var mp_map: String = "beginning"
## Общий бой: матч на этом ПК (получает события) и события, пришедшие до его загрузки.
var match_node: Node = null
var _pending: Array = []

var _listen: PacketPeerUDP = PacketPeerUDP.new()
var _beacon: PacketPeerUDP = PacketPeerUDP.new()
var _beacon_t: float = 0.0
var _send_t: float = 0.0
var _last_sent: Array = []


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	multiplayer.peer_connected.connect(_on_peer_connected)
	multiplayer.peer_disconnected.connect(_on_peer_disconnected)
	multiplayer.connected_to_server.connect(_on_connected)
	multiplayer.connection_failed.connect(_on_failed)
	multiplayer.server_disconnected.connect(_on_server_gone)
	# слушаем объявления лобби (если порт занят другой копией игры на этом ПК — не страшно)
	_listen.bind(DISCOVERY_PORT)


func online() -> bool:
	var p: MultiplayerPeer = multiplayer.multiplayer_peer
	return p != null and not (p is OfflineMultiplayerPeer) \
		and p.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED


func connecting() -> bool:
	var p: MultiplayerPeer = multiplayer.multiplayer_peer
	return p != null and not (p is OfflineMultiplayerPeer) \
		and p.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTING


func _set_status(t: String) -> void:
	status = t
	status_changed.emit()


## IPv4-адреса этого компьютера (их называют друзьям для подключения по IP).
func local_ips() -> Array:
	var out: Array = []
	for a in IP.get_local_addresses():
		if a.count(".") == 3 and not a.begins_with("127.") and not a.begins_with("169.254."):
			out.append(a)
	return out


func host() -> void:
	leave(false)
	var peer: ENetMultiplayerPeer = ENetMultiplayerPeer.new()
	var err: int = peer.create_server(PORT, MAX_PLAYERS)
	if err != OK:
		_set_status("Не удалось создать лобби (порт %d занят?)" % PORT)
		return
	multiplayer.multiplayer_peer = peer
	hosting = true
	_beacon.set_broadcast_enabled(true)
	_set_status("Вы создали лобби. Ваш IP: %s" % ", ".join(local_ips()))
	players_changed.emit()


func join(ip: String) -> void:
	ip = ip.strip_edges()
	if not ip.is_valid_ip_address():
		_set_status("Неверный IP: %s" % ip)
		return
	leave(false)
	var peer: ENetMultiplayerPeer = ENetMultiplayerPeer.new()
	var err: int = peer.create_client(ip, PORT)
	if err != OK:
		_set_status("Не удалось подключиться к %s" % ip)
		return
	multiplayer.multiplayer_peer = peer
	_set_status("Подключение к %s…" % ip)


func leave(say: bool = true) -> void:
	if multiplayer.multiplayer_peer != null and not (multiplayer.multiplayer_peer is OfflineMultiplayerPeer):
		multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	hosting = false
	players.clear()
	_last_sent = []
	if say:
		_set_status("Офлайн")
	players_changed.emit()


# ---------- события сети ----------

func _on_connected() -> void:
	_set_status("Вы в лобби")


func _on_failed() -> void:
	leave(false)
	_set_status("Не удалось подключиться")


func _on_server_gone() -> void:
	leave(false)
	_set_status("Хост закрыл лобби")
	if Game.mp_match and match_node != null:
		Game.go_lobby()


func _on_peer_connected(id: int) -> void:
	# знакомимся с новым игроком
	_hello.rpc_id(id, Game.player_id, Game.player_name, scene)
	if multiplayer.is_server():
		_map.rpc_id(id, mp_map)
	_last_sent = []


func _on_peer_disconnected(id: int) -> void:
	players.erase(id)
	players_changed.emit()


## Сообщить всем новое имя (после переименования).
func announce() -> void:
	if online():
		_hello.rpc(Game.player_id, Game.player_name, scene)


## Лобби/матч: чужие аватары видны только тем, кто тоже в лобби.
func set_scene(s: String) -> void:
	scene = s
	if online():
		_scene.rpc(s)


## Своё положение в лобби (вызывается каждый кадр, отправка 15 раз в секунду и только при изменениях).
func send_state(pos: Vector2, flip: bool, frame: int) -> void:
	if not online():
		return
	_send_t -= get_process_delta_time()
	if _send_t > 0.0:
		return
	_send_t = SEND_RATE
	var st: Array = [pos.round(), flip, frame]
	if st == _last_sent:
		return
	_last_sent = st
	_state.rpc(pos, flip, frame)


@rpc("any_peer", "call_remote", "reliable")
func _hello(pid: String, pname: String, pscene: String) -> void:
	var from: int = multiplayer.get_remote_sender_id()
	var p: Dictionary = players.get(from, {"pos": Vector2(320, 250), "flip": false, "frame": 0})
	p["id"] = pid.left(16)
	p["name"] = pname.left(16) if pname.strip_edges() != "" else "Игрок"
	p["scene"] = pscene
	players[from] = p
	players_changed.emit()


@rpc("any_peer", "call_remote", "reliable")
func _scene(s: String) -> void:
	var from: int = multiplayer.get_remote_sender_id()
	if players.has(from):
		players[from]["scene"] = s
		players_changed.emit()


@rpc("any_peer", "call_remote", "unreliable_ordered")
func _state(pos: Vector2, flip: bool, frame: int) -> void:
	var from: int = multiplayer.get_remote_sender_id()
	if not players.has(from):
		return
	var p: Dictionary = players[from]
	p["pos"] = Vector2(clampf(pos.x, 0, 2000), clampf(pos.y, 0, 1200))
	p["flip"] = flip
	p["frame"] = clampi(frame, 0, 63)  # кадр героя (+32 — покачивается)


# ---------- общий бой: карту выбирает хост ----------

func is_host() -> bool:
	return online() and multiplayer.is_server()


## Хост меняет карту — все в лобби видят выбор.
func choose_map(map_id: String) -> void:
	if not is_host() or not Data.MAPS.has(map_id):
		return
	mp_map = map_id
	map_changed.emit()
	_map.rpc(map_id)


## Хост запускает бой: у всех открывается выбранная карта, волны идут одинаково.
func start_for_all() -> void:
	if not is_host():
		return
	_start.rpc(mp_map)
	_begin(mp_map)


@rpc("authority", "call_remote", "reliable")
func _map(map_id: String) -> void:
	if Data.MAPS.has(map_id):
		mp_map = map_id
		map_changed.emit()


@rpc("authority", "call_remote", "reliable")
func _start(map_id: String) -> void:
	if Data.MAPS.has(map_id):
		mp_map = map_id
		_begin(map_id)


func _begin(map_id: String) -> void:
	_pending.clear()
	match_node = null
	if not Game.start_map(map_id, "normal", true):
		# без надетых башен — ставим стартовые, чтобы не выпасть из общего боя
		for id in Data.START_TOWERS:
			Game.equip_toggle(id)
		Game.start_map(map_id, "normal", true)


# ---------- общий бой на одном поле ----------
# Хост ведёт бой целиком: волны, зомби, урон, жизни. Остальные получают события (_m) и положение зомби (_s).
# Действия игроков (постройка, улучшение, продажа, режим цели, бомба, вызов волны) идут запросом хосту (_r):
# хост проверяет (чужие башни трогать нельзя) и рассылает всем. «Призраки» постройки (_g) видны всем.

func coop() -> bool:
	return online() and Game.mp_match


func my_id() -> int:
	return multiplayer.get_unique_id() if online() else 0


func player_name(peer: int) -> String:
	if peer == my_id():
		return Game.player_name
	return str(players.get(peer, {}).get("name", "Игрок"))


func register_match(n: Node) -> void:
	match_node = n
	for item in _pending:
		n.callv(item[0], item[1])
	_pending.clear()


func unregister_match(n: Node) -> void:
	if match_node == n:
		match_node = null


func _to_match(method: String, args: Array) -> void:
	if match_node != null and is_instance_valid(match_node):
		match_node.callv(method, args)
	else:
		_pending.append([method, args])


## Хост: событие всем (и себе).
func broadcast(action: String, args: Array) -> void:
	if is_host():
		_m.rpc(action, args)
	_to_match("net_apply", [action, args])


@rpc("authority", "call_remote", "reliable")
func _m(action: String, args: Array) -> void:
	_to_match("net_apply", [action, args])


## Запрос действия у хоста.
func req(action: String, args: Array) -> void:
	if is_host():
		_to_match("host_request", [my_id(), action, args])
	else:
		_r.rpc_id(1, action, args)


@rpc("any_peer", "call_remote", "reliable")
func _r(action: String, args: Array) -> void:
	if multiplayer.is_server():
		_to_match("host_request", [multiplayer.get_remote_sender_id(), action, args])


## Хост: положение и здоровье зомби, состояние волн — 10 раз в секунду.
func send_sync(state: Array, data: PackedFloat32Array) -> void:
	_s.rpc(state, data)


@rpc("authority", "call_remote", "unreliable_ordered")
func _s(state: Array, data: PackedFloat32Array) -> void:
	if match_node != null and is_instance_valid(match_node):
		match_node.net_sync(state, data)


## «Призрак» постройки: kind 0 — нет, 1 — башня id, 2 — прицел бомбы.
func send_ghost(id: String, pos: Vector2, kind: int) -> void:
	if online():
		_g.rpc(id, pos, kind)


@rpc("any_peer", "call_remote", "unreliable_ordered")
func _g(id: String, pos: Vector2, kind: int) -> void:
	if match_node != null and is_instance_valid(match_node) and Data.TOWERS.has(id):
		match_node.net_ghost(multiplayer.get_remote_sender_id(), id, pos, clampi(kind, 0, 2))


## Прогресс в бою (волна, жизни) — союзники видят его в углу экрана.
func send_progress(wave: int, lives: int, total: int) -> void:
	if online():
		_progress.rpc(wave, lives, total)


@rpc("any_peer", "call_remote", "reliable")
func _progress(wave: int, lives: int, total: int) -> void:
	var from: int = multiplayer.get_remote_sender_id()
	if players.has(from):
		players[from]["prog"] = [clampi(wave, 0, 99), clampi(lives, 0, 999), clampi(total, 0, 99)]
		players_changed.emit()


# ---------- поиск лобби в сети ----------

func _process(delta: float) -> void:
	var now: float = Time.get_ticks_msec() / 1000.0
	var changed_l: bool = false
	while _listen.get_available_packet_count() > 0:
		var pkt: PackedByteArray = _listen.get_packet()
		var ip: String = _listen.get_packet_ip()
		var d: Variant = JSON.parse_string(pkt.get_string_from_utf8())
		if d is Dictionary and d.get("game", "") == "zombie_td":
			if not lobbies.has(ip):
				changed_l = true
			lobbies[ip] = {"name": str(d.get("name", "?")).left(16), "count": int(d.get("count", 1)), "seen": now}
	for ip in lobbies.keys():
		if now - float(lobbies[ip]["seen"]) > 4.0:
			lobbies.erase(ip)
			changed_l = true
	if changed_l:
		lobbies_changed.emit()
	if hosting:
		_beacon_t -= delta
		if _beacon_t <= 0.0:
			_beacon_t = 1.0
			_broadcast()


func _broadcast() -> void:
	var msg: PackedByteArray = JSON.stringify({"game": "zombie_td", "name": Game.player_name,
		"count": players.size() + 1}).to_utf8_buffer()
	# общий адрес + широковещательный адрес каждой сети (у Radmin VPN это 26.255.255.255)
	var targets: Array = ["255.255.255.255"]
	for ip in local_ips():
		var parts: PackedStringArray = ip.split(".")
		if parts[0] == "26":
			targets.append("26.255.255.255")
		else:
			targets.append("%s.%s.%s.255" % [parts[0], parts[1], parts[2]])
	for t in targets:
		_beacon.set_dest_address(t, DISCOVERY_PORT)
		_beacon.put_packet(msg)
