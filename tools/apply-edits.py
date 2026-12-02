#!/usr/bin/env python3
"""Перенос правок автора из игры в репозиторий.
    python3 tools/apply-edits.py edits.json [edits-2.json …] [--dry]
Несколько файлов (с разных компьютеров) сводятся: разные тексты складываются, заметки
объединяются; если один текст в файлах правлен по-разному — правка не применяется, обе версии
печатаются (выберите нужную и запустите с одним файлом или поправьте файл).
Правки (поле text) записываются в content/*.json и i18n/ru.json; заметки (поле note) — в
docs/author-notes.md с источником. Источник: «<id элемента>|<путь поля>» или «i18n:<ключ>».
Если текст в репозитории уже не совпадает с исходным (orig), правка всё равно применяется,
а конфликт печатается — проверьте его глазами. После переноса: tools/validate.sh."""
import json, glob, os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ID_FIELDS = ['target_id', 'clue_id', 'cable_id', 'op_id', 'exam_id', 'request_id', 'dialog_id', 'id',
             'operative_id', 'decision_id', 'card_id', 'item_id', 'task_id', 'step_id', 'view']
SINGLES = {'campaign': 'campaign.json', 'balance': 'balance.json', 'map': 'map/sites.json', 'cues': 'map/cues.json'}


_cache = {}


def load(p):
    """Файл читается один раз: несколько правок одного файла копятся в одних и тех же данных."""
    if p not in _cache:
        _cache[p] = json.load(open(p, encoding='utf-8'))
    return _cache[p]


def dump(p, data):
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write('\n')


def steps(path):
    out = []
    for part in re.findall(r'[^.\[\]]+|\[\d+\]', path):
        out.append(int(part[1:-1]) if part.startswith('[') else part)
    return out


def find_item(item_id):
    """(файл, данные, элемент) — элемент контента с этим id."""
    if item_id in SINGLES:
        p = os.path.join(ROOT, 'content', SINGLES[item_id])
        d = load(p)
        return p, d, d
    for p in sorted(glob.glob(os.path.join(ROOT, 'content', '**', '*.json'), recursive=True)):
        d = load(p)
        for el in (d if isinstance(d, list) else [d]):
            if isinstance(el, dict) and any(el.get(k) == item_id for k in ID_FIELDS):
                return p, d, el
    return None, None, None


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    dry = '--dry' in sys.argv
    files = [a for a in sys.argv[1:] if not a.startswith('--')]
    edits, clashes = {}, 0
    for fp in files:
        for src, e in load(fp).items():
            if src not in edits:
                edits[src] = dict(e, _from=fp)
                continue
            cur = edits[src]
            if 'text' in e and 'text' in cur and e['text'] != cur['text']:
                print(f'✖ разные правки одного текста: {src}\n   {cur["_from"]}: {cur["text"][:160]}\n   {fp}: {e["text"][:160]}')
                cur['_clash'] = True
                clashes += 1
            elif 'text' in e:
                cur['text'] = e['text']
            if e.get('note') and e['note'] != cur.get('note'):
                cur['note'] = (cur.get('note', '') + ' / ' if cur.get('note') else '') + e['note']
    edits = {k: v for k, v in edits.items() if not v.get('_clash')}
    ru_path = os.path.join(ROOT, 'i18n', 'ru.json')
    ru = load(ru_path)
    changed_files = {}
    notes = []
    applied = conflicts = missing = 0
    for src, e in edits.items():
        if e.get('note'):
            notes.append((src, e.get('orig', ''), e.get('text'), e['note']))
        if 'text' not in e:
            continue
        new, orig = e['text'], e.get('orig', '')
        if src.startswith('i18n:'):
            key = src[5:]
            if key not in ru:
                print('✖ нет строки интерфейса', key); missing += 1; continue
            if ru[key] != orig and ru[key] != new:
                print('⚠ конфликт', src, '\n   сейчас:', ru[key][:120], '\n   было:  ', orig[:120]); conflicts += 1
            ru[key] = new
            changed_files[ru_path] = ru
            applied += 1
            continue
        item_id, path = src.split('|', 1)
        p, data, el = find_item(item_id)
        if el is None:
            print('✖ не найден элемент', item_id); missing += 1; continue
        node = el
        try:
            for s in steps(path):
                node = node[s]
        except (KeyError, IndexError, TypeError):
            print('✖ нет поля', src); missing += 1; continue
        if not isinstance(node, dict) or 'ru' not in node:
            print('✖ поле не текст', src); missing += 1; continue
        if node['ru'] != orig and node['ru'] != new:
            print('⚠ конфликт', src, '\n   сейчас:', node['ru'][:120], '\n   было:  ', orig[:120]); conflicts += 1
        node['ru'] = new
        changed_files[p] = data
        applied += 1
    if not dry:
        for p, data in changed_files.items():
            dump(p, data)
        if notes:
            np = os.path.join(ROOT, 'docs', 'author-notes.md')
            head = '' if os.path.exists(np) else '# Заметки автора из игры\n\nСобираются tools/apply-edits.py из edits.json. Разобранные — вычёркивать или удалять.\n'
            with open(np, 'a', encoding='utf-8') as f:
                f.write(head + f'\n## {datetime.date.today().isoformat()}\n\n')
                for src, orig, text, note in notes:
                    f.write(f'- **{src}** — {note}\n  - текст: «{(text or orig)[:200]}»\n')
    print(f'Файлов: {len(files)}, правок применено: {applied}, конфликтов с репозиторием: {conflicts}, '
          f'разных правок одного текста (не применены): {clashes}, не найдено: {missing}, заметок: {len(notes)}'
          + (' (пробный прогон)' if dry else ''))


main()
