open Harness
open Tfl

let refused ?where message = function
  | Error {Safe.kind=Resource_limit;message=actual;where=location;_} ->
      check (actual=message && location=where) ("wrong resource refusal: " ^ actual)
  | Error e -> failwith e.Safe.message
  | Ok _ -> failwith ("expected refusal: " ^ message)

let accepted = function Ok _ -> () | Error e -> failwith e.Safe.message

(* Six independent class bits give each witness a disjoint restriction. *)
let distinct i =
  let bit j = (if i land (1 lsl j) = 0 then "-" else "+") ^ "P" ^ string_of_int j in
  "+(" ^ String.concat "" (List.init 6 bit) ^ ")+X"

let () =
  test "argument bytes include the conclusion and all premises" (fun () ->
      let line n="+A+B" ^ String.make (n-4) ' ' in
      let full=List.init 15 (fun _ -> line 65_536) in
      List.iter (fun delta ->
          let result=Safe.check ~premises:(line (65_532+delta)::full) ~conclusion:"+A+B" in
          if delta<=0 then accepted result
          else refused ~where:"argument" "Argument source exceeds the 1048576-byte limit" result;
          let result=Safe.check ~premises:(List.init (1024+delta) (fun _ -> "+A+B"))
              ~conclusion:"+A+B" in
          if delta<=0 then accepted result
          else refused ~where:"argument" "Argument exceeds the 1024-premise limit" result)
        [-1;0;1]);
  test "statement byte and visit thresholds use complete rows" (fun () ->
      (* At 16 labels a complete row can consume 128 bytes or visit 128
         nodes. A one-unit change moves the estimate by 65,536. *)
      let label name = Result.get_ok (Statement.parse ("+[" ^ name ^ "]")) in
      let build sources =
        Safe.guard (fun () -> Statements.build (Derive.create_work_budget ())
                       sources (List.hd sources)) in
      List.iter (fun delta ->
          let labels=List.init 16 (fun i ->
              label (if i=0 then String.make (5+delta) 'a' else Printf.sprintf "p%04d" i)) in
          let bytes=build labels in
          if delta<=0 then accepted bytes
          else refused "Statement rows exceed 8388608 bytes" bytes;
          let names=List.init 16 (fun i -> label ("p" ^ string_of_int i)) in
          let visits=build (names @ List.init (111+delta) (fun _ -> List.hd names)) in
          if delta<=0 then accepted visits
          else refused "Statement table exceeds 8388608 node visits" visits)
        [-1;0;1]);
  test "rule field count and total bytes have separate refusals" (fun () ->
      let plan body = Rule_engine.plan ~source:"±a*+A\n@term B" ~goal:"±a*+B"
          ~rules:[Rule_syntax.{body;head="±?x+B"}] () in
      refused ~where:"rules" "Rule field count exceeds the premise limit"
        (plan (List.init 1024 (fun _ -> "±?x+A")));
      refused ~where:"rules" "Rule fields exceed the argument byte limit"
        (plan (List.init 16 (fun _ -> String.make 65536 'x')));
      accepted (plan ["±?x+A"]));
  test "term limits are shared by open, finite and substituted arguments" (fun () ->
      let many n="-X+(" ^ String.concat "" (List.init n (fun _ -> "+P")) ^ ")" in
      let reason="Argument exceeds the 4096-term limit" in
      let check_one ask =
        accepted (ask (many 4094));
        refused reason (ask (many 4095)) in
      check_one (fun goal -> Binary.ask ~premises:[] ~goal ());
      check_one (fun goal -> Finite.ask ~size:0 ~premises:[] ~goal:(Scoped.Plain goal) ());
      refused reason (Binary_query.find ~premises:["±a*+(R±a*)";many 4089]
                        ~query:"±?x+(R±?x)" ());
      refused (Derive.work_limit_message 100)
        (Binary.ask ~limit:100 ~premises:[] ~goal:(many 50) ()));
  test "point and branch bounds are independent of search work" (fun () ->
      let run n=Binary.ask ~premises:(List.init n distinct) ~goal:"+X+X" () in
      accepted (run 32);
      refused "Binary search would exceed 32 points" (run 33);
      let names=String.concat "" (List.init 2048 (Printf.sprintf "+x%d*")) in
      refused "Binary search reached branch depth 2048"
        (Binary.ask ~premises:[] ~goal:("-X+("^names^")") ()));
  test "different statement preflight limits identify the exhausted resource" (fun () ->
      let label i=Printf.sprintf "+[p%d]" i in
      let first=List.init 16 label in
      let ask premises=Statements.ask ~premises ~goal:(label 0) () in
      refused "Statement table exceeds 16 components" (ask (label 16::first));
      refused "Statement rows exceed 8388608 bytes"
        (ask (("+[" ^ String.make 200 'x' ^ "]")::List.init 15 label));
      refused "Statement table exceeds 8388608 node visits"
        (ask (first @ List.init 130 (fun _ -> label 0))));
  test "expanded ground queries identify the exhausted byte allowance" (fun () ->
      let query="±?x+(R±?x)" and s="±long*+(R±long*)" in
      let premises=List.init 16 (fun i ->
          s ^ String.make (65536 - String.length s - if i=0 then String.length query else 0) ' ') in
      let check_size cap result =
        refused ~where:"query" ("Ground substitution exceeds the "^cap^" byte limit") result in
      check_size "argument" (Poly_ground.find ~premises ~query ());
      check_size "argument" (Binary_query.find ~premises ~query ());
      (* The two slots expand to 2n + 10 bytes, well below the combined
         argument cap but at the single-source boundary. *)
      let inputs n=["±a*+(R±a*)";"±" ^ String.make n 'b' ^ "*+X"] in
      accepted (Poly_ground.find ~premises:(inputs 32763) ~query ());
      accepted (Binary_query.find ~premises:(inputs 32763) ~query ());
      check_size "source" (Poly_ground.find ~premises:(inputs 32764) ~query ());
      check_size "source" (Binary_query.find ~premises:(inputs 32764) ~query ()));
  test "large name catalogs do not multiply the cost of every search step" (fun () ->
      let run n =
        let names=String.concat "" (List.init n (Printf.sprintf "+z%d*")) in
        let premises=["-Z+("^names^")";"+X+Y";"-Y-Y"] in
        refused (Derive.work_limit_message 1_000_000)
          (Binary.ask ~limit:1_000_000 ~premises ~goal:"+X+X" ()) in
      (* CPU time excludes waiting for other test processes. A wide margin
         distinguishes indexed work from repeated full scans. *)
      let start=Sys.time () in
      List.iter run [10;500;1800];
      let elapsed=Sys.time () -. start in
      check (elapsed < 2.) (Printf.sprintf "owner scans took %.3fs of CPU" elapsed);
      accepted (Binary.ask ~premises:["±a*+X"] ~goal:"±a*+X" ()));
  finish "resource_limits"
