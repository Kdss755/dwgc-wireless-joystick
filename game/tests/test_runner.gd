extends Node
## headless 逻辑自测：不依赖真机手柄。
## 覆盖：映射读写、键盘动作、玩家状态机、敌人伤害、固定波表、武器/规则/词缀、
## Boss 破盾核心雨、最高分三星、10 Hz 降级检测、3 选 1 流程、12 敌人压力冒烟。
## 运行：godot --headless --path game res://tests/test_runner.tscn

const PLAYER_SCRIPT := preload("res://scripts/player.gd")
const ENEMY_SCRIPT := preload("res://scripts/enemy.gd")
const DEGRADE_SCRIPT := preload("res://scripts/degrade_guard.gd")
const WEAPONS := preload("res://scripts/weapons.gd")
const MODS := preload("res://scripts/mods.gd")
const WAVES := preload("res://scripts/wave_table.gd")
const MAIN_SCENE := preload("res://scenes/main.tscn")

var _pass := 0
var _fail := 0

func _ready() -> void:
	await get_tree().process_frame
	_test_hid_map()
	_test_keyboard_actions()
	_test_player()
	_test_enemy()
	_test_wave_table()
	_test_weapons()
	_test_mods()
	_test_save_data()
	_test_degrade_guard()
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
	check(InputMap.has_action("vc_slot1") and InputMap.has_action("vc_slot3"), "3-choice keys 1/2/3 registered")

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
	e.set_hp(14.0)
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

	# 武器伤害要累计 hp；弹反/过载仍是一击必杀（由 main 处理）
	check(not e.take_damage(6.0, Vector2(900.0, 360.0)), "partial weapon damage does not kill")
	check(e.hp < 14.0, "weapon damage reduces hp")
	check(e.take_damage(40.0, Vector2(900.0, 360.0)), "lethal weapon damage kills")

	var elite = ENEMY_SCRIPT.new()
	add_child(elite)
	elite.setup(p, 100.0, 0.5)
	elite.make_elite(MODS.AFFIXES[0], 60.0)
	elite.position = Vector2(880.0, 360.0)
	check(elite.elite and elite.max_hp == 60.0, "elite has more hp and larger body")
	elite.position = Vector2(880.0, 360.0)
	elite.target = p
	check(not elite.take_damage(30.0, p.position + Vector2(5.0, 0.0)), "bulwark blocks frontal shots")
	check(elite.take_damage(30.0, Vector2(1000.0, 360.0)) == false and elite.hp < 60.0, "bulwark takes damage from behind")
	elite.queue_free()
	e.queue_free()
	p.queue_free()

func _test_wave_table() -> void:
	check(WAVES.act_at(0.0) == 0 and WAVES.act_at(29.9) == 0, "act I covers 0-30s")
	check(WAVES.act_at(30.0) == 1 and WAVES.act_at(59.9) == 1, "act II covers 30-60s")
	check(WAVES.act_at(60.0) == 2, "act III starts at 60s")

	var sorted_ok := true
	var first_overload := -1.0
	var elite_t := -1.0
	var boss_t := -1.0
	var prev := -1.0
	for entry in WAVES.ENTRIES:
		var t := float(entry["t"])
		if t < prev:
			sorted_ok = false
		prev = t
		if String(entry["type"]) == "overload" and first_overload < 0.0:
			first_overload = t
		if String(entry["type"]) == "elite_choice" and elite_t < 0.0:
			elite_t = t
		if String(entry["type"]) == "boss" and boss_t < 0.0:
			boss_t = t
	check(sorted_ok, "wave table is sorted by time")
	check(is_equal_approx(first_overload, 15.0), "first overload is pinned at 15s")
	check(is_equal_approx(elite_t, 30.0), "elite arrives at 30s")
	check(is_equal_approx(boss_t, 60.0), "boss arrives at 60s")
	check(WAVES.act_label(0).begins_with("ACT I") and WAVES.act_label(2).begins_with("ACT III"), "act labels exist")

	var a := WAVES.ring_pos(Vector2(640.0, 384.0), 300.0, 0.7, 2, 5)
	var b := WAVES.ring_pos(Vector2(640.0, 384.0), 300.0, 0.7, 2, 5)
	check(a.is_equal_approx(b), "spawn ring is deterministic")
	check(is_equal_approx(a.distance_to(Vector2(640.0, 384.0)), 300.0), "spawn ring keeps radius")

