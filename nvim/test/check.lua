-- Run from nvim with:
--   $env:TEST_OS="win32"; nvim --headless -u NONE -i NONE --cmd "lua dofile('test/check.lua')" +q
-- Stubs keep startup offline; assertions check the config that the OS loads.

local target_os = assert(os.getenv("TEST_OS"), "set TEST_OS to win32, linux or mac")
assert(target_os == "win32" or target_os == "linux" or target_os == "mac", "bad TEST_OS")

vim.opt.runtimepath:prepend(vim.fn.getcwd() .. "/lua")
package.path = "./lua/?.lua;./lua/?/init.lua;" .. package.path

local function stub(name, tbl)
  package.preload[name] = function()
    return tbl
  end
end

local function noop() end

stub("mason", { setup = noop })
stub("mason-lspconfig", { setup = noop })
stub("blink.cmp", {
  build = function()
    return { pwait = noop }
  end,
  get_lsp_capabilities = function()
    return {}
  end,
  setup = noop,
})
local oil_opens = {}
stub("oil", {
  setup = noop,
  open = function(path)
    table.insert(oil_opens, path)
  end,
  get_current_dir = function()
    return vim.o.filetype == "oil" and vim.g.test_oil_dir or nil
  end,
  get_cursor_entry = function()
    return { name = "init.lua", type = "file" }
  end,
})
stub("nvim-treesitter", { setup = noop, install = noop })
stub("harpoon", {
  setup = noop,
  list = function()
    return { add = noop, select = noop }
  end,
  ui = { toggle_quick_menu = noop },
})
stub("msvc", { setup = noop })
stub("telescope", { setup = noop, load_extension = noop })
stub("telescope.builtin", {
  buffers = noop,
  find_files = noop,
  help_tags = noop,
  lsp_references = noop,
  grep_string = noop,
  current_buffer_fuzzy_find = noop,
  keymaps = noop,
  git_branches = noop,
})
stub("telescope.pickers", { new = function() return { find = noop } end })
local multigrep_finder
stub("telescope.finders", {
  new_async_job = function(opts)
    multigrep_finder = opts
    return opts
  end,
})
stub("telescope.make_entry", { gen_from_vimgrep = noop })
stub("telescope.config", { values = { grep_previewer = noop } })
stub("telescope.sorters", { empty = noop })

local maps = {}
local jobstarts = {}
local format_calls = {}
local autocmds = {}
local lsp_configs = {}

local orig_keymap_set = vim.keymap.set
vim.keymap.set = function(mode, lhs, rhs, opts)
  local modes = type(mode) == "table" and mode or { mode }
  for _, m in ipairs(modes) do
    table.insert(maps, { mode = m, lhs = lhs, rhs = rhs, desc = opts and opts.desc })
  end
  return orig_keymap_set(mode, lhs, rhs, opts)
end

local orig_create_autocmd = vim.api.nvim_create_autocmd
vim.api.nvim_create_autocmd = function(event, opts)
  table.insert(autocmds, { event = event, opts = opts })
  return orig_create_autocmd(event, opts)
end

local orig_lsp_config = vim.lsp.config
vim.lsp.config = setmetatable({}, {
  __call = function(_, name, cfg)
    lsp_configs[name] = cfg
    orig_lsp_config(name, cfg)
  end,
  __index = function(_, key)
    return orig_lsp_config[key]
  end,
  __newindex = function(_, key, value)
    lsp_configs[key] = value
    orig_lsp_config[key] = value
  end,
})

vim.pack.add = noop
vim.system = function()
  return { wait = function()
    return { code = 0, stdout = "", stderr = "" }
  end }
end
local orig_stdpath = vim.fn.stdpath
vim.fn.stdpath = function(what)
  if what == "data" then
    return "./test/data"
  end
  return orig_stdpath(what)
end
vim.cmd.colorscheme = noop
vim.fn.FugitiveExtractGitDir = function()
  return ""
end
vim.fn.has = function(feature)
  return (feature == target_os or feature == "win32" and target_os == "win32") and 1 or 0
end
vim.fn.jobstart = function(cmd)
  table.insert(jobstarts, cmd)
  return 1
end
vim.lsp.buf.format = function(opts)
  table.insert(format_calls, opts)
end
local orig_get_clients = vim.lsp.get_clients
vim.lsp.get_clients = function()
  return { vim.lsp.get_clients___client }
end

local function fail(msg)
  error(("check [%s]: %s"):format(target_os, msg), 2)
end

local function eq(actual, expected, label)
  if actual ~= expected then
    fail(("%s: got %s, expected %s"):format(label, tostring(actual), tostring(expected)))
  end
end

local function find_map(mode, lhs)
  for i = #maps, 1, -1 do
    local m = maps[i]
    if m.mode == mode and m.lhs == lhs then
      return m
    end
  end
  fail("missing map " .. mode .. " " .. lhs)
end

-- Load config under the simulated OS.
local baseline_shell = vim.o.shell
dofile("init.lua")

-- No mode/lhs pair may be mapped twice.
local seen = {}
for _, m in ipairs(maps) do
  local key = m.mode .. "|" .. m.lhs
  if seen[key] then
    fail("duplicate map " .. key)
  end
  seen[key] = true
end

-- Core keymaps and directories.
eq(vim.g.mapleader, " ", "mapleader")
eq(vim.o.number, true, "number")
eq(vim.o.relativenumber, true, "relativenumber")
eq(vim.o.tabstop, 2, "tabstop")
eq(find_map("n", "<leader>ff").desc, "Telescope: [F]ind [F]iles", "telescope desc")
eq(find_map("n", "<leader>a").desc, "Harpoon: [A]dd", "harpoon desc")
eq(find_map("n", "<C-k>").desc, "Harpoon: Select 2", "harpoon select 2 desc")
find_map("n", "<leader>fg")
find_map("n", "<leader>gd")
find_map("n", "<leader>gg")

