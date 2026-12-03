class_name DeskView
## Кабинет на сцене 1600×900: стена (0–300) и стол (300–900). Предметы — кнопки:
## клик открывает модуль. Координаты — в пикселях сцены (окончательная раскладка, арт — шаг 9).

## Прямоугольники предметов: name → [x, y, w, h, поворот°, svg].
const OBJECTS := {
	"mice": [750, 26, 310, 260, 0.0, "corkboard"],
	"counterintel": [1110, 30, 250, 250, 0.0, "console"],
	"map": [50, 360, 520, 416, -2.5, "map"],
	"cipher": [620, 330, 300, 290, 0.0, "fialka"],
	"inbox": [610, 650, 290, 222, 0.0, "inbox"],
	"finance": [950, 560, 230, 280, 5.0, "ledger"],
	"dialog": [1230, 590, 320, 260, 0.0, "recorder"],
	"archive": [40, 166, 300, 118, 0.0, "archive"],
	"evidence": [1395, 36, 180, 240, 0.0, "safe"],
}


static func build() -> Control:
	var room := Control.new()
	room.name = "room"
	room.set_anchors_preset(Control.PRESET_FULL_RECT)
	room.mouse_filter = Control.MOUSE_FILTER_IGNORE
	# Кабинет рисуется на слой ниже: ярлыки и счётчики предметов (z_index 1) выходят над светом
	# лампы и остаются читаемыми, но модули, открытые поверх стола, их закрывают.
	room.z_index = -1
	var photo := photo_texture()
	if photo != null:
		_build_photo(room, photo)
		return room
	# Стена — крашеная штукатурка, стол — ореховый шпон (фотофактуры CC0, assets/textures).
	room.add_child(Style.surface("wall_plaster", Rect2(0, 0, 1600, 300), Color(0.36, 0.41, 0.33)))
	room.add_child(Style.gradient(Color(0, 0, 0, 0.3), Color(0, 0, 0, 0.0), Rect2(0, 0, 1600, 300)))
	room.add_child(Style.surface("desk_walnut", Rect2(0, 300, 1600, 600), Color(0.66, 0.52, 0.42)))
	room.add_child(Style.rect(Color(Style.VENEER, 0.4), Rect2(0, 300, 1600, 600)))
	room.add_child(Style.gradient(Color(0, 0, 0, 0.0), Color(0, 0, 0, 0.35), Rect2(0, 300, 1600, 600)))
	# Кромка столешницы: блик сверху и тень, которую стол отбрасывает на стену.
	room.add_child(Style.gradient(Color(0, 0, 0, 0.0), Color(0, 0, 0, 0.5), Rect2(0, 270, 1600, 30)))
	room.add_child(Style.rect(Color(0.62, 0.47, 0.33), Rect2(0, 300, 1600, 2)))
	room.add_child(Style.rect(Color(0.29, 0.2, 0.13), Rect2(0, 302, 1600, 5)))
	var lamp := Style.art("lamp", Rect2(1000, 322, 150, 190))
	lamp.name = "desk-lamp"
	room.add_child(lamp)
	for v in OBJECTS:
		room.add_child(_object(v))
	# Стакан крепкого чая в подстаканнике — ночная смена без пепельницы (контент 16+).
	room.add_child(TeaGlass.new(Rect2(930, 440, 62, 92)))
	room.add_child(_lamp_light())
	room.add_child(_lighting())
	room.add_child(_plaque())
	room.add_child(Calendar.build())
	return room


## Фотокадр стола (этап 2 реализма): assets/art/desk_photo.* — один снимок всего кабинета,
## предметы на местах DeskView.OBJECTS. Вечером и ночью — desk_photo_night, если он есть.
## Нет файла — стол собирается из фактур и SVG, как раньше.
const PHOTO_EXT := ["webp", "png", "jpg"]
static func photo_texture() -> Texture2D:
	if not Style.use_photo:
		return null
	var phase := str(Game.state.get("phase", "morning")) if not Game.state.is_empty() else "morning"
	var names := ["desk_photo_night", "desk_photo"] if phase in ["evening", "night"] else ["desk_photo"]
	for n in names:
		for ext in PHOTO_EXT:
			var path := "res://assets/art/%s.%s" % [n, ext]
			if ResourceLoader.exists(path):
				return Style.tex(path)
	return null


