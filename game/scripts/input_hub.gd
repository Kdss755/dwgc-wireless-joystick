extends Node
## 统一输入层：把键盘/鼠标与通用 HID 手柄（原始轴索引）汇成一套意图。
## 轴索引全部来自 HidMap，不在这里写死；本层只做读取、死区、阈值与边沿判定。

signal device_changed(device_id: int, label: String)

const AXIS_SCAN := 8
const BUTTON_SCAN := 16
const DegradeGuard := preload("res://scripts/degrade_guard.gd")

## 键盘调试动作在运行时注册，避免依赖 project.godot 里手写 Input Map。
const ACTIONS := {
	"vc_left": [KEY_A, KEY_LEFT],
	"vc_right": [KEY_D, KEY_RIGHT],
	"vc_up": [KEY_W, KEY_UP],
	"vc_down": [KEY_S, KEY_DOWN],
	"vc_parry": [KEY_SPACE],
	"vc_dash": [KEY_SHIFT],
	"vc_debug": [KEY_F1],
	"vc_map": [KEY_F2],
	"vc_restart": [KEY_R],
	"vc_start": [KEY_ENTER, KEY_KP_ENTER],
	"vc_slot1": [KEY_1],
	"vc_slot2": [KEY_2],
	"vc_slot3": [KEY_3],
}

var device := -1
var device_label := "NO PAD"
var raw_axes: PackedFloat32Array = PackedFloat32Array()
var raw_buttons: PackedInt32Array = PackedInt32Array()
var move := Vector2.ZERO
var pad_move := Vector2.ZERO
var pad_aim := Vector2.ZERO
var pad_aim_active := false
var trigger_value := 0.0
var using_mouse := false

var parry_pressed := false
var dash_pressed := false
var debug_pressed := false
var map_pressed := false
var restart_pressed := false
var start_pressed := false
var slot_pressed := -1

## 10 Hz 降级检测器（A/B/C 三键同时用作 3 选 1 的快选）。
var guard: Node = null

var _prev_buttons: PackedInt32Array = PackedInt32Array()
var _trigger_held := false
var _prev_mouse_left := false
var _mouse_last_usec := 0
var _mouse_last_pos := Vector2(-1, -1)
var _axis_prev: PackedFloat32Array = PackedFloat32Array()
var _axis_changes := 0
var _axis_rate := 0.0
var _axis_rate_t := 0.0

func _ready() -> void:
	raw_axes.resize(AXIS_SCAN)
	_axis_prev.resize(AXIS_SCAN)
	raw_buttons.resize(BUTTON_SCAN)
	_prev_buttons.resize(BUTTON_SCAN)
	for i in _axis_prev.size():
		_axis_prev[i] = 999.0
	_register_actions()
	guard = DegradeGuard.new()
	add_child(guard)
	Input.joy_connection_changed.connect(_on_joy_connection_changed)
	_resolve_device()
	# 鼠标没真正动过之前不要抢瞄准，否则纯手柄玩家会被停在角落的光标带偏。
	_mouse_last_pos = get_viewport().get_mouse_position()
	_mouse_last_usec = Time.get_ticks_usec() - 10000000

func _process(delta: float) -> void:
	_resolve_device()
	_poll_pad()

	var now_us := Time.get_ticks_usec()
	_update_mouse(now_us)

	parry_pressed = false
	dash_pressed = false
	debug_pressed = false
	map_pressed = false
	restart_pressed = false
	start_pressed = false
	slot_pressed = -1

	# —— 键盘移动（与手柄并行，键盘有输入时优先）——
	var kx := float(Input.is_action_pressed("vc_right")) - float(Input.is_action_pressed("vc_left"))
	var ky := float(Input.is_action_pressed("vc_down")) - float(Input.is_action_pressed("vc_up"))
	var kb := Vector2(kx, ky)
	if kb.length() > 1.0:
		kb = kb.normalized()
	move = kb if kb.length() > 0.01 else pad_move

	# —— 手柄右杆瞄准 ——
	pad_aim = Vector2(_axis("axis_aim_x", "invert_aim_x"), _axis("axis_aim_y", "invert_aim_y"))
	var dz := float(HidMap.getv("stick_deadzone"))
	pad_aim_active = pad_aim.length() > maxf(0.22, dz)
	if pad_aim_active:
		using_mouse = false

	# —— 扳机：自回中轴，用 |值| 阈值 + 迟滞做“按一次” ——
	trigger_value = _axis("axis_trigger", "invert_trigger")
	var thr := float(HidMap.getv("trigger_threshold"))
	var mag := absf(trigger_value)
	if mag >= thr and not _trigger_held:
		parry_pressed = true
		_trigger_held = true
	elif mag < thr * 0.55:
		_trigger_held = false

	# —— 手柄按键边沿 ——
	if _edge(int(HidMap.getv("btn_parry"))):
		parry_pressed = true
		start_pressed = true
		slot_pressed = 0
	if _edge(int(HidMap.getv("btn_dash"))):
		dash_pressed = true
		slot_pressed = 1
	if _edge(int(HidMap.getv("btn_debug"))):
		debug_pressed = true
		slot_pressed = 2
	if _edge(int(HidMap.getv("btn_restart"))):
		restart_pressed = true
		start_pressed = true

	# —— 键盘/鼠标 ——
	if Input.is_action_just_pressed("vc_debug"):
		debug_pressed = true
	if Input.is_action_just_pressed("vc_map"):
		map_pressed = true
	if Input.is_action_just_pressed("vc_restart"):
		restart_pressed = true
	if Input.is_action_just_pressed("vc_start"):
		start_pressed = true
	if Input.is_action_just_pressed("vc_dash"):
		dash_pressed = true
	if Input.is_action_just_pressed("vc_parry"):
		parry_pressed = true
		start_pressed = true
	if Input.is_action_just_pressed("vc_slot1"):
		slot_pressed = 0
	if Input.is_action_just_pressed("vc_slot2"):
		slot_pressed = 1
	if Input.is_action_just_pressed("vc_slot3"):
		slot_pressed = 2

	var lmb := Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)
	if lmb and not _prev_mouse_left:
		parry_pressed = true
		start_pressed = true
	_prev_mouse_left = lmb

	_update_axis_rate(delta)
	_feed_degrade()
	for i in raw_buttons.size():
		_prev_buttons[i] = raw_buttons[i]

