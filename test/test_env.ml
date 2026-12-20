(* Exercise the translation client's line reader and process precedence
   with synthetic inputs. No credentials or dotenv files are needed. *)
module Env = Translate.Env

let check name b = if not b then failwith ("test_env: " ^ name)

let () =
  let key = Printf.sprintf "LOGIBRA_TEST_SETTING_%d" (Unix.getpid ()) in
  let lines = ref [
    "# comment line";
    "  " ^ key ^ " = sample-value ";
    "QUOTED=\"with spaces\"";
    "SINGLE='single'";
    "EQUALS=a=b=c";
    "";
    "   # indented comment";
    "=novalue";
    "NOEQUALS";
    "EMPTY=";
    key ^ "=later";
  ] in
  let next_line () =
    match !lines with
    | [] -> raise End_of_file
    | line :: rest -> lines := rest; line in
  let bindings = Env.read_bindings next_line in
  let get name = List.assoc_opt name bindings in
  check "trimmed key and first value" (get key = Some "sample-value");
  check "double quotes stripped" (get "QUOTED" = Some "with spaces");
  check "single quotes stripped" (get "SINGLE" = Some "single");
  check "split on first = only" (get "EQUALS" = Some "a=b=c");
  check "empty value allowed" (get "EMPTY" = Some "");
  check "empty key skipped" (get "" = None);
  check "line without equals skipped" (get "NOEQUALS" = None);
  check "absent name" (get "MISSING" = None);
  check "comments and blank lines skipped" (List.length bindings = 6);
  check "fallback when unset"
    (Env.lookup ~fallback:(fun () -> bindings) key = Some "sample-value");
  (* Use ordinary equations to exercise the public path through [load]. *)
  let path = Filename.temp_file "logibra-arithmetic" ".txt" in
  Fun.protect ~finally:(fun () -> Sys.remove path) (fun () ->
      let oc = open_out path in
      Fun.protect ~finally:(fun () -> close_out oc) (fun () ->
          output_string oc "2 + 2 = 4\n3 + 5 = 8\n");
      check "get reads a second line from the supplied path"
        (Env.get ~path "3 + 5" = Some "8");
      Unix.putenv "3 + 5" "eight";
      check "process value wins over readable text"
        (Env.get ~path "3 + 5" = Some "eight"));
  check "missing file reads as no bindings" (Env.get ~path key = None);
  Unix.putenv key "from-process";
  check "process value wins without opening a file"
    (Env.lookup ~fallback:(fun () -> failwith "unexpected fallback") key = Some "from-process");
  check "exported value with missing file" (Env.get ~path key = Some "from-process");
  print_endline "test_env: 15 checks passed"
