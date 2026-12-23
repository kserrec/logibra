open Tfl
module M = Modules

let escape = Terminal_field.escape_terminal_field

let get = function
  | Ok x -> x
  | Error (d:Source_file.diagnostic) ->
      Printf.eprintf "%s:%d:%d %s\n" (escape d.path) (Option.value d.line ~default:0)
        (Option.value d.column ~default:0) (escape d.message);
      exit 1

let () =
  let root = if Array.length Sys.argv=2 then Sys.argv.(1)
    else Filename.concat (Sys.getcwd ()) "examples/reading_club" in
  let load () = get (M.load ~root ~entry:"club/main.tfl" ()) in
  let project = load () in
  List.iter (fun (goal,expected) ->
      let start = Unix.gettimeofday () in
      let r = get (M.ask project goal) in
      let elapsed = Unix.gettimeofday () -. start in
      let proof = r.evidence.proof and origins = r.evidence.provenance in
      let answer = Answer_policy.verdict proof.answer in
      if answer<>expected || not (get (M.verify (load ()) goal r.evidence)) then
        failwith "Unexpected result or replay";
      let verdict = match answer with Yes -> "yes" | No -> "no" | Open -> "open"
        | Conflict -> "conflict" in
      let size = String.length (Marshal.to_string r.evidence []) in
      Printf.printf "%s  %s  replayed  %d rounds  %d work  %d bytes  %.6fs\n"
        goal verdict (List.length proof.rounds) r.work size elapsed;
      List.iter (fun (g:M.grounding) ->
          let rule = List.nth origins.rules (g.rule_id-1) in
          Printf.printf "  round %d  %s (%s:%d)  %s\n" g.round (escape rule.site.owner)
            (escape rule.site.path) rule.site.span.start_pos.line (escape rule.site.text);
          List.iter (fun (variable,id) ->
              let p = List.nth origins.premises (id-1) in
              Printf.printf "    %s from %s:%d  %s\n" (escape variable) (escape p.path)
                p.span.start_pos.line (escape p.text)) g.bindings) origins.groundings)
    ["±People.Ada*+Eligible",Yes;"±People.Ben*+Eligible",Open];
  match M.ask project "±People.Ada*+People.Staff" with
  | Error {kind=Name_resolution;message;_} -> Printf.printf "Refused  %s\n" (escape message)
  | _ -> failwith "Expected refusal of a private reference"
