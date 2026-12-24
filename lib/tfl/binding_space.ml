(* In first-variable order, the last variable varies fastest. The
   unchecked suffix is represented by its index and the same catalog.
   No allocation depends on the number of possible assignments. *)
let product ~where catalog variables =
  let names = Array.of_list catalog and reversed = List.rev variables in
  let width = Array.length names in
  let assignment index =
    let _, pairs = List.fold_left (fun (i,pairs) v ->
        i / width, (v,names.(i mod width))::pairs) (index,[]) reversed in
    pairs
  in
  let rec count total = function
    | [] -> Ok (total, assignment)
    | _::rest ->
        if width > 0 && total > Limits.assignments / width then
          Error (Safe.resource_failure ~where "Too many possible bindings")
        else count (total * width) rest
  in count 1 variables
