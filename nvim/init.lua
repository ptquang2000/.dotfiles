require("custom.pack")

vim.pack.add({
  { src = "https://github.com/sainnhe/gruvbox-material.git" },

  { src = "https://github.com/neovim/nvim-lspconfig.git" },
  { src = "https://github.com/mason-org/mason.nvim.git" },
  { src = "https://github.com/mason-org/mason-lspconfig.nvim.git" },

  { src = "https://github.com/saghen/blink.cmp.git" },
  { src = "https://github.com/saghen/blink.lib.git" },

  { src = "https://github.com/nvim-lua/plenary.nvim.git" },
  { src = "https://github.com/nvim-telescope/telescope.nvim.git" },
  { src = "https://github.com/nvim-telescope/telescope-fzf-native.nvim.git" },

  {
    src = "https://github.com/nvim-treesitter/nvim-treesitter.git",
    version = "main",
  },

  { src = "https://github.com/barrettruth/preview.nvim.git" },
  { src = "https://github.com/MeanderingProgrammer/render-markdown.nvim.git" },

  { src = "https://github.com/tpope/vim-fugitive.git" },

  { src = "https://github.com/ThePrimeagen/harpoon.git", version = "harpoon2" },

  { src = "https://github.com/stevearc/oil.nvim.git" },
})

require("custom")
