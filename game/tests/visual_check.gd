extends Node
## 画面自检场景：按时间线摆出规则 3 选 1、HUD、调试叠加层、映射面板、精英词缀选择、
## Boss 破盾核心雨、10 Hz 降级暂停与三星结算，配合 `--write-movie` 抓帧检查排版。
## 运行不影响正式入口。

const MAIN_SCENE := preload("res://scenes/main.tscn")

var main: Node

func _ready() -> void:
	main = MAIN_SCENE.instantiate()
	add_child(main)
	await get_tree().process_frame

	# 1) 规则 3 选 1
	main.start_run()
	main.hud.flash(Color(0.55, 0.95, 0.88), 0.0)
	await _wait(1.4)

	# 2) 开局 HUD + 精英词缀选择
	main.choose(0)
	main.time_left = 71.0
	main.elapsed = 19.0
	main.score = 4820.0
	main.combo = 6
	main.max_combo = 6
	main.comboTimer = 3.0
	main.overdrive = 0.58
	main.weapon_level = 2
	main.player.health = 2
	main.player.dash_charges = 1
	main.player.position = Vector2(560.0, 470.0)
	main.player.aim_dir = Vector2(1.0, -0.25).normalized()
	main.spawn_enemy_at(Vector2(760.0, 300.0), 90.0, 0.5)
	main.spawn_enemy_at(Vector2(700.0, 530.0), 90.0, 0.5)
	main.spawn_enemy_at(Vector2(420.0, 250.0), 90.0, 0.5)
	main.spawn_enemy_at(Vector2(350.0, 540.0), 90.0, 0.5)
	main.spawn_enemy_at(Vector2(830.0, 430.0), 90.0, 0.5)
	main._begin_affix_choice()
	await _wait(1.4)

	# 3) 精英 + 调试叠加层
	main.choose(0)
	main.elite_spawned = false
	main._spawn_elite()
	main.hud.debug_visible = true
	await _wait(1.5)

	# 4) 映射面板
	main.hud.debug_visible = false
	main.hud.toggle_panel()
	await _wait(1.3)

	# 5) Boss + 破盾核心雨
	main.hud.panel_open = false
	main.time_left = 26.0
	main.elapsed = 64.0
	main.act = 2
	main.act_label = "ACT III  //  BOSS"
	main._apply_wave({"t": 60.0, "type": "boss"})
	main.boss.position = Vector2(640.0, 250.0)
	await _wait(1.0)
	main.boss.take_shield_hit()
	main.boss.take_shield_hit()
	main.boss.take_shield_hit()
	main.hud.debug_visible = false
	await _wait(1.6)

	# 6) 10 Hz 降级自动暂停 + 3-2-1
	main._enter_pause()
	main.pause_waiting = false
	main.pause_countdown = 2.4
	await _wait(1.4)

	# 7) 三星结算
	main.pause_countdown = 0.0
	main.score = 7420.0
	main.boss_down = true
	main.kills = 46
	main.parries = 17
	main.max_combo = 21
	main.cores_collected = 9
	main._finish_round("VECTOR PURGED")
	await _wait(1.6)
	get_tree().quit()

func _wait(sec: float) -> void:
	await get_tree().create_timer(sec).timeout
