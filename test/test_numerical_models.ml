open Harness
open Tfl.Numerical_syntax
let ok = function Ok r -> r | Error e -> failwith e.Tfl.Safe.message
let refused kind = function
  | Error e when e.Tfl.Safe.kind=kind -> ()
  | Error e -> failwith ("wrong refusal: " ^ e.Tfl.Safe.message)
  | Ok _ -> failwith "expected a refusal"
let region classes size={classes;size}
let truth ?(premises=[]) model goal=
  let r=ok (evaluate ~model ~premises ~goal ()) in r.premises_hold,r.goal_holds
let claim s=List.hd (ok (compile ~premises:[] ~goal:s ())).goal.claims

let () =
  test "the four forms and their denials at every nearby count" (fun () ->
      (* Members of S and P, S alone, P alone and neither. *)
      for sp=0 to 4 do for s=0 to 4 do for p=0 to 2 do for n=0 to 6 do
        let model=[region ["S";"P"] sp;region ["S"] s;region ["P"] p;region [] 1] in
        let expect value body wanted =
          check (snd (truth model (count value body))=wanted) (Printf.sprintf "%d %s" value body);
          check (snd (truth model (count ~denied:true value body))=not wanted) "denial" in
        check (snd (truth model (exactly n "+S+P"))=(sp=n)) "exact";
        check (snd (truth model (exactly n "+S−P"))=(s=n)) "exact exception";
        expect n "−S+P" (s<=n); expect n "−S−P" (sp<=n);
        expect (n+1) "+S+P" (sp>=n+1); expect (n+1) "+S−P" (s>=n+1);
        expect n "−(−S)+P" (1<=n); expect (n+1) "+(−S)+P" (p>=n+1)
      done done done done);
  test "obverse, converse and contrapositive keep the count" (fun () ->
      let same value xs=match List.map (fun s -> claim (count value s)) xs with
        | x::rest -> check (List.for_all ((=) x) rest) "different claims" | [] -> () in
      same 3 ["−S+P";"−S−(−P)";"−(−P)−S";"−(−P)+(−S)"];
      same 3 ["+S−P";"+S+(−P)";"+(−P)+S";"+(−P)−(−S)"];
      same 3 ["−S−P";"−P−S";"−S+(−P)";"−P+(−S)"];
      same 3 ["+S+P";"+P+S";"+S−(−P)";"+P−(−S)"];
      check (claim (count 3 "−S+P")<>claim (count 3 "−P+S")) "invalid conversion");
  test "intersections count single things in all their parts" (fun () ->
      let model=[region ["Red";"Tall"] 2;region ["Red"] 3;region ["Tall"] 4;region [] 5] in
      List.iter (fun (body,n) ->
          check (snd (truth model (exactly n body))) body;
          check (not (snd (truth model (exactly (n+1) body)))) body)
        ["+(+Red−Tall)+Red",3;"+(+Red+Tall)+Tall",2;"+(−(+Red+Tall))+Red",3;
         "+(−Red−Tall)−Red",5;"+(−(+Red+Tall))−Red",9;"+(+Red+(−(+Red+Tall)))−Tall",3;"+(+Red−(+Red+Tall))−Tall",3];
      let same a c=check (claim (count 2 a)=claim (count 2 c)) (a^" "^c) in
      same "+(+A−B)+C" "+C+(−B+A)";
      same "+(+A+(+B+D))+C" "+(+D+A+B+A)+C";
      same "+(+A+A)+C" "+A+C";
      check (claim (count 2 "+(+A+(−(+B+D)))+C")<>claim (count 2 "+(+A−B−D)+C")) "De Morgan");
  test "denial changes the value by one in both directions" (fun () ->
      List.iter (fun (value,body,value',body') ->
          check (claim (count ~denied:true value body)=claim (count value' body')) body;
          check (claim (count ~denied:true value' body')=claim (count value body)) body')
        [0,"−S+P",1,"+S−P";5,"−S−P",6,"+S+P";4,"+S+P",3,"−S−P";1,"+S−P",0,"−S+P"]);
  test "exact values at the limit and refusals beyond it" (fun () ->
      let goal n=count n "+S+P" in
      let model=[region ["S";"P"] max_value] in
      check (snd (truth model (goal max_value))) "largest value";
      check (not (snd (truth [region ["S";"P"] (max_value-1)] (goal max_value)))) "adjacent value";
      (* The denied universal needs one more than the largest input. *)
      let above=count ~denied:true max_value "−S−P" in
      check (not (snd (truth model above))) "sum at the limit";
      check (snd (truth (region ["S";"P";"Q"] 1::model) ~premises:[count 0 "−Q+Q"] above)) "sum above it";
      List.iter (fun n -> refused Resource_limit (compile ~premises:[] ~goal:(goal n) ()))
        [max_value+1;max_int];
      List.iter (fun n -> refused Outside_fragment (compile ~premises:[] ~goal:(goal n) ()))
        [0;-1;min_int];
      refused Outside_fragment (compile ~premises:[] ~goal:(count (-1) "−S+P") ());
      refused Outside_fragment (compile ~premises:[] ~goal:(exactly 2 "−S+P") ());
      ignore (ok (compile ~premises:[] ~goal:(count 0 "−S+P") ())));
  test "refuse forms outside the counted dyads" (fun () ->
      List.iter (fun body ->
          refused Outside_fragment (compile ~premises:[] ~goal:(count 2 body) ()))
        ["+S^2+P";"±a*+P";"+S+a*";"+a*+S";"+S'+P";"+S+(R+P)";"+(+A^1+B)+P";"+(+A+b*)+P";"+[+p+q]+r"];
      match compile ~premises:[count 1 "+A+B";count 2 "+S^1+P"] ~goal:(count 1 "+A+B") () with
      | Error e -> check (e.where=Some "premise 2" && e.span<>None) "lost location"
      | Ok _ -> failwith "accepted a level");
  test "reject malformed models and share one work limit" (fun () ->
      let premises=[count 1 "+S+P"] and goal=count 1 "+P+S" in
      let run ?max_work model=evaluate ?max_work ~model ~premises ~goal () in
      List.iter (fun model -> refused Outside_fragment (run model))
        [[region ["S"] (-1)];[region ["Z"] 1];[region ["S";"S"] 1];
         [region ["S";"P"] 1;region ["P";"S"] 1]];
      refused Resource_limit (run [region ["S"] (max_value+1)]);
      refused Resource_limit (run (List.init (region_limit+1) (fun _ -> region [] 0)));
      List.iter (fun max_work -> refused Resource_limit (run ~max_work [region ["S"] 1])) [0;1;300];
      check ((ok (run [region ["P";"S"] 1])).goal_holds) "recovery";
      check (not (ok (run [])).goal_holds) "empty model");
  finish "numerical models"
