(* Supplemental same-path check in the disposable Step 42.3 fixture. *)
open Tfl
module M = Modules
module J = Yojson.Basic

let () =
  let j = J.from_string (read_line ()) in
  let field k = J.Util.(member k j |> to_string) in
  let path = field "path" and goal = field "goal" in
  let file = Filename.concat (Filename.dirname path) "people.tfl" in
  let before = In_channel.with_open_bin file In_channel.input_all in
  let write text = Out_channel.with_open_bin file (fun c -> output_string c text) in
  let build () = Result.get_ok (M.build path) in
  let answer (p:M.project) =
    let r = Result.get_ok (M.ask p.snapshot goal) in
    let entry,files = M.sources p.snapshot in
    let request = Evidence_data.Modules {entry;files;goal} in
    let proof = Result.get_ok (Evidence.check request (Linked_rounds r.evidence)) in
    let wire = Result.get_ok (Evidence.export proof) in
    let state = Runtime.answer_verdict_name (Answer_policy.verdict r.evidence.proof.answer) in
    `Assoc ["state",`String state; "work",`List [`Int p.work;`Int r.work];
            "pin",`String p.fingerprint; "wire",`String wire]
  in
  let original = build () in
  let first = answer original in
  let changed,held = Fun.protect ~finally:(fun () -> write before) (fun () ->
      write (field "edit");
      let next = answer (build ()) in
      next,answer original) in
  let restored = answer (build ()) in
  print_endline (J.to_string (`List [first;changed;held;restored]))
