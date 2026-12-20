open Harness
open Tfl.Scoped
open Tfl.Answer_policy
let get = function Ok x -> x | Error e -> failwith e.Tfl.Safe.message
let decide premises goal expected =
  let r=get (ask ~premises ~goal ()) in
  check (verdict r.answer=expected && get (verify ~premises ~goal r)) "wrong scoped answer"
let together = Shared {binder="b";target="+Book";body="+Reader+(+(Chose±b')+(Kept±b'))"}
let ada = Shared {binder="b";target="+Book";body="±Ada*+(+(Chose±b')+(Kept±b'))"}
let refuse goal =
  match ask ~premises:[] ~goal () with
  | Error {kind=Outside_fragment;span=Some _;_} -> ()
  | _ -> failwith "no located scope error"

let () =
  test "replay binds the written local fields before elimination" (fun () ->
      let r=get (ask ~premises:[ada] ~goal:ada ()) in
      let respelled=Shared {binder="x";target="+Book";body="±Ada*+(+(Chose±x')+(Kept±x'))"} in
      check_sources (fun ~premises ~goal -> verify ~premises ~goal r)
        ~original:ada ~respelled);
  test "same pair implies separate choices and a passive expansion" (fun () ->
      decide [together] (Plain "+Reader+(Chose+Book)") Yes;
      decide [together] (Plain "+Reader+(Kept+Book)") Yes;
      let expansion=Plain "+Book+(+(Chose₂₁±Ada*)+(Kept₂₁±Ada*))" in
      decide [ada] expansion Yes;
      decide [expansion] ada Yes);
  test "denial permits different books and exports no local name" (fun () ->
      let premises=[Plain "±Ada*+(Chose+Book)";Plain "±Ada*+(Kept+Book)"] in
      let r=get (ask ~premises ~goal:ada ()) in
      check (verdict r.answer=Open) "merged books";
      match r.answer with
      | Compared {positive=Model m;_} ->
          let a=List.assoc ("Ada",true) m.owners in
          check (List.length m.owners=1) "binder escaped";
          let objects verb = List.filter_map (function
            | Tfl.Binary_form.Edge (v,i,j) when i=a && v=verb -> Some j | _ -> None) m.facts in
          let chose=objects "Chose" and kept=objects "Kept" in
          check (chose<>[] && kept<>[] && not (List.exists (fun i -> List.mem i chose) kept))
            "no separating model"
      | _ -> failwith "expected model");
  test "all fixed pair truth assignments including denial" (fun () ->
      let goal=Shared {binder="b";target="±B*";body="±A*+(+(C±b')+(K±b'))"} in
      List.iter (fun x -> List.iter (fun y ->
          let edge v truth=Plain ("±A*"^(if truth then "+" else "-")^"("^v^"±B*)") in
          decide [edge "C" x;edge "K" y] goal (if x && y then Yes else No))
          [false;true]) [false;true]);
  test "wrong object, capture, quantifier and unmarked proper name are refused" (fun () ->
      List.iter (fun body -> refuse (Shared {binder="b";target="+Book";body}))
        ["+X+(+(C±b')+(K±z'))";"+b'+(+(C±b')+(K±b'))";
         "+X+(+(C±b')+(K+b'))";"+X+(+(C±b')+(K±b*))"];
      decide [Plain "±b'+P"] (Plain "±b'+P") Yes);
  let self subject=Self {binder="s";body=subject^"+(Shaves±s')"} in
  test "p. 156 barber inference and its false converse" (fun () ->
      let premise=Plain "-Barber+Philosopher" in
      decide [premise;self "+Barber"] (self "+Philosopher") Yes;
      decide [premise;self "+Philosopher"] (self "+Barber") Open;
      decide [Plain "-Barber-Barber"] (self "-Barber") Yes;
      decide [Plain "-Barber-Barber"] (self "+Barber") No);
  test "a different barber, a common person and the diagonal" (fun () ->
      let ps=List.map (fun s -> Plain s)
        ["±a*+Barber";"±b*+Barber";"±a*-b*";"±a*+(Shaves±b*)";"±a*-(Shaves±a*)"] in
      decide ps (self "-Barber") No;
      decide (Plain "-Barber+(Shaves±b*)"::ps) (self "+Barber") Yes;
      decide [self "-Barber";Plain "±a*+Barber"] (Plain "±a*+(Shaves±a*)") Yes;
      decide [self "-Barber";Plain "±a*+Barber"] (Plain "-Barber+(Shaves±a*)") Open;
      decide [self "+Barber"] (Plain "+Barber+(Shaves+Barber)") Yes;
      refuse (Self {binder="s";body="+Barber+(Shaves±x')"}));
  let students binder body=Each {binder;guard="+Student+Cheats";effect=Test body} in
  test "a distributed conditional is exactly its unary paraphrase" (fun () ->
      let rule=students "s" "±s'+Found" and paraphrase=Plain "-(+Student+Cheats)+Found" in
      decide [rule] paraphrase Yes;decide [paraphrase] rule Yes;
      decide [rule] (students "t" "±t'+Found") Yes;
      decide [rule;Plain "-Student-Student"] (Plain "+Student+Found") No;
      decide [rule;Plain "±Ada*+(+Student+Cheats)"] (Plain "±Ada*+Found") Yes;
      decide [rule;Plain "±Ada*+Student"] (Plain "±Ada*+Found") Open);
  test "renaming cannot capture a fixed prime or cross scopes" (fun () ->
      refuse (students "t" "±s'+Found");
      refuse (students "s" "±s'+(Knows±s')");
      refuse (Each {binder="s";guard="+s'+Cheats";effect=Test "±s'+Found"});
      decide [students "s" "±s'+Found"] (Plain "±s'+Found") Open);
  let fact=Plain "±Ada*+(+Reader-Staff)" in
  let rule=Each {binder="r";guard="+Reader-Staff";
    effect=Same {binder="b";target="+Book";body="±r'+(+(Chose±b')+(Kept±b'))"}} in
  test "one rule, one individual answer and no invented name" (fun () ->
      let pattern={binder="x";target="+Book";body="±Ada*+(+(Kept±x')+(Chose±x'))"} in
      let premises=[fact;rule] in
      decide premises (Shared pattern) Yes;
      let r=get (project ~premises ~pattern ()) in
      check (verdict r.argument.answer=Yes &&
             List.map (fun x -> x.key,verdict x.evidence) r.rows=[("Ada",true),Open])
        "anonymous witness named";
      let explicit=Plain "±Blue*+(+Book+(Kept₂₁±Ada*)+(Chose₂₁±Ada*))" in
      let r=get (project ~premises:(explicit::premises) ~pattern ()) in
      check (List.exists (fun x -> x.key=("Blue",true) && verdict x.evidence=Yes) r.rows)
        "did not project named choice";
      refuse (Each {binder="b";guard="+Reader-Staff";
          effect=Same {binder="b";target="+Book";body="±b'+(+(C±b')+(K±b'))"}}));
  test "weaker two-object rule exposes a separated countermodel" (fun () ->
      let premises=[fact;Plain "-Reader+Ada*";Plain "±Ada*-Book";
        Plain "-(+Reader-Staff)+(+(Chose+Book)+(Kept+Book))"] in
      let r=get (ask ~premises ~goal:ada ()) in
      match r.answer with
      | Compared {positive=Model m;_} ->
          let a=List.assoc ("Ada",true) m.owners in
          let edge verb=List.filter_map (function
              | Tfl.Binary_form.Edge (v,i,j) when v=verb && i=a -> Some j | _ -> None) m.facts in
          (match edge "Chose",edge "Kept" with
           | [i],[j] -> check (i<>j && a<>i && a<>j && m.size=3) "wrong participants"
           | _ -> failwith "unexpected choices")
      | _ -> failwith "missing countermodel");
  test "guard restrictions remain active in either source order" (fun () ->
      let ps=[fact;Plain "-Reader+Ada*";Plain "±Ada*-Book";
              Plain "-Reader+(+(Chose+Book)+(Kept+Book))"] in
      List.iter (fun premises ->
          let r=get (ask ~limit:20000 ~premises ~goal:ada ()) in
          check (verdict r.answer=Open) "unrestricted witness loop") [ps;List.rev ps]);
  test "different books per reader and only one of two chosen books kept" (fun () ->
      let open Tfl.Binary_form in
      let bound ps q owners size facts =
        let ps,q=get (inputs ps q) in
        let b=Tfl.Derive.create_work_budget () in
        let claims=List.map (fun p -> p.claim) ps in
        let v,side=Tfl.Binary.obligations b claims q.claim in
        check (satisfies b v (side With_denial) {size;owners;facts}) "rejected countermodel" in
      let reader i=Class (("Reader",false),i) and book i=Class (("Book",false),i) in
      let chooses i j=Edge ("Chose",i,j) and keeps i j=Edge ("Kept",i,j) in
      bound [rule] (Plain "+Book+(+(Chose₂₁-Reader)+(Kept₂₁-Reader))") [] 4
        [reader 0;reader 1;book 2;book 3;chooses 0 2;keeps 0 2;chooses 1 3;keeps 1 3];
      bound [fact;rule;ada] (Plain "±Ada*+(Kept-(+Book+(Chose₂₁±Ada*)))")
        [("Ada",true),0] 3
        [reader 0;book 1;book 2;chooses 0 1;chooses 0 2;keeps 0 2]);
  test "a relative clause on the same pair is reducible in either direction" (fun () ->
      let relative=Shared {binder="x";target="+(+Book-Sold)";
                           body="±Ada*+(+(Chose±x')+(Describes₂₁±x'))"} in
      let expanded=Plain "+(+Book-Sold)+(+(Chose₂₁±Ada*)+(Describes±Ada*))" in
      decide [relative] expanded Yes;decide [expanded] relative Yes);
  test "a third live point, backward use and plural or free antecedents are refused" (fun () ->
      List.iter refuse
        [Self {binder="s";body="+Girl+(Hates+(Loves+(MotherOf±s')))"};
         Self {binder="s";body="+Reader+(Gave+Book±s')"};
         Each {binder="s";guard="+Student+(Sees±s')";effect=Test "±s'+Found"};
         Shared {binder="b";target="+Book";body="+Reader+(+(C±b')+(K±they'))"};
         Shared {binder="b";target="+b'";body="+Reader+(+(C±b')+(K±b'))"}]);
  finish "scoped"
