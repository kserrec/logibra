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
  | "Statement" | "Decide" | "Derive" -> ["Ast"]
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
let rec codec_for direction m t =
  match t.ptyp_desc with
  | Ptyp_var v -> "param_" ^ v
  | Ptyp_tuple xs -> apply direction m ("tuple" ^ string_of_int (List.length xs)) xs
  | Ptyp_constr (name,args) ->
      let n = resolve m name.txt in
      (match n with
       | "string"|"int"|"bool"|"list"|"option"|"Ground_terms.Relations.t" -> ()
       | _ -> visit n);
      apply direction m (fn n) args
  | _ -> failwith ("Unsupported type in " ^ m)
and apply direction m n args =
  let function_name = direction ^ "_" ^ n in
  match args with [] -> function_name
  | _ -> "(" ^ String.concat " " (function_name::List.map (codec_for direction m) args) ^ ")"

let codec = codec_for "write"
let decoder = codec_for "read"
let var i = "x" ^ string_of_int i
let record_pattern fields =
  let names = List.mapi (fun i f -> sprintf "%s=%s" f.pld_name.txt (var i)) fields in
  "{" ^ String.concat ";" names ^ "}"

let field_prefix i f =
  (if i=0 then "{" else ",") ^ sprintf "%S:" f.pld_name.txt

let record m fields =
  let body = List.mapi (fun i f ->
    sprintf "put s %S; %s s %s" (field_prefix i f)
      (codec m f.pld_type) (var i)) fields in
  record_pattern fields,String.concat "; " (body @ ["put s \"}\""])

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

let read_fields m fields =
  let body = List.mapi (fun i f ->
    sprintf "expect s %S; let %s=%s s in " (field_prefix i f)
      (var i) (decoder m f.pld_type)) fields in
  String.concat "" body ^ "expect s \"}\"; "

let read_constructor m c =
  let tag = c.pcd_name.txt in
  let ctor = qualify m tag in
  let body = match c.pcd_args with
    | Pcstr_record fields ->
        "expect s \",\"; " ^ read_fields m fields ^ ctor ^ " " ^ record_pattern fields
    | Pcstr_tuple [] -> ctor
    | Pcstr_tuple ts ->
        let args=List.mapi (fun i _ -> var i) ts in
        let head = match ctor with
          | "Ground_terms.Unary" -> "unary"
          | "Ground_terms.Tuple" -> "tuple"
          | _ -> ctor in
        let bindings=List.mapi (fun i t ->
            sprintf "expect s \",\"; let %s=%s s in " (var i) (decoder m t)) ts in
        String.concat "" bindings ^ head ^ "(" ^ String.concat "," args ^ ")" in
  sprintf "| %S -> %s" tag body

let emit reading first name =
  let m,d = match Hashtbl.find_opt types name with
    | None -> failwith ("No declaration for " ^ name) | Some x -> x in
  let params = List.map (fun (t,_) -> match t.ptyp_desc with
    | Ptyp_var v -> v | _ -> failwith name) d.ptype_params in
  let poly = List.map (fun n -> "'" ^ n) params in
  let args = match poly with [] -> "" | _ -> "(" ^ String.concat "," poly ^ ") " in
  let result = match poly with [] -> "" | _ -> String.concat " " poly ^ ". " in
  let start kind =
    let suffix = if kind="read" then "reader" else "writer" in
    printf "%s %s_%s : %s%s%s%s %s = fun %s"
      (if first then "let rec" else "and") kind (fn name) result
      (String.concat "" (List.map (fun p -> p ^ " " ^ suffix ^ " -> ") poly))
      args name suffix (String.concat "" (List.map (fun v -> "param_" ^ v ^ " ") params)) in
  if reading then (
    let body = match d.ptype_kind with
      | Ptype_record fields ->
          let value = if name="Named_query.t" then "named_query x0 x1 x2 x3 x4"
            else "(" ^ record_pattern fields ^ " : " ^ args ^ name ^ ")" in
          read_fields m fields ^ value
      | Ptype_variant cases ->
          "expect s \"[\"; let v=match read_string s with\n" ^
          String.concat "\n" (List.map (read_constructor m) cases) ^
          "\n| _ -> raise Invalid in expect s \"]\"; v"
      | Ptype_abstract -> decoder m (Option.get d.ptype_manifest) ^ " s"
      | Ptype_open -> failwith name in
    start "read";
    printf "s ->\n start s; let v=(%s) in stop s; v\n" body)
  else
  let body = match d.ptype_kind with
    | Ptype_record fields -> let pat,body=record m fields in "match value with (" ^ pat ^ " : " ^ args ^ name ^ ") -> " ^ body
    | Ptype_variant cases -> "match value with\n" ^ String.concat "\n" (List.map (constructor m) cases)
    | Ptype_abstract -> codec m (Option.get d.ptype_manifest) ^ " s value"
    | Ptype_open -> failwith name in
  start "write";
  printf "s value ->\n enter s; (%s); leave s\n" body

(* Keep a reviewable description independent of implementation formatting.
   A diff in the frozen v1 file requires a versioning decision. *)
let rec describe m t =
  match t.ptyp_desc with
  | Ptyp_var v -> "'" ^ v
  | Ptyp_tuple ts -> "[" ^ String.concat ", " (List.map (describe m) ts) ^ "]"
  | Ptyp_constr (path,args) ->
      let name=resolve m path.txt in
      if args=[] then name else name ^ "<" ^ String.concat ", " (List.map (describe m) args) ^ ">"
  | _ -> failwith m

let describe_type ch name =
  let m,d=Hashtbl.find types name in
  let types ts=String.concat ", " (List.map (describe m) ts) in
  let record fields =
    let field f=f.pld_name.txt ^ ": " ^ describe m f.pld_type in
    "{" ^ String.concat ", " (List.map field fields) ^ "}" in
  let variant c =
    let tag=sprintf "%S" c.pcd_name.txt in
    "[" ^ tag ^ (match c.pcd_args with
      | Pcstr_tuple [] -> ""
      | Pcstr_tuple ts -> ", " ^ types ts
      | Pcstr_record fields -> ", " ^ record fields) ^ "]" in
  let params=if d.ptype_params=[] then "" else "<" ^ types (List.map fst d.ptype_params) ^ ">" in
  fprintf ch "%s%s = %s\n" name params (match d.ptype_kind with
    | Ptype_record fields -> record fields
    | Ptype_variant cases -> String.concat "\n  | " (List.map variant cases)
    | Ptype_abstract -> describe m (Option.get d.ptype_manifest)
    | Ptype_open -> failwith name)

let () =
  for i=1 to Array.length Sys.argv - 1 do load Sys.argv.(i) done;
  print_endline "open Evidence_json";
  List.iter (fun reading ->
    Hashtbl.clear seen;
    visit "Evidence_data.request"; visit "Evidence_data.evidence";
    let first=ref true in
    while not (Queue.is_empty pending) do
      emit reading !first (Queue.take pending);
      first:=false
    done) [false;true];
  Out_channel.with_open_bin "evidence_schema.txt" (fun ch ->
      Hashtbl.to_seq_keys seen |> List.of_seq |> List.sort String.compare
      |> List.iter (describe_type ch))
