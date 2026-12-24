extends Control
## HUD：计时/分数/连杀/过载/血量/冲刺 + HID 调试叠加层 + 轴键映射面板。
## 文本一律英文，避免 Windows 默认字体缺少中文字形导致方块。

const VIEW := Vector2(1280.0, 720.0)
const ST_MENU := 0
const ST_CHOICE := 1
const ST_PLAY := 2
const ST_PAUSED := 3
const ST_RESULT := 4

const COL_TEXT := Color(0.83, 0.91, 0.97)
const COL_DIM := Color(0.40, 0.48, 0.57)
const COL_ACCENT := Color(0.35, 0.95, 0.82)
const COL_WARN := Color(1.0, 0.36, 0.46)
const COL_GOLD := Color(1.0, 0.76, 0.30)
const COL_VIOLET := Color(0.78, 0.49, 1.0)

const ROWS := [
	{"label": "MOVE X", "kind": "axis", "key": "axis_move_x", "inv": "invert_move_x"},
	{"label": "MOVE Y", "kind": "axis", "key": "axis_move_y", "inv": "invert_move_y"},
	{"label": "AIM X", "kind": "axis", "key": "axis_aim_x", "inv": "invert_aim_x"},
	{"label": "AIM Y", "kind": "axis", "key": "axis_aim_y", "inv": "invert_aim_y"},
	{"label": "TRIGGER", "kind": "axis", "key": "axis_trigger", "inv": "invert_trigger"},
	{"label": "PARRY BUTTON", "kind": "button", "key": "btn_parry", "inv": ""},
	{"label": "DASH BUTTON", "kind": "button", "key": "btn_dash", "inv": ""},
	{"label": "DEBUG BUTTON", "kind": "button", "key": "btn_debug", "inv": ""},
	{"label": "RESTART BUTTON", "kind": "button", "key": "btn_restart", "inv": ""},
]

var main: Node
var debug_visible := false
var panel_open := false

var _font: Font
var _hits: Array[Dictionary] = []
var _armed := -1
var _arm_axes: PackedFloat32Array = PackedFloat32Array()
var _arm_buttons: PackedInt32Array = PackedInt32Array()
var _flash := 0.0
var _flash_color := Color.WHITE
var _flash_strength := 1.0
var _frame_ms := 16.6
var _last_usec := 0
var _history: Array[float] = []

func _ready() -> void:
	_font = ThemeDB.fallback_font
	_last_usec = Time.get_ticks_usec()

func _process(delta: float) -> void:
	var now := Time.get_ticks_usec()
	var frame_ms := float(now - _last_usec) / 1000.0
	_last_usec = now
	_frame_ms = lerpf(_frame_ms, frame_ms, 0.12)
	_history.push_back(frame_ms)
	if _history.size() > 120:
		_history.pop_front()
	_flash = maxf(0.0, _flash - delta * 2.2)
	if panel_open and _armed >= 0:
		_poll_binding()
	queue_redraw()

func _input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if not panel_open:
			if main != null and int(main.state) == ST_MENU:
				main.start_run()
				get_viewport().set_input_as_handled()
			return
		var pos: Vector2 = event.position
		for hit in _hits:
			var r: Rect2 = hit["rect"]
			if r.has_point(pos):
				if String(hit["action"]) == "choose":
					if main != null and main.has_method("choose"):
						main.choose(int(hit["row"]))
						get_viewport().set_input_as_handled()
						return
					return
				_activate(hit)
				get_viewport().set_input_as_handled()
				return
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE and panel_open:
			panel_open = false
			_armed = -1
			get_viewport().set_input_as_handled()
		elif panel_open and event.keycode >= KEY_1 and event.keycode <= KEY_9:
			var idx := int(event.keycode) - KEY_1
			if idx < ROWS.size():
				_arm(idx)
				get_viewport().set_input_as_handled()

func toggle_panel() -> void:
	panel_open = not panel_open
	_armed = -1
	queue_redraw()

func flash(color: Color, strength := 1.0) -> void:
	_flash_color = color
	_flash_strength = strength
	_flash = 1.0

func _draw() -> void:
	_hits.clear()
	if _font == null or main == null:
		return

	if _flash > 0.0:
		draw_rect(Rect2(Vector2.ZERO, VIEW), Color(_flash_color.r, _flash_color.g, _flash_color.b, 0.16 * _flash_strength * _flash))
	if float(main.slowmo) > 0.0:
		draw_rect(Rect2(Vector2.ZERO, VIEW), Color(0.40, 0.78, 1.0, 0.055))

	match int(main.state):
		ST_MENU:
			_draw_menu()
		ST_CHOICE:
			_draw_choice()
		ST_PLAY:
			_draw_hud()
		ST_PAUSED:
			_draw_hud()
			_draw_pause()
		ST_RESULT:
			_draw_hud()
			_draw_result()

	if debug_visible and not panel_open:
		_draw_debug()
	if panel_open:
		_draw_panel()

