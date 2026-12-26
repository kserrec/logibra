(* Disposable client of the private editor module. *)
open Tfl
module J = Yojson.Safe
open J.Util
external now : unit -> float = "logibra_monotonic"

let uri = "file:///traversal.tfl"
let compile text = Source_file.compile ~path:uri text
let action j =
  let line = member "line" j |> to_int and character = member "character" j |> to_int in
  let texts = member "texts" j |> to_list |> List.map to_string in
  let text = List.hd texts in
  match member "action" j |> to_string with
  | "compile" -> fun () -> `List (Editor.diagnostics text (compile text))
  | "invalid" ->
      let bad = text ^ "\255" in
      fun () ->
        let d = compile bad |> Result.get_error |> List.hd in
        `List [`String (Source_file.kind_name d.kind); `Int (Option.get d.line);
               `Int (Option.get d.column)]
  | "edit" -> fun () ->
      `List (List.map (fun s ->
          let result = compile s in
          `Assoc ["errors",`List (Editor.diagnostics s result);
                  "hover", Editor.inspect ~line ~character ~action:`Hover result]) texts)
  | "complete" -> fun () -> Editor.completion ~uri ~line ~character text
  | "format" ->
      let result = compile text in
      fun () -> Result.get_ok (Editor.formatting result)
  | ("hover" | "definition") as op ->
      let action = if op = "hover" then `Hover else `Definition in
      let result = compile text in
      fun () -> Editor.inspect ~line ~character ~action result
  | _ -> invalid_arg "operation"

let peak () =
  In_channel.with_open_text "/proc/self/status" (fun ic ->
      let rec scan () =
        let s = input_line ic in
        if String.starts_with ~prefix:"VmHWM:" s then Scanf.sscanf s "VmHWM: %d kB" Fun.id
        else scan () in
      scan ())

let cost f n =
  let expected = f () in
  Gc.full_major ();
  let gc = Gc.quick_stat () in
  let bytes = Gc.allocated_bytes () in
  let cpu = Sys.time () in
  let start = now () in
  for _ = 1 to n do ignore (Sys.opaque_identity (f ())) done;
  let elapsed = now () -. start in
  let used = Sys.time () -. cpu in
  let allocated = Gc.allocated_bytes () -. bytes in
  let after = Gc.quick_stat () in
  Gc.full_major ();
  let live = (Gc.stat ()).live_words in
  if f () <> expected then failwith "unstable result";
  let per x = `Float (x /. float n) in
  `Assoc ["answer",expected; "peak_kib",`Int (peak ()); "live_words",`Int live;
          "stage",`Assoc ["wall_ms",per (elapsed *. 1000.); "cpu_ms",per (used *. 1000.);
                          "allocated",per allocated;
                          "minor_gc",`Int (after.minor_collections - gc.minor_collections);
                          "major_gc",`Int (after.major_collections - gc.major_collections)]]

let maps j =
  let text = member "text" j |> to_string in
  let positions, cursor = Editor.for_comparison text in
  let offsets = member "cursors" j |> to_list |> List.map (fun p ->
      match cursor ~line:(member "line" p |> to_int) ~character:(member "character" p |> to_int) with
      | None -> `Null | Some i -> `Int i) in
  `List [`List positions; `List offsets]

let () =
  let j = J.from_channel stdin in
  let answer = match Sys.argv.(1) with
    | "map" -> maps j
    | "check" ->
        let f = action j in
        Meter.reset ();
        let result = f () in
        `Assoc ["answer",result; "counts",Meter.report ()]
    | "cost" -> cost (action j) (member "batch" j |> to_int)
    | _ -> invalid_arg "mode" in
  print_endline (J.to_string answer)
