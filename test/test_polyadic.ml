open Harness
open Tfl.Polyadic
let get = function Ok x -> x | Error e -> failwith e.Tfl.Safe.message
let read s=(get (parse s)).term
let () =
  test "sailor dyads keep all three roles and order" (fun () ->
      let t=read "+S+(G-C+T)" in
      check_eq (nested t) "+S{1}+(−C{2}+(+T{3}+G))";
      check_eq (print t) "+S+(G−C+T)";
      let t=read "±A₂*-(G₃₁₂±A₂*±B*)" in
      check_eq (nested t) "±A₂*{3}−(±A₂*{1}+(±B*{2}+G))";
      check (read (print t)=t) "shared participant");
  test "every admitted arity round trips and keeps a reversal distinct" (fun () ->
      for n=2 to 9 do
        let role=List.init n (fun i -> n-i) in
        let source verb="+X+("^verb^String.concat "" (List.init (n-1)
            (fun i -> (if i mod 2=0 then "+" else "-")^"Y"^string_of_int i))^")" in
        let t=read (source (Tfl.Infer.make_head_name "R" role)) in
        check (read (print t)=t && key t=("R",n) && t<>read (source "R") &&
               List.map (fun s -> s.role) t.slots=role) "permutation"
      done);
  test "bad permutations, levels and ambiguous suffixes stay outside" (fun () ->
      List.iter (fun s -> match parse s with
          | Error {kind=Outside_fragment;span=Some _;_} -> () | _ -> failwith s)
        ["+X+(R₁₁₃+Y+Z)";"+X+(R₂+Y)";"+X+(R+A+B+C+D+E+F+G+H+I)";
         "+X+(R±Y+Z)";"+X+(R+Y+Z²)"]);
  test "all marked ternary passives agree on every two-point extension" (fun () ->
      let formulas=List.concat_map (fun prefix ->
          List.concat_map (fun a -> List.map (fun b ->
              p (prefix^"S+(G₃₁₂"^a^"C"^b^"T)")) ["+";"-"]) ["+";"-"]) ["+";"-"] in
      let cases=List.concat_map (fun source ->
          List.map (fun (r:Tfl.Relational.passive) ->
              source,r.p_prop,r.equivalent,ref false) (Tfl.Relational.passives source)) formulas in
      check (List.length cases=16) "missing exchange";
      let tuples=Semantics.all_tuples 2 3 in
      for mask=0 to 255 do
        let rels=["G/3",Semantics.subset tuples mask] in
        for sets=0 to 63 do
          let m:Semantics.model={n=2;full=3;rels;singular=[];
            unary=["S",sets land 3;"C",(sets lsr 2) land 3;"T",sets lsr 4]} in
          List.iter (fun (source,target,_,diff) ->
              if Semantics.eval_prop source m<>Semantics.eval_prop target m then diff:=true) cases
        done
      done;
      List.iter (fun (source,_,allowed,diff) ->
          check (allowed <> !diff) (Tfl.Notation.print_proposition source)) cases);
  test "case A and a negative relation at fixed participants" (fun () ->
      let source=p "±s*+(R-A+B)" in
      let m:Semantics.model={n=1;full=1;singular=["s",0;"t",0;"u",0];
                            unary=["A",0;"B",0];rels=["R/3",[]]} in
      check (Semantics.eval_prop source m && not (Semantics.eval_prop (p "+B+B") m)) "case A";
      let ps=Tfl.Relational.passives source in
      check (List.length ps=2) "lost passive";
      List.iter (fun (r:Tfl.Relational.passive) ->
          check (r.equivalent=(r.swapped=1) && Semantics.eval_prop r.p_prop m=r.equivalent)
            "illegal crossing") ps;
      let neg=p "±s*-(R±t*±u*)" and rev=p "±u*-(R₃₂₁±t*±s*)" in
      check (Tfl.Relational.passives neg=[]) "unsupported negative rewrite";
      List.iter (fun tuples ->
          let m={m with n=3;full=7;singular=["s",0;"t",1;"u",2];rels=["R/3",tuples]} in
          check (Semantics.eval_prop neg m=Semantics.eval_prop rev m &&
                 Semantics.eval_prop neg m=(tuples=[])) "negative edge") [[];[[|0;1;2|]]]);
  test "association follows only a shared role and round trips in both directions" (fun () ->
      List.iter (fun (a,b,r) ->
          let forward=get (associate ~paired:r a) and back=get (associate ~paired:r b) in
          check (forward.shifted=p b && back.shifted=p a) "wrong pair";
          for mask=0 to 15 do
            for sets=0 to 15 do
              let m:Semantics.model={n=2;full=3;unary=["A",sets land 3;"B",sets lsr 2];
                singular=[];rels=["R/2",Semantics.subset (Semantics.all_tuples 2 2) mask]} in
              List.iter (fun s ->
                  check (not (Semantics.eval_prop s.original m) || Semantics.eval_prop s.shifted m)
                    "lost direction") [forward;back]
            done
          done)
        ["+A+(R+B)","+(R₂₁+A)+B",1;"+A+(R₂₁+B)","+(R+A)+B",2]);
  test "no unpaired join or quantity change" (fun () ->
      List.iter (fun s -> match associate ~paired:2 s with
          | Error {kind=Outside_fragment;span=Some _;_} -> () | _ -> failwith s)
        ["+A+(R+B)";"+A+(R₂₁-B)";"+A+(+C+B)";"+A+(R+B+C)";"-(R+A)+B"]);
  test "forget the giver and recipient by role without renaming the relation" (fun () ->
      let text="+Toy+(G₃₁₂+Sailor+Child)" in
      let projection=get (project ~hide:[1;2] text) in
      let print=Tfl.Notation.print_proposition in
      check (List.map (fun s -> s.role) projection.visible=[3]) "wrong projection";
      check_eq (print projection.conclusion) "+Toy+(G₃₁₂+(−(+U−U))+(−(+U−U)))";
      check (get (licenses ~hide:[1;2] text (print projection.conclusion))) "forward";
      check (not (get (licenses ~hide:[1;2] (print projection.conclusion) text))) "inverse";
      check (not (get (licenses ~hide:[1;2] text "+Toy+Given"))) "invented predicate";
      let seen=ref false in
      for mask=0 to 255 do
        let m:Semantics.model={n=2;full=3;singular=[];
          unary=["Toy",2;"Sailor",1;"Child",1;"U",mask land 3];
          rels=["G/3",Semantics.subset (Semantics.all_tuples 2 3) mask]} in
        let before=Semantics.eval_prop (p text) m
        and after=Semantics.eval_prop projection.conclusion m in
        check (not before || after) "lost tuple";
        if after && not before then seen:=true
      done; check !seen "inverse did not fail");
  test "projection refuses bad indices, negative contexts and varying universals" (fun () ->
      List.iter (fun (hide,s) ->
          match project ~hide s with Error {kind=Outside_fragment;_} -> () | _ -> failwith s)
        [[1;1],"+A+(R+B)";[0],"+A+(R+B)";[1;2],"+A+(R+B)";[2],"+A-(R+B)";
         [1],"+S+(G-C+T)"]);
  test "every generated expression still fits the guarded core grammar" (fun () ->
      let over = function
        | Error {Tfl.Safe.kind=Resource_limit;span=Some _;_} -> ()
        | _ -> failwith "unreadable output" in
      let canonical n=parse ("-X+(R+" ^ String.make n 'a' ^ ")") in
      ignore (get (canonical 65527)); over (canonical 65528);
      let long n="+" ^ String.make n 'A' ^ "+(R+Z)" in
      ignore (get (associate ~paired:1 (long 65523))); over (associate ~paired:1 (long 65524));
      ignore (get (project ~hide:[2] (long 65517))); over (project ~hide:[2] (long 65518));
      let rec nest = function 0 -> "X" | n -> "(-" ^ nest (n-1) ^ ")" in
      let move n=associate ~paired:1 ("+"^nest n^"+(R+Y)") in
      ignore (get (move 63)); over (move 64);
      over (parse ("+X+(R+(" ^ String.concat "" (List.init 16390 (fun _ -> "-Y")) ^ "))")));
  test "removing the unnamed successor destroys a universal" (fun () ->
      let source=p "-D+(R+D)" and fixed=p "±s*+D" in
      let whole:Semantics.model={n=2;full=3;singular=["s",0];unary=["D",3];
                                 rels=["R/2",[[|0;1|];[|1;0|]]]} in
      let reduced={whole with n=1;full=1;unary=["D",1];rels=["R/2",[]]} in
      check (Semantics.eval_prop fixed whole && Semantics.eval_prop fixed reduced &&
             Semantics.eval_prop source whole && not (Semantics.eval_prop source reduced))
        "unary restriction is not a relational bound";
      let r=get (Tfl.Binary.ask ~premises:["±s*+D";"-D+(R+D)"] ~goal:"±s*+(R±s*)" ()) in
      check (Tfl.Answer_policy.verdict r.answer=Open) "silently used a one-point universe");
  test "whole-block denial and a repeated position, checked independently" (fun () ->
      let cases=["+S+(G-C+T)","-S-(G-C+T)";"-S+(G+C-T)","+S-(G+C-T)";
                 "±a*+(G±a*-T)","±a*-(G±a*-T)"] in
      let tuples=Semantics.all_tuples 2 3 in
      List.iter (fun (s,d) ->
          let original=p s and denial=p d in
          for mask=0 to 255 do
            for sets=0 to 63 do
              let m:Semantics.model={n=2;full=3;singular=["a",0];
                unary=["S",sets land 3;"C",(sets lsr 2) land 3;"T",sets lsr 4];
                rels=["G/3",Semantics.subset tuples mask]} in
              check (Semantics.eval_prop original m<>Semantics.eval_prop denial m)
                "not exact complements"
            done
          done;
          match Tfl.Poly_ground.ask ~premises:[s] ~goal:s () with
          | Error {kind=Outside_fragment;span=Some _;_} -> ()
          | _ -> failwith "quantified block promoted to open tuple") cases);
  finish "polyadic"