static func _build_photo(room: Control, photo: Texture2D) -> void:
	var bg := TextureRect.new()
	bg.name = "desk-photo"
	bg.texture = photo
	bg.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	bg.stretch_mode = TextureRect.STRETCH_SCALE
	bg.size = Vector2(1600, 900)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	room.add_child(bg)
	# Варианты кадра — заплатки поверх фото (tools/desk-patch.py): почты нет — лоток пуст,
	# пульт ещё не выдан — под чехлом с пломбой.
	var night := photo.resource_path.contains("night")
	if Cipher.unread_mail(Game.state, Game.content).is_empty():
		_patch(room, "inbox_empty", night)
	if not Game.is_unlocked("counterintel"):
		_patch(room, "console_covered", night)
	for v in OBJECTS:
		room.add_child(_object(v, true))
	# На фото свой свет лампы. Вечером и ночью без ночного кадра — лёгкий полумрак поверх.
	var phase := str(Game.state.get("phase", "morning")) if not Game.state.is_empty() else "morning"
	if phase in ["evening", "night"] and not photo.resource_path.contains("night"):
		room.add_child(_lighting(true))
	room.add_child(_plaque(true))
	room.add_child(Calendar.build())


const PATCH_RECTS := {"inbox_empty": Rect2(600, 640, 310, 250), "console_covered": Rect2(1095, 18, 280, 280)}


static func _patch(room: Control, name: String, night: bool) -> void:
	for n in (["desk_patch_%s_night" % name] if night else []) + ["desk_patch_%s" % name]:
		var path := "res://assets/art/%s.webp" % n
		if ResourceLoader.exists(path):
			var tr := TextureRect.new()
			tr.name = "patch-" + name
			tr.texture = Style.tex(path)
			tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			tr.stretch_mode = TextureRect.STRETCH_SCALE
			tr.position = PATCH_RECTS[name].position
			tr.size = PATCH_RECTS[name].size
			tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
			room.add_child(tr)
			return


static func _plaque(photo := false) -> Control:
	var b := Button.new()
	b.name = "plaque"
	b.focus_mode = Control.FOCUS_NONE
	b.position = Vector2(40, 40)
	b.size = Vector2(300, 112)
	b.tooltip_text = T.t("service.title")
	var sb := Style.box(Color("#7d6a40"), Color("#5e4e2c"), 2, 0, 14)
	var hover := Style.box(Color("#8f7a4a"), Color("#5e4e2c"), 2, 0, 14)
	if photo:
		# Латунная табличка есть на фото — кнопка прозрачная, при наведении чуть светлеет.
		# Вечером и ночью (полумрак поверх фото) латунь подсвечена, чтобы тёмные буквы читались.
		var dusk := not Game.state.is_empty() and str(Game.state.get("phase", "")) in ["evening", "night"]
		sb = Style.box(Color(0.66, 0.54, 0.3, 0.45) if dusk else Color(0, 0, 0, 0), Color(0, 0, 0, 0), 0, 0, 14)
		hover = Style.box(Color(1, 0.92, 0.7, 0.12), Color(0, 0, 0, 0), 0, 0, 14)
	for s in ["normal", "hover", "pressed"]:
		b.add_theme_stylebox_override(s, sb if s != "hover" else hover)
	b.pressed.connect(Game.open_service)
	var v := Style.vbox(2)
	v.position = Vector2(16, 12)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(Style.label(T.t("game.title").to_upper(), Style.form(true), 22, Color("#1f1a0f"), false))
	v.add_child(Style.label(T.t("game.subtitle"), Style.form(), 14, Color("#1f1a0f"), false))
	var act := Style.label(Fmt.op_phase_named(Game.act(), Game.content), Style.form(true), 14, Color("#1f1a0f"), false)
	act.name = "act"
	v.add_child(act)
	v.add_child(Style.label("%s  [Esc]" % T.t("service.title"), Style.form(), 13, Color(0.12, 0.1, 0.06, 0.7), false))
	b.add_child(v)
	return b


