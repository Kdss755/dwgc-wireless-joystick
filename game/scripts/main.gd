extends Node2D
## 《矢量核心》完整一局：
##   ACT I   0–30 s   固定波次，14 s 集结、15 s 首次过载
##   ACT II  30 s     精英登场（3 选 1 词缀），击杀掉武器升级
##   ACT III 60 s     Boss（弹反破三层盾 → 核心雨 → 输出窗口）
## 3 把武器 + 随机起始武器、3 条场次规则 3 选 1、本地最高分三星、
## 10 Hz 降级保护（大幅输入连续 3 次间隔 > 50 ms 自动暂停，恢复后 3-2-1 继续）。

enum State { MENU, CHOICE, PLAY, PAUSED, RESULT }

const ENEMY_SCRIPT := preload("res://scripts/enemy.gd")
const BOSS_SCRIPT := preload("res://scripts/boss.gd")
const WEAPONS := preload("res://scripts/weapons.gd")
const MODS := preload("res://scripts/mods.gd")
const WAVES := preload("res://scripts/wave_table.gd")

const ROUND_TIME := 90.0
const MAX_ENEMIES := 18
const PLAYER_START := Vector2(640.0, 440.0)
const ARENA_CENTER := Vector2(640.0, 384.0)
const SFX_NAMES := ["parry", "whiff", "hit", "dash", "kill", "overdrive", "ui"]
const SFX_ALIAS := {"elite": "kill", "boss": "overdrive", "core": "ui", "shield": "parry"}

@onready var world: Node2D = $World
@onready var arena: Node2D = $World/Arena
@onready var player: Node2D = $World/Player
@onready var fx: Node2D = $World/Fx
@onready var ordnance: Node2D = $World/Ordnance
@onready var hud: Control = $HUDLayer/HUD

var state: int = State.MENU
var time_left := ROUND_TIME
var elapsed := 0.0
var score := 0.0
var kills := 0
var parries := 0
var combo := 0
var max_combo := 0
var comboTimer := 0.0
var overdrive := 0.0
var overdrive_uses := 0
var result_title := ""

var weapon: Dictionary = {}
var weapon_level := 1
var rule: Dictionary = {}
var affix: Dictionary = {}
var choice_kind := ""
var choice_cards: Array = []
var choice_index := 0

var wave_index := 0
var act := 0
var act_label := ""
var elite_spawned := false
var boss: Node = null
var boss_down := false
var cores_collected := 0

var stars := 0
var best_score := 0
var new_best := false

var pause_countdown := 0.0
var pause_waiting := false
var enemies: Array = []
var slowmo := 0.0

var _shake := 0.0
var _result_lock := 0.0
var _degrade_cd := 0.0
var _pause_t := 0.0
var _shoot_cd := 0.0
var _heal_counter := 0
var _blasts: Array = []
var _weapon_stats: Dictionary = {}
var _rand := RandomNumberGenerator.new()
var _streams: Dictionary = {}
var _players: Array[AudioStreamPlayer] = []
var _sfx_cursor := 0

func _ready() -> void:
	_rand.randomize()
	arena.z_index = 0
	player.z_index = 2
	fx.z_index = 3
	ordnance.z_index = 4
	player.whiffed.connect(_on_whiffed)
	player.died.connect(_on_player_died)
	player.reset(PLAYER_START)
	player.visible = false
	ordnance.hit_enemy.connect(_on_weapon_hit)
	ordnance.hit_boss.connect(_on_weapon_hit_boss)
	ordnance.core_collected.connect(_on_core_collected)
	ordnance.drop_collected.connect(_on_drop_collected)
	hud.main = self
	hud.debug_visible = false
	best_score = SaveData.best_score if SaveData != null else 0
	Engine.time_scale = 1.0
	_setup_audio()

func _process(delta: float) -> void:
	var real_dt := delta / maxf(Engine.time_scale, 0.0001)

	if InputHub.map_pressed:
		hud.toggle_panel()
		play_sfx("ui", 1.0, -8.0)
	if InputHub.debug_pressed and state != State.CHOICE:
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
		State.CHOICE:
			_tick_choice(real_dt)
		State.PLAY:
			_tick_play(delta, real_dt)
		State.PAUSED:
			_tick_paused(real_dt)
		State.RESULT:
			_tick_result(real_dt)

