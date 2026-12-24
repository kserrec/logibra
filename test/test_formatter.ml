open Harness
open Tfl

let compile text =
  match Source_file.compile ~path:"format.tfl" text with
  | Ok loaded -> loaded
  | Error es -> failwith (String.concat ", " (List.map (fun e -> e.Source_file.message) es))

let formatted loaded =
  match Tfl_format.format loaded with
  | Ok s -> s
  | Error (_,e) -> failwith e

let verify input expected =
  let output = formatted (compile input) in
  check_eq output expected;
  check_eq (formatted (compile output)) output

let () =
  test "keep declarations distinct from premises, comments verbatim and on their lines" (fun () ->
      verify "  -- 🦉\r\n @object  \"A--😀\"* \t-- Hi \r\n @term  \"A\" \n\n\
              @relation\tR  2\r\n +- \"A--😀\"* + ( R₂₁ + A )−-roles\n +A\" +B-- primes"
        "  -- 🦉\r\n@object \"A--😀\"* -- Hi \r\n@term A\n\n\
         @relation R 2\r\n±\"A--😀\"*+(R₂₁+A) −-roles\n+A''+B -- primes");
  test "keep scope, roles and repeated occurrences" (fun () ->
      verify "  + A + [ + B + ( R + C - D ) ]\n - A +( + B - C )\n - A +( + B - C )\n"
        "+A+[+B+(R+C−D)]\n−A+(+B−C)\n−A+(+B−C)\n";
      List.iter (fun s -> verify s s) [""; "\r\n"; "   --keep\t"; "\t \n\n"]);
  test "admitted generated trees survive two passes" (fun () ->
      let rand = Random.State.make [|35|] in
      QCheck2.Gen.generate ~rand ~n:500 (QCheck2.Gen.map Gen.sanitize_prop Gen.prop_gen) |> List.iter (fun p ->
          let text = Notation.print_proposition p in
          let output = formatted (compile ("  "^text^"\t-- ok")) in
          check_eq output (text^" -- ok");
          let again = compile output in
          check_eq (formatted again) output;
          match Runtime.premises (Source_file.runtime again) with
          | [_,q] -> check (Ast.prop_eq p q) "tree changed"
          | _ -> failwith "occurrence lost"));
  test "expansion beyond a line limit returns no source" (fun () ->
      let input = "-A+B--" ^ String.make (Limits.source_bytes - 6) 'c' in
      match Tfl_format.format (compile input) with
      | Error (Resource_limit,_) -> ()
      | _ -> failwith "expected resource refusal");
  test "refuse changed meaning and moved comments even when both versions compile" (fun () ->
      let baseline = "@relation R 2\n+A+(R₂₁+B) -- roles\n+A+[+B+C]" in
      let loaded = compile baseline in
      let refuse text =
        ignore (compile text);
        match Tfl_format.check_output loaded text with
        | Error (Internal,_) -> ()
        | _ -> failwith ("accepted " ^ text) in
      List.iter refuse [
        "@relation Q 2\n+A+(R₂₁+B) -- roles\n+A+[+B+C]";
        "@relation R 2\n+A+(R+B) -- roles\n+A+[+B+C]";
        "@relation R 2\n+A+(R₂₁+B) -- roles\n+[+A+B]+C";
        "@relation R 2 -- roles\n+A+(R₂₁+B)\n+A+[+B+C]";
        "@relation R 2\n+A+(R₂₁+B) -- Roles\n+A+[+B+C]"];
      check (Tfl_format.check_output loaded ("  "^baseline) = Ok ("  "^baseline))
        "rejected equivalent source");
  test "each accepted comment marker and quoted name survives both passes" (fun () ->
      List.iter (fun marker ->
          List.iter (fun (raw,printed) ->
              let suffix = marker ^ " trailing 😀 \t" in
              verify ("\t" ^ raw ^ "\t" ^ suffix ^ "\r\n")
                (printed ^ " " ^ suffix ^ "\r\n"))
            ["+ A\" + B","+A''+B";" +- \"a--b\"* + B","±\"a--b\"*+B";
             "@term   \"a−-b\"","@term \"a−-b\""; "+A^2 - B","+A²−B"])
        ["--";"−-";"-−";"−−"]);
  finish "formatter"
