extends Node2D
## 单屏竞技场背景：暗底、网格、边框、中央徽记。全部用几何绘制，无外部素材。

const VIEW := Vector2(1280.0, 720.0)
const BORDER := Rect2(36.0, 36.0, 1208.0, 648.0)
const GRID := 64.0

const C_BG := Color(0.016, 0.022, 0.038)
const C_GRID := Color(0.10, 0.16, 0.23)
const C_GRID_MAJOR := Color(0.14, 0.22, 0.31)
const C_EDGE := Color(0.20, 0.36, 0.48)
const C_EDGE_HOT := Color(0.35, 0.78, 0.72)
const C_MARK := Color(0.24, 0.42, 0.50)

var _t := 0.0

func _process(delta: float) -> void:
	_t += delta
	queue_redraw()

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, VIEW), C_BG)

	# 中央冷光，把视线压到场地中间。
	for i in range(6, 0, -1):
		draw_circle(VIEW * 0.5, 110.0 * i, Color(0.16, 0.52, 0.60, 0.012))

	# 网格
	var x := 0.0
	while x <= VIEW.x:
		var major := int(round(x / GRID)) % 4 == 0
		draw_line(Vector2(x, 0.0), Vector2(x, VIEW.y), C_GRID_MAJOR if major else C_GRID, 1.0)
		x += GRID
	var y := 0.0
	while y <= VIEW.y:
		var major := int(round(y / GRID)) % 4 == 0
		draw_line(Vector2(0.0, y), Vector2(VIEW.x, y), C_GRID_MAJOR if major else C_GRID, 1.0)
		y += GRID

	# 缓慢扫描线
	var sy := fmod(_t * 26.0, VIEW.y)
	draw_line(Vector2(0.0, sy), Vector2(VIEW.x, sy), Color(0.35, 0.85, 0.95, 0.035), 2.0)

	# 中央徽记
	var c := VIEW * 0.5
	for ring in 3:
		var radius := 104.0 + ring * 40.0
		var rot := _t * (0.10 if ring % 2 == 0 else -0.14) + ring * 0.4
		var pts := PackedVector2Array()
		for i in 6:
			var a := rot + TAU * i / 6.0
			pts.append(c + Vector2(cos(a), sin(a)) * radius)
		pts.append(pts[0])
		draw_polyline(pts, Color(0.22, 0.55, 0.60, 0.10 - ring * 0.02), 1.2, true)

	draw_circle(c, 4.0, Color(0.30, 0.85, 0.78, 0.20))
	draw_arc(c, 58.0, 0.0, TAU, 48, Color(0.25, 0.60, 0.66, 0.09), 1.0, true)

	# 场地边框与四角
	draw_rect(BORDER, Color(C_EDGE.r, C_EDGE.g, C_EDGE.b, 0.55), false, 1.5)
	var x0 := BORDER.position.x
	var y0 := BORDER.position.y
	var x1 := BORDER.end.x
	var y1 := BORDER.end.y
	var arm := 34.0
	draw_line(Vector2(x0, y0), Vector2(x0 + arm, y0), C_EDGE_HOT, 2.0, true)
	draw_line(Vector2(x0, y0), Vector2(x0, y0 + arm), C_EDGE_HOT, 2.0, true)
	draw_line(Vector2(x1, y0), Vector2(x1 - arm, y0), C_EDGE_HOT, 2.0, true)
	draw_line(Vector2(x1, y0), Vector2(x1, y0 + arm), C_EDGE_HOT, 2.0, true)
	draw_line(Vector2(x0, y1), Vector2(x0 + arm, y1), C_EDGE_HOT, 2.0, true)
	draw_line(Vector2(x0, y1), Vector2(x0, y1 - arm), C_EDGE_HOT, 2.0, true)
	draw_line(Vector2(x1, y1), Vector2(x1 - arm, y1), C_EDGE_HOT, 2.0, true)
	draw_line(Vector2(x1, y1), Vector2(x1, y1 - arm), C_EDGE_HOT, 2.0, true)

	# 边缘刻度，给场地尺度参照
	var tick := 0.0
	while tick <= BORDER.size.x:
		draw_line(Vector2(x0 + tick, y0), Vector2(x0 + tick, y0 + 6.0), C_MARK, 1.0)
		draw_line(Vector2(x0 + tick, y1), Vector2(x0 + tick, y1 - 6.0), C_MARK, 1.0)
		tick += GRID
	tick = 0.0
	while tick <= BORDER.size.y:
		draw_line(Vector2(x0, y0 + tick), Vector2(x0 + 6.0, y0 + tick), C_MARK, 1.0)
		draw_line(Vector2(x1, y0 + tick), Vector2(x1 - 6.0, y0 + tick), C_MARK, 1.0)
		tick += GRID