# —— 常规 HUD ——

func _draw_hud() -> void:
	var pulse := 0.5 + 0.5 * sin(Time.get_ticks_msec() / 300.0)

	# 分数
	_txt(Vector2(40.0, 54.0), "SCORE", 11, COL_DIM)
	_txt(Vector2(40.0, 92.0), "%06d" % int(main.score), 34, COL_TEXT)
	_txt(Vector2(40.0, 114.0), "KILLS %02d   PARRIES %02d" % [int(main.kills), int(main.parries)], 11, COL_DIM)

	# 计时
	var total := int(ceil(float(main.time_left)))
	var mm := clampi(total / 60, 0, 99)
	var ss := clampi(total % 60, 0, 59)
	var time_col := COL_TEXT
	if float(main.time_left) <= 10.0:
		time_col = COL_WARN.lerp(Color.WHITE, pulse * 0.45)
	_txt_c(640.0, 78.0, "%02d:%02d" % [mm, ss], 48, time_col)
	var bar := Rect2(540.0, 92.0, 200.0, 4.0)
	draw_rect(bar, Color(0.12, 0.18, 0.24))
	draw_rect(Rect2(bar.position, Vector2(bar.size.x * clampf(float(main.time_left) / 90.0, 0.0, 1.0), bar.size.y)), COL_ACCENT)
	_txt_c(640.0, 112.0, String(main.act_label), 10, COL_DIM)
	if float(main.slowmo) > 0.0:
		_txt_c(640.0, 130.0, "SLOW MOTION", 10, COL_ACCENT)

	_draw_loadout_strip()
	_draw_boss_bar()

	# 连杀
	_txt_r(1240.0, 54.0, "COMBO", 11, COL_DIM)
	var combo := int(main.combo)
	var combo_col := COL_GOLD if combo > 0 else COL_DIM
	_txt_r(1240.0, 92.0, "x%d" % combo, 32, combo_col)
	var combo_frac := clampf(float(main.comboTimer) / 3.5, 0.0, 1.0)
	var cbar := Rect2(1080.0, 104.0, 160.0, 3.0)
	draw_rect(cbar, Color(0.12, 0.18, 0.24))
	draw_rect(Rect2(cbar.position, Vector2(cbar.size.x * combo_frac, cbar.size.y)), COL_GOLD)

	# 血量与冲刺
	_txt(Vector2(42.0, 632.0), "CORE", 10, COL_DIM)
	for i in 3:
		var center := Vector2(92.0 + i * 26.0, 628.0)
		var alive := i < int(main.player.health)
		_diamond(center, 9.0, COL_ACCENT if alive else Color(0.20, 0.26, 0.32), alive)
	_txt(Vector2(42.0, 668.0), "DASH", 10, COL_DIM)
	for i in 2:
		var rect := Rect2(90.0 + i * 30.0, 658.0, 22.0, 9.0)
		var has := i < int(main.player.dash_charges)
		draw_rect(rect, COL_ACCENT if has else Color(0.20, 0.26, 0.32))
		draw_rect(rect, Color(0.55, 0.95, 0.90, 0.45), false, 1.0)

	# 过载
	var od_rect := Rect2(400.0, 668.0, 420.0, 9.0)
	draw_rect(od_rect, Color(0.12, 0.09, 0.18))
	if int(main.overdrive_uses) < 3:
		var frac := clampf(float(main.overdrive), 0.0, 1.0)
		draw_rect(Rect2(od_rect.position, Vector2(od_rect.size.x * frac, od_rect.size.y)), COL_VIOLET)
		if frac >= 0.999:
			draw_rect(od_rect, Color(1, 1, 1, 0.4 + 0.4 * pulse), false, 1.0)
		_txt(Vector2(400.0, 656.0), "OVERDRIVE  %d/3" % int(main.overdrive_uses), 10, COL_DIM)
		_txt_r(820.0, 656.0, "%d%%" % int(frac * 100.0), 10, COL_VIOLET)
	else:
		_txt(Vector2(400.0, 656.0), "OVERDRIVE", 10, Color(0.30, 0.26, 0.40))
		_txt_r(820.0, 656.0, "SPENT", 10, Color(0.30, 0.26, 0.40))

	# 操作提示
	if not debug_visible:
		_txt_r(1240.0, 640.0, "F1  HID DEBUG", 10, COL_DIM)
		_txt_r(1240.0, 658.0, "F2  AXIS / BUTTON MAP", 10, COL_DIM)
		_txt_r(1240.0, 690.0, "SPACE / TRIG  PARRY     SHIFT / B  DASH", 10, COL_DIM)
		_txt_r(1240.0, 706.0, "R  RESTART", 10, Color(0.30, 0.36, 0.44))

