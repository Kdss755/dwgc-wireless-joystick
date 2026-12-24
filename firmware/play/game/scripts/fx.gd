extends Node2D
## 轻量特效层：扩散环、碎片、飘字、过载冲击波。全部程序化绘制。

var _rings: Array[Dictionary] = []
var _shards: Array[Dictionary] = []
var _texts: Array[Dictionary] = []
var _wave: Dictionary = {}
var _font: Font

func _ready() -> void:
	_font = ThemeDB.fallback_font

func _process(delta: float) -> void:
	_tick(delta)
	queue_redraw()

func ring(pos: Vector2, r0: float, r1: float, dur: float, color: Color, width := 2.0) -> void:
	_rings.append({"pos": pos, "r0": r0, "r1": r1, "t": 0.0, "dur": maxf(dur, 0.01), "color": color, "width": width})

func burst(pos: Vector2, color: Color, count := 10, speed := 260.0) -> void:
	for i in count:
		var a := randf() * TAU
		var sp := speed * randf_range(0.35, 1.0)
		_shards.append({
			"pos": pos,
			"vel": Vector2(cos(a), sin(a)) * sp,
			"len": randf_range(3.0, 9.0),
			"color": color,
			"t": 0.0,
			"dur": randf_range(0.20, 0.42),
		})

func popup(pos: Vector2, text: String, color: Color, font_size := 15) -> void:
	_texts.append({"pos": pos, "text": text, "color": color, "t": 0.0, "dur": 0.8, "size": font_size})

func shockwave(pos: Vector2, max_radius: float, dur: float, color: Color) -> void:
	_wave = {"pos": pos, "max": max_radius, "t": 0.0, "dur": dur, "color": color}

func shockwave_active() -> bool:
	return not _wave.is_empty() and float(_wave["t"]) < float(_wave["dur"])

func shockwave_radius() -> float:
	if _wave.is_empty():
		return 0.0
	var k := clampf(float(_wave["t"]) / maxf(float(_wave["dur"]), 0.001), 0.0, 1.0)
	return float(_wave["max"]) * (1.0 - pow(1.0 - k, 2.0))

func shockwave_center() -> Vector2:
	var p: Vector2 = _wave.get("pos", Vector2.ZERO)
	return p

func clear_all() -> void:
	_rings.clear()
	_shards.clear()
	_texts.clear()
	_wave = {}

func _tick(delta: float) -> void:
	for i in range(_rings.size() - 1, -1, -1):
		var r: Dictionary = _rings[i]
		r["t"] = float(r["t"]) + delta
		if float(r["t"]) >= float(r["dur"]):
			_rings.remove_at(i)
	for i in range(_shards.size() - 1, -1, -1):
		var s: Dictionary = _shards[i]
		s["t"] = float(s["t"]) + delta
		var p: Vector2 = s["pos"]
		var v: Vector2 = s["vel"]
		s["pos"] = p + v * delta
		s["vel"] = v * 0.92
		if float(s["t"]) >= float(s["dur"]):
			_shards.remove_at(i)
	for i in range(_texts.size() - 1, -1, -1):
		var tx: Dictionary = _texts[i]
		tx["t"] = float(tx["t"]) + delta
		if float(tx["t"]) >= float(tx["dur"]):
			_texts.remove_at(i)
	if not _wave.is_empty():
		_wave["t"] = float(_wave["t"]) + delta
		if float(_wave["t"]) >= float(_wave["dur"]):
			_wave = {}

func _draw() -> void:
	for r in _rings:
		var k := clampf(float(r["t"]) / float(r["dur"]), 0.0, 1.0)
		var radius := lerpf(float(r["r0"]), float(r["r1"]), k)
		var col: Color = r["color"]
		col.a *= 1.0 - k
		var p: Vector2 = r["pos"]
		draw_arc(p, radius, 0.0, TAU, 40, col, float(r["width"]), true)

	for s in _shards:
		var k := clampf(float(s["t"]) / float(s["dur"]), 0.0, 1.0)
		var col: Color = s["color"]
		col.a *= 1.0 - k
		var p: Vector2 = s["pos"]
		var v: Vector2 = s["vel"]
		draw_line(p, p + v.normalized() * float(s["len"]), col, 2.0, true)

	for t in _texts:
		var k := clampf(float(t["t"]) / float(t["dur"]), 0.0, 1.0)
		var col: Color = t["color"]
		col.a *= 1.0 - k * k
		var txt: String = t["text"]
		var size: int = t["size"]
		var w := _font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
		var base: Vector2 = t["pos"]
		var p := base + Vector2(0.0, -26.0 * k)
		draw_string(_font, p - Vector2(w * 0.5, 0.0), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, size, col)

	if not _wave.is_empty():
		var k := clampf(float(_wave["t"]) / float(_wave["dur"]), 0.0, 1.0)
		var radius := shockwave_radius()
		var col: Color = _wave["color"]
		col.a *= 1.0 - k * 0.7
		var p: Vector2 = _wave["pos"]
		draw_circle(p, radius, Color(col.r, col.g, col.b, 0.045 * (1.0 - k)))
		draw_arc(p, radius, 0.0, TAU, 72, Color(col.r, col.g, col.b, col.a * 0.16), 18.0, true)
		draw_arc(p, radius, 0.0, TAU, 72, col, 9.0, true)
		draw_arc(p, maxf(radius - 12.0, 0.0), 0.0, TAU, 72, Color(1, 1, 1, 0.45 * (1.0 - k)), 2.0, true)
		draw_arc(p, radius * 0.62, 0.0, TAU, 72, Color(col.r, col.g, col.b, col.a * 0.25), 2.0, true)
		if k < 0.35:
			draw_circle(p, 34.0 * (1.0 - k / 0.35), Color(1, 1, 1, 0.5 * (1.0 - k / 0.35)))
