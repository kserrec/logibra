# Editing a TFL file

`tfl format FILE.tfl` prints checked source. See the
[format command](command-line.md#format) for saving a copy. The command,
runtime library and JSON engine work without an editor or running server.

## Language server

The normal package includes `logibra-lsp`. Start it as a child process
using standard input and output. The server accepts the current text of
each open document from its client. It never opens the URI, searches
the workspace, writes the file or runs a query. The grammar and error
messages are those of **single-file** `tfl check FILE.tfl`. Use
[`tfl check --project`](projects.md) for modules and manifests.

The [Language Server Protocol](https://microsoft.github.io/language-server-protocol/specifications/lsp/3.17/specification/)
connection uses UTF-8 JSON-RPC with byte-counted `Content-Length`
headers and full document synchronization. After initialization, send
`textDocument/didOpen`, then complete replacements in `didChange` with
increasing versions. If one notification contains several replacements,
the last supplies the current text after the server validates every edit.
Each accepted version publishes compiler diagnostics, including an
empty list on success. A replacement carrying `range` or `rangeLength`
cannot be used as the whole document. A newer malformed replacement
invalidates previous answers. `didClose` clears diagnostics
and discards the text. End the session with `shutdown` and `exit`.

The server uses [zero-based UTF-16 positions](https://microsoft.github.io/language-server-protocol/specifications/lsp/3.17/specification/#position)
for ranges. For example, the question mark in `+"😀"+?` starts at
compiler column 6 and editor character 6. The first column is 1 for
the compiler and 0 for the editor. The emoji occupies one Unicode code
point and two UTF-16 units. Range ends are exclusive. An unlocated
error points at the start of the document.

`textDocument/formatting` offers one replacement, an empty list for
already formatted text or no edit for invalid source. The client decides
whether to apply the edit. Comments and source may contain private data.

Compiler limits apply to each file. Up to 64 open documents can retain
16 MiB of text in total. URIs and string request IDs are each limited
to 4,096 bytes. Numeric IDs use signed 32-bit integers. The
stdio reader accepts at most 8 KiB of headers and 8 MiB per body,
with 64 levels of JSON nesting. Invalid framing ends the connection.
A correctly framed JSON parse error leaves the server available.
An explicit charset must be UTF-8. The older spelling `utf8` also
works. Unsupported encodings receive a parse error after the server
consumes the frame, so the next message stays aligned.

For repeated reads, the server can keep one successful compilation
of up to 64 KiB of source. Replacing or closing that document retires
the saved result. Reopening the same URI can start at version 1.

## Readings and definitions

On a checked statement, `textDocument/hover` returns printed notation
and the compiler's English reading as plain text. English is a display
aid. On declarations it describes the symbol and any relation arity.

`textDocument/definition` jumps to the precise written name in an
[explicit declaration](declarations.md) anywhere in this document.
For example, in the following file the first `R` goes to line 2 and
`R₂₁` goes to line 3 because it heads a two-participant relation.

```text
+R+(R₂₁+A)
@term R
@relation R 2
```

An undeclared name has no definition target. Neither operation returns
a result on comments, inside a UTF-16 surrogate pair, or when the current
document fails compilation.

## Completion

`textDocument/completion` offers declaration keywords at the beginning
of a physical line, relations just after `(`, and terms and objects after signs.
As in `tfl check`, LF starts a new physical line, including within CRLF.
A lone carriage return is whitespace within the same compiler line.
After `±` or its `+-` alias, only fixed names are offered. Bare statement
symbols inside brackets occupy a separate role and get no unary names.
Completion replaces the whole token, including quotes or a star.
Move onto the name to replace it. The server avoids inserting a second
name in whitespace before an operand. When a relation parses, completion
matches its participant count and keeps a written role permutation.
For example, completing `Re` in `+X+(Re₂₁+Y)` with a declaration
`@relation Reads 2` yields `+X+(Reads₂₁+Y)`. If a subscript's role
is still ambiguous in an unfinished statement, completion waits.

To try general term completion, type `±Ada*+Re` below `@term Reader` to
complete `Reader`. While the active line is unfinished the server checks
the other lines together. A name
must occur in that checked text, in the same role, to be suggested.
There are at most 256 distinct labels per list. A comment, invalid
cursor, or conflicting declarations elsewhere give no name suggestions.

## Neovim

The [configuration](../editors/neovim/logibra.lua) uses
[Neovim's built-in LSP client](https://neovim.io/doc/user/lsp/).
It was tested with Neovim 0.11.5. With the installed `logibra-lsp` on
`PATH`, try it once from the root of a trusted checkout.

```sh
nvim -u NONE --cmd 'luafile editors/neovim/logibra.lua' examples/readers.tfl
```

For ongoing use, save the Lua file in a trusted Neovim configuration's
`plugin` directory. Opening a `.tfl` file sends the buffer to the local
server. The configuration skips dotenv variants. It never formats on
save. The following bindings apply only to attached buffers.

| Action | Keys |
|---|---|
| Read the statement | `K` |
| Visit a declaration | `gd` |
| Complete a name in insert mode | `Ctrl-X` then `Ctrl-O` |
| Format the current buffer | `<localleader>f` (normally `\f`) |

The optional [integration test](../test/neovim_smoke.lua) opens a fresh
buffer, checks editor behavior and quits without saving. From the
repository root with the installed server on `PATH`, run it in a
separate headless process.

```sh
nvim --headless -u NONE -i NONE -n -c 'luafile test/neovim_smoke.lua'
```

The [extended editor test](../test/neovim_edits.lua) exercises two
unsaved buffers sharing a client, including undo, redo, completion,
navigation, formatting, closing and reopening.

```sh
nvim --headless -u NONE -i NONE -n -c 'luafile test/neovim_edits.lua'
```
