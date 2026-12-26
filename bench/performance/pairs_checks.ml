(* Standalone restricted boards and legacy evidence controls. *)
open Tfl
open Evidence_data
module J = Yojson.Basic
open J.Util

let require b what = if not b then failwith what
let checked = function Ok x -> x | Error _ -> failwith "expected success"
let ints xs = `List (List.map (fun i -> `Int i) xs)
let strings j k = member k j |> to_list |> List.map to_string
let output value = print_endline (J.to_string value)
let parse = Notation.parse_proposition

let board j =
  let int k = member k j |> to_int in
  let premises = strings j "premises" |> List.map (fun s -> Infer.canon_prop (parse s)) in
  let goal = member "goal" j |> to_string |> parse |> Infer.prop_key in
  let work_budget = Derive.create_work_budget ~limit:(int "work") () in
  let setup push = List.iter (fun p -> ignore (push p "premise" [])) premises in
  let hit i (line:Derive.sat_line) _ = if line.key=goal then Some i else None in
  let result =
    try
      let lines,found = Derive.saturate ~max_lines:(int "lines") ~work_budget
        ~size_cap:(int "size") ~rules:(strings j "rules") setup hit in
      let line (v:Derive.sat_line) = `List [`String v.key; `String v.rule; ints v.parents] in
      let index = match found with None -> `Null | Some i -> `Int i in
      ["status",`String "complete";"hit",index;"lines",`List (Array.map line lines |> Array.to_list)]
    with Derive.Work_limit_exceeded n ->
      require (n=int "work") "different work ceiling";
      ["status",`String "work_limit"] in
  output (`Assoc (("spent",`Int (work_budget.limit-work_budget.remaining))::result))

let evidence j =
  let premises = strings j "premises" and goal = member "goal" j |> to_string in
  let request = Legacy_argument {premises;goal} in
  let wire = read_line () in
  let answer = checked (Safe.check ~premises ~conclusion:goal) in
  let proof = Argument_result answer in
  let check max_work = Evidence.check ~max_work request proof in
  let replay max_work = Evidence.replay ~max_work ~expected:request wire in
  let exported r = require (checked (Evidence.export r)=wire) "changed evidence" in
  let limit = Derive.default_max_work in
  let spent = member "spent" j |> to_int in
  let ps = List.map parse premises and q = parse goal in
  let solve max_work = Decide.check_argument ~max_work ps q in
  require (try ignore (solve (spent-1)); false with
           | Derive.Work_limit_exceeded n -> n=spent-1) "work below";
  require (solve spent=answer && solve (spent+1)=answer) "work boundary";
  require (check (limit-1)=Error Evidence.Limit && replay (limit-1)=Error Evidence.Limit)
    "short saved work";
  let changed = Legacy_argument {premises=[];goal} in
  require (Evidence.replay ~expected:changed wire=Error Evidence.Different_request) "request";
  for _ = 1 to (member "damaged" j |> to_int) do
    require (Evidence.replay ~expected:request (read_line ())=Error Evidence.Invalid) "mutation"
  done;
  exported (checked (check (limit+1)));
  exported (checked (replay (limit+1)));
  output (`String "ok")

let () =
  let handle = if Sys.argv.(1)="evidence" then evidence else board in
  let rec loop () = match read_line () with
    | line -> handle (J.from_string line); loop ()
    | exception End_of_file -> () in
  loop ()
