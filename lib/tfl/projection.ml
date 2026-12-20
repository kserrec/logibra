(* Group by structural catalog keys, never by denotations. Row indices
   keep the full evidence and each hidden witness available once. *)
module Index = Map.Make (String)
module Keys = Map.Make (struct type t = Atomic.atom list let compare = compare end)
type group = { values : Atomic.atom list; witnesses : int list }

let columns budget variables requested =
  let where = "projection" in
  let rec read index positions = function
    | [] -> Ok (List.rev positions)
    | name::rest ->
        Derive.consume_work budget
          (128 + 8 * min Safe.max_program_bytes (String.length name));
        match Index.find_opt name index with
        | Some i when not (Query_plan.hidden name) ->
            read (Index.remove name index) (i::positions) rest
        | _ -> Query_plan.failure where Name_resolution
                 "Expected distinct, visible, bound columns"
  in
  Safe.guard ~where (fun () ->
      Derive.consume_work budget (128 + 64 * List.length variables);
      let index = List.mapi (fun i x -> x,i) variables |> List.to_seq |> Index.of_seq in
      read index [] requested) |> Result.join

let reserve budget positions assignment =
  (* Pay before retaining any row, so an exhausted assignment can
     never remove or truncate evidence for an earlier group. *)
  Derive.consume_work budget (128 + 16 * List.length assignment);
  let row = Array.of_list assignment in
  List.iter (fun i ->
      let _, (entry:Object_catalog.entry) = row.(i) in
      Derive.consume_work budget (128 + 8 * String.length (fst entry.key))) positions

let collect positions rows =
  let groups = ref Keys.empty and order = ref [] and conflicts = ref [] in
  List.iteri (fun index (binding,verdict) ->
      match verdict with
      | Answer_policy.No | Open -> ()
      | Conflict -> conflicts := index :: !conflicts
      | Yes ->
          let row = Array.of_list binding in
          let key = List.map (fun i ->
              let _,(e:Object_catalog.entry) = row.(i) in e.key) positions in
          let previous = match Keys.find_opt key !groups with
            | Some rows -> rows
            | None -> order := key :: !order; [] in
          groups := Keys.add key (index::previous) !groups) rows;
  List.rev_map (fun values -> {values;witnesses=List.rev (Keys.find values !groups)}) !order,
  List.rev !conflicts
