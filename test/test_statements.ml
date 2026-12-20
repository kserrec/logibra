open Harness
open Tfl.Statements
open Tfl.Answer_policy
let get = function Ok x -> x | Error e -> failwith e.Tfl.Safe.message
let decide premises goal expected =
  let r = ask ~premises ~goal () |> get in
  check (verdict r.answer = expected && get (verify ~premises ~goal r)) goal

let () =
  test "all four rows from independent truth tables" (fun () ->
      List.iter (fun (goal,column) ->
          for mask=0 to 3 do
            let fact i label = (if mask land i > 0 then "+" else "-") ^ label in
            decide [fact 1 "[p]";fact 2 "[Q]"] goal (if column.[mask]='1' then Yes else No)
          done)
        ["+[p]+[Q]","0001";"+[p]-[Q]","0100";"-[p]+[Q]","1011";"-[p]-[Q]","1110";
         "-(-[p])-(-[Q])","0111";"-[+[p]+[Q]]","1110"]);
  test "detachment, invalid converse, vacuity, nested conditionals and conflict" (fun () ->
      decide ["-[p]+[q]";"+[p]"] "+[q]" Yes;
      decide ["-[p]+[q]";"+[q]"] "+[p]" Open;
      decide ["-[p]"] "-[p]+[q]" Yes;
      decide ["-[p]+[-[q]+[r]]";"+[p]+[q]"] "-[r]" No;
      decide ["-(-[p])-(-[q])";"-[p]"] "+[q]" Yes;
      decide ["+[p]";"-[p]"] "+[r]" Conflict);
  test "recompute the entire closed table and rebind each occurrence" (fun () ->
      let premises=["+[p]"] and goal="+[p]" in
      let r = get (ask ~premises ~goal ()) in
      let refuse answer = check (not (get (verify ~premises ~goal {r with answer}))) "forgery" in
      (match r.answer with
       | Compared c ->
           refuse (Compared {c with base={c.base with mask=0}});
           refuse (Compared {c with positive=Closed {covered=1;excluded=[]}});
           refuse (Compared {c with negative=c.positive})
       | _ -> failwith "inconsistent");
      check (not (get (verify ~premises ~goal:"+[p] -- changed" r))) "stale source");
  test "bounded alphabet, bytes, node visits, shared budget and recovery" (fun () ->
      let label i = Printf.sprintf "+[p%d]" i in
      let first = List.init 16 label in
      let refuse ?limit premises =
        match ask ?limit ~premises ~goal:(label 0) () with
        | Error {kind=Resource_limit;_} -> () | _ -> failwith "expected limit" in
      refuse (label 16::first);
      refuse (("+[" ^ String.make 200 'x' ^ "]")::List.tl first);
      refuse (first @ List.init 130 (fun _ -> label 0));
      refuse ~limit:6 [];
      decide [] (label 0) Open);
  ()

(* A complete small-domain census per Boolean case. Recompute the
   witness bound after denial, retaining the unused alternative too. *)
let reference a b c =
  let open Tfl.Ast in
  let flip = function Plus -> Minus | Minus -> Plus | Wild -> Wild in
  let impose positive p =
    let signed s = {s with sign=flip s.sign} in
    if positive then p else {subject=signed p.subject;predicate=signed p.predicate} in
  let yes = ref false and no = ref false in
  List.iter (fun x -> List.iter (fun y -> List.iter (fun z ->
      if x || y then
        let facts = [impose x (p a); impose y (p b); impose z (p c)] in
        let report = Atomic_reference.enumerate ~fragment:Boolean ~cap:100000 facts
                     |> Result.get_ok in
        if report.satisfying <> 0 then (if z then yes else no) := true)
      [true;false]) [true;false]) [true;false];
  match !yes,!no with
  | true,true -> Open | true,false -> Yes | false,true -> No | false,false -> Conflict

let () =
  test "conditional and disjuncts share classes, names and the domain" (fun () ->
      decide ["-[+A+B]+[-A+C]";"+[+A+B]"] "+[+A+C]" Yes;
      decide ["-(-[+A+B])-(-[+A+C])";"+[-A-B]";"+[-A-C]"] "+[p]" Conflict;
      decide ["-[-A+B]+[+A+B]"] "+[+A+A]" Yes;
      decide ["+[p]"] "+[+p+p]" Open;
      decide ["+[-A-A]";"+[-(-A)+A]"] "+[-Ada*+Ada*]" Conflict);
  test "separate existential witnesses versus one shared member" (fun () ->
      let separate="+[+A+B]+[+A+C]" and together="+[+A+(+B+C)]" in
      decide [together] separate Yes;
      let premises=[separate] and goal=together in
      let r = get (ask ~premises ~goal ()) in
      match r.answer with
      | Compared {positive=Model {domain={atoms;rows};_};_} ->
          check (atoms=["A",false;"B",false;"C",false] &&
                 List.sort compare rows=[[1;2];[1;3]]) "wrong countermodel"
      | _ -> failwith "missing two-person model");
  test "replay requires every eligible mask, its exact theory proof and checked rows" (fun () ->
      let premises=["+[+A+B]"] and goal="+[+B+A]" in
      let r = get (ask ~premises ~goal ()) in
      match r.answer with
      | Compared ({positive=Closed ({excluded=[i,p];_} as proof);base;_} as c) ->
          let rejects answer = check (not (get (verify ~premises ~goal {r with answer}))) "forgery" in
          List.iter (fun excluded -> rejects (Compared {c with positive=Closed {proof with excluded}}))
            [[];[i+1,p];[i,p;i,p];[i,Tfl.Signed_terms.Impossible (99,Fails 99)]];
          rejects (Compared {c with base={base with domain={base.domain with rows=[]}}})
      | _ -> failwith "missing closure");
  test "216 disjunction questions with independently enumerated signed branches" (fun () ->
      let claims=["+A+B";"-B-A";"-A+B";"+A-A";"+a*+A";"-a*-B"] in
      List.iter (fun a -> List.iter (fun b -> List.iter (fun c ->
          decide ["-(-["^a^"])-(-["^b^"])"] ("+["^c^"]") (reference a b c))
          claims) claims) claims);
  finish "statements"
