(* Linked with the definitions from probe.ml in each separate build. *)
module S = Runtime.Signed
let cap = Derive.default_max_work
let int n = `Int n
let ints ns = `List (List.map int ns)

(* Compute the expected scan with standalone calls only. These fixtures
   all have an atomic Reader predicate, with the source charge in bytes. *)
let prediction program query =
  let template = Result.get_ok (S.parse_find program query) in
  let predicate = Notation.print_signed_term template.predicate in
  require (predicate="+Reader") "unexpected predicate";
  let base = Result.get_ok (S.consistency program) in
  require (S.verify_consistency program base=Ok true) "base replay";
  let candidates = Runtime.named_objects program in
  let reserve = List.fold_left (fun n (c:Object_catalog.entry) ->
      n + 512 + 6 * String.length (fst c.key))
      (1024 + 16 * String.length query + 1) candidates in
  let rec ground spent acc = function
    | [] -> List.rev acc, None
    | (c:Object_catalog.entry)::tail ->
        let name,singular = c.key in
        let claim = "±" ^ Notation.print_term (Ast.Atom {name;singular}) ^ predicate in
        let answer = Result.get_ok (S.ask program claim) in
        require (S.verify_answer program claim answer=Ok true) "ground replay";
        let total = spent + 128 + String.length name + String.length predicate + answer.work in
        if total > cap then List.rev acc, Some answer.work
        else ground total ((total,S.{candidate=c;evidence=answer})::acc) tail in
  let start = base.work + reserve in
  let rows,blocked = ground start [] candidates in
  let expected limit =
    let limit = min limit cap in
    if limit < start then None else
    let prefix = List.filter_map (fun (cost,r) -> if cost <= limit then Some r else None) rows in
    let unchecked = List.filteri (fun i _ -> i >= List.length prefix) candidates in
    let coverage,spent = match unchecked with
      | [] -> S.Complete, List.fold_left (fun _ (cost,_) -> cost) start rows
      | _ -> S.Partial {reason=Work_limit;unchecked},limit in
    Some S.{template;base;limit;spent;coverage;rows=prefix} in
  let costs = List.map (fun (_,r) -> r.S.evidence.work) rows in
  let events = start :: List.map fst rows in
  let cuts = List.sort_uniq Int.compare
      (0::1::List.concat_map (fun n -> [n-1;n;n+1]) (cap::events)) in
  let blocked_cost = match blocked with None -> `Null | Some n -> int n in
  expected, cuts, ["base",int base.work; "reserve",int reserve;
    "costs",ints costs; "blocked",blocked_cost; "thresholds",ints events;
    "consistent",`Bool (match base.result with Model _ -> true | Closed _ -> false)]

let boundaries_for program query first count =
  let expected,cuts,info = prediction program query in
  let verify n =
    match expected n, S.find ~max_work:n program query with
    | None, Error {kind=Resource_limit;_} -> -1
    | Some correct, Ok actual when correct=actual -> List.length actual.rows
    | _ -> failwith ("prefix, work, proof or suffix at " ^ string_of_int n) in
  let selected = List.filteri (fun i _ -> first<=i && i<first+count) cuts in
  let checks = List.map (fun n -> `List [int n; int (verify n)]) selected in
  ignore (verify cap);
  `Assoc (("cuts",`List checks)::("length",int (List.length cuts))::info)

(* PROFILE *)

let () =
  let data = J.from_string (read_line ()) in
  let query = member "query" data |> to_string in
  let program = compile (member "source" data |> to_string) in
  let result = match Sys.argv.(1) with
    | "bounds" -> boundaries_for program query (int_of_string Sys.argv.(2)) (int_of_string Sys.argv.(3))
    | "unknown" ->
        (match S.find program query with
         | Error ({kind=Name_resolution;_} as e) -> `Assoc (describe (Error e))
         | _ -> failwith "missing predicate accepted")
    (* TRACE *)
    | _ -> invalid_arg "mode" in
  print_endline (J.to_string result)
