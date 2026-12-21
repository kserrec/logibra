open Rule_syntax
open Support

type row = {
  index:int; binding:(string * Atomic.atom) list;
  checks:answer list; state:state
}
type group = {
  values:Atomic.atom list; members:int list; witnesses:int list;
  opponents:int list; state:state
}
type selection = {
  evidence:evidence; conditions:string list; columns:string list;
  rows:row list; groups:group list; work:int
}
type product = {
  patterns:pattern list; variables:string list; total:int;
  at:int -> Runtime.Ground.assignment
}

let supports = function Supported_only | Both -> true | _ -> false
let opposes = function Opposed_only | Both -> true | _ -> false

let product budget db ~where conditions =
  let patterns,variables = parse_body budget db.ctx ~where conditions in
  let total,at = get (Binding_space.product ~where db.ctx.catalog variables) in
  {patterns;variables;total;at}

let row budget db product index =
  pay budget (128 + 32 * List.length product.variables);
  let assignment = product.at index in
  let binding = List.map (fun (v,e) ->
      pay budget (String.length v + String.length (fst e.Object_catalog.key));
      v,e.key) assignment in
  let checks = List.map (fun p ->
      let key = instantiate budget p assignment in
      inspect budget db key) product.patterns in
  let yes = List.for_all (fun (a:answer) -> a.support<>[]) checks in
  let no = List.exists (fun (a:answer) -> a.opposition<>[]) checks in
  {index;binding;checks;state=state yes no}

module Tuples = Map.Make (struct type t = Atomic.atom list let compare = compare end)
let project budget columns rows =
  let order = ref [] and groups = ref Tuples.empty in
  List.iter (fun (row:row) ->
      pay budget (128 + 32 * List.length columns);
      let values = List.map (fun x -> List.assoc x row.binding) columns in
      let previous = match Tuples.find_opt values !groups with
        | Some g -> g
        | None ->
            order := values :: !order;
            {values;members=[];witnesses=[];opponents=[];state=Neither} in
      let add pred ids = if pred row.state then row.index::ids else ids in
      groups := Tuples.add values
        {previous with members=row.index::previous.members;
          witnesses=add supports previous.witnesses;
          opponents=add opposes previous.opponents} !groups) rows;
  List.rev_map (fun values ->
      let g = Tuples.find values !groups in
      {values;members=List.rev g.members;witnesses=List.rev g.witnesses;
       opponents=List.rev g.opponents;
       state=state (g.witnesses<>[]) (g.members=g.opponents)}) !order

let select ?max_work ?(rules=[]) program conditions ~columns =
  run ?max_work (fun budget ->
      validate_sources [{body=conditions;head=""};{body=columns;head=""}];
      let db = index budget program in
      let plan = product budget db ~where:"selection" conditions in
      let seen = ref [] in
      List.iter (fun x ->
          pay budget (64 + String.length x);
          if not (List.mem x plan.variables) || List.mem x !seen then
            reject ~kind:Name_resolution "columns" "" "Expected distinct bound variables";
          seen := x:: !seen) columns;
      close budget db rules;
      let rows = ref [] in
      for i=0 to plan.total-1 do rows := row budget db plan i :: !rows done;
      let rows = List.rev !rows in
      let groups = project budget columns rows in
      {evidence=evidence db rules;conditions;columns;rows;groups;
       work=budget.limit-budget.remaining})

let verify ?max_work ?rules program conditions ~columns report =
  Result.map (fun r -> r=report) (select ?max_work ?rules program conditions ~columns)
