#!/usr/bin/env python3
# v1.0.0 baseline build script for zhuyin_t9 (historical baseline).
# NOTE: v1.0.1-v1.0.5 additions (high-weight shorthand codes, complete
# single-symbol prefixes, extra high-frequency words, rare characters, rare
# syllable algebra rules, Simplified/Traditional support, sequential learning)
# were applied incrementally to the generated dictionary/annotations and Lua
# files. Running this script rebuilds the v1.0.0 baseline; the checked-in
# package/ data is the authoritative v1.0.5 dictionary/annotations.
# Merges:
#  - original backup dictionary (tones + Zhuyin annotations)
#  - rime-ice 8105 character table (GPL-3.0)
#  - pinyin_simp multi-char phrases (Apache-2.0)
#  - rime-ice base high-frequency phrases, weight >= ICE_MIN_WEIGHT (GPL-3.0)
#  - curated modern / app-specific supplement words
#
# Build requirements (Linux/WSL):
#  - pypinyin (pip install pypinyin)
#  - opencc with t2s.json
#  - rime-ice and rime-pinyin-simp clones under DICT_DIR:
#      DICT_DIR/rime-ice/cn_dicts/{8105,base}.dict.yaml
#      DICT_DIR/rime-pinyin-simp/pinyin_simp.dict.yaml
#  - tools/sources/original_backup_zhuyin_t9.dict.yaml (original user dictionary
#    kept as the build baseline source; can be overridden with BACKUP_DICT)
#  - current package schema/lua files (used as templates)
# Output goes to OUT_DIR (default /opt/rimebuild/final3), then copy the generated
# dict/annotations/schema/lua into package/external/data/import-1797220923647/.
import os, re, sys, math, subprocess, collections, time
from pypinyin import pinyin, Style

REPO_ROOT = os.environ.get("REPO_ROOT", "/mnt/d/System/Zhuomian/Zhongzhou-Goose_注音T9_音节筛选_完整恢复包")
PROFILE_SRC = os.path.join(REPO_ROOT, "package/external/data/import-1797220923647")
BACKUP_DICT = os.environ.get("BACKUP_DICT", os.path.join(REPO_ROOT, "tools/sources/original_backup_zhuyin_t9.dict.yaml"))
DICT_DIR = os.environ.get("DICT_DIR", "/opt/rimebuild/dicts")
OUT = os.environ.get("OUT_DIR", "/opt/rimebuild/final3")
os.makedirs(os.path.join(OUT, "lua", "zhuyin_t9"), exist_ok=True)

T0 = time.time()
def log(*a):
    print(f"[{time.time()-T0:6.1f}s]", *a, flush=True)

# ---------- original domain mapping ----------
lines = open(BACKUP_DICT, encoding="utf-8").read().splitlines()
sep = lines.index("...")
backup_entries = [ln.split("\t") for ln in lines[sep+1:] if ln.strip()]
syl_ann = {}
for e in backup_entries:
    syls = e[1].split(); ann = e[3].strip()
    if not (ann.startswith("〔") and ann.endswith("〕")): continue
    zs = ann[1:-1].split(" ")
    if len(zs) != len(syls): continue
    for s, z in zip(syls, zs):
        if s in syl_ann and syl_ann[s] != z: raise ValueError(("ann conflict", s))
        syl_ann[s] = z
SYM = {
    'ㄅ':'1','ㄆ':'4','ㄇ':'7','ㄈ':'0','ㄉ':'1','ㄊ':'4','ㄋ':'7','ㄌ':'0',
    'ㄍ':'2','ㄎ':'5','ㄏ':'8','ㄐ':'2','ㄑ':'5','ㄒ':'8','ㄓ':'3','ㄔ':'6',
    'ㄕ':'9','ㄖ':'0','ㄗ':'3','ㄘ':'6','ㄙ':'9','ㄚ':'1','ㄛ':'4','ㄜ':'7',
    'ㄝ':'7','ㄞ':'2','ㄟ':'5','ㄠ':'8','ㄡ':'0','ㄢ':'3','ㄣ':'6','ㄤ':'9',
    'ㄥ':'9','ㄦ':'3','ㄧ':'2','ㄨ':'5','ㄩ':'8',
}
TONE_MARKS = {"ˉ":"!", "ˊ":"@", "ˇ":"#", "ˋ":"$"}
pinyin_info = {}
toneless_to_annbase = {}
for s, z in syl_ann.items():
    m = re.match(r'^([a-z]+)([1-5])$', s)
    if not m: raise ValueError(s)
    py_base, tone = m.group(1), m.group(2)
    tone_mark = z[-1] if z[-1] in "ˉˊˇˋ˙" else ""
    zbase = z[:-1] if tone_mark else z
    info = {"base": zbase, "tone_mark": tone_mark, "ann": z, "plain": zbase, "toned": (zbase + tone_mark if tone in "1234" else None)}
    pinyin_info[s] = info
    toneless_to_annbase.setdefault(py_base, zbase)
