(* Bound nesting before Yojson and exclude its extended syntax. Consumers
   separately check the exact allowed object fields and scalar types. *)
let check ~depth text =
  let exception Invalid in
  let exception Deep in
  try
    if not (String.is_valid_utf_8 text) then raise Invalid;
    let quoted=ref false and escaped=ref false and level=ref 0 and previous=ref ' ' in
    String.iter (fun c ->
        if !quoted then (
          if Char.code c<32 then raise Invalid;
          if !escaped then (
            if not (String.contains "\"\\/bfnrtu" c) then raise Invalid;
            escaped:=false)
          else if c='\\' then escaped:=true
          else if c='"' then (quoted:=false;previous:='"'))
        else if not (String.contains " \r\n\t" c) then (
          (match c with
           | '"' -> quoted:=true
           | ':' when !previous<>'"' -> raise Invalid
           | '{' | '[' -> incr level; if !level>depth then raise Deep
           | '}' | ']' -> decr level; if !level<0 then raise Invalid
           | ',' | ':' | '-' | '0'..'9' | 't' | 'r' | 'u' | 'e' | 'f' | 'a' | 'l' | 's' | 'n' -> ()
           | _ -> raise Invalid);
          previous:=c)) text;
    if !level<>0 || !quoted then raise Invalid;
    Ok ()
  with Invalid -> Error Safe.Syntactic | Deep -> Error Safe.Resource_limit
