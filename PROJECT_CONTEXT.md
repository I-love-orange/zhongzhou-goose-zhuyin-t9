# 项目上下文（PROJECT_CONTEXT）

最后更新：2026-12-16  
当前版本：`1.0.5`（通用简繁支持、可扩充词库的注音九键方案）

本文档用于让后续维护者（包括 AI 助手）快速恢复项目全貌；操作注意事项见根目录
[NOTES.md](NOTES.md)，面向使用者的说明见 [README.md](README.md)。

---

## 1. 项目目标与边界

- 目标：维护并增强 **中州鹅（Zhongzhou Goose）** 已有的 Rime 输入方案 `zhuyin_t9`，
  以通用、可脱敏的恢复包工程形式交付，**不是**重做一个独立输入法 APK。
- 方案采用“固定键盘布局/注音映射 + 可替换词库”的通用结构：当前随附简体规范文本的
  混合词库，并通过 OpenCC `t2s.json` / `s2t.json` 通用支持简体/繁體输出；后续可扩充或
  替换词库/注音数据（必要时调整 OpenCC 配置）适配不同领域词表、地区用字或其他注音输入。
- 交付形态：Android 中州鹅可导入的恢复包 ZIP（根目录含 `metadata.json`、
  `rime-profiles.json`、`external/`、`shared_prefs/`、`databases/` 与双份 Rime profile）。
  公开仓库与 Release 仅包含脱敏后的通用工程，个人完整备份不公开。
- **严禁**使用 `SSARCandy/rime-bopomofo-t9` 或 `bopomofo_t9.schema.yaml`。
- 布局、英文 QWERTY、主题、字体、F12 声调键保持用户确认的最终形态；`7↓` 已取消。
  键帽不显示数字：1-9 只显示注音分组（如 `ㄅ ㄉ ㄚ`），主标签为组内最后一个符号
  （1→ㄚ、2→ㄧ、…、9→ㄥ）。`ㄈ ㄌㄡ ㄖ` 组键位于第四行第二键（7 下面）；
  **第三行最右**为普通数字 `0` 键（MacroKey text "0"，直接上屏，不参与 T9）；
  数字键盘从第四行“数字”键进入。
- 方案核心逻辑全部在 `package/external/data/import-1797220923647/`：
  - `zhuyin_t9.schema.yaml`（约 65.9 KB）
  - `zhuyin_t9.dict.yaml`（生成物，约 85.8 MB / 967,765 条编码词条）
  - `lua/zhuyin_t9/tone_cycle.lua`
  - `lua/zhuyin_t9/comment.lua`
  - `lua/zhuyin_t9/annotations.tsv`（生成物，94,423 行，约 6.46 MB）
  - 同目录 `default.custom.yaml` 等为默认配置；`package/external/config/` 为键盘布局。
  - 运行时个人学习短语 `learned_phrases.tsv` 由 App 生成在用户数据目录，**不入库**。

## 2. 目录结构

```text
<repo root>/
├── README.md                  # GitHub 项目首页（简介/功能/简繁与扩展/测试/许可）
├── PROJECT_CONTEXT.md         # 本文档：项目上下文
├── NOTES.md                   # 注意事项、踩坑清单、脱敏/发布/许可提醒
├── .gitignore                 # 忽略 releases/镜像副本/运行产物
├── .gitattributes             # 大文件/二进制与换行约定
├── package/                   # 【脱敏后的开发与恢复包工程目录】规范源文件
│   ├── metadata.json
│   ├── rime-profiles.json
│   ├── databases/
│   ├── shared_prefs/
│   └── external/
│       ├── config/            # 键盘布局 TextKeyboardLayout.ㄅ ㄆ ㄇ ㄈ.json 等
│       ├── data/
│       │   ├── import-1797220923647/   # 唯一规范的 Rime profile
│       │   └── rime/
│       ├── fonts/
│       ├── icon_themes/
│       └── theme/
├── tests/                     # 真实引擎测试、静态检查、探针与结果
│   ├── rime_probe.cpp
│   ├── run_tests.py           # 79 项真实引擎断言（含简繁/简写/学习排名）
│   ├── validate_static.py     # 73 项静态断言（默认读 package/）
│   ├── test_results_real_rime.txt
│   ├── test_results_static.txt
│   └── README.md
├── tools/                     # 构建/打包脚本
│   ├── build_dictionary.py    # v1.0.0 基础混合词库构建脚本（历史基线）
│   ├── package_release.py     # 从脱敏 package/ 生成恢复包 ZIP（自动镜像双目录并防泄漏）
│   └── sources/
│       └── original_backup_zhuyin_t9.dict.yaml  # 原词典基准源（构建输入）
├── docs/                      # 使用说明、词库许可说明
│   ├── 使用说明.txt
│   └── 词库来源与许可说明.txt
├── licenses/                  # 第三方许可全文（GPL-3.0/Apache-2.0/MIT）
└── releases/                  # 【ZIP 目录，本地保留，git 忽略；发布时上传 Release】
    └── Zhongzhou-Goose_zhuyin-t9_v1.0.5.zip
```

