(* Murphree's reading of counted statements over the shared count rules. *)
include Counts

type statement =
  | Count of { value:int; body:string; denied:bool }
  | Exactly of { value:int; body:string }
let count ?(denied=false) value body = Count {value;body;denied}
let exactly value body = Exactly {value;body}

let profile = "numerical-terms-0.1"
let body = function Count {body;_} | Exactly {body;_} -> body

(* An exact count asserts a minimum and a maximum of one intersection.
   At least zero says nothing, so an exact zero is only the maximum. *)
let interpret written sign s t =
  let value=match written with Count {value;_} | Exactly {value;_} -> value in
  check_value value;
  match written,sign with
  | Exactly _,Ast.Plus ->
      if value=0 then [claim At_most 0 s t]
      else [claim At_least value s t;claim At_most value s t]
  | Exactly _,_ -> Infer.engine_error "Write an exact count with a + subject"
  | Count {value=0;_},Plus ->
      Infer.engine_error "At least zero is true of every class. Use a value of 1 or more"
  | Count {denied;_},_ ->
      let c=if sign=Minus then claim At_most value s (complement t) else claim At_least value s t in
      [if denied then deny c else c]

let run ?max_work ~premises ~goal f =
  Counts.run ?max_work ~profile ~bytes:(fun s -> String.length (body s))
    ~parse:(fun b ~where s -> parse_dyad b ~where (body s) (interpret s)) ~premises ~goal f

let compile ?max_work ~premises ~goal () = run ?max_work ~premises ~goal (fun _ a -> a)
let evaluate ?max_work ~model ~premises ~goal () =
  run ?max_work ~premises ~goal (fun b a -> evaluate b a model)
let ask ?max_work ~premises ~goal () = run ?max_work ~premises ~goal ask
let verify ?max_work ~premises ~goal certificate =
  run ?max_work ~premises ~goal (fun b a -> replay b a certificate)

module Exact = struct
  let ask ?max_work ~premises ~goal () =
    run ?max_work ~premises ~goal (fun b a ->
        Counting_decision.ask b (Counting_decision.counts ~scope:Unrestricted b a))

  let verify ?max_work ~premises ~goal certificate =
    run ?max_work ~premises ~goal (fun b a ->
        Counting_decision.verify b (Counting_decision.counts ~scope:Unrestricted b a) certificate)
end
