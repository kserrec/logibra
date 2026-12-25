(* Separate release client, outside the timing path. *)
open Tfl
open Evidence_data
module E = Exact_counting
module S = Szabolcsi
module P = Proportions

let checked = function Ok x -> x | Error _ -> failwith "expected success"

let replay expected wire =
  let proof=checked (Evidence.replay ~expected wire) in
  if checked (Evidence.export proof)<>wire then failwith "changed record"

let diagnostic kind = function
  | Error (f:Safe.failure) when f.kind=kind -> f.message
  | _ -> failwith "wrong refusal"

let finite ask request evidence =
  let r:_ E.report=checked (ask E.Finite None) in
  let short=diagnostic Safe.Resource_limit (ask E.Finite (Some (r.work-1))) in
  if checked (ask E.Finite (Some r.work))<>r then failwith "changed boundary";
  let outside=diagnostic Safe.Outside_fragment (ask E.Unrestricted None) in
  let wire=checked (Evidence.export (checked (Evidence.check request (evidence r.certificate)))) in
  replay request wire;
  let status=Runtime.answer_verdict_name (E.verdict r) in
  if status<>"open" then failwith "expected both models";
  print_endline (Yojson.Basic.to_string
    (`Assoc ["status",`String status;"work",`Int r.work;"wire",`String wire;
             "short",`String short;"outside",`String outside]))

let profiles () =
  let premises=[] in
  let goal=S.more "+A−B" "+(+C+D+E+F+G)+H" in
  finite (fun domain max_work -> S.Exact.ask ~domain ?max_work ~premises ~goal ())
    (Szabolcsi_exact (E.Finite,{premises;goal})) (fun c -> Szabolcsi_decision c);
  let share system quantity body =
    let goal=P.{quantity;body} in
    finite (fun domain max_work -> P.Exact.ask ~domain ?max_work ~system ~premises ~goal ())
      (Proportions_exact (system,E.Finite,{premises;goal})) (fun c -> Proportion_decision c) in
  share P.Szabolcsi P.Some_of "+(−A−B−C−D−E−F−G)−H";
  share P.Szabolcsi (P.At_least (1,1_000_000_000)) "+A+(−B−C−D−E−F−G−H)";
  share (P.Peterson {many=None}) P.Most "+A+(−B−C−D−E−F−G−H)"

let () =
  match Sys.argv.(1) with
  | "profiles" -> profiles ()
  | "replay" ->
      let names=List.init 16 (fun i -> "+C"^string_of_int i) in
      let premises=List.map (fun s -> Numerical.count 1 ("−Applicant"^s)) names in
      let goal=Numerical.count 0 ("−Applicant+("^String.concat "" names^")") in
      replay (Numerical_exact {premises;goal}) (read_line ())
  | _ -> invalid_arg "mode"