func _draw_menu() -> void:
	var t := Time.get_ticks_msec() / 1000.0
	var pulse := 0.5 + 0.5 * sin(t * 3.0)

	draw_rect(Rect2(Vector2.ZERO, VIEW), Color(0.008, 0.012, 0.024, 0.66))
	_txt_c(640.0, 236.0, "VECTOR CORE", 76, COL_TEXT)
	_txt_c(640.0, 270.0, "FULL RUN  //  3 ACTS  //  90 SECONDS", 14, COL_ACCENT)
	draw_line(Vector2(500.0, 290.0), Vector2(780.0, 290.0), Color(0.35, 0.95, 0.82, 0.35), 1.0)

	var lines := [
		["LEFT STICK / WASD", "MOVE"],
		["RIGHT STICK / MOUSE", "AIM"],
		["TRIGGER / SPACE / LMB", "PARRY"],
		["B / SHIFT", "DASH"],
	]
	var y := 362.0
	for pair in lines:
		_txt(Vector2(474.0, y), pair[0], 14, COL_TEXT)
		_txt_r(806.0, y, pair[1], 11, COL_ACCENT)
		y += 27.0
	_txt_c(640.0, y + 12.0, "RANDOM STARTING WEAPON  //  THEN PICK 1 OF 3 ARENA RULES", 11, COL_ACCENT)
	_txt_c(640.0, y + 34.0, "F1  HID DEBUG        F2  AXIS & BUTTON MAP", 11, COL_DIM)
	if int(main.best_score) > 0:
		_txt_c(640.0, y + 58.0, "LOCAL BEST  %06d" % int(main.best_score), 12, COL_GOLD)

	var pad_col := COL_ACCENT if InputHub.device >= 0 else COL_WARN
	var pad_txt := "NO PAD  //  KEYBOARD + MOUSE ONLY"
	if InputHub.device >= 0:
		pad_txt = "PAD %d  //  %s" % [InputHub.device, InputHub.device_label]
	_txt_c(640.0, 546.0, pad_txt, 12, pad_col)
	_txt_c(640.0, 566.0, "DEFAULT AXES  LX 0  LY 1  AIM 2/3  TRIG 4   —   CONFIRM IN F2", 10, COL_DIM)

	var prompt := "PRESS ENTER  /  PAD A  /  CLICK TO START"
	var prompt_col := Color(COL_TEXT.r, COL_TEXT.g, COL_TEXT.b, 0.55 + 0.45 * pulse)
	_txt_c(640.0, 620.0, prompt, 19, prompt_col)
	_txt_c(640.0, 646.0, "THE TRIGGER IS SELF-CENTERING: TAP IT, DO NOT HOLD", 10, COL_DIM)

func _draw_result() -> void:
	var pulse := 0.5 + 0.5 * sin(Time.get_ticks_msec() / 300.0)
	draw_rect(Rect2(Vector2.ZERO, VIEW), Color(0.008, 0.012, 0.024, 0.72))
	draw_rect(Rect2(356.0, 150.0, 568.0, 496.0), Color(0.012, 0.020, 0.034, 0.88))
	draw_rect(Rect2(356.0, 150.0, 568.0, 496.0), Color(0.28, 0.50, 0.56, 0.45), false, 1.0)

	var title := String(main.result_title)
	var title_col := COL_WARN if title == "CORE BREACH" else COL_ACCENT
	_txt_c(640.0, 226.0, title, 58, title_col)
	_txt_c(640.0, 252.0, "FINAL SCORE", 11, COL_DIM)
	_txt_c(640.0, 318.0, "%06d" % int(main.score), 62, COL_TEXT)

	var used := 90.0 - float(main.time_left)
	var um := int(used) / 60
	var us := int(used) % 60
	var rows := [
		["KILLS", "%d" % int(main.kills)],
		["PARRIES", "%d" % int(main.parries)],
		["MAX COMBO", "x%d" % int(main.max_combo)],
		["CORES COLLECTED", "%d" % int(main.cores_collected)],
		["SURVIVED", "%02d:%02d" % [um, us]],
	]
	var y := 402.0
	for pair in rows:
		_txt(Vector2(500.0, y), pair[0], 11, COL_DIM)
		_txt_r(780.0, y, pair[1], 16, COL_TEXT)
		y += 26.0

	# 三星
	for i in 3:
		var c := Vector2(596.0 + i * 44.0, 352.0)
		var on := i < int(main.stars)
		_diamond(c, 12.0, COL_GOLD if on else Color(0.20, 0.24, 0.30), on)
	_txt_c(640.0, 376.0, "%d / 3 STARS" % int(main.stars), 10, COL_DIM)

	var best_line := "LOCAL BEST  %06d" % int(main.best_score)
	var best_col := COL_DIM
	if bool(main.new_best):
		best_line = "NEW BEST  %06d" % int(main.best_score)
		best_col = COL_GOLD
	_txt_c(640.0, 548.0, best_line, 14, best_col)

	var prompt := "R  /  PAD A  /  CLICK TO RUN AGAIN"
	var prompt_col := Color(COL_TEXT.r, COL_TEXT.g, COL_TEXT.b, 0.55 + 0.45 * pulse)
	_txt_c(640.0, 600.0, prompt, 19, prompt_col)
	_txt_c(640.0, 626.0, "F2  REMAP AXES & BUTTONS", 10, COL_DIM)

