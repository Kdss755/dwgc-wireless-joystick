extends Node2D
## 武器层：子弹 / 双刃环绕 / 核心雨拾取 / 武器升级掉落。
## 只做运动与碰撞检测，伤害与计分由 main 裁决。

signal hit_enemy(enemy, dmg, hit_pos)
signal hit_boss(dmg, hit_pos)
signal core_collected(pos)
signal drop_collected(pos)

var bullets: Array = []
var cores: Array = []
var drops: Array = []

var _weapon: Dictionary = {}
var _level := 1
var _orbit_angle := 0.0
var _orbit_cd: Dictionary = {}
var _last_player := Vector2.ZERO

func configure(def: Dictionary, level: int, fire_mult := 1.0) -> void:
	_weapon = preload("res://scripts/weapons.gd").stats(def, level, fire_mult)
	_level = level
	_orbit_cd.clear()
	queue_redraw()

func has_weapon() -> bool:
	return not _weapon.is_empty()

func weapon_id() -> String:
	return String(_weapon.get("id", ""))

## 发射一轮（ORBIT 不发射子弹，靠环绕刃接触）。
func fire(pos: Vector2, dir: Vector2) -> void:
	if _weapon.is_empty() or weapon_id() == "orbit":
		return
	var pellets := int(_weapon["pellets"])
	var spread := float(_weapon["spread"])
	var base := dir.normalized() if dir.length() > 0.01 else Vector2.RIGHT
	for i in pellets:
		var a := 0.0
		if pellets > 1:
			a = lerpf(-spread, spread, float(i) / float(pellets - 1))
		var d := base.rotated(a)
		bullets.append({
			"pos": pos + d * 20.0,
			"vel": d * float(_weapon["speed"]),
			"dmg": float(_weapon["dmg"]),
			"life": float(_weapon["life"]),
			"pierce": int(_weapon["pierce"]),
			"radius": float(_weapon["radius"]),
			"color": _weapon["color"],
			"hits": {},
		})

func spawn_cores(pos: Vector2, count: int) -> void:
	for i in count:
		var a := TAU * float(i) / float(maxi(count, 1)) + randf() * 0.4
		cores.append({
			"pos": pos + Vector2(cos(a), sin(a)) * randf_range(16.0, 54.0),
			"vel": Vector2(cos(a), sin(a)) * randf_range(120.0, 240.0) + Vector2(0.0, 40.0),
			"life": 6.0,
			"phase": randf() * TAU,
		})

func spawn_drop(pos: Vector2) -> void:
	drops.append({"pos": pos, "vel": Vector2(0.0, -40.0), "life": 12.0})

func clear_all() -> void:
	bullets.clear()
	cores.clear()
	drops.clear()
	_orbit_cd.clear()
	queue_redraw()

func tick(dt: float, enemies: Array, boss: Node, player_pos: Vector2) -> void:
	_last_player = player_pos
	_tick_bullets(dt, enemies, boss)
	_tick_orbit(dt, enemies, boss, player_pos)
	_tick_cores(dt, player_pos)
	_tick_drops(dt, player_pos)
	queue_redraw()

func _tick_bullets(dt: float, enemies: Array, boss: Node) -> void:
	for i in range(bullets.size() - 1, -1, -1):
		var b: Dictionary = bullets[i]
		var p: Vector2 = b["pos"]
		var v: Vector2 = b["vel"]
		p += v * dt
		b["pos"] = p
		b["life"] = float(b["life"]) - dt
		var dead := float(b["life"]) <= 0.0
		if not dead:
			for e in enemies:
				if not is_instance_valid(e) or not e.alive:
					continue
				var key: int = e.get_instance_id()
				if b["hits"].has(key):
					continue
				if p.distance_to(e.position) > float(b["radius"]) + float(e.radius):
					continue
				b["hits"][key] = true
				hit_enemy.emit(e, float(b["dmg"]), p)
				if int(b["pierce"]) <= 0:
					dead = true
					break
				b["pierce"] = int(b["pierce"]) - 1
		if not dead and boss != null and is_instance_valid(boss) and boss.alive:
			if p.distance_to(boss.position) <= float(b["radius"]) + 44.0:
				hit_boss.emit(float(b["dmg"]), p)
				dead = true
		if dead:
			bullets.remove_at(i)

