# 注意事项（NOTES）

本项目是**中州鹅现有输入法的 Rime 配置恢复包工程**，不是独立输入法。后续优化时
请优先阅读本清单；完整背景见 [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md)。

## 1. 不可破坏的约定

- **禁止**引入或参考 `SSARCandy/rime-bopomofo-t9`、`bopomofo_t9.schema.yaml`。
- **不要改**英文 QWERTY、主题、字体、注音分组、键帽与第四行布局、
  F12 声调循环 `! @ # $`（显示 `ˉ ˊ ˇ ˋ`）。
- 固定分组：
  `1 ㄅㄉㄚ / 2 ㄍㄐㄞㄧ / 3 ㄓㄗㄢㄦ / 4 ㄆㄊㄛ / 5 ㄎㄑㄟㄨ /
  6 ㄔㄘㄣ / 7 ㄇㄋㄜㄝ / 8 ㄏㄒㄠㄩ / 9 ㄕㄙㄤㄥ / 0 ㄈㄌㄡㄖ`。
- `7↓` 已取消。1-9 键帽不显示数字，只显示注音分组，MacroKey label 为组内最后
  一个符号（1→ㄚ、2→ㄧ、…、9→ㄥ）；`ㄈ ㄌㄡ ㄖ` 组键在**第四行第二键**（7 下面），
  label ㄖ，发送 fcitx 0 进入 T9；**第三行最右是普通数字 0 键**，MacroKey text "0"
  直接上屏，不能改成 fcitx 0/T9。
- 第四行固定顺序：`语言 / ㄈ ㄌㄡ ㄖ / 空格 / 声调 / 数字 / 回车`。数字键用
  `layer` 宏切到 `__layer__:数字`；数字层数字用 `MacroKey` text 步骤直接提交，
  不能改成会触发 T9 的 fcitx 数字键。
- 左上角 preedit：`comment.lua` 给候选设置 `cand.preedit`，正常显示当前高亮候选的
  注音去声调串（如 `ㄋㄧ ㄏㄠ`），不能显示原始数字；单键输入用 `single_key_hint`
  显示组尾符号（7→ㄝ、8→ㄩ、0→ㄖ）。也不要再把声调标回 preedit。
- 回车处理：组合中按回车直接取当前第一/高亮候选；无候选时才提交清理后的可见串。
  不能恢复成提交原始数字串。
- 候选栏标签必须是**注音**（不是拼音）；内部注音数据必须是真实带调注音
  `〔ㄋㄧˇ ㄏㄠˇ〕`，不能出现 ASCII 声调数字。**候选列表默认不显示读音注释**
  （`comment.lua` 清空 `cand.comment`），仅当测试/调试选项 `zhuyin_comments=1` 时显示。
- 多字词只在完整多音节编码出现；单符号前缀条目只能挂单字（按 `1` 不得出现
  `阿基米德`）。全部 14,022 个单字（含 `ㄧ/ㄨ/ㄩ` 开头单字）都应有单符号前缀词条。
- 显式声调必须排除轻声（如 `71`+一声不能出现 `吗`/`嘛`）；轻声用 `˙` 只写在
  **注释**里，词典编码用无调符号。
- 音节的带调/去调变体必须覆盖所有音节（全组合展开），否则 F12 过滤会丢失候选。
- 简繁开关语义保持中州鹅原生：`zh_hans` 的 `states: [繁體, 简体]`、默认简体；
  `zh_hant` 由 `comment.lua` 内部同步为 `not zh_hans`，不要改成让用户分别手动开两个开关。
  schema 过滤器顺序必须为 `comment.lua → simplifier@zh_hans → simplifier@zh_hant → uniquifier`。

## 2. 关键实现坑点

- **内部零宽分隔符 U+200B 不能删或改回普通字符**：schema 1,744 条 algebra 规则
  RHS、`speller.delimiter`、`tone_cycle.lua` 的 `SEP` 必须一致使用 U+200B。
  它使单符号 tab span=4（>1），规避 librime `ApplyTabConstraints` 对 span=1
  多字节标签只比较首字节的缺陷；同时零宽不可见，部分候选未消费后缀也不会在
  预编辑里显示 `'`。改回 `'` 会出现 `117'1'...` 并违反无内部符号要求。
- **候选栏点击检测不能破坏**：`comment.lua` 用 `(raw_input, active_segment_start)`
  判断是否再次过滤（原生 select_tab 约束）；若改成按其他事件判断，点选筛选/
  逐音节选字会失效。`tab_mode` 取最小 `cand_end` 单字候选；整串推荐模式只保留
  覆盖完整输入的候选。`enable_sentence: true` + max_sentences/max_homophones
  配置保持兜底与逐音节候选可用。
