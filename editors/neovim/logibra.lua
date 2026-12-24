-- Load explicitly from a trusted location. No plugin manager or file writes.
local group = vim.api.nvim_create_augroup("Logibra", { clear = true })
vim.api.nvim_create_autocmd({ "BufReadPost", "BufNewFile" }, {
  group = group,
  pattern = "*.tfl",
  callback = function(event)
    local buf = event.buf
    local path = vim.api.nvim_buf_get_name(buf)
    if vim.bo[buf].buftype ~= "" or path:find("%.env%.") then return end
    local server = vim.fn.exepath("logibra-lsp")
    if server == "" then
      vim.notify("logibra-lsp is missing from PATH", vim.log.levels.WARN)
      return
    end
    vim.bo[buf].filetype = "tfl"
    vim.lsp.start({
      name = "logibra",
      cmd = { server },
      root_dir = vim.fs.dirname(path),
      on_attach = function(_, b)
        vim.bo[b].omnifunc = "v:lua.vim.lsp.omnifunc"
        vim.keymap.set("n", "K", vim.lsp.buf.hover, { buffer = b })
        vim.keymap.set("n", "gd", vim.lsp.buf.definition, { buffer = b })
        vim.keymap.set("n", "<localleader>f", function()
          vim.lsp.buf.format({ bufnr = b, name = "logibra" })
        end, { buffer = b, desc = "Format TFL" })
      end,
    }, { bufnr = buf })
  end,
})