log("old syllables", len(pinyin_info), "toneless bases", len(toneless_to_annbase))

def norm_py_token(tok):
    # pypinyin TONE3 neutral has no digit; append 5
    tok = tok.strip().lower()
    if tok.endswith("ü"): tok = tok[:-1] + "v"
    if re.search(r'[1-5]$', tok):
        return tok
    return tok + "5"

def strip_tone_digit(tok):
    return re.sub(r'[1-5]$', '', tok)

def norm_toneless(s):
    s = s.strip().lower().replace("ü", "v")
    if s in ("lue", "nue"): s = s.replace("ue", "ve")
    return s

char_hetero_cache = {}
def char_heteros(ch):
    if ch not in char_hetero_cache:
        try:
            vals = pinyin(ch, style=Style.TONE3, heteronym=True, errors='ignore')
            lst = [norm_py_token(x) for x in (vals[0] if vals else [])]
        except Exception:
            lst = []
        char_hetero_cache[ch] = lst
    return char_hetero_cache[ch]

def lookup_zhuyin(toned_py):
    info = pinyin_info.get(toned_py)
    if info:
        return info
    return None

def resolve_syllable(ch, src_toneless, allow_default=False):
    """Return list of matching toned pypinyin tokens for source toneless syllable."""
    src_norm = norm_toneless(src_toneless)
    matches = []
    for h in char_heteros(ch):
        if strip_tone_digit(h) == src_norm or norm_toneless(strip_tone_digit(h)) == src_norm:
            if h not in matches: matches.append(h)
    if matches:
        return matches
    if allow_default:
        h = char_heteros(ch)
        if h:
            return [h[0]]
    return []

# ---------- simplified conversion ----------
def to_simplified(texts):
    inp = "\n".join(texts) + ("\n" if texts else "")
    p = subprocess.run(["opencc", "-c", "t2s.json"], input=inp, text=True, capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr)
    out = p.stdout.splitlines()
    if len(out) != len(texts):
        raise RuntimeError(f"opencc length mismatch {len(out)} != {len(texts)}")
    return out

# ---------- weights ----------
def scale_weight(w):
    try:
        w = float(w)
    except Exception:
        w = 1.0
    if w <= 0: return 1
    return max(1, min(10000, int(round(math.log10(w + 1.0) * 1000.0))))

# ---------- source entries ----------
# sources[key] = {text, tokens(list ann w/ tone), weight, source}
merged = collections.OrderedDict()  # (text, tuple(tokens)) -> record
ann_prefer = {}  # key -> ann string

def add_entry(text, tokens, weight, source, ann=None):
    key = (text, tuple(tokens))
    if not ann:
        ann = "〔" + " ".join(tokens) + "〕"
    if key in merged:
        rec = merged[key]
        # prefer existing annotation text if supplied; keep max weight; record sources
        if weight > rec["weight"]:
            rec["weight"] = int(round(weight))
        if "backup" in rec["sources"] and ann == "〔" + " ".join(tokens) + "〕":
            pass
        elif ann != "〔" + " ".join(tokens) + "〕":
            rec["ann"] = ann
        if source not in rec["sources"]:
            rec["sources"].append(source)
        return
    merged[key] = {"text": text, "tokens": tokens, "weight": int(round(weight)), "ann": ann, "sources": [source]}

