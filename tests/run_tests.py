#!/usr/bin/env python3
# Real-RIME automated tests for Zhongzhou Goose zhuyin_t9 (Zhuyin-symbol edition).
import os, re, shutil, subprocess, sys

PROBE = os.environ.get("RIME_PROBE", "/opt/rimebuild/rime_probe")
USER_DIR = os.environ.get("RIME_USER_DIR", "/opt/rimebuild/rime-test/user")
SHARED_DIR = os.environ.get("RIME_SHARED_DIR", "/opt/rimebuild/rime-test/shared")

def remove_userdb():
    for name in os.listdir(USER_DIR) if os.path.isdir(USER_DIR) else []:
        if name.endswith(".userdb") or ".userdb." in name:
            p = os.path.join(USER_DIR, name)
            if os.path.isdir(p): shutil.rmtree(p, ignore_errors=True)
            else:
                try: os.remove(p)
                except OSError: pass

remove_userdb()

# Isolate learned_phrases.tsv so the learning tests are deterministic, then
# restore whatever the caller had before this run.
LEARNED_PATH = os.path.join(USER_DIR, "lua", "zhuyin_t9", "learned_phrases.tsv")
LEARNED_HEADER = "# code\ttext\tplain\tann\tcount\n"
learned_before = None
if os.path.isfile(LEARNED_PATH):
    with open(LEARNED_PATH, "r", encoding="utf-8") as f:
        learned_before = f.read()