> 说明：原恢复包结构里 `external/data/import-1797220923647/` 与
> `external/import-1797220923647/` 各有一份相同的 Rime 文件。仓库只保留
> 前者作为规范源；`tools/package_release.py` 打包时会自动把后者镜像进 ZIP，
> 并跳过/拒绝 `learned_phrases.tsv`、`*.userdb`、canonical `build/` 等运行产物。

## 3. 固定键位与编码映射

T9 分组（不可改）：

```text
1 ㄅㄉㄚ    2 ㄍㄐㄞㄧ    3 ㄓㄗㄢㄦ
4 ㄆㄊㄛ    5 ㄎㄑㄟㄨ    6 ㄔㄘㄣ
7 ㄇㄋㄜㄝ   8 ㄏㄒㄠㄩ    9 ㄕㄙㄤㄥ
0 ㄈㄌㄡㄖ（原 7↓ 位置；键帽样式与 1-9 相同，发送数字 0）
声调 F12：循环 ! → @ → # → $ → !，内部用 ASCII 标记，预编辑显示 ˉ ˊ ˇ ˋ
回车：组合中直接取当前第一/高亮候选上屏；无候选时才清理内部符号提交可见串
```

- 注音符号 → 数字（`SYM`）与 schema 中 1,744 条 `derive/^...$/.../` 规则一致
  （v1.0.3 补齐 91 条罕见音节规则）；完整映射校验在 `tests/validate_static.py`。
- 内部输入串格式：每个数字/声调后跟**零宽空格 U+200B**（显示不可见），如按 `72881`
  内部是 `7\u200b2\u200b8\u200b8\u200b1\u200b`。U+200B 用于让 tab span>1
  （单符号 span=4），规避 librime span=1 多字节标签比较缺陷；schema algebra
  规则 RHS 也使用 U+200B 分隔，`speller.delimiter` 包含它。
- 预编辑格式化（`translator.preedit_format`）：去掉 `'` 与 U+200B、`!@#$/ˉˊˇˋ/`；
  未消费后缀中的 U+200B 显示不可见。
- `tone_cycle.lua` 的 `0` 作为正常 T9 数字处理（`semicolon` 仅保留兼容别名）；
  回车拦截在组合中直接提交当前第一/高亮候选；无候选时才清理内部符号提交可见串。
- 数字层 `__layer__:数字`：1-9、0、返回、退格；数字使用 MacroKey text 步骤直接提交
  半角数字，不进入 T9；返回键 layer back 回注音键盘。

## 4. 架构与关键实现

### 4.1 Rime / librime 版本

- 真实引擎按中州鹅锁定的 `SandyYuR/librime` `zhongzhou` 分支提交
  `a0d695cce223efb8ee21b8f14cf08fbbb507bcbe`（含 librime-lua）测试。
- 候选栏标签/点击筛选使用原生 `script_translator` 的
  `get_input_tabs` / `select_tab`（librime fork 扩展），不是自写标签表。

### 4.2 注音符号级词典与简繁转换

- 词典第二列是**注音符号串**（音节内符号直接相连，音节间空格），例如：
  - `八\tㄅㄚ\t...\t〔ㄅㄚˉ〕`
  - `你好\tㄋㄧˇ ㄏㄠˇ\t...\t〔ㄋㄧˇ ㄏㄠˇ〕`
  - 轻声（第五声）编码去调、注释保留 `˙`，如 `你好啊\tㄋㄧˇ ㄏㄠˇ ㄚ\t...\t〔ㄋㄧˇ ㄏㄠˇ ㄚ˙〕`。
- schema 的 `speller.algebra` 用 `derive` 把每个注音音节/单符号映射为数字 T9 码，
  多符号音节数字间加 `'`（如 `ㄅㄚˇ → 1'1#`）。