# —— 菜单与开局 ——

func _tick_menu(real_dt: float) -> void:
	var aim := Vector2.RIGHT.rotated(Time.get_ticks_msec() / 2600.0)
	player.tick(real_dt, Vector2.ZERO, aim)
	if InputHub.start_pressed:
		start_run()

## 开一局：随机起始武器 → 场次规则 3 选 1。
func start_run() -> void:
	_clear_field()
	_reset_stats()
	weapon = WEAPONS.LIST[_rand.randi_range(0, WEAPONS.LIST.size() - 1)]
	weapon_level = 1
	time_left = ROUND_TIME
	rule = {}
	affix = {}
	choice_kind = "rule"
	choice_cards = MODS.RULES
	choice_index = 0
	player.visible = true
	player.reset(PLAYER_START)
	_equip()
	state = State.CHOICE
	Engine.time_scale = 1.0
	hud.flash(Color(0.55, 0.95, 0.88), 0.5)
	play_sfx("ui", 1.2, -4.0)

## 供测试/直接开局：带默认规则直接进 PLAY。
func start_round() -> void:
	_clear_field()
	_reset_stats()
	if weapon.is_empty():
		weapon = WEAPONS.LIST[0]
	if rule.is_empty():
		rule = MODS.RULES[0]
	player.visible = true
	player.reset(PLAYER_START)
	_equip()
	_begin_play()

func _begin_play() -> void:
	time_left = ROUND_TIME
	elapsed = 0.0
	wave_index = 0
	act = 0
	act_label = WAVES.act_label(0)
	boss_down = false
	_equip()
	state = State.PLAY
	Engine.time_scale = 1.0
	hud.flash(Color(0.55, 0.95, 0.88), 0.5)
	play_sfx("ui", 1.2, -4.0)

func _reset_stats() -> void:
	score = 0.0
	kills = 0
	parries = 0
	combo = 0
	max_combo = 0
	comboTimer = 0.0
	overdrive = 0.0
	overdrive_uses = 0
	slowmo = 0.0
	elapsed = 0.0
	wave_index = 0
	act = 0
	act_label = ""
	elite_spawned = false
	boss = null
	boss_down = false
	cores_collected = 0
	stars = 0
	new_best = false
	pause_countdown = 0.0
	pause_waiting = false
	_degrade_cd = 0.0
	_pause_t = 0.0
	_heal_counter = 0
	_shoot_cd = 0.0
	_blasts.clear()
	_result_lock = 0.0
	Engine.time_scale = 1.0

func _clear_field() -> void:
	for e in enemies.duplicate():
		if is_instance_valid(e):
			e.queue_free()
	enemies.clear()
	if boss != null and is_instance_valid(boss):
		boss.queue_free()
	boss = null
	if ordnance != null:
		ordnance.clear_all()
	if fx != null:
		fx.clear_all()
	_blasts.clear()

## 重开一局（结算界面 R / A / Enter）。
func restart() -> void:
	Engine.time_scale = 1.0
	start_run()

# —— 3 选 1 ——

func _tick_choice(_real_dt: float) -> void:
	if InputHub.slot_pressed >= 0:
		choose(InputHub.slot_pressed)

func choose(index: int) -> void:
	if state != State.CHOICE or choice_cards.is_empty():
		return
	choice_index = clampi(index, 0, choice_cards.size() - 1)
	if choice_kind == "rule":
		rule = MODS.RULES[choice_index]
		_begin_play()
	elif choice_kind == "affix":
		affix = MODS.AFFIXES[choice_index]
		state = State.PLAY
		_spawn_elite()
		hud.flash(Color(1.0, 0.80, 0.35), 0.7)
		play_sfx("elite", 0.9)

func _begin_affix_choice() -> void:
	choice_kind = "affix"
	choice_cards = MODS.AFFIXES
	choice_index = 0
	state = State.CHOICE
	Engine.time_scale = 1.0
	hud.flash(Color(1.0, 0.80, 0.35), 0.8)
	play_sfx("elite", 0.8, -2.0)

