extends TestCase
## Обучение: шаги про выходы в город ждут недели, где выход есть, и засчитываются только делом.


func _step(s: Dictionary, acked := []) -> String:
	return String(Tutorial.current(H.content(), s, "", acked).get("step_id", ""))


func test_no_route_step_without_ops() -> void:
	var s: Dictionary = H.play(self, H.fresh(), [H.NEXT]).state  # среда первой недели: выходов нет
	eq(s.phase, "day")
	ok(Campaign.available_ops(s, H.content()).is_empty(), "в первую неделю выходов нет")
	var acked := ["tut_inbox", "tut_clue", "tut_cipher", "tut_day"]
	ok(_step(s, acked) != "tut_map", "маршрут не просят, пока выходов нет")
	ok(_step(s, acked) != "tut_free", "«Дальше — сами» не раньше, чем пройдены выходы")


func test_route_step_in_week_two() -> void:
	var s: Dictionary = H.play(self, H.fresh(), H.quiet_week() + [H.NEXT]).state  # среда второй недели
	ok(not Campaign.available_ops(s, H.content()).is_empty(), "во вторую неделю выход есть")
	eq(_step(s, ["tut_inbox", "tut_clue", "tut_cipher", "tut_day"]), "tut_map")
	ok(not Tutorial.done("planned_op", s, ""), "смена недели шаг не засчитывает")


func test_board_step_waits_for_dossier() -> void:
	var s := H.fresh()
	ok(not s.targets.values().any(func(t): return t.unlocked), "в начале досье нет")
	ok(not Tutorial.ready("pinned_clue", s, H.content()), "шаг доски ждёт досье")
	s.targets.tar_vargas_ellen.unlocked = true
	ok(Tutorial.ready("pinned_clue", s, H.content()))
