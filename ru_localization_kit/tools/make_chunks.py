#!/usr/bin/env python3
"""Turn todo.json (from rebuild.py) into numbered chunks of English text to translate.

    python3 -I ru_localization_kit/tools/make_chunks.py --todo todo.json --out work/

Writes work/items.json and work/chunk00.txt, chunk01.txt ... Each chunk line is
    <number> TAB <key> TAB <English text>
Translate each line into a file work/tr00.txt, tr01.txt ... as
    <number> SPACE <Russian text>
and apply them with apply.py. Lines with nothing to translate (only links, or the strings listed in
KEEP below) are skipped.
"""
import argparse, json, os, re

KRE = re.compile(r'^\s*([A-Za-z0-9_.\-]+):\d*\s*"(.*)"')
# Kept in the original language on purpose (Latin titles, the motto, debug placeholders).
KEEP = {'send_interface_message_text', 'spn_order.0190.t', 'spn_order.0180.t', 'spn_order.0823.t',
        'spn_house_morningstar_motto', 'md_char1_log_info', 'md_char2_log_info',
        'test_test_decision', 'test_test_decision_desc', 'test_test_decision_tooltip',
        'test_test_decision_confirm'}
ONLY_LINKS = re.compile(r'(\s*(\[[^\]]*\]|\$[^$]*\$|\\n)\s*)*')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--todo', default='todo.json')
    ap.add_argument('--out', default='work')
    ap.add_argument('--size', type=int, default=15000, help='characters of English per chunk')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    cache, items = {}, []
    for rf, k, why in json.load(open(a.todo)):
        ef = rf.replace('russian', 'english')
        if ef not in cache:
            cache[ef] = {m.group(1): m.group(2) for l in open(ef, encoding='utf-8-sig')
                         for m in [KRE.match(l.rstrip('\r\n'))] if m}
        v = cache[ef][k]
        if k in KEEP or ONLY_LINKS.fullmatch(v):
            continue
        items.append([rf, k, v, why])
    json.dump(items, open(os.path.join(a.out, 'items.json'), 'w'), ensure_ascii=False, indent=0)
    c = n = 0; buf = []; prev = None
    for i, (rf, k, v, why) in enumerate(items):
        if rf != prev:
            buf.append('## ' + rf); prev = rf
        buf.append(f'{i}\t{k}\t{v}'); n += len(v)
        if n > a.size:
            open(os.path.join(a.out, f'chunk{c:02d}.txt'), 'w').write('\n'.join(buf) + '\n')
            c += 1; n = 0; buf = []; prev = None
    if buf:
        open(os.path.join(a.out, f'chunk{c:02d}.txt'), 'w').write('\n'.join(buf) + '\n'); c += 1
    print(len(items), 'strings,', c, 'chunks,', sum(len(x[2]) for x in items), 'characters')


if __name__ == '__main__':
    main()
