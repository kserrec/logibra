open Harness
open Tfl
module I = Integrity
let ok = function Ok v -> v | Error e -> failwith e.Safe.message
let compile lines = Runtime.compile (String.concat "\n" lines) |> Result.get_ok
let reader="±a*+Reader" and denial="±a*−Reader" and book="±b*+Book"
let dispute=["±?x+Reader";"±?x−Reader"]
let cs=[dispute;["±?x+Book"]]
let check_report ?max_work ?rules k constraints =
  let r=ok (I.check ?max_work ?rules k constraints) in
  check (ok (I.verify ?max_work ?rules k constraints r)) "replay";
  r
let hits r=List.map (fun (v:I.violation) ->
    v.constraint_id,v.row.index,v.row.state) r.I.violations

let () =
  test "all two-name support sets match the written signs" (fun () ->
      for mask=0 to 15 do
        let bit i=mask land (1 lsl i)<>0 in
        let written=List.filteri (fun i _ -> bit i)
            [reader;denial;"±b*+Reader";"±b*−Reader"] in
        let k=compile (["@object a*";"@object b*";"@term Reader"] @ written) in
        let r=check_report k [dispute;["±?x−Reader"]] in
        let disputed=List.filter_map (fun i ->
            if bit (i*2) && bit (i*2+1) then Some (1,i,Support.Both) else None) [0;1] in
        let negatives=List.filter_map (fun i ->
            if bit (i*2+1) then Some (2,i,if bit (i*2) then Support.Both else Supported_only)
            else None) [0;1] in
        check (r.coverage=Complete && r.total=4 && r.checked=4 &&
               hits r=disputed @ negatives) (Printf.sprintf "mask %d" mask)
      done);
  test "source identities survive reordered duplicates and unrelated disputes" (fun () ->
      List.iter (fun (lines,expected) ->
          let k=compile lines in
          let r=check_report k [dispute;["±?x+Reader";"±?x+Book"]] in
          let source id = match (List.nth r.evidence.steps (id-1)).reason with
            | Written o -> check (List.nth lines (o.span.start_pos.line-1)=o.text)
                             "wrong source line"; o.span.start_pos.line,o.text
            | _ -> failwith "missing occurrence" in
          match r.violations with
          | [{constraint_id=1;row={checks=[p;n];_}}] ->
              check (List.map source p.support=List.map (fun line -> line,reader) expected &&
                     List.map source n.support=[2,denial] &&
                     p.opposition=n.support && n.opposition=p.support) "lost sources";
              check (not (ok (I.verify k r.constraints {r with violations=[]}))) "lost violation"
          | _ -> failwith "wrong match") [[reader;denial;book;reader],[1;4];[book;denial;reader;reader],[3;4]]);
  test "a derived dispute carries the rule, written parent and alias path" (fun () ->
      let k=compile ["±a*+b*";reader;"±b*−Flag"] in
      let rules=Rule_syntax.[{body=["±?x+Reader"];head="±?x+Flag"}] in
      let r=check_report ~rules k [["±?x+Flag";"±?x−Flag"]] in
      check (hits r=[1,0,Both;1,1,Both] &&
             (List.assoc ("b",true) r.evidence.identities).via=Some (("a",true),1))
        "aliases";
      let a=List.hd (List.hd r.violations).row.checks in
      check (a.opposition=[3] && List.length a.support=2) "dispute";
      List.iter (fun id -> match (List.nth r.evidence.steps (id-1)).reason with
          | Applied {rule_id=1;parents=[_,2];_} -> ()
          | _ -> failwith "rule parent") a.support;
      check (not (ok (I.verify k r.constraints r))) "substituted rule set");
  test "an interrupted last row preserves only complete earlier matches" (fun () ->
      let k=compile [reader;denial;book;reader] in
      let full=check_report k cs in
      check (hits full=[1,0,Both;2,1,Supported_only] && full.coverage=Complete &&
             full=check_report ~max_work:full.work k cs) "wrong complete answer";
      let max_work=full.work-1 in
      let r=check_report ~max_work k cs in
      check (r.checked=3 && r.total=4 && hits r=[1,0,Both] && r.evidence=full.evidence)
        "lost completed prefix";
      (match r.coverage with
       | Incomplete {constraint_id=2;assignment=1;reason={kind=Resource_limit;_}} -> ()
       | _ -> failwith "unchecked position");
      check (not (ok (I.verify ~max_work k cs {r with coverage=Complete}))) "forged completion";
      let late=[["±?x+Book"]] in
      let cost=(check_report k late).work in
      let r=check_report ~max_work:(cost-1) k late in
      check (r.checked=1 && r.violations=[] && r.coverage<>Complete) "false clearance");
  test "empty domains, closed tests and invalid specifications stay distinct" (fun () ->
      let empty=check_report (compile ["@term Reader"]) [dispute] in
      check (empty.coverage=Complete && empty.total=0 && empty.violations=[]) "empty";
      let k=compile [reader;book] in
      let r=check_report k [[reader];[book];[reader]] in
      check (r.total=3 && List.map (fun (v:I.violation) -> v.constraint_id) r.violations=[1;2;3])
        "fixed or duplicate denial";
      let refused kind = function Error e when e.Safe.kind=kind -> ()
        | _ -> failwith "expected refusal" in
      refused Syntactic (I.check k []);
      refused Syntactic (I.check k [dispute;[]]);
      refused Outside_fragment (I.check k [["±?x+?y"]]);
      (match I.check k [dispute;["±?x+Unknown"]] with
       | Error {kind=Name_resolution;where=Some "constraint 2 condition 1";_} -> ()
       | _ -> failwith "unchecked condition");
      refused Resource_limit (I.check k (List.init 1025 (fun _ -> [reader])));
      let wide=List.init (Sys.int_size-2) (fun i -> Printf.sprintf "±?x%d+Reader" i) in
      refused Resource_limit (I.check k [wide;wide]);
      refused Resource_limit (I.check ~max_work:1 k cs));
  finish "support integrity"
