extends Node
## DWGC 通用 HID 手柄的原始轴/键映射。
##
## 固件（firmware/DWGC_Joystick/DWGC_Joystick.ino v0.9.58）报告顺序：
##   x=左X  y=左Y  z=右X  rz=右Y  rx=扳机  ry=0  hat=居中
##   按钮位 0/1/2 = 物理 A/B/C（默认恒等映射），6=LB 7=RB 11=START
## 但 Windows / SDL3 暴露给 Godot 的轴索引未必与描述符同序，所以这里全部可改，
## 运行时用 F2 面板或改 user://vector_core_input.cfg 都行。

signal mapping_changed

const CONFIG_PATH := "user://vector_core_input.cfg"
const SECTION := "hid"
const AXIS_COUNT := 8
const BUTTON_COUNT := 16

## 首次运行的默认值：按固件 HID 描述符顺序（X/Y/Z/Rz/Rx）猜测。
const DEFAULTS := {
	"device": -1,               # -1 = 自动取第一个已连接手柄
	"axis_move_x": 0,           # 左摇杆 X
	"axis_move_y": 1,           # 左摇杆 Y
	"axis_aim_x": 2,            # 右摇杆 X（HID Z）
	"axis_aim_y": 3,            # 右摇杆 Y（HID Rz）
	"axis_trigger": 4,          # 扳机（HID Rx）
	"invert_move_x": false,
	"invert_move_y": false,
	"invert_aim_x": false,
	"invert_aim_y": false,
	"invert_trigger": false,
	"btn_parry": 0,             # 物理 A（HID 位 0）
	"btn_dash": 1,              # 物理 B（HID 位 1）
	"btn_debug": 2,             # 物理 C（HID 位 2）
	"btn_restart": 11,          # START（固件 kmLogicalToHid 的 HID 位 11）
	"trigger_threshold": 0.45,  # 扳机自回中轴：|值| 越过该阈值算一次按下
	"stick_deadzone": 0.16,
}

var data: Dictionary = {}

func _ready() -> void:
	load_config()

func load_config() -> void:
	data = DEFAULTS.duplicate(true)
	var cf := ConfigFile.new()
	if cf.load(CONFIG_PATH) == OK:
		var saved: Variant = cf.get_value(SECTION, "data", {})
		if saved is Dictionary:
			for key: String in DEFAULTS:
				if saved.has(key):
					data[key] = saved[key]
	_sanitize()

func save_config() -> void:
	var cf := ConfigFile.new()
	cf.set_value(SECTION, "data", data)
	cf.save(CONFIG_PATH)

func getv(key: String) -> Variant:
	return data.get(key, DEFAULTS.get(key))

func setv(key: String, value: Variant) -> void:
	data[key] = value
	_sanitize()
	save_config()
	mapping_changed.emit()

func set_axis(key: String, index: int) -> void:
	setv(key, clampi(index, 0, AXIS_COUNT - 1))

func set_button(key: String, index: int) -> void:
	setv(key, clampi(index, 0, BUTTON_COUNT - 1))

func toggle_invert(key: String) -> void:
	setv(key, not bool(getv(key)))

func reset_defaults() -> void:
	data = DEFAULTS.duplicate(true)
	save_config()
	mapping_changed.emit()

func _sanitize() -> void:
	for key: String in ["axis_move_x", "axis_move_y", "axis_aim_x", "axis_aim_y", "axis_trigger"]:
		data[key] = clampi(int(data.get(key, 0)), 0, AXIS_COUNT - 1)
	for key: String in ["btn_parry", "btn_dash", "btn_debug", "btn_restart"]:
		data[key] = clampi(int(data.get(key, 0)), 0, BUTTON_COUNT - 1)
	data["device"] = int(data.get("device", -1))
	data["trigger_threshold"] = clampf(float(data.get("trigger_threshold", 0.45)), 0.1, 0.95)
	data["stick_deadzone"] = clampf(float(data.get("stick_deadzone", 0.16)), 0.0, 0.6)
	for key: String in ["invert_move_x", "invert_move_y", "invert_aim_x", "invert_aim_y", "invert_trigger"]:
		data[key] = bool(data.get(key, false))