static func _object(v: String, photo := false) -> Control:
	var o: Array = OBJECTS[v]
	var unlocked := Game.is_unlocked(v)
	var b := Button.new()
	b.name = "desk-object-" + v
	b.focus_mode = Control.FOCUS_NONE
	b.position = Vector2(o[0], o[1])
	b.size = Vector2(o[2], o[3])
	b.rotation_degrees = o[4]
	b.pivot_offset = b.size / 2
	b.disabled = not unlocked
	b.tooltip_text = T.t(_key(v, "object"))
	b.flat = true
	for s in ["normal", "hover", "pressed", "disabled", "focus"]:
		b.add_theme_stylebox_override(s, StyleBoxEmpty.new())
	b.pressed.connect(Game.open.bind(v))
	if photo:
		# Предмет уже на фото: кнопка — невидимая зона. Закрытый — притенён, наведение — тёплый отсвет.
		var veil := ColorRect.new()
		veil.name = "veil"
		veil.size = b.size
		veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
		veil.color = Color(0.05, 0.05, 0.04, 0.5) if not unlocked else Color(1, 0.9, 0.7, 0.0)
		b.add_child(veil)
		b.mouse_entered.connect(func(): if not b.disabled: veil.color.a = 0.1)
		b.mouse_exited.connect(func(): if not b.disabled: veil.color.a = 0.0)
	else:
		var tex := Style.art(o[5] if not (v == "inbox" and Cipher.unread_mail(Game.state, Game.content).size() > 0) else "inbox_full", Rect2(Vector2.ZERO, b.size))
		if v == "mice":
			tex.stretch_mode = TextureRect.STRETCH_SCALE  # рамка доски — на всю (узкую) зону
		if not unlocked:
			tex.modulate = Color(0.45, 0.45, 0.42)
		b.add_child(Style.shadow_for(tex.texture, b.size, Vector2(6, 9) if o[1] < 300 else Vector2(12, 16), 20.0, 0.7))
		b.add_child(tex)
		b.mouse_entered.connect(func(): if not b.disabled: tex.modulate = Color(1.12, 1.12, 1.1))
		b.mouse_exited.connect(func(): if not b.disabled: tex.modulate = Color.WHITE)
	if v == "map":
		b.add_child(SogMarks.new(Signals.sog_marks(Game.state.risks.sog_heat), b.size))
	if v == "mice" and not photo:
		var cork := Shells.CorkTexture.new(b.size - Vector2(24, 24))
		cork.position = Vector2(12, 12)
		b.add_child(cork)
		b.add_child(CorkCards.new(Game.state.targets.values().filter(func(t): return t.unlocked).size(), b.size))
	if v == "mice":
		var fresh := Campaign.unpinned_clues(Game.state, Game.content).size()
		if fresh > 0:
			var nb := Style.panel(Style.STAMP_RED, 6)
			nb.name = "board-new"
			nb.position = Vector2(b.size.x - 60, 24)
			nb.add_child(Style.label(str(fresh), Style.form(true), 20, Style.PAPER_LIGHT, false))
			nb.mouse_filter = Control.MOUSE_FILTER_IGNORE
			b.add_child(nb)
	if v == "cipher" and unlocked:
		var pending := Cipher.pending_directives(Game.state, Game.content).size()
		if pending > 0:
			var cb := Style.panel(Style.STAMP_RED, 6)
			cb.name = "cipher-pending"
			cb.position = Vector2(b.size.x - 52, 20)
			cb.add_child(Style.label(str(pending), Style.form(true), 20, Style.PAPER_LIGHT, false))
			cb.mouse_filter = Control.MOUSE_FILTER_IGNORE
			b.add_child(cb)
	if v == "dialog" and unlocked:
		var ready: int = Game.content.targets.filter(func(t): return Meeting.meet_error(Game.state, Game.content, t.target_id) == "").size()
		if ready > 0 or Game.state.meeting != null:
			var db := Style.panel(Style.STAMP_RED, 6)
			db.name = "dialog-ready"
			db.position = Vector2(b.size.x - 60, 20)
			db.add_child(Style.label(T.t("dialog.recording") if Game.state.meeting != null else str(ready), Style.form(true), 18, Style.PAPER_LIGHT, false))
			db.mouse_filter = Control.MOUSE_FILTER_IGNORE
			b.add_child(db)
	if v == "inbox":
		var unread := Cipher.unread_mail(Game.state, Game.content).size() + Decisions.pending(Game.state, Game.content).size() + (1 if Dangle.open(Game.state) else 0)
		if unread > 0:
			var badge := Style.panel(Style.STAMP_RED, 6)
			badge.name = "inbox-unread"
			badge.position = Vector2(b.size.x - 44, 66)
			badge.add_child(Style.label(str(unread), Style.form(true), 20, Style.PAPER_LIGHT, false))
			badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
			b.add_child(badge)
	if v == "evidence":
		var left: int = Evidence.open_count(Game.state, Game.content)
		if left > 0:
			var eb := Style.panel(Style.STAMP_RED, 6)
			eb.name = "evidence-new"
			eb.position = Vector2(b.size.x - 44, 20)
			eb.add_child(Style.label(str(left), Style.form(true), 20, Style.PAPER_LIGHT, false))
			eb.mouse_filter = Control.MOUSE_FILTER_IGNORE
			b.add_child(eb)
	# Бумажный ярлык с названием и клавишей.
	var tag := Style.panel(Style.PAPER_LIGHT, 4)
	tag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h := Style.hbox(8)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.add_child(Style.label(T.t(_key(v, "name")), Style.form(), 15, Style.INK, false))
	h.add_child(Style.label("[%d]" % Modules.hotkey(v) if unlocked else T.t("desk.locked", {"phase": Fmt.op_phase_in(Modules.unlock_act(v))}), Style.form(), 13, Color(Style.INK, 0.7), false))
	tag.add_child(h)
	b.add_child(tag)
	tag.position = Vector2((b.size.x - tag.get_combined_minimum_size().x) / 2, b.size.y - 16)
	# Ярлык и счётчики — над светом и всегда ровно: на повёрнутом предмете (карта, журнал) их
	# поворот обратно, иначе края бумажки рисуются ступеньками.
	for c in b.get_children():
		if c is PanelContainer:
			c.z_index = 1
			if b.rotation != 0.0:
				var pc: PanelContainer = c
				pc.rotation = -b.rotation
				pc.resized.connect(func(): pc.pivot_offset = pc.size / 2)
	return b


