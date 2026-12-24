(** Operational ceilings and search thresholds. Source bytes are UTF-8 bytes.
    Work is charged by Derive.consume_work, independently of elapsed time. *)
let source_bytes = 65_536
let program_bytes = 1_048_576
let program_lines = 10_000
let program_entries = 1_024
let argument_bytes = 1_048_576
let argument_premises = 1_024
let nesting = 64
let modules = 128
let imports = 1_024
let path_bytes = 4_096
let path_components = 128
let data_files = 128
let import_records = 1_024
let import_fields = 128
let import_name_bytes = 256

let work = 8_000_000
(* Tested between batches. Initialization and the last batch may cross them. *)
let search_lines = 400
let describe_lines = 300
let subsumption_lines = 60
let cancellation_nodes = 500_000
let binary_terms = 4_096
let binary_points = 32
let branch_depth = 2_048
let finite_slots = 17
let finite_cases = 1 lsl finite_slots
let model_regions = 1_024
let modal_lines = 128
let relevance_proofs = 1_024
let relevance_premises = 64
let synthetic_premises = 64
let moss_premises = 64
let moss_depth = 24
let moss_comparatives = 16
let moss_name_bytes = 128
let statement_reading_bytes = 4 * source_bytes
let statement_atoms = 16
let statement_bytes = 8 * 1_024 * 1_024
let statement_visits = 8 * 1_024 * 1_024
let assignments = max_int

let evidence_bytes = 16 * 1_024 * 1_024
let evidence_nodes = 1_000_000
let evidence_depth = 4_096

let timeout_ms = 86_400_000
let worker_bytes = 64 * 1_024 * 1_024
let request_bytes = 1_048_576
let request_depth = 64
let reply_bytes = 32 * 1_024 * 1_024
let editor_bytes = 16 * 1_024 * 1_024
let history_entries = 100
let history_bytes = 16 * 1_024 * 1_024
let test_cases = 128
let test_json_depth = 8
let test_bindings = 32_768
let test_work = 16 * work
let test_report_bytes = 8 * program_bytes
