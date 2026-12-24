(* Reproducible mutations, including splits inside UTF-8 sequences.
   The iteration number suffices to replay a single failing sample. *)
let fact = "±a*+Reader"
let program = "@term Reader\n@object a*\n" ^ fact

let mutate i text =
  let rng = Random.State.make [|33;3;i|] in
  let pick n = Random.State.int rng n in
  let piece () =
    let tokens = [|"\000"; "\255"; "\192\128"; "\226"; "\r"; "\n"; "\t";
                   "\""; "\\"; "🦉"; "±"; "−"; "→"; "[]"; "/*"; "--"; "@";
                   "?x"; "a*"; "0"; "("; ")"; "[+A+B]"; " "; "{}"; "+Reader"|] in
    tokens.(pick (Array.length tokens)) in
  let change text =
    let n = String.length text in
    let a = pick (n+1) in
    let b = a + pick (n-a+1) in
    let splice stop inserted =
      String.sub text 0 a ^ inserted ^ String.sub text stop (n-stop) in
    match pick 6 with
    | 0 -> splice b ""
    | 1 -> splice a (String.sub text a (b-a))
    | 2 -> splice a (piece ())
    | 3 -> String.sub text 0 a
    | 4 -> splice b (String.make (pick 80) (if pick 2=0 then '[' else ')'))
    | _ -> splice b (piece ())
  in
  match i mod 16 with
  | 0 -> text
  | 1 -> text ^ " "
  | 2 -> String.make (63 + pick 4) '(' ^ text
  | 3 -> piece () ^ piece () ^ piece ()
  | _ ->
      let value = ref text in
      for _ = 1 to 1 + pick 4 do value := change !value done;
      !value

let line i text =
  String.map (function '\r' | '\n' -> ' ' | c -> c) (mutate i text)

let ordinary json =
  let open Yojson.Safe.Util in
  member "class" json <> `String "internal" &&
  (match member "errors" json with
   | `List errors -> List.for_all (fun e -> member "class" e <> `String "internal") errors
   | _ -> true) &&
  (match member "error" json with
   | `String msg -> not (String.starts_with ~prefix:"internal:" msg)
   | _ -> true)
