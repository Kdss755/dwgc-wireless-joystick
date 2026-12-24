extends Node2D
## 《矢量核心》垂直切片主循环：90 秒计时、刷怪、弹反裁决、慢动作、过载清屏、结算与重开。

enum State { MENU, PLAY, RESULT }

const ENEMY_SCRIPT := preload("res://scripts/enemy.gd")

const ROUND_TIME := 90.0
const MAX_ENEMIES := 16
const PLAYER_START := Vector2(640.0, 380.0)
const SFX_NAMES := ["parry", "whiff", "hit", "dash", "kill", "overdrive", "ui"]

@onready var world: Node2D = $World
@onready var arena: Node2D = $World/Arena
@onready var player: Node2D = $World/Player
@onready var fx: Node2D = $World/Fx
@onready var hud: Control = $HUDLayer/HUD

var state: int = State.MENU
var time_left := ROUND_TIME
var score := 0.0
var kills := 0
var parries := 0
var combo := 0
var max_combo := 0
var comboTimer := 0.0
var overdrive := 0.0
var overdrive_used := false
var result_title := ""
var enemies: Array = []

var _spawn_timer := 0.5
var slowmo := 0.0
var _shake := 0.0
var _result_lock := 0.0
var _rand := RandomNumberGenerator.new()
var _streams: Dictionary = {}
var _players: Array[AudioStreamPlayer] = []
var _sfx_cursor := 0

func _ready() -> void:
	_rand.randomize()
	arena.z_index = 0
	player.z_index = 2
	fx.z_index = 3
	player.whiffed.connect(_on_whiffed)
	player.died.connect(_on_player_died)
	player.reset(PLAYER_START)
	player.visible = false
	hud.main = self
	hud.debug_visible = false
	Engine.time_scale = 1.0
	_setup_audio()

func _process(delta: float) -> void:
	var real_dt := delta / maxf(Engine.time_scale, 0.0001)

	if InputHub.map_pressed:
		hud.toggle_panel()
		play_sfx("ui", 1.0, -8.0)
	if InputHub.debug_pressed:
		hud.debug_visible = not hud.debug_visible
		play_sfx("ui", 1.4, -10.0)

	# 映射面板打开时冻结玩法，但保留面板与叠加层刷新。
	if hud.panel_open:
		Engine.time_scale = 1.0
		world.position = Vector2.ZERO
		return

	_shake = maxf(0.0, _shake - 42.0 * real_dt)
	world.position = Vector2(_rand.randf_range(-_shake, _shake), _rand.randf_range(-_shake, _shake))

	match state:
		State.MENU:
			_tick_menu(real_dt)
		State.PLAY:
			_tick_play(delta, real_dt)
		State.RESULT:
			_tick_result(real_dt)

func _tick_menu(real_dt: float) -> void:
	var aim := Vector2.RIGHT.rotated(Time.get_ticks_msec() / 2600.0)
	player.tick(real_dt, Vector2.ZERO, aim)
	if InputHub.start_pressed:
		start_round()

