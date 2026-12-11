# Backup strategy

Use the [production recovery and backup runbook](../operations/production-recovery.md#backups) for the main installation backup. It documents the backup timers, contents, verification, Grafana restore, and the limits of host-local backup storage. Live Redis messages and delivery audio are temporary and are excluded.

The recording database follows a separate schedule. The daily dump of `ssf_recording` keeps key wraps that allow archived content to be decrypted. The backup job prunes dumps older than 14 days. Keep pre-migration dumps and staged copies in the same backup directory so this rule covers them. The generic daily, weekly, and monthly backup tiers exclude this database. [Recording database backup and restore](../operations/runbooks/recording-retention-deployment.md)

Recording database dumps stay on the gateway host. Losing all copies of the key wraps makes the corresponding recordings unreadable. The encrypted audio and message objects have a separate off-site replica. [Archive storage and replication](../operations/runbooks/archive-storage-deployment.md)
