#!/usr/bin/env python3
"""Таблица «документ → механика»: docs/audit-documents.md из content/. Запуск из корня репозитория."""
import json,glob,collections
L=lambda p: json.load(open(p))
cables=L('content/cables/act1.json')
clues=[c for f in glob.glob('content/clues/*.json') for c in (L(f) if isinstance(L(f),list) else L(f).get('clues',[]))]
tasks=L('content/tasks/centre.json'); tasks=tasks if isinstance(tasks,list) else tasks.get('tasks',[])
ev=[L(f) for f in glob.glob('content/evidence/*.json')]
KIND={'directive':'указание Центра','agent_report':'рапорт','vgu_note':'ориентировка','intercept':'сводка перехвата','anonymous':'анонимное письмо','personnel_file':'характеристика','press_clipping':'вырезка','letter':'письмо'}
def t(x): return x.get('ru','') if isinstance(x,dict) else str(x)
rows=[];info=collections.defaultdict(list);cnt=collections.Counter()
for c in cables:
    m=[]
    id=c['cable_id']
    if any(cl.get('source',{}).get('channel')=='document' and cl['source'].get('from')==id for cl in clues): m.append('улики')
    if c.get('resolution'): m.append('резолюция'+(f" (срок {c['resolution'].get('due_weeks')} нед.)" if c['resolution'].get('due_weeks') else ''))
    if c.get('reply'): m.append('ответ домой')
    if c.get('situation'):
        s=c['situation']; m.append(f"обстановка {s['sog_heat']:+d} на {s['weeks']} нед.")
    if c.get('radio'): m.append('радиоконтроль '+('вкл.' if c['radio']=='on' else 'выкл.'))
    if c.get('teaches'): m.append('приём наружки')
    if c.get('decision_id'): m.append('решение')
    if c.get('dialog_id'): m.append('разговор')
    if any(id in tk.get('needs_cables',[]) for tk in tasks): m.append('задание Центра')
    if any(e.get('cable_id')==id for e in ev): m.append('вещдок')
    for x in m: cnt[x.split(' ')[0]]+=1

    if not m and c['kind']!='directive': info[c['act']].append(f"{c['week']}: {t(c['subject'])} (`{id}`)")
    rows.append((c['act'],c['week'],KIND.get(c['kind'],c['kind']),t(c['subject']),id,', '.join(m) if m else ('указание' if c['kind']=='directive' else '**для сведения**')))
out=['# Аудит документов: что из каждого следует для игры','',
'Таблица собрана из `content/` (декабрь 2026). Механики — `engine/paperwork.gd`, правила полей — `docs/content-guide.md`.','',
f'Всего документов: {len(cables)}. Указаний Центра: {sum(1 for c in cables if c["kind"]=="directive")}. «Для сведения» (без механики): {sum(len(v) for v in info.values())}.','',
'## Сколько документов с каждой механикой','']
for k,v in sorted(cnt.items(),key=lambda x:-x[1]): out.append(f'- {k}: {v}')
out+=['','## Документы «для сведения» по фазам','','Их можно оставить фоном или дать им механику (см. предложения ниже).','']
for a in sorted(info):
    out.append(f'### Фаза {a}'); out+=['- неделя '+x for x in info[a]]; out.append('')
out+=['## Предложения на будущее','',
'1. **Факты доклада из документов.** Ночной доклад в Центр мог бы требовать выбора по важной сводке недели: доложить как есть, приукрасить или промолчать (как с фактами из журнала).',
'2. **Характеристики как козыри.** Сведения из характеристик и анкет — козыри в беседе с тем же человеком (сейчас козыри — только улики доски).',
'3. **Вырезки как события календаря.** Заметка о приёме, конференции или визите — новая точка на карте на одну неделю (выход «под прикрытием события»).',
'4. **Анонимные письма — проверка.** Проверить письмо выходом или запросом в Центр; ложное письмо — наружка, верное — улика.','',
'## Таблица','','| Фаза | Неделя | Вид | Документ | id | Что следует |','|---|---|---|---|---|---|']
for r in sorted(rows,key=lambda r:(r[0],r[1],r[4])):
    out.append('| %s | %s | %s | %s | `%s` | %s |'%(r[0],r[1],r[2],r[3].replace('|','/'),r[4],r[5]))
open('docs/audit-documents.md','w').write('\n'.join(out)+'\n')
print('docs/audit-documents.md:', len(cables), 'документов, для сведения:', sum(len(v) for v in info.values()))
