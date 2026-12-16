# zhuyin_t9 自动测试（真实 RIME 引擎）

这里的测试不是用 Python 模拟输入法：`rime_probe.cpp` 通过 Rime C API 直接驱动
中州鹅锁定的 librime `zhongzhou` 分支（提交 `a0d695cce223efb8ee21b8f14cf08fbbb507bcbe`）
和 Lua 插件，读取真实引擎的输入串、预编辑区、候选栏（`get_input_tabs`）、候选、注释、上屏结果。

## 文件

- `rime_probe.cpp`：Rime C API 探针。命令：
  - `quiettype <keys>`：逐字符发送按键（1-9、`;`、`0` 等，经过 Lua 处理器）
  - `quietkey F12` / `quietkey BackSpace` / `quietkey 0`：发送 F12/退格/物理 0
  - `option <name> <0|1>`：设置运行时选项（如 `zhuyin_comments`、`zh_hans`）
  - `state` / `all`：输出真实预编辑、候选栏 tabs、候选注释（候选注释默认隐藏，测试用 `option zhuyin_comments 1` 打开验证）
  - `tab <label> <span>`：等同点击候选栏（调用 `select_tab`）
  - `pick <index>`：等同点击候选（调用 `select_candidate_on_current_page`）
- `run_tests.py`：真实引擎断言 **79 项**，覆盖键位/候选栏/筛选/重组、0 键与回车、
  preedit、隐藏注释、声调与轻声、逐音节选字、高频简写词（`72882 → 你需要`、
  `75564 → 没问题`）、逐音节连续选字学习（`063 → 人在` 次数 1→第 3 位 / 2→第 2 位 /
  3→第 1 位）、简繁开关即时切换（`2689 → 银行/銀行/银行`）、繁體整词
  （`1273729 → 別這樣`）以及繁體逐音节学习仍记录简体规范短语（`1171229 → 大拿将`）。
  运行开始会清空测试 userdb，并隔离/恢复 `learned_phrases.tsv`；繁體学习用例在第二个
  干净会话中单独运行，避免前序 userdb/学习状态影响单字顺序。
- `validate_static.py`：布局分组/键帽无数字/第四行布局/数字键盘层/固定映射/
  零宽分隔符/词典分词/注释数据/简繁过滤器顺序/学习与 canonical commit 逻辑/
  脱敏包无个人文件检查，**73 项**。
- `test_results_real_rime.txt`、`test_results_static.txt`：实测输出。
- 词库生成脚本在 `tools/build_dictionary.py`（v1.0.0 基线），公开恢复包打包脚本在
  `tools/package_release.py`。

## 运行方式

### 1. 构建真实 RIME 探针

在 Linux / WSL 中按 `SandyYuR/librime` 的 `zhongzhou` 分支构建共享库（启用 `librime-lua`）：

```sh
g++ -O2 -std=c++17 -I/path/to/librime/src \
  tests/rime_probe.cpp \
  -L/path/to/librime/build/lib -lrime \
  -Wl,-rpath,/path/to/librime/build/lib \
  -o /tmp/rime_probe
```

### 2. 准备测试用 Rime 用户目录

将 `package/external/data/import-1797220923647/` 下的：

- `zhuyin_t9.schema.yaml`
- `zhuyin_t9.dict.yaml`
- `default.custom.yaml`
- `lua/zhuyin_t9/tone_cycle.lua`
- `lua/zhuyin_t9/comment.lua`
- `lua/zhuyin_t9/annotations.tsv`

放入测试用户目录（`learned_phrases.tsv` 无需复制，测试会自行准备/恢复），并准备包含
`default.yaml` 与 `opencc/` 的 shared 目录；`opencc/` 需同时提供 `t2s.json`、`s2t.json`
及对应 `.ocd2` 数据（如 `TSCharacters.ocd2`、`STCharacters.ocd2`、`STPhrases.ocd2` 等）。
首次或改动词典/schema 后，用 `rime_deployer --build` 重新部署生成 `build/` 缓存。

### 3. 执行

```sh
RIME_PROBE=/tmp/rime_probe \
RIME_USER_DIR=/path/to/rime-test/user \
RIME_SHARED_DIR=/path/to/rime-test/shared \
python3 tests/run_tests.py

python3 tests/validate_static.py .
```

`run_tests.py` 每次开始会删除测试用户目录下的 `*.userdb`，保证结果可重复；
同时备份并恢复已有的 `lua/zhuyin_t9/learned_phrases.tsv`。

## 实测结果（2026-12-16，版本 1.0.5（通用简繁支持 · 可扩充词库））

- 真实 librime 引擎（`zhongzhou` 分支 `a0d695cc`，Linux/WSL 构建）：**79/79 通过**。
- 静态检查：**73/73 通过**。
- 词库来源与许可见 `docs/词库来源与许可说明.txt`、`licenses/`。
- Android 真机上的中州鹅 APK/UI 与恢复包导入流程已手动测试；自动化断言仍在 WSL/Linux
  librime 引擎完成，不含设备端自动化 UI 测试。