# —— 主循环 ——

func _tick_play(delta: float, real_dt: float) -> void:
	if slowmo > 0.0:
		slowmo = maxf(0.0, slowmo - real_dt)
		Engine.time_scale = 0.28 if slowmo > 0.0 else 1.0
	else:
		Engine.time_scale = 1.0

	if InputHub.restart_pressed:
		restart()
		return

	_degrade_cd = maxf(0.0, _degrade_cd - real_dt)
	if _degrade_cd <= 0.0 and InputHub.is_degraded():
		_enter_pause()
		return

	elapsed += real_dt
	time_left = maxf(0.0, time_left - real_dt)
	score += 4.0 * real_dt
	if time_left <= 0.0:
		_finish_round("TIME UP")
		return

	var new_act := WAVES.act_at(elapsed)
	if new_act != act:
		act = new_act
		act_label = WAVES.act_label(act)
		fx.popup(player.position + Vector2(0.0, -96.0), act_label, Color(0.85, 0.95, 1.0), 16)
		hud.flash(Color(0.55, 0.85, 1.0), 0.6)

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

	# —— 固定波表 ——
	while wave_index < WAVES.ENTRIES.size() and float(WAVES.ENTRIES[wave_index]["t"]) <= elapsed:
		_apply_wave(WAVES.ENTRIES[wave_index])
		wave_index += 1
	if state != State.PLAY:
		return

	# —— 自动开火（武器唯一输出；ORBIT 由环绕刃处理）——
	_tick_shoot(delta)

	# —— 敌人与软碰撞 ——
	for e in enemies.duplicate():
		if is_instance_valid(e) and e.alive:
			e.tick(delta, enemies)
	for e in enemies:
		if not is_instance_valid(e) or not e.alive:
			continue
		var d: Vector2 = player.position - e.position
		var l := d.length()
		var min_d := 28.0 + float(e.radius) - 13.0
		if l > 0.01 and l < min_d:
			var push := d.normalized() * (min_d - l) * 0.5
			player.position += push
			e.position -= push

	ordnance.tick(delta, enemies, boss, player.position)
	_tick_blasts(real_dt)

	if boss != null and is_instance_valid(boss) and boss.alive:
		boss.tick(delta, player.position)

	# —— 过载冲击波：由内向外扫过敌人 ——
	if fx.shockwave_active():
		var radius: float = fx.shockwave_radius()
		var center: Vector2 = fx.shockwave_center()
		for e in enemies.duplicate():
			if is_instance_valid(e) and e.alive and e.position.distance_to(center) <= radius:
				_kill_enemy(e, false)
		if boss != null and is_instance_valid(boss) and boss.alive and boss.vulnerable():
			if boss.position.distance_to(center) <= radius:
				boss.take_damage(20.0)

func _tick_paused(real_dt: float) -> void:
	if InputHub.restart_pressed:
		restart()
		return
	if pause_waiting:
		_pause_t += real_dt
		if InputHub.degrade_recovered() or _pause_t >= 5.0:
			pause_waiting = false
			pause_countdown = 3.0
			play_sfx("ui", 1.1, -8.0)
		return
	if pause_countdown > 0.0:
		var before := int(ceil(pause_countdown))
		pause_countdown = maxf(0.0, pause_countdown - real_dt)
		var after := int(ceil(pause_countdown))
		if after != before and after >= 1 and after <= 3:
			play_sfx("ui", 0.9 + 0.12 * float(3 - after), -10.0)
		if pause_countdown <= 0.0:
			InputHub.reset_degrade()
			_degrade_cd = 5.0
			state = State.PLAY
			hud.flash(Color(0.55, 0.95, 0.88), 0.6)
			play_sfx("ui", 1.4, -4.0)

func _enter_pause() -> void:
	state = State.PAUSED
	pause_countdown = 0.0
	pause_waiting = true
	_pause_t = 0.0
	Engine.time_scale = 1.0
	slowmo = 0.0
	hud.flash(Color(1.0, 0.55, 0.25), 0.8)
	play_sfx("ui", 0.7, -6.0)