# —— 本轮新增：装备条 / Boss 血条 / 3 选 1 / 降级暂停 / 三星 ——

func _draw_loadout_strip() -> void:
	var wname := "-"
	if not main.weapon.is_empty():
		wname = "%s  LV%d" % [String(main.weapon["name"]), int(main.weapon_level)]
	_txt(Vector2(40.0, 142.0), "WEAPON", 9, COL_DIM)
	_txt(Vector2(40.0, 160.0), wname, 14, COL_TEXT)
	if not main.weapon.is_empty():
		_txt(Vector2(40.0, 174.0), String(main.weapon.get("tag", "")), 9, COL_DIM)

	if not main.rule.is_empty():
		_txt_r(1240.0, 142.0, "RULE", 9, COL_DIM)
		_txt_r(1240.0, 160.0, String(main.rule.get("name", "")), 14, COL_TEXT)
		_txt_r(1240.0, 174.0, String(main.rule.get("tag", "")), 9, COL_DIM)
	if not main.affix.is_empty() and bool(main.elite_spawned):
		_txt_r(1240.0, 190.0, "AFFIX  %s" % String(main.affix.get("name", "")), 9, COL_GOLD)
	if int(main.cores_collected) > 0:
		_txt(Vector2(40.0, 190.0), "CORES %d" % int(main.cores_collected), 9, COL_GOLD)

func _draw_boss_bar() -> void:
	var b = main.boss
	if b == null or not is_instance_valid(b) or not b.alive:
		return
	var rect := Rect2(440.0, 152.0, 400.0, 8.0)
	draw_rect(rect, Color(0.18, 0.10, 0.08))
	var frac := clampf(float(b.hp) / maxf(float(b.max_hp), 1.0), 0.0, 1.0)
	var col := Color(1.0, 0.52, 0.30) if not b.vulnerable() else Color(1.0, 0.82, 0.42)
	draw_rect(Rect2(rect.position, Vector2(rect.size.x * frac, rect.size.y)), col)
	draw_rect(rect, Color(1.0, 0.72, 0.45, 0.55), false, 1.0)
	_txt_c(640.0, 146.0, "VECTOR CORE // BOSS", 10, Color(1.0, 0.72, 0.45))
	for i in 3:
		var c := Vector2(452.0 + i * 18.0, 174.0)
		var on := i < int(b.shield)
		_diamond(c, 5.0, Color(0.55, 0.85, 1.0) if on else Color(0.18, 0.22, 0.28), on)
	if b.vulnerable():
		# 破盾瞬间已有世界内飘字，这里不再重复一行，避免和飘字叠在一起。
		pass
	else:
		_txt_c(640.0, 210.0, "PARRY ITS SLAM TO STRIP SHIELDS", 9, COL_DIM)

