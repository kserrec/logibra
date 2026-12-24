-- Run in a separate headless process as described in docs/editor.md.
local api = vim.api
local function run()
  dofile("editors/neovim/logibra.lua")
  local parent = vim.fn.tempname()
  local client
  local function open(name)
    vim.cmd("edit " .. vim.fn.fnameescape(parent .. "-" .. name .. ".tfl"))
    local b = api.nvim_get_current_buf()
    api.nvim_buf_set_lines(b, 0, -1, false, { "@term " .. name, '+A+' .. name })
    assert(vim.wait(5000, function()
      local peers = vim.lsp.get_clients({ bufnr = b, name = "logibra" })
      if not peers[1] or not peers[1].initialized then return false end
      client = client or peers[1]
      return client.id == peers[1].id and vim.fn.maparg("gd", "n") ~= ""
    end, 10), "expected both buffers on the same client")
    return b
  end
  local names = { "Reader", "Runner" }
  local buffers = { open(names[1]), open(names[2]) }
  local function ask(b, method, column)
    local response, err = client:request_sync("textDocument/" .. method, {
      textDocument = vim.lsp.util.make_text_document_params(b),
      position = { line = 1, character = column },
    }, 5000, b)
    assert(response and not response.err, vim.inspect(err or response))
    return response.result
  end
  local function set(b, text)
    api.nvim_buf_set_lines(b, 1, 2, false, { text })
  end
  local function check(b, expected)
    assert(api.nvim_buf_get_lines(b, 1, 2, false)[1] == expected, "unexpected buffer")
    local h = ask(b, "hover", 1)
    assert(h.contents.value:sub(1, #expected + 1) == expected .. "\n", h.contents.value)
  end
  local last = { "+A+Reader", "+A+Runner" }
  for i = 1, 300 do
    local j = 1 + i % 2
    local b, name = buffers[j], names[j]
    api.nvim_set_current_buf(b)
    local prefix = '±"😀' .. i .. '"*+'
    local start = vim.str_utfindex(prefix, "utf-16")
    set(b, prefix .. "R")
    local items = ask(b, "completion", start + 1)
    assert(#items == 1 and items[1].label == name, "completion crossed buffers")
    vim.lsp.util.apply_text_edits({ items[1].textEdit }, b, "utf-16")
    last[j] = prefix .. name
    check(b, last[j])
    if i % 15 == 0 then
      check(buffers[3-j], last[3-j])
      local def = ask(b, "definition", start)
      assert(def.uri == vim.uri_from_bufnr(b) and def.range.start.line == 0
        and def.range.start.character == 6, "definition from another buffer")
      -- Start a separate undo block, as interactive editing does.
      vim.cmd("let &l:undolevels = &l:undolevels")
      set(b, prefix .. "?")
      assert(vim.wait(5000, function() return #vim.diagnostic.get(b) == 1 end, 10), "no diagnostic")
      assert(vim.diagnostic.get(b)[1].col == #prefix, "wrong byte column")
      vim.cmd("silent undo")
      check(b, last[j])
      assert(vim.wait(5000, function() return #vim.diagnostic.get(b) == 0 end, 10), "undo")
      vim.cmd("silent redo")
      assert(vim.wait(5000, function() return #vim.diagnostic.get(b) == 1 end, 10), "redo")
      vim.cmd("silent undo")
      set(b, "  " .. last[j] .. "  -- keep")
      vim.lsp.buf.format({ bufnr = b, name = "logibra" })
      assert(api.nvim_buf_get_lines(b, 1, 2, false)[1] == last[j] .. " -- keep", "bad format")
      set(b, last[j])
    end
  end
  for _, b in ipairs(buffers) do
    assert(vim.fn.filereadable(api.nvim_buf_get_name(b)) == 0, "unexpected write")
  end
  api.nvim_buf_delete(buffers[1], { force = true })
  check(buffers[2], last[2])
  check(open(names[1]), "+A+Reader")
  print("Neovim passed 300 paired-buffer edits and 20 undo, redo and format cycles")
end
local ok, message = pcall(run)
if not ok then
  print(message)
  vim.cmd("cquit 1")
end
vim.cmd("qa!")
