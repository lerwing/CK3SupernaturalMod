#!/usr/bin/env python3
"""Quality checks of russian/*.yml against english/*.yml. Run from the repository root:

    python3 -I ru_localization_kit/tools/check.py

Reports, file:line key:
  TAGS       links/tags ([...], $...$, @icon!, #tag, #!, \\n) differ from the English
  ENGLISH    no Cyrillic at all (left untranslated)
  SCRIPT     characters of another script (CJK, Devanagari... the "召唤" kind)
  MIXED      a word mixing Cyrillic and Latin letters ("абomination"), or "В0@"-style debris
  LATIN      English words inside a Russian sentence
  OLD_TERM   a term we agreed to replace (see OLD_TERMS)
  NOTE       a translator's note left in the text ("опечатка", "поправляю"...)
Some LATIN/NOTE hits are legitimate (names, Latin of the Order); ALLOW_LATIN and ALLOW_KEYS hold the
known ones, and the glossary keys (spn_gloss_*) are skipped. Exit code 1 if TAGS, SCRIPT, MIXED or OLD_TERM found anything.
"""
import collections, glob, re, sys

P = 'supernatural_mod/localization/'
KRE = re.compile(r'^\s*([A-Za-z0-9_.\-]+):\d*\s*"(.*)"')
TOK = re.compile(r"\[[^\]]*\]|\$[^$\s]*\$|@\w+!|#\w+|#!|\\n")
STRIP = re.compile(r"\[[^\]]*\]|\$[^$]*\$|@\w+!|#\w+|#!|\\n|[\w.]+\.(com|log)\S*")
OK_CHARS = re.compile(r"[\u0000-\u007F -ÿЀ-ӿ‐-‧‰-⁞"
                      r"№™−①-⑳﻿]")
OLD_TERMS = ['Великий Магус', 'Великого Магуса', 'Великому Магусу', 'Великим Магусом',
             'Серебряная Спина', 'Серебряной Спин', 'Среброспин', 'Кряж', 'Бурелом',
             'Седобород', 'Полночь', 'Полночи', 'Полночью', 'В0@', 'В1@']
ALLOW_LATIN = set('''AGOT CK3 DLC YouTube Dlonem NPC Supernatural Compatibility Patch The Long Night Azor
Ahai Crusader Kings Silk Silver Nightblade JoeFedz Doverow Hutmacherer Kaan AlduinTWE EatanyBurger
shoutyman5 huntsmanra9 Adrian HMS Atalanta Ars Notoria WORK ORDER game Ex tenebris lux Non serviam
Vade Maecum Infernal Fors Factorum Respondeo Invocare Imperium Collegium medicus III Mk'''.split())
ALLOW_KEYS = {'spn_order.0190.t', 'spn_order.0180.t', 'spn_order.0823.t', 'spn_house_morningstar_motto',
              'send_interface_message_text', 'md_char1_log_info', 'md_char2_log_info',
              'vf_sc_mikaelson', 'spn_order.0363.desc', 'ev7.30.0.a', 'spn_hunt.0153.desc',
              'spn_debug_events.0470.desc', 'spn_debug_events.0409.desc'}
NOTE = re.compile(r'опечатк|поправляю|перевод:|примечани|translat|note:', re.I)


def parse(path):
    d = {}
    for n, l in enumerate(open(path, encoding='utf-8-sig'), 1):
        m = KRE.match(l.rstrip('\r\n'))
        if m:
            d[m.group(1)] = (m.group(2), n)
    return d


def main():
    hits = collections.Counter(); serious = 0
    for rf in sorted(glob.glob(P + 'russian/**/*.yml', recursive=True)):
        ef = rf.replace('russian', 'english')
        try:
            E = parse(ef)
        except FileNotFoundError:
            E = {}
        short = rf[len(P):]
        for n, l in enumerate(open(rf, encoding='utf-8-sig'), 1):
            bad = sorted({c for c in l.rstrip('\r\n') if not OK_CHARS.match(c)})
            if bad:
                print(f'SCRIPT   {short}:{n}', bad); hits['SCRIPT'] += 1
        for k, (v, n) in parse(rf).items():
            where = f'{short}:{n} {k}'
            if k in E and collections.Counter(TOK.findall(v)) != collections.Counter(TOK.findall(E[k][0])):
                print('TAGS    ', where); hits['TAGS'] += 1
            for t in OLD_TERMS:
                if t in v:
                    print('OLD_TERM', where, t); hits['OLD_TERM'] += 1
            if k in ALLOW_KEYS or k.startswith('spn_gloss_'):
                continue
            s = STRIP.sub(' ', v)
            if not re.search('[А-Яа-яЁё]', v):
                if k in E and re.search('[A-Za-z]{2,}', s):
                    print('ENGLISH ', where, '|', v[:60]); hits['ENGLISH'] += 1
                continue
            mixed = re.findall(r'\b\w*[А-Яа-яЁё]\w*[A-Za-z]\w*\b|\b\w*[A-Za-z]\w*[А-Яа-яЁё]\w*\b|\w\d@', s)
            if mixed:
                print('MIXED   ', where, mixed); hits['MIXED'] += 1
            latin = [w for w in re.findall(r"\b[A-Za-z][A-Za-z'-]{2,}\b", s) if w not in ALLOW_LATIN]
            if latin:
                print('LATIN   ', where, latin[:5]); hits['LATIN'] += 1
            if NOTE.search(v):
                print('NOTE    ', where, NOTE.findall(v)); hits['NOTE'] += 1
    print('summary:', dict(hits) or 'clean')
    sys.exit(1 if any(hits[x] for x in ('TAGS', 'SCRIPT', 'MIXED', 'OLD_TERM')) else 0)


if __name__ == '__main__':
    main()
