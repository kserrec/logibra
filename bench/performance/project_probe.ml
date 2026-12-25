(* Step 42.3. The builder supplies the 40.1 timer, process peak and imports. *)
module M = Modules
module E = Embedding.V1
module D = Data_import
module F = Source_file

let str s = `String s
let int n = `Int n
let field j k = member k j |> to_string
let option f = function None -> `Null | Some v -> f v
let list f xs = `List (List.map f xs)
let point (p:Source.position) = list int [p.codepoint_offset;p.line;p.column]
let span (s:Source.span) = list point [s.start_pos;s.end_pos]
let diagnostic (d:F.diagnostic) =
  `Assoc ["kind",str (F.kind_name d.kind);"path",str d.path;"message",str d.message;
          "line",option int d.line;"column",option int d.column;"span",option span d.span;
          "excerpt",option str d.source_line]

let get = function Ok x -> x | Error d -> failwith (J.to_string (diagnostic d))
let show j = print_endline (J.to_string j)
let mode = Sys.argv.(1)
let mark name = if mode="observe" then prerr_endline ("@"^name)

let cost keep identity first second full =
  let n=int_of_string Sys.argv.(2) in
  let measure name run=snd (bench n name run) in
  let a=measure "prepare" first in
  let b=measure "apply" second in
  let c=measure "full" full in
  Gc.full_major ();
  let live=(Gc.stat ()).live_words in
  ignore (Sys.opaque_identity keep);
  show (`Assoc ["metrics",`Assoc [a;b;c];"identity",identity;"live",int live;"peak",int (peak ())])

let request (p:M.project) goal =
  let entry,files=M.sources p.snapshot in
  Evidence_data.Modules {entry;files;goal}

let certify p goal (r:M.report) =
  checked (Evidence.check (request p goal) (Linked_rounds r.evidence))

let boundaries path (p:M.project) goal (r:M.report) =
  let build n=M.build ~max_work:n path in
  let ask n=M.ask ~max_work:n p.snapshot goal in
  let short result =
    match result with Error ({F.kind=F.Resource_limit;_} as d) -> diagnostic d
    | _ -> failwith "expected work refusal" in
  List.iter (fun delta ->
      let q=get (build (p.work+delta)) in
      require (q.work=p.work && q.snapshot=p.snapshot && q.max_work=p.work+delta &&
               q.fingerprint<>p.fingerprint) "build cutoff";
      require (ask (r.work+delta)=Ok r) "ask cutoff") [0;1];
  let refusals=[short (build 1);short (build (p.work-1));short (ask 1);short (ask (r.work-1))] in
  require (M.ask p.snapshot goal=Ok r) "recovery";
  `List refusals

let mutate path (p:M.project) goal r text =
  (* Exercise a new build at the same spelling while holding the old snapshot. *)
  let file=Filename.concat (Filename.dirname path) "people.tfl" in
  let before=In_channel.with_open_bin file In_channel.input_all in
  let write data=Out_channel.with_open_bin file (fun c -> output_string c data) in
  Fun.protect ~finally:(fun () -> write before) (fun () ->
    write text;
    let changed=get (M.build path) in
    let now=get (M.ask changed.snapshot goal) in
    require (changed.fingerprint<>p.fingerprint && now.evidence<>r.M.evidence &&
             M.ask p.snapshot goal=Ok r && M.verify p.snapshot goal r.evidence=Ok true &&
             M.verify changed.snapshot goal r.evidence=Ok false) "stale snapshot");
  require (get (M.build path)=p) "restored project"

let project j =
  let path=field j "path" and goal=field j "goal" in
  let build ()=get (M.build path) in
  let ask (p:M.project)=get (M.ask p.snapshot goal) in
  mark "build";
  match M.build path with
  | Error d -> show (diagnostic d)
  | Ok p ->
      mark "ask";
      let r=ask p in
      mark "check";
      let proof=certify p goal r in
      mark "end";
      let work=list int [p.work;r.work] in
      if mode="cost" then
        cost p work build (fun () -> ask p) (fun () ->
            let fresh=build () in certify fresh goal (ask fresh))
      else (
        let wire=checked (Evidence.export proof) in
        let req=request p goal in
        let saved=checked (Evidence.replay ~expected:req wire) in
        require (Evidence.export saved=Ok wire &&
                 Evidence.replay ~expected:(request p (goal^" ")) wire=Error Evidence.Different_request)
          "project replay";
        let entry,files=M.sources p.snapshot in
        require (M.verify p.snapshot goal r.evidence=Ok true &&
                 M.verify_sources ~entry ~files:(List.rev files) goal r.evidence<>Ok true)
          "source order";
        (match member "edit" j with `String text -> mutate path p goal r text | _ -> ());
        let linked,_=M.program p.snapshot in
        let state=Runtime.answer_verdict_name (Answer_policy.verdict r.evidence.proof.answer) in
        show (`Assoc ["fingerprint",str p.fingerprint;"work",work;"linked",str linked;
                      "state",str state;"wire",str wire;"refusals",boundaries path p goal r]))

let rules=Rule_syntax.[{body=["±?x+Reader"];head="±?x+Member"}]
let dataset j =
  let format=if field j "format"="csv" then E.Csv else E.Json in
  let mapping=D.{key="person";columns=["reads",Flag "Reader";"friend",Link ("Knows",Positive)]} in
  E.{format;mapping;label=field j "label";contents=field j "contents"}

let origin (o:D.origin) =
  let cell (c:D.cell)=`List [str c.field;option int c.line;option int c.column] in
  `List [int o.premise;str o.label;int o.record;str o.key;cell o.subject;cell o.value]

let imports j =
  let goal="±Ada*+Member" and data=dataset j in
  let base ()=checked (E.compile (field j "base")) in
  mark "base";
  let start=base () in
  let load v=checked (E.load v data) in
  mark "load";
  match E.load start data with
  | Error (Embedding.Import e) ->
      require (E.records start=0 && E.origins start=[]) "partial import";
      show (`Assoc ["kind",str (F.kind_name (F.safe_kind e.kind));"message",str e.message;
                    "field",option str e.field;"line",option int e.line;"column",option int e.column;
                    "record",option int e.record])
  | Error _ -> failwith "unexpected load error"
  | Ok v ->
      mark "ask";
      let ask v=checked (E.ask ~rules v goal) and save v=checked (E.evidence ~rules v goal) in
      let r=ask v in
      mark "end";
      let id=list int [E.records v;r.work] in
      if mode="cost" then
        cost v id base (fun () -> load start) (fun () ->
            let next=load (base ()) in ask next,save next)
      else (
        let proof=save v in
        require (E.replay ~rules v goal proof=Ok r && E.load v data=Ok v) "import replay";
        let changed=checked (E.load v (dataset (member "changed" j))) in
        require (E.replay ~rules changed goal proof=Error Embedding.Stale_snapshot &&
                 E.replay ~rules v goal proof=Ok r) "stale import";
        let bad={data with contents="!"} in
        require (Result.is_error (E.load v bad) && E.replay ~rules v goal proof=Ok r) "rollback";
        show (`Assoc ["work",id;"state",str (Support.name r.result.state);
                      "wire",str proof.record;"source",str (Session.source (E.session v));
                      "snapshot",str proof.snapshot;"origins",list origin (E.origins v)]))

let () =
  let j=J.from_string (read_line ()) in
  if member "path" j=`Null then imports j else project j
