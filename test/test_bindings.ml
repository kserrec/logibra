(* Step 18.2. Write the expected claims explicitly, before any variable
   evaluator exists. Never derive this table by calling the operation
   under test. The template is data for the later comparison. *)
open Harness
open Tfl
open Runtime
open Answer_policy

type expected = {
  label : string;
  source : string;
  template : string;
  consistent : bool;
  rows : (Atomic.atom * string * verdict) list;
  unchecked : Atomic.atom list;
}

let library =
  "±Ada*+(+Reader−Staff)\n±Ben*−Reader\n±Cal*+Staff\n+Reader+Staff"

let reader = "±?who+Reader"
let ada = ("Ada", true) and ben = ("Ben", true) and cal = ("Cal", true)

let cases =
  [ { label = "Reader"; source = library; template = reader; consistent = true;
      rows = [ ada, "±Ada*+Reader", Yes; ben, "±Ben*+Reader", No;
               cal, "±Cal*+Reader", Open ]; unchecked = [] };
    { label = "non-Staff Reader"; source = library;
      template = "±?who+(+Reader−Staff)"; consistent = true;
      rows = [ ada, "±Ada*+(+Reader−Staff)", Yes; ben, "±Ben*+(+Reader−Staff)", No;
               cal, "±Cal*+(+Reader−Staff)", No ]; unchecked = [] };
    { label = "conflicting premises"; source = library ^ "\n±Ada*−Reader";
      template = reader; consistent = false;
      rows = [ ada, "±Ada*+Reader", Conflict; ben, "±Ben*+Reader", Conflict;
               cal, "±Cal*+Reader", Conflict ]; unchecked = [] };
    { label = "interrupted after Ada"; source = library; template = reader; consistent = true;
      rows = [ ada, "±Ada*+Reader", Yes ]; unchecked = [ben; cal] };
    { label = "two aliases and repeated mentions";
      source = "±Alias*+Ada*\n±Ada*+Reader\n±\"Ada\"*+Reader";
      template = reader; consistent = true;
      rows = [ ("Alias",true), "±Alias*+Reader", Yes; ada, "±Ada*+Reader", Yes ];
      unchecked = [] };
    { label = "only an unnamed witness"; source = "+Reader+Reader"; template = reader;
      consistent = true; rows = []; unchecked = [] };
    { label = "no object, class may be empty"; source = "@term Reader"; template = reader;
      consistent = true; rows = []; unchecked = [] };
    { label = "no object, inconsistent"; source = "+Reader+Reader\n−Reader−Reader";
      template = reader; consistent = false; rows = []; unchecked = [] };
    { label = "every person named, some reader, neither name certain";
      source = "−(−a*)+b*\n+Reader+Reader"; template = reader; consistent = true;
      rows = [ ("a",true), "±a*+Reader", Open; ("b",true), "±b*+Reader", Open ];
      unchecked = [] };
    { label = "quoted variable text stays literal";
      source = "@object \"A B\"*\n@term \"?x\"\n±n′−\"?x\""; template = "±?x+\"?x\"";
      consistent = true;
      rows = [ ("A B",true), "±\"A B\"*+\"?x\"", Open; ("n'",false), "±n'+\"?x\"", No ];
      unchecked = [] };
    { label = "negative question with aliases for signs";
      source = library; template = "+-?who-Staff"; consistent = true;
      rows = [ ada, "±Ada*−Staff", Yes; ben, "±Ben*−Staff", Open;
               cal, "±Cal*−Staff", No ]; unchecked = [] } ]

let exact premises ?goal () =
  let open Atomic_reference in
  match enumerate ~fragment:Boolean ~cap:20000 ?goal premises with
  | Ok r -> r
  | Error _ -> failwith "expected complete small-model enumeration"

let check_case case =
  let k = compile case.source |> Result.get_ok in
  let names = List.map (fun item -> item.Object_catalog.key) (named_objects k) in
  check (List.map (fun (key,_,_) -> key) case.rows @ case.unchecked = names)
    "wrong ordered catalog or unchecked suffix";
  let facts = List.map (fun (s : statement) -> p s.proposition.tfl) (statements k) in
  let base = exact facts () in
  let consistency = Signed.consistency k |> Result.get_ok in
  check (Signed.verify_consistency k consistency = Ok true) "base did not replay";
  check ((base.satisfying > 0) = case.consistent &&
         (match consistency.result with Model _ -> case.consistent | Closed _ -> not case.consistent))
    "wrong consistency, even if the catalog is empty";
  List.iter (fun (key, text, expected) ->
      let goal = p text in
      check (goal.subject.sign = Ast.Wild && goal.subject.term =
             Ast.Atom {name = fst key; singular = snd key}) "wrong binding";
      check_eq (Notation.print_proposition goal) text;
      let against = exact facts ~goal () and supporting = exact (goal :: facts) () in
      check (against.examined = base.examined && supporting.examined = base.examined
             && against.satisfying + supporting.satisfying = base.satisfying)
        "the ground checks must partition the same interpretations";
      let verdict = match supporting.satisfying, against.satisfying with
        | 0, 0 -> Conflict | 0, _ -> No | _, 0 -> Yes | _ -> Open in
      check (verdict = expected) ("reference disagrees on " ^ text);
      let evidence = Signed.ask k text |> Result.get_ok in
      check (Answer_policy.verdict evidence.result.answer = expected
             && evidence.result.goal.text = text && evidence.inputs = consistency.inputs
             && Signed.verify_answer k text evidence = Ok true)
        ("wrong checked verdict or source evidence for " ^ text))
    case.rows;
  (match case.unchecked with
  | [] -> ()
  | _ ->
      let full = List.find (fun other -> other.source = case.source &&
          other.template = case.template && other.unchecked = []) cases in
      check (List.length full.rows > List.length case.rows &&
             List.for_all2 (=) case.rows (List.mapi (fun i _ -> List.nth full.rows i) case.rows))
        "a partial result must keep the same completed prefix")