func _tick_result(real_dt: float) -> void:
	player.tick(real_dt, Vector2.ZERO, Vector2.ZERO)
	_result_lock = maxf(0.0, _result_lock - real_dt)
	if _result_lock <= 0.0 and (InputHub.restart_pressed or InputHub.start_pressed):
		restart()

# —— 武器 ——

func _equip() -> void:
	var mult := MODS.rule_value(rule, "fire_rate", 1.0)
	_weapon_stats = WEAPONS.stats(weapon, weapon_level, mult)
	_shoot_cd = 0.0
	if ordnance != null and ordnance.has_method("configure"):
		ordnance.configure(weapon, weapon_level, mult)

func _tick_shoot(dt: float) -> void:
	_shoot_cd = maxf(0.0, _shoot_cd - dt)
	if _shoot_cd > 0.0 or player.stun > 0.0 or _weapon_stats.is_empty():
		return
	var rate := float(_weapon_stats.get("rate", 0.0))
	if rate <= 0.0:
		return
	_shoot_cd = 1.0 / rate
	ordnance.fire(player.position, player.aim_dir)
	fx.ring(player.position + player.aim_dir * 22.0, 2.0, 12.0, 0.12, _weapon_stats["color"], 2.0)

# —— 固定波表 ——

func _apply_wave(entry: Dictionary) -> void:
	match String(entry["type"]):
		"pack":
			_spawn_pack(entry)
		"surge":
			_spawn_surge(entry)
		"overload":
			_force_overdrive()
		"elite_choice":
			if not elite_spawned:
				_begin_affix_choice()
		"boss":
			_spawn_boss()

func _spawn_pack(entry: Dictionary) -> void:
	var count := int(entry["count"])
	var hp := 14.0 + float(act) * 5.0
	var speed := (92.0 + float(act) * 10.0) * MODS.rule_value(rule, "enemy_speed", 1.0)
	var windup := maxf(0.36, 0.54 - float(act) * 0.05)
	for i in count:
		if enemies.size() >= MAX_ENEMIES:
			break
		var pos := WAVES.ring_pos(ARENA_CENTER, float(entry["radius"]), float(entry["rot"]), i, count)
		if pos.distance_to(player.position) < 170.0:
			pos = ARENA_CENTER + (pos - ARENA_CENTER).normalized() * (float(entry["radius"]) + 90.0)
		pos.x = clampf(pos.x, 70.0, 1210.0)
		pos.y = clampf(pos.y, 70.0, 650.0)
		spawn_enemy_at(pos, speed, windup, hp)

## ACT I 的固定集结：贴近玩家一圈、血薄，用来把过载逼出来。
func _spawn_surge(entry: Dictionary) -> void:
	var count := int(entry["count"])
	for i in count:
		if enemies.size() >= MAX_ENEMIES:
			break
		var pos := WAVES.ring_pos(player.position, 230.0, 0.35, i, count)
		pos.x = clampf(pos.x, 70.0, 1210.0)
		pos.y = clampf(pos.y, 70.0, 650.0)
		spawn_enemy_at(pos, 74.0, 0.62, 8.0)
	fx.popup(player.position + Vector2(0.0, -96.0), "SURGE", Color(1.0, 0.62, 0.72), 18)
	play_sfx("elite", 1.2, -6.0)

func _spawn_elite() -> void:
	if elite_spawned:
		return
	elite_spawned = true
	var pos := Vector2(640.0, 200.0)
	var e := spawn_enemy_at(pos, 108.0, 0.60, 70.0)
	e.make_elite(affix, 70.0)
	fx.ring(pos, 20.0, 170.0, 0.6, Color(1.0, 0.80, 0.35, 0.9), 3.0)
	fx.popup(pos + Vector2(0.0, -64.0), "ELITE // %s" % String(affix.get("name", "?")), Color(1.0, 0.80, 0.35), 18)
	hud.flash(Color(1.0, 0.80, 0.35), 0.8)
	play_sfx("elite", 0.85)

