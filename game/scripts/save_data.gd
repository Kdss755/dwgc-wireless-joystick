extends Node
## 本地最高分与三星记录（user://vector_core_save.cfg）。无联网、无账号。

const PATH := "user://vector_core_save.cfg"
const SECTION := "record"

var best_score := 0
var best_stars := 0
var best_kills := 0
var best_parries := 0
var runs := 0

func _ready() -> void:
	load_data()

func load_data() -> void:
	var cf := ConfigFile.new()
	if cf.load(PATH) != OK:
		return
	best_score = int(cf.get_value(SECTION, "best_score", 0))
	best_stars = int(cf.get_value(SECTION, "best_stars", 0))
	best_kills = int(cf.get_value(SECTION, "best_kills", 0))
	best_parries = int(cf.get_value(SECTION, "best_parries", 0))
	runs = int(cf.get_value(SECTION, "runs", 0))

func save_data() -> void:
	var cf := ConfigFile.new()
	cf.set_value(SECTION, "best_score", best_score)
	cf.set_value(SECTION, "best_stars", best_stars)
	cf.set_value(SECTION, "best_kills", best_kills)
	cf.set_value(SECTION, "best_parries", best_parries)
	cf.set_value(SECTION, "runs", runs)
	cf.save(PATH)

## 三星规则：1★ 打完一局，2★ 分数 ≥ 6000，3★ 击破 Boss。
static func stars_for(score: int, boss_down: bool) -> int:
	var stars := 1
	if score >= 6000:
		stars += 1
	if boss_down:
		stars += 1
	return stars

## 提交一局结果，返回是否刷新最高分。
func submit(score: int, parries: int, kills: int, boss_down: bool) -> bool:
	runs += 1
	var stars := stars_for(score, boss_down)
	best_stars = maxi(best_stars, stars)
	best_kills = maxi(best_kills, kills)
	best_parries = maxi(best_parries, parries)
	var is_best := score > best_score
	if is_best:
		best_score = score
	save_data()
	return is_best
