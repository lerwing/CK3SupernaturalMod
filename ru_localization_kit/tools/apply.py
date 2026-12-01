#!/usr/bin/env python3
"""Check and write translations made from make_chunks.py chunks.

    python3 -I ru_localization_kit/tools/apply.py --work work/            # check only
    python3 -I ru_localization_kit/tools/apply.py --work work/ --write    # check, then write

Reads work/items.json and every work/tr*.txt ("<number> <Russian text>" per line; a later file
overrides an earlier one for the same number). A translation is refused, and nothing is written, if
its links and tags differ from the English: the same [...] , $...$ , @icon! , #tag , #! and \\n,
the same number of times. Write only after this reports "bad 0".
"""
import argparse, collections, glob, json, os, re

TOK = re.compile(r"\[[^\]]*\]|\$[^$\s]*\$|@\w+!|#\w+|#!|\\n")
LINE = re.compile(r'^(\s*([A-Za-z0-9_.\-]+):\d*\s*")(.*)("\s*(#.*)?)$')


def toks(s):
    return collections.Counter(TOK.findall(s))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default='work')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    items = json.load(open(os.path.join(a.work, 'items.json')))
    tr = {}
    for f in sorted(glob.glob(os.path.join(a.work, 'tr*.txt'))):
        for l in open(f, encoding='utf-8'):
            l = l.rstrip('\n')
            if l.strip():
                i, t = l.split(' ', 1); tr[int(i)] = t
    bad = 0
    for i, t in tr.items():
        e = items[i][2]
        if toks(e) != toks(t):
            bad += 1
            print('MISMATCH', i, items[i][1], '\n  missing:', dict(toks(e) - toks(t)), '\n  extra:  ', dict(toks(t) - toks(e)))
    print('translated', len(tr), 'of', len(items), '- bad', bad)
    if not (a.write and not bad):
        return
    by_file = collections.defaultdict(dict)
    for i, t in tr.items():
        by_file[items[i][0]][items[i][1]] = t
    for f, m in by_file.items():
        raw = open(f, encoding='utf-8-sig', newline='').read()
        nl = '\r\n' if '\r\n' in raw else '\n'
        lines = raw.split(nl); done = set()
        for n, l in enumerate(lines):
            mm = LINE.match(l)
            if mm and mm.group(2) in m and mm.group(2) not in done:
                lines[n] = mm.group(1) + m[mm.group(2)] + mm.group(4); done.add(mm.group(2))
        missing = [k for k in m if k not in done]
        if missing:
            print('not found in', f, missing)
        open(f, 'w', encoding='utf-8-sig', newline='').write(nl.join(lines))
    print('written')


if __name__ == '__main__':
    main()