os.makedirs(os.path.dirname(LEARNED_PATH), exist_ok=True)
def reset_learned():
    with open(LEARNED_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(LEARNED_HEADER)
reset_learned()

script_parts = []
def section(mark, lines):
    script_parts.append(f"clear\nmark {mark}\n" + "\n".join(lines))

F12 = "quietkey F12"
ZW = "\u200b"
section("t_one", ["quiettype 1", "state", "all"])
section("t_one_b", ["quiettype 1", "tab ㄅ 4", "state", "all"])
section("t_one_a", ["quiettype 1", "tab ㄚ 4", "state", "all"])
section("t_four_p", ["quiettype 4", "state", "all", "tab ㄆ 4", "state", "all"])
section("t_b_then_1", ["quiettype 1", "tab ㄅ 4", "all", "quiettype 1", "state", "all"])
section("t_eleven", ["quiettype 11", "state", "all"])
section("t_eleven_tone3", ["quiettype 11", F12, F12, F12, "state", "all"])
lines = ["quiettype 11"]
for _ in range(5):
    lines += [F12, "state"]
section("t_tone_cycle", lines)
section("t_zero_group", ["quiettype 0", "state", "all", "tab ㄡ 4", "all"])
section("t_zero_f", ["quiettype 0", "tab ㄈ 4", "all"])
section("t_fo", ["quiettype 04", "state", "all"])
section("t_lou", ["quiettype 00", "state", "all"])
section("t_ru", ["quiettype 05", "state", "all"])
section("t_zero_return", ["quiettype 0", "quietkey Return", "commit", "state"])
section("t_phrase_return", ["quiettype 1171229", "quietkey Return", "commit"])
section("t_single7", ["quiettype 7", "state", "all"])
section("t_single8", ["quiettype 8", "state", "all"])
section("t_7288", ["quiettype 7288", "state", "all"])
section("t_7288_flow", ["quiettype 7288", "tab ㄋㄧ 8", "state", "all", "pick 0", "state", "all",
                        "tab ㄏㄠ 8", "state", "all", "pick 0"])
section("t_tone88", ["quiettype 72", F12, F12, F12, "quiettype 88", "state", "all",
                      "tab ㄋㄧˇ 9", "state", "all", "pick 0", "state", "all",
                      "tab ㄏㄠ 8", "state", "all"])
section("t_tone88_t1", ["quiettype 72", F12, F12, F12, "quiettype 88", F12, "state", "all",
                         "tab ㄋㄧˇ 9", "state", "all"])
section("t_neutral", ["quiettype 71", "state", "all"])
section("t_ma_t1", ["quiettype 71", F12, "state", "all"])
section("t_print", ["quiettype 11", F12, F12, F12, "quiettype 26", F12, F12, F12, F12, "state", "all", "pick 0"])
section("t_cheng", ["quiettype 11", F12, F12, F12, "quiettype 69", F12, F12, "quiettype 2", F12, F12,
                    "quiettype 423", F12, F12, F12, F12, "state", "all"])
section("t_simplified", ["quiettype 11", F12, F12, F12, "quiettype 22", F12, "quiettype 87", F12, F12, F12, F12,
                         "quiettype 52", F12, F12, F12, F12, "state", "all"])
section("t_backspace", ["quiettype 11", "quietkey BackSpace", "state", "quietkey BackSpace", "state"])
section("t_72881", ["quiettype 72881", "state", "all", "pick 0"])
section("t_common_zhongwen", ["quiettype 35956", "state", "all"])
section("t_common_shurufa", ["quiettype 950501", "state", "all"])
section("t_72888_fallback", ["quiettype 72888", "state", "all", "pick 0"])
section("t_72882_shortcut", ["quiettype 72882", "state", "all", "pick 0"])
section("t_common_dianzan", ["quiettype 12333", "state", "all"])
section("t_common_jiugongge", ["quiettype 22025927", "state", "all"])
section("t_common_zhongzhoue", ["quiettype 359307", "state", "all"])
section("t_common_yinhang", ["quiettype 2689", "state", "all"])
section("t_common_shenme", ["quiettype 9677", "state", "all"])
section("t_tone1_jia", ["quiettype 1", F12, "state", "all"])
section("t_72881_tone1", ["quiettype 72881", F12, "state", "all"])
section("t_biezheyang", ["quiettype 1273729", "state", "all", "pick 0"])
section("t_damajiang_direct", ["quiettype 1171229", "state", "all", "pick 0"])
section("t_damajiang_flow", ["quiettype 1171229", "state", "all",
                             "tab ㄉㄚ 8", "state", "all", "pick 0", "state", "all",
                             "tab ㄋㄚ 8", "state", "all", "pick 2", "state", "all", "pick 1"])
section("t_shortcut_75564", ["quiettype 75564", "state", "all", "pick 0"])
section("t_hant_toggle", ["quiettype 2689", "state", "all",
                          "option zh_hans 0", "state", "all",
                          "option zh_hans 1", "state", "all"])
section("t_hant_direct", ["option zh_hans 0", "quiettype 1273729", "state", "all",
                          "pick 0", "option zh_hans 1"])
section("t_learn_063", ["quiettype 063", "state", "all",
                        "tab ㄖㄣ 8", "pick 0", "state", "all", "pick 0",
                        "quiettype 063", "state", "all", "pick 2",
                        "quiettype 063", "state", "all", "pick 1",
                        "quiettype 063", "state", "all"])
# Traditional sequential-learning case runs in a second fresh session so that
# no earlier userdb/learned-phrase state can shift its single-character order.
DMG_SECTION = ["option zh_hans 0", "quiettype 1171229", "state", "all",
               "tab ㄉㄚ 8", "pick 0", "tab ㄋㄚ 8", "pick 2", "pick 1"]
section("t_comments_hidden", ["option zhuyin_comments 0", "quiettype 1171229", "tab ㄉㄚ 8", "state", "all"])
script = "option zhuyin_comments 1\n" + "\n".join(script_parts) + "\nquit\n"

proc = subprocess.run([PROBE, USER_DIR, SHARED_DIR], input=script, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
out = proc.stdout
learned_after = ""
if os.path.isfile(LEARNED_PATH):
    with open(LEARNED_PATH, "r", encoding="utf-8") as f:
        learned_after = f.read()

# Second probe: clean learned phrases/userdb, Traditional mode sequential picks.
reset_learned()
remove_userdb()
script2 = "option zhuyin_comments 1\nclear\nmark t_hant_dmg\n" + "\n".join(DMG_SECTION) + "\nquit\n"
proc2 = subprocess.run([PROBE, USER_DIR, SHARED_DIR], input=script2, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
out2 = proc2.stdout
learned_after_dmg = ""
if os.path.isfile(LEARNED_PATH):
    with open(LEARNED_PATH, "r", encoding="utf-8") as f:
        learned_after_dmg = f.read()
try:
    if learned_before is None:
        os.remove(LEARNED_PATH)
    else:
        with open(LEARNED_PATH, "w", encoding="utf-8", newline="\n") as f:
            f.write(learned_before)
except OSError:
    pass
for probe_out in (out, out2):
    if "SCHEMA=zhuyin_t9" not in probe_out:
        print(probe_out[:4000]); print("FATAL: probe did not load zhuyin_t9"); sys.exit(2)
out = out + "\n" + out2

sections = {}
cur = None
for line in out.splitlines():
    m = re.match(r"^=== MARK (\S+) ===$", line)
    if m:
        cur = m.group(1); sections[cur] = []
    elif cur:
        sections[cur].append(line)

def parse_state(lines, i):
    m = re.match(r'^\[([^\]]+)\] input="([^"]*)" preedit="([^"]*)" cands=(\d+)', lines[i])
    if not m or m.group(1) not in ("state", "after-tab"):
        return None, i
    st = {"tag": m.group(1), "input": m.group(2), "preedit": m.group(3).replace("\u200b", ""), "cands": [], "tabs": []}
    j = i + 1
    if j < len(lines) and lines[j].startswith("  candidates:"):
        cl = lines[j].strip()[len("candidates:"):].strip()
        for cm in re.finditer(r"\[(\d+)\]([^\s\[\]]+?)(?:\{([^{}]*)\})?(?=\s+\[\d+\]|\s*$)", cl):
            st["cands"].append({"text": cm.group(2), "comment": cm.group(3) or ""})
        j += 1
    if j < len(lines) and lines[j].strip().startswith("TABS["):
        inner = lines[j].strip()[5:-1]
        if inner:
            for tok in inner.split(" | "):
                p = tok.split(":")
                st["tabs"].append({"label": p[0], "span": int(p[1]), "source": int(p[2])})
        j += 1
    return st, j

def parse(name):
    lines = sections.get(name, [])
    ev = {"states": [], "alls": [], "commits": []}
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("[all] "):
            inner = re.sub(r" \(total=\d+\)$", "", line[len("[all] "):])
            items = []
            if inner:
                for tok in inner.split(" | "):
                    m = re.match(r"^(.*?)(?:\{([^{}]*)\})?$", tok)
                    items.append({"text": m.group(1), "comment": m.group(2) or ""})
            ev["alls"].append(items); i += 1
        elif "COMMIT=" in line:
            if "commit" not in ev: pass
            m = re.search(r'COMMIT="([^"]*)"', line)
            ev["commits"].append(m.group(1) if m else ""); i += 1
        elif line.startswith("[tab "):
            i += 1
        else:
            st, j = parse_state(lines, i)
            if st is not None:
                ev["states"].append(st); i = j
            else:
                i += 1
    return ev

results = []
def check(test, cond, detail=""):
    results.append((test, bool(cond), detail))
    print(("[PASS] " if cond else "[FAIL] ") + test + ((" :: " + str(detail)) if detail and not cond else ""))

def labels(st): return [t["label"] for t in st["tabs"]]
def find_cand(items, text):
    for c in items:
        if c["text"] == text: return c
    return None
def texts(items): return {c["text"] for c in items}
def all_single(items): return all(len(c["text"]) == 1 for c in items)

# 1. key 1
e = parse("t_one")
s0 = e["states"][0]; a0 = e["alls"][0]
check("A1 按1候选栏为 ㄅ ㄉ ㄚ", labels(s0) == ["ㄅ", "ㄉ", "ㄚ"], labels(s0))
check("A2 按1候选全部为单字，不含 阿基米德", all_single(a0) and find_cand(a0, "阿基米德") is None)
check("A3 按1候选含 ㄅ/ㄉ/ㄚ 三组单字", find_cand(a0, "八") and find_cand(a0, "大") and find_cand(a0, "啊"))
check("A4 候选注音注释为带声调注音且无 ASCII 声调数字",
      all(c["comment"].startswith("〔") and c["comment"].endswith("〕") and not re.search(r"[1-5]", c["comment"]) for c in a0 if c["comment"]),
      [c for c in a0 if c["comment"] and not c["comment"].startswith("〔")][:3])
e = parse("t_one_b")
sb = e["states"][1] if len(e["states"]) > 1 else e["states"][0]
ab = e["alls"][0]
check("A5 按1点候选栏 ㄅ：只剩 ㄅ 声母开头单字（八把白半包北本...），无 ㄆ 开头",
      all(c["comment"].startswith("〔ㄅ") for c in ab if c["comment"]) and
      all(find_cand(ab, w) is not None for w in ["八", "把", "白", "半", "包", "北", "本"]) and
      find_cand(ab, "怕") is None and all_single(ab),
      [c for c in ab if c["comment"] and not c["comment"].startswith("〔ㄅ")][:3])
e = parse("t_one_a")
aa = e["alls"][0]
check("A6 按1点候选栏 ㄚ：只剩 ㄚ 音节单字（啊 阿 ...），无 ㄞ/ㄢ/ㄠ 等",
      all(c["comment"].startswith("〔ㄚ") and re.match(r"^〔ㄚ[ˉˊˇˋ˙]〕$", c["comment"]) for c in aa if c["comment"]) and
      all(find_cand(aa, w) is not None for w in ["啊", "阿", "嗄", "呵"]) and
      find_cand(aa, "爱") is None and find_cand(aa, "安") is None and all_single(aa),
      [c for c in aa if c["comment"] and not re.match(r"^〔ㄚ[ˉˊˇˋ˙]〕$", c["comment"])][:3])
e = parse("t_four_p")
s0 = e["states"][0]; s1 = e["states"][1]; a1 = e["alls"][1]
check("A7 按4候选栏为 ㄆ ㄊ ㄛ，点 ㄆ 后为 ㄆ 声母单字（怕篇拍跑派平...）",
      labels(s0) == ["ㄆ", "ㄊ", "ㄛ"] and
      all(c["comment"].startswith("〔ㄆ") for c in a1 if c["comment"]) and
      all(find_cand(a1, w) is not None for w in ["怕", "篇", "拍", "跑", "派", "平"]) and find_cand(a1, "八") is None,
      f"bar={labels(s0)} missing={[w for w in ['怕','篇','拍','跑','派','平'] if not find_cand(a1,w)]}")

# 2. key 1 click b then press 1 equals direct 11
e = parse("t_b_then_1")
s_after_tab = e["states"][0]; s_after_digit = e["states"][1]
a_tab = e["alls"][0]; a_after = e["alls"][1]
e2 = parse("t_eleven")
s11 = e2["states"][0]; a11 = e2["alls"][0]
check("B1 点 ㄅ 后候选仅 ㄅ 开头单字", all_single(a_tab) and all(c["comment"].startswith("〔ㄅ") for c in a_tab if c["comment"]))
check("B2 点 ㄅ 后再按1：与直接输入11重新组合一致",
      s_after_digit["input"] == s11["input"] and labels(s_after_digit) == labels(s11) and
      texts(a_after) == texts(a11),
      f"after={labels(s_after_digit)} direct={labels(s11)}")
check("B3 输入11候选栏含 ㄅㄚ、ㄉㄚ、ㄅ、ㄉ、ㄚ（长解析在前）",
      labels(s11) == ["ㄅㄚ", "ㄉㄚ", "ㄅ", "ㄉ", "ㄚ"], labels(s11))
check("B4 输入11候选含单字，且无 阿基米德 这类首音节长词", find_cand(a11, "阿基米德") is None and find_cand(a11, "八") and find_cand(a11, "把") and find_cand(a11, "大") and find_cand(a11, "打"))
check("B5 11 候选含 八/把/大/打，按权重/完整音节优先", all(find_cand(a11, w) is not None for w in ["八", "把", "大", "打"]))

# 3. tone on 11
e = parse("t_eleven_tone3")
s = e["states"][0]; a = e["alls"][0]
check("C1 11 三次声调候选栏含带调 ㄅㄚˇ、ㄉㄚˇ", all(t in labels(s) for t in ["ㄅㄚˇ", "ㄉㄚˇ"]), labels(s))
check("C2 11 三次声调预编辑显示候选注音（无数字/声调/内部符号）",
      s["preedit"] != "" and not re.search(r"[0-9!@#$ˉˊˇˋ˙]", s["preedit"]), s["preedit"])
check("C3 11 三次声调候选只剩三声字（含靶把打钯），不混入其他声调",
      {"靶", "把", "打", "钯"} <= {c["text"] for c in a} and
      all(c["comment"].startswith("〔ㄅㄚˇ〕") or c["comment"].startswith("〔ㄉㄚˇ〕") for c in a),
      [(c["text"], c["comment"]) for c in a])

# 4. F12 cycle
e = parse("t_tone_cycle")
pre = [s["preedit"] for s in e["states"]]
inp = [s["input"] for s in e["states"]]
check("D1 F12 五次循环后预编辑始终显示候选注音（无数字/声调/内部符号）",
      len(pre) == 5 and all(p and not re.search(r"[0-9!@#$ˉˊˇˋ˙]", p) for p in pre), pre)
check("D2 F12 循环内部标记 !@#$ 正确替换不追加", inp == ["1"+ZW+"1!"+ZW, "1"+ZW+"1@"+ZW, "1"+ZW+"1#"+ZW, "1"+ZW+"1$"+ZW, "1"+ZW+"1!"+ZW], inp)
check("D3 声调候选栏显示带调注音", [labels(s)[0] for s in e["states"]] == ["ㄅㄚˉ", "ㄅㄚˊ", "ㄅㄚˇ", "ㄅㄚˋ", "ㄅㄚˉ"],
      [labels(s)[:1] for s in e["states"]])

# 5. 0 key (formerly 7↓) + Return cleanup
e = parse("t_zero_group")
s0 = e["states"][0]; a0 = e["alls"][0]; a_ou = e["alls"][1]
check("E1 按 0 进入组合串：预编辑显示组尾注音 ㄖ（不显示数字/7↓/内部符号）",
      s0["input"] == "0"+ZW and s0["preedit"] == "ㄖ", s0)
check("E2 0 候选栏为 ㄈ ㄌ ㄖ ㄡ 四个符号", set(labels(s0)) == {"ㄈ", "ㄌ", "ㄖ", "ㄡ"} and len(labels(s0)) == 4, labels(s0))
check("E3 0 默认候选含 ㄈ/ㄌ/ㄖ/ㄡ 组单字（含 欧、日）", find_cand(a0, "欧") and find_cand(a0, "日") and all_single(a0))
check("E4 按 0 点 ㄡ 后只剩 ㄡ 音节单字（欧殴鸥偶...）",
      all(c["comment"].startswith("〔ㄡ") for c in a_ou if c["comment"]) and
      all(find_cand(a_ou, w) is not None for w in ["欧", "殴", "鸥", "偶"]) and find_cand(a_ou, "佛") is None,
      [c for c in a_ou if c["comment"] and not c["comment"].startswith("〔ㄡ")][:3])
e = parse("t_zero_f")
a_f = e["alls"][0]
check("E5 按 0 点 ㄈ 后只剩 ㄈ 声母单字",
      all(c["comment"].startswith("〔ㄈ") for c in a_f if c["comment"]) and find_cand(a_f, "佛") and find_cand(a_f, "乏") and find_cand(a_f, "欧") is None)
e = parse("t_fo")
check("E6 fo = 0+4 出 佛〔ㄈㄛˊ〕，预编辑显示 ㄈㄛ",
      e["states"][0]["preedit"] == "ㄈㄛ" and (find_cand(e["alls"][0], "佛") or {}).get("comment") == "〔ㄈㄛˊ〕",
      (e["states"][0], find_cand(e["alls"][0], "佛")))
e = parse("t_lou")
check("E7 lou = 0+0 出 楼〔ㄌㄡˊ〕、漏〔ㄌㄡˋ〕",
      (find_cand(e["alls"][0], "楼") or {}).get("comment") == "〔ㄌㄡˊ〕" and
      (find_cand(e["alls"][0], "漏") or {}).get("comment") == "〔ㄌㄡˋ〕")
e = parse("t_ru")
check("E8 ru = 0+5 出 入〔ㄖㄨˋ〕",
      (find_cand(e["alls"][0], "入") or {}).get("comment") == "〔ㄖㄨˋ〕")
e = parse("t_zero_return")
check("E9 按 0 后回车直接取第一个候选（人），不再上屏 0 或 0'", e["commits"] == ["人"], e["commits"])
e = parse("t_phrase_return")
check("E10 组合串回车直接取第一个候选（打麻将），不提交原始数字串", e["commits"] == ["打麻将"], e["commits"])
e = parse("t_single7")
check("E11 单按 7 左上角显示组尾注音 ㄝ（不显示数字 7）",
      e["states"][0]["preedit"] == "ㄝ", e["states"][0]["preedit"])
e = parse("t_single8")
check("E12 单按 8 左上角显示组尾注音 ㄩ（不显示数字 8）",
      e["states"][0]["preedit"] == "ㄩ", e["states"][0]["preedit"])

# 6. 7288 initial recommendations + candidate-bar drill-down (pick 你 then 好)
e = parse("t_7288")
s0 = e["states"][0]; a0 = e["alls"][0]
check("F1 7288 候选栏显示注音音节（含 ㄇㄧㄠ、ㄋㄧㄠ、ㄇㄞ、ㄇㄧ、ㄋㄞ、ㄋㄧ、ㄜ）",
      all(t in labels(s0) for t in ["ㄇㄧㄠ", "ㄋㄧㄠ", "ㄇㄞ", "ㄇㄧ", "ㄋㄞ", "ㄋㄧ", "ㄜ"]), labels(s0))
check("F1b 7288 初始为整串推荐候选（含 你好〔ㄋㄧˇ ㄏㄠˇ〕），左上角显示 ㄋㄧ ㄏㄠ",
      (find_cand(a0, "你好") or {}).get("comment") == "〔ㄋㄧˇ ㄏㄠˇ〕" and s0["preedit"] == "ㄋㄧ ㄏㄠ",
      (a0[:5], s0["preedit"]))
e = parse("t_7288_flow")
s_ni = e["states"][1]; a_ni = e["alls"][0]
a_after_ni = e["alls"][1]
s_after_ni = e["states"][2]
s_hao = e["states"][4] if len(e["states"]) > 4 else e["states"][-1]
a_hao = e["alls"][2]
check("F2 7288 点候选栏 ㄋㄧ 后只列 ㄋㄧ 音节单字（含 你），不混入 你好 等整词",
      len(a_ni) >= 10 and all(len(c["text"]) == 1 for c in a_ni) and
      all(c["comment"].startswith("〔ㄋㄧ") for c in a_ni) and find_cand(a_ni, "你") is not None and
      find_cand(a_ni, "你好") is None,
      a_ni[:5])
check("F3 7288 选 你 后提交该字并继续剩余音节，左上角显示剩余候选注音 ㄏㄠ，无数字",
      s_after_ni["preedit"] == "ㄏㄠ" and
      all(t in labels(s_after_ni) for t in ["ㄏㄠ", "ㄒㄩ"]) and
      "".join(e["commits"]).startswith("你"),
      (s_after_ni["preedit"], labels(s_after_ni), e["commits"]))
check("F4 7288 再点候选栏 ㄏㄠ 只列 ㄏㄠ 单字（含 好），依次选字后上屏 你好",
      all(len(c["text"]) == 1 for c in a_hao) and all(c["comment"].startswith("〔ㄏㄠ") for c in a_hao) and
      find_cand(a_hao, "好") is not None and "".join(e["commits"]) == "你好",
      (a_hao[:5], e["commits"]))
check("F5 7288 内部输入保持原始数字+零宽分隔符", s0["input"] == "7"+ZW+"2"+ZW+"8"+ZW+"8"+ZW, s0["input"])

# 7. tone filtering two syllables
e = parse("t_tone88")
s0 = e["states"][0]; s_pick = e["states"][3]
a0 = e["alls"][0]; a_ni3 = e["alls"][1]; a_after_ni = e["alls"][2]; a_hao = e["alls"][3]
check("G1 72+三次声调+88 候选栏含 ㄋㄧˇ、ㄇㄧˇ、ㄋㄞˇ、ㄇㄞˇ，左上角显示候选注音",
      all(t in labels(s0) for t in ["ㄋㄧˇ", "ㄇㄧˇ", "ㄋㄞˇ", "ㄇㄞˇ"]) and
      s0["preedit"] != "" and not re.search(r"[0-9!@#$'ˉˊˇˋ˙]", s0["preedit"]),
      (labels(s0), s0["preedit"]))
check("G2 初始整串候选含 你好，点候选栏 ㄋㄧˇ 后只列三声 ㄋㄧˇ 单字（含 你）",
      (find_cand(a0, "你好") or {}).get("comment") == "〔ㄋㄧˇ ㄏㄠˇ〕" and
      len(a_ni3) >= 2 and all(len(c["text"]) == 1 and c["comment"].startswith("〔ㄋㄧˇ") for c in a_ni3) and
      find_cand(a_ni3, "你") is not None,
      (a0[:3], a_ni3[:5]))
check("G3 选 你 后提交该字并继续对剩余音节显示候选（左上角 ㄏㄠ，无数字）",
      s_pick["preedit"] == "ㄏㄠ" and
      all(t in labels(s_pick) for t in ["ㄏㄠ", "ㄒㄩ"]) and
      find_cand(a_after_ni, "好") is not None and
      all(len(c["text"]) == 1 for c in a_hao) and find_cand(a_hao, "好") is not None,
      (s_pick["preedit"], labels(s_pick), a_after_ni[:3], a_hao[:3]))
e = parse("t_tone88_t1")
s0 = e["states"][0]; s1 = e["states"][1]
check("G4 72 三声 + 88 一声：左上角显示候选注音，整串兜底候选均带 ㄒㄩˉ/ㄏㄠˉ 一声",
      s0["preedit"] != "" and not re.search(r"[0-9!@#$ˉˊˇˋ˙]", s0["preedit"]) and
      len(e["alls"][0]) >= 10 and
      all("ㄏㄠˇ" not in c["comment"] and "ㄏㄠˊ" not in c["comment"] for c in e["alls"][0]),
      (s0["preedit"], e["alls"][0][:3]))
check("G5 候选项栏 ㄋㄧˇ 只列三声单字（含 你）",
      all(len(c["text"]) == 1 and c["comment"].startswith("〔ㄋㄧˇ") for c in e["alls"][1]) and
      find_cand(e["alls"][1], "你") is not None,
      (e["alls"][1][:5], s1["preedit"]))

# 8. neutral vs first tone
e = parse("t_neutral")
a = e["alls"][0]
check("H1 71 选 ㄇㄚ 包含轻声 吗〔ㄇㄚ˙〕与其他声调 妈/马/骂",
      (find_cand(a, "吗") or {}).get("comment") == "〔ㄇㄚ˙〕" and find_cand(a, "妈") and find_cand(a, "马") and find_cand(a, "骂"))
e = parse("t_ma_t1")
s = e["states"][0]; a = e["alls"][0]
check("H2 71+第一声排除轻声 吗/嘛，候选均为一声（含 妈嬷蚂）",
      {"妈", "嬷", "蚂"} <= {c["text"] for c in a} and find_cand(a, "吗") is None and find_cand(a, "嘛") is None and
      all(c["comment"] == "〔ㄇㄚˉ〕" for c in a),
      [(c["text"], c["comment"]) for c in a])
check("H3 71 第一声预编辑显示候选注音 ㄇㄚ（无数字/声调）", s["preedit"] == "ㄇㄚ", s["preedit"])

# 9. multi-syllable phrases / simplified
e = parse("t_print")
a = e["alls"][0]
check("I1 打印完整编码候选 打印〔ㄉㄚˇ ㄧㄣˋ〕并上屏 打印",
      (find_cand(a, "打印") or {}).get("comment") == "〔ㄉㄚˇ ㄧㄣˋ〕" and e["commits"] == ["打印"])
e = parse("t_cheng")
check("I2 打成一片完整编码候选注释 ㄉㄚˇ ㄔㄥˊ ㄧˊ ㄆㄧㄢˋ",
      (find_cand(e["alls"][0], "打成一片") or {}).get("comment") == "〔ㄉㄚˇ ㄔㄥˊ ㄧˊ ㄆㄧㄢˋ〕",
      find_cand(e["alls"][0], "打成一片"))
e = parse("t_simplified")
check("I3 打擊樂器完整编码简体为 打击乐器，注释 ㄉㄚˇ ㄐㄧˉ ㄩㄝˋ ㄑㄧˋ",
      (find_cand(e["alls"][0], "打击乐器") or {}).get("comment") == "〔ㄉㄚˇ ㄐㄧˉ ㄩㄝˋ ㄑㄧˋ〕" and
      find_cand(e["alls"][0], "打擊樂器") is None,
      find_cand(e["alls"][0], "打击乐器"))

# 10. backspace
e = parse("t_backspace")
check("J1 退格删除最后一个数字+分隔符，输入 1 候选栏仍 ㄅㄉㄚ",
      e["states"][0]["input"] == "1"+ZW and labels(e["states"][0]) == ["ㄅ", "ㄉ", "ㄚ"], e["states"][0])
check("J2 再退格清空", e["states"][1]["input"] == "")

# 11. expanded dictionary / 72881
e = parse("t_72881")
all0 = e["alls"][0]
check("K1 72881 预编辑显示首候选注音 ㄋㄧ ㄏㄠ ㄚ（无数字/声调）",
      e["states"][0]["preedit"] == "ㄋㄧ ㄏㄠ ㄚ" and
      not re.search(r"[0-9!@#$'ˉˊˇˋ˙]", e["states"][0]["preedit"]),
      e["states"][0]["preedit"])
check("K2 72881 首候选为 你好啊〔ㄋㄧˇ ㄏㄠˇ ㄚ˙〕，不再只停在 你好",
      all0 and all0[0]["text"] == "你好啊" and all0[0]["comment"] == "〔ㄋㄧˇ ㄏㄠˇ ㄚ˙〕",
      all0[:3])
check("K3 72881 选择首候选直接上屏 你好啊", e["commits"] == ["你好啊"], e["commits"])
e = parse("t_common_zhongwen")
all0 = e["alls"][0]
check("K4 扩充词库：35956 候选含 中文〔ㄓㄨㄥˉ ㄨㄣˊ〕",
      (find_cand(all0, "中文") or {}).get("comment") == "〔ㄓㄨㄥˉ ㄨㄣˊ〕",
      find_cand(all0, "中文"))
e = parse("t_common_shurufa")
all0 = e["alls"][0]
check("K5 扩充词库：950501 候选含 输入法〔ㄕㄨˉ ㄖㄨˋ ㄈㄚˇ〕",
      (find_cand(all0, "输入法") or {}).get("comment") == "〔ㄕㄨˉ ㄖㄨˋ ㄈㄚˇ〕",
      find_cand(all0, "输入法"))

# 12. fallback for inputs without an exact word + preedit cleanup
e = parse("t_72888_fallback")
all0 = e["alls"][0]
check("L1 72888 预编辑显示首候选注音（无数字/声调/内部符号）",
      e["states"][0]["preedit"] != "" and
      not re.search(r"[0-9!@#$'ˉˊˇˋ˙]", e["states"][0]["preedit"]),
      e["states"][0]["preedit"])
check("L2 72888 给出覆盖完整输入的多个兜底候选，且均有带调注音",
      len(all0) >= 10 and all0[0]["text"] != "" and
      all(c["comment"].startswith("〔") and c["comment"].endswith("〕") for c in all0),
      all0[:3])
check("L3 72888 选择首候选整条上屏，不留残余输入",
      e["commits"] == [all0[0]["text"]] and e["commits"][0] != "", e["commits"])
e = parse("t_72882_shortcut")
all0 = e["alls"][0]
check("L4 72882 命中高频简写词 你需要〔ㄋㄧˇ ㄒㄩˉ ㄧㄠˋ〕，preedit 无原始数字并整条上屏",
      all0 and all0[0]["text"] == "你需要" and all0[0]["comment"] == "〔ㄋㄧˇ ㄒㄩˉ ㄧㄠˋ〕" and
      e["states"][0]["preedit"] != "" and
      not re.search(r"[0-9!@#$'ˉˊˇˋ˙]", e["states"][0]["preedit"]) and
      e["commits"] == ["你需要"],
      (e["states"][0]["preedit"], all0[:2], e["commits"]))

# 13. merged dictionary coverage
for sec, word, ann, code_desc in [
    ("t_common_dianzan", "点赞", "〔ㄉㄧㄢˇ ㄗㄢˋ〕", "12333"),
    ("t_common_jiugongge", "九宫格", "〔ㄐㄧㄡˇ ㄍㄨㄥˉ ㄍㄜˊ〕", "22025927"),
    ("t_common_zhongzhoue", "中州鹅", "〔ㄓㄨㄥˉ ㄓㄡˉ ㄜˊ〕", "359307"),
    ("t_common_yinhang", "银行", "〔ㄧㄣˊ ㄏㄤˊ〕", "2689"),
    ("t_common_shenme", "什么", "〔ㄕㄣˊ ㄇㄜ˙〕", "9677"),
]:
    e = parse(sec)
    all0 = e["alls"][0] if e["alls"] else []
    got = find_cand(all0, word)
    check(f"L5 扩充词库：{code_desc} 候选含 {word}{ann}（含声调、去调匹配）",
          (got or {}).get("comment") == ann, got)

e = parse("t_tone1_jia")
all0 = e["alls"][0]
check("L6 补字：1+一声 候选含 阿/吖/锕 且均为 ㄚˉ",
      {"阿", "吖", "锕"} <= texts(all0) and all(c["comment"] == "〔ㄚˉ〕" for c in all0),
      all0[:8])
e = parse("t_72881_tone1")
all0 = e["alls"][0]
got = find_cand(all0, "你好阿")
check("L7 72881+一声 命中 你好阿〔ㄋㄧˇ ㄏㄠˇ ㄚˉ〕，全部候选均不含轻声标记 ˙",
      got is not None and got["comment"] == "〔ㄋㄧˇ ㄏㄠˇ ㄚˉ〕" and
      all("˙" not in c["comment"] for c in all0),
      [c for c in all0 if "˙" in c["comment"]][:4] or all0[:4])

# 14. whole-phrase candidate and candidate-bar syllable drill-down
e = parse("t_biezheyang")
all0 = e["alls"][0]
check("M1 1273729 首候选为 别这样〔ㄅㄧㄝˊ ㄓㄜˋ ㄧㄤˋ〕，选择整条上屏",
      all0 and all0[0]["text"] == "别这样" and all0[0]["comment"] == "〔ㄅㄧㄝˊ ㄓㄜˋ ㄧㄤˋ〕" and
      e["commits"] == ["别这样"],
      (all0[:3], e["commits"]))

# 15. 打麻将: full recommendation + candidate-bar syllable drill-down (大 -> 拿 -> 将)
e = parse("t_damajiang_direct")
all0 = e["alls"][0]
check("N1 1171229 初始按权重推荐整串 打麻将，左上角显示 ㄉㄚ ㄇㄚ ㄐㄧㄤ，直接选它上屏",
      all0 and all0[0]["text"] == "打麻将" and all0[0]["comment"] == "〔ㄉㄚˇ ㄇㄚˊ ㄐㄧㄤˉ〕" and
      e["states"][0]["preedit"] == "ㄉㄚ ㄇㄚ ㄐㄧㄤ" and e["commits"] == ["打麻将"],
      (all0[:3], e["states"][0]["preedit"], e["commits"]))
e = parse("t_damajiang_flow")
a_da = e["alls"][1]
a_after_da = e["alls"][2]
a_na = e["alls"][3]
a_after_na = e["alls"][4]
check("N2 点候选栏 ㄉㄚ 只列 ㄉㄚ 单字（大 打 答 达 搭...），不再停留在 打麻将",
      all(len(c["text"]) == 1 for c in a_da) and all(c["comment"].startswith("〔ㄉㄚ") for c in a_da) and
      all(find_cand(a_da, w) is not None for w in ["大", "打", "答", "达", "搭"]) and
      find_cand(a_da, "打麻将") is None,
      a_da[:8])
check("N3 选 大 后提交该字，左上角显示剩余候选注音 ㄇㄚ ㄐㄧㄤ，剩余整串推荐 麻将",
      e["states"][3]["preedit"] == "ㄇㄚ ㄐㄧㄤ" and
      "".join(e["commits"]).startswith("大") and
      (find_cand(a_after_da, "麻将") or {}).get("comment") == "〔ㄇㄚˊ ㄐㄧㄤˉ〕",
      (e["states"][3]["preedit"], a_after_da[:3]))
check("N4 点候选栏 ㄋㄚ 只列 ㄋㄚ 单字（那 哪 拿 娜 纳...），用户可自选 ma/na",
      all(len(c["text"]) == 1 and c["comment"].startswith("〔ㄋㄚ") for c in a_na) and
      all(find_cand(a_na, w) is not None for w in ["那", "哪", "拿", "娜", "纳"]),
      a_na[:8])
check("N5 选 拿 后左上角显示剩余候选注音 ㄐㄧㄥ，剩余 jiang 候选含 将；选 将 后依次上屏 大拿将",
      e["states"][6]["preedit"] == "ㄐㄧㄥ" and
      find_cand(a_after_na, "将") is not None and
      "".join(e["commits"]) == "大拿将",
      (e["states"][6]["preedit"], find_cand(a_after_na, "将"), e["commits"]))

# 16. high-weight shortcut + sequential learning (learned_phrases.tsv) + generic Traditional mode
e = parse("t_shortcut_75564")
all0 = e["alls"][0]
check("P1 高频简写词 75564 → 没问题〔ㄇㄟˊ ㄨㄣˋ ㄊㄧˊ〕，preedit 显示注音且整条上屏",
      all0 and all0[0]["text"] == "没问题" and all0[0]["comment"] == "〔ㄇㄟˊ ㄨㄣˋ ㄊㄧˊ〕" and
      e["states"][0]["preedit"] != "" and
      not re.search(r"[0-9!@#$'ˉˊˇˋ˙]", e["states"][0]["preedit"]) and
      e["commits"] == ["没问题"],
      (e["states"][0]["preedit"], all0[:2], e["commits"]))

e = parse("t_learn_063")
a1 = e["alls"][-3]; a2 = e["alls"][-2]; a3 = e["alls"][-1]
def pos_of(items, text):
    return next((i for i, c in enumerate(items) if c["text"] == text), -1)
check("Q1 063 逐音节选 人/在 后写入 learned_phrases.tsv，重输时 人在 位于第 3 位且带带调注音",
      "".join(e["commits"][:2]) == "人在" and pos_of(a1, "人在") == 2 and
      (find_cand(a1, "人在") or {}).get("comment") == "〔ㄖㄣˊ ㄗㄞˋ〕" and
      pos_of(a2, "人在") == 1, (e["commits"][:2], pos_of(a1, "人在"), pos_of(a2, "人在")))
check("Q2 第 2 次选 人在 后升至第 2 位，第 3 次选后升至第 1 位且 preedit 显示学习短语读音",
      pos_of(a2, "人在") == 1 and pos_of(a3, "人在") == 0 and
      e["states"][-1]["preedit"] == "ㄖㄣ ㄗ" and
      not re.search(r"[0-9!@#$'ˉˊˇˋ˙]", e["states"][-1]["preedit"]),
      (pos_of(a2, "人在"), pos_of(a3, "人在"), e["states"][-1]["preedit"]))
learned_rows = [ln.split("\t") for ln in learned_after.splitlines() if ln and not ln.startswith("#")]
learned_map = {(r[0], r[1]): r for r in learned_rows if len(r) >= 5}
row063 = learned_map.get(("063", "人在"))
check("Q3 learned_phrases.tsv 记录 063 人在 累计 3 次",
      row063 is not None and row063[4] == "3", row063)

e = parse("t_hant_toggle")
t0, t1, t2 = e["alls"][0], e["alls"][1], e["alls"][2]
s0, s1, s2 = e["states"][0], e["states"][1], e["states"][2]
check("R1 2689 简繁开关即时切换：简体 银行/印花税 → 繁體 銀行/印花稅/飲用 → 再切回简体 银行，候选数与 preedit 保持一致",
      t0 and t0[0]["text"] == "银行" and t1 and t1[0]["text"] == "銀行" and t2 and t2[0]["text"] == "银行" and
      find_cand(t1, "印花稅") is not None and find_cand(t1, "飲用水") is not None and
      len(t0) == len(t1) == len(t2) and
      len(s0["cands"]) == len(s1["cands"]) == len(s2["cands"]) and
      labels(s0) == labels(s1) == labels(s2) and
      s0["preedit"] == s1["preedit"] == s2["preedit"] == "ㄧㄣ ㄏㄤ",
      (t0[:2], t1[:2], t2[:2], s0["preedit"], s1["preedit"], s2["preedit"]))

e = parse("t_hant_direct")
all0 = e["alls"][0]
check("R2 繁體模式整词输出 1273729 → 別這樣〔ㄅㄧㄝˊ ㄓㄜˋ ㄧㄤˋ〕并上屏",
      all0 and all0[0]["text"] == "別這樣" and all0[0]["comment"] == "〔ㄅㄧㄝˊ ㄓㄜˋ ㄧㄤˋ〕" and
      e["commits"] == ["別這樣"], (all0[:2], e["commits"]))

e = parse("t_hant_dmg")
all0 = e["alls"][0]
dmg_rows = [ln.split("\t") for ln in learned_after_dmg.splitlines() if ln and not ln.startswith("#")]
dmg_map = {(r[0], r[1]): r for r in dmg_rows if len(r) >= 5}
check("R3 繁體模式逐音节选字：1171229 首候选 打麻將，依次选 大/拿/將 后上屏繁体，但学习记录仍写简体规范短语 大拿将",
      all0 and all0[0]["text"] == "打麻將" and "".join(e["commits"]) == "大拿將" and
      dmg_map.get(("1171229", "大拿将")) is not None and
      dmg_map.get(("1171229", "大拿将"))[4] == "1" and
      ("1171229", "大拿將") not in dmg_map and len(dmg_rows) == 1,
      (all0[:1], e["commits"], dmg_rows))

# 17. candidate pronunciation comments hidden by default
e = parse("t_comments_hidden")
a_hidden = e["alls"][0]
check("O1 默认候选列表不显示读音注释（候选只含汉字，选项关闭后可验证内部注释）",
      len(a_hidden) >= 5 and all(c["comment"] == "" for c in a_hidden) and
      all(find_cand(a_hidden, w) is not None for w in ["大", "打", "答", "达", "搭"]),
      a_hidden[:8])

passed = sum(1 for _, ok, _ in results if ok)
failed = len(results) - passed
print(f"\nTOTAL: {len(results)} checks, {passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
