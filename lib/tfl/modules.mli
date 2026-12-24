(** Opt-in, immutable modules-0.1 snapshots. See docs/modules.md. *)
type t

val load : ?max_work:int -> root:string -> entry:string -> unit ->
  (t, Source_file.diagnostic) result

(** Module identity and normalized root-relative source path, dependencies first. *)
val files : t -> (string * string) list
val profile : t -> string

(** Normalized project inputs and an immutable checked snapshot. Data
    lists paths only. No file will be reopened for queries or replay. *)
type project = private {
  snapshot : t;
  entry : string;
  data : string list;
  fingerprint : string;
  max_work : int;
  work : int;
}

val compiler : string
val language : string
val project_schema : string
val build : ?max_work:int -> string -> (project, Source_file.diagnostic) result

(** Checked inputs to the rule engine, including private declarations
    and rules. Keep this output as private as the original modules. *)
val program : t -> string * Rule_syntax.source list

type origin = { owner : string; path : string; span : Source.span; text : string }
type source = { header : origin; contents : string }
type declaration = {
  site : origin;
  name : origin;
  kind : Declarations.kind;
  key : Atomic.atom;
  exported : bool;
  premise_id : int option;
}
type rule = { site : origin; conditions : origin list; head : origin }
type grounding = {
  round : int;
  rule_id : int;
  assignment : int;
  bindings : (string * int) list;
  premise_id : int option;
}

(** Premises and rules are in one-based proof order. Bindings cite the
    object declaration's premise. Alternative derivations have no new ID.
    The source records include private text and comments. *)
type provenance = {
  sources : source list;
  premises : origin list;
  tuples : int list;
  declarations : declaration list;
  rules : rule list;
  question : origin;
  groundings : grounding list;
}

type evidence = { provenance : provenance; proof : Rule_engine.certificate }
type report = { evidence : evidence; work : int }

val ask : ?max_work:int -> ?cancelled:(unit -> bool) ->
  t -> string -> (report, Source_file.diagnostic) result

(** Check against the supplied snapshot. Load again first to check disk edits. *)
val verify : ?max_work:int -> ?cancelled:(unit -> bool) ->
  t -> string -> evidence -> (bool, Source_file.diagnostic) result

(** Entry path and exact dependency-first source texts. Includes private
    declarations and comments. [verify_sources] never opens a path. *)
val sources : t -> string * (string * string) list
val verify_sources : ?max_work:int -> entry:string -> files:(string * string) list ->
  string -> evidence -> (bool, Source_file.diagnostic) result
