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
  finish "scoped"
