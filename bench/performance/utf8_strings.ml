(* Private key/value checks. The Python driver provides arbitrary bytes
   as hexadecimal digits so JSON input decoding cannot change the test. *)
let unhex s =
  if String.length s mod 2 <> 0 then invalid_arg "hex";
  String.init (String.length s / 2) (fun i ->
      Char.chr (int_of_string ("0x" ^ String.sub s (2*i) 2)))

let exercise input =
  let text = unhex input in
  let value = `Assoc [text, `List [`String text; `Assoc [text, `String text]]; text, `Null] in
  let render n = Runtime_json.to_string ~max_bytes:n value in
  let wire = Runtime_json.to_string value in
  let n = String.length wire in
  (match render (n-1) with
   | exception Runtime_json.Output_limit -> ()
   | _ -> failwith "accepted oversized value");
  if render n <> wire || render (n+1) <> wire then failwith "different encoding";
  print_endline wire

let () =
  (try while true do exercise (read_line ()) done with End_of_file -> ());
  print_endline (Runtime_json.to_string (`String "recovered"))
