(* Inserted into Counting_decision in private builds only. The original
   matrix and all evidence checking stay intact. *)
exception Dense
exception Split of int

let solve_matrix b names rows rhs =
  let dense () = Region_automaton.solve b rhs (matrix b names rows) in
  let k=List.length names and m=Array.length rows in
  let cost=12+4*m in
  if k<8 || k>=Sys.int_size-1 || 1 lsl k > b.Derive.remaining / cost then dense ()
  else
    let n=1 lsl k in
    let reserve=n*cost in
    let after=b.remaining-reserve in
    let positions=List.fold_left (fun map name ->
        Positions.add name (1 lsl Positions.cardinal map) map) Positions.empty names in
    (* For each row, traversals agreeing on the bits already inspected
       have the same short circuits. An unknown bit splits that set in
       two equal halves. Bill only the complete paths. *)
    let possible mask known charge =
      let rec mem l =
        let inside=match l.cls with
          | Class name ->
              charge (4+String.length name);
              let bit=Positions.find name positions in
              if bit land known=0 then raise_notrace (Split bit);
              mask land bit<>0
          | Both parts -> charge 2; List.for_all mem parts in
        inside=l.positive in
      mem in
    let price left r =
      let fuel=ref (min 4096 (n/2)) in
      let rec walk mask known copies =
        let amount=ref 0 in
        let charge x =
          if !fuel=0 || x> !left- !amount then raise_notrace Dense;
          decr fuel; amount:= !amount+x in
        match r.coefficient (possible mask known charge) with
        | _ ->
            if !amount> !left/copies then raise_notrace Dense;
            left:= !left-copies* !amount
        | exception Split bit ->
            let seen=known lor bit in
            walk mask seen (copies/2);
            walk (mask lor bit) seen (copies/2) in
      walk 0 0 n in
    let attempt () =
      (* The speculative prefix is capped even for expensive literals.
         A miss never consumes the caller's budget. *)
      let scratch={b with remaining=min reserve after} in
      let single=ref 0 in
      let test mask =
        let mem=possible mask (n-1) (pay scratch) in
        let col=Array.map (fun r -> r.coefficient mem) rows in
        single:= !single+4*m;
        Region_automaton.single scratch rhs mask col in
      try
        for mask=0 to 15 do test mask done;
        raise_notrace Dense
      with Region_automaton.Found witness ->
        let left=ref (after- !single) in
        Array.iter (price left) rows;
        pay b (b.remaining- !left);
        Model witness in
    match attempt () with
    | answer -> answer
    | exception (Dense | Derive.Work_limit_exceeded _) -> dense ()
