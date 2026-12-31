vim.api.nvim_create_autocmd("FileType", {
  pattern = "oil",
  callback = function()
    local dir = require("custom.oil").current_dir()
    if dir then
      vim.b.git_dir = vim.fn.FugitiveExtractGitDir(dir)
    end
  end,
})

local fetch_job_id = nil

vim.keymap.set("n", "<leader>gg", function()
  vim.cmd.Git()
  if fetch_job_id then
    vim.notify("Git fetch already running", vim.log.levels.INFO)
    return
  end
  local root = vim.fn.FugitiveWorkTree()
  if root == "" then
    return
  end
  fetch_job_id = vim.fn.jobstart({ "git", "-C", root, "fetch", "--all", "--prune", "--jobs=0" }, {
    on_exit = function(_, code)
      fetch_job_id = nil
      if code == 0 then
        vim.schedule(function()
          vim.fn.FugitiveDidChange(0)
        end)
        vim.notify("Git fetch completed", vim.log.levels.INFO)
      else
        vim.notify("Git fetch failed (exit code " .. code .. ")", vim.log.levels.WARN)
      end
    end,
  })
  if fetch_job_id <= 0 then
    fetch_job_id = nil
    vim.notify("Failed to start git fetch", vim.log.levels.ERROR)
  end
end, { desc = "[G]it Fetch" })
-- The file under the cursor in a directory browser, or the browsed directory.
local function browser_target()
  local ft = vim.bo.filetype
  local dir, name
  if ft == "oil" then
    local oil = require("custom.oil")
    dir = oil.current_dir()
    local entry = oil.get_cursor_entry()
    name = entry and entry.type == "file" and entry.name or nil
  else
    dir = vim.b.netrw_curdir or vim.fn.expand("%:p")
    local ok, word = pcall(vim.fn["netrw#Call"], "NetrwGetWord")
    name = ok and word or nil
  end
  if not dir or dir == "" then
    return nil
  end
  dir = vim.fs.normalize(dir)
  if name and name ~= "" then
    local file = vim.fs.joinpath(dir, name)
    if vim.fn.filereadable(file) == 1 then
      return file
    end
  end
  return dir
end

-- Git target: in oil or netrw, the file under the cursor or else the browsed
-- directory; in a log or blame buffer, the target it was opened for; else the
-- buffer's file. Falls back to the current working directory.
local function git_target()
  local ft = vim.bo.filetype
  local path
  if ft == "oil" or ft == "netrw" then
    path = browser_target()
  elseif vim.b.git_target then
    path = vim.b.git_target
  else
    path = vim.api.nvim_buf_get_name(0)
    if path:match("^%a+://") then
      path = nil
    end
  end
  if not path or path == "" then
    path = vim.fn.getcwd()
  end
  return vim.fs.normalize(path)
end

local function is_dir(path)
  return vim.fn.isdirectory(path) == 1
end

local function git_dir_for(path)
  local gitdir = vim.fn.FugitiveExtractGitDir(path)
  if gitdir == "" then
    vim.notify("Not a git repository: " .. path, vim.log.levels.WARN)
    return nil
  end
  return gitdir
end

-- Run :Git in the repository that holds `path`, and remember the target in
-- the buffer the command opens.
local function git_on(path, args)
  local gitdir = git_dir_for(path)
  if not gitdir then
    return
  end
  local cmd = vim.fn["fugitive#Command"](vim.fn.line("."), -1, 0, 0, "", args, gitdir)
  local buf = vim.api.nvim_get_current_buf()
  vim.cmd(cmd)
  if vim.api.nvim_get_current_buf() ~= buf then
    vim.b.git_target = path
  end
end

-- --follow tracks renames of one file, but git does not rewrite parents for
-- it, so with --graph it prints "..." lines and broken lanes. Use it only
-- in the plain log.
local function git_log(extra, follow)
  local path = git_target()
  local opt = (follow and not is_dir(path)) and "--follow " or ""
  git_on(path, "log " .. opt .. extra .. "-- " .. vim.fn.fnameescape(path))
end

vim.keymap.set("n", "<leader>gL", function()
  git_log("", true)
end, { desc = "[G]it [L]og" })
vim.keymap.set("n", "<leader>gl", function()
  git_log("--graph --oneline --decorate ", false)
end, { desc = "[G]it [l]og Graph" })
vim.keymap.set("n", "<leader>gB", function()
  local path = git_target()
  if is_dir(path) then
    vim.notify("Select a file to blame", vim.log.levels.INFO)
    return
  end
  git_on(path, "blame -- " .. vim.fn.fnameescape(path))
end, { desc = "[G]it [B]lame" })
vim.keymap.set("n", "<leader>gm", function()
  local root = vim.fn.FugitiveWorkTree()
  if root == "" then
    vim.notify("Not a git repository", vim.log.levels.WARN)
    return
  end
  local parent = vim.fn
      .system("git -C " .. vim.fn.shellescape(root) .. " rev-parse --show-superproject-working-tree")
      :gsub("\n", "")
  if parent ~= "" then
    vim.api.nvim_feedkeys(
      ":Gcd " .. vim.fn.fnameescape(parent) .. " | Git submodule update --init --recursive",
      "n",
      false
    )
  else
    vim.api.nvim_feedkeys(":Git submodule update --init --recursive", "n", false)
  end
end, { desc = "[G]it [S]ubmodule Update" })

-- In a log or blame buffer: the commit under the cursor against its parent.
-- Elsewhere: the work tree against HEAD. A file target opens a diff split; a
-- directory target lists its changed files in the quickfix list.
vim.keymap.set("n", "<leader>gd", function()
  local ft = vim.bo.filetype
  local path = git_target()
  local commit
  if ft == "fugitiveblame" or ft == "fugitive" or ft == "git" then
    local word = vim.fn.expand("<cword>")
    commit = word:match("^%x%x%x%x%x%x%x+$") or vim.api.nvim_get_current_line():match("%f[%x]%x%x%x%x%x%x%x+%f[^%x]")
    if not commit then
      vim.notify("No commit under the cursor", vim.log.levels.WARN)
      return
    end
    vim.cmd("close!")
  end
  local prev = commit and commit .. "~1" or "HEAD"

  if not is_dir(path) then
    vim.cmd("edit " .. vim.fn.fnameescape(path))
    if commit then
      vim.cmd("Gedit " .. commit .. ":%")
    end
    vim.cmd("Gvdiffsplit " .. prev)
    return
  end

  local gitdir = git_dir_for(path)
  if not gitdir then
    return
  end
  local root = vim.fn.FugitiveWorkTree(gitdir)
  local args = { "diff", "--name-only", prev }
  if commit then
    table.insert(args, commit)
  end
  vim.list_extend(args, { "--", path })
  local result = vim.fn.FugitiveExecute(args, gitdir)
  if result.exit_status ~= 0 or #result.stdout == 0 or result.stdout[1] == "" then
    vim.notify("No changed files found", vim.log.levels.INFO)
    return
  end
  local qflist = {}
  for _, fname in ipairs(result.stdout) do
    if fname ~= "" then
      table.insert(qflist, { filename = root .. "/" .. fname, text = "changed in " .. (commit or "work tree") })
    end
  end
  vim.fn.setqflist(qflist, "r")
  vim.cmd("copen")
end, { desc = "[G]it [D]iff Commit with Previous" })
