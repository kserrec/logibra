open Harness
open Tfl.Statements
open Tfl.Answer_policy
let get = function Ok x -> x | Error e -> failwith e.Tfl.Safe.message
let decide premises goal expected =
  let r = ask ~premises ~goal () |> get in
  check (verdict r.answer = expected && get (verify ~premises ~goal r)) goal

let () =
  test "all four rows from independent truth tables" (fun () ->
      List.iter (fun (goal,column) ->
          for mask=0 to 3 do
            let fact i label = (if mask land i > 0 then "+" else "-") ^ label in
            decide [fact 1 "[p]";fact 2 "[Q]"] goal (if column.[mask]='1' then Yes else No)
          done)
        ["+[p]+[Q]","0001";"+[p]-[Q]","0100";"-[p]+[Q]","1011";"-[p]-[Q]","1110";
         "-(-[p])-(-[Q])","0111";"-[+[p]+[Q]]","1110"]);
  test "detachment, invalid converse, vacuity, nested conditionals and conflict" (fun () ->
      decide ["-[p]+[q]";"+[p]"] "+[q]" Yes;
      decide ["-[p]+[q]";"+[q]"] "+[p]" Open;
      decide ["-[p]"] "-[p]+[q]" Yes;
      decide ["-[p]+[-[q]+[r]]";"+[p]+[q]"] "-[r]" No;
      decide ["-(-[p])-(-[q])";"-[p]"] "+[q]" Yes;
      decide ["+[p]";"-[p]"] "+[r]" Conflict);
  test "recompute the entire closed table and rebind each occurrence" (fun () ->
      let premises=["+[p]"] and goal="+[p]" in
      let r = get (ask ~premises ~goal ()) in
      let refuse answer = check (not (get (verify ~premises ~goal {r with answer}))) "forgery" in
      (match r.answer with
       | Compared c ->
           refuse (Compared {c with base={mask=0}});
           refuse (Compared {c with positive=Closed {covered=1}});
           refuse (Compared {c with negative=c.positive})
       | _ -> failwith "inconsistent");
      check (not (get (verify ~premises ~goal:"+[p] -- changed" r))) "stale source");
  test "bounded alphabet, bytes, node visits, shared budget and recovery" (fun () ->
      let label i = Printf.sprintf "+[p%d]" i in
      let first = List.init 16 label in
      let refuse ?limit premises =
        match ask ?limit ~premises ~goal:(label 0) () with
        | Error {kind=Resource_limit;_} -> () | _ -> failwith "expected limit" in
      refuse (label 16::first);
      refuse (("+[" ^ String.make 200 'x' ^ "]")::List.tl first);
      refuse (first @ List.init 130 (fun _ -> label 0));
      refuse ~limit:6 [];
      decide [] (label 0) Open);
  finish "statements"
