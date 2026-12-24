extends RefCounted
## 3 把武器。数值全部静态，升级只放大伤害与射速，不引入随机词条。
##
## LANCE   细长穿透束：射速快、伤害高、需要对准。
## SCATTER 5 弹丸霰射：只有贴脸才吃满伤害。
## ORBIT   双刃环绕：不用瞄准，必须贴着敌人转。

const MAX_LEVEL := 3

const LIST := [
	{
		"id": "lance", "name": "LANCE", "tag": "PIERCE BEAM",
		"dmg": 11.0, "rate": 3.2, "speed": 1080.0, "pellets": 1, "spread": 0.0,
		"life": 0.85, "pierce": 2, "radius": 4.0,
		"color": Color(0.55, 0.95, 1.0),
	},
	{
		"id": "scatter", "name": "SCATTER", "tag": "POINT BLANK",
		"dmg": 5.0, "rate": 1.8, "speed": 860.0, "pellets": 5, "spread": 0.26,
		"life": 0.30, "pierce": 0, "radius": 5.0,
		"color": Color(1.0, 0.72, 0.34),
	},
	{
		"id": "orbit", "name": "ORBIT", "tag": "TWIN BLADES",
		"dmg": 7.0, "rate": 0.0, "speed": 0.0, "pellets": 0, "spread": 0.0,
		"life": 0.0, "pierce": 0, "radius": 9.0,
		"color": Color(0.78, 0.49, 1.0),
	},
]

static func by_id(id: String) -> Dictionary:
	for w in LIST:
		if String(w["id"]) == id:
			return w
	return LIST[0]

static func index_of(id: String) -> int:
	for i in LIST.size():
		if String(LIST[i]["id"]) == id:
			return i
	return 0

## 按等级与场次规则折算实际数值。
static func stats(def: Dictionary, level: int, fire_mult := 1.0) -> Dictionary:
	var lv := clampi(level, 1, MAX_LEVEL)
	var out := def.duplicate(true)
	var growth := 1.0 + 0.45 * float(lv - 1)
	out["dmg"] = float(def["dmg"]) * growth
	out["rate"] = float(def["rate"]) * (1.0 + 0.12 * float(lv - 1)) * fire_mult
	out["level"] = lv
	out["blades"] = lv            # ORBIT：每级多一圈刃
	out["orbit_radius"] = 58.0 + 8.0 * float(lv - 1)
	out["orbit_spin"] = 3.2 + 0.5 * float(lv - 1)
	return out

static func label(def: Dictionary, level: int) -> String:
	return "%s  LV%d" % [String(def["name"]), clampi(level, 1, MAX_LEVEL)]
