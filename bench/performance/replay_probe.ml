(* Term Logibra Step 41.4. The driver supplies the ordinary 40.1
   client helpers and the maintained edits in module Edits. *)
(* HOOK *)

let trusted index =
  if index < 0 then request (J.from_string (read_line ()))
  else
    let path=if index=0 then "test/evidence-v1.record" else "test/evidence-v1.records" in
    In_channel.with_open_bin path (fun ic ->
        for _=2 to index do ignore (input_line ic) done;
        Evidence.request (checked (Evidence.replay (input_line ic))))

let sample n q wire v =
  let measure label f =
    let warm = ref true in
    let result,(name,cost) = bench n label (fun () ->
        let value = f () in
        if !warm then (warm:=false; reset ());
        value) in
    result, (name,`Assoc (to_assoc cost @ read_metrics n)) in
  let proof = Evidence.evidence v in
  let typed,a = measure "check" (fun () -> checked (Evidence.check q proof)) in
  let copy,b = measure "export" (fun () -> checked (Evidence.export v)) in
  let decoded,c = measure "replay" (fun () -> replay q wire) in
  require (typed=v && decoded=v && copy=wire) "changed result";
  reset ();
  Gc.full_major ();
  let live = (Gc.stat ()).live_words in
  ignore (Sys.opaque_identity (v,wire,q));
  `Assoc [a;b;c; "batch",`Int n; "live_words",`Int live; "peak_kib",`Int (peak ())]

let outcome = function
  | Ok _ -> "accepted"
  | Error Evidence.Limit -> "limit"
  | Error Invalid -> "invalid"
  | Error Different_request -> "different"
  | Error Incompatible -> "incompatible"
  | Error (Failure e) -> failwith e.message

let triple f = `List (List.map (fun d -> `String (outcome (f d))) [-1;0;1])

let work q wire v saved =
  let typed max_work = Evidence.check ~max_work q (Evidence.evidence v) in
  let rec find lo hi =
    if hi-lo=1 then hi else
      let mid=(lo+hi)/2 in
      match typed mid with
      | Ok _ -> find lo mid
      | Error (Evidence.Limit | Invalid) -> find mid hi
      | Error _ -> failwith "unexpected budget error" in
  let at = if saved=0 then find 0 Derive.default_max_work else saved in
  `Assoc ["at",`Int at; "check",triple (fun d -> typed (at+d));
          "replay",triple (fun d -> Evidence.replay ~expected:q ~max_work:(at+d) wire)]

let bytes q wire v =
  let len=String.length wire in
  let export d =
    let result=Evidence.export ~max_bytes:(len+d) v in
    Result.iter (fun text -> require (text=wire) "export bytes") result;
    result in
  let decode d =
    let result=Evidence.replay ~expected:q ~max_bytes:(len+d) wire in
    Result.iter (fun t -> require (t=v) "replay bytes") result;
    result in
  `Assoc ["at",`Int len; "export",triple export; "replay",triple decode]

let audit index q wire =
  let other=read_line () in
  let stale,forged =
    if index < 0 then (let a=read_line () in a,read_line ())
    else
      let obj=J.from_string wire in
      let req=member "request" obj in
      let tag=to_string (J.Util.index 0 req) in
      let input=J.to_string req and proof=J.to_string (member "evidence" obj) in
      let (s,t),(a,b) =
        if index=0 then ("+Reader+Staff","−Reader+Staff"),({|"Fails",1|},{|"Fails",99|})
        else let _,change,edit=Edits.case tag in change,edit in
      Edits.record (Edits.replace input s t) proof, Edits.record input (Edits.replace proof a b) in
  let test name result = name,`String (outcome result) in
  let cases = [
    test "replacement" (Evidence.replay other);
    test "bound_replacement" (Evidence.replay ~expected:q other);
    test "stale" (Evidence.replay stale);
    test "bound_stale" (Evidence.replay ~expected:q stale);
    test "forged" (Evidence.replay ~expected:q forged)] in
  require (checked (Evidence.export (replay q wire))=wire) "recovery";
  `Assoc cases

let limits () =
  let source="-- 🦉\n±a*+A\n-A+B\n-A+B" and query="±a*+B" in
  let atom=Ask {source;query} in
  let r=Result.get_ok (Runtime.ask (compile source) query) in
  let wire=record atom (Atomic_answer r) in
  let replace=Edits.replace in
  let tree n =
    let leaf={|["Closed",1]|} in
    let prefix=String.concat "" (List.init n (fun _ -> {|["Split",1,[[1,|})) in
    replace wire leaf (prefix ^ leaf ^ String.make (4*n) ']') in
  let row n =
    let values=String.init (2*n-1) (fun i -> if i mod 2=0 then '1' else ',') in
    replace wire "[[1,2,3]]" ("[[" ^ values ^ "]]") in
  let typed_tree n =
    let rec loop i t=if i=0 then t else loop (i-1) (Runtime.Split (1,[1,t])) in
    match r.answer with
    | Compared a -> Evidence.check_detailed atom
        (Atomic_answer {r with answer=Compared {a with positive=Closed (loop n (Runtime.Closed 1))}})
    | _ -> failwith "expected comparison" in
  let typed_row n = match r.answer with
    | Compared a -> Evidence.check_detailed atom
        (Atomic_answer {r with answer=Compared {a with base=[List.init n (fun _ -> 1)]}})
    | _ -> failwith "expected comparison" in
  let diagnostic = function
    | Error (Evidence.Failure {kind=Resource_limit;message;_}) -> `String message
    | other -> `String (outcome other) in
  let boundary n f = `List (List.map (fun d -> diagnostic (f (n+d))) [-1;0;1]) in
  let decode f n=Evidence.replay_detailed ~expected:atom (f n) in
  let over=tree (4096-4) in
  let checks=[
    "bytes",boundary (16*1024*1024) (fun n -> Evidence.replay_detailed (String.make n ' '));
    "nodes",boundary (1_000_000-42) (decode row);
    "typed_nodes",boundary (1_000_000-42) typed_row;
    "depth",boundary (4096-5) (decode tree);
    "typed_depth",boundary (4096-5) typed_tree;
    "zero",diagnostic (Evidence.replay_detailed ~max_work:0 over);
    "id",diagnostic (Evidence.replay_detailed (replace over "🦉" "🐈"));
    "external",diagnostic (Evidence.replay_detailed ~expected:(Ask {source;query=""}) over)] in
  require (checked (Evidence.export (replay atom wire))=wire) "limit recovery";
  `Assoc checks

let () =
  let mode=Sys.argv.(1) in
  let result =
    if mode="limits" then limits () else
    let index=int_of_string Sys.argv.(2) in
    let q=trusted index in
    let wire=read_line () in
    let v=replay q wire in
    require (checked (Evidence.export v)=wire) "cross-export";
    match mode with
    | "emit" -> `String (checked (Evidence.export (checked (Evidence.replay wire))))
    | "sample" -> sample (if index<0 then 1 else 16) q wire v
    | "audit" -> audit index q wire
    | "work" -> work q wire v (int_of_string Sys.argv.(3))
    | "bytes" -> bytes q wire v
    | _ -> invalid_arg mode in
  print_endline (J.to_string result)