## Освещение кабинета: умножающий слой — светлое пятно лампы, полумрак по краям. Вечером и
## ночью полумрак гуще. Календарь с кнопками рисуется поверх — его читаемость не страдает.
static func _lighting(photo := false) -> Control:
	var r := ColorRect.new()
	r.name = "lighting"
	r.position = Vector2.ZERO
	r.size = Vector2(1600, 900)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = load("res://ui/light.gdshader")
	var phase := str(Game.state.get("phase", "morning")) if not Game.state.is_empty() else "morning"
	var ambient: float = {"morning": 0.7, "day": 0.68, "evening": 0.56, "night": 0.46}.get(phase, 0.66)
	if photo:
		ambient = 0.8
	m.set_shader_parameter("ambient", ambient)
	r.material = m
	return r


static func _lamp_light() -> Control:
	var g := Gradient.new()
	g.set_color(0, Color(1, 0.9, 0.67, 0.14))
	g.set_color(1, Color(1, 0.9, 0.67, 0))
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.22)
	gt.fill_to = Vector2(1.0, 0.22)
	var tr := TextureRect.new()
	tr.texture = gt
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.position = Vector2(640, 300)
	tr.size = Vector2(760, 600)
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return tr


static func _key(v: String, part: String) -> String:
	return ("inbox.%s" % part) if v == "inbox" else ("module.%s.%s" % [v, part])


