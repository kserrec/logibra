open Harness
open Tfl.Notation

let domain n : Semantics.model =
  {n;full=(1 lsl n)-1;singular=[];unary=["A",0;"B",0;"p",0];rels=[]}

let () =
  test "the core grammar still requires a pair, even with a full inner proposition" (fun () ->
      List.iter (fun text ->
          match Tfl.Safe.parse text with
          | Error {kind=Syntactic;_} -> ()
          | _ -> failwith "core accepted a standalone statement")
        ["+[p]";"−[+A+B]"];
      List.iter (fun text -> check_eq (print_proposition (p text)) text)
        ["+[p]+[q]";"−[+A+B]+[−B+C]";"−(−[p])−(−[q])";"−[p]+[−[q]+[r]]"]);
  test "legacy lifting collapses on the empty domain, inner truth does not" (fun () ->
      List.iter (fun n ->
          let m = domain n in
          check (Semantics.eval_prop (p "−A+B") m && not (Semantics.eval_prop (p "+A+B") m))
            "wrong inner truth";
          let lift s = Semantics.eval_term (parse_term s) m in
          check (lift "[−A+B]" = m.full && lift "[+A+B]" = 0 && lift "[p]" = 0)
            "wrong bracket lifting";
          check ((lift "[−A+B]" = lift "[+A+B]") = (n=0)) "empty collapse") [0;1;2]);
  test "legacy rewrite and truth-table gates stay independent" (fun () ->
      check (Tfl.Rules.apply_don (p "−A+B") (p "+X+[+A+C]") = [])
        "rewrote inside an opaque bracket";
      check (Option.is_some (Tfl.Program.statement_model (p "−[p]+[q]")) &&
             Option.is_none (Tfl.Program.statement_model (p "−[P]+[Q]")))
        "legacy case convention changed");
  finish "statement scope"
