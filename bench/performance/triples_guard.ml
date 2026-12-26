let instantiate b a major minor substitution =
  pay b (weight major+weight minor+weight a.goal);
  if incompatible a major minor then None
  else matched b a major minor substitution

let find b a =
  let tail_count=List.length a.premises-1 in
  let with_major major =
    let with_minor minor =
      match a.goal.claim.predicate,a.premises with
      | Class _,_ -> instantiate b a major minor None
      | Relation _,[] -> None
      | Relation _,first::rest ->
          let cost=weight major+weight minor+weight a.goal in
          let tail () =
            List.find_map (fun rule -> instantiate b a major minor (Some rule)) rest in
          pay b cost;
          if incompatible a major minor then (
            (* No alignment or rule charge on this branch. If the
               remaining debits don't fit, retain the first failure. *)
            if tail_count=0 then None
            else if cost<=b.Derive.remaining/tail_count then (
              pay b (cost*tail_count);
              None)
            else tail ())
          else
            match matched b a major minor (Some first) with
            | Some _ as proof -> proof
            | None -> tail () in
    List.find_map with_minor a.premises in
  List.find_map with_major a.premises
