extends Node2D
## 唯一敌人：朝玩家贴脸推进，进入距离后蓄力、出手、收招。
## 被弹反或被过载波及即死亡；本身不做伤害裁决，只发出 strike 让 main 判定。

signal strike(enemy)

enum State { APPROACH, WINDUP, STRIKE, RECOVER }

const RADIUS := 13.0
const ATTACK_RANGE := 46.0
const WINDUP_TIME := 0.52
const STRIKE_TIME := 0.12
const RECOVER_TIME := 0.55

const C_BODY := Color(1.0, 0.30, 0.43)
const C_HOT := Color(1.0, 0.69, 0.24)

var target: Node2D
var speed := 95.0
var state: int = State.APPROACH
var timer := 0.0
var attack_cd := 0.6
var alive := true
var spawn_fade := 0.0

var _seed := 0.0
var _spin := 0.0
var _windup_time := WINDUP_TIME
var _last_strike_dir := Vector2.RIGHT

func setup(player_ref: Node2D, move_speed: float, windup: float) -> void:
	target = player_ref
	speed = move_speed
	_windup_time = windup
	_seed = randf() * TAU

func tick(dt: float, neighbors: Array) -> void:
	if not alive or target == null:
		return
	spawn_fade = minf(1.0, spawn_fade + dt * 3.0)
	_spin += dt * 1.7
	attack_cd = maxf(0.0, attack_cd - dt)

	var to_target := target.position - position
	var dist := to_target.length()
	var dir := to_target / maxf(dist, 0.001)

	match state:
		State.APPROACH:
			var desired := dir * speed
			for other in neighbors:
				if other == self or not other.alive:
					continue
				var away: Vector2 = position - other.position
				var d := away.length()
				if d > 0.01 and d < RADIUS * 2.6:
					desired += away.normalized() * (RADIUS * 2.6 - d) * 8.0
			position += desired * dt
			if dist <= ATTACK_RANGE and attack_cd <= 0.0:
				state = State.WINDUP
				timer = _windup_time
		State.WINDUP:
			timer -= dt
			position += dir * speed * 0.22 * dt
			if timer <= 0.0:
				state = State.STRIKE
				timer = STRIKE_TIME
				_last_strike_dir = dir
				strike.emit(self)
		State.STRIKE:
			timer -= dt
			if timer <= 0.0:
				state = State.RECOVER
				timer = RECOVER_TIME
		State.RECOVER:
			timer -= dt
			position -= dir * speed * 0.5 * dt
			if timer <= 0.0:
				state = State.APPROACH
				attack_cd = 1.1

	queue_redraw()

## 测试与特殊演出用：立刻走完蓄力并出手。
func strike_now() -> void:
	if not alive:
		return
	state = State.STRIKE
	timer = STRIKE_TIME
	if target != null:
		_last_strike_dir = (target.position - position).normalized()
	strike.emit(self)

func _draw() -> void:
	if target == null:
		return
	var a := spawn_fade
	var body := C_BODY
	if state == State.WINDUP:
		body = body.lerp(C_HOT, 0.65)

	if state == State.APPROACH:
		var to := (target.position - position)
		draw_line(Vector2.ZERO, to.normalized() * 26.0, Color(body.r, body.g, body.b, 0.18 * a), 1.0, true)

	var ang := _seed + _spin
	var s := 13.0
	var quad := PackedVector2Array()
	for i in 4:
		var qa := ang + TAU * i / 4.0
		quad.append(Vector2(cos(qa), sin(qa)) * s)
	draw_polyline(_closed(quad), Color(body.r, body.g, body.b, 0.9 * a), 2.2, true)

	var face := (target.position - position).normalized()
	var side := face.orthogonal()
	var tri := PackedVector2Array([face * 7.0, -face * 4.0 + side * 4.5, -face * 4.0 - side * 4.5])
	draw_colored_polygon(tri, Color(body.r, body.g, body.b, 0.8 * a))

	if state == State.WINDUP:
		var k := 1.0 - clampf(timer / _windup_time, 0.0, 1.0)
		draw_arc(Vector2.ZERO, lerpf(46.0, 17.0, k), 0.0, TAU, 28, Color(C_HOT.r, C_HOT.g, C_HOT.b, 0.35 + 0.55 * k), 2.0, true)
		draw_line(Vector2.ZERO, face * 38.0, Color(C_HOT.r, C_HOT.g, C_HOT.b, 0.45), 1.5, true)
	elif state == State.STRIKE:
		draw_line(Vector2.ZERO, _last_strike_dir * 64.0, Color(1.0, 0.92, 0.92, 0.95), 3.0, true)
		draw_line(Vector2.ZERO, _last_strike_dir * 44.0, Color(C_HOT.r, C_HOT.g, C_HOT.b, 0.7), 5.0, true)

func _closed(pts: PackedVector2Array) -> PackedVector2Array:
	var out := pts.duplicate()
	if not out.is_empty():
		out.append(out[0])
	return out
