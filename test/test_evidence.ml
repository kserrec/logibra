open Tfl
open Harness
open Evidence_data
let ok = function Ok x -> x | Error e -> failwith e.Safe.message
let checked = function
  | Ok v -> v
  | Error (Evidence.Failure e) -> failwith e.message
  | Error Invalid -> failwith "invalid evidence"
  | Error Limit -> failwith "limit"
  | Error Incompatible -> failwith "incompatible"
  | Error Different_request -> failwith "wrong request"
let reject = function
  | Error Evidence.Invalid -> ()
  | _ -> failwith "expected invalid evidence"
let limit = function Error Evidence.Limit -> () | _ -> failwith "expected limit"
let compile s=Result.get_ok (Runtime.compile s)
let save q e =
  let v=checked (Evidence.check q e) in
  let text=checked (Evidence.export v) in
  let fields=Yojson.Basic.Util.to_assoc (Yojson.Basic.from_string text) in
  check (List.assoc "schema" fields=`String "logibra-evidence-1") "version";
  check (List.assoc "source_id" fields=`String (Evidence.source_id v)) "source identity";
  check_eq text (checked (Evidence.export v));
  text

let source="-- 🦉\n±a*+A\n-A+B\n-A+B"
let query="±a*+B"
let atom=Ask {source;query}
let r=ok (Runtime.ask (compile source) query)
let () =
  test "source identity binds the entire input, including terminal comments" (fun () ->
      let v=save atom (Atomic_answer r) in
      let w=save (Ask {source=source^" -- again";query}) (Atomic_answer r) in
      let id text=Yojson.Basic.Util.member "source_id" (Yojson.Basic.from_string text) in
      check (id v<>id w) "lost comment";
      reject (Evidence.check (Ask {source=source^"\n-A+B";query}) (Atomic_answer r));
      reject (Evidence.check atom (Atomic_answer {r with premises=List.rev r.premises}));
      reject (Evidence.check (Signed_ask {source;query}) (Atomic_answer r)));
  test "wrong closure or model cannot be exported" (fun () ->
      match r.answer with
      | Compared a ->
          let invalid answer=reject (Evidence.check atom (Atomic_answer {r with answer})) in
          invalid (Compared {a with positive=Closed (Closed 0)});
          invalid (Compared {a with base=[]});
          invalid (Compared {a with negative=a.positive})
      | _ -> failwith "base inconsistent");
  test "resource refusal and cycles precede traversal by semantic checkers" (fun () ->
      limit (Evidence.check ~max_work:1 atom (Atomic_answer r));
      let rec tree=Runtime.Split (1,[1,tree]) in
      limit (Evidence.check atom (Atomic_answer {r with answer=Inconsistent tree}));
      ignore (save atom (Atomic_answer r)));
  test "offline module source order, location, text and grounding" (fun () ->
      let request,proof=Module_fixture.fixture (fun root put _ ->
          let open Module_fixture in
          put "lib/lib.tfl" (dep ^ "@export term P\n");
          put "main.tfl" (main ^ import ^ "@object a*\n±a*+Lib.P");
          let t=ok (simple root) and goal="±a*+Lib.P" in
          let entry,files=M.sources t in
          {entry;files;goal},(ok (M.ask t goal)).evidence) in
      let claim=Linked_rounds proof in
      ignore (save (Modules request) claim);
      let bad files=reject (Evidence.check (Modules {request with files}) claim) in
      bad (List.rev request.files); bad []; bad (request.files @ request.files);
      bad (List.map (fun (p,s)->p,s^" -- extra") request.files));
  finish "Evidence"
