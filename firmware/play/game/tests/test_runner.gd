extends Node
## headless 逻辑自测：不依赖真机手柄，验证映射、玩家状态机、敌人出手、弹反/过载/结算。
## 运行：godot --headless --path game res://tests/test_runner.tscn

const PLAYER_SCRIPT := preload("res://scripts/player.gd")
const ENEMY_SCRIPT := preload("res://scripts/enemy.gd")
const MAIN_SCENE := preload("res://scenes/main.tscn")

var _pass := 0
var _fail := 0

func _ready() -> void:
	await get_tree().process_frame
	_test_hid_map()
	_test_keyboard_actions()
	_test_player()
	_test_enemy()
	await _test_main_flow()
	await _test_soak()
	await get_tree().process_frame
	print("---------------------------------------------")
	print("RESULT  %d passed, %d failed" % [_pass, _fail])
	get_tree().quit(1 if _fail > 0 else 0)

func check(cond: bool, label: String) -> void:
	if cond:
		_pass += 1
		print("PASS  ", label)
	else:
		_fail += 1
		print("FAIL  ", label)

func _test_hid_map() -> void:
	var d: Dictionary = HidMap.DEFAULTS
	var used := {}
	for key in ["axis_move_x", "axis_move_y", "axis_aim_x", "axis_aim_y", "axis_trigger"]:
		used[int(d[key])] = true
	check(used.size() == 5, "default mapping uses 5 distinct axes")
	check(int(d["axis_move_x"]) == 0 and int(d["axis_move_y"]) == 1, "default left stick = axis 0/1")
	check(int(d["axis_aim_x"]) == 2 and int(d["axis_aim_y"]) == 3, "default right stick = axis 2/3")
	check(int(d["axis_trigger"]) == 4, "default trigger = axis 4")
	check(int(d["btn_parry"]) == 0 and int(d["btn_dash"]) == 1 and int(d["btn_debug"]) == 2, "default A/B/C = button 0/1/2")
	check(int(d["btn_restart"]) == 11, "default restart = firmware START bit 11")

	HidMap.setv("trigger_threshold", 0.62)
	HidMap.load_config()
	check(is_equal_approx(float(HidMap.getv("trigger_threshold")), 0.62), "config roundtrip")

	HidMap.set_axis("axis_trigger", 5)
	InputHub.raw_axes[5] = 0.9
	check(is_equal_approx(InputHub._axis("axis_trigger", "invert_trigger"), 0.9), "axis reindex reads raw axis 5")
	HidMap.toggle_invert("invert_trigger")
	check(is_equal_approx(InputHub._axis("axis_trigger", "invert_trigger"), -0.9), "axis invert flips sign")
	HidMap.reset_defaults()
	check(is_equal_approx(float(HidMap.getv("trigger_threshold")), 0.45), "reset restores defaults")

func _test_keyboard_actions() -> void:
	# 只分发一个无副作用键，确认运行时注册的 InputMap 真能命中。
	var ev := InputEventKey.new()
	ev.physical_keycode = KEY_SHIFT
	ev.keycode = KEY_SHIFT
	ev.pressed = true
	Input.parse_input_event(ev)
	Input.flush_buffered_events()
	check(Input.is_action_pressed("vc_dash"), "keyboard dispatch reaches dash action")
	Input.action_release("vc_dash")

	for action in InputHub.ACTIONS:
		var bound := InputMap.has_action(action) and not InputMap.action_get_events(action).is_empty()
		check(bound, "keyboard action registered: %s" % String(action))

func _test_player() -> void:
	var p = PLAYER_SCRIPT.new()
	add_child(p)
	p.reset(Vector2(640.0, 360.0))
	for i in 20:
		p.tick(1.0 / 60.0, Vector2.RIGHT, Vector2.RIGHT)
	check(p.velocity.x > 300.0, "player accelerates toward max speed")
	var moving: float = p.velocity.length()
	for i in 30:
		p.tick(1.0 / 60.0, Vector2.ZERO, Vector2.ZERO)
	check(p.velocity.length() < moving * 0.25, "friction bleeds off velocity")

	p.reset(Vector2(640.0, 360.0))
	check(p.try_parry(), "trigger starts a parry window")
	p.tick(0.25, Vector2.ZERO, Vector2.ZERO)
	check(p.parry_window == 0.0 and p.stun > 0.0, "empty parry window causes stun")

	p.reset(Vector2(640.0, 360.0))
	p.try_parry()
	p.confirm_parry()
	check(p.parry_window == 0.0 and p.stun == 0.0, "successful parry does not stun")
	check(p.dash_charges == 2 and p.invuln > 0.0, "successful parry refills dash")
	check(p.last_parry_latency_ms >= 0.0, "parry latency recorded")

	p.reset(Vector2(640.0, 360.0))
	check(p.try_dash(Vector2.RIGHT), "dash consumes a charge")
	check(p.dash_charges == 1 and p.invuln > 0.0, "dash grants brief invulnerability")
	for i in 50:
		p.tick(0.05, Vector2.ZERO, Vector2.ZERO)
	check(p.dash_charges == 2, "dash charge regenerates")

	var hp: int = p.health
	p.invuln = 0.0
	check(p.take_hit(p.position + Vector2(20.0, 0.0)), "hit lands when vulnerable")
	check(p.health == hp - 1, "hit reduces health")
	check(not p.take_hit(p.position), "invulnerability blocks the next hit")
	p.queue_free()