func _test_weapons() -> void:
	check(WEAPONS.LIST.size() == 3, "three weapons defined")
	var ids := {}
	for w in WEAPONS.LIST:
		ids[String(w["id"])] = true
	check(ids.has("lance") and ids.has("scatter") and ids.has("orbit"), "weapon ids lance/scatter/orbit")

	var lance := WEAPONS.stats(WEAPONS.by_id("lance"), 1)
	var lance3 := WEAPONS.stats(WEAPONS.by_id("lance"), 3)
	check(lance3["dmg"] > lance["dmg"] and lance3["rate"] > lance["rate"], "weapon level raises damage and rate")
	check(int(lance["pierce"]) == 2, "lance pierces")
	var scatter := WEAPONS.stats(WEAPONS.by_id("scatter"), 1)
	check(int(scatter["pellets"]) == 5 and float(scatter["spread"]) > 0.0, "scatter fires a spread")
	var orbit := WEAPONS.stats(WEAPONS.by_id("orbit"), 2)
	check(int(orbit["blades"]) == 2 and float(orbit["orbit_radius"]) > 50.0, "orbit scales blades with level")
	var boosted := WEAPONS.stats(WEAPONS.by_id("lance"), 1, 1.25)
	check(boosted["rate"] > lance["rate"], "arena fire-rate rule scales weapon rate")
	check(WEAPONS.label(WEAPONS.by_id("lance"), 2).ends_with("LV2"), "weapon label carries level")

func _test_mods() -> void:
	check(MODS.RULES.size() == 3, "three arena rules")
	check(MODS.AFFIXES.size() == 3, "three elite affixes")
	var ids := {}
	for r in MODS.RULES:
		ids[String(r["id"])] = true
	check(ids.has("close") and ids.has("overclock") and ids.has("feast"), "rule ids close/overclock/feast")
	var affix_ids := {}
	for a in MODS.AFFIXES:
		affix_ids[String(a["id"])] = true
	check(affix_ids.has("bulwark") and affix_ids.has("splitter") and affix_ids.has("volatile"), "affix ids bulwark/splitter/volatile")
	check(is_equal_approx(MODS.rule_value(MODS.rule_by_id("close"), "parry_score", 1.0), 1.5), "close quarters boosts parry score")
	check(MODS.rule_has_heal(MODS.rule_by_id("feast")) == 8, "feast heals every 8 kills")
	check(is_equal_approx(MODS.rule_value({}, "fire_rate", 1.0), 1.0), "empty rule falls back to neutral")

func _test_save_data() -> void:
	check(SaveData.stars_for(0, false) == 1, "one star for finishing")
	check(SaveData.stars_for(6000, false) == 2, "two stars at 6000 points")
	check(SaveData.stars_for(0, true) == 2, "boss kill alone gives two stars")
	check(SaveData.stars_for(7000, true) == 3, "boss kill + 7000 points = three stars")

	var old_best: int = SaveData.best_score
	var old_runs: int = SaveData.runs
	var old_stars: int = SaveData.best_stars
	SaveData.best_score = 0
	SaveData.best_stars = 0
	SaveData.runs = 0
	var first: bool = SaveData.submit(4200, 5, 12, false)
	var second: bool = SaveData.submit(3100, 2, 8, false)
	check(first and not second, "submit reports new best only when beaten")
	check(SaveData.best_score == 4200 and SaveData.runs == 2, "best score and run counter persist")
	SaveData.load_data()
	check(SaveData.best_score == 4200, "save file roundtrip")
	SaveData.best_score = old_best
	SaveData.best_stars = old_stars
	SaveData.runs = old_runs
	SaveData.save_data()

func _test_degrade_guard() -> void:
	var g = DEGRADE_SCRIPT.new()
	add_child(g)
	# 大幅移动 + 100 ms 一帧（10 Hz）：连续 3 次间隔 > 50 ms 判定降级
	var t := 0.0
	for i in 6:
		var dir := 1.0 if i % 2 == 0 else -1.0
		g.feed(t, Vector2(dir * 0.95, 0.0), 0.0, 0)
		t += 0.10
	check(g.degraded and g.streak >= 3, "10 Hz large movement triggers degradation")

	g.reset()
	# 静止与微调：不应误判
	t = 0.0
	for i in 8:
		g.feed(t, Vector2(0.0, 0.0), 0.0, 0)
		t += 0.10
	for i in 8:
		var jitter := 0.30 + 0.04 * float(i % 2)
		g.feed(t, Vector2(jitter, 0.0), 0.0, 0)
		t += 0.10
	check(not g.degraded, "idle and tiny stick jitter never trigger degradation")

	g.reset()
	# 100 Hz 连续输入：间隔 <= 50 ms，不判定降级
	t = 0.0
	for i in 20:
		var dir := 1.0 if i % 2 == 0 else -1.0
		g.feed(t, Vector2(dir * 0.95, 0.0), 0.0, 0)
		t += 0.016
	check(not g.degraded and g.streak == 0, "100 Hz input keeps the guard clean")

	# 降级后恢复到快速输入 → recovered()
	t = 10.0
	g.feed(t, Vector2(0.0, 0.0), 0.0, 0)
	t += 0.10
	g.feed(t, Vector2(0.9, 0.0), 0.0, 1)
	t += 0.10
	g.feed(t, Vector2(-0.9, 0.0), 0.0, 0)
	t += 0.10
	g.feed(t, Vector2(0.9, 0.0), 0.0, 1)
	t += 0.10
	g.feed(t, Vector2(-0.9, 0.0), 0.0, 0)
	check(g.degraded, "guard degrades again in the new sample window")
	for i in 3:
		t += 0.016
		g.feed(t, Vector2(0.9 if i % 2 == 0 else -0.9, 0.0), 0.0, 0)
	check(g.recovered(), "fast input marks the guard as recovered")
	g.reset()
	check(not g.degraded and g.streak == 0, "reset clears degradation state")
	g.queue_free()

