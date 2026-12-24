(* Private driver. Construct the request from independently supplied inputs. *)
open Tfl
open Evidence_data
module J = Yojson.Basic
open J.Util

let text k j = member k j |> to_string
let strings k j = member k j |> to_list |> List.map to_string
let statement = function
  | `List [`String "count"; `Int n; `String body] -> Numerical.count n body
  | `List [`String "exactly"; `Int n; `String body] -> Numerical.exactly n body
  | _ -> invalid_arg "statement"

let request j =
  match text "task" j with
  | "classes" -> Signed_find {source=text "source" j; query=text "query" j;
                              limit=Derive.default_max_work}
  | "routes" ->
      let rules = member "rules" j |> to_list |> List.map (fun r ->
          Rule_syntax.{body=strings "body" r; head=text "head" r}) in
      Selection (text "source" j, rules, strings "conditions" j, strings "columns" j)
  | "counts" -> Numerical_exact {
      premises=member "premises" j |> to_list |> List.map statement;
      goal=statement (member "goal" j)}
  | _ -> invalid_arg "task"

let replay j =
  let expected = match member "expected" j with `Null -> None | x -> Some (request x) in
  let max_work = member "limit" j |> to_int_option in
  match Evidence.replay ?expected ?max_work (text "wire" j) with
  | Ok _ -> "verified"
  | Error Different_request -> "different"
  | Error Invalid -> "invalid"
  | Error Limit -> "limit"
  | Error Incompatible -> "incompatible"
  | Error (Failure f) -> failwith f.message

let selection source rules conditions columns =
  let program = Result.get_ok (Runtime.compile source) in
  match Support_query.select ~rules program conditions ~columns with
  | Error f -> `Assoc ["status", `String (Safe.kind_name f.kind)]
  | Ok selection ->
      let row = List.hd selection.rows in
      let check = List.hd row.checks in
      let ids = List.filter_map (fun (s : Support.step) ->
          match s.reason with
          | Applied a when List.mem s.id check.support || List.mem s.id check.opposition ->
              Some (`Int a.rule_id)
          | _ -> None) selection.evidence.steps in
      if List.length selection.rows <> 1 || List.length row.checks <> 1 then
        invalid_arg "single-case policy expected";
      `Assoc ["status", `String "ok"; "state", `String (Support.name check.state);
              "ids", `List ids; "work", `Int selection.work]

let policy input =
  match request input with
  | Selection (source, rules, conditions, columns) -> selection source rules conditions columns
  | _ -> invalid_arg "selection expected"

exception Refused of string * string

let runtime = function
  | Ok value -> value
  | Error (f:Safe.failure) -> raise (Refused (Safe.kind_name f.kind, f.message))

let verified = function
  | Ok value -> value
  | Error Evidence.Limit -> raise (Refused ("evidence-limit", "verification budget"))
  | Error _ -> failwith "record failed verification"

let compile = function
  | Ok value -> value
  | Error ((f:Safe.failure)::_) -> raise (Refused (Safe.kind_name f.kind, f.message))
  | Error [] -> failwith "missing compiler error"

let solve req program =
  match req with
  | Signed_find {query; limit; _} ->
      let r = runtime (Runtime.Signed.find ~max_work:limit (Option.get program) query) in
      let answer = List.map (fun (b:Runtime.Signed.binding) ->
          let v = Answer_policy.verdict b.evidence.result.answer in
          fst b.candidate.key, `String (Runtime.answer_verdict_name v)) r.rows in
      let status = match r.coverage with Complete -> "ok"
        | Partial {reason=Work_limit;_} -> "partial-work"
        | Partial {reason=Ground_size;_} -> "partial-ground" in
      status, `Assoc answer, r.spent, Signed_rows r
  | Selection (_,rules,conditions,columns) ->
      let r = runtime (Support_query.select ~rules (Option.get program) conditions ~columns) in
      let answer = List.map (fun (g:Support_query.group) ->
          String.concat " " (List.map fst g.values), `String (Support.name g.state)) r.groups in
      "ok", `Assoc answer, r.work, Groups r
  | Numerical_exact {premises;goal} ->
      let r = runtime (Numerical.Exact.ask ~premises ~goal ()) in
      "ok", `String (Runtime.answer_verdict_name (Exact_counting.verdict r)),
      r.work, Numerical_decision r.certificate
  | _ -> invalid_arg "benchmark request"