## Красные отметки наружки поверх карты на столе.
class SogMarks extends Control:
	var count := 0
	func _init(n: int, sz: Vector2) -> void:
		count = n
		size = sz
		mouse_filter = Control.MOUSE_FILTER_IGNORE
	func _draw() -> void:
		var pts := [Vector2(0.6, 0.3), Vector2(0.42, 0.57), Vector2(0.72, 0.62), Vector2(0.3, 0.35), Vector2(0.8, 0.42)]
		for i in count:
			var p: Vector2 = pts[i] * size
			draw_line(p - Vector2(9, 9), p + Vector2(9, 9), Color("#c0281c"), 4)
			draw_line(p + Vector2(9, -9), p + Vector2(-9, 9), Color("#c0281c"), 4)


## Приколотые карточки досье на пробковой доске (по числу установленных целей).
class CorkCards extends Control:
	var count := 0
	func _init(n: int, sz: Vector2) -> void:
		count = n
		size = sz
		mouse_filter = Control.MOUSE_FILTER_IGNORE
	func _draw() -> void:
		# Места карточек заданы для доски шириной 680; на узкой доске — ужатые и пропорциональные.
		var sx := size.x / 680.0
		var cw := clampf(90.0 * sx * 1.5, 56.0, 90.0)
		var ch := cw * 0.69
		var slots := [Vector2(70, 60), Vector2(250, 40), Vector2(440, 70), Vector2(150, 150), Vector2(360, 160), Vector2(530, 140)]
		var shown: Array = slots.slice(0, count).map(func(p: Vector2) -> Vector2: return Vector2(minf(p.x * sx + 10.0, size.x - cw - 14.0), p.y))
		for i in range(1, shown.size()):
			draw_line(shown[i - 1] + Vector2(cw / 2, 10), shown[i] + Vector2(cw / 2, 10), Style.THREAD_RED, 2)
		for p in shown:
			draw_rect(Rect2(p, Vector2(cw, ch)), Style.PAPER_LIGHT)
			for k in 3:
				draw_line(p + Vector2(8, ch * 0.35 + k * ch * 0.19), p + Vector2(cw - 12 - k * 9, ch * 0.35 + k * ch * 0.19), Color("#8a8578"), 1)
			draw_circle(p + Vector2(cw / 2, 8), 5, Style.THREAD_RED)



## Гранёный стакан с чаем в мельхиоровом подстаканнике.
class TeaGlass extends Control:
	func _init(r: Rect2) -> void:
		name = "tea-glass"
		position = r.position
		size = r.size
		mouse_filter = Control.MOUSE_FILTER_IGNORE
	func _draw() -> void:
		var w := size.x - 16
		var h := size.y
		# Тень на столе.
		draw_circle(Vector2(w / 2 + 4, h - 4), w * 0.55, Color(0, 0, 0, 0.25))
		# Стекло и чай.
		var glass := Rect2(6, 4, w - 12, h * 0.55)
		draw_rect(glass, Color(0.85, 0.9, 0.92, 0.25))
		draw_rect(Rect2(glass.position + Vector2(2, glass.size.y * 0.18), glass.size - Vector2(4, glass.size.y * 0.18)), Color("#7a3b12"))
		for i in 4:
			var x := glass.position.x + 4 + i * (glass.size.x - 8) / 3.0
			draw_line(Vector2(x, glass.position.y), Vector2(x, glass.end.y), Color(1, 1, 1, 0.18), 1)
		# Подстаканник: корпус с узором и ручка.
		var holder := Rect2(2, h * 0.5, w - 4, h * 0.46)
		draw_rect(holder, Color("#a8a59a"))
		draw_rect(Rect2(holder.position, Vector2(holder.size.x, 4)), Color("#d6d3c6"))
		for i in 5:
			var cx := holder.position.x + 6 + i * (holder.size.x - 12) / 4.0
			draw_circle(Vector2(cx, holder.position.y + holder.size.y * 0.5), 3, Color("#7d7a70"))
		draw_rect(Rect2(holder.position.x - 2, holder.end.y - 5, holder.size.x + 4, 5), Color("#8f8c81"))
		draw_arc(Vector2(w + 2, h * 0.68), h * 0.15, -PI / 2, PI / 2, 12, Color("#a8a59a"), 4)
		# Ложечка.
		draw_line(Vector2(w * 0.62, -6), Vector2(w * 0.55, h * 0.4), Color("#c9c6b9"), 2)
