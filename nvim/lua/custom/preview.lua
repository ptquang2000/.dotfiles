local platform = require("custom.platform")

-- Both plugins read these globals when they load, which is after init.lua.
vim.g.preview = {
  typst = {
    open = platform.preview_open,
  },
}

-- On when a file opens; <F5> toggles it. A buffer with no file (an LSP hover, a picker) stays as it is.
vim.g.render_markdown_config = {
  enabled = true,
  ignore = function(buf)
    return vim.bo[buf].buftype ~= ""
  end,
  -- Keep the cursor line rendered too: the plugin's own marks, then the syntax that Neovim conceals.
  anti_conceal = { enabled = false },
  win_options = { concealcursor = { rendered = "nc" } },
}

local group = vim.api.nvim_create_augroup("custom-preview", { clear = true })

vim.api.nvim_create_autocmd("FileType", {
  group = group,
  pattern = "typst",
  callback = function(args)
    vim.keymap.set("n", "<F5>", "<Plug>(preview-toggle)", {
      buffer = args.buf,
      desc = "[F5] Toggle Typst preview",
    })
  end,
})

-- The keys of the fugitive status window, in a Markdown buffer while its preview is on. Its g keys start
-- with m here, so that gO stays the table of contents of Neovim:
--   =  >  <        toggle, open, close the fold (also on the line above it, and in visual mode)
--   )  (           next, previous item or heading
--   <CR>  o  mO  O open the path on the line: here, split, vertical split, tab. <CR> also opens a fold or a link
--   mq             close the buffer
--   m?             show these keys

-- The line whose fold belongs to `l`: with indent folds, a list item is the line above its fold.
local function fold_line(l)
  if vim.fn.foldlevel(l) == 0 and vim.fn.foldlevel(l + 1) > 0 then
    return l + 1
  end
  return vim.fn.foldlevel(l) > 0 and l or nil
end

local function fold(action, first, last)
  -- Indented text (a wrapped line) is a fold in the fold of its item: close and open them as one.
  local indent = vim.wo.foldmethod == "indent"
  local l = first
  while l <= last do
    local at = fold_line(l)
    if at then
      local closed = vim.fn.foldclosed(at) ~= -1
      if not closed then
        vim.cmd(at .. "foldclose" .. (indent and "!" or ""))
      end
      local start, stop = vim.fn.foldclosed(at), vim.fn.foldclosedend(at)
      if action == "open" or (action == "toggle" and closed) then
        vim.cmd(at .. "foldopen!")
      elseif first == last then
        vim.api.nvim_win_set_cursor(0, { indent and math.max(start - 1, 1) or start, 0 })
      end
      l = math.max(stop, l)
    end
    l = l + 1
  end
end

local function item(step)
  for _ = 1, vim.v.count1 do
    local l = vim.fn.line(".") + step
    while l >= 1 and l <= vim.fn.line("$") do
      local closed = vim.fn.foldclosed(l)
      if (closed == -1 or closed == l) and vim.fn.getline(l):match("^[-*+#]+ ") then
        vim.api.nvim_win_set_cursor(0, { l, 0 })
        break
      end
      l = l + step
    end
  end
end

-- Run `keys` on the path under the cursor, else on the last word of the line, so that any place on the line is good.
local function open_path(keys)
  if vim.fn.findfile(vim.fn.expand("<cfile>")) == "" then
    vim.fn.cursor(0, vim.fn.col("$"))
    vim.fn.search([[\%(^\|\s\)\zs\S\+$]], "bc", vim.fn.line("."))
  end
  return pcall(vim.cmd, "normal! " .. vim.keycode(keys))
end

local function open_in(keys)
  return function()
    if not open_path(keys) then
      vim.notify("No file on this line", vim.log.levels.WARN)
    end
  end
end

local function enter()
  local l = vim.fn.line(".")
  local target = vim.fn.expand("<cfile>")
  if vim.fn.foldclosed(l) ~= -1 then
    fold("open", l, l)
  elseif target:match("^https?://") then
    vim.ui.open(target)
  elseif not open_path("gF") then
    fold("toggle", l, l)
  end
end

local preview_keys = {
  { "n", ")", function() item(1) end, "Next item" },
  { "n", "(", function() item(-1) end, "Previous item" },
  { "n", "<CR>", enter, "Open the path, link or fold" },
  { "n", "o", open_in("<C-w>F"), "Open the path in a split" },
  { "n", "mO", open_in("<C-w>F<C-w>L"), "Open the path in a vertical split" },
  { "n", "O", open_in("<C-w>gF"), "Open the path in a tab" },
  { "n", "mq", "<cmd>bdelete<CR>", "Close" },
}
for _, f in ipairs({ { "=", "toggle" }, { ">", "open" }, { "<", "close" } }) do
  local key, action = f[1], f[2]
  table.insert(preview_keys, {
    { "n", "x" },
    key,
    function()
      local a, b = vim.fn.line("v"), vim.fn.line(".")
      if vim.fn.mode() ~= "n" then
        vim.api.nvim_feedkeys(vim.keycode("<Esc>"), "nx", false)
      end
      fold(action, math.min(a, b), math.max(a, b))
    end,
    "Fold: " .. action,
  })
end

-- The window closes when the cursor moves.
local function show_keys()
  local lines = {}
  for _, k in ipairs(preview_keys) do
    table.insert(lines, ("%-5s %s"):format(k[2], k[4]))
  end
  table.insert(lines, "gO    Table of contents")
  table.insert(lines, "<F5>  Toggle the preview")
  vim.lsp.util.open_floating_preview(lines, "", { border = "rounded", title = " Preview keys ", focusable = false })
end
table.insert(preview_keys, { "n", "m?", show_keys, "Show these keys" })

-- A file with no folds of its own folds at its headings, all open.
local function set_folds()
  if vim.b.markdown_preview and vim.wo.foldmethod == "manual" then
    vim.wo[0][0].foldmethod = "expr"
    vim.wo[0][0].foldexpr = "v:lua.vim.treesitter.foldexpr()"
    vim.wo[0][0].foldlevel = 99
  end
end

local function set_keys(buf, on)
  if on == (vim.b[buf].markdown_preview or false) then
    return
  end
  vim.b[buf].markdown_preview = on
  for _, k in ipairs(preview_keys) do
    if on then
      vim.keymap.set(k[1], k[2], k[3], { buffer = buf, nowait = true, desc = "[Preview] " .. k[4] })
    else
      vim.keymap.del(k[1], k[2], { buffer = buf })
    end
  end
end

local function toggle_markdown()
  local on = not vim.b.markdown_preview
  vim.cmd("RenderMarkdown " .. (on and "buf_enable" or "buf_disable"))
  set_keys(0, on)
  set_folds()
end

vim.api.nvim_create_autocmd("FileType", {
  group = group,
  pattern = "markdown",
  callback = function(args)
    if vim.bo[args.buf].buftype ~= "" then
      return
    end
    vim.keymap.set("n", "<F5>", toggle_markdown, {
      buffer = args.buf,
      desc = "[F5] Toggle Markdown preview",
    })
    -- Only the first time: a reload (:e) keeps the choice of <F5>.
    if vim.b[args.buf].markdown_preview == nil then
      set_keys(args.buf, true)
    end
  end,
})

-- After the modeline, which can set the folds of the file.
vim.api.nvim_create_autocmd("BufWinEnter", { group = group, callback = set_folds })