let check_bindings case =
  let k = compile case.source |> Result.get_ok in
  let limit = if case.unchecked = [] then Derive.default_max_work else 20_000 in
  let result = Signed.find ~max_work:limit k case.template |> Result.get_ok in
  let original = Signed.parse_find k case.template |> Result.get_ok in
  check (result.template = original && result.limit = limit
         && result.base = (Signed.consistency k |> Result.get_ok)
         && Signed.verify_consistency k result.base = Ok true) "base or template changed";
  let candidates = named_objects k in
  let completed =
    List.map (fun (row : Signed.binding) -> row.candidate) result.rows
  in
  let remaining =
    match result.coverage with
    | Complete -> check (case.unchecked = []) "false completion"; []
    | Partial {reason; unchecked} ->
        check (reason = Work_limit && result.spent = limit && case.unchecked <> [])
          "unexpected interruption";
        unchecked
  in
  check (completed @ remaining = candidates &&
         List.map (fun entry -> entry.Object_catalog.key) remaining = case.unchecked)
    "missing key, changed source mention or reshuffled remainder";
  let spent = ref result.base.work in
  List.iter2 (fun (row : Signed.binding) (key, text, verdict) ->
      let ground = Signed.ask k text |> Result.get_ok in
      check (row.candidate.key = key && row.evidence = ground &&
             Answer_policy.verdict row.evidence.result.answer = verdict &&
             Signed.verify_answer k text row.evidence = Ok true)
        ("binding evidence diverged from " ^ text);
      spent := !spent + row.evidence.work) result.rows case.rows;
  check (result.spent > !spent && result.spent <= limit) "unaccounted grounding work"

let limits () =
  test "every interrupted prefix retains complete evidence and identifies the rest" (fun () ->
      let k = compile library |> Result.get_ok in
      let find n = Signed.find ~max_work:n k reader in
      let full = Result.get_ok (find max_int) in
      check (full.limit = Derive.default_max_work && full.coverage = Complete)
        "caller raised the ceiling";
      check ((Result.get_ok (find full.spent)).rows = full.rows) "exact budget";
      let split n count =
        let r = Result.get_ok (find n) in
        match r.coverage with
        | Partial {reason = Work_limit; unchecked} ->
            check (List.length r.rows = count && r.spent = n && r.base = full.base &&
                   r.rows = List.filteri (fun i _ -> i < count) full.rows &&
                   unchecked = List.filteri (fun i _ -> i >= count) (named_objects k))
              "not the same completed prefix and unexamined suffix"
        | _ -> failwith "expected a partial report"
      in
      split 10_000 0; split 20_000 1; split (full.spent - 1) 2;
      List.iter (fun n ->
          match find n with
          | Error { kind = Resource_limit; _ } -> ()
          | _ -> failwith "base refusal masked as a row or empty enumeration")
        [-1; 0; 1; full.base.work - 1];
      check (find max_int = Ok full) "interruption polluted the next request");
  test "oversized ground claim stops at the first affected name" (fun () ->
      let run ?(before = "") ?(after = "") len =
        (* A single use in a short predicate leaves room to check the
           maximum claim without exhausting the independent work cap. *)
        let source = "@term Reader\n" ^ before ^ "±" ^ String.make len 'X' ^ "*+T" ^ after in
        let k = compile source |> Result.get_ok in
        Signed.find k reader |> Result.get_ok
      in
      let exact = run 65526 in
      check (exact.coverage = Complete &&
             String.length (List.hd exact.rows).evidence.result.goal.text = 65536)
        "maximum-sized claim did not fit";
      (match (run 65527).coverage with
       | Partial {reason = Ground_size; unchecked = [_]} -> ()
       | _ -> failwith "expected refusal one byte over");
      let one_over = run ~before:"±Ada*+Reader\n" ~after:"\n@object Cal*" 65527 in
      match one_over.rows, one_over.coverage with
      | [row], Partial {reason = Ground_size; unchecked = [over;last]} ->
          check (row.candidate.key = ada && String.length (fst over.key) = 65527 &&
                 last.key = cal && one_over.spent < one_over.limit)
            "the oversized name was dropped or mislabeled as budget exhaustion"
      | _ -> failwith "ground-size coverage");
  test "a failure before enumeration is never an empty result" (fun () ->
      let empty = compile "@term Reader" |> Result.get_ok in
      let unsupported = compile "+A+(R+B)" |> Result.get_ok in
      List.iter (fun (k,q,kind) ->
          match Signed.find k q with
          | Error e -> check (e.kind = kind) "wrong named query error class"
          | Ok _ -> failwith "invalid template or program returned rows")
        [empty, "±?x+Unknown", Safe.Name_resolution; empty, "±?x+?y", Syntactic;
         unsupported, "±?x+A", Outside_fragment])

let () =
  List.iter (fun case ->
      test case.label (fun () -> check_case case);
      test ("enumerate " ^ case.label) (fun () -> check_bindings case)) cases;
  limits ();
  finish "named binding checks"
