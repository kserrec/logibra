open Harness
open Tfl.Answer_policy
open Tfl.Binary
let get = function Ok x -> x | Error e -> failwith e.Tfl.Safe.message
let decide premises goal expected =
  let r = get (ask ~premises ~goal ()) in
  check (verdict r.answer=expected && get (verify ~premises ~goal r))
    (String.concat " " (premises@[goal]))

(* The first premise forces coverage by a and b, even if they alias.
   Enumerate every labelled interpretation at sizes one and two. *)
let coverage = "-(-a*)+b*"
let census () =
  let models=ref [] in
  for n=1 to 2 do
    let full=(1 lsl n)-1 and pairs=Semantics.all_tuples n 2 in
    for a=0 to n-1 do for b=0 to n-1 do
      for x=0 to full do for r=0 to (1 lsl (n*n))-1 do
        let m : Semantics.model =
          {n;full;singular=["a",a;"b",b];unary=["X",x];
           rels=["R/2",Semantics.subset pairs r]} in
        if Semantics.eval_prop (p coverage) m then models:=m:: !models
      done done
    done done
  done;
  !models

let compare_all cases =
  let models=census () in
  check (List.length models=132) "census";
  let column s = let prop=p s in List.map (Semantics.eval_prop prop) models in
  List.iter (fun a -> List.iter (fun b ->
      let yes=ref false and no=ref false in
      List.iter2 (fun x y -> if x then (if y then yes else no):=true) (column a) (column b);
      decide [coverage;a] b
        (match !yes,!no with true,true->Open | true,false->Yes | false,true->No | _->Conflict))
      cases) cases

