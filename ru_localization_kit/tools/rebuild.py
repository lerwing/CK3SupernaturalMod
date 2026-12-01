#!/usr/bin/env python3
"""Rebuild every russian/*.yml from its english/*.yml after merging a new version of the mod.

Run from the repository root while the merge is in progress (HEAD = our branch before the merge,
the working tree = the merge result), e.g.:

    git merge --no-commit upstream/official
    python3 -I ru_localization_kit/tools/rebuild.py --base <OLD> --theirs upstream/official --todo todo.json --write

--base   the author's commit our Russian files were last brought up to date with (the previous version
         we merged, e.g. 04879b8 for 2.43). It is used to tell which English strings changed and to
         follow keys the author renamed.
--theirs the author's new commit (normally upstream/official).

For each key, in the English file's order and layout:
  1. our translation (HEAD), if the key exists there;
  2. our translation of a renamed key: the author's new key has the same Russian value as an old key
     had at --base, and the English text of both keys is identical;
  3. the author's value (--theirs) for a key we never had;
  4. the English text.
Commented-out `# key: "..."` lines keep our Russian version where we had one.
Keys we have that English no longer defines are kept at the end of the file under a comment.

todo.json lists [file, key, reason] for strings that need translating:
  "untranslated" - the value has no Cyrillic, "en_changed" - our translation, but the English changed
  since --base.
"""
import argparse, collections, glob, json, re, subprocess

P = 'supernatural_mod/localization/'
KRE = re.compile(r'^(\s*)([A-Za-z0-9_.\-]+)(:\d*)(\s*)"(.*)"(\s*#.*)?\s*$')
CRE = re.compile(r'^\s*#+\s*([A-Za-z0-9_.\-]+):\d*\s*"(.*)"')
CYR = re.compile('[А-Яа-яЁё]')
TAGS = re.compile(r"\[[^\]]*\]|\$[^$]*\$|@\w+!|#\w+|#!|\\n")


def git_text(rev, path):
    r = subprocess.run(['git', 'show', f'{rev}:{path}'], capture_output=True)
    return r.stdout.decode('utf-8-sig', 'replace').replace('\r\n', '\n') if r.returncode == 0 else None


def kv(text):
    d = {}
    for line in (text or '').split('\n'):
        m = KRE.match(line)
        if m:
            d[m.group(2)] = m.group(5)
    return d


def commented(text):
    d = {}
    for line in (text or '').split('\n'):
        m = CRE.match(line)
        if m and CYR.search(m.group(2)):
            d.setdefault(m.group(1), line)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', required=True)
    ap.add_argument('--theirs', default='upstream/official')
    ap.add_argument('--todo', default='todo.json')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()

    report = collections.Counter(); todo = []; renames = []
    for ef in sorted(glob.glob(P + 'english/**/*.yml', recursive=True)):
        rf = ef.replace('english', 'russian')
        h_text = git_text('HEAD', rf)
        H, U, B = kv(h_text), kv(git_text(a.theirs, rf)), kv(git_text(a.base, rf))
        HC = commented(h_text)
        EB = kv(git_text(a.base, ef))
        raw = subprocess.run(['git', 'show', f'HEAD:{rf}'], capture_output=True).stdout
        nl = '\r\n' if b'\r\n' in raw else '\n'
        lines = open(ef, encoding='utf-8-sig').read().replace('\r\n', '\n').split('\n')
        E = kv('\n'.join(lines))
        old_by_value = {}
        for k0, v0 in B.items():
            if k0 in H and k0 not in E:
                old_by_value.setdefault(v0, k0)
        used, out = set(), []
        for line in lines:
            if re.match(r'^\s*l_english:\s*$', line):
                out.append(line.replace('l_english', 'l_russian')); continue
            m = KRE.match(line)
            if m:
                k = m.group(2)
                k0 = old_by_value.get(U.get(k))
                if k in H:
                    v, src = H[k], 'ours'; used.add(k)
                elif k in U and k0 and EB.get(k0) == E[k]:
                    v, src = H[k0], 'rename'; used.add(k0); renames.append((rf, k0, k))
                elif k in U:
                    v, src = U[k], 'theirs'
                else:
                    v, src = m.group(5), 'english'
                report[src] += 1
                if src in ('ours', 'rename') and k in EB and EB[k] != E[k]:
                    todo.append((rf, k, 'en_changed'))
                elif not CYR.search(v) and re.search('[A-Za-z]{2,}', TAGS.sub('', v)):
                    todo.append((rf, k, 'untranslated'))
                out.append(f'{m.group(1)}{k}{m.group(3)}{m.group(4)}"{v}"{m.group(6) or ""}')
                continue
            c = CRE.match(line)
            out.append(HC[c.group(1)] if c and c.group(1) in HC else line)
        extra = [k for k in H if k not in used and k not in E]
        if extra:
            while out and not out[-1].strip():
                out.pop()
            out += ['', '# Keys kept from the earlier Russian translation; the English file no longer defines them.']
            out += [f' {k}:0 "{H[k]}"' for k in extra] + ['']
            report['obsolete_kept'] += len(extra)
        if a.write:
            open(rf, 'w', encoding='utf-8-sig', newline='').write('\n'.join(out).replace('\n', nl))
    print(dict(report))
    for r in renames:
        print('renamed:', *r)
    json.dump(todo, open(a.todo, 'w'), ensure_ascii=False, indent=0)
    print('to translate:', dict(collections.Counter(t[2] for t in todo)), '->', a.todo)


if __name__ == '__main__':
    main()
