  (* Private experiment in Derive.saturate. No cache is shared between
     searches. A collision replaces the old entry only after printing.
     Every node and name in a retained tree contributes output bytes.
     Skip quantity levels since the superscript array is public. *)
  let module Printed = struct
    let entries = lazy (Array.make 512 None)
    let rec plain st = st.level = 0 && plain_term st.term
    and plain_term = function
      | Atom _ -> true
      | Neg t | PropTerm (Inner_term t) -> plain_term t
      | Compound xs -> List.for_all plain xs
      | Rel { head; objects } -> plain_term head && List.for_all plain objects
      | PropTerm (Inner_prop p) -> plain p.subject && plain p.predicate

    let signed st =
      if !count < 16 then Notation.print_signed_term st
      else
        let table = Lazy.force entries in
        let slot = Hashtbl.hash st mod Array.length table in
        match table.(slot) with
        | Some (other, text) when st = other -> text
        | _ ->
            let text = Notation.print_signed_term st in
            if String.length text <= 256 && plain st then
              table.(slot) <- Some (st, text);
            text

    let proposition p =
      if !count < 16 then Notation.print_proposition p
      else signed p.subject ^ signed p.predicate
  end in
