  (* Local to one expand call. Never store a tree. The input and
     returned arrays are persistent keys of Counts, used read-only. *)
  let slots = Array.make 128 None in
  let transition depth compute counters child =
    let h = ref (depth * 65599 + child) in
    for j = 0 to Array.length counters - 1 do
      h := !h * 65599 + counters.(j)
    done;
    let slot = (!h lxor (!h lsr 13)) land (Array.length slots - 1) in
    match slots.(slot) with
    | Some (i, c, v, result) when i = depth && c = child && v = counters ->
        result
    | _ ->
        let result = compute counters child in
        slots.(slot) <- Some (depth, child, counters, result);
        result in