func _tick_orbit(dt: float, enemies: Array, boss: Node, player_pos: Vector2) -> void:
	if weapon_id() != "orbit":
		return
	_orbit_angle += float(_weapon.get("orbit_spin", 3.2)) * dt
	var blades := 2 + clampi(_level - 1, 0, 2)
	var radius := float(_weapon.get("orbit_radius", 58.0))
	var points: Array[Vector2] = []
	for i in blades:
		var a := _orbit_angle + TAU * float(i) / float(blades)
		points.append(player_pos + Vector2(cos(a), sin(a)) * radius)

	for key in _orbit_cd.keys():
		_orbit_cd[key] = maxf(0.0, float(_orbit_cd[key]) - dt)

	for e in enemies:
		if not is_instance_valid(e) or not e.alive:
			continue
		var id: int = e.get_instance_id()
		if float(_orbit_cd.get(id, 0.0)) > 0.0:
			continue
		for pt in points:
			if pt.distance_to(e.position) <= 19.0 + float(e.radius):
				_orbit_cd[id] = 0.20
				hit_enemy.emit(e, float(_weapon["dmg"]), pt)
				break
	if boss != null and is_instance_valid(boss) and boss.alive and boss.vulnerable():
		for pt in points:
			if pt.distance_to(boss.position) <= 19.0 + 44.0:
				hit_boss.emit(float(_weapon["dmg"]) * 0.5, pt)
				break

func _tick_cores(dt: float, player_pos: Vector2) -> void:
	for i in range(cores.size() - 1, -1, -1):
		var c: Dictionary = cores[i]
		var p: Vector2 = c["pos"]
		var v: Vector2 = c["vel"]
		c["phase"] = float(c["phase"]) + dt * 5.0
		p += v * dt
		v *= 0.94
		v.y += 60.0 * dt
		c["pos"] = p
		c["vel"] = v
		c["life"] = float(c["life"]) - dt
		if p.distance_to(player_pos) <= 28.0:
			core_collected.emit(p)
			cores.remove_at(i)
			continue
		if float(c["life"]) <= 0.0:
			cores.remove_at(i)

func _tick_drops(dt: float, player_pos: Vector2) -> void:
	for i in range(drops.size() - 1, -1, -1):
		var d: Dictionary = drops[i]
		var p: Vector2 = d["pos"]
		var to := player_pos - p
		if to.length() < 320.0:
			d["vel"] = to.normalized() * 240.0
		p += Vector2(d["vel"]) * dt
		d["pos"] = p
		d["life"] = float(d["life"]) - dt
		if p.distance_to(player_pos) <= 30.0:
			drop_collected.emit(p)
			drops.remove_at(i)
			continue
		if float(d["life"]) <= 0.0:
			drops.remove_at(i)

func _draw() -> void:
	for b in bullets:
		var p: Vector2 = b["pos"]
		var v: Vector2 = b["vel"]
		var col: Color = b["color"]
		var tail := p - v.normalized() * (14.0 + float(b["radius"]) * 2.0)
		draw_line(tail, p, Color(col.r, col.g, col.b, 0.55), float(b["radius"]), true)
		draw_circle(p, float(b["radius"]) * 0.8, Color(1.0, 1.0, 1.0, 0.9))

	if weapon_id() == "orbit":
		var blades := 2 + clampi(_level - 1, 0, 2)
		var radius := float(_weapon.get("orbit_radius", 58.0))
		var col: Color = _weapon["color"]
		for i in blades:
			var a := _orbit_angle + TAU * float(i) / float(blades)
			var p := _last_player + Vector2(cos(a), sin(a)) * radius
			var dir := Vector2(cos(a + PI * 0.5), sin(a + PI * 0.5))
			draw_line(p - dir * 16.0, p + dir * 16.0, Color(1.0, 1.0, 1.0, 0.9), 3.0, true)
			draw_line(p - dir * 22.0, p + dir * 22.0, Color(col.r, col.g, col.b, 0.45), 6.0, true)
			draw_circle(p, 3.0, Color(1.0, 1.0, 1.0, 0.8))

	for c in cores:
		var p: Vector2 = c["pos"]
		var k: float = 0.5 + 0.5 * sin(float(c["phase"]))
		var r := 9.0 + 2.0 * k
		var pts := PackedVector2Array([
			p + Vector2(0.0, -r), p + Vector2(r, 0.0), p + Vector2(0.0, r), p + Vector2(-r, 0.0), p + Vector2(0.0, -r),
		])
		draw_colored_polygon(pts.slice(0, 4), Color(1.0, 0.84, 0.42, 0.28))
		draw_polyline(pts, Color(1.0, 0.84, 0.42, 0.95), 2.0, true)
		draw_circle(p, 3.0, Color(1.0, 1.0, 0.9, 0.9))

	for d in drops:
		var p: Vector2 = d["pos"]
		var t := Time.get_ticks_msec() / 220.0
		draw_arc(p, 17.0, t, t + TAU * 0.72, 20, Color(0.62, 1.0, 0.86, 0.85), 2.0, true)
		draw_arc(p, 9.0, -t, -t + TAU * 0.6, 16, Color(1.0, 1.0, 1.0, 0.7), 2.0, true)
		draw_circle(p, 4.0, Color(1.0, 1.0, 1.0, 0.9))
