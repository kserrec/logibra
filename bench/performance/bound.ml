(* Private replacement for Support.instantiate. No new module bindings. *)
let instantiate budget p assignment =
  let fallback budget k = ignore (render budget k) in
  let check budget k a b c =
    (* Valid shapes have at most three names. The printer adds at most
       7 sign bytes, 2 parentheses, 6 quotes and 2 stars. The 64 bytes
       in weight cover these. Check funding before scanning any bytes.
       For malformed UTF-8 let the printer choose the exact error. *)
    let size = weight k in
    if size <= Safe.max_source_bytes && 4 * size <= budget.Derive.remaining
       && String.is_valid_utf_8 a && String.is_valid_utf_8 b && String.is_valid_utf_8 c
    then pay budget (4 * size)
    else fallback budget k
  in
  within p (fun () ->
      let k = ground p assignment in
      (match k.symbol,k.names with
       | Class n,[(a,_)] -> check budget k a n ""
       | Identity,[(a,_);(b,_)] -> check budget k a b ""
       | Edge n,[(a,_);(b,_)] -> check budget k a n b
       | _ -> fallback budget k);
      k)
