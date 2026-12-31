-- line
vim.o.number = true
vim.o.relativenumber = true
vim.o.cursorline = true

-- indent
vim.o.smartindent = true
vim.o.breakindent = true
vim.o.expandtab = true
vim.o.tabstop = 2
vim.o.shiftwidth = 2
vim.o.softtabstop = 2

-- searching
vim.o.ignorecase = true
vim.o.smartcase = true
vim.o.incsearch = true
vim.o.hlsearch = false

-- visual
vim.o.colorcolumn = "80"
vim.o.wrap = false
vim.o.termguicolors = true
vim.o.signcolumn = "yes"
vim.o.scrolloff = 8
vim.o.winborder = "rounded"
vim.o.splitright = true

-- file
vim.o.swapfile = false
vim.o.backup = false
vim.o.autoread = true
vim.o.undofile = true

-- completion
vim.o.completeopt = "menuone,noselect,popup"

-- misc
vim.o.confirm = true
-- NOTE: workaround for https://github.com/stevearc/oil.nvim/issues/777
vim.o.sessionoptions = "buffers,curdir,folds,help,tabpages,winsize,terminal"
vim.schedule(function()
  vim.o.clipboard = "unnamedplus"
end)
vim.o.exrc = true
vim.o.secure = true
