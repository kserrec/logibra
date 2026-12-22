(* Szabolcsi's reading of counted statements, after the 2025 account. A
   particular value is exclusive, so +0 is “some”. A star subtracts one. *)
include Counts

type statement =
  | Quantified of { value:int; starred:bool; body:string; denied:bool }
  | Exactly of { value:int; body:string }
  | More of { left:string; right:string; denied:bool }
let quantified ?(starred=false) ?(denied=false) value body = Quantified {value;starred;body;denied}
let exactly value body = Exactly {value;body}
let more ?(denied=false) left right = More {left;right;denied}

let profile = "szabolcsi-counts-0.1"
let bytes = function
  | Quantified {body;_} | Exactly {body;_} -> String.length body
  | More {left;right;_} -> String.length left + String.length right

let trivial () =
  Infer.engine_error "More than −1 is true of every class. Use a starred value of 1 or more"
let impossible () = Infer.engine_error "Fewer than 0 is true of no class"

let quantify ~value ~starred ~denied sign s t =
  check_value value;
  if starred && value=0 then (if sign=Ast.Minus then impossible () else trivial ());
  let n=if starred then value-1 else value in
  let c=if sign=Minus then claim At_most n s (complement t) else claim At_least (n+1) s t in
  [if denied then deny c else c]

let exact value sign s t =
  check_value value;
  if sign<>Ast.Plus then Infer.engine_error "Write an exact count with a + subject";
  if value=0 then [claim At_most 0 s t]
  else [claim At_least value s t;claim At_most value s t]

let intersection sign s t =
  if sign<>Ast.Plus then Infer.engine_error "Compare two dyads with + subjects";
  s,t

let parse b ~where written =
  match written with
  | Quantified {value;starred;body;denied} ->
      parse_dyad b ~where body (quantify ~value ~starred ~denied)
  | Exactly {value;body} -> parse_dyad b ~where body (exact value)
  | More {left;right;denied} ->
      let* x,span=parse_dyad b ~where:(where^", first count") left intersection in
      let* y,_=parse_dyad b ~where:(where^", second count") right intersection in
      let c=above 1 x y in
      Ok ([if denied then deny c else c],span)

let run ?max_work ~premises ~goal f = Counts.run ?max_work ~profile ~bytes ~parse ~premises ~goal f
let compile ?max_work ~premises ~goal () = run ?max_work ~premises ~goal (fun _ a -> a)
let evaluate ?max_work ~model ~premises ~goal () =
  run ?max_work ~premises ~goal (fun b a -> evaluate b a model)
let ask ?max_work ~premises ~goal () = run ?max_work ~premises ~goal ask
let verify ?max_work ~premises ~goal certificate =
  run ?max_work ~premises ~goal (fun b a -> replay b a certificate)

module Exact = struct
  let problem b domain a =
    if domain<>Exact_counting.Finite then
      Infer.engine_error "Szabolcsi's counts require finite models";
    (* The shared rule argument records the first span only. Recover
       the other from its original, already validated source field. *)
    let second_span = function
      | More {right;_} ->
          pay b (128+4*String.length right);
          (match Safe.parse_located right with
           | Ok located -> Some (Source.span_of_range right located.range)
           | Error _ -> failwith "Validated comparison could not be located")
      | Quantified _ | Exactly _ -> None in
    Counting_decision.counts ~second_span ~scope:domain b a

  let ask ?max_work ?(domain=Exact_counting.Finite) ~premises ~goal () =
    run ?max_work ~premises ~goal (fun b a ->
        Counting_decision.ask b (problem b domain a))

  let verify ?max_work ?(domain=Exact_counting.Finite) ~premises ~goal certificate =
    run ?max_work ~premises ~goal (fun b a ->
        Counting_decision.verify b (problem b domain a) certificate)
end