# 1. backup entries (converted to simplified text for dedupe)
old_texts = sorted({e[0] for e in backup_entries})
old_simp_list = to_simplified(old_texts)
old_simp = dict(zip(old_texts, old_simp_list))
n_old = 0
for e in backup_entries:
    text_orig, syls, weight, ann = e[0], e[1].split(), e[2], e[3].strip()
    if not (ann.startswith("〔") and ann.endswith("〕")): continue
    zs = ann[1:-1].split(" ")
    if len(zs) != len(syls): continue
    # zs are actual annotation tokens; convert to code tokens: neutral token base no dot? Actually plain base used from pinyin_info
    tokens = []
    for s in syls:
        info = pinyin_info.get(s)
        if info is None:
            raise ValueError("unknown backup syllable " + s)
        tokens.append(info["ann"])
    text_s = old_simp[text_orig]
    if len(text_s) != len(tokens):
        # Drop malformed legacy rows whose syllable count does not match the text.
        continue
    try: w = float(weight)
    except: w = 1
    add_entry(text_s, tokens, w, "backup", ann=ann)
    n_old += 1
log("backup entries added", n_old, "unique merged", len(merged))

# 2. rime-ice 8105 single characters
def read_rows(path):
    started = False; rows = []
    for ln in open(path, encoding="utf-8"):
        ln = ln.rstrip("\n")
        if ln == "...": started = True; continue
        if not started or not ln or ln.startswith("#"): continue
        parts = ln.split("\t")
        if len(parts) >= 2: rows.append(parts)
    return rows

r8105 = read_rows(DICT_DIR + "/rime-ice/cn_dicts/8105.dict.yaml")
chars8105 = sorted({r[0] for r in r8105})
chars8105_s = to_simplified(chars8105)
ch8105_simp = dict(zip(chars8105, chars8105_s))
n_newchar = 0; skip_char = collections.Counter()
for r in r8105:
    ch, py = r[0], r[1].strip()
    w = scale_weight(r[2] if len(r) > 2 else 1)
    ch_s = ch8105_simp.get(ch, ch)
    if len(ch) != 1 or len(ch_s) != 1: continue
    # single char: resolve matching tones for source syllable
    matched = resolve_syllable(ch, py, allow_default=False)
    if not matched:
        # try pypinyin default if toneless matches
        vals = char_heteros(ch)
        if vals and norm_toneless(strip_tone_digit(vals[0])) == norm_toneless(py):
            matched = [vals[0]]
    if not matched:
        skip_char[(ch, py)] += 1; continue
    for toned in matched[:1]:
        info = lookup_zhuyin(toned)
        if not info:
            skip_char[("nomap", toned)] += 1; continue
        add_entry(ch_s, [info["ann"]], w, "8105")
        n_newchar += 1
log("8105 rows", len(r8105), "added", n_newchar, "skipped", len(skip_char), list(skip_char.items())[:8], "merged", len(merged))

# 3. pinyin_simp multi-char phrases
def split_words(rows, txt_index=0, py_index=1, wt_index=2):
    out = []
    for r in rows:
        if len(r) <= max(txt_index, py_index): continue
        text = r[txt_index].strip()
        pys = r[py_index].split()
        wt = r[wt_index] if len(r) > wt_index else "1"
        out.append((text, pys, wt))
    return out

ps_rows = read_rows(DICT_DIR + "/rime-pinyin-simp/pinyin_simp.dict.yaml")
ps_multi = [r for r in ps_rows if len(r[0]) > 1]
ps_multi = [r for r in ps_multi if len(r[0]) == len(r[1].split())]
ps_texts = sorted({r[0] for r in ps_multi})
ps_simp_list = to_simplified(ps_texts)
ps_simp = dict(zip(ps_texts, ps_simp_list))