- 每个基础词条按音节生成「去调 / 带调」全组合变体，使 F12 声调能精确过滤；
  为每个单字生成首符号前缀条目（包含 `ㄧ/ㄨ/ㄩ`，14,022 个单字全覆盖），
  供候选栏点选声母/韵母时列单字；**多字词绝不生成单符号前缀条目**。
- 高频多字词（权重 ≥5000 及白名单）生成首符号简写编码（部分音节缩短为首符号），
  如 `72882 → 你需要`、`75564 → 没问题`、`403 → 头儿`；词条排名按权重 `weight`。
- **简繁 schema（v1.0.5）**：
  - 保留 `switches` 中 `zh_hans`（`states: [繁體, 简体]`，默认 `reset: 1` 即简体）；
  - filters 顺序：`comment.lua` → `simplifier@zh_hans`（`t2s.json`）→
    `simplifier@zh_hant`（`s2t.json`，`option_name: zh_hant`，`tips: none`）→ `uniquifier`；
  - 词典本身仍以简体为规范文本，繁體输出由 OpenCC 过滤完成；配置文件不依赖修改词典。
- 当前数据规模（v1.0.5）：注音数据 94,423 条、不同文本 91,094 个（单字 14,022 个）、
  编码词条 967,765 条；来源见 `docs/词库来源与许可说明.txt`。

### 4.3 分隔符 U+200B 与原生候选栏

- librime `ApplyTabConstraints` 对 span=1 的多字节标签比较有缺陷（只比较首字节，
  注音符号 UTF-8 首字节均为 0xE3）。内部在每个按键后加零宽空格 U+200B（3 字节），
  使单符号标签 span=4、双符号 span=8，走完整字符串比较，点选筛选才生效；预编辑中不可见。
- 因而 `按1` 候选栏为 `ㄅ(4) ㄉ(4) ㄚ(4)`；`11` 为 `ㄅㄚ(8) ㄉㄚ(8) ㄅ(4) ㄉ(4) ㄚ(4)`。
- 点候选栏后再按数字：`tone_cycle.lua` 直接把新数字追加到内部串并重设输入，
  tab 约束清除，等价于直接输入更长数字串。

### 4.4 Lua 处理器 `tone_cycle.lua`

- 优先级在 `speller` 之前，拦截：数字 `1-9`、`;`（→内部 `0`）、`F12`、
  `BackSpace`、物理 `0`（提交已选候选后输出 `0`）；`ascii_mode` 下放行。
- `F12` 在最后一个音节末尾循环替换/追加 `!@#$`，不重复追加。
- `BackSpace` 按逻辑单元删除（去掉末尾 `'`、声调标记、最后一位）。

### 4.5 注释、整串推荐、逐音节选字与学习 `comment.lua`

- 启动时加载 `annotations.tsv`（`文本\t带调注音音节串\t权重\t〔带调注音〕`）。
- 普通候选：用候选自带的注音音节匹配注释；带声调时要求对应位置声调一致；
  单符号前缀候选按首符号匹配；返回最高权重注释。
- **候选读音注释默认隐藏**：`ctx:get_option("zhuyin_comments")` 默认为 false，
  yielded 候选的 `cand.comment` 清空，界面只显示汉字候选；测试脚本开头通过
  `option zhuyin_comments 1` 打开，验证内部带调注音/多音字注释；正常 UI 不显示。
- **左上角 preedit 显示候选注音（不带声调）**：`apply_candidate_display` 同时设置
  `cand.preedit = strip_annotation_tones(ann)`，因此输入完整编码时显示当前第一/
  高亮候选的注音（`7288 → ㄋㄧ ㄏㄠ`、`1171229 → ㄉㄚ ㄇㄚ ㄐㄧㄤ`），不显示原始数字。
  单键输入另有特例 `single_key_hint`：只显示该组最后一个符号（7→ㄝ、8→ㄩ、0→ㄖ…）。
- **用户词库短语注音回退**：自学习词组没有词典 comment 时，`tokens_for_text` 按最长词优先 +
  逐字回退生成注音，仍设置 `cand.preedit`，不退回原始数字。
- **简繁选项联动（v1.0.5）**：`M.init(env)` 初始化并连接 `ctx.option_update_notifier`；
  `sync_hant_option(ctx)` 令 `zh_hant = not zh_hans`。切换 `zh_hans` 或 `zh_hant` 时
  重置 `last_raw_input = nil`，避免选项刷新被误判为候选栏 tab 点击；选项刷新不丢当前编码。
