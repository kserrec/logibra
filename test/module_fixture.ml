open Harness
module M = Tfl.Modules
module F = Tfl.Source_file

let path = Filename.concat

let write root name contents =
  let ch = open_out_bin (path root name) in
  Fun.protect ~finally:(fun () -> close_out ch) (fun () -> output_string ch contents)

let fixture f =
  let root = Filename.temp_file "logibra-modules" "" |> Unix.realpath in
  Sys.remove root;
  Unix.mkdir root 0o700;
  let created = ref [] in
  let create name make =
    let file = path root name in
    if not (List.mem file !created) then created := file :: !created;
    make file in
  let put name contents = create name (fun _ -> write root name contents) in
  let clean () = List.iter (fun file -> match (Unix.lstat file).st_kind with
      | S_DIR -> Unix.rmdir file
      | _ -> Unix.unlink file) !created;
    Unix.rmdir root in
  Fun.protect ~finally:clean (fun () ->
      create "lib" (fun name -> Unix.mkdir name 0o700);
      f root put create)

let header name = "@module " ^ name ^ " positive-rules-0.1\n"
let main = header "Main"
let dep = header "Lib"
let import = "@import Lib \"lib/lib.tfl\"\n"

let club_source name =
  let example = "examples/reading_club" in
  let base = if Sys.file_exists ("../" ^ example ^ "/logibra.json")
    then "../" ^ example else example in
  In_channel.with_open_bin (path base name) In_channel.input_all

let reading_club f =
  fixture (fun root put create ->
      create "club" (fun name -> Unix.mkdir name 0o700);
      List.iter (fun name -> put name (club_source name))
        ["logibra.json";"people.tfl";"club/main.tfl";"club/members.tfl"];
      f root put)

let simple root = M.load ~root ~entry:"main.tfl" ()
let ok = function
  | Ok x -> x
  | Error (e:F.diagnostic) -> failwith (e.path ^ " " ^ e.message)
let refused ?line ?column ?(prefix="") path kind = function
  | Ok _ -> failwith ("accepted input expecting " ^ F.kind_name kind ^ " " ^ prefix)
  | Error (e:F.diagnostic) ->
      check (e.kind=kind && e.path=path && String.starts_with ~prefix e.message
             && (line=None || e.line=line) && (column=None || e.column=column))
        (Printf.sprintf "expected %s %s %s, got %s %s %d:%d %s" path (F.kind_name kind)
           prefix e.path (F.kind_name e.kind) (Option.value e.line ~default:0)
           (Option.value e.column ~default:0) e.message)
