extends UiTest
## Оформление стола (этап 1 реализма): кадры для сравнения «до / после».

const NEXT := {"type": "advance_phase"}
const QUIET := [NEXT, NEXT, NEXT, {"type": "submit_report", "report": "truth"}]


func scene_look_desk() -> void:
	await start()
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
	await click("site-site_peoples_drug_connecticut")
	await click("site-site_georgetown_post_office")
	await shot("look-map")
