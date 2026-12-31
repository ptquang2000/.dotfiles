if vim.fn.has("win32") ~= 1 then
  return
end

vim.o.shell = "pwsh.exe"
vim.o.shellcmdflag =
"-NoLogo -NoProfile -ExecutionPolicy RemoteSigned -Command [Console]::InputEncoding=[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;"
vim.o.shellredir = '2>&1 | %%{ "$_" } | Out-File %s; exit $LastExitCode'
vim.o.shellpipe = '2>&1 | %%{ "$_" } | tee -Variable out; $ec = $LastExitCode; $out | Out-File %s; exit $ec'
vim.o.shellquote = ""
vim.o.shellxquote = ""

vim.pack.add({
  { src = "https://github.com/ptquang2000/nvim-msvc.git" },
})
require("custom.msvc")
