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
increasing versions. Each accepted version publishes its compiler
diagnostics, including an empty list on success. A newer malformed
replacement invalidates previous answers. `didClose` clears diagnostics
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
16 MiB of text in total. URI labels are limited to 4,096 bytes. The
stdio reader accepts at most 8 KiB of headers and 8 MiB per body,
with 64 levels of JSON nesting. Invalid framing ends the connection.
A correctly framed JSON parse error leaves the server available.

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
