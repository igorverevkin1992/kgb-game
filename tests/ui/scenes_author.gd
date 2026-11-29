extends UiTest
## Режим правки текстов: Ctrl+щелчок по тексту письма открывает правку с источником; правка
## сразу видна в игре и записана в файл правок; «Вернуть исходный» откатывает.

const NEXT := {"type": "advance_phase"}
const QUIET := [NEXT, NEXT, NEXT, {"type": "submit_report", "report": "truth"}]
const L := "cable_a1_w2_letter_home"


func _ctrl_click(name: String) -> void:
	var c := node(name) as Control
	var pos := c.get_global_rect().get_center()
	for pressed in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = pressed
		e.ctrl_pressed = true
		e.position = pos
		e.global_position = pos
		Input.parse_input_event(e)
		await frames(1)
	await frames()


func scene_edit_letter_text() -> void:
	var saved := AuthorMode.edits.duplicate(true)
	Game.reset_for_test(H.run(H.fresh(), QUIET))
	Game.set_setting("author", true)
	await frames()
	ok(exists("author-badge"), "значок режима правки")
	await key(KEY_7)
	await press("inbox-folder-letters")
	await press("inbox-item-" + L)
	await _ctrl_click("doc-body")
	ok(exists("author-editor"), "Ctrl+щелчок открыл правку")
	has_text("author-source", L)
	await shot("author-editor")
	var orig := AuthorMode.current(L + "|body")
	Game.author_draft = "Здравствуй, Серёжа! Правка автора."
	Game.author_note = "Короче и теплее."
	await press("author-save")
	ok(not exists("author-editor"), "правка закрыта")
	has_text("document", "Правка автора")
	eq(AuthorMode.edits[L + "|body"].orig, orig, "исходный текст запомнен для переноса")
	eq(AuthorMode.edits[L + "|body"].note, "Короче и теплее.")
	ok(FileAccess.file_exists(AuthorMode.FILE), "файл правок записан")
	# Откат: исходный текст и пустой список правок для этого места.
	Game.author_open(Game.author_draft)
	Game.author_edit = {"shown": "", "candidates": [L + "|body"], "idx": 0}
	Game.changed.emit()
	await frames()
	await press("author-revert")
	eq(AuthorMode.current(L + "|body"), orig, "исходный текст возвращён")
	ok(not AuthorMode.edits.has(L + "|body"))
	AuthorMode.edits = saved
	AuthorMode.save_edits()


func scene_placeholder_guard() -> void:
	Game.reset_for_test()
	Game.set_setting("author", true)
	await frames()
	Game.author_edit = {"shown": "", "candidates": ["i18n:calendar.week"], "idx": 0}
	Game.author_draft = "Неделя"
	Game.changed.emit()
	await frames()
	ok(exists("author-warning"), "без подстановки {week} — предупреждение")
	await press("author-save")
	ok(exists("author-editor"), "такую правку не сохранить")
	Game.author_close()
	Game.set_setting("author", false)


func scene_chunk_guard() -> void:
	Game.reset_for_test()
	Game.set_setting("author", true)
	await frames()
	Game.author_edit = {"shown": "", "candidates": ["cable_a1_w1_file_vargas|body"], "idx": 0}
	Game.author_draft = "Совсем другой текст справки."
	Game.changed.emit()
	await frames()
	ok(exists("author-chunks"), "предупреждение о фрагментах-сведениях")
	has_text("author-source", "поле «текст»")
	await press("author-save")
	ok(exists("author-editor"), "правку, ломающую улику, не сохранить")
	Game.author_close()
	Game.set_setting("author", false)