- **模式识别**：`comment.lua` 记录 `(raw_input, active_segment_start)`；若 filter
  以相同输入和相同活动段起点再次被调用（不是新按键/新选字），说明是原生
  `select_tab` 候选栏约束生效，进入 `tab_mode`。选字后 `active_start` 前移或输入
  变化，自动回到整串推荐模式。
- **整串推荐模式**（非 tab_mode）：只保留覆盖当前活动段完整输入的候选；无完整词条时
  `enable_sentence: true` + `max_sentences: 100` + `max_homophones: 20` +
  `sentence_cutoff_threshold: 1.0` 生成最多 100 个整串兜底候选，保留完整句子并
  补齐带调注释。排序策略：至少两个完整匹配时前两位固定；简写与其余完整匹配从第 3 位起
  按权重排序；完整匹配不足两个时简写可排第 1；句子/兜底候选排在词候选之后。
- **点候选栏逐音节选字模式**（tab_mode）：在原生约束后的候选里取最小消费终点
  `min_end` 的非 Sentence 候选（即所点音节的单字候选），不再显示整串词组；
  选择单字立即提交该字，并由 select_notifier 恢复剩余音节继续。
  为实现无残余数字的 preedit：tab_mode 单字候选的 `_end` 临时设为完整输入长度，
  `select_notifier` 在该字提交后把未消费后缀 `restore_pending` 通过 `c.input` 重新开始
  composition；`restore_pending` 在非 tab_mode/空输入时清空。
- **逐音节连续选字学习（v1.0.3 引入，v1.0.4 完善）**：
  - 用户目录 `rime_api.get_user_data_dir()/lua/zhuyin_t9/learned_phrases.tsv`，
    列为 `code\ttext\tplain\tann\tcount`；独立于原生 `zhuyin_t9.userdb`。
  - 连续用候选栏选完一条完整短语后写入 `record_learned`；编码用 `visible_code`
    保留声调标记 `!@#$`，避免不同声调输入串扰（如 `7288` 的“你好”不影响 `72# 88!`）。
  - 排名（v1.0.4）：学习短语作为补充候选，次数 1 → 第 3 位、2 → 第 2 位、
    ≥3 → 第 1 位；同一编码多个学习词按 count 降序。基础词库已有词仍由原生 userdb 加权。
  - **繁體模式规范文本（v1.0.5）**：`handle_commit` 用
    `canonical_commit_text`（`get_selected_candidate():get_genuine().text`）取简体原文
    作为学习记录/匹配键，繁體候选（如 `個人`/`頭兒`/`大拿將`）仍记录简体
    `个人`/`头儿`/`大拿将` 并正确累加次数。
- 结果示例：`72881` 首候选 `你好啊`；`1273729` 首候选 `别这样`；`72888` 多候选兜底；
  `2689` 简体 `银行`、繁體 `銀行` 即时切换。

### 4.6 词库数据（v1.0.5）

- 来源：
  - 原备份词典 32,847 条有效条目（剔除 2 条音节数与文本不符的历史异常行）
  - rime-ice `8105.dict.yaml`（提交 `a324536f...`）+ `base.dict.yaml` 多字词权重≥20000
    （GPL-3.0）；v1.0.3 增补 103 个 8105 缺失字
  - Rime `pinyin_simp` 多字词（提交 `0c6861ef...`，Apache-2.0）；v1.0.3 增补 5,638 个
    筛选简体生僻字（5,675 条读音）
  - 人工整理 249 条基线 + v1.0.1 人工词 7 条 + v1.0.3 高频口语/儿化词等增量；
    v1.0.3 补 91 条罕见音节 algebra 规则
- 声调：旧词沿用原注音；新词由 pypinyin 0.55.0 推断，再映射到既有注音符号表。
- 构建脚本：`tools/build_dictionary.py` 为 v1.0.0 基础脚本；后续增量直接整理在
  `package/` 的词典/注音数据中，当前仓库数据即 v1.0.5 正式数据。
- 磁盘实测：部署生成 `table.bin` 约 25 MB；探针加载约数秒（视机器而定）。

## 5. 测试与验证环境

- `tests/run_tests.py`：通过 `rime_probe` 驱动真实 librime（C API）跑 79 项断言，
  覆盖 A–R 编号的主题：候选栏/筛选/重组、0 键与回车取首候选、preedit、单键 7/8、
  声调循环/轻声、隐藏注释、逐音节选字、72881/72888/72882/75564、
  高频简写、`063 → 人在` 学习次数 1→#3/2→#2/3→#1、简繁开关即时切换
  （`2689 → 银行/銀行`）、繁體整词（`1273729 → 別這樣`）与繁體逐音节学习仍记录
  简体规范短语（`1171229 → 大拿将`）。测试开始/结束会隔离并恢复
  `learned_phrases.tsv`，繁體学习用例在第二个干净会话中单独运行避免 userdb 串扰。
