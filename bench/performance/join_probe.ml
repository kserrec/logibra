(* The driver embeds the parent saturation loop as legacy. Evaluate
   closure itself, including its state at a stop before any query. *)
let () =
  let attempts = ref 0 and refused = ref 0 and changed = ref 0 in
  let check ok what = if not ok then failwith what in
  let objects n = List.init n (fun i -> Printf.sprintf "@object u%d*" i) in
  let exercise ?(wide=false) ?failure name lines rules =
    let program = Result.get_ok (Runtime.compile (String.concat "\n" lines)) in
    let initial = index (Derive.create_work_budget ()) program in
    let cuts = ref [] in
    let execute reference limit =
      let db = {initial with count=initial.count} in
      let left = ref None in
      let result = run ~max_work:limit (fun b ->
          let mark () =
            if not wide && limit=Derive.default_max_work then
              cuts := (limit-b.remaining)::!cuts in
          Fun.protect ~finally:(fun () -> left := Some b.remaining) (fun () ->
              if reference then (
                let plan = prepare b db.ctx rules in
                legacy b db plan (fun _ fire ->
                    mark ();
                    let out = fire (fun _ _ -> mark ()) in
                    mark (); out))
              else close b db rules)) in
      result,Option.get !left,db.count,db.reversed,db.by_key in
    let compare limit =
      let r,left,count,steps,ids = execute true limit in
      let actual,rest,number,proof,keys = execute false limit in
      let expect ok field =
        check ok (Printf.sprintf "%s %s at %d" name field limit) in
      expect (r=actual) "failure";
      expect (count=number && steps=proof && ids=keys) "proof";
      expect (left=rest) "work";
      incr attempts;
      if Result.is_error r then (
        incr refused;
        if count>initial.count then incr changed);
      r,left in
    let cap = Derive.default_max_work in
    let result,left = compare cap in
    (match result,failure with
     | Ok (),None -> ()
     | Error {kind=Resource_limit;message;_},Some expected when message=expected -> ()
     | _ -> failwith ("unexpected reference result "^name));
    let stops = [1;127;128;191;192;2047;2048;2049;4096;10000;18000;20000;32768;65536] in
    let around n = [n-1;n;n+1] in
    List.iter (fun n -> if n>0 && n<cap then ignore (compare n))
      (List.sort_uniq Int.compare (stops @ around (cap-left) @ List.concat_map around !cuts));
    check (compare cap=(result,left)) ("recovery "^name)
  in
  let base = objects 4 @ ["@relation R 2";"@relation S 2";"@term Flag"] in
  let edge = "±?x+(R±?y)" and head = "±?x+(S±?y)" in
  let unary = {body=[edge];head} in
  let join = {body=["±?x+(S±?y)";"±?y+(R±?z)"];head="±?x+(S±?z)"} in
  exercise "sign" (base @ ["±u0*−(R±u1*)";"±u0*+(R±u1*)"])
    [{body=["±?x−(R±?y)"];head}];
  exercise "order" (base @ ["±u0*+(R±u3*)";"±u0*+(R±u1*)"]) [unary];
  exercise "alias" (base @ ["±u0*+(R±u1*)";"±u1*+longer*";"±u1*−longer*";
                             "±longer*+(R±u3*)";"±u0*+(R±u1*)"]) [unary;join];
  exercise "absent" base [unary;join];
  let mixed = base @ ["±u1*+(R±u0*)";"±u0*+(R±u2*)";"±u2*−(R±u1*)"] in
  exercise "reversal" mixed
    [{body=["±?x+(R₂₁±?y)";"±?z−(R±?y)"];head="±?z−(S₂₁±?x)"};
     {body=[edge;"±?z−(R₂₁±?x)"];head="±?y+Flag"};
     {body=[edge;"±?y+(R₂₁±?z)"];head="±u3*+(S±?z)"}];
  exercise "duplicate" mixed [unary;unary;join];
  exercise "mixed" mixed [unary;{body=["±?x+(S±?x)";edge];head="±?x+Flag"};join];
  exercise ~wide:true "rule-cap" mixed (List.init 17 (fun _ -> unary));
  List.iter (fun n ->
      exercise ~wide:true ("width"^string_of_int n)
        (objects n @ ["@relation S 2";Printf.sprintf "±u0*+(R±u%d*)" (n-1)]) [unary])
    [3;4;32;60;61];
  let large = "@object "^String.make 32761 'a'^"*" in
  let field = "±?x−(RRRR₂₁±?y)" in
  exercise ~wide:true ~failure:"Source exceeds the 65536-byte limit" "long"
    (large::"@relation RRRR 2"::objects 3) [{body=[field];head=field}];
  let many n = {body=List.init n (fun i -> Printf.sprintf "±?v%d+Flag" i);head="±?v0+Flag"} in
  exercise ~wide:true ~failure:(Derive.work_limit_message Derive.default_max_work) "huge"
    ("@term Flag"::objects 64) [many 8];
  exercise ~wide:true ~failure:"Too many possible bindings" "overflow"
    ("@term Flag"::objects 256) [many 8];
  print_endline (Yojson.Basic.to_string (`Assoc [
      "attempts",`Int !attempts; "refusals",`Int !refused; "partial_db",`Int !changed]))
