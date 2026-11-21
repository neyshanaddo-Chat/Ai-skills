#!/usr/bin/env python3
"""Check translation coverage and embed assets/i18n.json into the template.
Usage: python3 inject_i18n.py assets/pong-template.html assets/i18n.json
Fails if any UI string is missing a translation or a translation drops/changes a {placeholder}."""
import json, re, subprocess, sys, os
tpl, table_path = sys.argv[1], sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
keys = json.loads(subprocess.check_output([sys.executable, os.path.join(here, "extract_strings.py"), tpl]))
table = json.load(open(table_path, encoding="utf-8"))
ph = lambda s: sorted(re.findall(r"\{\w+\}", s))
problems = []
for k in keys:
    row = table.get(k)
    if not row or len(row) != 3 or not all(row): problems.append(f"missing: {k}"); continue
    for lang, v in zip(["es", "fr", "de"], row):
        if ph(v) != ph(k): problems.append(f"placeholder mismatch [{lang}]: {k} -> {v}")
unused = [k for k in table if k not in keys]
if problems:
    print("\n".join(problems)); sys.exit(1)
s = open(tpl, encoding="utf-8").read()
data = json.dumps({k: table[k] for k in keys}, ensure_ascii=False, separators=(",", ":"))
s2 = re.sub(r"/\*I18N\*/.*?/\*END-I18N\*/", lambda m: "/*I18N*/" + data + "/*END-I18N*/", s, flags=re.S)
open(tpl, "w", encoding="utf-8").write(s2)
print(f"OK: {len(keys)} strings × 3 languages embedded" + (f"; {len(unused)} unused entries ignored" if unused else ""))
