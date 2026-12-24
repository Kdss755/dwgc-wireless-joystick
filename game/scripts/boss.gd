extends Node2D
## Boss「矢量核心」：三层护盾 + 重砸 + 破盾后 12 秒输出窗口。
## 破盾只能靠弹反它的重砸（每弹反一次掉一层），破盾后核心雨掉落、本体可被武器伤害。

signal slam(boss)
signal shield_broken(boss)
signal died(boss)

enum State { APPROACH, WINDUP, BREAK, DEAD }

const MAX_HP := 120.0
const SHIELD_LAYERS := 3
const BREAK_TIME := 12.0
const WINDUP_TIME := 0.78
const SLAM_RANGE := 132.0
const RADIUS := 44.0

const C_BODY := Color(1.0, 0.62, 0.22)
const C_SHIELD := Color(0.55, 0.85, 1.0)
const C_HOT := Color(1.0, 0.30, 0.34)

var hp := MAX_HP
var max_hp := MAX_HP
var shield := SHIELD_LAYERS
var state: int = State.APPROACH
var alive := true
var timer := 0.0
var attack_cd := 2.2
var break_timer := 0.0
var shield_flash := 0.0
var hit_flash := 0.0

var _spin := 0.0
var _bob := 0.0
var _target: Node2D

func setup(player_ref: Node2D) -> void:
	_target = player_ref

func tick(dt: float, player_pos: Vector2) -> void:
	if not alive:
		return
	_spin += dt * (0.6 if state != State.BREAK else 1.8)
	_bob += dt * 2.2
	attack_cd = maxf(0.0, attack_cd - dt)
	shield_flash = maxf(0.0, shield_flash - dt)
	hit_flash = maxf(0.0, hit_flash - dt)

	var to_player := player_pos - position
	var dist := to_player.length()
	var dir := to_player / maxf(dist, 0.001)

	match state:
		State.APPROACH:
			if dist > 210.0:
				position += dir * 86.0 * dt
			elif dist < 150.0:
				position -= dir * 60.0 * dt
			if attack_cd <= 0.0 and dist < 420.0:
				state = State.WINDUP
				timer = WINDUP_TIME
		State.WINDUP:
			timer -= dt
			position += dir * 26.0 * dt
			if timer <= 0.0:
				state = State.APPROACH
				attack_cd = 2.4
				slam.emit(self)
		State.BREAK:
			break_timer -= dt
			position += Vector2(dir.y, -dir.x) * 70.0 * dt
			if break_timer <= 0.0 and alive:
				shield = 1
				state = State.APPROACH
				attack_cd = 1.8
				shield_flash = 0.5
	queue_redraw()

## 弹反命中护盾：掉一层；掉到 0 进入破盾输出窗口。
func take_shield_hit() -> bool:
	if not alive or shield <= 0:
		return false
	shield -= 1
	shield_flash = 0.35
	if shield <= 0:
		state = State.BREAK
		break_timer = BREAK_TIME
		shield_broken.emit(self)
	return true

func vulnerable() -> bool:
	return alive and state == State.BREAK

func take_damage(amount: float) -> bool:
	if not alive or not vulnerable():
		return false
	hp = maxf(0.0, hp - amount)
	hit_flash = 0.12
	if hp <= 0.0:
		alive = false
		state = State.DEAD
		died.emit(self)
		return true
	return false

func _draw() -> void:
	if not alive:
		return
	var body := C_BODY
	if state == State.BREAK:
		body = C_HOT
	if hit_flash > 0.0:
		body = body.lerp(Color.WHITE, 0.55)

	var bob := sin(_bob) * 4.0

	# 外圈平台
	draw_arc(Vector2(0.0, bob), RADIUS + 26.0, 0.0, TAU, 48, Color(body.r, body.g, body.b, 0.10), 1.0, true)

	# 本体六边形
	var pts := PackedVector2Array()
	for i in 6:
		var a := _spin + TAU * float(i) / 6.0
		pts.append(Vector2(cos(a), sin(a)) * RADIUS + Vector2(0.0, bob))
	pts.append(pts[0])
	draw_colored_polygon(pts.slice(0, 6), Color(body.r, body.g, body.b, 0.16))
	draw_polyline(pts, Color(body.r, body.g, body.b, 0.95), 3.0, true)

	# 内核
	draw_circle(Vector2(0.0, bob), 13.0 + sin(_bob * 1.7) * 2.0, Color(1.0, 0.92, 0.75, 0.9))
	draw_circle(Vector2(0.0, bob), 22.0, Color(body.r, body.g, body.b, 0.18))

	# 护盾分层
	for i in shield:
		var r := RADIUS + 16.0 + i * 9.0
		var alpha := 0.55 if state != State.BREAK else 0.18
		draw_arc(Vector2(0.0, bob), r, 0.0, TAU, 40, Color(C_SHIELD.r, C_SHIELD.g, C_SHIELD.b, alpha), 2.0, true)

	if shield_flash > 0.0:
		draw_arc(Vector2(0.0, bob), RADIUS + 22.0, 0.0, TAU, 40, Color(1.0, 1.0, 1.0, shield_flash * 2.0), 4.0, true)

	if state == State.WINDUP:
		var k := 1.0 - clampf(timer / WINDUP_TIME, 0.0, 1.0)
		draw_arc(Vector2(0.0, bob), lerpf(190.0, 60.0, k), 0.0, TAU, 64, Color(C_HOT.r, C_HOT.g, C_HOT.b, 0.25 + 0.55 * k), 2.0, true)
		draw_arc(Vector2(0.0, bob), lerpf(120.0, 52.0, k), 0.0, TAU, 48, Color(1.0, 0.85, 0.6, 0.18 + 0.4 * k), 1.0, true)

	if state == State.BREAK:
		var k := clampf(break_timer / BREAK_TIME, 0.0, 1.0)
		draw_arc(Vector2(0.0, bob), RADIUS + 34.0, -PI * 0.5, -PI * 0.5 + TAU * k, 48, Color(1.0, 0.4, 0.35, 0.55), 3.0, true)
		for i in 5:
			var a2 := _spin * 0.5 + TAU * float(i) / 5.0
			draw_line(Vector2(cos(a2), sin(a2)) * (RADIUS - 10.0) + Vector2(0.0, bob), Vector2(cos(a2), sin(a2)) * (RADIUS + 6.0) + Vector2(0.0, bob), Color(0.2, 0.05, 0.05, 0.6), 2.0, true)