func _draw_choice() -> void:
	draw_rect(Rect2(Vector2.ZERO, VIEW), Color(0.004, 0.008, 0.016, 0.82))
	var is_rule := String(main.choice_kind) == "rule"
	var title := "CHOOSE ARENA RULE" if is_rule else "CHOOSE ELITE AFFIX"
	var sub := ""
	if is_rule:
		if not main.weapon.is_empty():
			sub = "STARTING WEAPON  %s  //  %s" % [String(main.weapon["name"]), String(main.weapon.get("tag", ""))]
	else:
		sub = "THE ELITE ARRIVES AT 30s  //  YOU PICK WHAT IT CARRIES"
	_txt_c(640.0, 148.0, title, 40, COL_TEXT)
	_txt_c(640.0, 176.0, sub, 12, COL_ACCENT)
	if is_rule:
		_txt_c(640.0, 196.0, "EVERY RUN ROLLS A RANDOM WEAPON — THIS IS THE ONE YOU GOT", 9, COL_DIM)
	else:
		_txt_c(640.0, 196.0, "THE AFFIX IS PERMANENT FOR THIS ELITE — PICK WHAT YOU CAN EXPLOIT", 9, COL_DIM)

	var cards: Array = main.choice_cards
	for i in cards.size():
		var card: Dictionary = cards[i]
		var x := 150.0 + float(i) * 336.0
		var rect := Rect2(x, 222.0, 300.0, 290.0)
		var chosen := i == int(main.choice_index)
		draw_rect(rect, Color(0.014, 0.026, 0.042, 0.96))
		draw_rect(rect, Color(0.38, 0.92, 0.80, 0.85) if chosen else Color(0.22, 0.38, 0.46, 0.7), false, 2.0 if chosen else 1.0)
		_txt_c(rect.get_center().x, 262.0, "%d" % (i + 1), 30, COL_ACCENT)
		_txt_c(rect.get_center().x, 302.0, String(card.get("name", "?")), 19, COL_TEXT)
		_txt_c(rect.get_center().x, 326.0, String(card.get("tag", "")), 10, COL_GOLD)
		draw_line(Vector2(rect.position.x + 30.0, 342.0), Vector2(rect.end.x - 30.0, 342.0), Color(0.20, 0.34, 0.40), 1.0)
		_draw_wrapped(rect.get_center().x, 374.0, String(card.get("desc", "")), 12, COL_TEXT, 26)
		_txt_c(rect.get_center().x, 490.0, "KEY %d   /   %s   /   CLICK" % [i + 1, ["A", "B", "C"][i]], 9, COL_DIM)
		_hits.append({"rect": rect, "action": "choose", "key": "", "row": i})

	_txt_c(640.0, 548.0, "PAD:  A = 1     B = 2     C = 3", 13, COL_TEXT)
	_txt_c(640.0, 572.0, "SAME THREE PHYSICAL KEYS ARE YOUR ENTIRE 3-CHOICE INPUT", 9, COL_DIM)

func _draw_pause() -> void:
	var pulse := 0.5 + 0.5 * sin(Time.get_ticks_msec() / 220.0)
	draw_rect(Rect2(Vector2.ZERO, VIEW), Color(0.03, 0.01, 0.0, 0.55))
	var panel := Rect2(350.0, 236.0, 580.0, 232.0)
	draw_rect(panel, Color(0.020, 0.028, 0.044, 0.97))
	draw_rect(panel, Color(1.0, 0.55, 0.25, 0.65), false, 1.5)
	_txt_c(640.0, 284.0, "INPUT RATE DEGRADED", 30, Color(1.0, 0.62, 0.30))
	_txt_c(640.0, 312.0, "PAD REPORTING BELOW 20 Hz — GAME AUTO PAUSED", 11, COL_DIM)
	draw_line(Vector2(400.0, 332.0), Vector2(880.0, 332.0), Color(1.0, 0.55, 0.25, 0.35), 1.0)

	if bool(main.pause_waiting):
		_txt_c(640.0, 384.0, "MOVE THE STICK OR PRESS A BUTTON TO RECOVER", 14, COL_TEXT)
		var dots := int(Time.get_ticks_msec() / 260.0) % 4
		_txt_c(640.0, 424.0, ".".repeat(dots), 26, Color(1.0, 0.62, 0.30, 0.6 + 0.4 * pulse))
	else:
		var n := maxi(int(ceil(float(main.pause_countdown))), 1)
		_txt_c(640.0, 424.0, "%d" % n, 86, Color(0.55, 0.95, 0.88, 0.5 + 0.5 * pulse))
		_txt_c(640.0, 452.0, "RESUME", 11, COL_DIM)
	_txt_c(640.0, 600.0, "PROTECTION TRIGGERS ON 3 CONSECUTIVE INPUT GAPS > 50 ms", 9, COL_DIM)

func _draw_wrapped(center_x: float, top_y: float, text: String, size: int, color: Color, max_chars: int) -> void:
	var y := top_y
	# 两个空格以上作为强制换行（卡面用 "   " 分隔两句效果）。
	for part in text.split("  ", false):
		var words := String(part).strip_edges().split(" ", false)
		var line := ""
		for w in words:
			var candidate := String(w) if line == "" else line + " " + String(w)
			if candidate.length() > max_chars and line != "":
				_txt_c(center_x, y, line, size, color)
				y += float(size) + 7.0
				line = String(w)
			else:
				line = candidate
		if line != "":
			_txt_c(center_x, y, line, size, color)
			y += float(size) + 7.0

# —— HID 调试叠加层 ——

