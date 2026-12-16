-- Candidate annotation filter for the Zhuyin-symbol zhuyin_t9 dictionary.
-- Adds real Zhuyin annotations from the compact annotations.tsv data file
-- and keeps full-input sentence fallbacks so that inputs without an exact
-- dictionary word (e.g. 72888) still produce a full-length candidate and a
-- clean preedit without raw internal separators.
local M = {}

local loaded = false
local by_text = {}
local bare_symbols = {}
local learned = {}
local learned_loaded = false
local last_tab_meta = {}
local pending_learn = nil
local commit_connected = false
local hant_connected = false
local LEARNED_WEIGHT = 1000000

local function sync_hant_option(ctx)
  if not ctx then return end
  local want = not ctx:get_option("zh_hans")
  if ctx:get_option("zh_hant") ~= want then
    ctx:set_option("zh_hant", want)
  end
end
for _, cp in utf8.codes("ㄅㄆㄇㄈㄉㄊㄋㄌㄍㄎㄏㄐㄑㄒㄓㄔㄕㄖㄗㄘㄙㄧㄨㄩ") do
  bare_symbols[utf8.char(cp)] = true
end

local TONE_MARKS = { "ˉ", "ˊ", "ˇ", "ˋ", "˙" }

local function strip_tones(s)
  for _, mark in ipairs(TONE_MARKS) do
    s = s:gsub(mark, "")
  end
  return s
end

local function has_tone_mark(s)
  for _, mark in ipairs(TONE_MARKS) do
    if s:find(mark, 1, true) then
      return true
    end
  end
  return false
end

