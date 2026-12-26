  (* Local to the disposable copy of Derive.saturate. Reuse the exact
     positive-capable targets. A streaming host has no index to consult. *)
  let rec contains key = function
    | [] -> false
    | (_, k) :: rest -> k = key || contains key rest in
  let donate (donor : Rules.prepared) (host : Rules.prepared) =
    match Lazy.force donor.donations with
    | [] -> []
    | [reading] -> (
        match host.targets with
        | Some targets when not (contains reading.m_key (Lazy.force targets)) -> []
        | _ -> Rules.donate donor host)
    | _ -> Rules.donate donor host
  in