- **选项切换刷新不能误判为 tab 点击（v1.0.5）**：`option_update_notifier` 回调收到
  `zh_hans` / `zh_hant` 时必须重置 `last_raw_input = nil`（并同步另一个选项），
  否则切换简繁后再次过滤会被当成候选栏点击，候选列表变成单字筛选。
- **繁體模式下学习键必须用规范简体文本（v1.0.5）**：`handle_commit` 中
  `canonical_commit_text(c, commit_text)` 优先通过 `get_selected_candidate():get_genuine()`
  取简体原文；若直接用 `get_commit_text()`（OpenCC 转换后的繁體），学习记录会写入
  繁體文本，导致简体模式无法匹配、次数分裂。
- 候选栏逐音节选字：tab_mode 单字候选会把 `cand._end` 临时设为完整输入长度以
  消除 preedit 残余数字；必须保留 `select_notifier` 中 `c.input = restore_pending`
  的恢复逻辑，否则选字后剩余音节会丢失。选字后逐个提交单字；非 tab_mode/空输入时
  清空 `restore_pending`。不要重新加回“丢弃所有 partial candidate”的旧逻辑。
- 若改动 `zhuyin_comments` 默认隐藏逻辑，测试脚本开头需保留
  `option zhuyin_comments 1`（O1 组再关闭验证），正常 UI 不显示注释。
- **不要恢复无过滤的 Sentence 候选**：自动造句噪声（如 `丙丙`）必须被 `comment.lua`
  过滤；当前只放行覆盖完整输入的 Sentence，并补齐注释。
- **无完整词条时要多候选整串兜底**：schema translator 必须保留
  `max_sentences: 100`、`max_homophones: 20`、`sentence_cutoff_threshold: 1.0`。
- `comment.lua` 中 `annotate_sentence` 先用候选原始注音（无调音节）匹配组件
  读音，再回落最高权重/逐字，避免多音字注音与输入音节不一致；若修改 annotations
  格式或去掉 4 列结构，需要同步修改。
- `annotations.tsv` 每行必须是 `文本\t带调注音(空格分隔)\t权重\t〔带调注音〕`；
  **每一行的注音音节数必须等于文本字符数**。原备份有 2 条异常行
  （`不知欸`、`流動性`）已剔除，生成时不要重新引入。
- 修改 schema 的 `algebra` 时，新增规则必须符合固定注音→数字映射；
  `tests/validate_static.py` 会逐条校验。
- 词典中 `ㄚ` 等单符号既可能是声母/韵母前缀，也可能是完整单音节（如 `啊`），
  修改词典生成逻辑时不要误删单字段或把多字词挂到单符号上。
- 高频简写与排名：完整词 ≥2 个时前两位固定；简写与其余完整匹配从第 3 位起按权重排序；
  简写不足两个完整匹配时才可排第 1。改动排序时同步验证 `72882 → 你需要`、
  `75564 → 没问题`、`403 → 头儿` 等行为，勿让简写压过前两个完整词。
- 学习短语 `learned_phrases.tsv` 规则：编码用 `visible_code` 保留 `!@#$` 声调标记；
  次数 1→第 3 位、2→第 2 位、≥3→第 1 位；同编码多个学习词按 count 降序；
  已存在于主词库的词直接用候选文本匹配，不额外写重复行；不要把主词库已有词强行写入
  learned 文件（原生 userdb 继续生效）。
- `tools/build_dictionary.py` 是 v1.0.0 基础混合词库构建记录，依赖 WSL
  `/opt/rimebuild/dicts/` 下指定提交的 rime-ice / rime-pinyin-simp、pypinyin、opencc
  以及 `tools/sources/original_backup_zhuyin_t9.dict.yaml`；它会生成 v1.0.0 基线，
  不会自动包含 v1.0.1–v1.0.5 的增量词、简写、生僻字与罕见音节规则。当前正式数据以
  `package/.../zhuyin_t9.dict.yaml` 与 `annotations.tsv` 为准。
- 词库约 85.8 MB（967,765 条编码词条），部署 `table.bin` 约 25 MB；继续大批加词前
  先评估体积与部署时间。

## 3. 目录、脱敏与同步

- 规范 Rime 源文件只在 `package/external/data/import-1797220923647/`。
- 恢复包需要的镜像副本 `external/import-1797220923647/` 不手改、不入库；
  `tools/package_release.py` 打包 ZIP 时自动生成并校验哈希。
- **公开工程的脱敏红线**：
  - 不提交/不打包个人 `learned_phrases.tsv`、`*.userdb*`、`sync/` 同步目录、
    个人 `installation_id`/`sync_dir`、`schema_access_time`、`user.yaml` 里的个人
    `option`/`last_build_time`/`workspace_fingerprint`；
  - 不提交/不打包 `shared_prefs` 中的设备 `pid`、个人剪贴板数据库内容、
    `picker_recently_used` 最近表情/使用痕迹、个人完整备份 ZIP；
  - `package/external/data/import-1797220923647/build/` 运行缓存不打包；
    `tools/package_release.py` 已跳过并校验这些运行产物；
  - 公开恢复包默认保持通用设置（`user.yaml` 仅保留 `previously_selected_schema: zhuyin_t9`，
    使 `zh_hans` 按 schema 默认简体），不要带入个人备份中的 `zh_hans: false` 状态。
