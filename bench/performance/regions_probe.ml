(* Standalone Murphree client. The builder supplies the 40.1 timer and Meter. *)
module X = Numerical.Exact
module E = Exact_counting
open Answer_policy

let statement = function
  | `List [`String "count";`Int n;`String s] -> Numerical.count n s
  | `List [`String "exactly";`Int n;`String s] -> Numerical.exactly n s
  | _ -> invalid_arg "statement"

let j = J.from_string (read_line ())
let premises = List.map statement (member "premises" j |> to_list)
let goal = statement (member "goal" j)
let req = Numerical_exact {premises;goal}
let solve () = X.ask ~premises ~goal ()

let refused = function
  | Error {Safe.kind=Safe.Resource_limit;_} -> true
  | _ -> false

let boundaries (r:_ E.report) wire =
  let ask max_work=X.ask ~premises ~goal ~max_work () in
  let cert=r.certificate in
  let verify max_work=X.verify ~premises ~goal ~max_work cert in
  let rec first lo hi =
    if hi-lo=1 then hi else
    let mid=(lo+hi)/2 in
    match verify mid with
    | Ok true -> first lo mid
    | x when refused x -> first mid hi
    | _ -> failwith "verification threshold" in
  let v=first 0 r.work in
  require (refused (ask (r.work-1)) && refused (verify (v-1))) "short budget";
  List.iter (fun n ->
    require (ask (r.work+n)=Ok r && verify (v+n)=Ok true) "exact and adjacent") [0;1];
  let bad_model=Class_terms.[{classes=[];size=0}] in
  let damage = function
    | Closed (( _::xs)::rest) -> Closed (xs::rest)
    | Model _ -> Model bad_model
    | _ -> failwith "empty closure" in
  let reject answer =
    require (X.verify ~premises ~goal {cert with answer}=Ok false) "accepted altered proof" in
  (match cert.answer with
   | Inconsistent ((_::xs)::rest) -> reject (Inconsistent (xs::rest))
   | Compared a ->
       reject (Compared {a with positive=damage a.positive});
       reject (Compared {a with negative=damage a.negative})
   | _ -> failwith "missing initial state");
  let wrong=Numerical_exact {premises=goal::premises;goal} in
  require (Evidence.replay ~expected:wrong wire=Error Evidence.Different_request &&
           Evidence.replay ~expected:req ~max_work:(v-1) wire=Error Evidence.Limit &&
           checked (Evidence.export (checked (Evidence.replay ~expected:req ~max_work:v wire)))=wire)
    "expected request or replay boundary";
  (match read_line () with
   | original -> require (original=wire &&
       Evidence.export (checked (Evidence.replay ~expected:req original))=Ok wire) "cross replay"
   | exception End_of_file -> ());
  v

let result check = function
  | Error f ->
      require (solve ()=Error f) "unstable diagnostic";
      `Assoc (describe (Error f))
  | Ok (r:_ E.report) ->
      let wire=record req (Numerical_decision r.certificate) in
      let extra=if check then ["verify_work",`Int (boundaries r wire)] else [] in
      `Assoc (["status",`String (Runtime.answer_verdict_name (E.verdict r));
               "work",`Int r.work;"wire",`String wire]@extra)

let cost n expected =
  let answer,ask=bench n "ask" solve in
  require (answer=expected) "changed answer";
  let stage name f=snd (bench n name f) in
  match answer with
  | Error _ -> [ask]
  | Ok r ->
      let evidence=Numerical_decision r.certificate in
      let verify=stage "verify" (fun () -> checked (X.verify ~premises ~goal r.certificate)) in
      let proof,check=bench n "check" (fun () -> checked (Evidence.check req evidence)) in
      let wire,export=bench n "export" (fun () -> checked (Evidence.export proof)) in
      let replay=stage "replay" (fun () -> checked (Evidence.replay ~expected:req wire)) in
      [ask;verify;check;export;replay]

let profile n expected =
  Gc.full_major ();
  Meter.reset ();
  let bytes=Gc.allocated_bytes () and cpu=Sys.time () in
  let batch=Array.init n (fun _ -> Meter.one solve) in
  let elapsed=Sys.time ()-.cpu and used=Gc.allocated_bytes ()-.bytes in
  let detail=Meter.read n in
  Array.iter (fun x -> require (x=expected) "unstable profile") batch;
  ["profile",detail;"cpu_ms",`Float (elapsed*.1000./.float n);"allocated",`Float (used/.float n)]

let () =
  let mode=Sys.argv.(1) and n=int_of_string Sys.argv.(2) in
  let initial=solve () in
  let extra=match mode with
    | "check" -> []
    | "profile" -> profile n initial
    | "cost" ->
        let stats=cost n initial in
        Gc.full_major ();
        let live=(Gc.stat ()).live_words in
        ["stages",`Assoc stats;"live",`Int live;"peak",`Int (peak ())]
    | _ -> invalid_arg "mode" in
  let data=result (mode="check") (Sys.opaque_identity initial) in
  print_endline (J.to_string (`Assoc (("result",data)::extra)))
