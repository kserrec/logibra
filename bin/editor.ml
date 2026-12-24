(* LSP ranges use zero-based UTF-16 positions. Compiler spans contain
   absolute code-point offsets. Keep both sides of CRLF in that offset
   space but never offer a cursor between them. *)
open Tfl

type index = { cps : int array; starts : int array }

let index text =
  let cps = Notation.decode text in
  let ends i cp = cp = 10 || (cp = 13 && (i+1 = Array.length cps || cps.(i+1) <> 10)) in
  let lines = ref 1 in
  Array.iteri (fun i c -> if ends i c then incr lines) cps;
  let starts = Array.make !lines 0 and line = ref 0 in
  Array.iteri (fun i c -> if ends i c then (incr line; starts.(!line) <- i+1)) cps;
  {cps;starts}

let units cp = if cp > 0xffff then 2 else 1
let point line character = `Assoc ["line",`Int line; "character",`Int character]

let position {cps;starts} offset =
  let offset = min offset (Array.length cps) in
  let rec find lo hi =
    if hi-lo <= 1 then lo else
    let mid = (lo+hi)/2 in
    if starts.(mid) <= offset then find mid hi else find lo mid in
  let line = find 0 (Array.length starts) in
  let n = ref 0 in
  for i = starts.(line) to offset-1 do
    if cps.(i) <> 13 then n := !n + units cps.(i)
  done;
  point line !n

let range idx a b = `Assoc ["start",position idx a; "end",position idx b]
let span idx (s : Source.span) = range idx s.start_pos.codepoint_offset s.end_pos.codepoint_offset

let diagnostic range code message =
  `Assoc ["source",`String "tfl"; "severity",`Int 1; "range",range;
          "code",`String code; "message",`String message]

let origin = `Assoc ["start",point 0 0; "end",point 0 0]

let diagnostics ~uri text =
  match Source_file.compile ~path:uri text with
  | Ok _ -> []
  | Error errors ->
      let idx = lazy (index text) in
      List.map (fun (d : Source_file.diagnostic) ->
          let location = match d.span,d.line with
            | Some s,_ -> span (Lazy.force idx) s
            | None,Some line ->
                let idx = Lazy.force idx in
                let rec start i n =
                  if n = 1 || i = Array.length idx.cps then i
                  else start (i+1) (if idx.cps.(i) = 10 then n-1 else n) in
                let offset = start 0 line + Option.value d.column ~default:1 - 1 in
                range idx offset offset
            | _ -> origin in
          diagnostic location (Source_file.kind_name d.kind) d.message) errors

let formatting ~uri text =
  match Source_file.compile ~path:uri text with
  | Error _ -> Ok `Null
  | Ok loaded ->
      match Tfl_format.format loaded with
      | Error (_,reason) -> Error reason
      | Ok replacement when replacement = text -> Ok (`List [])
      | Ok replacement ->
          let idx = index text in
          Ok (`List [`Assoc ["range",range idx 0 (Array.length idx.cps);
                            "newText",`String replacement]])
