(* Bounded spelling of saturation keys. Use the notation printer on
   small boards and whenever this level-zero path cannot finish. On
   malformed input retry the whole key to preserve error precedence.
   Every retained spelling comes from an immutable atom. The sign
   selects a bank of 32 slots (3 means unsigned), and collisions
   require physical identity before reuse. No trees are retained. *)
open Ast

let capacity = 256

let writer () =
  let buf = Bytes.create capacity and slots = Array.make 128 None in
  let offset = ref 0 in

  let atom tag prefix t name =
    let i = tag * 32 + (String.length name land 31) in
    match slots.(i) with
    | Some (old, text) when old == t -> text
    | _ ->
        if String.length name > capacity then raise_notrace Exit;
        let text = prefix ^ Notation.print_term t in
        if String.length text <= capacity then slots.(i) <- Some (t, text);
        text in

  let piece st =
    match st.term with
    | Atom {name; _} ->
        let tag = match st.sign with Plus -> 0 | Minus -> 1 | Wild -> 2 in
        atom tag (Notation.print_sign st.sign) st.term name
    | _ -> assert false in

  let put b s =
    let n = String.length s in
    if n > Bytes.length b - !offset then raise_notrace Exit;
    Bytes.blit_string s 0 b !offset n;
    offset := !offset + n in

  let rec term b = function
    | Atom {name; _} as t -> put b (atom 3 "" t name)
    | Neg t -> put b "(−"; term b t; put b ")"
    | Compound xs -> put b "("; List.iter (part b) xs; put b ")"
    | Rel {head; objects} ->
        put b "("; term b head; List.iter (part b) objects; put b ")"
    | PropTerm inner ->
        put b "[";
        (match inner with Inner_term t -> term b t | Inner_prop p -> prop b p);
        put b "]"
  and part b st =
    if st.level <> 0 then raise_notrace Exit;
    match st.term with
    | Atom _ -> put b (piece st)
    | t -> put b (Notation.print_sign st.sign); term b t
  and prop b p = part b p.subject; part b p.predicate in

  let write f x =
    offset := 0;
    f buf x;
    Bytes.sub_string buf 0 !offset in

  let signed st =
    if st.level <> 0 then Notation.print_signed_term st
    else
      try match st.term with Atom _ -> piece st | _ -> write part st
      with Exit | Notation.Parse_error _ -> Notation.print_signed_term st in

  let proposition p =
    try write prop p
      with Exit | Notation.Parse_error _ -> Notation.print_proposition p in
  signed, proposition

let create count =
  let local = lazy (writer ()) in
  let signed st =
    if !count < 16 then Notation.print_signed_term st else fst (Lazy.force local) st
  and proposition p =
    if !count < 16 then Notation.print_proposition p else snd (Lazy.force local) p
  in
  signed, proposition
