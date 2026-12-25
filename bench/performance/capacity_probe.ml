(* Private client appended to the shared request, diagnostic and clock
   helpers in probe.ml. Run each observation in a fresh child. *)
let timed stages label f =
  let before = Gc.quick_stat () and bytes = Gc.allocated_bytes () in
  let cpu = Sys.time () and wall = now () in
  let value = f () in
  let elapsed = now () -. wall and used = Sys.time () -. cpu in
  let allocated = Gc.allocated_bytes () -. bytes and after = Gc.quick_stat () in
  stages := (label, `Assoc [
      "wall_ms",`Float (elapsed *. 1000.); "cpu_ms",`Float (used *. 1000.);
      "allocated",`Float allocated;
      "minor_gc",`Int (after.minor_collections - before.minor_collections);
      "major_gc",`Int (after.major_collections - before.major_collections)]) :: !stages;
  value

let select ?max_work req program =
  match req with
  | Selection (_,rules,conditions,columns) ->
      Support_query.select ?max_work ~rules program conditions ~columns
  | _ -> invalid_arg "selection"

let source_of = function
  | Selection (source,_,_,_) -> source
  | _ -> invalid_arg "selection"

let other = function
  | Selection (source,rules,conditions,columns) ->
      Selection (source ^ "\n",rules,conditions,columns)
  | _ -> invalid_arg "selection"

let measure req max_work =
  let stages = ref [] in
  let start = now () and cpu = Sys.time () and bytes = Gc.allocated_bytes () in
  let p = timed stages "compile" (fun () -> compile (source_of req)) in
  let answer = timed stages "solve" (fun () -> select ~max_work req p) in
  let status,wire = match answer with
    | Error _ -> "refused",""
    | Ok r ->
        let result = timed stages "check" (fun () ->
            Evidence.check_detailed ~max_work req (Groups r)) in
        match result with
        | Error (Evidence.Failure {kind=Resource_limit;message;_}) -> message,""
        | Error _ -> failwith "unexpected evidence error"
        | Ok t ->
            let wire = timed stages "export" (fun () -> checked (Evidence.export t)) in
            let replayed = timed stages "replay" (fun () ->
                checked (Evidence.replay ~max_work ~expected:req wire)) in
            require (Evidence.evidence replayed = Groups r) "replayed selection";
            "complete",wire in
  let elapsed = now () -. start and used = Sys.time () -. cpu in
  let allocation = Gc.allocated_bytes () -. bytes in
  Gc.full_major ();
  let live = (Gc.stat ()).live_words in
  let peak_kib = peak () in
  (* Outside the timed interval. Observe the one charge the independent
     model does not implement, in a new database with its own budget. *)
  let budget = Derive.create_work_budget ~limit:max_work () in
  ignore (Support.index budget p);
  let outcome = match answer with
    | Ok r -> ["work",`Int r.work; "steps",`Int (List.length r.evidence.steps);
               "rows",`Int (List.length r.rows)]
    | Error f -> ["diagnostic",`Assoc (describe (Error f))] in
  print_endline (J.to_string (`Assoc ([
      "status",`String status; "index",`Int (budget.limit-budget.remaining);
      "bytes",`Int (String.length wire); "stages",`Assoc (List.rev !stages);
      "wall_ms",`Float (elapsed *. 1000.); "cpu_ms",`Float (used *. 1000.);
      "allocated",`Float allocation; "live_words",`Int live; "peak_kib",`Int peak_kib]
      @ outcome)));
  print_string wire

let refusal expected = function
  | Error {Safe.kind=Resource_limit;message;_} ->
      require (message=Derive.work_limit_message expected) "wrong work stop"
  | _ -> failwith "expected a work refusal"

let audit req work wire =
  let p = compile (source_of req) in
  let select_at max_work = select ~max_work req p in
  refusal Derive.default_max_work (select req p);
  refusal (work-1) (select_at (work-1));
  let exact = Result.get_ok (select_at work) in
  require (exact.work=work && select_at (work+1)=Ok exact) "work boundary";
  require (Evidence.replay ~expected:req ~max_work:(work-1) wire=Error Evidence.Limit)
    "underfunded replay";
  require (Evidence.replay ~expected:(other req) ~max_work:work wire=Error Evidence.Different_request)
    "wrong request";
  let checked_proof = checked (Evidence.replay ~expected:req ~max_work:work wire) in
  require (Evidence.evidence checked_proof=Groups exact &&
           checked (Evidence.export checked_proof)=wire) "cross replay";
  require (Evidence.export ~max_bytes:(String.length wire-1) checked_proof=Error Evidence.Limit)
    "underfunded export"

let () =
  let req = request (J.from_string (read_line ())) in
  let limit = int_of_string Sys.argv.(2) in
  match Sys.argv.(1) with
  | "sample" -> measure req limit
  | "audit" -> audit req limit (read_line ())
  | "negative" ->
      let original = read_line () in
      let verify = Evidence.replay_detailed ~expected:req in
      ignore (checked (verify original));
      for _ = 1 to limit do
        require (verify (read_line ())=Error Evidence.Invalid) "bad proof accepted"
      done;
      let stale = read_line () in
      ignore (checked (Evidence.replay_detailed stale));
      require (verify stale=Error Evidence.Different_request) "stale evidence";
      require (checked (Evidence.export (checked (verify original)))=original) "recovery"
  | "strict" ->
      let p = compile (source_of req) in
      let original = select req p in
      refusal Derive.default_max_work original;
      require (select ~max_work:limit req p=original) "work clamp";
      let wire = read_line () in
      let verify max_work = Evidence.replay_detailed ~max_work ~expected:req wire in
      (match verify limit with
       | Error (Evidence.Failure f) ->
           refusal Derive.default_max_work (Error f);
           require (verify Derive.default_max_work=Error (Evidence.Failure f)) "replay clamp"
       | _ -> failwith "unexpected strict replay")
  | _ -> invalid_arg "mode"
