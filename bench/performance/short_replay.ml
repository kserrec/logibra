(* Diagnostic only. Timed loops run on the same immutable values. *)
module Key_costs = struct
  let values = Array.make 4096 (Infer.st Plus (Compound []))
  let used = ref 0
  let blocks = ref 0 and hits = ref 0 and collisions = ref 0 and large = ref 0
  let names = ref 0 and atoms = ref []
  let printing = ref 0. and lookup = ref 0. and classify = ref 0.

  let now () =
    let t = Unix.times () in t.tms_utime +. t.tms_stime
  let measure total fn =
    let start = now () in
    let result = fn () in
    total := !total +. (now () -. start);
    result

  let replay plain =
    let strings = Array.map Notation.print_signed_term values in
    Array.iteri (fun i st ->
      if not (plain st) || String.length strings.(i) > 256 then incr large) values;
    let table = Array.make 512 None in
    let find () =
      Array.iteri (fun i st ->
        let slot = Hashtbl.hash st mod Array.length table in
        match table.(slot) with
        | Some (other, _) when st = other -> incr hits
        | entry ->
            if Option.is_some entry then incr collisions;
            table.(slot) <- Some (st,strings.(i))) values in
    let print () =
      Array.iter (fun st -> ignore (Sys.opaque_identity (Notation.print_signed_term st))) values in
    if !blocks mod 2 = 0 then (measure printing print; measure lookup find)
    else (measure lookup find; measure printing print);
    let flat = ref [] in
    Array.iter (fun st ->
      Ast.iter_term_atoms (fun _ name _ ->
        if not (List.exists ((==) name) !atoms) then atoms := name :: !atoms;
        incr names;
        flat := name :: !flat) st.term) values;
    let ordered = Array.of_list (List.rev !flat) in
    measure classify (fun () ->
      Array.iter (fun s -> ignore (Sys.opaque_identity (Notation.is_bare_name s))) ordered);
    incr blocks;
    used := 0

  let record plain st =
    values.(!used) <- st;
    incr used;
    if !used = Array.length values then replay plain

  let report () =
    Printf.printf "replay %d %d %d %d %d %d %d %.6f %.6f %.6f\n%!"
      !blocks !used !hits !collisions !large !names (List.length !atoms)
      !printing !lookup !classify;
    List.iter (fun r -> r := 0) [blocks;used;hits;collisions;large;names];
    List.iter (fun r -> r := 0.) [printing;lookup;classify];
    atoms := []
end
