local oil = require("oil")

oil.setup({
	default_file_explorer = true,
	view_options = {
		show_hidden = true,
	},
	keymaps = {
		["g?"] = "actions.show_help",
		["<CR>"] = "actions.select",
		["<C-s>"] = "actions.select_vsplit",
		["<C-h>"] = "actions.select_split",
		["<C-t>"] = "actions.select_tab",
		["<C-p>"] = "actions.preview",
		["<C-c>"] = "actions.close",
		["<C-l>"] = "actions.refresh",
		["-"] = "actions.parent",
		["_"] = "actions.open_cwd",
		["`"] = "actions.cd",
		["~"] = "actions.tcd",
		["g."] = "actions.toggle_hidden",
	},
})

local M = { get_cursor_entry = oil.get_cursor_entry }

function M.current_dir()
	if vim.bo.filetype ~= "oil" then
		return nil
	end
	local ok, dir = pcall(oil.get_current_dir)
	return ok and dir or nil
end

return M
