(* Separate clients for matrix checks, split profiles and work limits. *)
open Tfl
open Evidence_data
module J = Yojson.Basic
open J.Util

let ok = function Ok x -> x | Error _ -> failwith "expected success"
let require b s = if not b then failwith s
let output j = print_endline (J.to_string j)
let limit = Derive.default_max_work
let handle mode j =
  let premises=member "premises" j |> to_list |> List.map to_string in
  let goal=member "goal" j |> to_string in
  let ask max_work = Counted_general.ask ~max_work ~premises ~goal () in
  let r=ok (ask limit) in
  let c=r.certificate in
  let request=Counted_general {premises;goal} in
  let check max_work=Evidence.check ~max_work request (Counted_decision c) in
  let export e=ok (Evidence.export e) in
  let status=match Answer_policy.verdict c.answer with
    | Yes -> "yes" | No -> "no" | Conflict -> "conflict" | Open -> "open" in
  match mode with
  | "small" ->
      require (ok (Counted_general.verify ~premises ~goal c)) "small replay";
      output (`Assoc ["status",`String status;"work",`Int r.work])
  | "split" ->
      Gc.full_major ();
      for _=1 to member "batch" j |> to_int do
        require (ok (ask limit)=r) "split answer"
      done;
      let wire=read_line () in
      require (export (ok (check limit))=wire) "split bytes";
      output (`Int r.work)
  | "budgets" ->
      let wire=read_line () in
      let check_work=member "verify" j |> to_int in
      require (member "work" j |> to_int = r.work) "work";
      let replay max_work=Evidence.replay ~max_work ~expected:request wire in
      let solve budget =
        match ask budget with
        | Error {Safe.kind=Resource_limit;message;_} when budget<r.work -> `String message
        | Ok x when budget>=r.work && x=r -> `String "ok"
        | _ -> failwith "ask cutoff" in
      let verify budget =
        let test = function
          | Error Evidence.Limit when budget<check_work -> ()
          | Ok e when budget>=check_work && export e=wire -> ()
          | _ -> failwith "evidence cutoff" in
        test (check budget);
        test (replay budget);
        match Counted_general.verify ~max_work:budget ~premises ~goal c with
        | Error {Safe.kind=Resource_limit;message;_} when budget<check_work -> `String message
        | Ok true when budget>=check_work -> `String "ok"
        | _ -> failwith "verify cutoff" in
      let probe f k = `List (List.map f [1;k/2;k-1;k;k+1]) in
      let answers=probe solve r.work in
      let checks=probe verify check_work in
      let wrong=Counted_general {premises;goal="+1Wrong+(Z+1Other)"} in
      require (Evidence.replay ~expected:wrong wire=Error Evidence.Different_request) "request";
      for _=1 to member "damaged" j |> to_int do
        require (Evidence.replay ~expected:request (read_line ())=Error Evidence.Invalid) "damage"
      done;
      require (ok (ask limit)=r && export (ok (replay limit))=wire) "recovery";
      output (`Assoc ["ask",answers;"verify",checks])
  | _ -> failwith "mode"

let () =
  let rec loop () = match read_line () with
    | line -> handle Sys.argv.(1) (J.from_string line); loop ()
    | exception End_of_file -> () in
  loop ()
