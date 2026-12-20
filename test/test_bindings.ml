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

let () =
  List.iter (fun case -> test case.label (fun () -> check_case case)) cases;
  finish "named ground expectations"
