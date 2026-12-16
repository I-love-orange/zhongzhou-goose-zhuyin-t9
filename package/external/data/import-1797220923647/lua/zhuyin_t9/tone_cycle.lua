local M = {}
local cycle = { ["!"] = "@", ["@"] = "#", ["#"] = "$", ["$"] = "!" }
local digits = {}
for i = 0, 9 do digits[tostring(i)] = true end
local SEP = "​"

local function set_input(ctx, s)
  ctx.input = s
  ctx.caret_pos = #s
end

local function append_digit(ctx, d)
  local input = ctx.input or ""
  set_input(ctx, input .. d .. SEP)
end

local function visible_input(s)
  s = s:gsub(SEP, "")
  s = s:gsub("!", "ˉ"):gsub("@", "ˊ"):gsub("#", "ˇ"):gsub("%$", "ˋ")
  return s
end

function M.func(key, env)
  if key:release() then return 2 end
  local repr = key:repr()
  local ctx = env.engine.context
  if ctx:get_option("ascii_mode") then return 2 end

  if repr == "Return" or repr == "KP_Enter" or repr == "return" then
    if ctx:is_composing() then
      local okm, has_menu = pcall(function() return ctx:has_menu() end)
      if okm and has_menu then
        -- Return takes the first/highlighted candidate, as requested.
        ctx:commit()
      else
        -- No candidate: commit the visible input without internal symbols.
        local text = visible_input(ctx.input or "")
        ctx:clear()
        env.engine:commit_text(text)
      end
      return 1
    end
    return 2
  end

  if repr == "F12" then
    if not ctx:is_composing() then return 1 end
    local input = ctx.input or ""
    if #input == 0 then return 1 end
    local base, trailing = input, ""
    if #input >= #SEP and input:sub(-#SEP) == SEP then
      base = input:sub(1, -#SEP - 1)
      trailing = SEP
    end
    local last = base:sub(-1)
    local next_tone = cycle[last]
    if next_tone then
      base = base:sub(1, -2) .. next_tone
    else
      base = base .. "!"
    end
    set_input(ctx, base .. trailing)
    return 1
  end

  if digits[repr] then
    append_digit(ctx, repr)
    return 1
  end

  if repr == "semicolon" or repr == ";" then
    append_digit(ctx, "0")
    return 1
  end

  if repr == "BackSpace" then
    if ctx:is_composing() then
      local s = ctx.input or ""
      if #s >= #SEP and s:sub(-#SEP) == SEP then s = s:sub(1, -#SEP - 1) end
      if s:sub(-1):match("[!@#$]") then s = s:sub(1, -2) end
      if #s > 0 then s = s:sub(1, -2) end
      set_input(ctx, s)
      return 1
    end
    return 2
  end

  return 2
end

return M
