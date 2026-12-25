(* Private Step 41.6 replacement for the scan and token extraction only.
   The locked writer also escapes DEL, so leave it to the old path. *)
  let rec scan plain =
    match peek s with
    | '"' -> s.pos<-s.pos+1; plain
    | '\\' -> s.pos<-s.pos+1; ignore (peek s); s.pos<-s.pos+1; scan false
    | '\000'..'\031' -> raise Invalid
    | '\127' -> s.pos<-s.pos+1; scan false
    | _ -> s.pos<-s.pos+1; scan plain in
  if scan true then
    let text=String.sub s.text (first+1) (s.pos-first-2) in
    if String.is_valid_utf_8 text then text else raise Invalid
  else
