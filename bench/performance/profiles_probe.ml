type output =
  | Section of (string * string * string) list
  | Contract
  | Answer of (request * evidence, Safe.failure) result

let prepare j =
  let str k = member k j |> to_string in
  match str "op" with
  | "tour" ->
      let _,_,run = List.find (fun (s,_,_) -> s=str "name") Tour.examples in
      (fun () ->
         Tour_check.collected:=[];
         run ();
         let rows=List.rev !Tour_check.collected in
         Tour_check.collected:=[];
         Section rows)
  | "core" ->
      let doc = Core.J.from_file Core.corpus_path in
      require (Core.json_string "contract" doc=Core.contract) "contract";
      let case = Core.json_field "cases" doc |> Core.U.to_list
                 |> List.find (fun c -> Core.json_string "id" c=str "name") in
      (fun () -> Core.register_case case; Contract)
  | op ->
      let premises=member "premises" j |> to_list |> List.map to_string
      and goal=str "goal" and n=member "n" j |> to_int in
      let a={premises;goal} in
      let wrap req f result = Answer (Result.map (fun r -> req,f r) result) in
      match op with
      | "legacy" -> (fun () -> Safe.check ~premises ~conclusion:goal
                               |> wrap (Legacy_argument a) (fun r -> Argument_result r))
      | "finite" ->
          let plain s=Scoped.Plain s in
          let premises=List.map plain premises and goal=plain goal in
          (fun () -> Finite.ask ~size:n ~premises ~goal ()
                     |> wrap (Finite (n,{premises;goal})) (fun r -> Finite_answer r))
      | "carrier" -> (fun () -> Counted_finite.ask ~size:n ~premises ~goal ()
                                |> wrap (Counted_finite (n,a)) (fun r -> Counted_carrier r))
      | "general" -> (fun () -> Counted_general.ask ~premises ~goal ()
                                |> wrap (Counted_general a)
                                     (fun (r:Counted_general.report) -> Counted_decision r.certificate))
      | "binary" -> (fun () -> Binary.ask ~premises ~goal ()
                               |> wrap (Binary a) (fun r -> Binary_answer r))
      | "modal" -> (fun () -> Modal_tableau.derive ~premises ~goal ()
                              |> wrap (Modal a)
                                   (fun (r:Modal_tableau.report) -> Modal_tableau r.certificate))
      | "relevance" -> (fun () -> Relevance.analyze ~max_proofs:n ~premises ~goal ()
                                  |> wrap (Relevance (n,a)) (fun r -> Relevance_report r))
      | "synthetic" -> (fun () -> Synthetic.derive ~profile:Synthetic.Alpha ~premises ~goal ()
                                  |> wrap (Synthetic (Synthetic.Alpha,a)) (fun r -> Synthetic_report r))
      | _ -> invalid_arg op

let measured n solve =
  let expected = solve () in
  let answers = Array.make n expected in
  Gc.full_major ();
  M.reset ();
  let start=Sys.time () and bytes=Gc.allocated_bytes () in
  for i=0 to n-1 do answers.(i)<-solve () done;
  let total=Sys.time ()-.start and amount=Gc.allocated_bytes ()-.bytes in
  let stages=M.read n in
  Array.iter (fun v -> require (v=expected) "unstable") answers;
  let per x=`Float (x/.float n) in
  expected,["stages",stages;"cpu_ms",per (1000.*.total);"allocated",per amount]

let () =
  let solve=prepare (J.from_string (read_line ())) in
  let n=int_of_string Sys.argv.(2) and mode=Sys.argv.(1) in
  let stages=ref [] in
  let time label f =
    if mode="cost" then (
      let r,stage=bench n label f in
      stages:=stage:: !stages; r)
    else f () in
  let answer,profile =
    if mode="profile" || mode="count" then measured n solve
    else time "ask" solve,[] in
  let result = match answer with
    | Contract -> ["status",`String "checked"]
    | Section rows ->
        let row (op,outcome,wire) = `List [`String op;`String outcome;`String wire] in
        ["status",`String "checked";"rows",`List (List.map row rows)]
    | Answer (Error e) -> describe (Error e)
    | Answer (Ok (req,proof)) ->
        let evidence=time "check" (fun () -> checked (Evidence.check req proof)) in
        let wire=time "export" (fun () -> checked (Evidence.export evidence)) in
        let input=if mode="cross" then read_line () else wire in
        let replayed=time "replay" (fun () -> checked (Evidence.replay ~expected:req input)) in
        require (checked (Evidence.export replayed)=wire && wire=input) "record";
        let other=Legacy_argument {premises=[];goal="-Wrong+Wrong"} in
        require (Evidence.replay ~expected:other input=Error Evidence.Different_request) "substitution";
        let s=Evidence.summary replayed in
        ["status",`String s.outcome;"operation",`String s.operation;"wire",`String wire] in
  let costs = if mode="cost" then ["stages",`Assoc (List.rev !stages)] else profile in
  let usage = if costs=[] then [] else
      ["live_words",`Int (Gc.stat ()).live_words;"peak_kib",`Int (peak ())] in
  print_endline (J.to_string (`Assoc (("result",`Assoc result)::(costs@usage))))
