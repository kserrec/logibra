let hex = "0123456789ABCDEF"

let add_byte_escape buffer value =
  Buffer.add_string buffer "\\x";
  Buffer.add_char buffer hex.[value lsr 4];
  Buffer.add_char buffer hex.[value land 0x0F]

(* Human output and TSV records interpolate paths, formulas and external
   model replies. Escape controls at field boundaries so untrusted data
   cannot clear a terminal, create a hyperlink, or forge another output line.
   Unicode formatting controls are visible too, preventing bidi/zero-width
   path spoofing without changing ordinary UTF-8 text. *)
let is_terminal_format_control code_point =
  code_point <= 0x1F
  || (code_point >= 0x7F && code_point <= 0x9F)
  || code_point = 0x061C
  || (code_point >= 0x200B && code_point <= 0x200F)
  || (code_point >= 0x2028 && code_point <= 0x202E)
  || (code_point >= 0x2060 && code_point <= 0x206F)
  || code_point = 0xFEFF
  || (code_point >= 0xFFF9 && code_point <= 0xFFFB)

let add_code_point_escape buffer code_point =
  if code_point <= 0x7F then add_byte_escape buffer code_point
  else Buffer.add_string buffer (Printf.sprintf "\\u{%04X}" code_point)

let escape_terminal_field text =
  let escaped = Buffer.create (String.length text) in
  let rec copy byte =
    if byte < String.length text then
      let decoded = String.get_utf_8_uchar text byte in
      if Uchar.utf_decode_is_valid decoded then (
        let width = Uchar.utf_decode_length decoded in
        let code_point = Uchar.to_int (Uchar.utf_decode_uchar decoded) in
        if is_terminal_format_control code_point then
          add_code_point_escape escaped code_point
        else Buffer.add_substring escaped text byte width;
        copy (byte + width))
      else (
        add_byte_escape escaped (Char.code text.[byte]);
        copy (byte + 1))
  in
  copy 0;
  Buffer.contents escaped