local function split_tokens(s)
  local out = {}
  for tok in (s or ""):gmatch("%S+") do
    out[#out + 1] = tok
  end
  return out
end

local function load_data()
  if loaded then return end
  loaded = true
  local path = rime_api.get_user_data_dir() .. "/lua/zhuyin_t9/annotations.tsv"
  local f = io.open(path, "r")
  if not f then
    log.error("zhuyin_t9.comment: cannot open " .. path)
    return
  end
  for line in f:lines() do
    line = line:gsub("\r$", "")
    local text, tones_str, weight_str, ann = line:match("^([^\t]+)\t([^\t]+)\t([^\t]+)\t(.+)$")
    if text and ann then
      local tones = {}
      local plains = {}
      for _, tok in ipairs(split_tokens(tones_str)) do
        tones[#tones + 1] = tok
        plains[#plains + 1] = strip_tones(tok)
      end
      local inner = ann:match("^〔(.*)〕$") or ann
      local list = by_text[text]
      if not list then
        list = {}
        by_text[text] = list
      end
      list[#list + 1] = {
        plain = table.concat(plains, " "),
        plains = plains,
        tones = tones,
        tokens = split_tokens(inner),
        weight = tonumber(weight_str) or 0,
        ann = ann,
      }
    end
  end
  f:close()
end

local function strip_special(s)
  s = s or ""
  s = s:match("^〔(.*)〕$") or s
  s = s:gsub("\226\128\139", "")
  return s
end

local function spelling_tokens(s)
  return split_tokens(strip_special(s))
end

local function plain_spelling(s)
  local toks = spelling_tokens(s)
  local out = {}
  for i, tok in ipairs(toks) do out[i] = strip_tones(tok) end
  return table.concat(out, " ")
end

local function tokens_are_abbrev(stripped, plains)
  if not plains or #stripped ~= #plains then return false end
  local shortened = false
  for i = 1, #stripped do
    local c = stripped[i]
    local p = plains[i] or ""
    if c ~= p then
      if c ~= "" and #c < #p and p:sub(1, #c) == c then
        shortened = true
      else
        return false
      end
    end
  end
  return shortened
end

local function match_annotation(text, ctokens)
  local list = by_text[text]
  if not list or #ctokens == 0 then return nil, false end
  local stripped = {}
  for i, tok in ipairs(ctokens) do
    stripped[i] = strip_tones(tok)
  end
  local plain = table.concat(stripped, " ")
  local matches = {}
  local abbr_matches = {}
  for _, e in ipairs(list) do
    if e.plain == plain then
      matches[#matches + 1] = e
    elseif #ctokens >= 2 and tokens_are_abbrev(stripped, e.plains) then
      abbr_matches[#abbr_matches + 1] = e
    end
  end
  local is_abbr = false
  if #matches == 0 and #abbr_matches > 0 then
    matches = abbr_matches
    is_abbr = true
  end
  if #matches == 0 then
    -- Bare-initial prefix group candidate (e.g. 八 under ㄅ): match first symbol.
    local first = stripped[1]
    if first and #ctokens == 1 and bare_symbols[first] then
      for _, e in ipairs(list) do
        if e.plain:sub(1, #first) == first then
          matches[#matches + 1] = e
        end
      end
    end
  end
  if #matches == 0 then return nil, false end

  local has_mark = false
  for _, tok in ipairs(ctokens) do
    if has_tone_mark(tok) then
      has_mark = true
      break
    end
  end
  local best, best_score = nil, -1
  for _, e in ipairs(matches) do
    local ok = true
    if has_mark and #e.tones == #ctokens then
      for i, tok in ipairs(ctokens) do
        if has_tone_mark(tok) and e.tones[i] ~= tok then
          ok = false
          break
        end
      end
    end
    if ok and (e.weight or 0) > best_score then
      best, best_score = e, (e.weight or 0)
    end
  end
  if not best then
    for _, e in ipairs(matches) do
      if (e.weight or 0) > best_score then
        best, best_score = e, (e.weight or 0)
      end
    end
  end
  return best and best.ann or nil, is_abbr
end

local function choose_annotation(text, ctokens)
  local ann = match_annotation(text, ctokens)
  return ann
end

local function is_abbreviated(text, ctokens)
  if not text then return false end
  if (utf8.len(text) or #text) < 2 then return false end
  local list = by_text[text]
  if not list or #ctokens == 0 then return false end
  local stripped = {}
  for i, tok in ipairs(ctokens) do
    stripped[i] = strip_tones(tok)
  end
  for _, e in ipairs(list) do
    if tokens_are_abbrev(stripped, e.plains) then
      return true
    end
  end
  return false
end

-- Detect sentence fallbacks that compose a multi-character word from its new
-- abbreviated dictionary entry (e.g. 你好+吁 from 你好→ㄋㄧ ㄏ). Those mixed
-- sentences would flood the fallback list and bypass F12 tone constraints;
-- original single-character prefix fallbacks are left untouched.
local function sentence_uses_word_abbrev(cand)
  local ok, sentence = pcall(function() return cand:to_sentence() end)
  if not ok or not sentence then return false end
  local ok2, entries = pcall(function() return sentence.entrys end)
  if not ok2 or not entries then return false end
  local raw_tokens = spelling_tokens(cand.comment or "")
  local raw_pos = 1
  for _, e in ipairs(entries) do
    local text = e.text or ""
    local n = utf8.len(text) or #text
    if n >= 2 and raw_pos + n - 1 <= #raw_tokens then
      local slice = {}
      for k = 0, n - 1 do slice[#slice + 1] = raw_tokens[raw_pos + k] end
      local _, is_abbr = match_annotation(text, slice)
      if is_abbr then return true end
    end
    raw_pos = raw_pos + n
  end
  return false
end

-- Highest-weight annotation for a whole word (used for sentence components).
local function best_word_tokens(text)
  local list = by_text[text]
  if not list then return nil end
  local best, best_score = nil, -1
  for _, e in ipairs(list) do
    if (e.weight or 0) > best_score then
      best, best_score = e, (e.weight or 0)
    end
  end
  return best and best.tokens or nil
end

-- Greedy longest-word annotation for candidates that have no dictionary comment
-- (notably user-dictionary learned phrases such as 没问题).
local function tokens_for_text(text)
  if not text or text == "" then return nil end
  local chars = {}
  for _, cp in utf8.codes(text) do
    chars[#chars + 1] = utf8.char(cp)
  end
  if #chars == 0 then return nil end
  local out = {}
  local i = 1
  while i <= #chars do
    local matched = nil
    local max_n = math.min(8, #chars - i + 1)
    for n = max_n, 1, -1 do
      local chunk = table.concat(chars, "", i, i + n - 1)
      local list = by_text[chunk]
      if list then
        local best, best_score = nil, -1
        for _, e in ipairs(list) do
          if #e.tokens == n and (e.weight or 0) > best_score then
            best, best_score = e, (e.weight or 0)
          end
        end
        if best then matched = best; break end
      end
    end
    if matched then
      for _, tok in ipairs(matched.tokens) do out[#out + 1] = tok end
      i = i + #matched.tokens
    else
      local single = best_word_tokens(chars[i])
      if single then
        for _, tok in ipairs(single) do out[#out + 1] = tok end
      end
      i = i + 1
    end
  end
  if #out == 0 then return nil end
  return out
end

local function annotate_sentence(cand)
  local ok, sentence = pcall(function() return cand:to_sentence() end)
  local tokens = {}
  -- Raw sentence comment from script_translator is the toneless Zhuyin spelling
  -- of the syllables actually chosen for the input (e.g. "ㄋㄧ ㄏㄠ ㄚ").
  -- Use it to pick the matching reading for polyphonic components.
  local raw_tokens = split_tokens(cand.comment or "")
  local raw_pos = 1
  if ok and sentence then
    local ok2, entries = pcall(function() return sentence.entrys end)
    if ok2 and entries then
      for _, e in ipairs(entries) do
        local text = e.text or ""
        local n = utf8.len(text) or #text
        local chunk = nil
        if n > 0 and raw_pos + n - 1 <= #raw_tokens then
          local slice = {}
          for k = 0, n - 1 do
            slice[#slice + 1] = raw_tokens[raw_pos + k]
          end
          raw_pos = raw_pos + n
          local ann = choose_annotation(text, slice)
          if ann then
            chunk = split_tokens(ann:match("^〔(.*)〕$") or ann)
          end
        end
        if not chunk then chunk = e.text and best_word_tokens(e.text) or nil end
        if chunk then
          for _, tok in ipairs(chunk) do
            tokens[#tokens + 1] = tok
          end
        else
          -- fall back to per-character annotations
          for _, cp in utf8.codes(text) do
            local ch = utf8.char(cp)
            local chtoks = best_word_tokens(ch)
            if chtoks and #chtoks == 1 then
              tokens[#tokens + 1] = chtoks[1]
            end
          end
        end
      end
    end
  end
  if #tokens == 0 then
    -- Last resort: annotate the candidate text character by character.
    for _, cp in utf8.codes(cand.text or "") do
      local ch = utf8.char(cp)
      local chtoks = best_word_tokens(ch)
      if chtoks and #chtoks == 1 then
        tokens[#tokens + 1] = chtoks[1]
      end
    end
  end
  if #tokens == 0 then return nil end
  return "〔" .. table.concat(tokens, " ") .. "〕"
end

-- ---------- learned multi-syllable phrases (sequential candidate-bar picks) ----------
local function learned_file_path()
  return rime_api.get_user_data_dir() .. "/lua/zhuyin_t9/learned_phrases.tsv"
end

local function sort_learned_list(list)
  table.sort(list, function(a, b)
    if a.count == b.count then return a.text < b.text end
    return a.count > b.count
  end)
end

local function load_learned_file()
  learned_loaded = true
  learned = {}
  local f = io.open(learned_file_path(), "r")
  if not f then return end
  for line in f:lines() do
    line = line:gsub("\r$", "")
    if line ~= "" and line:sub(1, 1) ~= "#" then
      local code, text, plain, ann, cnt = line:match("^([^\t]+)\t([^\t]+)\t([^\t]+)\t([^\t]+)\t([^\t]+)$")
      if code then
        local list = learned[code]
        if not list then list = {}; learned[code] = list end
        local count = tonumber(cnt) or 1
        list[#list + 1] = {
          code = code,
          text = text,
          plain = plain,
          ann = ann,
          count = count,
        }
      end
    end
  end
  f:close()
  for _, list in pairs(learned) do
    sort_learned_list(list)
  end
end

local function save_learned_file()
  local codes = {}
  for code in pairs(learned) do codes[#codes + 1] = code end
  table.sort(codes)
  local lines = { "# code\ttext\tplain\tann\tcount" }
  for _, code in ipairs(codes) do
    local list = learned[code]
    sort_learned_list(list)
    for _, e in ipairs(list) do
      lines[#lines + 1] = table.concat({ e.code, e.text, e.plain, e.ann, tostring(e.count) }, "\t")
    end
  end
  local f = io.open(learned_file_path(), "w")
  if f then
    f:write(table.concat(lines, "\n") .. "\n")
    f:close()
  else
    log.error("zhuyin_t9: cannot write learned phrases file")
  end
end

local function visible_digits(s)
  return (s or ""):gsub("[^0-9]", "")
end

local function visible_code(s)
  s = (s or ""):gsub("\226\128\139", "")
  return (s:gsub("[^0-9!@#$]", ""))
end

local function record_learned(code, text, plain, ann)
  if not code or code == "" or not text or text == "" then return end
  local list = learned[code]
  if not list then list = {}; learned[code] = list end
  for _, e in ipairs(list) do
    if e.text == text then
      e.count = e.count + 1
      if plain and plain ~= "" then e.plain = plain end
      if ann and ann ~= "" then e.ann = ann end
      save_learned_file()
      return
    end
  end
  list[#list + 1] = {
    code = code,
    text = text,
    plain = plain or "",
    ann = ann or ("〔" .. (plain or text) .. "〕"),
    count = 1,
  }
  sort_learned_list(list)
  save_learned_file()
end

local last_raw_input = nil
local last_active_start = nil
local restore_pending = nil
local notifier_connected = false
local ZWSP = "\226\128\139"
local SINGLE_HINT = {
  ["1"] = "ㄚ", ["2"] = "ㄧ", ["3"] = "ㄦ", ["4"] = "ㄛ", ["5"] = "ㄨ",
  ["6"] = "ㄣ", ["7"] = "ㄝ", ["8"] = "ㄩ", ["9"] = "ㄥ", ["0"] = "ㄖ",
}

local function strip_annotation_tones(ann)
  local s = ann or ""
  s = s:match("^〔(.*)〕$") or s
  for _, mark in ipairs(TONE_MARKS) do
    s = s:gsub(mark, "")
  end
  return (s:gsub("^%s+", ""):gsub("%s+$", ""))
end

local function single_key_hint(raw_input)
  local s = raw_input:gsub(ZWSP, ""):gsub("[!@#$]", "")
  if #s == 1 and s:match("^%d$") then
    return SINGLE_HINT[s]
  end
  return nil
end

local function candidate_meta(text, dtype, raw_comment)
  if not text or raw_comment == "" then return nil end
  local ctokens = spelling_tokens(raw_comment)
  local plain = plain_spelling(raw_comment)
  local ann = nil
  if dtype ~= "Sentence" and #ctokens > 0 then
    ann = match_annotation(text, ctokens)
  end
  if (not ann or ann == "") and dtype ~= "Sentence" then
    local fallback = tokens_for_text(text)
    if fallback then
      ann = "〔" .. table.concat(fallback, " ") .. "〕"
      if plain == "" then plain = strip_annotation_tones(table.concat(fallback, " ")) end
    end
  end
  if plain == "" then return nil end
  return { plain = plain, ann = ann or ("〔" .. plain .. "〕") }
end

local function apply_candidate_display(cand, dtype, raw_comment, show_comments, hint)
  local ann = nil
  local abbr = false
  if dtype == "Sentence" then
    ann = annotate_sentence(cand)
  elseif raw_comment ~= "" then
    local ctokens = spelling_tokens(raw_comment)
    if #ctokens > 0 then
      ann, abbr = match_annotation(cand.text, ctokens)
    end
  end
  if ann then
    if show_comments then cand.comment = ann else cand.comment = "" end
    if hint then
      cand.preedit = hint
    elseif abbr then
      -- Show the abbreviated spelling actually matched (e.g. ㄓㄣ ㄉ).
      cand.preedit = plain_spelling(raw_comment)
    else
      cand.preedit = strip_annotation_tones(ann)
    end
  else
    if not show_comments then cand.comment = "" end
    if hint then
      cand.preedit = hint
    else
      local fallback = tokens_for_text(cand.text)
      if fallback then
        cand.preedit = strip_annotation_tones(table.concat(fallback, " "))
      elseif cand.text and cand.text ~= "" then
        cand.preedit = cand.text
      end
    end
  end
end

local function canonical_commit_text(c, commit_text)
  if not c then return commit_text end
  local ok, cand = pcall(function() return c:get_selected_candidate() end)
  if ok and cand then
    local ok2, genuine = pcall(function()
      if cand.get_genuine then return cand:get_genuine() end
      return cand
    end)
    if ok2 and genuine and genuine.text and genuine.text ~= "" then
      return genuine.text
    end
  end
  return commit_text
end

local function handle_commit(c)
  if not c then return end
  local commit_text = ""
  local ok, t = pcall(function() return c:get_commit_text() end)
  if ok and t then commit_text = t end
  if commit_text == "" then return end
  local canonical_text = canonical_commit_text(c, commit_text)
  local raw_in = c.input or ""
  local cur_digits = visible_digits(raw_in)
  local cur_code = visible_code(raw_in)
  local rem_digits = restore_pending and visible_digits(restore_pending) or ""

  if pending_learn then
    if cur_digits == pending_learn.remaining_digits then
      local meta = last_tab_meta[canonical_text]
      if meta then
        pending_learn.parts[#pending_learn.parts + 1] = {
          text = canonical_text,
          plain = meta.plain,
          ann = meta.ann,
        }
        if rem_digits == "" then
          local full_text = ""
          local plains = {}
          local ann_tokens = {}
          for _, p in ipairs(pending_learn.parts) do
            full_text = full_text .. p.text
            if p.plain and p.plain ~= "" then plains[#plains + 1] = p.plain end
            local inner = (p.ann or ""):match("^〔(.*)〕$") or (p.ann or "")
            if inner ~= "" then ann_tokens[#ann_tokens + 1] = inner end
          end
          local plain = table.concat(plains, " ")
          local ann = "〔" .. table.concat(ann_tokens, " ") .. "〕"
          record_learned(pending_learn.code, full_text, plain, ann)
          pending_learn = nil
          return
        else
          pending_learn.remaining_digits = rem_digits
          return
        end
      end
    end
    pending_learn = nil
  end

  if rem_digits ~= "" then
    local meta = last_tab_meta[canonical_text]
    if meta then
      pending_learn = {
        code = cur_code,
        remaining_digits = rem_digits,
        parts = { { text = canonical_text, plain = meta.plain, ann = meta.ann } },
      }
    end
    return
  end

  -- Normal selection of a learned phrase from the full candidate list.
  local list = learned[cur_code]
  if list then
    for _, e in ipairs(list) do
      if e.text == canonical_text then
        e.count = e.count + 1
        save_learned_file()
        break
      end
    end
  end
end

function M.init(env)
  if hant_connected then return end
  local ctx = env.engine.context
  hant_connected = true
  sync_hant_option(ctx)
  if ctx.option_update_notifier then
    ctx.option_update_notifier:connect(function(c, name)
      if name == "zh_hans" or name == "zh_hant" then
        -- An option refresh re-runs the filter with the same input; it is
        -- not a candidate-bar tab click, so reset tab-mode detection.
        last_raw_input = nil
        if name == "zh_hans" then
          sync_hant_option(c)
        end
      end
    end)
  end
end

function M.func(input, env)
  load_data()
  if not learned_loaded then load_learned_file() end
  local ctx = env.engine.context
  if not notifier_connected and ctx.select_notifier then
    notifier_connected = true
    ctx.select_notifier:connect(function(c)
      if restore_pending and c then
        local rem = restore_pending
        restore_pending = nil
        -- The tab-mode candidate is intentionally full-length for a clean
        -- preedit; after it commits, continue composing the unconsumed suffix.
        c.input = rem
      end
    end)
    if ctx.commit_notifier then
      commit_connected = true
      ctx.commit_notifier:connect(handle_commit)
    end
  end
  local raw_input = ctx.input or ""
  local raw_len = #raw_input
  if pending_learn then
    if raw_len == 0 then
      pending_learn = nil
    else
      local rd = visible_digits(raw_input)
      local rc = visible_code(raw_input)
      if rd ~= pending_learn.remaining_digits and rc ~= pending_learn.code then
        pending_learn = nil
      end
    end
  end
  local active_start = 0
  local okc, comp = pcall(function() return ctx.composition end)
  if okc and comp then
    local okb, back = pcall(function() return comp:back() end)
    if okb and back and back.start then active_start = back.start end
  end
  local show_comments = ctx:get_option("zhuyin_comments")
  local hint = single_key_hint(raw_input)

  -- A new key/selection changes either the raw input or the active segment
  -- start. When the same input and active segment are filtered again, the only
  -- trigger is a native candidate-bar tab click (select_tab adds a constraint).
  local tab_mode = raw_len > 0 and raw_input == last_raw_input and active_start == last_active_start
  last_raw_input = raw_input
  last_active_start = active_start
  if not tab_mode or raw_len == 0 then restore_pending = nil end

  if not tab_mode then
    -- Full-input recommendation mode: only candidates covering the remaining
    -- active input, so no loose single-symbol prefix noise is mixed into the
    -- initial recommendation list.
    last_tab_meta = {}
    local root_items = {}
    for cand in input:iter() do
      local dtype = cand.get_dynamic_type and cand:get_dynamic_type() or ""
      local drop = false
      local raw_comment = cand.comment or ""
      local cand_end = cand._end or raw_len
      local cand_start = cand._start or active_start
      local partial = raw_len > 0 and (cand_end < raw_len or cand_start > active_start)
      if dtype == "Sentence" then
        if partial then drop = true end
      elseif raw_comment ~= "" then
        if partial then drop = true end
      end
      if not drop and dtype == "Sentence" and raw_comment ~= "" then
        if sentence_uses_word_abbrev(cand) then
          drop = true
        end
      end
      if not drop then
        if dtype ~= "Sentence" then
          local meta = candidate_meta(cand.text, dtype, raw_comment)
          if meta then last_tab_meta[cand.text] = meta end
        end
        local ctokens = spelling_tokens(raw_comment)
        local abbr = false
        if dtype ~= "Sentence" and raw_comment ~= "" then
          abbr = is_abbreviated(cand.text, ctokens)
        end
        local w = 0
        local okw, wv = pcall(function()
          local ph = (cand.to_phrase and cand:to_phrase()) or nil
          if ph then return ph.weight end
          return cand.quality
        end)
        if okw and type(wv) == "number" then w = wv end
        root_items[#root_items + 1] = {
          cand = cand,
          dtype = dtype,
          raw_comment = raw_comment,
          abbr = abbr,
          weight = w,
          order = #root_items + 1,
        }
      end
    end

    -- Learned phrases (taught by sequential candidate-bar picks such as
    -- 403 -> 头 + 儿 -> 头儿) are treated as supplementary candidates:
    -- they can rise to at most position 3, behind the top two exact matches.
    local learn_code = visible_code(raw_input)
    local learn_list = learned[learn_code]
    if learn_list then
      local found = {}
      for _, it in ipairs(root_items) do
        if it.dtype ~= "Sentence" then
          for _, e in ipairs(learn_list) do
            if it.cand.text == e.text then
              found[e.text] = true
              it.learned = true
              it.learned_count = e.count
              it.learned_meta = e
              it.weight = LEARNED_WEIGHT + e.count
              break
            end
          end
        end
      end
      for _, e in ipairs(learn_list) do
        if not found[e.text] then
          local cand = Candidate("learned_phrase", active_start, raw_len, e.text, e.ann)
          if cand then
            cand.preedit = e.plain
            last_tab_meta[e.text] = { plain = e.plain, ann = e.ann }
            root_items[#root_items + 1] = {
              cand = cand,
              dtype = "learned_phrase",
              raw_comment = "",
              abbr = false,
              learned = true,
              learned_meta = e,
              weight = LEARNED_WEIGHT + e.count,
              order = #root_items + 1,
            }
          end
        end
      end
    end

    -- Ranking policy:
    --   * exact dictionary/word matches keep their original Rime priority;
    --   * when at least two exact matches exist, the top two exact matches stay
    --     fixed at positions 1-2;
    --   * abbreviated matches are sorted together with the remaining exact
    --     matches from position 3 onward by effective weight (dictionary
    --     weight + user-dictionary habit weight already baked into Phrase
    --     weight by librime); thus an abbreviation cannot enter the top two,
    --     but can rise as high as position 3 with habitual use;
    --   * with fewer than two exact matches, the abbreviation can take
    --     position 1 directly;
    --   * sentence/fallback candidates keep their original relative order and
    --     are only shown after word candidates.
    local exact = {}
    local abbr = {}
    local sentences = {}
    local learned_items = {}
    for _, it in ipairs(root_items) do
      if it.learned then
        learned_items[#learned_items + 1] = it
      elseif it.dtype == "Sentence" then
        sentences[#sentences + 1] = it
      elseif it.abbr then
        abbr[#abbr + 1] = it
      elseif it.raw_comment ~= "" then
        exact[#exact + 1] = it
      else
        sentences[#sentences + 1] = it
      end
    end
    local words = {}
    local pool = {}
    if #exact >= 2 then
      words[#words + 1] = exact[1]
      words[#words + 1] = exact[2]
      for i = 3, #exact do pool[#pool + 1] = exact[i] end
    else
      for _, it in ipairs(exact) do pool[#pool + 1] = it end
    end
    for _, it in ipairs(abbr) do pool[#pool + 1] = it end
    table.sort(pool, function(a, b)
      if a.weight == b.weight then return a.order < b.order end
      return a.weight > b.weight
    end)
    for _, it in ipairs(pool) do words[#words + 1] = it end

    -- Learned phrases climb with repeated selection: count 1 -> position 3,
    -- count 2 -> position 2, count >= 3 -> position 1. Multiple learned
    -- phrases for the same input are ordered by count (descending).
    local ordered = {}
    if #learned_items > 0 then
      table.sort(learned_items, function(a, b)
        local ca = (a.learned_meta and a.learned_meta.count) or 1
        local cb = (b.learned_meta and b.learned_meta.count) or 1
        if ca == cb then return (a.order or 0) < (b.order or 0) end
        return ca > cb
      end)
      local groups = { [0] = {}, [1] = {}, [2] = {} }
      for _, it in ipairs(learned_items) do
        local c = (it.learned_meta and it.learned_meta.count) or 1
        local target = 2
        if c >= 3 then target = 0 elseif c == 2 then target = 1 end
        groups[target][#groups[target] + 1] = it
      end
      local max_pos = math.max(#words, 2)
      for p = 0, max_pos do
        local g = groups[p]
        if g then
          for _, it in ipairs(g) do ordered[#ordered + 1] = it end
        end
        if words[p + 1] then ordered[#ordered + 1] = words[p + 1] end
      end
    else
      for _, it in ipairs(words) do ordered[#ordered + 1] = it end
    end
    for _, it in ipairs(sentences) do ordered[#ordered + 1] = it end
    for _, it in ipairs(ordered) do
      if it.dtype == "learned_phrase" and it.learned_meta then
        if show_comments then it.cand.comment = it.learned_meta.ann else it.cand.comment = "" end
        it.cand.preedit = it.learned_meta.plain
      else
        apply_candidate_display(it.cand, it.dtype, it.raw_comment, show_comments, hint)
      end
      yield(it.cand)
    end
    return
  end

  -- Candidate-bar drill-down mode: show only candidates for the selected
  -- syllable (the smallest consumed end position among constrained candidates),
  -- e.g. tap ㄉㄚ -> 大 打 答 达 搭 ... (single-syllable choices), not full phrases.
  last_tab_meta = {}
  local items = {}
  for cand in input:iter() do
    local dtype = cand.get_dynamic_type and cand:get_dynamic_type() or ""
    local raw_comment = cand.comment or ""
    local cand_end = cand._end or raw_len
    local cand_start = cand._start or active_start
    items[#items + 1] = {
      cand = cand,
      dtype = dtype,
      comment = raw_comment,
      cand_end = cand_end,
      cand_start = cand_start,
    }
  end
  local min_end = nil
  for _, it in ipairs(items) do
    if it.dtype ~= "Sentence" and it.comment ~= "" and it.cand_start == active_start then
      if min_end == nil or it.cand_end < min_end then
        min_end = it.cand_end
      end
    end
  end
  if min_end == nil then min_end = raw_len end
  if min_end < raw_len then
    restore_pending = raw_input:sub(min_end + 1)
  end
  for _, it in ipairs(items) do
    local drop = false
    if it.dtype == "Sentence" then
      -- Keep sentence fallback only if there is no shorter syllable candidate.
      if min_end < raw_len or it.cand_end < raw_len or it.cand_start ~= active_start then
        drop = true
      end
    elseif it.comment ~= "" then
      if it.cand_start ~= active_start or it.cand_end ~= min_end then
        drop = true
      end
    else
      drop = true
    end
    if not drop then
      if it.dtype ~= "Sentence" then
        local meta = candidate_meta(it.cand.text, it.dtype, it.comment)
        if meta then last_tab_meta[it.cand.text] = meta end
      end
      apply_candidate_display(it.cand, it.dtype, it.comment, show_comments, hint)
      if min_end < raw_len then
        -- Suppress the raw unconsumed suffix in the preedit. The select
        -- notifier above restores it as a new composition after commit.
        it.cand._end = raw_len
      end
      yield(it.cand)
    end
  end
end

return M
