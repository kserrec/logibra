(* Every point is a or b. If the names coincide there is one point.
   Otherwise there are two, up to exchanging their indices. Independently
   assign X, R and S and compute truth directly from the written examples.
   Neither the parser, tableau nor finite evaluator builds a truth column. *)
open Harness
open Tfl
open Answer_policy
open Scoped

type world = { n:int; a:int; b:int; x:int; r:int; s:int }
let bit mask i = mask land (1 lsl i) <> 0
let x w = bit w.x
let r w i j = bit w.r (i*w.n+j)
let s w i j = bit w.s (i*w.n+j)
let exists w f = f 0 || (w.n=2 && f 1)
let all w f = f 0 && (w.n=1 || f 1)
let worlds n =
  let pairs=n*n in
  let mask=(1 lsl pairs)-1 in
  Array.init (1 lsl (n+2*pairs)) (fun k ->
      {n;a=0;b=n-1;x=k lsr (2*pairs);r=k land mask;s=(k lsr pairs) land mask})

let plain = [|
  "±a*+X", (fun w -> x w w.a);
  "±b*-X", (fun w -> not (x w w.b));
  "±b*+(R₂₁±a*)", (fun w -> r w w.a w.b);
  "±a*-(S+(-X))", (fun w -> all w (fun j -> x w j || not (s w w.a j)));
  "±b*+(R-X)", (fun w -> all w (fun j -> not (x w j) || r w w.b j));
  "-X-(R+X)", (fun w -> all w (fun i -> not (x w i) ||
      all w (fun j -> not (x w j && r w i j))));
  "+(-X)+(S₂₁-X)", (fun w -> exists w (fun i -> not (x w i) &&
      all w (fun j -> not (x w j) || s w j i)));
  "-(R+X)+X", (fun w -> all w (fun i -> x w i ||
      all w (fun j -> not (x w j && r w i j))));
  "±a*+(R+(S₂₁+X))", (fun w -> exists w (fun j -> r w w.a j &&
      exists w (fun i -> x w i && s w i j)));
  "+X-(R-(S+(-X)))", (fun w -> exists w (fun i -> x w i &&
      exists w (fun j -> not (r w i j) && exists w (fun k -> not (x w k) && s w j k))));
  "±b*-(+X-(R±a*))", (fun w -> not (x w w.b) || r w w.b w.a);
  "-X+(+(R+X)+(S+X))", (fun w -> all w (fun i -> not (x w i) ||
      (exists w (fun j -> x w j && r w i j) && exists w (fun j -> x w j && s w i j))));
|]

let locals = [|
  Self {binder="i";body="+X-(R±i')"},
    (fun w -> exists w (fun i -> x w i && not (r w i i)));
  Self {binder="i";body="-(-X)+(S±i')"},
    (fun w -> all w (fun i -> x w i || s w i i));
  Shared {binder="j";target="+X";body="±a*+(+(R±j')+(S₂₁±j'))"},
    (fun w -> exists w (fun j -> x w j && r w w.a j && s w j w.a));
  Shared {binder="j";target="-X";body="±b*-(+(R±j')+(S±j'))"},
    (fun w -> exists w (fun j -> x w j && not (r w w.b j && s w w.b j)));
  Each {binder="i";guard="+X-b*";effect=Test "±i'-(S+X)"},
    (fun w -> all w (fun i -> not (x w i) || i=w.b ||
        all w (fun j -> not (x w j && s w i j))));
  Each {binder="i";guard="+X+(S±b*)";
        effect=Same {binder="j";target="+(-X)";body="±i'+(+(R₂₁±j')+(S±j'))"}},
    (fun w -> all w (fun i -> not (x w i && s w i w.b) ||
        exists w (fun j -> not (x w j) && r w j i && s w i j)));
|]

(* Read the returned witness in its own numbering. Do not assume which
   point the solver calls zero or that it distinguishes a and b. *)
