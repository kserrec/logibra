-- Optional integration test. Run from the repository root in a fresh
-- headless Neovim as described in docs/editor.md.
local function smoke()
  dofile("editors/neovim/logibra.lua")
  vim.cmd("edit " .. vim.fn.fnameescape(vim.fn.tempname() .. ".tfl"))
  local b = vim.api.nvim_get_current_buf()
  vim.api.nvim_buf_set_lines(b, 0, -1, false, {
    '@object "😀"*', '@term Reader', '  +- "😀"* + Reader  -- keep',
  })
  local function wait_for(f, message)
    assert(vim.wait(5000, f, 20), message)
  end
  local client
  wait_for(function()
    client = vim.lsp.get_clients({ bufnr = b, name = "logibra" })[1]
    return client and client.initialized and vim.fn.maparg("gd", "n") ~= ""
  end, "no server attached")
  assert(vim.bo.filetype == "tfl")
  assert(vim.bo.omnifunc == "v:lua.vim.lsp.omnifunc")
  assert(vim.fn.maparg("K", "n") ~= "")
  local function request(method, line, character)
    local response, err = client:request_sync("textDocument/" .. method, {
      textDocument = vim.lsp.util.make_text_document_params(b),
      position = { line = line, character = character },
    }, 5000, b)
    assert(response and not response.err, vim.inspect(err or response))
    return response.result
  end
  local hover = request("hover", 2, 11)
  assert(hover.contents.value:match("is a reader"), vim.inspect(hover))
  vim.api.nvim_win_set_cursor(0, { 3, #'  +- "😀"* + ' })
  vim.cmd("normal gd")
  wait_for(function() return vim.fn.line(".") == 2 end, "definition")
  vim.lsp.buf.format({ bufnr = b, name = "logibra" })
  local function third() return vim.api.nvim_buf_get_lines(b, 2, 3, false)[1] end
  assert(third() == '±"😀"*+Reader -- keep', third())
  vim.api.nvim_buf_set_lines(b, 2, 3, false, { '±"😀"*+?' })
  wait_for(function() return #vim.diagnostic.get(b) == 1 end, "no error")
  local d = vim.diagnostic.get(b)[1]
  assert(d.lnum == 2 and d.col == #'±"😀"*+' and d.code == "lexical", vim.inspect(d))
  vim.api.nvim_buf_set_lines(b, 2, 3, false, { '±"😀"*+Re' })
  wait_for(function() return #vim.diagnostic.get(b) == 0 end, "uncleared diagnostics")
  local choices = request("completion", 2, 9)
  assert(#choices == 1 and choices[1].label == "Reader", vim.inspect(choices))
  print("Neovim passed with hover, gd, formatting, diagnostics, recovery and completion")
end
local ok, message = pcall(smoke)
if not ok then
  print(message)
  vim.cmd("cquit 1")
end
vim.cmd("qa!")