def add_phrase_rows(rows, source, weight_scale_mode="raw"):
    added = 0; skipped = collections.Counter()
    for r in rows:
        text_orig, py_tokens, wt_s = r[0], r[1].split(), r[2] if len(r) > 2 else "1"
        if len(py_tokens) != len(text_orig):
            skipped["len"] += 1; continue
        text_s = ps_simp.get(text_orig, text_orig) if source == "pinyin_simp" else None
        if text_s is None:
            continue
        if len(text_s) != len(py_tokens):
            skipped["simp_len"] += 1; continue
        # tones: try pypinyin phrase first
        try:
            pyval = pinyin(text_s, style=Style.TONE3, heteronym=False, errors='ignore')
            toks = [norm_py_token(x[0]) for x in pyval] if pyval and all(len(x) == 1 for x in pyval) else []
        except Exception:
            toks = []
        src_norm = [norm_toneless(x) for x in py_tokens]
        ok = len(toks) == len(text_s) and [norm_toneless(strip_tone_digit(x)) for x in toks] == src_norm
        if not ok:
            # align each char to source syllable via heteronyms
            alt = []
            good = True
            for ch, src in zip(text_s, src_norm):
                matches = resolve_syllable(ch, src, allow_default=False)
                if not matches:
                    good = False; break
                alt.append(matches[0])
            if not good:
                skipped["tone"] += 1; continue
            toks = alt
        tokens = []
        good = True
        for t in toks:
            info = lookup_zhuyin(t)
            if not info:
                skipped["map:" + t] += 1; good = False; break
            tokens.append(info["ann"])
        if not good: continue
        w = scale_weight(wt_s)
        add_entry(text_s, tokens, w, source)
        added += 1
    return added, skipped

# pinyin_simp entries with original text conversion
n_ps = 0; skip_ps = collections.Counter()
for r in ps_rows:
    if len(r[0]) <= 1: continue
    py_tokens = r[1].split()
    if len(py_tokens) != len(r[0]): skip_ps["len"] += 1; continue
    text_s = ps_simp[r[0]]
    if len(text_s) != len(py_tokens): skip_ps["simp_len"] += 1; continue
    try:
        pyval = pinyin(text_s, style=Style.TONE3, heteronym=False, errors='ignore')
        toks = [norm_py_token(x[0]) for x in pyval] if pyval and all(len(x) == 1 for x in pyval) else []
    except Exception:
        toks = []
    src_norm = [norm_toneless(x) for x in py_tokens]
    ok = len(toks) == len(text_s) and [norm_toneless(strip_tone_digit(x)) for x in toks] == src_norm
    if not ok:
        alt = []; good = True
        for ch, src in zip(text_s, src_norm):
            matches = resolve_syllable(ch, src, allow_default=False)
            if not matches:
                good = False; break
            alt.append(matches[0])
        if not good:
            skip_ps["tone"] += 1; continue
        toks = alt
    tokens = []; good = True
    for t in toks:
        info = lookup_zhuyin(t)
        if not info:
            skip_ps["map:" + t] += 1; good = False; break
        tokens.append(info["ann"])
    if not good: continue
    add_entry(text_s, tokens, scale_weight(r[2] if len(r) > 2 else 1), "pinyin_simp")
    n_ps += 1
log("pinyin_simp multi added", n_ps, "skipped", sum(skip_ps.values()), list(skip_ps.most_common(8)), "merged", len(merged))

# 4. rime-ice base high-frequency phrases (weight >= 20000)
ICE_MIN_WEIGHT = float(os.environ.get("ICE_MIN_WEIGHT", "20000"))
ice_rows = read_rows(DICT_DIR + "/rime-ice/cn_dicts/base.dict.yaml")
ice_sel = []
for r in ice_rows:
    if len(r) < 3 or len(r[0]) <= 1: continue
    try: wt = float(r[2])
    except: continue
    if wt < ICE_MIN_WEIGHT: continue
    if len(r[0]) != len(r[1].split()): continue
    ice_sel.append(r)
log("rime-ice base selected rows", len(ice_sel))
ice_texts = sorted({r[0] for r in ice_sel})
ice_simp_list = to_simplified(ice_texts)
ice_simp = dict(zip(ice_texts, ice_simp_list))
n_ice = 0; skip_ice = collections.Counter()
for r in ice_sel:
    text_orig = r[0]; text_s = ice_simp[text_orig]
    py_tokens = r[1].split()
    if len(text_s) != len(py_tokens): skip_ice["len"] += 1; continue
    try:
        pyval = pinyin(text_s, style=Style.TONE3, heteronym=False, errors='ignore')
        toks = [norm_py_token(x[0]) for x in pyval] if pyval and all(len(x) == 1 for x in pyval) else []
    except Exception:
        toks = []
    src_norm = [norm_toneless(x) for x in py_tokens]
    ok = len(toks) == len(text_s) and [norm_toneless(strip_tone_digit(x)) for x in toks] == src_norm
    if not ok:
        alt = []; good = True
        for ch, src in zip(text_s, src_norm):
            matches = resolve_syllable(ch, src, allow_default=False)
            if not matches:
                good = False; break
            alt.append(matches[0])
        if not good:
            skip_ice["tone"] += 1; continue
        toks = alt
    tokens = []; good = True
    for t in toks:
        info = lookup_zhuyin(t)
        if not info:
            skip_ice["map:" + t] += 1; good = False; break
        tokens.append(info["ann"])
    if not good: continue
    add_entry(text_s, tokens, scale_weight(r[2]), "rime_ice")
    n_ice += 1
