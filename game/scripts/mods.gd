extends RefCounted
## 场次规则（每局 3 选 1）与精英词缀（3 选 1）。只做数据，效果由 main 读取。

const RULES := [
	{
		"id": "close", "name": "CLOSE QUARTERS", "tag": "PARRY FED",
		"desc": "ENEMIES +15% SPEED   PARRY SCORE x1.5",
		"enemy_speed": 1.15, "parry_score": 1.5, "fire_rate": 1.0,
		"overdrive_gain": 1.0, "combo_window": 0.0, "heal_every": 0,
	},
	{
		"id": "overclock", "name": "OVERCLOCK", "tag": "GLASS CANNON",
		"desc": "FIRE RATE +25%   OVERDRIVE CHARGE -25%",
		"enemy_speed": 1.0, "parry_score": 1.0, "fire_rate": 1.25,
		"overdrive_gain": 0.75, "combo_window": 0.0, "heal_every": 0,
	},
	{
		"id": "feast", "name": "HUNTER'S FEAST", "tag": "SUSTAIN",
		"desc": "COMBO WINDOW +1s   EVERY 8 KILLS HEAL 1",
		"enemy_speed": 1.0, "parry_score": 1.0, "fire_rate": 1.0,
		"overdrive_gain": 1.0, "combo_window": 1.0, "heal_every": 8,
	},
]

const AFFIXES := [
	{
		"id": "bulwark", "name": "BULWARK", "tag": "FRONTAL SHIELD",
		"desc": "BLOCKS SHOTS FROM THE FRONT   HIT IT FROM BEHIND",
		"shield_front": true, "split": 0, "blast": false,
	},
	{
		"id": "splitter", "name": "SPLITTER", "tag": "BREAKS APART",
		"desc": "SPLITS INTO 3 DRONES WHEN IT DIES",
		"shield_front": false, "split": 3, "blast": false,
	},
	{
		"id": "volatile", "name": "VOLATILE", "tag": "DEATH BLAST",
		"desc": "DETONATES 0.45s AFTER DEATH   KEEP DISTANCE",
		"shield_front": false, "split": 0, "blast": true,
	},
]

static func rule_by_id(id: String) -> Dictionary:
	for r in RULES:
		if String(r["id"]) == id:
			return r
	return RULES[0]

static func rule_value(rule: Dictionary, key: String, fallback: float) -> float:
	if rule.is_empty() or not rule.has(key):
		return fallback
	return float(rule[key])

static func rule_has_heal(rule: Dictionary) -> int:
	if rule.is_empty():
		return 0
	return int(rule.get("heal_every", 0))
