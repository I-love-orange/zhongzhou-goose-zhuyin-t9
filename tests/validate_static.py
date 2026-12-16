#!/usr/bin/env python3
# Static checks for the Zhuyin-symbol zhuyin_t9 Zhongzhou Goose profile.
import json, os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
PACKAGE = os.path.join(ROOT, "package")
PROFILE = os.path.join(PACKAGE, "external", "data", "import-1797220923647")
SCHEMA = os.path.join(PROFILE, "zhuyin_t9.schema.yaml")
DICT = os.path.join(PROFILE, "zhuyin_t9.dict.yaml")
LAYOUT = os.path.join(PACKAGE, "external", "config", "TextKeyboardLayout.ㄅ ㄆ ㄇ ㄈ.json")
fails = []
def check(name, cond, detail=""):
    print(("[PASS] " if cond else "[FAIL] ") + name + ((" :: " + str(detail)) if detail and not cond else ""))
    if not cond: fails.append(name)

# 1. layout
layout = json.load(open(LAYOUT, encoding="utf-8"))
zh = layout["rime"]["zhuyin_t9"]
check("layout meta candidate_filter_mode=pinyin", zh["__meta__"]["candidate_filter_mode"] == "pinyin")
keys = {}
labels_by_code = {}
for row in zh["default"]:
    for key in row:
        step = (key.get("tap", {}).get("macro") or [{}])[0]
        if key.get("type") == "MacroKey" and step.get("keys"):
            keys[key.get("label", "")] = (key.get("displayText", ""), step["keys"][0]["fcitx"])
            labels_by_code[step["keys"][0]["fcitx"]] = (key.get("label", ""), key.get("displayText", ""))
groups = {
    "1": ("ㄚ", "ㄅ ㄉ ㄚ"), "2": ("ㄧ", "ㄍ ㄐ ㄞ ㄧ"), "3": ("ㄦ", "ㄓ ㄗ ㄢ ㄦ"),
    "4": ("ㄛ", "ㄆ ㄊ ㄛ"), "5": ("ㄨ", "ㄎ ㄑ ㄟ ㄨ"), "6": ("ㄣ", "ㄔ ㄘ ㄣ"),
    "7": ("ㄝ", "ㄇ ㄋ ㄜ ㄝ"), "8": ("ㄩ", "ㄏ ㄒ ㄠ ㄩ"), "9": ("ㄥ", "ㄕ ㄙ ㄤ ㄥ"),
    "0": ("ㄖ", "ㄈ ㄌㄡ ㄖ"),
}
for code, expected in groups.items():
    check(f"layout key {code} keycap -> {expected[1]} (no digit; primary label {expected[0]})",
          labels_by_code.get(code) == expected, labels_by_code.get(code))
plain_zero = zh["default"][2][4]
check("layout no 7↓ key; third row right has a plain digit 0 key",
      "7↓" not in labels_by_code and plain_zero.get("type") == "MacroKey" and
      plain_zero.get("label") == "0" and
      plain_zero.get("tap", {}).get("macro", [{}])[0].get("type") == "text" and
      plain_zero.get("tap", {}).get("macro", [{}])[0].get("text") == "0",
      plain_zero)
check("layout key 0 has same MacroKey weight/style as 1-9",
      zh["default"][3][1].get("weight") == 0.233 and labels_by_code.get("0") == ("ㄖ", "ㄈ ㄌㄡ ㄖ"),
      zh["default"][3][1])
check("layout english qwerty preserved", layout["default"][1][0]["label"] == "Q" and layout["default"][2][1]["label"] == "A")
bottom = zh["default"][3]
macro_labels = [k.get("label") for k in bottom if k.get("type") == "MacroKey"]
check("bottom row order includes ㄖ / 声调 / 数字 and 6 keys",
      len(bottom) == 6 and macro_labels == ["ㄖ", "声调", "数字"], (len(bottom), macro_labels))
num_btn = [k for k in bottom if k.get("label") == "数字"][0]
check("number key switches to __layer__:数字",
      num_btn.get("tap", {}).get("macro", [{}])[0].get("type") == "layer" and
      num_btn.get("tap", {}).get("macro", [{}])[0].get("target") == "__layer__:数字",
      num_btn)
num_layer = layout["rime"].get("__layer__:数字", {}).get("default", [])
num_texts = []
num_back = False
num_backspace = False
for row in num_layer:
    for k in row:
        if k.get("type") == "BackspaceKey":
            num_backspace = True
        for step in k.get("tap", {}).get("macro", []):
            if step.get("type") == "text":
                num_texts.append(step.get("text"))
            if step.get("type") == "layer" and step.get("mode") == "back":
                num_back = True