func _draw_debug() -> void:
	var panel := Rect2(846.0, 196.0, 410.0, 500.0)
	draw_rect(panel, Color(0.01, 0.02, 0.035, 0.95))
	draw_rect(panel, Color(0.30, 0.55, 0.62, 0.55), false, 1.0)

	var x := panel.position.x + 16.0
	var y := panel.position.y + 26.0
	_txt(Vector2(x, y), "HID DEBUG // F1", 14, COL_ACCENT)
	y += 18.0
	var dev_txt := "NO PAD"
	if InputHub.device >= 0:
		dev_txt = "PAD %d  %s" % [InputHub.device, InputHub.device_label]
	_txt(Vector2(x, y), dev_txt.substr(0, 48), 10, COL_TEXT)
	y += 22.0

	for i in InputHub.raw_axes.size():
		var v: float = InputHub.raw_axes[i]
		var tag := _axis_tags(i)
		var col := COL_ACCENT if tag != "" else COL_DIM
		_txt(Vector2(x, y + 4.0), "AX%d" % i, 10, col)
		var bx := x + 40.0
		var bw := 138.0
		draw_rect(Rect2(bx, y - 4.0, bw, 9.0), Color(0.07, 0.10, 0.14))
		draw_line(Vector2(bx + bw * 0.5, y - 6.0), Vector2(bx + bw * 0.5, y + 6.0), Color(0.28, 0.36, 0.44), 1.0)
		var fill := absf(v) * bw * 0.5
		var fx := bx + bw * 0.5 if v >= 0.0 else bx + bw * 0.5 - fill
		draw_rect(Rect2(fx, y - 2.0, fill, 5.0), col)
		_txt(Vector2(bx + bw + 8.0, y + 4.0), "%+.2f" % v, 10, COL_TEXT)
		_txt(Vector2(bx + bw + 52.0, y + 4.0), tag, 9, col)
		y += 24.0

	y += 6.0
	_txt(Vector2(x, y), "BUTTONS", 10, COL_DIM)
	y += 6.0
	for i in 16:
		var col_i := i % 8
		var row_i := i / 8
		var cell := Rect2(x + col_i * 30.0, y + row_i * 25.0, 26.0, 20.0)
		var pressed: bool = i < InputHub.raw_buttons.size() and InputHub.raw_buttons[i] == 1
		var mapped := _button_mapped(i)
		draw_rect(cell, Color(0.22, 0.52, 0.48) if pressed else Color(0.08, 0.12, 0.16))
		draw_rect(cell, COL_GOLD if mapped else Color(0.20, 0.28, 0.34), false, 1.0)
		_txt_c(cell.get_center().x, cell.position.y + 14.0, "%d" % i, 10, COL_TEXT if pressed else COL_DIM)
	y += 58.0

	var btn_map := "PARRY %d   DASH %d   DEBUG %d   RESTART %d" % [
		int(HidMap.getv("btn_parry")), int(HidMap.getv("btn_dash")),
		int(HidMap.getv("btn_debug")), int(HidMap.getv("btn_restart")),
	]
	_txt(Vector2(x, y), btn_map, 9, COL_DIM)
	y += 20.0
	_txt(Vector2(x, y), "TRIG %+.2f  THR %.2f  %s" % [InputHub.trigger_value, float(HidMap.getv("trigger_threshold")), "CROSSED" if absf(InputHub.trigger_value) >= float(HidMap.getv("trigger_threshold")) else "idle"], 10, COL_TEXT)
	y += 18.0
	_txt(Vector2(x, y), "AXIS CHG/s %d    FPS %d" % [int(InputHub.axis_rate()), Engine.get_frames_per_second()], 10, COL_TEXT)
	y += 18.0
	_txt(Vector2(x, y), "FRAME %.1f ms    MOUSE %s" % [_frame_ms, "YES" if InputHub.using_mouse else "NO"], 10, COL_TEXT)
	y += 18.0
	var lat := float(main.player.last_parry_latency_ms)
	var lat_txt := "LAST PARRY LATENCY --"
	if lat > 0.0:
		lat_txt = "LAST PARRY LATENCY %.1f ms" % lat
	_txt(Vector2(x, y), lat_txt, 10, COL_TEXT)

	# 帧时间曲线
	var gx := x
	var gy := panel.end.y - 46.0
	_txt(Vector2(gx, gy - 6.0), "FRAME TIME  (16.6 ms baseline)", 8, COL_DIM)
	draw_rect(Rect2(gx, gy, 366.0, 34.0), Color(0.05, 0.07, 0.10))
	draw_line(Vector2(gx, gy + 16.6), Vector2(gx + 366.0, gy + 16.6), Color(0.25, 0.32, 0.38), 1.0)
	for i in _history.size():
		var h := clampf(_history[i] / 33.0, 0.0, 1.0) * 32.0
		var col := COL_ACCENT if _history[i] <= 20.0 else COL_WARN
		draw_line(Vector2(gx + i * 3.0, gy + 33.0), Vector2(gx + i * 3.0, gy + 33.0 - h), col, 2.0)