let () =
  test "binary exact census with possible aliases" (fun () ->
      compare_all ["±a*+(R+X)";"±b*-(R-X)";"-X+(R-X)";"+X-(R+X)";
        "-X-X";"+X+X";"±a*+b*";"±a*-b*";"±b*+(R₂₁±a*)";
        "-(R+X)-X";"±a*+(R+(-X))";"±a*-(R±b*)"]);
  test "vacuity, denial and unnamed witnesses" (fun () ->
      decide ["-X-X"] "±a*+(R-X)" Yes;
      decide ["-X-X"] "±a*+(R+X)" No;
      decide ["±a*+(R+b*)";"±b*+X"] "±a*+(R+X)" Yes;
      decide ["±a*+(R+X)";"±a*-X"] "±a*+(R±a*)" Open;
      decide [] "+X+(R+X)" Open;
      decide ["+X+X";"-X-(R-X)"] "+X-(R+X)" Open);
  test "replay checks child coverage and the actual countermodel" (fun () ->
      let premises=["±a*+(R+b*)";"±b*+X"] and goal="±a*+(R+X)" in
      let r=get (ask ~premises ~goal ()) in
      let reject answer = check (not (get (verify ~premises ~goal {r with answer}))) "forgery" in
      match r.answer with
      | Compared ({positive=Closed (Tableau.Split (rule,children));base;_} as c) ->
          List.iter (fun proofs ->
              reject (Compared {c with positive=Closed (Split (rule,proofs))}))
            [[];children@children];
          reject (Compared {c with base={base with facts=[]}})
      | _ -> failwith "missing evidence");
  test "budget recovery and source refusal" (fun () ->
      (match ask ~limit:12 ~premises:[] ~goal:"-X+(R+X)" () with
       | Error {kind=Resource_limit;_} -> () | _ -> failwith "budget");
      List.iter (fun bad ->
          match ask ~premises:["-X-X";bad] ~goal:"-X+X" () with
          | Error {kind=Outside_fragment;span=Some _;where=Some "premise 2";_} -> ()
          | _ -> failwith bad)
        ["+X+(R+Y+Z)";"+X+(R+Y²)";"+X+(R±Y)";"+X+(R₁₁+Y)";"+X+[p]"];
      decide [] "-X+X" Yes);
  test "nested positive, negative and inverse roles over all covered structures" (fun () ->
      compare_all ["±a*+(R+(R-X))";"-X-(R₂₁-(R+X))";"+(R+(R₂₁+X))-X";
        "±a*-(R+(-X))";"±b*+(R-(-X))";"+X+(R+X)";"±a*+b*";"±a*-(R±b*)"]);
  test "independent direct and indirect proofs agree with replay" (fun () ->
      List.iter (fun (ps,q,rule) ->
          let legacy=arg ps q in
          check (verdict_name legacy="valid" && List.mem rule (proof_rules legacy)) rule;
          decide ps q Yes)
        [["-Dog+(Sees-Cat)"],"-Cat+(Sees₂₁-Dog)","Pass";
         ["+Boy+(Lov+Girl)";"-Boy-(Lov+Coward)"],"+Girl-Coward","counterclaim"];
      decide ["-Reader+(Read+Book)"] "+Book+(Read₂₁-Reader)" Open;
      decide ["+Book+(Read₂₁-Reader)"] "-Reader+(Read+Book)" Yes;
      decide ["±a*+(R±b*)";"±b*+(R±c*)"] "±a*+(R±c*)" Open);
  test "nested parse boundary, proof budget and recovery" (fun () ->
      let rec nest n = if n=0 then "X" else "(R+" ^ nest (n-1) ^ ")" in
      (match ask ~premises:[] ~goal:("+X+" ^ nest 65) () with
       | Error {kind=Syntactic;span=Some _;_} -> () | _ -> failwith "depth");
      (match ask ~limit:1500 ~premises:[] ~goal:("+X+" ^ nest 64) () with
       | Error {kind=Resource_limit;_} -> () | _ -> failwith "budget");
      decide [] "+X+(R+(R+X))" Open);
  test "opposed restrictions close before expanding incompatible witnesses" (fun () ->
      List.iter (fun q -> decide [coverage;q] q Yes)
        ["+(R+(R₂₁+X))-X";"+(R₂₁+(R+X))-X";"+(+X+(R+(-X)))+X"]);
  test "opposition at a different point cannot close a branch" (fun () ->
      let goal="±a*+(R+X)" in
      let premises=[goal] in
      let r=get (ask ~premises ~goal ()) in
      let rec forge = function
        | Tableau.Clash (Opposed (i,t)) -> Tableau.Clash (Opposed (i+1,t))
        | Clash _ as p -> p
        | Split (rule,children) -> Split (rule,List.map forge children) in
      match r.answer with
      | Compared ({positive=Closed proof;_} as c) ->
          let answer=Compared {c with positive=Closed (forge proof)} in
          check (not (get (verify ~premises ~goal {r with answer}))) "wrong point"
      | _ -> failwith "missing proof");
  test "a statement assignment must realize one relation and all names" (fun () ->
      let decide premises goal expected =
        let r=get (Statements.ask ~premises ~goal ()) in
        check (verdict r.answer=expected && get (Statements.verify ~premises ~goal r)) goal in
      let direct="±a*+(R±b*)" and inverse="±b*+(R₂₁±a*)" in
      decide [] ("-["^direct^"]+["^inverse^"]") Yes;
      decide ["+["^direct^"]";"-["^inverse^"]"] "+[p]" Conflict;
      decide ["+[-X+Y]";"+[±a*+(R+X)]"] "+[±a*+(R+Y)]" Yes;
      decide ["+[-X+Y]";"+[±a*+(R+Y)]"] "+[±a*+(R+X)]" Open;
      decide ["+[-X-X]";"+[-(-X)+X]"] "-[p]+[±a*+(R+b*)]" Conflict);
  test "check relational conditional columns over the complete covered domain" (fun () ->
      let models=census () and premises=["+[" ^ coverage ^ "]"] in
      let cases=["±a*+(R+X)";"±b*-(R-X)";"-X+(R-X)";"+X-(R+X)";"±a*-(R±b*)"] in
      List.iter (fun a -> List.iter (fun b ->
          let goal="-["^a^"]+["^b^"]" in
          let left=p a and right=p b in
          let truth m = not (Semantics.eval_prop left m) || Semantics.eval_prop right m in
          let expected = if List.for_all truth models then Yes
            else if List.exists truth models then Open else No in
          let r=get (Statements.ask ~premises ~goal ()) in
          check (verdict r.answer=expected) goal) cases) cases);
  finish "binary"
