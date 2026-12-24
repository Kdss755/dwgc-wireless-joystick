extends Node
## 10 Hz 降级保护检测。
##
## 通用 HID 手柄在连上 DWGC-AP 时报告率 100 Hz，断开链路后掉到 10 Hz（100 ms 一帧），
## 手感会明显发粘。这里只看“显著输入”（大幅移动 / 扳机 / 任意按键）：
## 连续 3 次输入变化的间隔都 > 50 ms，判定为降级并通知上层自动暂停；
## 静止、轻微微调（|move| <= 0.55 且无按键）不计入，避免误判。

const GAP_LIMIT := 0.05   # 50 ms：10 Hz 的 100 ms 间隔必然超过
const NEEDED := 3         # 连续 3 次
const SIG_MOVE := 0.55    # 大幅移动阈值
const SIG_TRIGGER := 0.60 # 扳机阈值
const CHANGE_EPS := 0.02  # 采样变化的最小判定量

var degraded := false
var streak := 0
var last_gap := 0.0
var fast_streak := 0

var _prev := Vector4.ZERO
var _has_prev := false
var _last_change := -1.0

func reset() -> void:
	degraded = false
	streak = 0
	fast_streak = 0
	last_gap = 0.0
	_prev = Vector4.ZERO
	_has_prev = false
	_last_change = -1.0

## 把一帧的物理输入压成一个 4 维采样：左杆 X/Y、扳机、按键位掩码。
static func sample(move: Vector2, trigger: float, buttons: int) -> Vector4:
	return Vector4(move.x, move.y, clampf(trigger, -1.0, 1.0), float(buttons))

## 是否属于“显著输入”。静止与小幅微调返回 false。
static func significant(move: Vector2, trigger: float, buttons: int) -> bool:
	return move.length() > SIG_MOVE or absf(trigger) > SIG_TRIGGER or buttons != 0

func feed(now: float, move: Vector2, trigger: float, buttons: int) -> void:
	var cur := sample(move, trigger, buttons)
	var sig := significant(move, trigger, buttons)
	if _has_prev and cur.distance_to(_prev) > CHANGE_EPS:
		if sig and _last_change >= 0.0:
			var gap := now - _last_change
			last_gap = gap
			if gap > GAP_LIMIT:
				streak += 1
				fast_streak = 0
				if streak >= NEEDED:
					degraded = true
			else:
				streak = 0
				fast_streak += 1
		_last_change = now
		_prev = cur
		_has_prev = true
	elif not _has_prev:
		_prev = cur
		_has_prev = true

## 降级后，输入是否已经恢复到连续快速刷新（用于触发 3-2-1 恢复）。
func recovered() -> bool:
	return degraded and fast_streak >= 2