func _axis_tags(i: int) -> String:
	var tags: Array[String] = []
	if i == int(HidMap.getv("axis_move_x")):
		tags.append("LX")
	if i == int(HidMap.getv("axis_move_y")):
		tags.append("LY")
	if i == int(HidMap.getv("axis_aim_x")):
		tags.append("RX")
	if i == int(HidMap.getv("axis_aim_y")):
		tags.append("RY")
	if i == int(HidMap.getv("axis_trigger")):
		tags.append("TRIG")
	return " ".join(tags)

func _button_mapped(i: int) -> bool:
	return i == int(HidMap.getv("btn_parry")) or i == int(HidMap.getv("btn_dash")) \
		or i == int(HidMap.getv("btn_debug")) or i == int(HidMap.getv("btn_restart"))

# —— 轴键映射面板 ——

func _draw_panel() -> void:
	draw_rect(Rect2(Vector2.ZERO, VIEW), Color(0.005, 0.008, 0.015, 0.72))
	var panel := Rect2(250.0, 56.0, 780.0, 560.0)
	draw_rect(panel, Color(0.016, 0.026, 0.042, 0.98))
	draw_rect(panel, Color(0.32, 0.60, 0.66, 0.6), false, 1.0)

	var x := panel.position.x + 30.0
	_txt(Vector2(x, 96.0), "AXIS & BUTTON MAPPING", 20, COL_TEXT)
	_txt(Vector2(x, 116.0), "ARM A ROW, THEN MOVE THE AXIS / PRESS THE BUTTON.  CHANGES SAVE TO user://vector_core_input.cfg", 9, COL_DIM)

	_txt(Vector2(x, 152.0), "FUNCTION", 9, COL_DIM)
	_txt(Vector2(x + 210.0, 152.0), "CURRENT", 9, COL_DIM)
	_txt(Vector2(x + 330.0, 152.0), "BIND", 9, COL_DIM)
	_txt(Vector2(x + 510.0, 152.0), "LIVE", 9, COL_DIM)

	var y := 180.0
	for row_i in ROWS.size():
		var row: Dictionary = ROWS[row_i]
		var key: String = row["key"]
		var kind: String = row["kind"]
		var armed := _armed == row_i
		var label := String(row["label"])
		var value := ""
		var live := ""
		if kind == "axis":
			var idx := int(HidMap.getv(key))
			value = "AXIS %d" % idx
			live = "%+.2f" % InputHub.raw_axes[idx]
		else:
			var idx := int(HidMap.getv(key))
			value = "BTN %d" % idx
			live = "DOWN" if idx < InputHub.raw_buttons.size() and InputHub.raw_buttons[idx] == 1 else "up"
		_txt(Vector2(x, y), "%d. %s" % [row_i + 1, label], 12, COL_TEXT if armed else Color(0.72, 0.80, 0.88))
		_txt(Vector2(x + 210.0, y), value, 12, COL_ACCENT if armed else COL_TEXT)
		_txt(Vector2(x + 510.0, y), live, 10, COL_DIM)
		_button(Rect2(x + 330.0, y - 15.0, 82.0, 22.0), "WAITING" if armed else "BIND", armed, "bind", key, row_i)
		if String(row["inv"]) != "":
			var inv_on := bool(HidMap.getv(row["inv"]))
			_button(Rect2(x + 420.0, y - 15.0, 76.0, 22.0), "INV ON" if inv_on else "INV OFF", inv_on, "inv", String(row["inv"]))
		y += 30.0

	y += 10.0
	draw_line(Vector2(x, y - 16.0), Vector2(panel.end.x - 30.0, y - 16.0), Color(0.20, 0.30, 0.38), 1.0)
	_txt(Vector2(x, y), "TRIGGER THRESHOLD", 12, COL_TEXT)
	_txt(Vector2(x + 210.0, y), "%.2f" % float(HidMap.getv("trigger_threshold")), 12, COL_ACCENT)
	_button(Rect2(x + 330.0, y - 15.0, 28.0, 22.0), "-", false, "minus", "trigger_threshold")
	_button(Rect2(x + 362.0, y - 15.0, 28.0, 22.0), "+", false, "plus", "trigger_threshold")
	_txt(Vector2(x + 510.0, y), "SELF-CENTERING AXIS: RISING EDGE ONLY", 9, COL_DIM)
	y += 30.0
	_txt(Vector2(x, y), "STICK DEADZONE", 12, COL_TEXT)
	_txt(Vector2(x + 210.0, y), "%.2f" % float(HidMap.getv("stick_deadzone")), 12, COL_ACCENT)
	_button(Rect2(x + 330.0, y - 15.0, 28.0, 22.0), "-", false, "minus", "stick_deadzone")
	_button(Rect2(x + 362.0, y - 15.0, 28.0, 22.0), "+", false, "plus", "stick_deadzone")
	_txt(Vector2(x + 510.0, y), "RADIAL DEADZONE + RESCALE", 9, COL_DIM)

	y += 34.0
	var dev_txt := "NO PAD CONNECTED"
	if InputHub.device >= 0:
		dev_txt = "PAD %d  %s" % [InputHub.device, InputHub.device_label]
	_txt(Vector2(x, y), dev_txt.substr(0, 64), 10, COL_DIM)
	y += 18.0
	_txt(Vector2(x, y), "KEYS 1-9 ARM ROW   CLICK BIND   ESC / F2 CLOSE", 9, COL_DIM)

	_button(Rect2(x, panel.end.y - 44.0, 130.0, 26.0), "RESET DEFAULT", false, "reset")
	_button(Rect2(panel.end.x - 160.0, panel.end.y - 44.0, 130.0, 26.0), "CLOSE", false, "close")

