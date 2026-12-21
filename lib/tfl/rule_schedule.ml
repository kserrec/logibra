(* An output with TFL constraints may affect any predicate, even
   difference. Only declaration-only, single-sign writes can be isolated. *)
open Rule_syntax
type t = {
  groups : rule list list;
  stable : symbol -> bool;
  isolated : bool;
}

let components budget rules =
  let nodes = Array.of_list rules in
  let n = Array.length nodes in
  let forward = Array.make n [] and reverse = Array.make n [] in
  Array.iteri (fun j reader ->
      let inputs = List.fold_left (fun set p -> Symbols.add p.predicate set)
          Symbols.empty reader.conditions in
      Array.iteri (fun i writer ->
          pay budget 2;
          if Symbols.mem writer.output.predicate inputs then (
            forward.(i) <- j::forward.(i);
            reverse.(j) <- i::reverse.(j))) nodes) nodes;
  let seen = Array.make n false and order = ref [] in
  let rec visit i =
    if not seen.(i) then (
      seen.(i) <- true;
      List.iter visit forward.(i);
      order := i :: !order)
  in
  for i=0 to n-1 do visit i done;
  let rec collect acc i =
    if not seen.(i) then acc
    else (
      seen.(i) <- false;
      List.fold_left collect (nodes.(i)::acc) reverse.(i))
  in
  List.filter_map (fun i -> match collect [] i with
      | [] -> None
      | group -> Some (List.sort (fun a b -> Int.compare a.id b.id) group)) !order

let create budget ~incremental ctx rules =
  let isolated = incremental && feedback ctx rules=None in
  let outputs = List.fold_left (fun set r -> Symbols.add r.output.predicate set)
      Symbols.empty rules in
  let stable symbol = isolated && not (Symbols.mem symbol outputs) in
  let groups = if isolated then components budget rules else [rules] in
  {groups;stable;isolated}

let pending schedule changed =
  match changed with
  | Some symbols when schedule.isolated ->
      let reads r = List.exists (fun p -> Symbols.mem p.predicate symbols) r.conditions in
      List.filter (List.exists reads) schedule.groups
  | _ -> schedule.groups

let poll cancelled round groups =
  if cancelled () then (
    let group rules = String.concat "," (List.map (fun r -> string_of_int r.id) rules) in
    let ids = String.concat " / " (List.map group groups) in
    let where = Printf.sprintf "round %d" round in
    let pending = if ids="" then "final check" else "pending rule components " ^ ids in
    reject ~kind:Incomplete_search where "" ("Cancelled before completion, " ^ pending))