func _register_actions() -> void:
	for action in ACTIONS:
		if not InputMap.has_action(action):
			InputMap.add_action(action)
		for key in ACTIONS[action]:
			var ev := InputEventKey.new()
			ev.physical_keycode = int(key)
			InputMap.action_add_event(action, ev)

func _resolve_device() -> void:
	var pads := Input.get_connected_joypads()
	var want := int(HidMap.getv("device"))
	var pick := -1
	if want >= 0 and pads.has(want):
		pick = want
	elif not pads.is_empty():
		pick = pads[0]
	if pick == device:
		if device >= 0:
			device_label = Input.get_joy_name(device)
		return
	device = pick
	if device >= 0:
		device_label = Input.get_joy_name(device)
	else:
		device_label = "NO PAD"
	for i in raw_axes.size():
		raw_axes[i] = 0.0
	for i in raw_buttons.size():
		raw_buttons[i] = 0
	for i in _prev_buttons.size():
		_prev_buttons[i] = 0
	_trigger_held = false
	device_changed.emit(device, device_label)

func _on_joy_connection_changed(_device: int, _connected: bool) -> void:
	_resolve_device()

func _poll_pad() -> void:
	for i in raw_axes.size():
		raw_axes[i] = 0.0
	for i in raw_buttons.size():
		raw_buttons[i] = 0
	if device < 0:
		pad_move = Vector2.ZERO
		return
	for i in raw_axes.size():
		raw_axes[i] = Input.get_joy_axis(device, i)
	for i in raw_buttons.size():
		raw_buttons[i] = 1 if Input.is_joy_button_pressed(device, i) else 0

	# 左杆：径向死区 + 重新归一化，保留模拟量给加速手感。
	var raw_move := Vector2(_axis("axis_move_x", "invert_move_x"), _axis("axis_move_y", "invert_move_y"))
	var dz := float(HidMap.getv("stick_deadzone"))
	var mag := raw_move.length()
	if mag <= dz:
		pad_move = Vector2.ZERO
	else:
		pad_move = raw_move.normalized() * minf(1.0, (mag - dz) / maxf(0.001, 1.0 - dz))

func _update_mouse(now_us: int) -> void:
	var mp := get_viewport().get_mouse_position()
	if mp.distance_to(_mouse_last_pos) > 0.5:
		_mouse_last_pos = mp
		_mouse_last_usec = now_us
	if now_us - _mouse_last_usec < 1800000:
		using_mouse = true

func _update_axis_rate(delta: float) -> void:
	var changed := false
	for i in raw_axes.size():
		var v := snappedf(raw_axes[i], 0.01)
		if absf(v - _axis_prev[i]) > 0.001:
			_axis_prev[i] = v
			changed = true
	if changed:
		_axis_changes += 1
	_axis_rate_t += delta
	if _axis_rate_t >= 1.0:
		_axis_rate = float(_axis_changes) / _axis_rate_t
		_axis_changes = 0
		_axis_rate_t = 0.0

func axis_rate() -> float:
	return _axis_rate

## 把当前物理输入喂给降级检测器；键盘/鼠标不参与（它们不受 HID 报告率影响）。
func _feed_degrade() -> void:
	if guard == null:
		return
	var now := Time.get_ticks_msec() / 1000.0
	if device < 0:
		guard.feed(now, Vector2.ZERO, 0.0, 0)
		return
	var mask := 0
	for i in raw_buttons.size():
		if raw_buttons[i] == 1:
			mask |= 1 << i
	guard.feed(now, pad_move, trigger_value, mask)

func is_degraded() -> bool:
	return guard != null and guard.degraded

func degrade_recovered() -> bool:
	return guard != null and guard.recovered()

func reset_degrade() -> void:
	if guard != null:
		guard.reset()

func _axis(key: String, invert_key: String) -> float:
	var idx := int(HidMap.getv(key))
	if idx < 0 or idx >= raw_axes.size():
		return 0.0
	var v := raw_axes[idx]
	return -v if bool(HidMap.getv(invert_key)) else v

func _edge(button: int) -> bool:
	if button < 0 or button >= raw_buttons.size():
		return false
	return raw_buttons[button] == 1 and _prev_buttons[button] == 0

## 返回 ZERO 表示“这一帧没有新的瞄准输入”，调用方应保持上一帧朝向。
func get_aim_vector(origin: Vector2) -> Vector2:
	if using_mouse:
		var d := _mouse_last_pos - origin
		if d.length() > 2.0:
			return d.normalized()
		return Vector2.ZERO
	if pad_aim_active:
		return pad_aim.normalized()
	return Vector2.ZERO

func pad_button_label(index: int) -> String:
	if index < 0:
		return "-"
	if index >= raw_buttons.size():
		return "%d" % index
	if raw_buttons[index] == 0:
		return "%d" % index
	return "%d(down)" % index
