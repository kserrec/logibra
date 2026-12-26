(* Standalone dev client. The collector appends the four committed inputs. *)
let take premise conclusion =
  let stacks = ref [] in
  let save _ = stacks := Printexc.get_callstack 64 :: !stacks in
  let old = Sys.signal Sys.sigprof (Signal_handle save) in
  let timer delay =
    ignore (Unix.setitimer Unix.ITIMER_PROF
              { it_interval = delay; it_value = delay }) in
  timer 0.002;
  let result = Fun.protect
      ~finally:(fun () -> timer 0.; Sys.set_signal Sys.sigprof old)
      (fun () -> Tfl.Safe.check ~premises:[premise] ~conclusion) in
  (match result with
   | Error {kind = Tfl.Safe.Resource_limit; where = Some "argument"; message; _}
     when message = Tfl.Derive.work_limit_message Tfl.Derive.default_max_work -> ()
   | _ -> failwith "changed work refusal");
  let bins = Hashtbl.create 20 in
  let count stack =
    let first = ref "unknown" and path = ref "unknown" in
    let frame slot =
      match Printexc.Slot.name slot, Printexc.Slot.location slot with
      | Some name, Some pos when String.starts_with ~prefix:"lib/tfl/" pos.filename ->
          if !first = "unknown" then (first := name; path := "other");
          if !path = "other" then (
            if String.ends_with ~suffix:"Rules.donate" name then path := "donate"
            else if String.ends_with ~suffix:"Rules.add" name then path := "add")
      | _ -> () in
    Option.iter (Array.iter frame) (Printexc.backtrace_slots stack);
    let key = !first, !path in
    Hashtbl.replace bins key (1 + Option.value ~default:0 (Hashtbl.find_opt bins key)) in
  List.iter count !stacks;
  let rows = Hashtbl.fold (fun (name, path) n acc ->
      `List [`String name; `String path; `Int n] :: acc) bins [] in
  print_endline (Yojson.Basic.to_string (`List (List.sort compare rows)))

let () = List.iter (fun (premise, conclusion) -> take premise conclusion)