func _spawn_boss() -> void:
	if boss != null and is_instance_valid(boss):
		return
	boss = BOSS_SCRIPT.new()
	boss.setup(player)
	boss.position = Vector2(640.0, 190.0)
	boss.z_index = 1
	world.add_child(boss)
	boss.slam.connect(_on_boss_slam)
	boss.shield_broken.connect(_on_boss_shield_broken)
	boss.died.connect(_on_boss_died)
	act = 2
	act_label = WAVES.act_label(2)
	fx.ring(boss.position, 30.0, 320.0, 0.9, Color(1.0, 0.62, 0.30, 0.7), 4.0)
	fx.popup(boss.position + Vector2(0.0, 84.0), "VECTOR CORE ONLINE", Color(1.0, 0.72, 0.42), 22)
	hud.flash(Color(1.0, 0.55, 0.30), 1.0)
	play_sfx("boss", 0.8)

## 供测试/演示直接摆敌人。
func spawn_enemy_at(pos: Vector2, speed := 95.0, windup := 0.5, hp_value := 14.0) -> Node:
	var e := ENEMY_SCRIPT.new()
	e.setup(player, speed, windup)
	e.set_hp(hp_value)
	e.position = pos
	e.z_index = 1
	world.add_child(e)
	e.strike.connect(_on_enemy_strike)
	enemies.append(e)
	fx.ring(pos, 6.0, 34.0, 0.45, Color(1.0, 0.35, 0.45, 0.55), 2.0)
	return e

# —— 命中与裁决 ——

func _on_weapon_hit(enemy: Node, dmg: float, hit_pos: Vector2) -> void:
	if state != State.PLAY or enemy == null or not is_instance_valid(enemy) or not enemy.alive:
		return
	var died: bool = enemy.take_damage(dmg, hit_pos)
	fx.burst(hit_pos, Color(0.92, 0.97, 1.0), 2, 150.0)
	if died:
		_kill_enemy(enemy, false)

func _on_weapon_hit_boss(dmg: float, hit_pos: Vector2) -> void:
	if state != State.PLAY or boss == null or not is_instance_valid(boss) or not boss.alive:
		return
	if not boss.vulnerable():
		fx.popup(hit_pos, "SHIELDED", Color(0.55, 0.82, 1.0), 11)
		return
	boss.take_damage(dmg)
	fx.burst(hit_pos, Color(1.0, 0.82, 0.42), 3, 170.0)

func _on_core_collected(pos: Vector2) -> void:
	cores_collected += 1
	score += 120.0
	_add_overdrive(0.05)
	fx.burst(pos, Color(1.0, 0.84, 0.42), 6, 180.0)
	fx.popup(pos + Vector2(0.0, -18.0), "+120", Color(1.0, 0.88, 0.5), 12)
	play_sfx("core", 1.4, -8.0)

func _on_drop_collected(pos: Vector2) -> void:
	if weapon_level >= WEAPONS.MAX_LEVEL:
		score += 500.0
		fx.popup(pos + Vector2(0.0, -18.0), "MAX WEAPON +500", Color(1.0, 0.88, 0.5), 13)
	else:
		weapon_level += 1
		_equip()
		fx.popup(pos + Vector2(0.0, -18.0), "WEAPON LV%d" % weapon_level, Color(0.62, 1.0, 0.86), 16)
	fx.ring(pos, 8.0, 90.0, 0.45, Color(0.62, 1.0, 0.86, 0.8), 2.0)
	hud.flash(Color(0.62, 1.0, 0.86), 0.5)
	play_sfx("core", 0.9, -3.0)

func _on_enemy_strike(enemy: Node) -> void:
	if state != State.PLAY or enemy == null or not is_instance_valid(enemy) or not enemy.alive:
		return
	var reach := 72.0 if not enemy.elite else 92.0
	var dist: float = player.position.distance_to(enemy.position)
	if dist > reach:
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
	if enemy == null or not is_instance_valid(enemy):
		return 0
	if bool(enemy.get_meta("scored", false)):
		return 0
	enemy.set_meta("scored", true)
	enemy.alive = false
	kills += 1
	combo += 1
	max_combo = maxi(max_combo, combo)
	comboTimer = 3.5 + MODS.rule_value(rule, "combo_window", 0.0)
	var base := 80.0
	if by_parry:
		base = 150.0 * MODS.rule_value(rule, "parry_score", 1.0)
	if enemy.elite:
		base *= 3.0
	var gain := int(round(base * _combo_mult()))
	score += gain
	fx.burst(enemy.position, Color(1.0, 0.38, 0.48), 12 if not enemy.elite else 22, 300.0)
	if not by_parry:
		play_sfx("kill", _rand.randf_range(0.9, 1.15), -4.0)
	enemies.erase(enemy)
	if enemy.elite:
		_drop_elite_payload(enemy)
	enemy.queue_free()
	_add_overdrive(0.15 if by_parry else 0.08)
	var heal_every := MODS.rule_has_heal(rule)
	if heal_every > 0:
		_heal_counter += 1
		if _heal_counter % heal_every == 0 and player.health < player.MAX_HEALTH:
			player.health += 1
			fx.popup(player.position + Vector2(0.0, -52.0), "REPAIR +1", Color(0.62, 1.0, 0.86), 14)
	return gain

