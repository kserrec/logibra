(* Private client, linked to copies of the actual command modules minus
   their executable entry points. The build inserts the 44.1 timer here. *)
open Tfl
module J = Yojson.Safe
open J.Util
external now : unit -> float = "logibra_monotonic"
(* TIMER *)

let path = "boundary.tfl"
let staged f =
  let slot = ref None in
  let open Command in
  staged := Some slot;
  Fun.protect ~finally:(fun () -> staged := None) (fun () ->
      (try f () with Finished 0 -> ());
      match !slot with Some (Standard,s) -> `String s | _ -> failwith "missing command reply")

let action op request =
  match op with
  | "dispatch-tiny" | "dispatch-large" | "search" ->
      fun () -> Engine.dispatch request
  | "render-tiny" | "render-large" | "render-search" ->
      let value = Engine.dispatch request in
      fun () -> `String (Engine.render value)
  | "render-long" ->
      let value = `String (String.make 65536 '\t') in
      fun () -> `String (Runtime_json.to_string value)
  | "refuse" ->
      let value = `String (String.make 4096 '\000') in
      fun () -> (match Runtime_json.to_string ~max_bytes:24577 value with
        | exception Runtime_json.Output_limit -> `String "resource_limit"
        | _ -> failwith "escaped bytes omitted")
  | "check-json" | "check-human" ->
      let json = op = "check-json" in
      fun () -> staged (fun () -> Command.run_check ~json path)
  | "lines-json" | "lines-human" ->
      let session = Source_file.load path |> Result.get_ok |> Session.of_loaded in
      let json = op = "lines-json" in
      fun () -> staged (fun () -> Command.show_lines ~json session)
  | _ -> invalid_arg op

let control () =
  let open Runtime_json in
  let values =
    [`Null; `Bool true; `Bool false; `Int min_int; `Int max_int;
     `Intlit "999999999999999999999999999"; `Float (-0.); `Float 1.25;
     `String ""; `String "a\n\r\b\t\012\\\"/😀読";
     `String (String.init 128 Char.chr);
     `Assoc ["\255", `List [`String "\192\128"; `String "\226\130"; `String "é\128"];
             "k", `Assoc []; "k", `List []]] in
  let check v =
    let wire = to_string v in
    let n = String.length wire in
    List.iter (fun max_bytes ->
        match to_string ~max_bytes v with
        | s when max_bytes >= n && s = wire -> ()
        | exception Output_limit when max_bytes < n -> ()
        | _ -> failwith "adjacent budget") [-1;0;n-1;n;n+1];
    wire in
  List.iter (fun value -> print_endline (check value)) (values @ [`List values]);
  (* Cancel after rendering, before acceptance. Only the parent publishes. *)
  (match Process_control.run ~timeout_ms:5000 (fun () ->
       let s = to_string (`List values) in
       Unix.kill (Unix.getppid ()) Sys.sigint;
       Unix.sleepf 2.; s) with
   | Error Operation.Cancelled -> ()
   | _ -> failwith "cancelled reply accepted");
  print_endline (Result.get_ok (Process_control.run ~timeout_ms:5000
      (fun () -> to_string (`String "recovered"))))

let cap () =
  let open Runtime_json in
  let item n = `String (String.make n 'x') in
  let full = item 65533 in
  let payload n = `List (List.init 512 (fun i -> if i = 511 then item n else full)) in
  let refuse max_bytes n =
    match to_string ~max_bytes (payload n) with
    | exception Output_limit -> ()
    | _ -> failwith "reply cap" in
  refuse (Limits.reply_bytes-1) 65532;
  refuse max_int 65533;
  print_endline (to_string (payload 65532));
  print_endline (to_string (`Bool true))

let () =
  match Sys.argv.(1) with
  | "control" -> control ()
  | "cap" -> cap ()
  | "transport" ->
      let wire = read_line () in
      (try while true do ignore (read_line ()); Engine.out wire done with End_of_file -> ())
  | op ->
      let request = J.from_channel stdin in
      let f = action op request in
      let batch = int_of_string Sys.argv.(2) in
      print_endline (J.to_string (if batch = 0 then f () else cost f batch))
