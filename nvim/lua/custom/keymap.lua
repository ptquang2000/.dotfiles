local M = {}

function M.prefixed(prefix)
  return function(keys, func, desc, mode)
    vim.keymap.set(mode or "n", keys, func, { desc = prefix .. desc })
  end
end

return M
