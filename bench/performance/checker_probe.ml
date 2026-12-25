(* Step 41.5 Term Logibra client. Trace begins after the request and
   record have arrived, before any producer call in this process. *)
(* DIAGNOSTICS *)

module Candidate = struct
(* CANDIDATE *)
end

let keys () =
  let open Candidate in
  let q=Result.get_ok (Safe.parse "±Ada*+Reader") in
  let premises=[q] in
  let program=Result.get_ok (Signed_terms.compile (Derive.create_work_budget ()) premises) in
  let vocabulary=Signed_terms.vocabulary program in
  let result=Signed_terms.consistency (Derive.create_work_budget ()) program in
  let payments=create () in
  let b=Derive.create_work_budget () in
  require (Logged.check (payments,b) vocabulary premises None result) "fresh check";
  let e={premises;vocabulary;result;payments} in
  let changed={vocabulary with atoms=List.rev vocabulary.atoms} in
  let cost=b.limit-b.remaining in
  let bad=Answer_policy.Model [] in
  let cases=[
    e,vocabulary,premises,None,result,true;
    e,vocabulary,[Infer.contradictory q],None,result,false;
    e,changed,premises,None,result,false;
    e,vocabulary,premises,Some (q,false),result,false;
    e,vocabulary,premises,None,bad,false;
    {e with payments={payments with size=capacity+1}},vocabulary,premises,None,result,false
  ] in
  let failures eligible =
    List.filter_map (fun (entry,v,ps,a,p,want) ->
        if eligible entry v ps a p=want then None else Some 1) cases |> List.length in
  require (failures matches=0) "context, proof or overflow";
  let mutants=[(* MUTANTS *)] in
  require (List.for_all (fun f -> failures f=1) mutants) "missed key omission";
  let test f limit =
    let budget=Derive.create_work_budget ~limit () in
    let answer=try Some (f budget vocabulary premises None result)
      with Derive.Work_limit_exceeded n -> require (limit=n) "wrong refusal"; None in
    answer,budget.remaining in
  for n=1 to cost+1 do
    require (test (verify e) n=test Signed_replay.check n) "debit interruption"
  done;
  require (not (verify e (Derive.create_work_budget ()) vocabulary premises None bad))
    "different model accepted";
  require (not (verify e (Derive.create_work_budget ()) vocabulary premises (Some (q,false)) result))
    "base model accepted under denial";
  let full=create () and budget=Derive.create_work_budget () in
  for _=1 to capacity+1 do record (full,budget) 1 done;
  require (full.size=capacity+1 && Array.length full.amounts=capacity) "trace cap";
  require (verify {e with payments=full} (Derive.create_work_budget ()) vocabulary premises None result)
    "fallback failed";
  `Assoc ["mutants",`Int (List.length mutants);"limits",`Int (cost+1);"capacity",`Int capacity]

let () =
  let mode=Sys.argv.(1) in
  let output = match mode with
    | "keys" -> keys ()
    | "mix" -> mix (J.from_string (read_line ()))
    | "limits" -> limits ()
    | "frozen" ->
        let results=List.init 53 (fun index ->
            let q=trusted index in
            let wire=read_line () in
            let v=replay q wire in
            require (checked (Evidence.export v)=wire) "frozen export";
            `Assoc ["audit",audit index q wire;"bytes",bytes q wire v;"work",work q wire v 0]) in
        `List results
    | _ ->
        let data=J.from_string (read_line ()) in
        let q=match request data,member "limit" data with
          | Signed_find r,`Int limit -> Signed_find {r with limit}
          | req,_ -> req in
        let wire=read_line () in
        match mode with
        | "trace" ->
            start ();
            let answer=Evidence.replay ~expected:q wire in
            let metrics=finish () in
            Result.iter (fun t -> require (checked (Evidence.export t)=wire) "trace export") answer;
            `Assoc ["outcome",`String (outcome answer);"trace",metrics]
        | "alter" ->
            let invalid () =
              let changed=read_line () in
              require (Evidence.replay ~expected:q changed=Error Evidence.Invalid) "accepted edit" in
            invalid ();
            let valid=replay q wire in
            require (checked (Evidence.export valid)=wire) "recovery";
            let p=compile (member "source" data |> to_string) in
            let proof=Result.get_ok (solve q p) in
            require (record q proof=wire) "producer changed";
            invalid ();
            require (checked (Evidence.export (replay q wire))=wire) "last recovery";
            `Bool true
        | "cross" ->
            let saved=replay q wire in
            require (checked (Evidence.export saved)=wire) "cross";
            let n=match q with Signed_find r -> r.limit | _ -> failwith "not signed" in
            `Assoc ["audit",audit (-1) q wire; "work",work q wire saved n;
                    "bytes",bytes q wire saved]
        | "cut" ->
            let p=compile (member "source" data |> to_string) in
            let proof=Result.get_ok (solve q p) in
            `Assoc ["wire",`String (record q proof);"result",`Assoc (describe (Ok proof))]
        | _ -> failwith "mode" in
  print_endline (J.to_string output)
