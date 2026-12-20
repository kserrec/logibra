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
  ()

let parse s = match Tfl.Statement.parse s with
  | Ok t -> t | Error f -> failwith (s ^ " " ^ f.message)

let () =
  test "statement transcription preserves signs, scope and whole-expression grouping" (fun () ->
      List.iter (fun (s,reading) ->
          let t = parse s in
          check_eq t.canonical s;
          check_eq t.reading reading;
          check ((parse t.canonical).formula=t.formula) "lossy print")
        ["+[p]","[p]"; "−[p]","not ([p])"; "+[p]−[q]","([p] and not ([q]))";
         "−[p]−[q]","(if [p] then not ([q]))";
         "−(−[p])−(−[q])","([p] or [q] or both)";
         "−[+[p]+[q]]","not (([p] and [q]))";
         "−[p]+[−[q]+[r]]","(if [p] then (if [q] then [r]))";
         "+[−A+B]","“every a is b”"]);
  test "code point locations and comments outside quotes" (fun () ->
      let t = parse "  -[\"α--β\"] +[Q] -- +[x]" in
      check_eq t.canonical "−[\"α--β\"]+[Q]";
      check (t.span.start_pos.column=3 && t.span.end_pos.column=17) "span";
      check ((parse t.canonical).written=t.written) "round trip");
  test "refuse unsupported operations at the original occurrence" (fun () ->
      let reject kind s =
        match Tfl.Statement.parse ~where:"query" s with
        | Error e when e.kind=kind && e.where=Some "query" &&
            (kind=Resource_limit || Option.is_some e.span) -> ()
        | _ -> failwith ("expected refusal " ^ s) in
      List.iter (reject Outside_fragment)
        ["+p+q";"+[p*]";"+[p']";"+[q]²";"±[q]";"+[±[q]+[p]]";"+[+A+(R+B)]"];
      List.iter (reject Syntactic) ["+[q]+[r]+[s]";"+[q";"+[q]--x\n+[p]";
        "+" ^ String.make 65 '(' ^ "[q]" ^ String.make 65 ')'];
      List.iter (reject Lexical) ["+[q] -- \255";"+[q]@"];
      reject Resource_limit (String.make 65537 'a'));
  finish "statement scope"
