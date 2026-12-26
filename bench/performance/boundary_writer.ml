(* Encode into the private reply buffer only when a conservative bound
   fits. The exact reserve check remains authoritative for tight limits
   and for strings that need byte escapes before JSON encoding. *)
let to_string ?(max_bytes=Tfl.Limits.reply_bytes) json =
  let limit = min max_bytes Tfl.Limits.reply_bytes in
  let buffer = Buffer.create 256 in
  let remaining () = limit - Buffer.length buffer in
  let reserve n = if n > remaining () then raise Output_limit in
  let put text = reserve (String.length text); Buffer.add_string buffer text in
  let append scalar =
    Yojson.Safe.to_buffer buffer scalar;
    reserve 0 in
  let string text =
    let n = String.length text in
    reserve n;
    (* Two quotes and at most six bytes per byte of valid input. *)
    if remaining () >= 2 && n <= (remaining () - 2) / 6 && String.is_valid_utf_8 text
    then append (`String text)
    else put (Yojson.Safe.to_string (`String (escape_invalid_utf8 text))) in
  let items write xs =
    List.iteri (fun i v -> if i>0 then put ","; write v) xs in
  let rec emit (value:Yojson.Safe.t) = match value with
    | `String text -> string text
    | `Assoc fields ->
        put "{";
        items (fun (name,v) -> string name; put ":"; emit v) fields;
        put "}"
    | `List values -> put "["; items emit values; put "]"
    | `Intlit s as scalar -> reserve (String.length s); append scalar
    | (`Null | `Bool _ | `Int _ | `Float _) as scalar ->
        if remaining () >= 32 then append scalar
        else put (Yojson.Safe.to_string scalar)
  in
  emit json;
  Buffer.contents buffer