log("rime-ice base added", n_ice, "skipped", sum(skip_ice.values()), list(skip_ice.most_common(8)), "merged", len(merged))

# 5. curated modern / app-specific supplement (covers words below the rime-ice
#    weight threshold such as 点赞 / 九宫格 and project-specific words).
SUPPLEMENT = [
    "点赞", "九宫格", "中州鹅", "候选栏", "预编辑", "注音符号", "音节筛选", "声调键",
    "多音字", "键位", "全拼", "简拼", "词库", "字库", "词频", "首字母", "九键", "全键盘",
    "上屏", "退格", "回车", "候选词", "候选项", "注音输入法", "拼音输入法", "中文输入法",
    "手机输入法", "输入框", "剪贴板", "截图", "屏幕", "后台", "前台", "缓存", "重启",
    "开机", "关机", "静音", "音量", "亮度", "电量", "充电", "流量", "无线网", "蓝牙",
    "热点", "耳机", "相机", "相册", "图库", "文件夹", "桌面", "壁纸", "主题", "字体",
    "字号", "深色模式", "夜间模式", "护眼模式", "隐私", "权限", "授权", "应用商店",
    "小程序", "公众号", "朋友圈", "微信", "支付宝", "淘宝", "京东", "拼多多", "抖音",
    "快手", "小红书", "二维码", "扫码", "付款码", "收款码", "验证码", "密码", "账号",
    "登录", "注册", "退出登录", "注销", "绑定", "解绑", "实名认证", "人脸识别",
    "指纹识别", "语音输入", "手写输入", "表情包", "语音消息", "视频通话", "群聊",
    "聊天记录", "通讯录", "联系人", "黑名单", "免打扰", "置顶", "撤回", "发送失败",
    "重新发送", "加载中", "刷新", "下一页", "上一页", "首页", "尾页", "详情", "汇总",
    "列表", "网格", "排序", "筛选", "搜索框", "搜索历史", "清空", "重置", "默认",
    "自定义", "高级设置", "更多设置", "关于手机", "系统更新", "检查更新",
    "恢复出厂设置", "备份与恢复", "飞行模式", "省电模式", "超级省电", "性能模式",
    "游戏模式", "分屏", "截屏", "录屏", "投屏", "热点共享", "流量监控", "套餐",
    "话费", "余额", "账单", "红包", "转账", "提现", "充值", "优惠券", "购物车",
    "订单", "物流", "客服", "售后", "退款", "评价", "收藏", "关注", "粉丝", "私信",
    "直播间", "弹幕", "投稿", "热门", "推荐", "榜单", "热搜", "广告", "会员", "续费",
    "订阅", "自动播放", "倍速", "清晰度", "全屏", "音量键", "返回键", "主页键",
    "菜单键", "手势导航", "虚拟按键", "导航栏", "状态栏", "通知栏", "快捷开关",
    "控制中心", "桌面图标", "应用图标", "应用列表", "最近任务", "清理内存",
    "垃圾清理", "手机管家", "安全中心", "病毒查杀", "骚扰拦截",
    # conversational / daily phrases missing from the weight>=20000 cut (2026.12.16.3)
    "别这样", "别这么", "不要这样", "好的呀", "知道啦", "说真的", "别着急",
    "不着急", "麻烦你了", "辛苦你了", "打扰了", "请问一下", "帮个忙", "可以可以",
    "行行行", "是的是的", "别误会", "别担心", "没事的", "没关系啊", "等一下啊",
    "你在干嘛", "我在忙", "我马上来", "马上就好", "不知道啊", "行吧", "是这样",
    "这样的", "那样的", "其实呢", "然后呢", "所以呢", "但是呢", "不过呢",
    "因为呢", "应该是吧", "当然啦", "没有问题吧", "怎么回事啊", "我听不懂",
    "再说一遍", "慢一点", "马上到", "我到了", "回家吃饭", "吃饭了吗", "睡觉吧",
    "我很好", "不客气啊", "恭喜发财", "一切顺利",
]
ice_weight_by_text = {}
for r in ice_rows:
    if len(r) < 3: continue
    try: wt = float(r[2])
    except: continue
    if wt > ice_weight_by_text.get(r[0], 0):
        ice_weight_by_text[r[0]] = wt
