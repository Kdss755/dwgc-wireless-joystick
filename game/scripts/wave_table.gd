extends RefCounted
## 固定 90 秒波表：三幕 + 固定事件，完全静态数据，保证每局可复现。
##
## 幕次：0–30 普通波次（14 s 集结、15 s 首次过载）、30 s 精英（掉武器升级）、
## 60 s Boss（破盾后核心雨）。刷怪位置按固定角度环生成，不使用随机数。

const ACTS := [
	{"t": 0.0, "label": "ACT I  //  BREACH"},
	{"t": 30.0, "label": "ACT II  //  ELITE"},
	{"t": 60.0, "label": "ACT III  //  BOSS"},
]

const ENTRIES := [
	{"t": 0.6, "type": "pack", "count": 3, "radius": 300.0, "rot": 0.0},
	{"t": 4.0, "type": "pack", "count": 4, "radius": 320.0, "rot": 0.7},
	{"t": 7.5, "type": "pack", "count": 4, "radius": 300.0, "rot": 1.4},
	{"t": 11.0, "type": "pack", "count": 5, "radius": 320.0, "rot": 2.1},
	{"t": 14.0, "type": "surge", "count": 6},
	{"t": 15.0, "type": "overload"},
	{"t": 18.0, "type": "pack", "count": 5, "radius": 320.0, "rot": 0.3},
	{"t": 21.0, "type": "pack", "count": 5, "radius": 300.0, "rot": 1.1},
	{"t": 24.0, "type": "pack", "count": 6, "radius": 320.0, "rot": 1.9},
	{"t": 27.0, "type": "pack", "count": 6, "radius": 300.0, "rot": 2.7},
	{"t": 30.0, "type": "elite_choice"},
	{"t": 32.0, "type": "pack", "count": 4, "radius": 320.0, "rot": 0.5},
	{"t": 36.0, "type": "pack", "count": 5, "radius": 300.0, "rot": 1.3},
	{"t": 40.0, "type": "pack", "count": 5, "radius": 320.0, "rot": 2.0},
	{"t": 44.0, "type": "pack", "count": 6, "radius": 300.0, "rot": 2.8},
	{"t": 48.0, "type": "pack", "count": 6, "radius": 320.0, "rot": 0.9},
	{"t": 52.0, "type": "pack", "count": 7, "radius": 300.0, "rot": 1.7},
	{"t": 56.0, "type": "pack", "count": 7, "radius": 320.0, "rot": 2.5},
	{"t": 60.0, "type": "boss"},
	{"t": 67.0, "type": "pack", "count": 4, "radius": 320.0, "rot": 0.2},
	{"t": 73.0, "type": "pack", "count": 5, "radius": 300.0, "rot": 1.0},
	{"t": 79.0, "type": "pack", "count": 5, "radius": 320.0, "rot": 1.8},
	{"t": 85.0, "type": "pack", "count": 6, "radius": 300.0, "rot": 2.6},
]

static func act_at(t: float) -> int:
	var act := 0
	for i in ACTS.size():
		if t >= float(ACTS[i]["t"]):
			act = i
	return act

static func act_label(act: int) -> String:
	return String(ACTS[clampi(act, 0, ACTS.size() - 1)]["label"])

## 按固定角度环计算刷怪点，保证可复现。
static func ring_pos(center: Vector2, radius: float, rot: float, index: int, count: int) -> Vector2:
	var a := rot + TAU * float(index) / float(maxi(count, 1))
	return center + Vector2(cos(a), sin(a)) * radius
