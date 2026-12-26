    (* Local to a resolved reading in a disposable copy of Decide.
       A nonzero coefficient cannot change after its final universal.
       Check missing particular keys at the root. Below it, only keys
       whose last universal was just assigned can become stranded. *)
    let last = Hashtbl.create 16 in
    Array.iteri (fun i occs ->
        List.iter (fun (key, _) -> Hashtbl.replace last key i) occs) u_occs;
    let endings = Array.mapi (fun i occs ->
        List.filter (fun (key, _) -> Hashtbl.find last key = i) occs) u_occs in
    let stranded total i =
      if i = 0 then
        Hashtbl.fold (fun key amount found ->
            found || (amount <> 0 && not (Hashtbl.mem last key))) total false
      else
        List.exists (fun (key, _) ->
            match Hashtbl.find_opt total key with None | Some 0 -> false | _ -> true)
          endings.(i - 1)
    in
    (* The root has already been charged. For d remaining variables,
       the number of descendants is 4 * (1 + descendants (d - 1)).
       Saturate before large powers can overflow. *)
    let descendants = Array.make (n_u + 1) 0 in
    for d = 1 to n_u do
      descendants.(d) <- min cancellation_node_budget (4 * (1 + descendants.(d - 1)))
    done;
    let skip i =
      let omitted = min !budget descendants.(n_u - i) in
      budget := !budget - omitted;
      if !budget <= 0 then raise Budget_exhausted;
      false
    in
