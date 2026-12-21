(* A spanning forest over written positive identities. Each non-root
   points to its parent and the premise that justifies this edge. *)
open Rule_syntax
module Names = Atomic.Atoms
type link = { root:Atomic.atom; via:(Atomic.atom * int) option }

let forest budget catalog facts =
  let connect x y id edges =
    let prior = Option.value ~default:[] (Names.find_opt x edges) in
    Names.add x ((y,id)::prior) edges in
  let edges = List.fold_left (fun acc ((o:Runtime.occurrence),key) ->
      match key with
      | {symbol=Identity;positive=true;names=[x;y]} ->
          acc |> connect x y o.id |> connect y x o.id
      | _ -> acc) Names.empty facts in
  let links = ref Names.empty and queue = Queue.create () in
  let add root x via =
    if not (Names.mem x !links) then (
      pay budget (128 + String.length (fst root) + String.length (fst x));
      links := Names.add x {root;via} !links;
      Queue.add x queue) in
  List.iter (fun (entry:Object_catalog.entry) ->
      let root = entry.key in
      add root root None;
      while not (Queue.is_empty queue) do
        let x = Queue.take queue in
        List.iter (fun (y,id) -> add root y (Some (x,id)))
          (Option.value ~default:[] (Names.find_opt x edges))
      done) catalog;
  !links

let canonical links key =
  let names = List.map (fun k -> (Names.find k links).root) key.names in
  let names = match key.symbol,names with
    | Identity,[x;y] when compare x y > 0 -> [y;x]
    | _ -> names in
  {key with names}
