open Harness
open Tfl.Answer_policy
open Tfl.Ground_source
module R = Tfl.Runtime
module G = R.Ground

let ok = function Ok v -> v | Error (e:Tfl.Safe.failure) -> failwith e.message
let refused kind = function
  | Error (e:Tfl.Safe.failure) when e.kind = kind -> e
  | Error e -> failwith e.message
  | Ok _ -> failwith "unexpected success"
let program s = R.compile s |> Result.get_ok
let fact = "±Ada*+(Reads±Book*)"
let passive = "±Book*+(Reads₂₁±Ada*)"
let reverse = "±Book*+(Reads±Ada*)"
let src = "@relation Reads 2\n  "^fact^" -- record\n"
let inspect k q v =
  let evidence = ok (G.ask k q) in
  check (verdict evidence.result.answer = v && ok (G.verify_answer k q evidence)) q;
  evidence

let positions e = List.map (fun p -> p.participant.key,p.participant.role,
    p.span.start_pos.line,p.span.start_pos.column,p.span.end_pos.column) e.positions

let () =
  test "source order of both orientations, signs and converted claims" (fun () ->
      let k = program src in
      let r = inspect k passive Yes in
      check (r.result.question = passive && r.result.denial = "±Book*−(Reads₂₁±Ada*)")
        "changed goal orientation";
      check (r.profile = "named-relations-0.1" && r.relations = ["Reads",2]) "relation key";
      let a = "Ada",true and b = "Book",true in
      (match r.occurrences with
       | [f;q] ->
           check (f.id=1 && f.present && q.present &&
                  f.head.start_pos.column=10 && f.head.end_pos.column=15 &&
                  positions f = [a,1,2,4,8; b,2,2,16,21]) "premise coordinates";
           check (q.id=0 && q.head.start_pos.column=9 && q.head.end_pos.column=16 &&
                  positions q = [b,2,1,2,7; a,1,1,17,21]) "passive coordinates"
       | _ -> failwith "expected both citations");
      ignore (inspect k reverse Open);
      let negative = inspect k "±Book*−(Reads₂₁±Ada*)" No in
      check (not (List.nth negative.occurrences 1).present) "negative label";
      let r = inspect k " +(Reads₂₁±Ada*)+Book*" Yes in
      let q = List.nth r.occurrences 1 in
      check (q.converted && positions q = [a,1,1,12,16;b,2,1,18,23]) "converted roles";
      ignore (inspect k "−(Reads₂₁±Ada*)−Book*" No);
      ignore (refused Outside_fragment (R.Signed.ask k passive)));
  test "quoted self-edge positions stay distinct under conversion" (fun () ->
      let k = program "  ±\"é 人\"*+(\"é 人\"±\"é 人\"*)\n" in
      let r = inspect k "+(\"é 人\"±\"é 人\"*)+\n  \"é 人\"*" Yes in
      let f = List.hd r.occurrences and q = List.nth r.occurrences 1 in
      let key = "é 人",true in
      check (positions f = [key,1,1,4,10;key,2,1,18,24]) "quoted premise";
      check (positions q = [key,2,1,9,15;key,1,2,3,9]) "multiline converted goal");
  test "source identity, role, vocabulary, budget and model edits" (fun () ->
      let k = program src in
      let r = inspect k passive Yes in
      let reject changed = check (not (ok (G.verify_answer k passive changed))) "tamper" in
      let f = List.hd r.occurrences in
      let first = List.hd f.positions in
      let swapped = {first with participant={first.participant with role=2}} in
      reject {r with occurrences={f with positions=swapped::List.tl f.positions}::List.tl r.occurrences};
      reject {r with occurrences=List.rev r.occurrences};
      reject {r with inputs=[]}; reject {r with declarations=[]};
      reject {r with relations=["Reads",3]}; reject {r with vocabulary=[]};
      reject {r with profile=R.answer_profile}; reject {r with work=0};
      reject {r with result={r.result with denial=reverse}};
      reject {r with result={r.result with question=reverse}};
      reject {r with result={r.result with goal={r.result.goal with id=1}}};
      reject {r with result={r.result with answer=(inspect k reverse Open).result.answer}};
      check (not (ok (G.verify_answer (program ("\n"^src)) passive r))) "moved source";
      check (not (ok (G.verify_answer k (" "^passive) r))) "changed query text");
  test "identity-dependent conflict, repeated lines and a distant contradiction" (fun () ->
      let facts = src ^ fact ^ "\n±X*−(Reads±Book*)\n" in
      let k = program facts in
      ignore (inspect k "±X*−Ada*" Yes);
      let k = program (facts^"±X*+Ada*\n") in
      let r = ok (G.consistency k) in
      check (ok (G.verify_consistency k r) && List.length r.occurrences = 3)
        "consistency or duplicate";
      (match r.result with
       | Closed (Tfl.Ground_terms.Separate (1,3,[1,_])) -> ()
       | _ -> failwith "wrong split or sources");
      check (not (ok (G.verify_consistency k {r with occurrences=[]}))) "omission";
      ignore (inspect k reverse Conflict);
      ignore (inspect (program (src ^ "+X−X")) passive Conflict));
  test "declarations resolve open facts, never generate them" (fun () ->
      let declared = "@object Ada*\n@object Book*\n@relation Reads 2" in
      let k = program declared in
      ignore (inspect k passive Open);
      ignore (refused Name_resolution (G.ask k "±Ada*+(Reads±No*)"));
      ignore (refused Name_resolution (G.ask k "±Ada*+(R±Book*)"));
      ignore (refused Name_resolution (G.ask k "±Ada*+(Reads±Book*±Ada*)"));
      ignore (refused Outside_fragment (G.ask k "±Ada*+(Reads₁₁±Book*)"));
      ignore (refused Outside_fragment (G.ask k "±Ada*+(Reads+Book)"));
      ignore (refused Outside_fragment (G.ask k "+Book²+Book"));
      let f = refused Outside_fragment (G.ask (program (src^"−A+(R+B)")) fact) in
      check (f.where=Some "line 3") "unsupported premise location";
      ignore (refused Outside_fragment (G.consistency (program "@relation R₁₁ 2")));
      ignore (refused Syntactic (G.ask k "+A")));
  test "a single allowance covers all obligations, replay and output" (fun () ->
      let k = program src in
      let r = inspect k passive Yes in
      let cost = r.work in
      let padded = inspect k ("   "^passive) Yes in
      (* Original question and source role evidence charge independently. *)
      check (padded.work - cost = 3 * (32+16)) "unpaid input bytes";
      (* Issuing equals standalone verification plus the pure search.
         The verification threshold below includes identical preparation. *)
      let module T = Tfl.Ground_terms in
      let classify text = T.classify (p text) in
      let problem = T.compile (Tfl.Derive.create_work_budget ()) [classify fact] in
      let b = Tfl.Derive.create_work_budget () in
      ignore (T.ask b problem (classify passive));
      let replay_cost = cost - (b.limit - b.remaining) in
      check (ok (G.verify_answer ~max_work:replay_cost k passive r))
        "producer omitted work required for replay";
      ignore (refused Resource_limit (G.verify_answer ~max_work:(replay_cost-1) k passive r));
      check (ok (G.ask ~max_work:cost k passive) = r) "exact cost";
      List.iter (fun max_work -> ignore (refused Resource_limit (G.ask ~max_work k passive)))
        [0;1;cost-1];
      ignore (refused Resource_limit (G.verify_answer ~max_work:1 k passive r));
      check (ok (G.ask k passive) = r) "no recovery";
      let k = program "" in
      check ((ok (G.consistency k)).result = Model {rows=[];tuples=[]}) "empty domain");
  finish "ground runtime"