func _tick_play(delta: float, real_dt: float) -> void:
	if slowmo > 0.0:
		slowmo = maxf(0.0, slowmo - real_dt)
		Engine.time_scale = 0.28 if slowmo > 0.0 else 1.0
	else:
		Engine.time_scale = 1.0

	if InputHub.restart_pressed:
		restart()
		return

	time_left = maxf(0.0, time_left - real_dt)
	score += 4.0 * real_dt
	if time_left <= 0.0:
		_finish_round("TIME UP")
		return

	# —— 进攻输入 ——
	if InputHub.parry_pressed and player.try_parry():
		fx.ring(player.position, 16.0, 42.0, 0.18, Color(1, 1, 1, 0.6), 2.0)
		play_sfx("ui", 1.6, -9.0)
	if InputHub.dash_pressed and player.try_dash(InputHub.move):
		play_sfx("dash", _rand.randf_range(0.95, 1.1))
		fx.burst(player.position, Color(0.31, 0.89, 0.76), 8, 200.0)
		_shake = maxf(_shake, 2.0)

	var aim := InputHub.get_aim_vector(player.position)
	player.tick(delta, InputHub.move, aim)

	# —— 连杀衰减 ——
	if combo > 0:
		comboTimer -= real_dt
		if comboTimer <= 0.0:
			combo = 0
	if not overdrive_used and overdrive > 0.0 and comboTimer <= 0.0:
		overdrive = maxf(0.0, overdrive - 0.05 * real_dt)

	# —— 刷怪：时间越往后越密 ——
	var progress := clampf(1.0 - time_left / ROUND_TIME, 0.0, 1.0)
	_spawn_timer -= delta
	if _spawn_timer <= 0.0 and enemies.size() < MAX_ENEMIES:
		_spawn_enemy(progress)
		_spawn_timer = lerpf(1.75, 0.55, progress) * _rand.randf_range(0.85, 1.15)

	# —— 敌人与软碰撞 ——
	for e in enemies.duplicate():
		if is_instance_valid(e) and e.alive:
			e.tick(delta, enemies)
	if state != State.PLAY:
		return
	for e in enemies:
		if not is_instance_valid(e) or not e.alive:
			continue
		var d: Vector2 = player.position - e.position
		var l := d.length()
		var min_d := 28.0
		if l > 0.01 and l < min_d:
			var push := d.normalized() * (min_d - l) * 0.5
			player.position += push
			e.position -= push

	# —— 过载冲击波：由外向内扫过敌人 ——
	if fx.shockwave_active():
		var radius: float = fx.shockwave_radius()
		var center: Vector2 = fx.shockwave_center()
		for e in enemies.duplicate():
			if is_instance_valid(e) and e.alive and e.position.distance_to(center) <= radius:
				_kill_enemy(e, false)

func _tick_result(real_dt: float) -> void:
	player.tick(real_dt, Vector2.ZERO, Vector2.ZERO)
	_result_lock = maxf(0.0, _result_lock - real_dt)
	if _result_lock <= 0.0 and (InputHub.restart_pressed or InputHub.start_pressed):
		restart()

func start_round() -> void:
	for e in enemies.duplicate():
		if is_instance_valid(e):
			e.queue_free()
	enemies.clear()
	player.reset(PLAYER_START)
	player.visible = true
	time_left = ROUND_TIME
	score = 0.0
	kills = 0
	parries = 0
	combo = 0
	max_combo = 0
	comboTimer = 0.0
	overdrive = 0.0
	overdrive_used = false
	_spawn_timer = 0.35
	slowmo = 0.0
	_result_lock = 0.0
	Engine.time_scale = 1.0
	fx.clear_all()
	state = State.PLAY
	hud.flash(Color(0.55, 0.95, 0.88), 0.5)
	play_sfx("ui", 1.2, -4.0)

func restart() -> void:
	Engine.time_scale = 1.0
	get_tree().reload_current_scene()

func _spawn_enemy(progress: float) -> void:
	var pos := Vector2.ZERO
	match _rand.randi_range(0, 3):
		0:
			pos = Vector2(_rand.randf_range(60.0, 1220.0), 58.0)
		1:
			pos = Vector2(_rand.randf_range(60.0, 1220.0), 662.0)
		2:
			pos = Vector2(58.0, _rand.randf_range(60.0, 660.0))
		3:
			pos = Vector2(1222.0, _rand.randf_range(60.0, 660.0))
	if pos.distance_to(player.position) < 240.0:
		pos = pos.lerp(Vector2(640.0, 360.0), 0.35)
	spawn_enemy_at(pos, _rand.randf_range(82.0, 100.0) + progress * 38.0, lerpf(0.54, 0.40, progress))

## 供测试/演示直接摆敌人。
func spawn_enemy_at(pos: Vector2, speed := 95.0, windup := 0.5) -> Node:
	var e := ENEMY_SCRIPT.new()
	e.setup(player, speed, windup)
	e.position = pos
	e.z_index = 1
	world.add_child(e)
	e.strike.connect(_on_enemy_strike)
	enemies.append(e)
	fx.ring(pos, 6.0, 34.0, 0.45, Color(1.0, 0.35, 0.45, 0.55), 2.0)
	return e

