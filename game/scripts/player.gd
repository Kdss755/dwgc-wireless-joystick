extends Node2D
## 玩家：左杆加速/摩擦移动、右杆瞄准、扳机弹反、冲刺。
## 只做运动与状态；命中判定由 main.gd 统一裁决。

signal whiffed
signal died
signal took_hit

const MAX_HEALTH := 3
const DASH_MAX := 2
const MAX_SPEED := 400.0
const ACCEL := 2600.0
const FRICTION := 1900.0
const DASH_SPEED := 980.0
const DASH_TIME := 0.14
const DASH_REGEN := 2.0
const PARRY_WINDOW := 0.20
const PARRY_COOLDOWN := 0.55
const WHIFF_STUN := 0.55
const HIT_INVULN := 0.9
const RADIUS := 15.0
const BOUNDS := Rect2(36.0, 36.0, 1208.0, 648.0)

const C_BODY := Color(0.31, 0.89, 0.76)
const C_RIM := Color(0.66, 1.0, 0.92)
const C_WARN := Color(1.0, 0.42, 0.45)

var velocity := Vector2.ZERO
var aim_dir := Vector2.RIGHT
var health := MAX_HEALTH
var dash_charges := DASH_MAX
var stun := 0.0
var parry_window := 0.0
var parry_cooldown := 0.0
var invuln := 0.0
var dash_time := 0.0
var last_parry_latency_ms := 0.0

var _dash_dir := Vector2.RIGHT
var _regen := 0.0
var _window_parried := false
var _parry_usec := 0
var _trail: Array[Vector2] = []
var _trail_t := 0.0
var _spin := 0.0

func reset(start_pos: Vector2) -> void:
	position = start_pos
	velocity = Vector2.ZERO
	aim_dir = Vector2.RIGHT
	health = MAX_HEALTH
	dash_charges = DASH_MAX
	stun = 0.0
	parry_window = 0.0
	parry_cooldown = 0.0
	invuln = 0.0
	dash_time = 0.0
	last_parry_latency_ms = 0.0
	_regen = 0.0
	_window_parried = false
	_trail.clear()
	queue_redraw()

func tick(dt: float, move_intent: Vector2, aim_intent: Vector2) -> void:
	stun = maxf(0.0, stun - dt)
	parry_cooldown = maxf(0.0, parry_cooldown - dt)
	invuln = maxf(0.0, invuln - dt)
	dash_time = maxf(0.0, dash_time - dt)

	if parry_window > 0.0:
		parry_window -= dt
		if parry_window <= 0.0:
			parry_window = 0.0
			if not _window_parried:
				stun = WHIFF_STUN
				whiffed.emit()
			_window_parried = false

	if dash_charges < DASH_MAX:
		_regen += dt
		if _regen >= DASH_REGEN:
			_regen = 0.0
			dash_charges += 1

	if aim_intent.length() > 0.2:
		aim_dir = aim_intent.normalized()

	var intent := Vector2.ZERO if stun > 0.0 else move_intent.limit_length(1.0)
	if dash_time > 0.0:
		velocity = _dash_dir * DASH_SPEED * (0.45 + 0.55 * dash_time / DASH_TIME)
	elif intent.length() > 0.05:
		velocity = velocity.move_toward(intent * MAX_SPEED, ACCEL * dt)
	else:
		velocity = velocity.move_toward(Vector2.ZERO, FRICTION * dt)

	position += velocity * dt
	position.x = clampf(position.x, BOUNDS.position.x + RADIUS, BOUNDS.end.x - RADIUS)
	position.y = clampf(position.y, BOUNDS.position.y + RADIUS, BOUNDS.end.y - RADIUS)

	_spin += dt * (1.6 + velocity.length() / MAX_SPEED * 5.0)
	_trail_t -= dt
	if velocity.length() > 250.0 and _trail_t <= 0.0:
		_trail_t = 0.02
		_trail.push_front(position)
		if _trail.size() > 12:
			_trail.pop_back()
	elif velocity.length() < 120.0 and not _trail.is_empty():
		_trail.pop_back()

	queue_redraw()