- `tests/validate_static.py .`：73 项静态断言，覆盖布局/键帽/数字层、固定映射规则、
  U+200B、词典与注释规模/简繁过滤器顺序/学习与 canonical commit 逻辑/脱敏包无个人文件。
- 当前结果：真实引擎 **79/79**，静态检查 **73/73**（见 `tests/test_results_*.txt`）。
- WSL 测试环境（本机）：
  - WSL 发行版：`Ubuntu-22.04`（root）
  - librime 源码/构建：`/opt/rimebuild/librime`；探针：`/opt/rimebuild/rime_probe`
  - 测试 Rime 目录：`/opt/rimebuild/rime-test/user` 与 `.../shared`
    （shared 需包含 `default.yaml` 及 `opencc/` 的 `t2s.json`、`s2t.json` 等配置）
  - 词库源克隆：`/opt/rimebuild/dicts/rime-ice`、`.../rime-pinyin-simp`
  - 静态检查：`python tests\validate_static.py .`
  - 真实测试：`wsl -d Ubuntu-22.04 -u root -- bash -lc "python3 '/mnt/d/.../tests/run_tests.py'"`
- Android 真机：已在中州鹅 Android 真机上手动测试 APK/UI 与恢复包导入流程；自动化断言仍在
  WSL/Linux 真实 librime 引擎完成，不含设备端自动化 UI 测试。

## 6. 版本历史与后续方向

- `v1.0.0`：首个公开版本（基础混合词库、注音符号级 T9、候选栏逐音节选字、隐藏注释）。
- `v1.0.1`：多音节简写与权重排序框架，新增人工词，原词优先。
- `v1.0.2`：补齐全部单字首符号词条（含 `ㄧ/ㄨ/ㄩ` 单字前缀）。
- `v1.0.3`：连续逐音节选字学习 `learned_phrases.tsv`；补高频口语/儿化词与
  103 个 rime-ice 8105 缺失字 + 5,638 个 pinyin_simp 筛选简体生僻字；补 91 条罕见音节规则。
- `v1.0.4`：修复普通候选列表模式学习失效；学习短语可随次数升至第 1；声调编码防串扰。
- `v1.0.5`：通用简繁双模式（`t2s.json`/`s2t.json` 与 `zh_hans`/`zh_hant` 联动）；
  繁體模式学习按简体规范文本记录；公开仓库 README/文档更新为“通用简繁 + 可扩充词库”定位，
  脱敏推送与 Release v1.0.5。
- 后续方向：结合真机体验继续扩充词库/校对多音字、按需增加地区词表或 OpenCC 配置扩展。

当前可继续优化方向：
- 新词多音字/轻声注音由 pypinyin 推断，可按需人工校对高频词。
- 无完整词条时兜底候选最多 100 个且可能语义不通顺；已支持点候选栏逐音节选字。
- 通用繁體不含台湾用词/专名本地化，可通过扩展词库与转换配置实现。
- 词库约 85.8 MB（GitHub 单文件未超 100 MB 但较大，后续可评估 Release 附件/Git LFS）。

## 7. 每轮修改流程（约定）

1. 开始前检查 `git status`，确认工作区状态；**不再创建本地备份目录**，用 git 提交记录历史。
2. 只修改 `package/external/data/import-1797220923647/` 规范源（不手改镜像副本）。
3. 若改词库：在生成的词典/注音数据上增量整理（构建期工具见 `tools/build_dictionary.py`），
   同步更新 schema/Lua/annotations；**绝不把个人 `learned_phrases.tsv`/userdb/同步数据放入 package/**。
4. 在 WSL 部署到测试目录并运行真实测试 `tests/run_tests.py`；在根目录运行
   `python tests/validate_static.py .`；更新 `tests/test_results_*.txt`。
5. 更新 `docs/使用说明.txt`、`docs/词库来源与许可说明.txt`、README/PROJECT_CONTEXT/NOTES。
6. 打包公开恢复包：`python tools/package_release.py --output releases/<name>.zip`；
   确认 ZIP 不含个人文件后再发布。
7. 每轮修改完成后执行 `git add -A && git commit -m "<版本/主题>"`，确保每次改动都有提交记录。