check("numeric layer has 4x3 keys, digits 0-9 via literal text, backspace and return-to-letters",
      [len(r) for r in num_layer] == [3, 3, 3, 3] and sorted(num_texts) == [str(i) for i in range(10)] and
      num_backspace and num_back,
      (num_layer, num_texts, num_back, num_backspace))

# 2. schema algebra / fixed symbol mapping
SYM = {
    'ㄅ':'1','ㄆ':'4','ㄇ':'7','ㄈ':'0','ㄉ':'1','ㄊ':'4','ㄋ':'7','ㄌ':'0',
    'ㄍ':'2','ㄎ':'5','ㄏ':'8','ㄐ':'2','ㄑ':'5','ㄒ':'8','ㄓ':'3','ㄔ':'6',
    'ㄕ':'9','ㄖ':'0','ㄗ':'3','ㄘ':'6','ㄙ':'9','ㄚ':'1','ㄛ':'4','ㄜ':'7',
    'ㄝ':'7','ㄞ':'2','ㄟ':'5','ㄠ':'8','ㄡ':'0','ㄢ':'3','ㄣ':'6','ㄤ':'9',
    'ㄥ':'9','ㄦ':'3','ㄧ':'2','ㄨ':'5','ㄩ':'8',
}
TONE_MARKS = {"ˉ":"!", "ˊ":"@", "ˇ":"#", "ˋ":"$"}
SEP = "\u200b"
schema = open(SCHEMA, encoding="utf-8").read()
rules = {}
for tok, code in re.findall(r'- "derive/\^([^$]+)\$/([^\"/]+)/"', schema):
    rules[tok] = code
check("algebra token rules present", len(rules) > 1500, len(rules))
def expected_code(tok):
    tone = tok[-1] if tok[-1] in TONE_MARKS else ""
    base = tok[:-1] if tone else tok
    if any(ch not in SYM for ch in base):
        return None
    code = SEP.join(SYM[ch] for ch in base)
    if tone:
        code += TONE_MARKS[tone]
    return code
bad_rules = [(t, c, expected_code(t)) for t, c in rules.items() if c != expected_code(t)]
check("every algebra rule obeys fixed Zhuyin->T9 mapping (0 is ㄈㄌㄡㄖ, separator U+200B)", not bad_rules, bad_rules[:5])
for label, tok, code in [("fo", "ㄈㄛ", "0" + SEP + "4"), ("lou", "ㄌㄡ", "0" + SEP + "0"), ("ou", "ㄡ", "0"), ("ru", "ㄖㄨ", "0" + SEP + "5")]:
    check(f"{label} token derives {code.replace(SEP, '<ZWSP>')}", rules.get(tok) == code, rules.get(tok))
check("speller alphabet includes 0", 'alphabet: "1234567890!@#$"' in schema)
check("speller initials includes 0", 'initials: "1234567890"' in schema)
check("speller delimiter includes U+200B zero-width separator", 'delimiter: " \'' + SEP + '"' in schema)
check("preedit_format strips U+200B and maps !@#$ to tone marks; no 7↓",
      "'xlit/!@#$/ˉˊˇˋ/'" in schema and ('xform/' + SEP + '//') in schema and "7↓" not in schema)
check("lua tone processor and comment filter registered",
      "lua_processor@*zhuyin_t9.tone_cycle" in schema and "lua_filter@*zhuyin_t9.comment" in schema)
check("spelling_hints/always_show_comments enabled",
      "spelling_hints: 8" in schema and "always_show_comments: true" in schema)
check("schema v1.0.5 has both t2s (zh_hans) and s2t (zh_hant) simplifiers in filter order",
      'version: "1.0.5"' in schema and
      "opencc_config: t2s.json" in schema and "opencc_config: s2t.json" in schema and
      "states: [繁體, 简体]" in schema and
      schema.find("- simplifier@zh_hans") < schema.find("- simplifier@zh_hant") < schema.find("- uniquifier") and
      schema.find("- lua_filter@*zhuyin_t9.comment") < schema.find("- simplifier@zh_hans"),
      "missing zh_hans/zh_hant simplifier configuration or wrong order")