## 精英死亡：必掉武器升级，另外执行词缀效果（分裂 / 死亡爆炸）。
func _drop_elite_payload(enemy: Node) -> void:
	ordnance.spawn_drop(enemy.position)
	play_sfx("elite", 0.7)
	var splits := int(enemy.affix.get("split", 0))
	for i in splits:
		var a := TAU * float(i) / float(maxi(splits, 1)) + 0.4
		var pos: Vector2 = enemy.position + Vector2(cos(a), sin(a)) * 42.0
		var drone := spawn_enemy_at(pos, 120.0, 0.40, 8.0)
		drone.radius = 9.0
	if bool(enemy.affix.get("blast", false)):
		_blasts.append({"pos": enemy.position, "t": 0.45, "radius": 104.0})
		fx.ring(enemy.position, 20.0, 104.0, 0.45, Color(1.0, 0.45, 0.30, 0.55), 2.0)
		fx.popup(enemy.position + Vector2(0.0, -30.0), "DETONATE", Color(1.0, 0.55, 0.35), 13)

func _tick_blasts(real_dt: float) -> void:
	for i in range(_blasts.size() - 1, -1, -1):
		var b: Dictionary = _blasts[i]
		b["t"] = float(b["t"]) - real_dt
		if float(b["t"]) > 0.0:
			continue
		var pos: Vector2 = b["pos"]
		fx.ring(pos, 10.0, float(b["radius"]), 0.30, Color(1.0, 0.45, 0.30, 0.9), 4.0)
		fx.burst(pos, Color(1.0, 0.45, 0.30), 16, 320.0)
		if player.position.distance_to(pos) <= float(b["radius"]):
			if player.take_hit(pos):
				play_sfx("hit", 1.1)
				hud.flash(Color(1.0, 0.22, 0.30), 0.7)
				_shake = maxf(_shake, 8.0)
				combo = 0
				comboTimer = 0.0
		_blasts.remove_at(i)

# —— Boss ——

func _on_boss_slam(b: Node) -> void:
	if state != State.PLAY or b == null or not is_instance_valid(b) or not b.alive:
		return
	if player.position.distance_to(b.position) > 168.0:
		fx.popup(player.position + Vector2(0.0, -40.0), "OUT OF RANGE", Color(0.70, 0.85, 1.0), 12)
		return
	if player.parry_window > 0.0:
		player.confirm_parry()
		parries += 1
		combo += 1
		max_combo = maxi(max_combo, combo)
		comboTimer = 3.5 + MODS.rule_value(rule, "combo_window", 0.0)
		var gain := int(round(240.0 * _combo_mult() * MODS.rule_value(rule, "parry_score", 1.0)))
		score += gain
		b.take_shield_hit()
		fx.ring(player.position, 22.0, 150.0, 0.35, Color(1, 1, 1, 0.85), 3.0)
		fx.popup(player.position + Vector2(0.0, -48.0), "SHIELD HIT +%d" % gain, Color(0.85, 1.0, 0.96), 18)
		slowmo = 0.36
		Engine.time_scale = 0.28
		_shake = maxf(_shake, 9.0)
		hud.flash(Color(1, 1, 1), 0.75)
		play_sfx("shield")
		return
	if player.invuln > 0.0:
		fx.popup(player.position + Vector2(0.0, -34.0), "DODGE", Color(0.68, 0.84, 0.95), 13)
		return
	if player.take_hit(b.position):
		play_sfx("hit", 0.8)
		hud.flash(Color(1.0, 0.22, 0.30), 0.9)
		_shake = maxf(_shake, 14.0)
		combo = 0
		comboTimer = 0.0
		fx.burst(player.position, Color(1.0, 0.3, 0.4), 18, 320.0)

