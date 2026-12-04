extends TestCase
## Механики документов: обстановка, время выхода, радиоконтроль, резолюции, назначение документа.


func _at(week: int) -> Dictionary:
	var s := H.fresh()
	var c := H.content()
	while int(s.week) < week:
		s = H.play(self, s, H.quiet_week()).state
	return s


func test_situation_changes_exit_heat() -> void:
	var c := H.content()
	var s := H.fresh()
	var op := Campaign.op_by_id(c, "op_a1_recon_first_virginia")
	var r: Array = ["site_lee_highway_cleaners", "site_bethesda_hardware", "site_vienna_cleaners"]
	eq(int(Paperwork.exit_heat(s, c, op, r, "day").total), 0, "днём без обстановки — ноль")
	eq(int(Paperwork.exit_heat(s, c, op, r, "evening").total), int(c.balance.sdr.times.evening), "вечер пятницы — база")
	s.delivered_cables.append("cable_a2_w15_radio")
	s.arrived["cable_a2_w15_radio"] = s.week
	eq(int(Paperwork.exit_heat(s, c, op, r, "day").total), 6, "траур в Москве: +6 везде")
	s.week += 1
	eq(int(Paperwork.exit_heat(s, c, op, r, "day").total), 0, "через неделю обстановка закончилась")


func test_district_situation() -> void:
	var c := H.content()
	var s := H.fresh()
	s.delivered_cables.append("cable_a3_w24_radio")
	s.arrived["cable_a3_w24_radio"] = s.week
	var op := Campaign.op_by_id(c, "op_a1_recon_first_virginia")
	eq(int(Paperwork.exit_heat(s, c, op, ["site_lee_highway_cleaners", "site_bethesda_hardware", "site_vienna_cleaners"], "day").total), 0, "без Джорджтауна — не касается")
	eq(int(Paperwork.exit_heat(s, c, op, ["site_lee_highway_cleaners", "site_georgetown_post_office", "site_vienna_cleaners"], "day").total), 4, "точка в Джорджтауне — +4")


func test_time_on_route_and_heat_applied() -> void:
	var s: Dictionary = H.play(self, H.fresh(), H.quiet_week() + [H.NEXT]).state
	var a := H.plan("op_a1_recon_first_virginia")
	a["time"] = "evening"
	var r := Campaign.dispatch(s, H.content(), a)
	eq(r.error, "")
	eq(r.state.routes["op_a1_recon_first_virginia"].time, "evening")
	a["time"] = "midnight"
	has_text(Campaign.dispatch(s, H.content(), a).error, "утро, день или вечер")


func test_radio_marks_one_noise_cue() -> void:
	var s: Dictionary = H.play(self, H.fresh(), H.quiet_week() + [H.NEXT]).state
	s.radio = true
	var r := Campaign.dispatch(s, H.content(), H.plan("op_a1_recon_first_virginia"))
	var route: Dictionary = r.state.routes["op_a1_recon_first_virginia"]
	eq(route.cleared.size(), 1, "одна ложная примета помечена")
	var noise: Array = H.content().cues.filter(func(x): return x.kind == "noise").map(func(x): return x.tag)
	ok(noise.has(route.cleared[0]), "помечена именно ложная примета")
	s.radio = false
	eq(Campaign.dispatch(s, H.content(), H.plan("op_a1_recon_first_virginia")).state.routes["op_a1_recon_first_virginia"].cleared, [], "без радиоконтроля — без пометок")


func test_radio_switched_by_documents() -> void:
	var c := H.content()
	var s := H.fresh()
	ok(not Paperwork.radio_on(s))
	while int(s.week) < 5:
		s = H.play(self, s, H.quiet_week()).state
	ok(Paperwork.radio_on(s), "сводка 5-й недели включила радиоконтроль")


func test_resolution_and_silence() -> void:
	var c := H.content()
	var s := H.fresh()
	s.delivered_cables.append("cable_a2_w14_operative_report")
	s.arrived["cable_a2_w14_operative_report"] = s.week
	has_text(Campaign.dispatch(s, c, {"type": "resolve_document", "cable_id": "cable_a2_w14_operative_report", "option_id": "nope"}).error, "Выберите")
	var r := Campaign.dispatch(s, c, {"type": "resolve_document", "cable_id": "cable_a2_w14_operative_report", "option_id": "lie_low"})
	eq(r.error, "")
	eq(r.state.resolutions["cable_a2_w14_operative_report"], "lie_low")
	ok(not Delegation.available(r.state, c).any(func(o): return o.operative_id == "op_diplomat"), "«Дипломат» две недели недоступен")
	has_text(Campaign.dispatch(r.state, c, {"type": "resolve_document", "cable_id": "cable_a2_w14_operative_report", "option_id": "joke"}).error, "уже наложена")
	# Молчание: срок прошёл — последствия silence.
	var heat: int = s.risks.sog_heat
	var due := Paperwork.due_week(s, Campaign.cable_by_id(c, "cable_a2_w14_operative_report"))
	while int(s.week) <= due:
		s = H.play(self, s, H.quiet_week()).state
	eq(s.resolutions.get("cable_a2_w14_operative_report"), Paperwork.SILENCE, "резолюция не наложена — молчание")


func test_early_delegation_flag() -> void:
	var c := H.content()
	var s := H.fresh()
	ok(not Delegation.unlocked(s, c))
	s.flags.append(Delegation.EARLY_FLAG)
	ok(Delegation.unlocked(s, c), "резолюция «разрешить» открывает поручения сразу")


func test_purpose_and_info() -> void:
	var c := H.content()
	var s := H.fresh()
	var kinds := func(id): return Paperwork.purpose(s, c, Campaign.cable_by_id(c, id)).map(func(x): return x.kind)
	ok(kinds.call("cable_a2_w13_radio").has("situation") and kinds.call("cable_a2_w13_radio").has("radio_off"))
	ok(kinds.call("cable_ap_w8_report").has("decision"))
	ok(kinds.call("cable_gru_w19_note").has("dialog"))
	ok(kinds.call("cable_a1_w5_radio").has("task"), "сводка нужна для задания Центра")
	ok(Paperwork.is_info(s, c, Campaign.cable_by_id(c, "cable_a2_w9_press_spy_novel")), "рецензия на роман — для сведения")


func test_received_time_sorted() -> void:
	var c := H.content()
	var s := H.fresh()
	var a := Paperwork.received(s, c, Campaign.cable_by_id(c, "cable_a1_w1_staff"))
	ok(a.hour >= 0 and a.hour < 24 and a.minute < 60)
	eq(a, Paperwork.received(s, c, Campaign.cable_by_id(c, "cable_a1_w1_staff")), "время постоянное")
	var b := Paperwork.received(s, c, Campaign.cable_by_id(c, "cable_a1_w2_directive"))
	ok(b.key > a.key, "документ второй недели позже первой")
