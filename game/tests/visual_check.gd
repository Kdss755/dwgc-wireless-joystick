extends Node
## 画面自检场景：按时间线摆出 HUD、调试叠加层、映射面板、弹反特效与结算界面，
## 配合 `--write-movie` 抓帧检查排版。运行不影响正式入口。

const MAIN_SCENE := preload("res://scenes/main.tscn")

var main: Node

func _ready() -> void:
	main = MAIN_SCENE.instantiate()
	add_child(main)
	await get_tree().process_frame

	main.start_round()
	main.time_left = 63.4
	main.score = 12450.0
	main.combo = 7
	main.max_combo = 7
	main.comboTimer = 3.0
	main.overdrive = 0.62
	main.player.health = 2
	main.player.dash_charges = 1
	main.player.position = Vector2(560.0, 400.0)
	main.player.aim_dir = Vector2(1.0, -0.25).normalized()
	main.spawn_enemy_at(Vector2(760.0, 300.0), 90.0, 0.5)
	main.spawn_enemy_at(Vector2(700.0, 530.0), 90.0, 0.5)
	main.spawn_enemy_at(Vector2(420.0, 250.0), 90.0, 0.5)
	main.spawn_enemy_at(Vector2(350.0, 540.0), 90.0, 0.5)
	main.spawn_enemy_at(Vector2(830.0, 430.0), 90.0, 0.5)

	await _wait(0.8)
	main.hud.debug_visible = true

	await _wait(1.3)
	main.hud.debug_visible = false
	main.hud.toggle_panel()

	await _wait(1.4)
	main.hud.panel_open = false
	var e = main.spawn_enemy_at(main.player.position + Vector2(46.0, -8.0), 90.0, 0.5)
	main.player.try_parry()
	main._on_enemy_strike(e)

	await _wait(0.2)
	main.overdrive = 0.98
	main._add_overdrive(0.05)

	await _wait(1.2)
	main.time_left = 0.02

func _wait(sec: float) -> void:
	await get_tree().create_timer(sec).timeout