# 3. dictionary
lines = open(DICT, encoding="utf-8").read().splitlines()
sep = lines.index("...")
entries = [ln.split("\t") for ln in lines[sep+1:] if ln.strip()]
tokens_used = set()
texts = set();
prefix_entries = []
for e in entries:
    code_tokens = e[1].split()
    tokens_used.update(code_tokens)
    texts.add(e[0])
    if len(code_tokens) == 1:
        prefix_entries.append((e[0], code_tokens[0]))
check("every dictionary token has an algebra rule", tokens_used <= set(rules), sorted(tokens_used - set(rules))[:5])
check("no trailing tone digits in dictionary codes", not any(re.search(r"[1-5]$", t) for t in tokens_used))
total_chars = lambda s: len(s)
multi_prefix = [(t, c) for t, c in prefix_entries if len(t) > 1]
check("no multi-character word is attached to a single-symbol prefix group", not multi_prefix, multi_prefix[:5])
single_symbols = set(SYM.keys())
bad_prefix = [(t, c) for t, c in prefix_entries if len(c) == 1 and c not in single_symbols]
check("single-symbol entries use single Zhuyin symbols (bare initials or complete single-symbol syllables)", not bad_prefix, bad_prefix[:5])
# key examples present
b_group = {t for t, c in prefix_entries if c == "ㄅ"}
check("ㄅ prefix group includes 八/把/白/半/包/北/本 and not 阿基米德/怕",
      {"八", "把", "白", "半", "包", "北", "本"} <= b_group and "阿基米德" not in b_group and "怕" not in b_group,
      sorted(b_group)[:10])
p_group = {t for t, c in prefix_entries if c == "ㄆ"}
check("ㄆ prefix group includes 怕/篇/拍/跑/派/平", {"怕", "篇", "拍", "跑", "派", "平"} <= p_group)
f_group = {t for t, c in prefix_entries if c == "ㄈ"}
check("ㄈ prefix group includes 佛/乏/付", {"佛", "乏", "付"} <= f_group)
single_chars = {e[0] for e in entries if len(e[0]) == 1}
single_prefix_chars = {t for t, c in prefix_entries if len(t) == 1 and len(c) == 1}
check("all 14022 single-char entries have a single-symbol prefix (including ㄧ/ㄨ/ㄩ)",
      len(single_chars) == 14022 and single_prefix_chars == single_chars and
      {"ㄧ", "ㄨ", "ㄩ"} <= {c for t, c in prefix_entries}, len(single_chars))
check("v1.0.5 high-weight shorthand entries exist (你需要/没问题/头儿)",
      any(e[0] == "你需要" and e[1] == "ㄋㄧ ㄒㄩ ㄧㄠ" for e in entries) and
      any(e[0] == "没问题" and e[1] == "ㄇㄟ ㄨㄣ ㄊㄧ" for e in entries) and
      any(e[0] == "头儿" and e[1] == "ㄊ ㄦ" for e in entries))
# complete syllable entries exist
def has_code(text, code):
    return any(e[0] == text and e[1] == code for e in entries)
check("八 has full syllable token ㄅㄚ", has_code("八", "ㄅㄚ") or any(e[0] == "八" and e[1].startswith("ㄅㄚ") for e in entries))
check("佛 has syllable token ㄈㄛ", any(e[0] == "佛" and e[1].startswith("ㄈㄛ") for e in entries))
check("你好 has full toned code ㄋㄧˇ ㄏㄠˇ", any(e[0] == "你好" and e[1] == "ㄋㄧˇ ㄏㄠˇ" for e in entries))
check("打印 has full toned code ㄉㄚˇ ㄧㄣˇ? -> ㄧㄣˋ", any(e[0] == "打印" and e[1] == "ㄉㄚˇ ㄧㄣˋ" for e in entries))
check("打击乐器 exists for t2s conversion test", any(e[0] == "打击乐器" for e in entries))
check("dictionary header records rime-ice/pinyin_simp sources and licenses",
      any("rime-ice" in l and "GPL-3.0" in l for l in lines[:20]) and
      any("pinyin_simp" in l and "Apache-2.0" in l for l in lines[:20]) and
      any("人工整理" in l for l in lines[:20]))
check("enable_sentence is enabled for full-input fallback",
      "enable_sentence: true" in schema)
check("multi-candidate fallback composition is configured (100 sentences / 20 homophones / cutoff 1.0)",
      "max_sentences: 100" in schema and "max_homophones: 20" in schema and
      "sentence_cutoff_threshold: 1.0" in schema)
