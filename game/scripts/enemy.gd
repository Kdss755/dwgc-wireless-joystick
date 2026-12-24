extends Node2D
## 敌人：朝玩家贴脸推进，进入距离后蓄力、出手、收招。
## 普通敌人一击必杀（弹反/过载），但武器伤害需要累计 hp。
## 精英带词缀（正面盾 / 分裂 / 死亡爆炸），由 main 读取 affix 执行效果。

signal strike(enemy)

enum State { APPROACH, WINDUP, STRIKE, RECOVER }

const WINDUP_TIME := 0.52
const STRIKE_TIME := 0.12
const RECOVER_TIME := 0.55

const C_BODY := Color(1.0, 0.30, 0.43)
const C_HOT := Color(1.0, 0.69, 0.24)
const C_ELITE := Color(1.0, 0.80, 0.35)

var target: Node2D
var speed := 95.0
var state: int = State.APPROACH
var timer := 0.0
var attack_cd := 0.6
var alive := true
var spawn_fade := 0.0
var hp := 14.0
var max_hp := 14.0
var elite := false
var affix: Dictionary = {}
var radius := 13.0
var shield_flash := 0.0

var _seed := 0.0
var _spin := 0.0
var _windup_time := WINDUP_TIME
var _last_strike_dir := Vector2.RIGHT
var _hit_flash := 0.0

func setup(player_ref: Node2D, move_speed: float, windup: float) -> void:
	target = player_ref
	speed = move_speed
	_windup_time = windup
	_seed = randf() * TAU

## 精英：更大、更硬，带一个词缀。
func make_elite(affix_def: Dictionary, hp_value := 60.0) -> void:
	elite = true
	affix = affix_def
	radius = 22.0
	hp = hp_value
	max_hp = hp_value
	speed *= 0.86
	_windup_time = maxf(_windup_time, 0.62)

func set_hp(value: float) -> void:
	hp = value
	max_hp = value

func tick(dt: float, neighbors: Array) -> void:
	if not alive or target == null:
		return
	spawn_fade = minf(1.0, spawn_fade + dt * 3.0)
	_spin += dt * (1.7 if not elite else 1.1)
	attack_cd = maxf(0.0, attack_cd - dt)
	shield_flash = maxf(0.0, shield_flash - dt)
	_hit_flash = maxf(0.0, _hit_flash - dt)

	var to_target := target.position - position
	var dist := to_target.length()
	var dir := to_target / maxf(dist, 0.001)
	var attack_range := 46.0 if not elite else 58.0

	match state:
		State.APPROACH:
			var desired := dir * speed
			for other in neighbors:
				if other == self or not other.alive:
					continue
				var away: Vector2 = position - other.position
				var d := away.length()
				var pad := radius + float(other.radius)
				if d > 0.01 and d < pad * 2.6:
					desired += away.normalized() * (pad * 2.6 - d) * 8.0
			position += desired * dt
			if dist <= attack_range and attack_cd <= 0.0:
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

## 武器伤害。返回是否被击杀。
## BULWARK：从正面打上去会被盾弹开（from_pos 在敌人的玩家侧算正面）。
func take_damage(amount: float, from_pos: Vector2) -> bool:
	if not alive:
		return false
	if bool(affix.get("shield_front", false)):
		var to_target := (target.position - position).normalized() if target != null else Vector2.RIGHT
		var incoming := (from_pos - position).normalized()
		if incoming.dot(to_target) > 0.15:
			shield_flash = 0.22
			return false
	hp -= amount
	_hit_flash = 0.12
	if hp <= 0.0:
		alive = false
	return hp <= 0.0

func _draw() -> void:
	if target == null:
		return
	var a := spawn_fade
	var body := C_BODY
	if elite:
		body = C_ELITE
	if state == State.WINDUP:
		body = body.lerp(C_HOT, 0.65)
	if _hit_flash > 0.0:
		body = body.lerp(Color.WHITE, 0.6)

	if state == State.APPROACH:
		var to := (target.position - position)
		draw_line(Vector2.ZERO, to.normalized() * (26.0 if not elite else 40.0), Color(body.r, body.g, body.b, 0.18 * a), 1.0, true)

	var ang := _seed + _spin
	var s := radius
	var quad := PackedVector2Array()
	for i in 4:
		var qa := ang + TAU * i / 4.0
		quad.append(Vector2(cos(qa), sin(qa)) * s)
	draw_polyline(_closed(quad), Color(body.r, body.g, body.b, 0.9 * a), 2.2 if not elite else 3.0, true)

	var face := (target.position - position).normalized()
	var side := face.orthogonal()
	var tri := PackedVector2Array([face * 7.0, -face * 4.0 + side * 4.5, -face * 4.0 - side * 4.5])
	draw_colored_polygon(tri, Color(body.r, body.g, body.b, 0.8 * a))

	if elite:
		draw_arc(Vector2.ZERO, radius + 9.0, 0.0, TAU, 30, Color(C_ELITE.r, C_ELITE.g, C_ELITE.b, 0.45 * a), 1.5, true)
		for i in 3:
			var a2 := -PI * 0.5 + (-0.9 + 0.9 * i)
			draw_line(Vector2.ZERO, Vector2(cos(a2), sin(a2)) * (radius + 13.0), Color(C_ELITE.r, C_ELITE.g, C_ELITE.b, 0.3 * a), 2.0, true)
		if max_hp > 0.0:
			var frac := clampf(hp / max_hp, 0.0, 1.0)
			draw_rect(Rect2(Vector2(-radius - 8.0, -radius - 20.0), Vector2((radius + 8.0) * 2.0, 3.0)), Color(0.15, 0.12, 0.08))
			draw_rect(Rect2(Vector2(-radius - 8.0, -radius - 20.0), Vector2((radius + 8.0) * 2.0 * frac, 3.0)), C_ELITE)

	if shield_flash > 0.0:
		draw_arc(Vector2.ZERO, radius + 12.0, 0.0, TAU, 26, Color(0.8, 0.9, 1.0, shield_flash * 3.0), 3.0, true)

	if state == State.WINDUP:
		var k := 1.0 - clampf(timer / _windup_time, 0.0, 1.0)
		draw_arc(Vector2.ZERO, lerpf(46.0 if not elite else 60.0, 17.0, k), 0.0, TAU, 28, Color(C_HOT.r, C_HOT.g, C_HOT.b, 0.35 + 0.55 * k), 2.0, true)
		draw_line(Vector2.ZERO, face * (38.0 if not elite else 52.0), Color(C_HOT.r, C_HOT.g, C_HOT.b, 0.45), 1.5, true)
	elif state == State.STRIKE:
		draw_line(Vector2.ZERO, _last_strike_dir * 64.0, Color(1.0, 0.92, 0.92, 0.95), 3.0, true)
		draw_line(Vector2.ZERO, _last_strike_dir * 44.0, Color(C_HOT.r, C_HOT.g, C_HOT.b, 0.7), 5.0, true)

func _closed(pts: PackedVector2Array) -> PackedVector2Array:
	var out := pts.duplicate()
	if not out.is_empty():
		out.append(out[0])
	return out
