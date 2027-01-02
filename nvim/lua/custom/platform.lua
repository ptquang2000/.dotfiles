local M = {}

local popup_args = { "display-popup", "-w", "80%", "-h", "70%", "-E" }

if vim.fn.has("win32") == 1 then
  M.popup_name = "psmux"
  M.popup = vim.list_extend({ "psmux" }, popup_args)
  vim.list_extend(M.popup, {
    "pwsh",
    "-NoProfile",
    "-File",
    vim.fn.expand("$USERPROFILE") .. "/Documents/PowerShell/psmux-sessionizer.ps1",
  })
  -- Scoop's sioyek 2.0.0 has no --instance-name.
  M.preview_open = { "sioyek", "--new-window", "--nofocus" }
  -- Outside a vcvars shell clangd needs the MSVC cl.exe path to find includes.
  M.clangd = {
    query_driver = "C:/Program Files/Microsoft Visual Studio/**/cl.exe",
    selection_format = "gf",
    filetypes = { "c", "cpp", "objc", "objcpp" },
    root_markers = { "compile_commands.json", ".clangd", ".git" },
  }
else
  M.popup_name = "tmux"
  M.preview_open = { "sioyek", "--instance-name", "preview", "--nofocus" }
  M.popup = vim.list_extend({ "tmux" }, popup_args)
  table.insert(M.popup, vim.fn.expand("~/.config/tmux/tmux-sessionizer"))
  if vim.fn.has("mac") == 1 then
    -- Homebrew disabled its sioyek cask (Gatekeeper). Skim loads a changed PDF by itself after:
    --   brew install --cask skim
    --   defaults write net.sourceforge.skim-app.skim SKAutoCheckFileUpdate -bool true
    --   defaults write net.sourceforge.skim-app.skim SKAutoReloadFileUpdate -bool true
    -- -g keeps the focus in the terminal.
    M.preview_open = { "open", "-g", "-a", "Skim" }
    -- Mason's clangd cannot find the macOS SDK without querying Apple's clang.
    M.clangd = {
      query_driver = "/usr/bin/clang*,/Library/Developer/CommandLineTools/usr/bin/clang*,/Applications/Xcode*.app/**/clang*",
    }
  end
end

return M
