(* Exercise the actual stdio peer, independently framing both directions. *)
open Harness
open Yojson.Safe.Util

let binary name =
  let path = "bin/" ^ name ^ ".exe" in
  if Sys.file_exists ("../" ^ path) then "../" ^ path else "_build/default/" ^ path

let frame s = Printf.sprintf "Content-Length: %d\r\nContent-Type: application/vscode-jsonrpc; charset=utf-8\r\n\r\n%s"
    (String.length s) s

let call ?id method_ params =
  let fields = ["jsonrpc",`String "2.0";"method",`String method_;"params",`Assoc params] in
  let fields = match id with Some n -> ("id",`Int n)::fields | None -> fields in
  frame (Yojson.Safe.to_string (`Assoc fields))

let run ?(status=0) messages =
  let exe = binary "tfl_lsp" in
  let ic,oc = Unix.open_process_args exe [|exe|] in
  List.iter (output_string oc) messages;
  close_out oc;
  let rec read acc =
    match input_line ic with
    | exception End_of_file -> List.rev acc
    | header ->
        let count = Scanf.sscanf header "Content-Length: %d\r%!" Fun.id in
        check_eq (input_line ic) "\r";
        let response = Yojson.Safe.from_string (really_input_string ic count) in
        check (member "jsonrpc" response = `String "2.0") "wrong protocol";
        read (response::acc) in
  let results = read [] in
  check (Unix.close_process (ic,oc)=Unix.WEXITED status) "unexpected server exit";
  results

let init = call ~id:1 "initialize" ["capabilities",`Assoc []]
let shutdown = call ~id:99 "shutdown" []
let quit = call "exit" []

let session messages =
  match run (init::call "initialized" []::messages @ [shutdown;quit]) with
  | hello::rest ->
      let caps = hello |> member "result" |> member "capabilities" in
      check (member "positionEncoding" caps = `String "utf-16"
             && member "change" (member "textDocumentSync" caps) = `Int 1) "negotiation";
      (match List.rev rest with
       | bye::xs when member "id" bye = `Int 99 && member "result" bye = `Null -> List.rev xs
       | _ -> failwith "no shutdown")
  | _ -> failwith "no initialize"

let uri = "file:///nonexistent/%F0%9F%A6%89.tfl"
let doc ?(path=uri) fields = "textDocument",`Assoc (("uri",`String path)::fields)
let opened ?(path=uri) text = call "textDocument/didOpen"
    [doc ~path ["languageId",`String "tfl";"version",`Int 1;"text",`String text]]
let change version changes = call "textDocument/didChange"
    [doc ["version",`Int version];"contentChanges",`List changes]
let changed version text = change version [`Assoc ["text",`String text]]
let close = call "textDocument/didClose" [doc []]
let format = call ~id:2 "textDocument/formatting" [doc [];"options",`Assoc []]
let diagnostics ?(path=uri) version message =
  check (member "method" message = `String "textDocument/publishDiagnostics") "wrong method";
  let p = member "params" message in
  check (member "uri" p = `String path && member "version" p = version) "wrong document";
  member "diagnostics" p |> to_list

let point line character = `Assoc ["line",`Int line;"character",`Int character]
let range a b = `Assoc ["start",a;"end",b]
let result = member "result"
let error_code msg = member "error" msg |> member "code" |> to_int

let at ?(path=uri) method_ line column = call ~id:4 ("textDocument/" ^ method_)
    [doc ~path [];"position",point line column]

let symbols = "  + \"😀\" + ( R₂₁ + A ) -- R\r\n@term R\n@relation R 2\n@term A\n\
               @object \"😀\"*\n±\"😀\"*+R\n +A+[+R+(R₂₁+A)]"

let check_file text =
  let file,oc = Filename.open_temp_file "editor" ".tfl" in
  output_string oc text; close_out oc;
  Fun.protect ~finally:(fun () -> Sys.remove file) (fun () ->
      let exe = binary "tfl_command" in
      let ic = Unix.open_process_args_in exe [|exe;"check";"--json";file|] in
      let reply = Yojson.Safe.from_string (input_line ic) in
      check (Unix.close_process_in ic = Unix.WEXITED 2) "expected source errors";
      member "errors" reply |> to_list)

let () =
  test "diagnostics agree with check and map Unicode scalars to UTF-16" (fun () ->
      let text = "--first\r\n  +\"A😀é\" + ?\r\n@term A*\r\n+A+(\r\n" in
      let expected = check_file text in
      let actual = match session [opened text] with
        | [a] -> diagnostics (`Int 1) a | _ -> failwith "extra publish" in
      List.iter2 (fun d e ->
          check (member "code" d = member "class" e && member "message" d = member "message" e
                 && member "severity" d = `Int 1) "compiler drift") actual expected;
      check (List.map (member "range") actual =
             [range (point 1 13) (point 1 14); range (point 2 6) (point 2 8);
              range (point 3 4) (point 3 4)]) "incorrect range");
  test "newer changes clear errors, stale versions are ignored, close releases source" (fun () ->
      let text = "-- 😀\r\n  - A + B --😀" in
      match session [opened "+A";format;changed 3 text;changed 2 "";format;
                     changed 4 "-- 😀\r\n−A+B --😀";format;close;format] with
      | [a;b;c;d;e;f;g;h] ->
          check (diagnostics (`Int 1) a <> [] && result b = `Null) "invalid source edit";
          check (diagnostics (`Int 3) c = [] && diagnostics (`Int 4) e = []) "stale errors";
          let edit = result d |> to_list |> List.hd in
          check (member "range" edit = range (point 0 0) (point 1 14)
                 && member "newText" edit = `String "-- 😀\r\n−A+B --😀") "format edit";
          check (result f = `List [] && diagnostics `Null g = [] && result h = `Null) "close"
      | _ -> failwith "wrong notification count");
  test "even malformed changes with a fresh version invalidate old text" (fun () ->
      List.iter (fun changes ->
          match session [opened "+A+B";change 2 changes;format;changed 3 "+X+Y"] with
          | [_;a;b;c] ->
              check (diagnostics (`Int 2) a <> [] && result b = `Null
                     && diagnostics (`Int 3) c = []) "stale response"
          | _ -> failwith "dropped malformed edit without retiring the buffer")
        [[`Assoc []];[`Assoc ["text",`Bool false]];[`Null];[]]);
  test "reject partial or oversized updates, retire old answers and recover" (fun () ->
      let huge = String.make (Tfl.Limits.program_bytes+1) 'a' in
      match session [opened "+A+B";change 2 [`Assoc ["range",`Assoc [];"text",`String ""]];
                     format;changed 3 huge;format;changed 4 "+A+B\n";format] with
      | [_;a;b;c;d;e;f] ->
          let code v m = diagnostics (`Int v) m |> List.hd |> member "code" in
          check (code 2 a = `String "sync" && code 3 c = `String "resource_limit"
                 && result b = `Null && result d = `Null) "old document still active";
          check (diagnostics (`Int 4) e = [] && result f = `List []) "recovery"
      | _ -> failwith "unexpected responses");
  test "JSON failures are isolated, unknown requests get errors, exit requires shutdown" (fun () ->
      let deep = String.make 65 '[' ^ String.make 65 ']' in
      (match run [format;init;frame "{";frame deep;call "unknown" [];call ~id:3 "unknown" [];
                  shutdown;format;quit] with
       | [a;_;b;c;d;_;e] ->
           check (List.map error_code [a;b;c;d;e] = [-32002;-32700;-32700;-32601;-32600])
             "wrong errors"
       | _ -> failwith "bad lifecycle");
      List.iter (fun bad -> check (run ~status:1 [bad] = []) "bad frame accepted")
        [quit; "Content-Length: 9000000\r\n\r\n"; "Content-Length: 9\r\n\r\n{}";
         "Content-Length: 2\r\ncontent-length: 2\r\n\r\n{}";String.make 8193 'x']);
  test "hover presents the compiler reading as plain text across Unicode and CRLF" (fun () ->
      let hover = at "hover" in
      match session [opened symbols;hover 0 14;hover 2 10;hover 0 6;hover 0 26;hover 9 0;
                     changed 2 "+A";hover 0 1] with
      | [a;b;c;d;e;f;_;g] ->
          check (diagnostics (`Int 1) a = []) "bad symbols";
          let contents x = member "contents" (result x) in
          check (member "kind" (contents b) = `String "plaintext"
                 && member "value" (contents b) = `String "+\"😀\"+(R₂₁+A)\nsome 😀 r₂₁ some a"
                 && member "range" (result b) = range (point 0 2) (point 0 22)) "hover";
          check (member "value" (contents c) = `String "@relation R 2\nRelation with 2 participants")
            "declaration";
          List.iter (fun x -> check (result x = `Null) "spurious reading") [d;e;f;g]
      | _ -> failwith "wrong hover responses");
  test "definition uses the written role, arity, namespace and exact name token" (fun () ->
      let target l a b = `Assoc ["uri",`String uri; "range",range (point l a) (point l b)] in
      let term = target 1 6 7 and relation = target 2 10 11 and obj = target 4 8 13 in
      let cases = [0,14,relation;0,19,target 3 6 7;0,5,`Null;0,26,`Null;
                   5,2,obj;5,3,`Null;5,5,obj;5,7,term;6,6,term;6,10,relation;
                   2,10,relation;2,12,`Null;0,9,`Null] in
      let calls = List.map (fun (l,c,_) -> at "definition" l c) cases in
      let replies = session (opened symbols::calls) |> List.tl in
      List.iter2 (fun (l,c,expected) response ->
          check (result response = expected) (Printf.sprintf "definition at %d,%d" l c))
        cases replies);
  test "open documents are isolated and definition targets follow edits" (fun () ->
      let path = "untitled:other.tfl" in
      match session [opened "@term B\n+A+B";opened ~path "+A+B";
                     at ~path "definition" 0 3;at "definition" 1 3;
                     changed 2 "+A+B\n@term B";at "definition" 0 3;
                     changed 3 "@term B*";at "definition" 0 6] with
      | [_;_;a;b;_;c;_;d] ->
          check (result a = `Null && result d = `Null) "stale binding";
          check (member "range" (result b) = range (point 0 6) (point 0 7)
                 && member "range" (result c) = range (point 1 6) (point 1 7)) "lost movement"
      | _ -> failwith "wrong document responses");
  test "completion distinguishes directive, head and term positions on unfinished lines" (fun () ->
      let prefix = "@term Reader\n@relation Reads 2\n@object \"A--😀\"*\n" in
      let complete = at "completion" 3 in
      let labels r = List.map (member "label") (result r |> to_list) in
      match session [opened (prefix ^ "@re");complete 3;
                     changed 2 (prefix ^ "+A+(Re");complete 6;
                     changed 3 (prefix ^ "±\"A--😀\"*+ReX");complete 12;
                     changed 4 (prefix ^ "+\"A--");complete 5;
                     changed 5 (prefix ^ "+A+B -- Re");complete 10] with
      | [_;keyword;_;head;_;term;_;quoted;_;comment] ->
          check (labels keyword = [`String "@relation"] && labels head = [`String "Reads"]
                 && labels term = [`String "Reader"] && labels quoted = [`String "\"A--😀\"*"]
                 && labels comment = []) "completion candidates";
          let edit = result term |> to_list |> List.hd |> member "textEdit" in
          check (member "newText" edit = `String "Reader"
                 && member "range" edit = range (point 3 10) (point 3 13)) "partial edit"
      | _ -> failwith "lost completion response");
  test "completion is local, sorted, deduplicated and never presents conflicting declarations" (fun () ->
      let path = "file:///elsewhere.tfl" in
      match session [opened ~path "@term Elsewhere";opened "±Ada*+Reader\n+Reader+Book\n+";
                     at "completion" 2 1;changed 2 "@term A\n@term A\n+";at "completion" 2 1] with
      | [_;_;a;_;b] ->
          check (List.map (member "label") (result a |> to_list)
                 = [`String "Ada*";`String "Book";`String "Reader"]
                 && result b = `List []) "wrong name scope"
      | _ -> failwith "wrong completion responses");
  test "completion respects fixed references and the separate statement-symbol role" (fun () ->
      let source = "@object Ada*\n@object Al'\n@term Alpha\n" in
      let labels r = List.map (member "label") (result r |> to_list) in
      let complete = at "completion" 3 in
      match session [opened (source ^ "±A+Alpha");complete 2;
                     changed 2 (source ^ "+-A");complete 3;
                     changed 3 (source ^ "+[A]+Alpha");complete 3;
                     changed 4 (source ^ "+[+A+Alpha]+B");complete 4] with
      | [_;a;_;b;_;c;_;d] ->
          let fixed = [`String "Ada*";`String "Al'"] in
          check (labels a = fixed && labels b = fixed && labels c = []
                 && labels d = fixed @ [`String "Alpha"]) "wrong completion role"
      | _ -> failwith "missing responses");
  test "unfinished quoted names work with LF and CRLF" (fun () ->
      List.iter (fun eol ->
          let source = "@object \"A--😀\"*" ^ eol ^ "+\"A--" ^ eol ^ eol in
          match session [opened source;at "completion" 1 5;at "completion" 2 0] with
          | [_;reply;blank] ->
              check (List.length (result blank |> to_list) = 3) "empty line";
              let edit = match result reply |> to_list with
                | [item] -> member "textEdit" item | _ -> failwith "no quoted completion" in
              check (member "range" edit = range (point 1 1) (point 1 5)
                     && member "newText" edit = `String "\"A--😀\"*") "quoted name"
          | _ -> failwith "missing responses") ["\n";"\r\n"]);
  test "completion uses the compiler's raw UTF-8 byte limit" (fun () ->
      let padding = String.concat "" (List.init 21843 (fun _ -> "　")) in
      let source = "@term Reader\n" ^ padding ^ "  +R+B" in
      let complete = at "completion" 1 21847 in
      match session [opened (source ^ "\r\n");complete;
                     changed 2 (source ^ " \r\n");complete] with
      | [a;b;c;d] ->
          check (diagnostics (`Int 1) a = [] && diagnostics (`Int 2) c <> []) "bad fixture";
          check (result b <> `List [] && result d = `List []) "byte budget"
      | _ -> failwith "missing responses");
  test "validate all full replacements in order and publish only the final snapshot" (fun () ->
      let edit text = `Assoc ["text",`String text] in
      match session [opened "+A+B";change 2 [edit "+A";edit "+A+Z"];at "hover" 0 3;
                     change 3 [`Assoc [];edit "+A+Z"];format;changed 4 "+A+Z"] with
      | [_;a;b;c;d;e] ->
          check (diagnostics (`Int 2) a = [] && diagnostics (`Int 3) c <> []
                 && result d = `Null && diagnostics (`Int 4) e = []) "invalid batch";
          let value = result b |> member "contents" |> member "value" |> to_string in
          check (String.starts_with ~prefix:"+A+Z" value) "wrong snapshot"
      | _ -> failwith "intermediate diagnostic");
  test "reject nonstandard JSON before dispatch while allowing client decimal values" (fun () ->
      let bad = [ {|{jsonrpc:"2.0",id:7,method:"unknown"}|};
                  "{\"jsonrpc\":\"2.0\",\"id\":8,\"method\":\"raw\nnewline\"}";
                  {|{"jsonrpc":"2.0","id":9,"method":"other","params":{"n":NaN}}|} ] in
      let decimal = frame {|{"jsonrpc":"2.0","id":7,"method":"other","params":{"n":1.5e+2}}|} in
      let replies = session (List.map frame bad @ [decimal]) in
      check (List.map error_code replies = [-32700;-32700;-32700;-32601]) "extended JSON");
  test "reject oversized request IDs without echoing them or ending the session" (fun () ->
      let oversized = frame ("{\"jsonrpc\":\"2.0\",\"method\":\"unknown\",\"id\":\"" ^
                             String.make 4097 'x' ^ "\"}") in
      match session [oversized;opened "+A+B"] with
      | [a;b] -> check (member "id" a = `Null && error_code a = -32600
                       && diagnostics (`Int 1) b = []) "unsafe request ID"
      | _ -> failwith "no follow-up");
  test "line ending variants expose the same empty final editor line" (fun () ->
      List.iter (fun ending ->
          match session [opened ending;at "completion" 1 0] with
          | [_;reply] -> check (List.length (result reply |> to_list) = 3) "no keywords"
          | _ -> failwith "missing responses") ["\r";"\n";"\r\n"]);
  test "reject invalid headers even when a correct length follows" (fun () ->
      List.iter (fun header ->
          check (run ~status:1 [header ^ "\r\n" ^ init] = []) "malformed header accepted")
        [":";"Bad Header: value";"X-\xff: Y";"X: \x00";"Content-Length : 0"]);
  test "an invalid decoded ID cannot alias a literal escaped string ID" (fun () ->
      let request id = frame ({|{"jsonrpc":"2.0","method":"unknown","id":|} ^ id ^ "}") in
      match session [request {|"\udfff"|};request {|"\\xED\\xBF\\xBF"|}] with
      | [bad;valid] ->
          check (member "id" bad = `Null && error_code bad = -32600
                 && member "id" valid = `String {|\xED\xBF\xBF|} && error_code valid = -32601)
            "request alias"
      | _ -> failwith "missing responses");
  finish "editor protocol"
