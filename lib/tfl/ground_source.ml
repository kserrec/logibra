(* Occurrences in original token order. A converted dyad has the
   head before all participants. Otherwise the first name precedes it. *)
type position = { participant : Ground_terms.participant; span : Source.span }
type t = {
  id : int;
  relation : Ground_terms.relation;
  head : Source.span;
  positions : position list;
  present : bool;
  converted : bool;
}

let locate b ~id ~text ~span (t : Ground_terms.literal) =
  Derive.consume_work b (512 + 16 * String.length text + 256 * snd t.relation);
  let tokens = Notation.tokenize text in
  let names = Array.fold_right (fun (tok:Notation.token) acc ->
      match tok.kind with
      | Tok_name a ->
          let start_offset = tok.pos and end_offset = tok.end_pos in
          let location = if id = 0 then
              Source.span_of_range text (Source.range ~start_offset ~end_offset)
            else Source.within_line span ~start_offset ~end_offset in
          ((a.text, a.singular),location)::acc
      | _ -> acc) tokens [] in
  let ((_,head), people) =
    match names with
    | h::rest when t.converted -> h,rest
    | first::h::rest -> h,first::rest
    | _ -> failwith "incomplete relation source"
  in
  let positions = List.map2 (fun (participant:Ground_terms.participant) (key,span) ->
      if participant.key <> key then failwith "misaligned participant";
      {participant;span}) t.participants people in
  {id;relation=t.relation;head;positions;present=t.present;converted=t.converted}
