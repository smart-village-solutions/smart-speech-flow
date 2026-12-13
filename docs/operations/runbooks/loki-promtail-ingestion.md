# Loki and Alloy log ingestion

Alloy discovers Docker containers and preserves the `container` label used by
existing Loki queries. The relabel rules exclude Loki, Promtail, and Alloy to
keep collector and query diagnostics from being ingested in a loop. Use
`docker logs` for these services. Alloy stores its collection positions in the
`alloy-data` volume.

## Upgrade and rollback

The Loki configuration retains the existing v11 BoltDB Shipper schema. Back up
the stopped Loki service’s data directory before the first upgrade. Keep the
previous Loki and Promtail images, configuration, and Promtail positions until
the new stack has passed verification. Avoid collecting the same Docker streams
with both agents at once. Alloy maintains its own positions, so its first start
can replay logs retained by Docker.

Verify the candidate against a copy of the previous Loki data before cutover.
Use an existing time range to confirm that historical logs remain queryable.
After switching the collector, verify that a new application log arrives with
its `container` label and that Prometheus reports `up{job="alloy"} == 1`.
The `AlloyPushRateLimited` and `AlloyDroppedEntries` alerts should remain inactive
during normal ingestion.

If historical reads or ingestion fail, stop Alloy and Loki, restore the previous
configuration and isolated copy of the Loki data directory, then restart Loki and
Promtail with their previous positions. Recheck historical reads, delivery of a
new entry, and the Prometheus scrape target.
