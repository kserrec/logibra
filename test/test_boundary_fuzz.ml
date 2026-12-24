open Harness
open Tfl
open Boundary_samples
module F = Source_file
module M = Modules
module S = Session

let exercise label n attempt =
  test label (fun () ->
      let accepted = ref 0 in
      for i = 0 to n-1 do
        try if attempt i then incr accepted
        with exn -> failwith (Printf.sprintf "%s sample %d: %s" label i (Printexc.to_string exn))
      done;
      check (!accepted>0 && !accepted<n) (label ^ " needs successes and refusals");
      Printf.printf "%s: %d accepted, %d refused, %d successful follow-ups\n"
        label !accepted (n - !accepted) n)

let ordinary_failure (f:Safe.failure) = check (f.kind<>Internal) f.message
let ordinary_diagnostic (d:F.diagnostic) = check (d.kind<>Internal) d.message

let sources () =
  let expected = Result.get_ok (Runtime.compile program) |> Runtime.statements in
  exercise "source" 512 (fun i ->
      let text = match i mod 64 with
        | 9 -> "--" ^ String.make (65_533+(i/64 mod 3)) 'x'
        | 10 -> String.make (9_998+(i/64 mod 3)) '\n'
        | _ -> mutate i program in
      let accepted = match Runtime.compile text with
        | Ok _ -> true
        | Error errors -> check (errors<>[]) "empty refusal"; List.iter ordinary_failure errors; false in
      (* Recovery alone cannot notice an off-by-one refusal. These
         comment-only and empty-line samples straddle exact boundaries. *)
      (match i mod 64 with
       | 9 | 10 -> check (accepted=(i/64 mod 3<=1)) "wrong acceptance at source limit"
       | _ -> ());
      (match F.compile ~path:"input.tfl" text with
       | Ok loaded -> check_eq (F.source loaded) text
       | Error errors -> check (errors<>[]) "empty diagnostic"; List.iter ordinary_diagnostic errors);
      let fresh = Result.get_ok (Runtime.compile program) in
      check (Runtime.statements fresh=expected) "follow-up program";
      accepted)

let queries () =
  let p = Result.get_ok (Runtime.compile program) in
  let ask = Runtime.Signed.ask p in
  let expected = Result.get_ok (ask fact) in
  exercise "query" 512 (fun i ->
      let question = mutate i (if i mod 3=1 then "±a*−Reader" else fact) in
      let accepted = match ask question with
        | Error e -> ordinary_failure e; false
        | Ok report ->
            check (Runtime.Signed.verify_answer p question report=Ok true) "unverified answer";
            true in
      check (ask fact=Ok expected) "follow-up answer";
      accepted)

let projects () =
  let open Module_fixture in
  let file="logibra.json" and entry="main.tfl" and data="data.txt" in
  let manifest={|{"schema":"logibra-project-0.1","language":"core-0.1","profile":"positive-rules-0.1","entry":"main.tfl","data":["data.txt"]}|} in
  fixture (fun root put _ ->
      let build () = M.build (path root file) in
      let files=[|file,manifest;entry,main ^ import ^ "@term Reader\n";
                  "lib/lib.tfl",dep ^ "@export term Book\n";data,"abc"|] in
      Array.iter (fun (name,text) -> put name text) files;
      let baseline=ok (build ()) in
      exercise "project" 256 (fun i ->
          let name,text=files.((i/16) mod Array.length files) in
          put name (mutate i text);
          let accepted=match build () with
            | Ok project -> ignore (M.program project.snapshot); true
            | Error e -> ordinary_diagnostic e; false in
          put name text;
          let fresh=ok (build ()) in
          check (fresh.fingerprint=baseline.fingerprint &&
                 M.program fresh.snapshot=M.program baseline.snapshot &&
                 fresh.work=baseline.work) "project recovery";
          accepted))

let sessions () =
  let original=Result.get_ok (S.compile program) in
  let known=Result.get_ok (S.check_consistency original) in
  exercise "session" 512 (fun i ->
      let line=mutate i fact in
      let edit:S.edit = match (i/16) mod 4 with
        | 0 -> Add line
        | 1 -> Replace (3,line)
        | 2 -> Replace ((if i mod 2=0 then 0 else max_int),line)
        | _ -> Retract (i mod 7) in
      let accepted,current = match S.apply original edit with
        | Ok next -> true,next
        | Error ds ->
            check (ds<>[]) "empty rejection"; List.iter ordinary_diagnostic ds;
            false,original in
      check_eq (S.source original) program;
      check (S.check_consistency original=Ok known) "old session changed";
      let fresh=Result.get_ok (S.compile (S.source current)) in
      check (Runtime.statements (S.runtime current)=Runtime.statements (S.runtime fresh))
        "session differs from fresh compile";
      let next=Result.get_ok (S.apply current (Add "-- after")) in
      let before=S.source current in
      let separator=if String.ends_with ~suffix:"\n" before then "" else "\n" in
      check_eq (S.source next) (before ^ separator ^ "-- after");
      accepted)

let () =
  sources (); queries (); projects (); sessions ();
  finish "boundary fuzz"