func _on_boss_shield_broken(b: Node) -> void:
	if state != State.PLAY or b == null or not is_instance_valid(b):
		return
	ordnance.spawn_cores(b.position, 14)
	fx.ring(b.position, 40.0, 440.0, 0.8, Color(1.0, 0.85, 0.42, 0.85), 4.0)
	fx.popup(b.position + Vector2(0.0, -76.0), "SHIELD DOWN // CORE RAIN", Color(1.0, 0.90, 0.5), 22)
	slowmo = 0.5
	Engine.time_scale = 0.30
	_shake = maxf(_shake, 16.0)
	hud.flash(Color(1.0, 0.85, 0.42), 1.0)
	play_sfx("overdrive")

func _on_boss_died(b: Node) -> void:
	if state != State.PLAY:
		return
	boss_down = true
	score += 3000.0
	var pos: Vector2 = b.position
	fx.shockwave(pos, 760.0, 1.0, Color(1.0, 0.80, 0.40))
	fx.burst(pos, Color(1.0, 0.85, 0.45), 36, 460.0)
	fx.popup(pos + Vector2(0.0, -70.0), "VECTOR PURGED  +3000", Color(1.0, 0.90, 0.55), 26)
	_shake = maxf(_shake, 18.0)
	hud.flash(Color(1.0, 0.88, 0.5), 1.0)
	play_sfx("overdrive", 0.8)
	_finish_round("VECTOR PURGED")

# —— 过载 ——

func _add_overdrive(amount: float) -> void:
	if state != State.PLAY:
		return
	if overdrive_uses >= 3:
		return
	overdrive = clampf(overdrive + amount * MODS.rule_value(rule, "overdrive_gain", 1.0), 0.0, 1.0)
	if overdrive >= 0.999:
		_trigger_overdrive()

func _trigger_overdrive() -> void:
	overdrive_uses += 1
	overdrive = 0.0
	fx.shockwave(player.position, 1040.0, 0.72, Color(0.78, 0.49, 1.0))
	fx.popup(player.position + Vector2(0.0, -78.0), "OVERDRIVE %d/3" % overdrive_uses, Color(0.88, 0.74, 1.0), 30)
	play_sfx("overdrive")
	_shake = maxf(_shake, 11.0)
	hud.flash(Color(0.62, 0.42, 1.0), 0.9)

## 波表保证的首次过载：到 15 s 还没攒满就强制触发。
func _force_overdrive() -> void:
	if overdrive_uses > 0 or state != State.PLAY:
		return
	overdrive = 1.0
	_trigger_overdrive()
	fx.popup(player.position + Vector2(0.0, -112.0), "SURGE OVERLOAD", Color(0.86, 0.72, 1.0), 18)

# —— 结算与工具 ——

func _finish_round(reason: String) -> void:
	if state == State.RESULT:
		return
	state = State.RESULT
	result_title = reason
	Engine.time_scale = 1.0
	slowmo = 0.0
	score += player.health * 100.0
	combo = 0
	stars = SaveData.stars_for(int(score), boss_down)
	new_best = SaveData.submit(int(score), parries, kills, boss_down)
	best_score = SaveData.best_score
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
	for i in 10:
		var p := AudioStreamPlayer.new()
		add_child(p)
		_players.append(p)

func play_sfx(sfx_name: String, pitch := 1.0, volume_db := 0.0) -> void:
	var key := sfx_name
	if not _streams.has(key):
		key = String(SFX_ALIAS.get(key, "ui"))
	if not _streams.has(key) or _players.is_empty():
		return
	var p := _players[_sfx_cursor]
	_sfx_cursor = (_sfx_cursor + 1) % _players.size()
	p.stream = _streams[key]
	p.pitch_scale = pitch
	p.volume_db = volume_db
	p.play()