supp_texts = sorted(set(SUPPLEMENT))
supp_simp = dict(zip(supp_texts, to_simplified(supp_texts)))
n_supp = 0; skip_supp = []
for w_orig in supp_texts:
    text_s = supp_simp[w_orig]
    if len(text_s) < 2 or any(not ('\u4e00' <= ch <= '\u9fff') for ch in text_s):
        skip_supp.append((w_orig, "nonhan")); continue
    try:
        pyval = pinyin(text_s, style=Style.TONE3, heteronym=False, errors='ignore')
        toks = [norm_py_token(x[0]) for x in pyval] if pyval and all(len(x) == 1 for x in pyval) else []
    except Exception:
        toks = []
    tokens = []; good = len(toks) == len(text_s)
    if good:
        for t in toks:
            info = lookup_zhuyin(t)
            if not info:
                # fall back to per-character default reading
                good = False; break
            tokens.append(info["ann"])
    if not good:
        skip_supp.append((w_orig, "map")); continue
    raw_w = ice_weight_by_text.get(w_orig, ice_weight_by_text.get(text_s, 5000))
    add_entry(text_s, tokens, scale_weight(raw_w), "supplement")
    n_supp += 1
log("supplement added", n_supp, "skipped", skip_supp, "merged", len(merged))

# ---------- expand dictionary ----------
def token_base_and_toned(ann_token):
    # ann token may have trailing ˉˊˇˋ or ˙
    if ann_token and ann_token[-1] in "ˉˊˇˋ˙":
        mark = ann_token[-1]
        base = ann_token[:-1]
        if mark == "˙":
            return base, None
        return base, base + mark
    return ann_token, None

def expand_variants(tokens):
    parts = [token_base_and_toned(t) for t in tokens]
    choices = []
    for base, toned in parts:
        choices.append([base, toned] if toned else [base])
    import itertools
    return [" ".join(c) for c in itertools.product(*choices)]

CONSONANTS = set("ㄅㄆㄇㄈㄉㄊㄋㄌㄍㄎㄏㄐㄑㄒㄓㄔㄕㄖㄗㄘㄙ")
dict_lines = []
ann_lines = []
prefix_map = {}  # (text, first_symbol) -> (weight, ann)
n_variants = 0
for (text, token_tuple), rec in merged.items():
    tokens = list(token_tuple)
    ann = rec["ann"]
    w = rec["weight"]
    ann_lines.append((text, " ".join(tokens), str(w), ann))
    for code in expand_variants(tokens):
        dict_lines.append((text, code, w, ann))
        n_variants += 1
    if len(text) == 1 and len(tokens) == 1:
        base, _ = token_base_and_toned(tokens[0])
        first = base[0] if base else ""
        if first in CONSONANTS:
            k = (text, first)
            prev = prefix_map.get(k)
            if prev is None or w > prev[0]:
                prefix_map[k] = (w, ann)
log("base entries", len(merged), "variants", n_variants, "prefix entries", len(prefix_map))

# sort entries by weight desc maybe helpful; order doesn't matter much
dict_lines.sort(key=lambda x: (-x[2], x[0], x[1]))
ann_lines.sort(key=lambda x: (x[0], x[1]))
prefix_lines = [(t, first, w, ann) for (t, first), (w, ann) in sorted(prefix_map.items())]