func try_parry() -> bool:
	if stun > 0.0 or parry_cooldown > 0.0 or parry_window > 0.0:
		return false
	parry_window = PARRY_WINDOW
	parry_cooldown = PARRY_COOLDOWN
	_window_parried = false
	_parry_usec = Time.get_ticks_usec()
	queue_redraw()
	return true

func confirm_parry() -> void:
	last_parry_latency_ms = float(Time.get_ticks_usec() - _parry_usec) / 1000.0
	parry_window = 0.0
	parry_cooldown = 0.42
	_window_parried = true
	invuln = maxf(invuln, 0.25)
	dash_charges = DASH_MAX
	_regen = 0.0
	queue_redraw()

func try_dash(dir: Vector2) -> bool:
	if dash_charges <= 0 or stun > 0.0 or dash_time > 0.0:
		return false
	_dash_dir = dir.normalized() if dir.length() > 0.1 else aim_dir
	dash_time = DASH_TIME
	dash_charges -= 1
	invuln = maxf(invuln, 0.22)
	return true

func take_hit(from_pos: Vector2) -> bool:
	if invuln > 0.0:
		return false
	health -= 1
	invuln = HIT_INVULN
	var away := (position - from_pos).normalized()
	if away.length() < 0.01:
		away = Vector2.RIGHT
	velocity += away * 300.0
	stun = maxf(stun, 0.18)
	took_hit.emit()
	if health <= 0:
		died.emit()
	return true

func _draw() -> void:
	var t := Time.get_ticks_msec() / 1000.0
	var alpha := 1.0
	if invuln > 0.0 and int(t * 24.0) % 2 == 0:
		alpha = 0.5

	for i in _trail.size():
		var k := 1.0 - float(i) / float(maxi(_trail.size(), 1))
		draw_circle(_trail[i] - position, 2.0 + 7.0 * k, Color(C_BODY.r, C_BODY.g, C_BODY.b, 0.05 + 0.16 * k))

	var aim_a := 0.18 if parry_window <= 0.0 else 0.55
	for i in range(6):
		var a := 30.0 + i * 17.0
		draw_line(aim_dir * a, aim_dir * (a + 9.0), Color(C_RIM.r, C_RIM.g, C_RIM.b, aim_a), 2.0, true)

	if parry_window > 0.0:
		var k := 1.0 - parry_window / PARRY_WINDOW
		draw_arc(Vector2.ZERO, 30.0 + 8.0 * k, aim_dir.angle() - 0.85, aim_dir.angle() + 0.85, 24, Color(1, 1, 1, 0.9), 3.0, true)

	var ring := _hex_points(23.0, _spin * 0.6)
	draw_polyline(_closed(ring), Color(C_RIM.r, C_RIM.g, C_RIM.b, 0.55 * alpha), 1.6, true)

	var fwd := aim_dir
	var side := fwd.orthogonal()
	var body := PackedVector2Array([fwd * 20.0, -fwd * 9.0 + side * 11.0, -fwd * 9.0 - side * 11.0])
	draw_colored_polygon(body, Color(C_BODY.r, C_BODY.g, C_BODY.b, 0.9 * alpha))
	draw_polyline(_closed(body), Color(0.85, 1.0, 0.96, alpha), 1.8, true)
	draw_circle(Vector2.ZERO, 3.0, Color(1, 1, 1, 0.9 * alpha))

	if stun > 0.0:
		for i in 3:
			var a := t * 6.0 + TAU * i / 3.0
			var d := Vector2(cos(a), sin(a))
			draw_line(d * 26.0, d * 34.0, Color(C_WARN.r, C_WARN.g, C_WARN.b, 0.8), 2.0, true)

func _hex_points(radius: float, rot: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in 6:
		var a := rot + TAU * i / 6.0
		pts.append(Vector2(cos(a), sin(a)) * radius)
	return pts

func _closed(pts: PackedVector2Array) -> PackedVector2Array:
	var out := pts.duplicate()
	if not out.is_empty():
		out.append(out[0])
	return out
