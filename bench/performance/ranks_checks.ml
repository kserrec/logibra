(* Native controls, deliberately outside the timing path. *)
let check j =
  let n=member "n" j |> to_int in
  let premises=member "premises" j |> to_list |> List.map to_string and goal=member "goal" j |> to_string in
  let request,solve = match member "op" j |> to_string with
    | "finite" ->
        let plain s=Scoped.Plain s in
        let premises=List.map plain premises and goal=plain goal in
        Finite (n,{premises;goal}),
        (fun limit -> Finite.ask ~size:n ~premises ~goal ~limit ()
                      |> Result.map (fun x -> Finite_answer x))
    | "carrier" ->
        Counted_finite (n,{premises;goal}),
        (fun max_work -> Counted_finite.ask ~size:n ~premises ~goal ~max_work ()
                         |> Result.map (fun x -> Counted_carrier x))
    | _ -> invalid_arg "op" in
  let wire=read_line () in
  let export proof=checked (Evidence.export proof) in
  let replay max_work=Evidence.replay ~max_work ~expected:request wire in
  let normal ()=checked (solve Derive.default_max_work) in
  let expected=normal () in
  let budgets key f=member key j |> to_list |> List.map to_int |> List.map f in
  let ask limit=match solve limit with
    | Error f -> `Assoc (describe (Error f))
    | Ok r -> require (r=expected) "different ask"; `String "ok" in
  let verdict = function
    | Error Evidence.Limit -> "limit"
    | Ok r when export r=wire -> "ok"
    | _ -> failwith "wrong verification result" in
  let verify max_work =
    let result=verdict (Evidence.check ~max_work request expected) in
    require (result=verdict (replay max_work)) "replay boundary";
    `String result in
  let asks=budgets "ask" ask in
  let checks=budgets "verify" verify in
  let invalid=List.init (member "damaged" j |> to_int) (fun _ ->
      match Evidence.replay ~expected:request (read_line ()) with
      | Error Evidence.Invalid -> `String "invalid"
      | _ -> failwith "damaged evidence") in
  let mismatch = match request with
    | Finite (n,q) -> Finite (n,{q with premises=[]})
    | Counted_finite (n,q) -> Counted_finite (n,{q with premises=[]})
    | _ -> assert false in
  require (Evidence.replay ~expected:mismatch wire=Error Evidence.Different_request) "changed premises";
  require (export (checked (Evidence.check request (normal ())))=wire &&
           export (checked (replay Derive.default_max_work))=wire) "recovery";
  `Assoc ["asks",`List asks;"checks",`List checks;"damaged",`List invalid;
          "mismatch",`Bool true;"recovered",`Bool true]

let () = print_endline (J.to_string (check (J.from_string (read_line ()))))
