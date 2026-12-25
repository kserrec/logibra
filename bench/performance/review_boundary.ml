(* The driver prepends the reference saturation loop with a callback
   at each pass and each commit. Run one initial database per process. *)
let () =
  let count = int_of_string Sys.argv.(1) in
  let require ok message = if not ok then failwith message in
  let lines = ["@relation S 2"; "±u1*+(Next±u2*)"; "±u2*+(Next±u3*)"]
              @ List.init (count-6) (fun _ -> "±u0*+(R±u1*)") in
  let program = Result.get_ok (Runtime.compile (String.concat "\n" lines)) in
  let initial = index (Derive.create_work_budget ()) program in
  require (initial.count=count) "wrong initial proof count";
  let seed = {body=["±?x+(R±?y)"];head="±?x+(S±?y)"} in
  let step = {body=["±?x+(S±?y)";"±?y+(Next±?z)"];head="±?x+(S±?z)"} in
  let rules = [seed;step;step] and cap = Derive.default_max_work in
  let cuts = ref [] and refusals = ref 0 and partial = ref 0 in
  let execute reference limit =
    let db = {initial with count} and left = ref None in
    let result = run ~max_work:limit (fun budget ->
        let mark () =
          if limit=cap then cuts := (limit-budget.remaining)::!cuts in
        Fun.protect ~finally:(fun () -> left := Some budget.remaining) (fun () ->
            if reference then (
              let plan = prepare budget db.ctx rules in
              legacy mark budget db plan (fun _ fire ->
                  mark (); let batch = fire (fun _ _ -> ()) in mark (); batch))
            else close budget db rules)) in
    result,Option.get !left,db.count,db.reversed,db.by_key in
  let compare limit =
    let result,left,size,proof,keys = execute true limit in
    let actual,rest,n,steps,ids = execute false limit in
    let expect ok field =
      require ok (Printf.sprintf "%s at %d/%d" field count limit) in
    expect (result=actual) "failure";
    expect (size=n && proof=steps && keys=ids) "proof";
    expect (rest=left) "debit";
    if Result.is_error result then (
      incr refusals; if size>count && size<count+5 then incr partial);
    result,left,proof in
  let result,left,proof = compare cap in
  (* PROFILE *)
  require (result=Ok () && List.length proof=count+5) "missing reasons";
  List.iteri (fun i (s:Support.step) ->
      if i<2 then match s.reason with
        | Applied {round=3;parents=[_,id;_];_} ->
            require (id=count+3) "old parent"
        | _ -> failwith "terminal reason") proof;
  let cost = cap-left in
  let points = [1;2047;2048;2049;128*count-1;128*count;128*count+1] @
               List.concat_map (fun n -> [n-1;n;n+1]) (cost::!cuts)
               |> List.sort_uniq Int.compare in
  List.iter (fun n -> ignore (compare n)) points;
  require (compare cap=(result,left,proof) && !partial>0) "recovery or partial";
  Printf.printf "{\"initial\":%d,\"work\":%d,\"calls\":%d,\"refused\":%d,\"partial\":%d}\n"
    count cost (List.length points+2) !refusals !partial
