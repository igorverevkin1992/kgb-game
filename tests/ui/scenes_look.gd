extends UiTest
## Оформление стола (этап 1 реализма): кадры для сравнения «до / после».

const NEXT := {"type": "advance_phase"}
const QUIET := [NEXT, NEXT, NEXT, {"type": "submit_report", "report": "truth"}]


func scene_look_desk() -> void:
	await start()
	# Фотокадр стола (этап 2): предметы — невидимые зоны поверх снимка, закрытый пульт притенён.
	if DeskView.photo_texture() != null:
		ok(exists("desk-photo"), "стол — фотокадр")
		ok(node("desk-object-counterintel").find_child("veil", false, false).color.a > 0.3, "закрытый предмет притенён")
		ok(node("desk-object-map").find_child("veil", false, false).color.a == 0.0, "открытый — без вуали")
		ok(exists("patch-console_covered"), "пульт до третьей фазы — под чехлом")
		eq(exists("patch-inbox_empty"), Cipher.unread_mail(Game.state, Game.content).is_empty(), "лоток пуст, только когда нет новой почты")
	await shot("look-desk")
	await start([NEXT, NEXT, NEXT])
	await shot("look-desk-night")


func scene_look_document() -> void:
	await start()
	await click("desk-object-inbox")
	await press("inbox-item-cable_a1_w1_file_vargas")
	await shot("look-document")
	await press("inbox-item-cable_a1_w1_post_clipping")
	await shot("look-clipping")


func scene_look_map() -> void:
	await start(QUIET + [NEXT])
	await click("desk-object-map")
	await press("op-op_a1_recon_first_virginia")
	await press("map-zoom-center")
	await click("site-site_peoples_drug_connecticut")
	await click("site-site_georgetown_post_office")
	await shot("look-map")


## Образец раскладки для генерации фотокадра стола (этап 2 реализма): без ярлыков, счётчиков,
## календаря, света и ЭЛТ, все предметы в полном цвете. Файл — build/screens/look-layout.png.
func scene_look_layout() -> void:
	Style.use_photo = false
	await start()
	# Лампу, стакан и лоток (в SVG они нарисованы сбоку) скрываем: tools/desk-layout.py дорисует
	# их видом сверху на чистом столе — без заплаток, которые модель приняла бы за стыки досок.
	for n in ["calendar", "lighting", "crt", "tea-glass", "desk-lamp"]:
		if exists(n):
			node(n).visible = false
	for c in node("plaque").get_children():
		c.visible = false
	for v in DeskView.OBJECTS:
		for c in node("desk-object-" + v).get_children():
			if c is PanelContainer:
				c.visible = false
			elif c is TextureRect:
				c.modulate = Color.WHITE
				if v == "inbox":
					c.visible = false
	await frames(2)
	await shot("look-layout")
	Style.use_photo = true
