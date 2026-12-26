  (* Fresh per search. The slot encodes the sign (3 means unsigned).
     Physical identity includes the singular flag. Never retain complex
     trees or emit a truncated key. Delegate errors to the original
     printer so multiple malformed children keep their error order. *)
  let module Printed = struct
    let state = lazy (Bytes.create 256, Array.make 128 None)
    let offset = ref 0

    let atom tag prefix t name =
      let _, slots = Lazy.force state in
      let i = tag * 32 + (String.length name land 31) in
      match slots.(i) with
      | Some (old, text) when old == t -> text
      | _ ->
          if String.length name > 256 then raise_notrace Exit;
          let text = prefix ^ Notation.print_term t in
          if String.length text <= 256 then slots.(i) <- Some (t, text);
          text

    let piece st =
      match st.term with
      | Atom {name; _} ->
          let tag = match st.sign with Plus -> 0 | Minus -> 1 | Wild -> 2 in
          atom tag (Notation.print_sign st.sign) st.term name
      | _ -> assert false

    let put b s =
      let n = String.length s in
      if n > Bytes.length b - !offset then raise_notrace Exit;
      Bytes.blit_string s 0 b !offset n;
      offset := !offset + n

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
    and prop b p = part b p.subject; part b p.predicate

    let write f x =
      let b, _ = Lazy.force state in
      offset := 0;
      f b x;
      Bytes.sub_string b 0 !offset

    let signed st =
      if !count < 16 || st.level <> 0 then Notation.print_signed_term st
      else
        try match st.term with Atom _ -> piece st | _ -> write part st
        with Exit | Notation.Parse_error _ -> Notation.print_signed_term st

    let proposition p =
      if !count < 16 then Notation.print_proposition p
      else try write prop p
        with Exit | Notation.Parse_error _ -> Notation.print_proposition p
  end in
