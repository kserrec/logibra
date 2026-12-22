open Harness
open Tfl
open Counted
let ok=function Ok v -> v | Error e -> failwith e.Safe.message
let refused kind=function
  | Error e when e.Safe.kind=kind -> ()
  | Error e -> failwith e.message
  | Ok _ -> failwith "expected refusal"
let slots c=match c.predicate with Relation (_,xs)->c.subject::xs | Class _->[c.subject]
let parse_claim s=(ok (parse s)).claim

let () =
  test "counts are attached to binders in written order" (fun () ->
      let s=ok (parse "  -03T+(G₁₃₂+=4B-5S)") in
      check_eq (print s.claim) "−3T+(G₁₃₂+=4B−5S)";
      check (List.map (fun p->p.role,p.quantity) (slots s.claim)
             =[1,All_but 3;3,Exactly 4;2,All_but 5]) "assigned by tuple order";
      check (List.map (fun (p:Source.span)->p.start_pos.column,p.end_pos.column) s.binders
             =[3,6;13,16;17,19]) "code point spans";
      check (parse_claim (print s.claim)=s.claim) "changed on printing";
      let t=parse_claim "−3T+(G−5S+=4B)" in
      check (List.map (fun p->p.role,p.quantity) (slots t)
             =[1,All_but 3;2,All_but 5;3,Exactly 4]) "scope swapped");
  test "ordinary and counted input use separate interfaces" (fun () ->
      refused Lexical (Safe.parse "+2T+(G+3B)");
      check_eq (print (parse_claim "±a*-(R-B)")) "+1a*−(R−0B)";
      check_eq (print (parse_claim "+=0(+A-B)+C")) "+=0(+A−B)+C";
      check_eq (print (parse_claim "+2\"+12B\"+(R₂₁+3B₁)")) "+2\"+12B\"+(R₂₁+3B₁)";
      check_eq (print (parse_claim "+1000000000000T+T")) "+1000000000000T+T";
      check (parse_claim "+1A-(R+2B)"<>parse_claim "+1A+(R-2B)") "quality moved");
  test "all supported arities preserve asymmetric roles" (fun () ->
      for k=2 to 9 do
        let roles=List.init k (fun i->k-i) in
        let head=Infer.make_head_name "R" roles in
        let objects=List.init (k-1) (fun i->Printf.sprintf "+=%dB" i) in
        let c=parse_claim ("+2A+("^head^String.concat "" objects^")") in
        check (List.map (fun s->s.role) (slots c)=roles && parse_claim (print c)=c) "roles"
      done);
  test "reject misplaced counts, levels and unsupported participants" (fun () ->
      List.iter (fun s->refused Safe.Outside_fragment (parse s))
        ["+0A+(R+B)";"+A+(R+0B)";"+A+1(R+B)";"+A+(R+1(+2B+C))";
         "+(+3A)+B";"+A+2B";"+A+(R+(H+2B))";"+A+(R₁₁+B)";
         "+A+(R+B^1)";"+A^0+B";"+A+(R±B)";"+A+(R+B+C+D+E+F+G+H+I+J)"];
      List.iter (fun s->refused Safe.Lexical (parse s))
        ["+=A+B";"+A+(R+=B)";"+A+(R+2/3B)";"+A+(R±2B)"];
      refused Resource_limit (parse ("+"^String.make 200 '9'^"A+(R+B)"));
      refused Resource_limit (parse ("+"^String.make 65536 'A'^"+B"));
      refused Syntactic (parse ("+1A+"^String.make 65 '('^"B"^String.make 65 ')')));
  test "preflight includes question, duplicate occurrences and shared work" (fun () ->
      let p="+A+(R+B)" in
      let a=ok (compile ~premises:[p;p] ~goal:p ()) in
      check (a.profile=profile && List.map (fun s->s.id) (a.goal::a.premises)=[0;1;2]) "ids";
      (match compile ~premises:[p] ~goal:"+T+(R+B+S)" () with
       | Error {kind=Outside_fragment;where=Some "query";span=Some _;_}->()
       | _->failwith "incompatible arities");
      refused Resource_limit (compile ~premises:(List.init 1025 (fun _->p)) ~goal:p ());
      refused Resource_limit (parse ~max_work:1 p);
      ignore (ok (parse p)));
  finish "counted syntax"
