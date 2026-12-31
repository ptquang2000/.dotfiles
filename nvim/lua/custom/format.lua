local platform = require("custom.platform")
local selection_format = platform.clangd and platform.clangd.selection_format

vim.api.nvim_create_autocmd("LspAttach", {
  group = vim.api.nvim_create_augroup("custom-lsp-attach", { clear = true }),
  callback = function(args)
    local client = vim.lsp.get_clients({ id = args.data.client_id })[1]
    if not client or not client:supports_method("textDocument/formatting") then
      return
    end

    if client.name == "clangd" and selection_format then
      vim.keymap.set("v", selection_format, function()
        vim.lsp.buf.format({
          range = vim.lsp.util.make_range_params(nil, "utf-16").range,
        })
      end, { buffer = args.buf, desc = "LSP: [G]et selection [F]ormatted" })
      return
    end

    vim.api.nvim_create_autocmd("BufWritePre", {
      buffer = args.buf,
      callback = function()
        vim.lsp.buf.format({ bufnr = args.buf, id = client.id })
      end,
    })
  end,
})
