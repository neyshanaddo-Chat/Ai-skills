#!/usr/bin/env python3
"""List every translatable English string in the Pong template (keys for I18N_TABLE)."""
import re, sys, json
s = open(sys.argv[1], encoding="utf-8").read()
keys = []
def add(x):
    x = x.strip()
    if x and re.search(r"[A-Za-z]", x) and x not in keys: keys.append(x)
# 1. t('...') / t("...") calls
for m in re.finditer(r"""\bt\(\s*(['"])((?:\\.|(?!\1).)*)\1""", s):
    add(m.group(2).replace("\\'", "'"))
# 2. element text marked data-i18n
for m in re.finditer(r"<(\w+)[^>]*\bdata-i18n\b[^>]*>([^<]+)</\1>", s):
    add(m.group(2))
# 3. data blocks between /*i18n-start*/ and /*i18n-end*/: capitalised or multi-word literals, plus {p1} labels
blk = s[s.index("/*i18n-start*/"):s.index("/*i18n-end*/")]
for m in re.finditer(r"'((?:\\.|[^'])*)'", blk):
    v = m.group(1)
    if re.match(r"[A-Z{]", v) or " " in v: add(v)
# 4. help list items + theme names
for m in re.finditer(r"name: '([^']+)',\s+colors", s): add(m.group(1))
hb = s[s.index("function renderHelp"):s.index("function openHelp")]
for arr in re.finditer(r"li\(\[(.*?)\]\)", hb, re.S):
    for m in re.finditer(r"'((?:\\.|[^'])+)'", arr.group(1)): add(m.group(1))
skip = {"English", "Español", "Français", "Deutsch", "PONG – 2 Player"}
keys = [k for k in keys if k not in skip and not k.startswith("#") and "${" not in k]
json.dump(keys, sys.stdout, ensure_ascii=False, indent=0)
