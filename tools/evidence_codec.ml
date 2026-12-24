(* Generate only the concrete types reachable from Evidence_data. The
   compiler type-checks every pattern, field and polymorphic application.
   There is no runtime reflection or OCaml object deserialization. *)
open Parsetree
open Printf

let types = Hashtbl.create 256
let qualify m n = m ^ "." ^ n
let add m = List.iter (fun d -> Hashtbl.add types (qualify m d.ptype_name.txt) (m,d))
let rec signature m items =
  List.iter (fun item -> match item.psig_desc with
    | Psig_type (_,ds) -> add m ds
    | Psig_module {pmd_name={txt=Some name;_};pmd_type={pmty_desc=Pmty_signature s;_};_} ->
        signature (qualify m name) s
    | _ -> ()) items

let load path =
  let m = String.capitalize_ascii (Filename.remove_extension (Filename.basename path)) in
  In_channel.with_open_bin path (fun ch ->
    let lex = Lexing.from_channel ch in
    Location.init lex path;
    if Filename.check_suffix path ".mli" then signature m (Parse.interface lex)
    else List.iter (fun item -> match item.pstr_desc with
      | Pstr_type (_,ds) -> add m ds
      | _ -> ()) (Parse.implementation lex))

(* Explicit resolution for the few opens and aliases in implementation
   files without an interface. Unknown or opaque types fail the build. *)
let opened = function
  | "Statements" -> ["Statement";"Answer_policy"]
  | "Binary" | "Binary_query" | "Binary_tableau" | "Scoped" -> ["Binary_form";"Answer_policy"]
  | "Statement" -> ["Ast"]
  | "Counts" -> ["Class_terms"]
  | "Finite" -> ["Finite_structure";"Answer_policy"]
  | "Finite_structure" -> ["Binary_form"]
  | "Rule_engine" | "Support" -> ["Rule_syntax"]
  | "Support_query" -> ["Support";"Rule_syntax"]
  | "Runtime.Signed" | "Runtime.Ground" -> ["Runtime"]
  | _ -> []

let resolve m path =
  let path = match Longident.flatten path with
    | "Signed"::t when m="Runtime.Ground" -> "Runtime"::"Signed"::t
    | "G"::t -> "Ground_terms"::t | "Keys"::t -> "Ground_terms"::"Relations"::t
    | "Tableau"::t -> "Binary_tableau"::t | "Q"::t -> "Support_query"::t
    | path -> path in
  match path with
  | [("string"|"bool"|"int"|"option"|"list") as n] -> n
  | [name] ->
      (match List.find_opt (fun n -> Hashtbl.mem types n)
               (List.map (fun m -> qualify m name) (m::opened m)) with
       | Some n -> n | None -> failwith (qualify m name))
  | _ -> String.concat "." path

let fn name = String.map (function '.' -> '_' | c -> c) name
let seen = Hashtbl.create 256
let pending = Queue.create ()
let visit n =
  if not (Hashtbl.mem seen n) then (Hashtbl.add seen n ();Queue.add n pending)
let rec codec m t =
  match t.ptyp_desc with
  | Ptyp_var v -> "param_" ^ v
  | Ptyp_tuple xs -> apply m ("tuple" ^ string_of_int (List.length xs)) xs
  | Ptyp_constr (name,args) ->
      let n = resolve m name.txt in
      (match n with
       | "string"|"int"|"bool"|"list"|"option"|"Ground_terms.Relations.t" -> ()
       | _ -> visit n);
      apply m (fn n) args
  | _ -> failwith ("Unsupported type in " ^ m)
and apply m n args =
  let function_name = "write_" ^ n in
  match args with [] -> function_name
  | _ -> "(" ^ String.concat " " (function_name::List.map (codec m) args) ^ ")"

let var i = "x" ^ string_of_int i
let record m fields =
  let names = List.mapi (fun i f -> sprintf "%s=%s" f.pld_name.txt (var i)) fields in
  let body = List.mapi (fun i f ->
    sprintf "put s %S; %s s %s" ((if i=0 then "{" else ",") ^ sprintf "%S:" f.pld_name.txt)
      (codec m f.pld_type) (var i)) fields in
  "{" ^ String.concat ";" names ^ "}",String.concat "; " (body @ ["put s \"}\""])

let constructor m c =
  let tag = c.pcd_name.txt in
  let args,values = match c.pcd_args with
    | Pcstr_record fields -> let pat,body=record m fields in " " ^ pat,[body]
    | Pcstr_tuple [] -> "",[]
    | Pcstr_tuple ts ->
        "(" ^ String.concat "," (List.mapi (fun i _ -> var i) ts) ^ ")",
        List.mapi (fun i t -> sprintf "%s s %s" (codec m t) (var i)) ts in
  let body = String.concat "" (List.map (fun v -> "; put s \",\"; " ^ v) values) in
  sprintf "| %s.%s%s -> put s %S%s; put s \"]\"" m tag args ("[" ^ sprintf "%S" tag) body

let emit first name =
  let m,d = match Hashtbl.find_opt types name with
    | None -> failwith ("No declaration for " ^ name) | Some x -> x in
  let params = List.map (fun (t,_) -> match t.ptyp_desc with
    | Ptyp_var v -> v | _ -> failwith name) d.ptype_params in
  let poly = List.map (fun n -> "'" ^ n) params in
  let args = match poly with [] -> "" | _ -> "(" ^ String.concat "," poly ^ ") " in
  let result = match poly with [] -> "" | _ -> String.concat " " poly ^ ". " in
  let body = match d.ptype_kind with
    | Ptype_record fields -> let pat,body=record m fields in "match value with (" ^ pat ^ " : " ^ args ^ name ^ ") -> " ^ body
    | Ptype_variant cases -> "match value with\n" ^ String.concat "\n" (List.map (constructor m) cases)
    | Ptype_abstract -> codec m (Option.get d.ptype_manifest) ^ " s value"
    | Ptype_open -> failwith name in
  printf "%s write_%s : %s%s%s%s writer = fun %ss value ->\n enter s; (%s); leave s\n"
    (if first then "let rec" else "and") (fn name) result
    (String.concat "" (List.map (fun p -> p ^ " writer -> ") poly))
    args name (String.concat "" (List.map (fun v -> "param_" ^ v ^ " ") params)) body

let () =
  for i=1 to Array.length Sys.argv - 1 do load Sys.argv.(i) done;
  print_endline "open Evidence_json";
  visit "Evidence_data.request";visit "Evidence_data.evidence";
  let first=ref true in
  while not (Queue.is_empty pending) do
    emit !first (Queue.take pending);
    first:=false
  done
