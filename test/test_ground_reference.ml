open Harness
open Ground_reference

let edge = "±a*+(R±b*)"
let result ?(cap=100_000) facts q =
  enumerate ~cap (List.map p facts) (p q) |> Result.get_ok
let expect facts q yes no =
  let r = result facts q in
  check (r.yes = yes && r.no = no)
    (Printf.sprintf "%s has %d true, %d false" q r.yes r.no);
  List.iter (fun (sample, n, value) ->
      check (Option.is_some sample = (n > 0)) "missing representative";
      Option.iter (fun m ->
          List.iter (fun fact -> check (holds m (claim (p fact))) fact) facts;
          check (holds m (claim (p q)) = value) q) sample)
    [r.example,yes,true; r.counter,no,false]

let () =
  test "all mappings and binary tables include the loops and the swapped case" (fun () ->
      let r = result [edge] "±b*+(R₂₁±a*)" in
      check (r.bound = 2 && r.examined = 66) "bound or census";
      List.iter (fun q -> expect [edge] q 33 0)
        ["±b*+(R₂₁±a*)"; "±a*+(R₁₂−b*)"; "+(R₂₁±a*)+b*"; "−a*+(R+b*)"];
      expect [edge] "±b*+(R±a*)" 25 8;
      expect [edge] "±a*+b*" 17 16;
      expect ["±a*+(R±a*)"] "±a*+(R₂₁±a*)" 1 0);
  test "negative tuples and name coincidences are decided together" (fun () ->
      expect ["±a*−(R±b*)"] "−(R₂₁±a*)−b*" 33 0;
      expect [edge; "±b*−(R±a*)"] "±a*−b*" 8 0;
      expect [edge; "±b*−(R±a*)"; "±a*+b*"] edge 0 0;
      expect [edge; "±a*−(R±b*)"] "±a*+a*" 0 0;
      expect [edge; "±a*+b*"] "±b*+(R±b*)" 17 0);
  test "independent symbols, quoted suffixes and unary predicates" (fun () ->
      expect [edge] "±a*+(T±b*)" 257 257;
      expect [edge] "±b*+(\"R₂₁\"±a*)" 33 0;
      expect [edge; "±a*+A"; "±b*−A"] "±a*−b*" 16 0;
      let r = result [edge; "+A−a*"] "±b*+A" in
      check (r.bound = 3 && r.yes > 0 && r.no > 0) "anonymous witness";
      expect [] "−A+A" 3 0);
  test "refuse before enumeration and keep unrelated shapes out" (fun () ->
      let run q = enumerate ~cap:65 [p edge] (p q) in
      check (run edge = Error Atomic_reference.Cap_exceeded) "truncated census";
      List.iter (fun q -> check (run q = Error Atomic_reference.Unmodeled) q)
        ["±a*+(R₁₁±b*)"; "+A+(R±b*)"; "±a*+(R+B)"; "±a*+(R±a*±b*)";
         "±a*+(R*±b*)"; "−(R±a*)+b*"; "+A²+B"]);
  finish "ground relation reference"