func _on_enemy_strike(enemy: Node) -> void:
	if state != State.PLAY or enemy == null or not is_instance_valid(enemy) or not enemy.alive:
		return
	var dist: float = player.position.distance_to(enemy.position)
	if dist > 72.0:
		return
	if player.parry_window > 0.0:
		_resolve_parry(enemy)
		return
	if player.invuln > 0.0:
		fx.popup(player.position + Vector2(0.0, -34.0), "DODGE", Color(0.68, 0.84, 0.95), 13)
		return
	if player.take_hit(enemy.position):
		play_sfx("hit", _rand.randf_range(0.9, 1.05))
		hud.flash(Color(1.0, 0.22, 0.30), 0.8)
		_shake = maxf(_shake, 10.0)
		combo = 0
		comboTimer = 0.0
		fx.burst(player.position, Color(1.0, 0.3, 0.4), 14, 280.0)

func _resolve_parry(enemy: Node) -> void:
	player.confirm_parry()
	parries += 1
	var gain := _kill_enemy(enemy, true)
	fx.ring(player.position, 20.0, 100.0, 0.35, Color(1, 1, 1, 0.8), 3.0)
	fx.popup(player.position + Vector2(0.0, -40.0), "PARRY +%d" % gain, Color(0.85, 1.0, 0.96), 18)
	slowmo = 0.32
	Engine.time_scale = 0.28
	play_sfx("parry")
	_shake = maxf(_shake, 4.0)
	hud.flash(Color(1, 1, 1), 0.7)

func _kill_enemy(enemy: Node, by_parry: bool) -> int:
	if enemy == null or not is_instance_valid(enemy) or not enemy.alive:
		return 0
	enemy.alive = false
	kills += 1
	combo += 1
	max_combo = maxi(max_combo, combo)
	comboTimer = 3.5
	var gain := int(round((150.0 if by_parry else 80.0) * _combo_mult()))
	score += gain
	fx.burst(enemy.position, Color(1.0, 0.38, 0.48), 12, 300.0)
	if not by_parry:
		play_sfx("kill", _rand.randf_range(0.9, 1.15), -4.0)
	enemies.erase(enemy)
	enemy.queue_free()
	_add_overdrive(0.15 if by_parry else 0.08)
	return gain

func _add_overdrive(amount: float) -> void:
	if overdrive_used or state != State.PLAY:
		return
	overdrive = clampf(overdrive + amount, 0.0, 1.0)
	if overdrive >= 0.999:
		_trigger_overdrive()

func _trigger_overdrive() -> void:
	overdrive_used = true
	overdrive = 0.0
	fx.shockwave(player.position, 1040.0, 0.72, Color(0.78, 0.49, 1.0))
	fx.popup(player.position + Vector2(0.0, -78.0), "OVERDRIVE", Color(0.88, 0.74, 1.0), 30)
	play_sfx("overdrive")
	_shake = maxf(_shake, 11.0)
	hud.flash(Color(0.62, 0.42, 1.0), 0.9)

func _finish_round(reason: String) -> void:
	if state != State.PLAY:
		return
	state = State.RESULT
	result_title = reason
	Engine.time_scale = 1.0
	slowmo = 0.0
	score += player.health * 100.0
	combo = 0
	_result_lock = 0.6
	play_sfx("ui", 0.8, -3.0)

func _on_whiffed() -> void:
	fx.popup(player.position + Vector2(0.0, -34.0), "WHIFF", Color(1.0, 0.55, 0.5), 14)
	play_sfx("whiff")
	_shake = maxf(_shake, 2.0)

func _on_player_died() -> void:
	_finish_round("CORE BREACH")

func _combo_mult() -> float:
	return 1.0 + minf(float(combo), 20.0) * 0.1

func _setup_audio() -> void:
	for sfx_name in SFX_NAMES:
		var path := "res://assets/audio/%s.wav" % sfx_name
		if ResourceLoader.exists(path):
			_streams[sfx_name] = load(path)
	for i in 8:
		var p := AudioStreamPlayer.new()
		add_child(p)
		_players.append(p)

func play_sfx(sfx_name: String, pitch := 1.0, volume_db := 0.0) -> void:
	if not _streams.has(sfx_name) or _players.is_empty():
		return
	var p := _players[_sfx_cursor]
	_sfx_cursor = (_sfx_cursor + 1) % _players.size()
	p.stream = _streams[sfx_name]
	p.pitch_scale = pitch
	p.volume_db = volume_db
	p.play()