comment_lua = open(os.path.join(PROFILE, "lua", "zhuyin_t9", "comment.lua"), encoding="utf-8").read()
check("comment filter has sentence annotation fallback, tab drill-down mode and hidden comments by default",
      "annotate_sentence" in comment_lua and "tab_mode" in comment_lua and
      'ctx:get_option("zhuyin_comments")' in comment_lua and 'cand.comment = ""' in comment_lua)
check("comment filter has greedy annotation fallback for user-dictionary phrase preedit",
      "tokens_for_text" in comment_lua and "strip_annotation_tones" in comment_lua and
      "cand.preedit = strip_annotation_tones" in comment_lua)
check("comment filter syncs zh_hant with zh_hans, uses canonical commit text and learned_phrases.tsv",
      "sync_hant_option" in comment_lua and "option_update_notifier" in comment_lua and
      "canonical_commit_text" in comment_lua and "get_selected_candidate" in comment_lua and
      "learned_phrases.tsv" in comment_lua and "visible_code" in comment_lua)
check("tone processor treats 0 as digit 0 and cleans Return raw commit",
      'for i = 0, 9 do' in open(os.path.join(PROFILE, "lua", "zhuyin_t9", "tone_cycle.lua"), encoding="utf-8").read()
      and 'repr == "Return"' in open(os.path.join(PROFILE, "lua", "zhuyin_t9", "tone_cycle.lua"), encoding="utf-8").read())
for text, code in [
    ("你好啊", "ㄋㄧˇ ㄏㄠˇ ㄚ"),
    ("中文", "ㄓㄨㄥˉ ㄨㄣˊ"),
    ("输入法", "ㄕㄨˉ ㄖㄨˋ ㄈㄚˇ"),
    ("点赞", "ㄉㄧㄢˇ ㄗㄢˋ"),
    ("九宫格", "ㄐㄧㄡˇ ㄍㄨㄥˉ ㄍㄜˊ"),
    ("中州鹅", "ㄓㄨㄥˉ ㄓㄡˉ ㄜˊ"),
    ("银行", "ㄧㄣˊ ㄏㄤˊ"),
    ("什么", "ㄕㄣˊ ㄇㄜ"),
    ("吖", "ㄚˉ"),
    ("锕", "ㄚˉ"),
    ("别这样", "ㄅㄧㄝˊ ㄓㄜˋ ㄧㄤˋ"),
    ("别担心", "ㄅㄧㄝˊ ㄉㄢˉ ㄒㄧㄣˉ"),
    ("行吧", "ㄒㄧㄥˊ ㄅㄚ"),
    ("一切顺利", "ㄧˉ ㄑㄧㄝˋ ㄕㄨㄣˋ ㄌㄧˋ"),
]:
    check(f"dictionary contains {text} with code {code}", has_code(text, code))
check("dictionary has no tokens outside the fixed symbol set",
      all(all(ch in SYM or ch in TONE_MARKS for ch in tok) for tok in tokens_used))

# 4. files
for name in ("tone_cycle.lua", "comment.lua", "annotations.tsv"):
    p = os.path.join(PROFILE, "lua", "zhuyin_t9", name)
    check(f"lua/zhuyin_t9/{name} exists", os.path.isfile(p) and os.path.getsize(p) > 0)
ann_lines = open(os.path.join(PROFILE, "lua", "zhuyin_t9", "annotations.tsv"), encoding="utf-8").read().splitlines()
check("annotations.tsv has 94423 merged entries with Zhuyin annotations",
      len(ann_lines) == 94423 and all("〔" in l and l.endswith("〕") for l in ann_lines), len(ann_lines))
bad_ann = []
for l in ann_lines:
    p = l.split("\t")
    if len(p) != 4 or len(p[0]) != len(p[1].split()) or not (p[3].startswith("〔") and p[3].endswith("〕")):
        bad_ann.append(l[:60])
check("annotations.tsv rows have one toned syllable per character and bracketed annotations",
      not bad_ann, bad_ann[:3])
check("annotations.tsv keeps all original Zhuyin entries (with modern additions on top)",
      any(l.startswith("你好\t") for l in ann_lines) and any(l.startswith("打印\t") for l in ann_lines))
check("public package source contains no personal learned_phrases.tsv or userdb files",
      not os.path.exists(os.path.join(PROFILE, "lua", "zhuyin_t9", "learned_phrases.tsv")) and
      not any(name.startswith("zhuyin_t9.userdb") for name in os.listdir(PROFILE)))

print(f"\nSTATIC TOTAL: {len(fails)} failed")
sys.exit(1 if fails else 0)