func _test_main_flow() -> void:
	var main = MAIN_SCENE.instantiate()
	add_child(main)
	await get_tree().process_frame
	check(main.state == 0, "starts in menu")

	# 随机武器 + 规则 3 选 1
	main.start_run()
	check(main.state == 1, "start_run opens the rule choice")
	check(main.weapon.has("id"), "a starting weapon was rolled")
	check(main.choice_cards.size() == 3 and main.choice_kind == "rule", "three rule cards offered")
	main.choose(1)
	check(main.state == 2, "choosing a rule starts play")
	check(String(main.rule["id"]) == "overclock", "chosen rule is applied")
	check(is_equal_approx(main.time_left, 90.0), "round starts at 90s")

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

	# 固定波表：15 s 首次过载（还没攒满则强制触发）
	main.start_round()
	main.overdrive_uses = 0
	main.overdrive = 0.0
	main._apply_wave({"t": 15.0, "type": "overload"})
	check(main.overdrive_uses == 1 and main.fx.shockwave_active(), "wave table guarantees the first overload at 15s")

	# 精英 + 词缀 3 选 1 + 掉落武器升级
	main.start_round()
	main._begin_affix_choice()
	check(main.state == 1 and main.choice_kind == "affix", "elite affix choice opens")
	main.choose(0)
	check(main.state == 2 and main.elite_spawned, "choosing an affix resumes play")
	var elite = null
	for e in main.enemies:
		if e.elite:
			elite = e
	check(elite != null, "elite spawned after choosing an affix")
	check(String(main.affix["id"]) == "bulwark", "chosen affix attached to the elite")
	var lvl_before: int = main.weapon_level
	main._kill_enemy(elite, false)
	check(main.ordnance.drops.size() == 1, "elite drops a weapon upgrade")
	main._on_drop_collected(main.player.position)
	check(main.weapon_level == mini(lvl_before + 1, 3), "weapon upgrade raises level")
	check(main.kills >= 1, "elite kill counted")

	# Boss：弹反破盾 → 核心雨 → 输出窗口
	main.start_round()
	main._apply_wave({"t": 60.0, "type": "boss"})
	check(main.boss != null and is_instance_valid(main.boss), "boss spawns at the 60s mark")
	check(int(main.boss.shield) == 3, "boss starts with three shield layers")
	main.boss.position = main.player.position + Vector2(60.0, 0.0)
	main.player.try_parry()
	main._on_boss_slam(main.boss)
	check(main.parries >= 1 and int(main.boss.shield) == 2, "parrying a boss slam strips one shield layer")
	main.boss.take_shield_hit()
	main.boss.take_shield_hit()
	check(int(main.boss.shield) == 0 and main.boss.vulnerable(), "boss shield fully broken")
	check(main.ordnance.cores.size() == 14, "core rain spawns 14 cores on shield break")
	var before_cores: int = main.cores_collected
	main._on_core_collected(main.player.position)
	check(main.cores_collected == before_cores + 1, "cores are collected and counted")
	var score_before: float = main.score
	main._on_weapon_hit_boss(150.0, main.boss.position)
	check(main.state == 4, "boss death ends the run")
	check(main.boss_down and main.score > score_before, "boss kill grants bonus score")
	check(main.stars >= 2, "boss kill yields at least two stars")

	# 结算：最高分、三星、重开
	main.start_round()
	main.score = 7000.0
	main.boss_down = true
	main._finish_round("TEST")
	check(main.state == 4, "finish_round switches to result")
	check(is_equal_approx(Engine.time_scale, 1.0), "result resets time scale")
	check(main.stars == 3, "7000 points + boss kill = three stars")
	check(SaveData.best_score >= 7000, "result submits the high score")
	main.restart()
	check(main.state == 1, "restart opens a fresh rule choice")
	check(is_equal_approx(main.time_left, 90.0), "restart resets the 90s timer")

	# 10 Hz 降级 → 自动暂停 → 3-2-1 恢复
	main.choose(0)
	main._enter_pause()
	check(main.state == 3, "degradation auto-pauses the run")
	main.pause_waiting = false
	main.pause_countdown = 3.0
	main._tick_paused(1.0)
	check(main.state == 3 and main.pause_countdown > 1.0, "3-2-1 countdown keeps the run paused")
	main.pause_countdown = 0.02
	main._tick_paused(0.05)
	check(main.state == 2, "countdown reaching zero resumes play")
	check(main._degrade_cd > 0.0, "resume arms a degradation cooldown")

	# 计时结束
	main.time_left = 0.02
	main._process(0.05)
	check(main.state == 4, "timer expiry ends the round")
	check(main.result_title == "TIME UP", "timer expiry reason recorded")

	# 映射面板的“按一下绑定”路径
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
	await get_tree().process_frame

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
	check(m.state == 2 or m.state == 4 or m.state == 3, "soak: run still valid")
	m.queue_free()
	await get_tree().process_frame
