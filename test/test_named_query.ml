open Harness
open Tfl
open Runtime

let program source = compile source |> Result.get_ok
let k = program "@term Reader\n@term Staff\n@term \"?x\"\n@object n′\n@relation Reads 2"
let read source = Signed.parse_find k source |> Result.get_ok
let range (s : Source.span) = s.start_pos.codepoint_offset, s.end_pos.codepoint_offset

let reject ?(program = k) kind source start stop =
  match Signed.parse_find program source with
  | Error e ->
      check (e.kind = kind && e.where = Some "query" &&
             Option.map range e.span = Some (start, stop))
        (Printf.sprintf "wrong class or range in %S (%s)" source e.message)
  | Ok _ -> failwith ("unexpected named query " ^ source)

let () =
  test "one typed subject token, independent of names in the predicate" (fun () ->
      let source = "  \t+- ?Reader_2 −(+Reader−Staff)  " in
      let t = read source in
      check (t.source = source && range t.span = (3,32)
             && t.variable = "?Reader_2" && range t.variable_span = (6,15))
        "wrong template or variable";
      check_eq (Notation.print_signed_term t.predicate) "−(+Reader−Staff)";
      List.iter (fun (s, predicate) ->
          let t = read s in
          check_eq t.variable "?x";
          check_eq (Notation.print_signed_term t.predicate) predicate)
        [ "±?x+Reader", "+Reader"; "+−?x-Staff", "−Staff";
          "± ?x +\"?x\"", "+\"?x\""; "±?x+((+n′))", "+n'";
          "±?x+(−(+Reader−Staff))", "+(−(+Reader−Staff))"; "±?x+Reader^0", "+Reader" ]);
  test "variable grammar never changes the meaning of a ground name" (fun () ->
      List.iter (fun s ->
          check (Result.is_error (Safe.parse s) && Result.is_error (compile s) &&
                 Result.is_error (Signed.ask k s) && Result.is_error (query k s))
            "a variable escaped into the ground language")
        [ "±?x+Reader"; "+-?Who_1-Staff"; "±n′+?x" ];
      let s = "±n′+\"?x\"" in
      check (Result.is_ok (Safe.parse s) && Result.is_ok (Signed.ask k s))
        "rejected a quoted question mark");
  test "misplaced, repeated and anonymous variables identify the actual token" (fun () ->
      List.iter (fun (s,a,b) -> reject Safe.Syntactic s a b)
        [ "+?x+Reader",0,1; "±Ada*+Reader",1,5; "±?x*+Reader",3,4; "±?x′+Reader",3,4;
          "±?x₂+Reader",3,4; "±?_+Reader",1,3; "±?2x+Reader",1,4; "±? x+Reader",1,2;
          "±?x+?y",4,6; "±?x+(+A−?x)",8,10; "±?x+(?r+Book)",5,7;
          "±?x+Reader ?late",11,16; "±?x+Reader--ignored",10,11;
          "±(?x)+Reader",1,2; "±?x",3,3; "±?x+",4,4; "±",1,1; "",0,0 ]);
  test "unknown names use full token spans, even in an empty catalog" (fun () ->
      let no_objects = program "@term Reader\n@relation Staff 2" in
      check (Result.is_ok (Signed.parse_find no_objects "±?x+Reader")) "empty catalog";
      reject ~program:no_objects Safe.Name_resolution "±?x+Staff" 4 9;
      reject ~program:no_objects Safe.Name_resolution "±?x+Reader*" 4 11;
      reject Safe.Name_resolution "±?x+(+Reader−\"Night Staff\")" 13 26;
      reject Safe.Name_resolution "±?x+(+Reader−Reader*+Another)" 13 20;
      let s = "  ±?x +(+Reader-\n \"🦉 Space\"*)" in
      reject Safe.Name_resolution s 18 28;
      match Signed.parse_find k s with
      | Error { span = Some at; source_line = Some line; _ } ->
          check (at.start_pos.line = 2 && at.start_pos.column = 2 && at.end_pos.column = 12
                 && line = " \"🦉 Space\"*)") "wrong multiline excerpt"
      | _ -> failwith "missing name span");
  test "admission covers the original predicate and the entire program" (fun () ->
      List.iter (fun s -> reject Safe.Outside_fragment s 3 (Source.codepoint_length s))
        [ "±?x+(Reads+Book)"; "±?x+[p]"; "±?x+Reader¹"; "±?x±Reader";
          "±?x+(+Reader−(−(Reads+Book)))"; "±?x+(+Reader−Staff¹)" ];
      let bad = program "@term Reader\n +A+(R+B)" in
      match Signed.parse_find bad "±?x+Reader" with
      | Error { kind = Outside_fragment; where = Some "line 2"; span = Some at; _ } ->
          check (at.start_pos.column = 2) "wrong premise start"
      | _ -> failwith "unsupported premise hidden by an empty catalog");
  test "the byte, decoding and recursion guards precede predicate parsing" (fun () ->
      let nested n = "±?x+" ^ String.make n '(' ^ "Reader" ^ String.make n ')' in
      ignore (read (nested 64));
      reject Safe.Syntactic (nested 65) 68 69;
      reject Safe.Lexical "±?x+\"a\027\"" 6 7;
      reject Safe.Lexical "±?x+\"a\255\"" 6 6;
      reject Safe.Lexical "±?x+\"broken" 4 11;
      let q = "±?x+Reader" in
      let limit = q ^ String.make (Safe.max_source_bytes - String.length q) ' ' in
      ignore (read limit);
      match Signed.parse_find k (limit ^ " ") with
      | Error {kind = Resource_limit; _} -> ignore (read q)
      | _ -> failwith "oversized input");
  finish "named query parser"