func _button(rect: Rect2, label: String, active: bool, action: String, key := "", row := -1) -> void:
	if active:
		draw_rect(rect, Color(0.20, 0.46, 0.42))
	else:
		draw_rect(rect, Color(0.10, 0.16, 0.22))
	draw_rect(rect, Color(0.35, 0.60, 0.66, 0.55), false, 1.0)
	_txt_c(rect.get_center().x, rect.position.y + 15.0, label, 10, COL_TEXT if not active else Color.WHITE)
	_hits.append({"rect": rect, "action": action, "key": key, "row": row})

func _activate(hit: Dictionary) -> void:
	var action: String = hit["action"]
	match action:
		"bind":
			_arm(int(hit["row"]))
		"inv":
			HidMap.toggle_invert(String(hit["key"]))
		"minus":
			_nudge(String(hit["key"]), -1.0)
		"plus":
			_nudge(String(hit["key"]), 1.0)
		"reset":
			HidMap.reset_defaults()
			_armed = -1
		"close":
			panel_open = false
			_armed = -1
	if main != null and main.has_method("play_sfx"):
		main.play_sfx("ui", 1.3, -10.0)
	queue_redraw()

func _nudge(key: String, dir: float) -> void:
	if key == "trigger_threshold":
		HidMap.setv(key, clampf(float(HidMap.getv(key)) + dir * 0.05, 0.1, 0.95))
	else:
		HidMap.setv(key, clampf(float(HidMap.getv(key)) + dir * 0.02, 0.0, 0.6))

func _arm(row: int) -> void:
	_armed = row
	_arm_axes = InputHub.raw_axes.duplicate()
	_arm_buttons = InputHub.raw_buttons.duplicate()

func _poll_binding() -> void:
	var row: Dictionary = ROWS[_armed]
	var kind: String = row["kind"]
	if kind == "axis":
		var best := -1
		var best_delta := 0.40
		for i in InputHub.raw_axes.size():
			var base := _arm_axes[i] if i < _arm_axes.size() else 0.0
			var d := absf(InputHub.raw_axes[i] - base)
			if d > best_delta:
				best_delta = d
				best = i
		if best >= 0:
			HidMap.set_axis(String(row["key"]), best)
			_armed = -1
			if main != null:
				main.play_sfx("ui", 1.3, -10.0)
	else:
		for b in InputHub.raw_buttons.size():
			var was := _arm_buttons[b] if b < _arm_buttons.size() else 0
			if InputHub.raw_buttons[b] == 1 and was == 0:
				HidMap.set_button(String(row["key"]), b)
				_armed = -1
				if main != null:
					main.play_sfx("ui", 1.3, -10.0)
				break
	queue_redraw()

# —— 绘制小工具 ——

func _txt(pos: Vector2, text: String, size: int, color: Color) -> void:
	draw_string(_font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)

func _txt_c(center_x: float, baseline_y: float, text: String, size: int, color: Color) -> void:
	var w := _font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	draw_string(_font, Vector2(center_x - w * 0.5, baseline_y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)

func _txt_r(right_x: float, baseline_y: float, text: String, size: int, color: Color) -> void:
	var w := _font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	draw_string(_font, Vector2(right_x - w, baseline_y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)

func _diamond(center: Vector2, radius: float, color: Color, filled: bool) -> void:
	var pts := PackedVector2Array([
		center + Vector2(0.0, -radius),
		center + Vector2(radius, 0.0),
		center + Vector2(0.0, radius),
		center + Vector2(-radius, 0.0),
	])
	if filled:
		draw_colored_polygon(pts, color)
	pts.append(pts[0])
	draw_polyline(pts, color, 1.4, true)