let as_world n owners facts =
  let add mask i = mask lor (1 lsl i) in
  let empty={n;a=List.assoc ("a",true) owners;b=List.assoc ("b",true) owners;x=0;r=0;s=0} in
  List.fold_left (fun w -> function
      | Binary_form.Class (("X",false),i) -> {w with x=add w.x i}
      | Edge ("R",i,j) -> {w with r=add w.r (i*n+j)}
      | Edge ("S",i,j) -> {w with s=add w.s (i*n+j)}
      | _ -> failwith "foreign fact") empty facts
let binary (m:Binary_form.model) = as_world m.size m.owners m.facts
let finite (m:Finite.witness) =
  let m=m.structure in
  let edges=List.map (function
      | (v,2),[i;j] -> Binary_form.Edge (v,i,j)
      | _ -> failwith "unexpected arity") m.tuples in
  as_world m.size m.owners (List.map (fun (a,i) -> Binary_form.Class (a,i)) m.members @ edges)

let exercise cases n name assumptions conclusion =
  let base w = w.n=n && 0<=w.a && w.a<n && 0<=w.b && w.b<n &&
    (w.a=w.b)=(n=1) && assumptions w in
  let possible truth = Array.exists (fun w -> base w && conclusion w=truth) cases in
  let yes=possible true and no=possible false in
  let model read test v =
    let w=read v in check (base w && test w) (name ^ " invalid witness") in
  let check_answer read = function
    | Inconsistent _ -> check (not (yes || no)) (name ^ " false conflict")
    | Compared {base;positive;negative} ->
        model read (fun _ -> true) base;
        let side expected truth = function
          | Closed _ -> check (not expected) (name ^ " false refutation")
          | Model m -> check expected (name ^ " spurious model");
              model read (fun w -> conclusion w=truth) m in
        side no false positive;
        side yes true negative in
  check_answer

let get name = function Ok v -> v | Error e -> failwith (name ^ " " ^ e.Safe.message)
let coverage="-(-a*)+b*"
let identity n=if n=1 then "±a*+b*" else "±a*-b*"

let trials count label run =
  let random=Random.State.make [|7;61|] in
  let pick choices=choices.(Random.State.int random (Array.length choices)) in
  List.iter (fun n ->
      let cases=worlds n in
      for i=1 to count do
        let name=Printf.sprintf "%s n=%d case=%d" label n i in
        run n pick cases name
      done) [1;2]

let () =
  test "shared, distributed and diagonal arguments against complete truth columns" (fun () ->
      let choices=Array.append locals (Array.map (fun (s,f) -> Plain s,f) plain) in
      trials 512 "scoped" (fun n pick cases name ->
          let p,f=pick locals in
          let q,g=pick choices in
          let goal,h=pick choices in
          let premises=[Plain coverage;Plain (identity n);p;q] in
          let assess op read answer =
            exercise cases n (op ^ " " ^ name) (fun w -> f w && g w) h read answer in
          let result=get name (Scoped.ask ~premises ~goal ()) in
          assess "tableau" binary result.answer;
          let result=get name (Finite.ask ~size:n ~premises ~goal ()) in
          assess "finite" finite result.answer));
  test "binary implications and nested complements against complete truth columns" (fun () ->
      let claim s="+["^s^"]" in
      trials 256 "binary" (fun n pick cases name ->
          let p,f=pick plain in
          let q,g=pick plain in
          let goal,h=pick plain in
          let premises=[coverage;identity n;p;q] in
          let result=get name (Binary.ask ~premises ~goal ()) in
          exercise cases n name (fun w -> f w && g w) h binary result.answer;
          let premises=[claim coverage;claim (identity n);"-["^p^"]"^claim q] in
          let result=get name (Binary.Statements.ask ~premises ~goal:(claim goal) ()) in
          exercise cases n ("conditional " ^ name) (fun w -> not (f w) || g w) h
            (fun m -> binary m.Statements.domain) result.answer));
  finish "relation_census"