func _test_enemy() -> void:
	var p = PLAYER_SCRIPT.new()
	add_child(p)
	p.reset(Vector2(640.0, 360.0))
	var e = ENEMY_SCRIPT.new()
	add_child(e)
	e.setup(p, 100.0, 0.5)
	e.position = Vector2(940.0, 360.0)
	var d0: float = e.position.distance_to(p.position)
	for i in 60:
		e.tick(1.0 / 60.0, [e])
	check(e.position.distance_to(p.position) < d0 - 50.0, "enemy closes distance")

	var flags := [false]
	e.strike.connect(func(_src): flags[0] = true)
	e.position = p.position + Vector2(30.0, 0.0)
	e.state = 0
	e.attack_cd = 0.0
	e.tick(0.01, [e])
	check(e.state == 1, "enemy enters windup inside attack range")
	for i in 40:
		e.tick(0.02, [e])
	check(flags[0], "enemy emits strike after windup")
	e.queue_free()
	p.queue_free()

func _test_main_flow() -> void:
	var main = MAIN_SCENE.instantiate()
	add_child(main)
	await get_tree().process_frame
	check(main.state == 0, "starts in menu")
	main.start_round()
	check(main.state == 1 and is_equal_approx(main.time_left, 90.0), "round starts at 90s")

	var e1 = main.spawn_enemy_at(main.player.position + Vector2(30.0, 0.0), 90.0, 0.5)
	check(main.enemies.size() == 1, "enemy spawned for test")
	check(main.player.try_parry(), "parry window opened")
	main._on_enemy_strike(e1)
	check(main.parries == 1, "parry counted")
	check(not e1.alive, "parried enemy dies")
	check(main.kills == 1, "kill counted")
	check(main.combo == 1, "combo counted")
	check(Engine.time_scale < 1.0, "parry triggers slow motion")
	check(main.player.dash_charges == 2, "parry refills both dash charges")

	main._finish_round("TEST")
	check(main.state == 2, "finish_round switches to result")
	check(is_equal_approx(Engine.time_scale, 1.0), "result resets time scale")

	main.start_round()
	main.player.invuln = 0.0
	var hp2: int = main.player.health
	var e2 = main.spawn_enemy_at(main.player.position + Vector2(28.0, 0.0), 90.0, 0.5)
	main._on_enemy_strike(e2)
	check(main.player.health == hp2 - 1, "unparried strike damages player")
	check(main.combo == 0, "hit resets combo")

	main.start_round()
	var a = main.spawn_enemy_at(main.player.position + Vector2(80.0, 0.0), 90.0, 0.5)
	var b = main.spawn_enemy_at(main.player.position + Vector2(-90.0, 0.0), 90.0, 0.5)
	main.overdrive = 0.95
	main._add_overdrive(0.10)
	check(main.overdrive_used, "overdrive fires once meter is full")
	check(main.fx.shockwave_active(), "overdrive wave is active")
	main.fx._tick(0.04)
	main._process(0.016)
	check(not is_instance_valid(a) or not a.alive, "overdrive wave kills enemy A")
	check(not is_instance_valid(b) or not b.alive, "overdrive wave kills enemy B")

	main.start_round()
	main.time_left = 0.02
	main._process(0.05)
	check(main.state == 2, "timer expiry ends the round")
	check(main.result_title == "TIME UP", "timer expiry reason recorded")

	# 映射面板的“按一下绑定”路径（同步调用，避免 InputHub 下一帧覆盖原始值）
	main.hud.panel_open = true
	main.hud._arm(0)
	InputHub.raw_axes[6] = 0.8
	main.hud._poll_binding()
	check(int(HidMap.getv("axis_move_x")) == 6, "panel captures a raw axis index")
	main.hud._arm(5)
	InputHub.raw_buttons[4] = 1
	main.hud._poll_binding()
	check(int(HidMap.getv("btn_parry")) == 4, "panel captures a raw button index")
	main.hud.panel_open = false
	HidMap.reset_defaults()

	main.queue_free()

func _test_soak() -> void:
	var m = MAIN_SCENE.instantiate()
	add_child(m)
	await get_tree().process_frame
	m.start_round()
	for i in 12:
		m.spawn_enemy_at(Vector2(180.0 + i * 70.0, 220.0 + (i % 3) * 110.0), 95.0, 0.5)
	Input.action_press("vc_right")
	await get_tree().create_timer(1.0).timeout
	Input.action_release("vc_right")
	await get_tree().create_timer(0.8).timeout
	check(is_instance_valid(m), "soak: main survives 1.8s with 12 enemies")
	check(m.state == 1 or m.state == 2, "soak: round still in play or already resolved")
	m.queue_free()
	await get_tree().process_frame
