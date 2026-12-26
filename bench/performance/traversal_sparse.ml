(* Inspection needs one cursor and at most two positions. For longer
   validated sources, save a checkpoint every 128 scalars as we look for
   that cursor. No document state survives a request. *)
module Sparse = struct
  type t = { text : string; marks : int array; length : int }

  let advance text byte offset line column continue =
    let d = String.get_utf_8_uchar text byte in
    let width = Uchar.utf_decode_length d in
    let next = byte + width in
    match Uchar.to_int (Uchar.utf_decode_uchar d) with
    | 13 when next < String.length text && text.[next] = '\n' ->
        continue next (offset+1) line column
    | 10 | 13 -> continue next (offset+1) (line+1) 0
    | cp -> continue next (offset+1) line (column + units cp)

  let index text ~line ~character =
    let n = String.length text in
    let marks = Array.make (3 * (1 + n / 128)) 0 in
    let cursor = ref None in
    let rec walk byte offset row column =
      if offset mod 128 = 0 then (
        let i = 3 * (offset / 128) in
        marks.(i) <- byte;
        marks.(i+1) <- row;
        marks.(i+2) <- column);
      (* Match the first boundary at CRLF, clamp overshoot at end of
         line, and leave a skipped surrogate interior unmatched. *)
      if row = line && !cursor = None &&
         (character = column ||
          (character > column && (byte = n || text.[byte] = '\r' || text.[byte] = '\n')))
      then cursor := Some offset;
      if byte = n then {text;marks;length=offset}, !cursor
      else advance text byte offset row column walk in
    walk 0 0 0 0

  let position {text;marks;length} offset =
    let target = min offset length in
    let block = target / 128 in
    let i = 3 * block in
    let rec seek byte offset line column =
      if offset = target then point line column
      else advance text byte offset line column seek in
    seek marks.(i) (128 * block) marks.(i+1) marks.(i+2)

  let span idx (s : Source.span) =
    `Assoc ["start",position idx s.start_pos.codepoint_offset;
            "end",position idx s.end_pos.codepoint_offset]
end
