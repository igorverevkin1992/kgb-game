extends UiTest
## Документы с механикой: резолюция, «что следует из документа», дата и время во «Входящих»,
## обстановка и время выхода на карте, пометка радиоконтроля на маршруте.

const NEXT := {"type": "advance_phase"}


func _state_with(cable_ids: Array) -> Dictionary:
	var s := H.fresh()
	for id in cable_ids:
		if not s.delivered_cables.has(id):
			s.delivered_cables.append(id)
			s.arrived[id] = s.week
	return s


func scene_resolution_on_report() -> void:
	Game.reset_for_test(_state_with(["cable_a2_w14_operative_report"]))
	await frames()
	await key(KEY_7)
	await press("inbox-item-cable_a2_w14_operative_report")
	ok(exists("doc-consequences"), "блок «Что следует из документа»")
	has_text("resolution", "до воскресенья")
	has_text("inbox-item-cable_a2_w14_operative_report", "ждёт резолюции")
	await shot("doc-resolution")
	# Блок под длинным документом достижим прокруткой читалки.
	var reader: Node = node("doc-consequences").get_parent()
	while reader != null and not reader is ScrollContainer:
		reader = reader.get_parent()
	ok(reader != null, "документ — в прокручиваемой читалке")
	var sc: ScrollContainer = reader
	sc.scroll_vertical = int(sc.get_v_scroll_bar().max_value)
	await frames()
	var box: Control = node("doc-consequences")
	ok(box.get_global_rect().end.y <= sc.get_global_rect().end.y + 1, "низ блока виден после прокрутки")
	await shot("doc-resolution-bottom")
	await press("resolve-joke")
	eq(Game.state.resolutions.get("cable_a2_w14_operative_report"), "joke")
	has_text("resolution-done", "Отшучиваться")


func scene_inbox_time_and_order() -> void:
	await start([NEXT, NEXT, NEXT, {"type": "submit_report", "report": "truth"}])
	await key(KEY_7)
	var list: Node = node("inbox-list")
	var keys: Array = []
	for b in list.get_children():
		if String(b.name).begins_with("inbox-item-"):
			keys.append(Paperwork.received(Game.state, Game.content, Campaign.cable_by_id(Game.content, String(b.name).trim_prefix("inbox-item-"))).key)
	var sorted := keys.duplicate()
	sorted.sort()
	sorted.reverse()
	eq(keys, sorted, "свежие сверху, по дате и времени")
	has_text("inbox-list", "г., ")
	await shot("inbox-time")


func scene_map_situation_and_time() -> void:
	await start([NEXT, NEXT, NEXT, {"type": "submit_report", "report": "truth"}, NEXT])
	var s: Dictionary = Game.state.duplicate(true)
	for id in ["cable_a3_w24_radio", "cable_a1_w6_radio_winter"]:
		s.delivered_cables.append(id)
		s.arrived[id] = s.week
	s.radio = true
	Game.reset_for_test(s)
	await frames()
	await key(KEY_1)
	ok(exists("situation"), "блок «Обстановка» на карте")
	ok(exists("situation-cable_a3_w24_radio"), "сводка о Джорджтауне в обстановке")
	has_text("radio-status", "Радиоконтроль работает")
	var ops := Campaign.available_ops(Game.state, Game.content)
	ok(not ops.is_empty(), "есть выходы")
	await press("op-" + ops[0].op_id)
	ok(exists("time-picker"), "выбор времени выхода")
	await press("time-evening")
	eq(Game.map_draft.time, "evening")
	await shot("map-situation")