- 不要再在仓库根目录堆放 ZIP/临时脚本；不再保留本地备份目录：
  - 每次修改完成后用 git commit 记录（不建 `backups/` 副本）
  - 恢复包 ZIP 放 `releases/`（git 忽略）
  - 使用说明与词库许可说明放 `docs/`（不保留历史报告/diff）
  - 构建/打包脚本放 `tools/`
  - 原词典基准源放 `tools/sources/`
  - 测试与探针放 `tests/`
- `docs/` 仅保留 `使用说明.txt` 与 `词库来源与许可说明.txt`；历史报告/diff 已移除，
  版本记录由 git 提交保存。

## 4. 修改与验证流程

1. 开始前检查 `git status`；不再创建本地备份目录，历史全部由 git 提交记录。
2. 改 `package/` 规范源；改完同步到 WSL 的测试用户目录并重新
   `rime_deployer --build`（删除 `build/` 与 `*.userdb` 后重建）。
   shared 目录需同时包含 OpenCC `t2s.json` 与 `s2t.json`（以及 `.ocd2` 数据）。
3. 跑真实引擎测试 `tests/run_tests.py`（当前 79 项）与静态检查
   `python tests/validate_static.py .`（当前 73 项），把最新输出写入
   `tests/test_results_real_rime.txt` / `tests/test_results_static.txt`。
   `run_tests.py` 会自动隔离/恢复 `learned_phrases.tsv` 并在开始清空测试 userdb；
   新增行为要同时补断言；测试失败不要通过放宽无关断言掩盖。
4. 更新 `docs/使用说明.txt`、`docs/词库来源与许可说明.txt`、README/PROJECT_CONTEXT/NOTES；
   重打 `releases/` ZIP（`tools/package_release.py`，发布时上传 GitHub Release）。
5. 静态测试从仓库根运行；若改变目录结构，同步更新 `tests/validate_static.py`
   的路径与文档。
6. 本轮完成后必须 `git add -A && git commit -m "<版本/主题>"`，保持每轮一个提交。

## 5. 已知限制

- Android 真机上的中州鹅 APK/UI 与恢复包导入流程已手动测试；自动化测试仍只有 WSL 真实
  librime + Lua，不含设备端自动化 UI 测试。
- 无完整词条的兜底候选最多 100 个，由已有词/单字拼接，部分可能不合语义
  （如 `72888`）；可继续点候选栏音节逐级筛选目标候选。
- 新词声调/注音由 pypinyin 自动推断，少部分多音字/轻声词可能与规范有差异。
- 按 `0` 时候选栏四符号顺序跟随 librime 原生 Unicode 顺序（ㄈ ㄌ ㄖ ㄡ），与键盘
  标签顺序 ㄈㄌㄡㄖ 不同，属于预期。
- 候选栏逐音节选字时每次选字立即提交并恢复剩余音节；若中途放弃剩余音节，
  已提交的单字不会撤回。
- 点候选栏进入单字候选模式会显示该音节全部同音字（按词典权重排序），
  候选列表可能较长；这是“自己选字”模式的预期行为。
- 通用繁體输出基于 OpenCC 标准 `s2t.json`，不等同于台湾地区习惯用词/专名本地化；
  后续可通过扩展词库与转换配置实现。

## 6. GitHub 与许可

- `releases/` 与打包时生成的 `package/external/import-1797220923647/` 已写入
  `.gitignore`；本地不再保留 `backups/`，版本历史由 git 提交记录。
- `zhuyin_t9.dict.yaml` 约 85.8 MB，单文件未超 GitHub 100 MB 硬限制但会触发大文件
  警告；若后续词库继续增大，建议用 Git LFS 或把生成的词典/恢复包放到 Release 附件，
  仓库只保留生成脚本与源数据。
- 词库许可：rime-ice 数据派生部分为 **GPL-3.0**；rime-pinyin-simp 为
  **Apache-2.0**；pypinyin（仅构建期）为 **MIT**；原备份词典来自用户原有恢复包
  （不对其原始授权额外声明，对外分发前自行确认）。
  对外分发时必须保留 `licenses/` 与 `docs/词库来源与许可说明.txt`，并遵守
  GPL-3.0（提供对应源码/生成脚本与许可声明）。
- 公开仓库只提交脱敏后的源码/文档/测试/许可/通用 package 工程；个人完整恢复包与
  含个人学习记录的 ZIP 严禁上传到公开仓库或 Release。
