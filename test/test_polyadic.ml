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
  finish "polyadic"
