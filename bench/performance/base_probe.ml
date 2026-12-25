(* Private Term Logibra obligation and capacity checks. Appended to
   probe.ml definitions and the first-call timer of capacity_probe.ml. *)
module S = Runtime.Signed
let cap = Derive.default_max_work
let parse text = Result.get_ok (Safe.parse text)

(* The saved result must not leak into either assumption. In particular,
   a failed attempt must not mutate the next result or its balance. *)
let low () =
  let test facts =
    let fresh () = Result.get_ok (Signed_terms.compile (Derive.create_work_budget ()) facts) in
    let warm = fresh () in
    let attempt limit f =
      let b = Derive.create_work_budget ~limit () in
      let result = try Some (f b) with Derive.Work_limit_exceeded n ->
          require (n=limit && b.remaining=0) "exhaustion balance"; None in
      result, limit-b.remaining in
    let check b = Signed_terms.consistency b warm in
    let first,price = attempt cap (fun b -> Signed_terms.consistency b (fresh ())) in
    require (first<>None && attempt (price-1) check=(None,price-1)) "base interruption";
    let plus = parse "±Ada*+Reader" and minus = parse "±Ada*−Reader" in
    let ask p q b = Signed_terms.ask b p q in
    let original q = attempt cap (ask (fresh ()) q) in
    require (attempt cap (ask warm plus)=original plus) "failed base leaked";
    require (attempt price check=(first,price)) "first base";
    let sweep (q,other) =
      let answer,cost = original q in
      let next = original other in
      require (answer<>None && cost<100000) "tiny case incomplete";
      for n=1 to cost+1 do
        let a = attempt n (ask (fresh ()) q) in
        let b = attempt n (ask warm q) in
        require (a=b && a=(if n<cost then (None,n) else (answer,cost))) "isolated obligation";
        require (attempt cap (ask warm other)=next) "contaminated recovery"
      done;
      `Int cost in
    `List [`Int price;sweep (plus,minus);sweep (minus,plus)] in
  `List (List.map (fun facts -> test (List.map parse facts)) [
    ["±Ada*+Reader";"±Ben*−Reader"];
    ["±Ada*+Person";"±Ben*+Reader"];
    ["±Ada*+Ben*";"±Ben*−Reader"];
    ["±Ada*+Reader";"±Ada*−Reader"];
    ["±Ada*+(+Reader−Staff)";"+Reader+Staff"] ])

let direct program (r:S.bindings) =
  let fresh = Result.get_ok (S.consistency program) in
  require (r.base=fresh && S.verify_consistency program fresh=Ok true) "base evidence";
  let predicate = Notation.print_signed_term r.template.predicate in
  let compare (row:S.binding) =
    let name,singular = row.candidate.key in
    let claim = "±" ^ Notation.print_term (Ast.Atom {name;singular}) ^ predicate in
    let actual = Result.get_ok (S.ask program claim) in
    require (row.evidence=actual && S.verify_answer program claim actual=Ok true) "ground evidence";
    match r.base.result,row.evidence.result.answer with
    | Model m, Compared {base;_} -> m==base
    | Closed p, Inconsistent proof -> p==proof
    | _ -> failwith "base classification" in
  List.length (List.filter compare r.rows)

let mix data =
  let programs = member "programs" data |> to_list |> List.map (fun item ->
      let source = member "source" item |> to_string in
      let predicate = member "predicate" item |> to_string in
      source,compile source,predicate) in
  let run (source,p,name) =
    let one (sign,inverse) =
      let query = "±?x" ^ sign ^ name in
      let req = Signed_find {source;query;limit=cap} in
      let rows = Result.get_ok (S.find p query) in
      require (rows.coverage=Complete) "tiny scan";
      ignore (direct p rows);
      let last = Result.get_ok (S.find ~max_work:(rows.spent-1) p query) in
      require (List.length last.rows=1 && last.spent=rows.spent-1) "failed last row";
      let opposite = "±?x" ^ inverse ^ name in
      let other = Signed_find {source;query=opposite;limit=cap} in
      require (S.find p opposite=S.find (compile source) opposite) "opposite recovery";
      require (S.find p query=Ok rows) "same query recovery";
      let wire = record req (Signed_rows rows) in
      require (Evidence.replay ~expected:other wire=Error Evidence.Different_request) "stale query";
      require (checked (Evidence.export (replay req wire))=wire) "interleaved replay";
      `List [`Assoc (describe (Ok (Signed_rows rows))); `String wire] in
    `List (List.map one ["+","−";"−","+"]) in
  `List (List.map run (programs @ List.rev programs))

let measure source query limit =
  let req = Signed_find {source;query;limit} in
  let stages = ref [] in
  let start = now () and cpu = Sys.time () and bytes = Gc.allocated_bytes () in
  let p = timed stages "compile" (fun () -> compile source) in
  let answer = timed stages "solve" (fun () -> solve req p) in
  let proof = Result.get_ok answer in
  let check = timed stages "check" (fun () -> checked (Evidence.check ~max_work:limit req proof)) in
  let wire = timed stages "export" (fun () -> checked (Evidence.export check)) in
  let verified = timed stages "replay" (fun () -> checked (Evidence.replay ~max_work:limit ~expected:req wire)) in
  let wall = now () -. start and used = Sys.time () -. cpu in
  let allocated = Gc.allocated_bytes () -. bytes in
  Gc.full_major ();
  let live = (Gc.stat ()).live_words in
  require (Evidence.evidence verified=proof) "funded replay";
  `Assoc ["stages",`Assoc (List.rev !stages); "wall_ms",`Float (wall *. 1000.);
          "cpu_ms",`Float (used *. 1000.); "allocated",`Float allocated;
          "live_words",`Int live; "peak_kib",`Int (peak ());
          "result",`Assoc (describe answer); "wire",`String wire]

let capacity mode source query limit =
  let p = compile source in
  let req = Signed_find {source;query;limit} in
  let find n = Result.get_ok (S.find ~max_work:n p query) in
  let ordinary = Result.get_ok (S.find p query) in
  require (ordinary=find cap && ordinary.coverage<>Complete) "changed default";
  let default = `Assoc (describe (Ok (Signed_rows ordinary))) in
  match mode with
  | "strict" ->
      require (find limit=ordinary) "lost strict clamp";
      require (Evidence.replay ~max_work:limit ~expected:req (read_line ())=Error Evidence.Limit)
        "strict replay accepted a private request";
      default
  | "capacity" ->
      let full = find limit in
      require (full.coverage=Complete && full.spent<limit) "private work";
      let n = full.spent in
      let last = find (n-1) in
      let rev = List.rev full.rows in
      let unchecked = [(List.hd rev).candidate] in
      require (last={full with rows=List.rev (List.tl rev);limit=n-1;spent=n-1;
                     coverage=Partial {reason=Work_limit;unchecked}}) "last prefix";
      require (find n={full with limit=n} && find (n+1)={full with limit=n+1}) "last threshold";
      `Assoc ["shared",`Int (direct p full); "default",default; "work",`Int n]
  | "peer" ->
      let wire = read_line () in
      let other = Signed_find {source;query;limit=limit-1} in
      require (Evidence.replay ~expected:other ~max_work:limit wire=Error Evidence.Different_request)
        "changed saved limit";
      require (Evidence.replay ~expected:req ~max_work:(limit-1) wire=Error Evidence.Limit)
        "low private limit";
      let proof = checked (Evidence.replay ~expected:req ~max_work:limit wire) in
      require (checked (Evidence.export proof)=wire) "private cross replay";
      default
  | _ -> invalid_arg "mode"

let () =
  let mode = Sys.argv.(1) in
  let answer = match mode with
    | "low" -> low ()
    | "mix" -> mix (J.from_string (read_line ()))
    | _ ->
        let data = J.from_string (read_line ()) in
        let source = member "source" data |> to_string and query = member "query" data |> to_string in
        match mode with
        | "identity" ->
            let p = compile source in
            let r = Result.get_ok (S.find p query) in
            `Int (direct p r)
        | "measure" -> measure source query (int_of_string Sys.argv.(2))
        | _ -> capacity mode source query (int_of_string Sys.argv.(2)) in
  print_endline (J.to_string answer)
