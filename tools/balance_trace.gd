extends SceneTree
## Понедельная траектория рисков для одной стратегии (разбор баланса).
## Запуск: "$(tools/get-godot.sh)" --headless --path . --script res://tools/balance_trace.gd -- careful

func _init() -> void:
	var st := "careful"
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		st = args[0]
	var r := Autoplay.run(ContentLoader.game_content(), st)
	print("стратегия %s → %s" % [st, r.ending])
	print("фаза неделя  наружка крот след давление доверие фонд")
	for sn in r.snapshots:
		print("%4d %6d  %7d %4d %4d %8d %7d %6d" % [sn.act, sn.week, sn.risks.sog_heat, sn.risks.mole_hunt, sn.risks.treasury, sn.risks.moscow_pressure, sn.trust, sn.fund])
	var keys: Array = r.heat.keys()
	keys.sort()
	for k in keys:
		print("   %s %+d" % [k, r.heat[k]])
	quit()