# ---------- write files ----------
VERSION = "1.0.0"
out_dict = []
out_dict += [
    "# 注音 T9 词典（中州鹅直连 RIME / scheme zhuyin_t9，注音符号级编码，扩充混合词库）",
    "# 词库来源（详见 词库来源与许可说明.txt）：",
    "#  - 原备份词典（声调/注音基础，32,849 条，剔除 2 条音节数与文本不符的异常行）",
    "#  - rime-ice 8105 字表与 base 高频词（>=20000 权重），commit a324536f，https://github.com/iDvel/rime-ice，GPL-3.0",
    "#  - Rime pinyin_simp 基础词库，commit 0c6861ef，https://github.com/rime/rime-pinyin-simp，Apache-2.0",
    "#  - 人工整理现代/应用/口语常用词补充（点赞、九宫格、中州鹅、别这样等，共 " + str(len(set(SUPPLEMENT))) + " 条，权重参考 rime-ice）",
    "# 声调由原词典 + pypinyin 0.55.0（MIT）推断；第二列为带调注音音节（轻声/第五声用 ˙ 记录在注释中，编码用无调符号）。",
    "# 每个词条按音节生成去调/带调全组合，使 F12 声调过滤与注音注释精确。",
    "---", "name: zhuyin_t9", 'version: "' + VERSION + '"',
    "sort: by_weight", "use_preset_vocabulary: false", "max_phrase_length: 8", "..."
]
for text, code, w, ann in dict_lines:
    out_dict.append(f"{text}\t{code}\t{w}\t{ann}")
for text, first, w, ann in prefix_lines:
    out_dict.append(f"{text}\t{first}\t{w}\t{ann}")
dict_path = os.path.join(OUT, "zhuyin_t9.dict.yaml")
open(dict_path, "w", encoding="utf-8", newline="\n").write("\n".join(out_dict) + "\n")
log("dict written", len(out_dict), "lines", os.path.getsize(dict_path), "bytes")

ann_path = os.path.join(OUT, "lua", "zhuyin_t9", "annotations.tsv")
with open(ann_path, "w", encoding="utf-8", newline="\n") as f:
    for row in ann_lines:
        f.write("\t".join(row) + "\n")
log("annotations written", len(ann_lines), os.path.getsize(ann_path), "bytes")

# schema/lua: derive from the current package profile (idempotent replacements)
src_schema = open(os.path.join(PROFILE_SRC, "zhuyin_t9.schema.yaml"), encoding="utf-8").read()
src_schema = re.sub(r'version: "[^"]+"', 'version: "' + VERSION + '"', src_schema, count=1)
src_schema = src_schema.replace('enable_sentence: false', 'enable_sentence: true')
if "enable_sentence 仅用于无完整词条时的整串兜底候选" not in src_schema:
    src_schema = src_schema.replace(
        "# 音节栏由 librime script_translator 的 get_input_tabs 提供；Lua 处理器负责按键、声调和 7↓/0 别名。",
        "# 音节栏由 librime script_translator 的 get_input_tabs 提供；Lua 处理器负责按键、声调和 7↓/0 别名。\n"
        "# 词库来源：原备份 + rime-ice 8105/base 高频词（GPL-3.0）+ pinyin_simp（Apache-2.0）+ 人工补充；详见 词库来源与许可说明.txt。\n"
        "# enable_sentence 仅用于无完整词条时的整串兜底候选；comment.lua 过滤短前缀/噪声并补齐带调注音，避免残余输入和预编辑内部符号。")
if "词库合并原备份 + rime-ice 8105/高频词 + pinyin_simp" not in src_schema:
    src_schema = src_schema.replace(
        '按用户确认的注音分组进行注音符号级 T9 输入；候选栏用注音显示可选声母、\n    韵母与音节，点选后按声母/音节过滤单字候选；继续按数字会重新组合；\n    最终显示带真实注音注释的简体汉字候选。',
        '按用户确认的注音分组进行注音符号级 T9 输入；候选栏用注音显示可选声母、\n    韵母与音节，点选后按声母/音节过滤单字候选；继续按数字会重新组合；\n    词库合并原备份 + rime-ice 8105/高频词 + pinyin_simp；最终显示带真实注音注释的简体汉字候选。')
open(os.path.join(OUT, "zhuyin_t9.schema.yaml"), "w", encoding="utf-8", newline="\n").write(src_schema)
# copy lua from the current package profile
for name in ("tone_cycle.lua", "comment.lua"):
    open(os.path.join(OUT, "lua", "zhuyin_t9", name), "w", encoding="utf-8", newline="\n").write(
        open(os.path.join(PROFILE_SRC, "lua", "zhuyin_t9", name), encoding="utf-8").read())
log("DONE")