-- The git maps read the file under the cursor through custom.oil.
eq(require("custom.oil").get_cursor_entry().name, "init.lua", "oil cursor entry")

-- Explorer opens the parent of the oil directory or the current directory.
local explorer = find_map("n", "<leader>e")
vim.g.test_oil_dir = vim.fn.getcwd() .. "/child"
vim.o.filetype = "oil"
explorer.rhs()
vim.o.filetype = ""
explorer.rhs()
eq(#oil_opens, 2, "oil open calls")
eq(vim.fs.normalize(oil_opens[1]), vim.fs.normalize(vim.fn.getcwd()), "oil parent dir")
eq(
  vim.fs.normalize(oil_opens[2]),
  vim.fs.normalize(vim.fn.fnamemodify(vim.fn.getcwd(), ":h")),
  "fallback parent dir"
)

-- Multigrep builds an rg command from the prompt.
find_map("n", "<leader>fg").rhs({})
eq(multigrep_finder.command_generator(""), nil, "empty multigrep prompt")
local rg = multigrep_finder.command_generator("foo, *.lua")
eq(rg[1], "rg", "multigrep binary")
eq(rg[2], "--regexp", "multigrep regexp flag")
eq(rg[3], "foo", "multigrep pattern")
eq(rg[4], "--glob", "multigrep glob flag")
eq(rg[5], "*.lua", "multigrep glob")
eq(rg[#rg], "--no-ignore", "multigrep last flag")

-- Sessionizer popup chooses the platform command.
local popup = find_map("n", "<C-f>")
if target_os == "win32" then
  eq(popup.desc, "Open psmux sessionizer", "popup desc")
  popup.rhs()
  eq(jobstarts[1][1], "psmux", "popup binary")
  eq(jobstarts[1][4], "80%", "popup width")
  eq(jobstarts[1][6], "70%", "popup height")
  eq(jobstarts[1][8], "pwsh", "popup shell")
else
  eq(popup.desc, "Open tmux sessionizer", "popup desc")
  popup.rhs()
  eq(jobstarts[1][1], "tmux", "popup binary")
  eq(jobstarts[1][4], "80%", "popup width")
  eq(jobstarts[1][6], "70%", "popup height")
end

-- Platform-specific options and plugins.
if target_os == "win32" then
  eq(vim.o.shell, "pwsh.exe", "shell")
  find_map("n", "<leader>m")
  find_map("n", "<leader>ma")
  find_map("n", "<leader>ml")
  find_map("n", "<leader>mx")
else
  eq(vim.o.shell, baseline_shell, "shell")
  local _, err = pcall(find_map, "n", "<leader>m")
  if not err then
    fail("msvc keymap loaded on non-Windows")
  end
end

-- The viewer of the Typst preview.
local viewer = vim.g.preview.typst.open
if target_os == "mac" then
  eq(table.concat(viewer, " "), "open -g -a Skim", "preview viewer")
else
  eq(viewer[1], "sioyek", "preview viewer")
end

-- clangd configuration on platforms that need a query driver.
if target_os == "win32" or target_os == "mac" then
  local cmd = lsp_configs.clangd and lsp_configs.clangd.cmd
  if not cmd then
    fail("missing clangd config")
  end
  eq(cmd[1], "clangd", "clangd cmd")
  local found = false
  for _, arg in ipairs(cmd) do
    if vim.startswith(arg, "--query-driver=") then
      found = true
      if target_os == "win32" then
        if not arg:find("cl%.exe") then
          fail("Windows clangd query driver does not target cl.exe")
        end
      elseif not arg:find("/usr/bin/clang") then
        fail("macOS clangd query driver does not target Apple clang")
      end
    end
  end
  if not found then
    fail("missing --query-driver")
  end
end

-- Format on save: exactly one LspAttach handler writes on BufWritePre.
local attach_count = 0
local bufwrite_count = 0
for _, ac in ipairs(autocmds) do
  if ac.event == "LspAttach" then
    attach_count = attach_count + 1
  elseif ac.event == "BufWritePre" then
    bufwrite_count = bufwrite_count + 1
  end
end
eq(attach_count, 1, "LspAttach handlers before firing")

local client = {
  id = 42,
  name = target_os == "win32" and "clangd" or "lua_ls",
  supports_method = function(_, method)
    return method == "textDocument/formatting"
  end,
}
local test_buf = vim.api.nvim_get_current_buf()
vim.lsp.get_clients___client = client
for _, ac in ipairs(autocmds) do
  if ac.event == "LspAttach" then
    ac.opts.callback({ buf = test_buf, data = { client_id = client.id } })
  end
end
vim.lsp.get_clients = orig_get_clients

bufwrite_count = 0
for _, ac in ipairs(autocmds) do
  if ac.event == "BufWritePre" then
    bufwrite_count = bufwrite_count + 1
    ac.opts.callback()
  end
end

if target_os == "win32" then
  eq(bufwrite_count, 0, "clangd BufWritePre handlers")
  eq(#format_calls, 0, "clangd format calls")
  eq(find_map("v", "gf").desc, "LSP: [G]et selection [F]ormatted", "clangd selection format desc")
else
  eq(bufwrite_count, 1, "BufWritePre handlers")
  eq(#format_calls, 1, "format calls")
  eq(format_calls[1].bufnr, test_buf, "format bufnr")
  eq(format_calls[1].id, 42, "format client id")
end

print(("check [%s]: ok (%d maps, %d autocmds)"):format(target_os, #maps, #autocmds))