let peak_kib () =
  let channel = open_in "/proc/self/status" in
  let rec scan () =
    let line = input_line channel in
    if String.starts_with ~prefix:"VmHWM:" line then Scanf.sscanf line "VmHWM: %d kB" Fun.id
    else scan () in
  Fun.protect ~finally:(fun () -> close_in channel) scan

let benchmark j =
  let fields = ref [] in
  let add k v = fields := (k,v) :: !fields in
  let phase = ref "prepare" in
  let timed name f =
    phase := name;
    let start = Unix.gettimeofday () in
    let finish () = add name (`Float ((Unix.gettimeofday () -. start) *. 1000.)) in
    Fun.protect ~finally:finish f in
  let measure () =
    let req = timed "prepare" (fun () -> request j) in
    let program = match req with
      | Numerical_exact _ -> None
      | _ -> Some (timed "compile" (fun () -> compile (Runtime.compile (text "source" j)))) in
    let ask () = solve req program in
    let (status,answer,work,proof) as first = timed "first" ask in
    add "answer" answer;
    add "work" (`Int work);
    let n = if member "detail" j = `Bool true then 9 else 2 in
    let repeat name fn =
      phase := name;
      add name (`List (List.init n (fun _ ->
          let start = Unix.gettimeofday () in
          let check = fn () in
          let elapsed = Unix.gettimeofday () -. start in
          check ();
          `Float (elapsed *. 1000.)))) in
    repeat "warm" (fun () -> let result = ask () in fun () ->
        if result <> first then failwith "nondeterministic query");
    if status = "ok" then (
      (match member "add" j, member "replacement" j with
       | `String fact, _ ->
           let s = Result.get_ok (Session.compile (text "source" j)) in
           let edited = timed "session_edit" (fun () -> Result.get_ok (Session.apply s (Add fact))) in
           let src = Session.source edited in
           let r = request (`Assoc (("source",`String src)::List.remove_assoc "source" (to_assoc j))) in
           let changed = timed "after_edit" (fun () -> solve r (Some (Session.runtime edited))) in
           let rebuilt = timed "rebuild" (fun () ->
               solve r (Some (compile (Runtime.compile src)))) in
           if changed <> rebuilt then failwith "session differs";
           let state,value,_,_ = changed in
           add "edited" value; add "edit_status" (`String state)
       | _, (`Assoc _ as other) ->
           let changed = timed "replace_rule" (fun () -> solve (request other) program) in
           let state,value,_,_ = changed in
           add "edited" value; add "edit_status" (`String state)
       | _ -> ());
      let check () = verified (Evidence.check req proof) in
      let checked = timed "check" check in
      let export () = verified (Evidence.export checked) in
      let wire = timed "export" export in
      add "bytes" (`Int (String.length wire));
      let verify () = verified (Evidence.replay ~expected:req wire) in
      ignore (timed "replay" verify);
      if n=9 then (
        add "wire" (`String wire);
        repeat "checks" (fun () -> ignore (check ()); fun () -> ());
        repeat "exports" (fun () -> let output = export () in fun () ->
            if output <> wire then failwith "unstable export");
        repeat "replays" (fun () -> ignore (verify ()); fun () -> ())
      ));
    add "status" (`String status) in
  (try measure () with Refused (kind,message) ->
     add "status" (`String kind); add "phase" (`String !phase); add "reason" (`String message));
  if member "peak" j = `Bool true then add "peak_kib" (`Int (peak_kib ()));
  `Assoc !fields

let () =
  try while true do
    let j = J.from_string (read_line ()) in
    match member "mode" j with
    | `String "bench" -> print_endline (J.to_string (benchmark j))
    | `String "policy" -> print_endline (J.to_string (policy j))
    | _ -> print_endline (replay j)
  done with End_of_file -> ()
