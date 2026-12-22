open Harness
open Tfl
open Modal
let ok = function Ok x -> x | Error e -> failwith e.Safe.message
let expect_error = function
  | Error {Safe.kind=(Lexical | Syntactic | Outside_fragment);_} -> ()
  | Error e -> failwith e.message
  | Ok _ -> failwith "unexpected modal input"
let limit = function
  | Error {Safe.kind=Resource_limit;_} -> ()
  | _ -> failwith "expected a resource limit"
let get s=ok (parse s)

let () =
  test "all five placements for A E I O, canonical printing and duality" (fun () ->
      let forms=ref [] in
      List.iter (fun (q,every) ->
          List.iter (fun (sign,positive,inner) ->
              let body=q^"S"^sign^"P" and part m=q^"S+"^m^inner^"P" in
              let cases=[body,Plain; "[]("^body^")",De_dicto Necessary;
                         "<>("^body^")",De_dicto Possible;
                         part "[]",De_re Necessary;part "<>",De_re Possible] in
              List.iter (fun (text,scope) ->
                  let x=get text in
                  check (x.claim={every;subject="S";scope;positive;predicate="P"}) text;
                  check ((get x.canonical).claim=x.claim) "canonical reading";
                  check (deny (deny x.claim)=x.claim) "denial twice";
                  check ((get (print (deny x.claim))).claim=deny x.claim) "print denial";
                  forms:=x:: !forms) cases)
            ["+",true,"";"-",false,"-"]) ["-",true;"+",false];
      let distinct f=List.length (List.sort_uniq compare (List.map f !forms))=20 in
      check (distinct (fun x->x.canonical) && distinct (fun x->x.reading)) "collapsed scope";
      check_eq (print (deny (get "□(−S+P)").claim)) "◇(+S−P)";
      check_eq (print (deny (get "−S+□P").claim)) "+S+◇−P");
  test "negative copula takes scope over the signed modal predicate" (fun () ->
      List.iter (fun (s,canonical,reading) ->
          let x=get s in check_eq x.canonical canonical;check_eq x.reading reading)
        ["−S−□P","−S+◇−P","every S is possibly outside P";
         "-S-[]-P","−S+◇P","every S is possibly P";
         "+S-<>+P","+S+□−P","some S is necessarily outside P";
         "+S−◊−P","+S+□P","some S is necessarily P";
         " ◊ ( -S -P ) ","◇(−S−P)","possibly, every S is outside P";
         "[](+S+P)","□(+S+P)","necessarily, some S is P"]);
  test "operator and statement offsets are original Unicode positions" (fun () ->
      let bounds (r:Source.span)=r.start_pos.codepoint_offset,r.end_pos.codepoint_offset in
      let x=get "  +\"α□\" - [] - \"◇\"  " in
      check_eq x.canonical "+\"α□\"+◇\"◇\"";
      check (Option.map bounds x.operator=Some (10,12)) "ASCII operator after quotes";
      check (bounds x.span=(2,18)) "dyad span";
      let y=get " \n ◊(+S+P) " in
      check (Option.map bounds y.operator=Some (3,4) && bounds y.span=(3,10)) "outside";
      check ((get "+\"[]\"+\"<>\"").operator=None) "quoted operators");
  test "core and one-world readers retain their own syntax" (fun () ->
      List.iter (fun s->
          check (Result.is_error (Safe.parse s) && Result.is_error (Statement.parse s)) s)
        ["[](-S+P)";"□(−S+P)";"-S+<>P";"+S+◇P"];
      List.iter (fun s->ignore (ok (Safe.parse s));check ((get s).claim.scope=Plain) s)
        ["+S+\"□\"";"-S+P";"+\"[]\"+\"<>\""]);
  test "unsupported positions and malformed input are refused before inference" (fun () ->
      List.iter (fun s -> expect_error (parse s))
        ["";"S+P";"□−S+P";"−□S+P";"◊(+S+□P)";"[]([](-S+P))";"<>((+S+P))";
         "[ ](-S+P)";"+S+< >P";"+S+◇";"-S+□□P";"−S+P□";"−S+◇(−P)";
         "−S+□P^0";"□(-S^1+P)";"±a*+□P";"+a*+P";"+A'+P";"+A+□P′";
         "-S+(R+P)";"+S+□(+A+B)";"+[+A+B]+P";"+2A+□B";"+A+□\"\255\""];
      let bad=compile ~premises:["+A+B";"−A−B"] ~goal:"+A+□P*" () in
      match bad with
      | Error {where=Some "query";kind=Outside_fragment;span=Some _;_} -> ()
      | _ -> failwith "unvalidated query");
  test "occurrences, source and work limits and retry" (fun () ->
      let p="[](-A+B)" in
      let a=ok (compile ~premises:[p;p] ~goal:p ()) in
      check (a.profile=profile && List.map (fun s->s.id) (a.goal::a.premises)=[0;1;2]) "ids";
      limit (parse ~max_work:0 p);
      limit (compile ~max_work:500 ~premises:[p;p] ~goal:p ());
      limit (parse (String.make Safe.max_source_bytes ' '^p));
      let big n="+"^String.make n 'A'^"+B" in
      (* Replacing both plus signs by Unicode minus adds four bytes. *)
      ignore (get (big (Safe.max_source_bytes-7)));
      limit (parse (big (Safe.max_source_bytes-6)));
      limit (compile ~premises:(List.init 1025 (fun _->p)) ~goal:p ());
      check (a=ok (compile ~premises:[p;p] ~goal:p ())) "recovery");
  finish "modal syntax"
