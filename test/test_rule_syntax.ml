open Harness
open Tfl.Rule_syntax

let ok = function Ok v -> v | Error e -> failwith e.Tfl.Safe.message
let base = "@relation Edge 2\n@relation Path 2\n@term Mark\n@term Red\n±a*+(Edge±b*)"
let compile s = Tfl.Runtime.compile s |> Result.get_ok
let k = compile base
let path = {body=["±?x+(Edge±?m)";"±?m+(Edge±?y)"];head="±?x+(Path±?y)"}
let mark = {body=["±?x+Red"];head="±?x+Mark"}
let invalid where kind = function
  | Error (e:Tfl.Safe.failure) ->
      check (e.kind=kind && e.where=Some where && e.span<>None) e.message; e
  | Ok _ -> failwith ("admitted " ^ where)
let accept = Tfl.Rule_syntax.compile

let () =
  test "a shared middle counts once and reversed roles keep source order" (fun () ->
      let p = ok (accept k [{path with head="±?y+(Path₂₁±?x)"}]) in
      let r = List.hd p.rules in
      check (p.instances=8 && r.variables=["?x";"?m";"?y"]) "product";
      let _,at = ok (Tfl.Binding_space.product ~where:"test" p.context.catalog r.variables) in
      let h = ground r.output (at 1) in
      check (h.names=["a",true;"b",true] && h.symbol=Edge "Path") "role order");
  test "negative bindings, prior filters and ground constants" (fun () ->
      let p = ok (accept k [{body=["±?x−Red";"±?x−b*"];head="±?x−Mark"};
                            {body=["±a*+Red"];head="±b*−Mark"}]) in
      check (p.instances=3 && not (List.hd p.rules).output.sign) "signed head");
  test "unbound outputs, unbound filters and identity heads" (fun () ->
      let fail = invalid "rule 1 head" Outside_fragment in
      let e = fail (accept k [{mark with head="±?new+Mark"}]) in
      check (e.pos=Some 1 && e.end_pos=Some 5) "variable range";
      ignore (fail (accept k [{mark with head="±?x+a*"}]));
      ignore (invalid "rule 1 condition 1" Outside_fragment
                (accept k [{mark with body=["±?x−?y";"±?x+Red"]}])));
  test "no constructor, negation by absence, hidden slot or new name" (fun () ->
      let body text = accept k [{mark with body=[text]}] in
      List.iter (fun (text,kind) -> ignore (invalid "rule 1 condition 1" kind (body text)))
        ["±(f±a*)+Red",Outside_fragment; "not ±?x+Red",Syntactic;
         "±?_+Red",Syntactic; "±c*+Red",Name_resolution;
         "±?x+(Edge+Red)",Syntactic; "±?x+(Red±a*)",Name_resolution];
      ignore (invalid "line 6" Outside_fragment (accept (compile (base^"\n−Red+(Edge+Red)")) [mark])));
  test "cycle points to a participant and indirect feedback stays out" (fun () ->
      let back = {body=["±?x+Mark"];head="±?x+Red"} in
      let e = invalid "rule 1 head" Outside_fragment (accept k [mark;back]) in
      check (e.pos=Some 4) "cycle head";
      ignore (invalid "rule 1 head" Outside_fragment
                (accept k [mark;{mark with head="±?x−Mark"}]));
      ignore (invalid "rule 1 head" Outside_fragment
                (accept (compile (base^"\n−Mark+Red")) [mark])));
  test "byte, field, product and work guards" (fun () ->
      let limit = function Error {Tfl.Safe.kind=Resource_limit;_} -> ()
        | _ -> failwith "expected resource refusal" in
      limit (accept k [{mark with head=String.make 65537 'A'}]);
      limit (accept k (List.init 513 (fun _ -> mark)));
      let body = List.init 80 (fun i -> Printf.sprintf "±?x%d+Red" i) in
      limit (accept k [{body;head="±a*+Mark"}]);
      let wide = "±?x+Red" ^ String.make 62000 ' ' in
      limit (accept k [{mark with body=List.init 17 (fun _ -> wide)}]);
      let large = {body=List.init (Sys.int_size-2) (fun i -> Printf.sprintf "±?x%d+Red" i);
                   head="±a*+Mark"} in
      ignore (ok (accept k [large]));
      limit (accept k [large;large]);
      limit (accept ~max_work:1 k [path]);
      ignore (ok (accept k [path])));
  finish "rule syntax"
