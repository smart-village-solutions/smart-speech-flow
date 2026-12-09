# Feedback Database Deployment Runbook

## Scope

This runbook brings the feedback store (#301) into production from nothing. It
covers the PostgreSQL service `ssf-postgres`, its three application roles, the
seven required secrets, the two ClickHouse migrations the analytics half depends
on, the Studio read endpoints, and the checks that prove each step worked.

Follow it top to bottom. Every step states what to expect, so a step that
produces different output should stop the deployment rather than be repeated.

**A host that already runs the feedback store** does not repeat these steps.
Migrations run by themselves only when the volume is created, so a new
migration on an existing volume is applied by hand: see
[Upgrading an existing volume](#upgrading-an-existing-volume) below.

**Complete this runbook in the same deployment window that ships the compose
file.** All seven variables below are declared `:?required`, and Compose
interpolates the whole file before running any command, so until `.env` has all
seven, *every* `production_compose` command fails — `up`, `ps`, `logs`, the
systemd backup timers and `production-health-check.sh` alike. That is a
deliberate trade: a mistyped variable stops the deployment instead of producing
a silently broken one. It does mean the host is not in a usable state between
receiving this compose file and finishing Step 1.

Once the variables are set, the rest is unhurried. The gateway starts without
waiting for the database, retries the connection in the background, and answers
`POST /api/feedback` with a retryable 503 until it connects. Conversations are
unaffected throughout: a feedback database that is missing, slow or broken must
never cost a customer their session.

## Security boundary

`ssf-postgres` is the only store that holds feedback free text in a recoverable
form. It is reachable only on the Compose network, has no host port and no
Traefik route, and must never gain either. The text is encrypted at rest with
AES-GCM whose additional authenticated data binds each value to its own feedback
id and tenant, so a row moved to another tenant or another id fails to decrypt
rather than decrypting into the wrong context.

Four database identities exist, and the separation is the security control, not
a convention:

| Role | Privileges | Used by |
| --- | --- | --- |
| owner (`SSF_POSTGRES_USER`) | superuser | migrations and backups only |
| `ssf_feedback_app` | `SELECT, INSERT, UPDATE` on `feedback`, one tenant at a time | `POST /api/feedback` |
| `ssf_feedback_maintenance` | `SELECT, UPDATE, DELETE`, all tenants | reconciliation and retention |
| `ssf_feedback_reader` | `SELECT` on `feedback` and `INSERT` on `feedback_access_audit`, one tenant at a time | the Studio read endpoints |

The request path deliberately has no `DELETE`, so retention cannot be triggered
from an HTTP request. The owner is a superuser and therefore bypasses row-level
security entirely: **never point `SSF_FEEDBACK_DATABASE_URL` at it.** Doing so
silently disables tenant isolation, which is exactly the defect migration 002
exists to prevent.

`ssf_feedback_reader` exists because neither of the other two can serve Studio's
reads. Reusing `ssf_feedback_app` would give the unauthenticated submit path the
ability to write audit rows; reusing `ssf_feedback_maintenance` would read with
`BYPASSRLS`, leaving tenant isolation enforced only by a `WHERE` clause in
Python. The read role is `NOBYPASSRLS` like the request path, so migration 001's
policy filters every read: an operator signed in to one tenant cannot be served
another tenant's feedback even if the query forgets to ask. It holds no `UPDATE`
and no `DELETE` — withdrawal is not part of this path (see Known limits).

## Every command targets the production stack

A bare `docker compose` from the repository root reads `docker-compose.yml` plus
any local override, under a project name derived from the directory — a
different stack from the one production runs. Source the helper first:

```bash
source scripts/lib/production-common.sh
```

`production_compose` is `docker compose --project-name ssf-backend --env-file
.env --file deploy/production/docker-compose.production.yml`; spell that out in
full if you would rather not source the helper.

## Step 1 — Generate the secrets

Seven values are required. All are declared `:?required`, so the stack refuses
to start without them rather than starting in a broken state.

Generate the four new ones on the production host and write them straight into
the untracked production `.env`:

```bash
# Three role passwords and the database owner's password.
for name in SSF_POSTGRES_PASSWORD SSF_FEEDBACK_APP_PASSWORD SSF_FEEDBACK_MAINTENANCE_PASSWORD SSF_FEEDBACK_READER_PASSWORD; do
  printf '%s=%s\n' "$name" "$(openssl rand -base64 32)" >> .env
done

# The encryption key: exactly 32 bytes, base64-encoded.
printf 'SSF_FEEDBACK_ENCRYPTION_KEY=%s\n' "$(openssl rand -base64 32)" >> .env

# Identifiers, not secrets.
printf 'SSF_POSTGRES_DB=ssf\nSSF_POSTGRES_USER=ssf\n' >> .env

# The fallback tenant for feedback that names no session -- see the note below.
printf 'SSF_DEFAULT_TENANT_ID=%s\n' "<the Studio tenant.id to receive it>" >> .env
```

**A submission is stored under the tenant of the session it names.** Every
admin session is created through the tenant flow, so it carries its tenant, and
the gateway reads it from there. Nothing needs configuring for that.

`SSF_DEFAULT_TENANT_ID` covers only what has no session to take a tenant from:
feedback given from the access-code screen, the tenant login screen or the
admin dashboard, and any legacy session. Set it to the `tenant.id` of the
Studio tenant that should receive that feedback, exactly as Studio issues it.

The Studio read endpoints (Step 9) only return rows whose tenant matches the
verified token issuer's unique Studio login-directory entry. The gateway sets
that trusted tenant scope, and PostgreSQL's row-level policy enforces it for
each read. A value no Studio tenant carries therefore hides that feedback
from every operator, with nothing in any log to say why. Leaving it unset gives
the fallback `default`, which no Studio tenant is called, and does exactly
that. Take the id from Studio, not a legacy token claim or its display
name. Step 9 has a check that catches a mismatch.

`deploy/production/production.env.example` documents all of them with the same
names.

Any output these generators produce is safe to use. The role passwords reach
PostgreSQL as psql variables and reach the gateway in their own environment
variables, never inside a connection URL — `/` and `@` in a URL password break
asyncpg, one loudly and one silently.

### The encryption key has no recovery path

This is the one irreversible decision in this runbook. The key is never derived
and never defaulted: a generated-on-the-fly key would encrypt rows nobody could
read afterwards, so the gateway refuses to start without one.

**If the key is lost or rotated, every row written under the previous key
becomes permanently unreadable.** There is no recovery, no re-encryption path
and no escrow. Back it up wherever this deployment keeps its other irreplaceable
secrets, before continuing. Confirm the backup exists before Step 2 — after the
first submission is stored, losing the key means losing that data.

Verify the key is well-formed before starting anything:

```bash
# Expect: 32
grep '^SSF_FEEDBACK_ENCRYPTION_KEY=' .env | cut -d= -f2- | base64 -d | wc -c
```

## Step 2 — Start the database

The first start creates the volume and runs every migration in
`deploy/postgres/migrations/` in filename order, through
`/docker-entrypoint-initdb.d/apply.sh`:

```bash
production_compose up -d ssf-postgres
production_compose ps ssf-postgres
```

Wait for the health check to report healthy. It probes over TCP
(`pg_isready -h 127.0.0.1`) rather than the unix socket, because during the
first start the image runs a temporary socket-only server while the migrations
execute — a socket probe reports healthy before the roles exist.

Then confirm both migrations ran:

```bash
production_compose logs ssf-postgres | grep 'apply.sh'
```

Expect exactly this, in this order:

```
apply.sh: applying /docker-entrypoint-initdb.d/migrations/001_feedback.sql to ssf
apply.sh: applying /docker-entrypoint-initdb.d/migrations/002_feedback_roles.sql to ssf
apply.sh: applying /docker-entrypoint-initdb.d/migrations/003_feedback_reader.sql to ssf
apply.sh: applying /docker-entrypoint-initdb.d/migrations/004_feedback_dynamic.sql to ssf
apply.sh: done
```

If `002` is missing, the roles do not exist and Step 4 will fail to
authenticate. Do not work around it by connecting as the owner.

## Step 3 — Verify the privilege separation

This is the check that proves tenant isolation is real rather than declared. The
credentials are expanded inside the container, so they stay out of the host's
shell history:

```bash
production_compose exec -T ssf-postgres sh -ec \
  'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc \
   "SELECT rolname, rolsuper, rolbypassrls FROM pg_roles WHERE rolname LIKE '"'"'ssf%'"'"' ORDER BY rolname"'
```

Expect exactly four rows:

```
ssf|t|t
ssf_feedback_app|f|f
ssf_feedback_maintenance|f|t
ssf_feedback_reader|f|f
```

`ssf_feedback_app` and `ssf_feedback_reader` must both show `f|f`. If either
shows `t` in either column, that path can read every tenant's feedback and the
deployment must stop here. `ssf_feedback_reader` showing `f|t` is the specific
failure that makes the Studio endpoints serve one tenant's feedback to another,
and nothing else will report it.

Confirm the request role cannot delete, and that the read role can neither
delete nor update:

```bash
production_compose exec -T ssf-postgres sh -ec \
  'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc \
   "SELECT has_table_privilege('"'"'ssf_feedback_app'"'"', '"'"'feedback'"'"', '"'"'DELETE'"'"')
    UNION ALL
    SELECT has_table_privilege('"'"'ssf_feedback_reader'"'"', '"'"'feedback'"'"', '"'"'DELETE'"'"')
    UNION ALL
    SELECT has_table_privilege('"'"'ssf_feedback_reader'"'"', '"'"'feedback'"'"', '"'"'UPDATE'"'"')"'
```

Expect `f` three times.

## Step 4 — Restart the gateway

The gateway reads both connection strings and both passwords at startup. They
are assembled in the compose file from the values set in Step 1, so nothing
further is needed:

```bash
production_compose up -d api_gateway
production_compose logs api_gateway | grep -i feedback
```

Expect both of these:

```
Feedback persistence ready
Feedback maintenance ready
```

They are reported separately because the two halves connect, fail and recover
independently: either line can appear without the other.

The gateway does not wait for the database to be healthy — a failed migration
must not stop the service that carries every conversation — so on a first
deploy it usually starts before the database is listening and connects on a
later retry. A line reporting one half unavailable is therefore normal for the
first minute or so, and the matching `ready` line should follow within about
that long.

Lines that mean something is actually wrong:

- `Feedback persistence unavailable (<ErrorType>)` repeating past a couple of
  minutes — the database is refusing the connection. The type name is
  deliberate: a connection error carries the DSN, and the DSN carries the
  password, so the message never includes either. `InvalidPasswordError` means
  Step 1 and Step 2 disagree about a password, usually because the volume
  predates the current `.env`.
- `Feedback maintenance unavailable (<ErrorType>)` on its own — submissions are
  being stored, but neither analytics recovery nor twelve-month deletion is
  running. Reported separately from the line above precisely because the two
  fail independently.
- `Feedback persistence disabled: SSF_FEEDBACK_ENCRYPTION_KEY is missing or
  malformed` — the key failed to decode to 32 bytes. The gateway keeps serving
  conversations and answers every submission with a 503; it does not retry,
  because a key does not appear on its own.

## Step 5 — Apply the ClickHouse migration

The analytics half needs ClickHouse migrations `005`, `006` and `007`, in that
order. `006` adds the feedback columns and the `feedback_daily` aggregate; its
view projection also reads `tenant_ref`, a column only `005` creates, so `006`
cannot be applied on its own. `007` gives `feedback_daily` its tenant
dimension, so it needs the aggregate `006` creates. `apply.sh` runs every
migration in filename order, so following the procedure below applies all
three.

**Apply it before setting `SSF_QUALITY_TELEMETRY_MODE=enabled`.** Feedback
events emitted while the columns are missing land with only their envelope
populated, and those rows cannot be repaired afterwards — the attributes never
reached ClickHouse.

Follow the enablement procedure in
[clickhouse-operations.md](clickhouse-operations.md); migrations `005`, `006` and `007`
apply the same way as `002` through `004`. Afterwards `quality_events` has 37
columns, as that runbook's column check expects — `007` adds none, so check it
by its own effect, the `tenant_ref` at the end of `feedback_daily`'s sorting
key.

Feedback rows aggregated before `007` and before the emitter that populates the
attribute carry an empty reference. They stay in the aggregate under an empty
tenant, so every per-tenant reading of `feedback_daily` begins at this
deploy.

## Step 6 — Confirm a real submission is stored

Submit one piece of feedback through the UI, then confirm the row exists and the
free text is not readable in the database:

```bash
production_compose exec -T ssf-postgres sh -ec \
  'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc \
   "SELECT analytics_state, text_answers_ciphertext IS NOT NULL, expires_at::date FROM feedback ORDER BY created_at DESC LIMIT 1"'
```

Expect `delivered|t|<today plus twelve months>`, or `not_applicable` in place of
`delivered` while telemetry is still `disabled`. Both are correct. A form that
does not ask the four bundled questions with their bundled ranges is also
`not_applicable`: the `feedback_submitted` event cannot describe it yet.

`pending` means the row was stored but its analytics event did not go out. That
is recoverable rather than lost: the reconciliation pass retries it within five
minutes. If it is still `pending` after fifteen, see Troubleshooting.

The second column must be `t`. The text is encrypted; there is no supported way
to read it back, and no endpoint or admin page exposes it — see Known Limits.

## Step 7 — Confirm the background passes are running

Reconciliation runs every five minutes and retention every hour. Both expose
metrics:

```bash
production_compose exec -T api_gateway curl -s http://localhost:8000/metrics \
  | grep ssf_feedback
```

Expect `ssf_feedback_reconciliation_total`,
`ssf_feedback_reconciliation_backlog`, `ssf_feedback_retention_deleted_total`,
`ssf_feedback_retention_overdue` and `ssf_feedback_maintenance_failures_total`.
Both gauges should sit at or near zero.

Five alert rules cover these and load with the Prometheus configuration:
`FeedbackReconciliationBacklogGrowing`, `FeedbackReconciliationFailing`,
`FeedbackRetentionNotRunning`, `FeedbackRetentionDeletingNothing` and
`FeedbackMaintenanceJobFailing`.

The two retention rules catch different failures, and neither catches the
other's. `FeedbackRetentionNotRunning` fires on the *absence* of the counter,
because a pass that never runs produces no failures to count.
`FeedbackRetentionDeletingNothing` fires when rows are past expiry and nothing
has been deleted for six hours — the case where the pass runs, reports success
and removes nothing, which is what a maintenance role that lost `BYPASSRLS`
does on every cycle.

Note the reconciliation backlog gauge reports the claimed batch, capped at the
batch limit of 200, so a larger backlog reads as exactly 200 until it drains
below that. The alert only tests the threshold, so it still fires.

## Step 8 — Read the numbers

The **SSF Telemetry** dashboard in Grafana's SSF folder carries the feedback
KPIs: submissions, response rate, NPS with its promoter/passive/detractor
split, the three rating averages, and a per-form-version table that shows the
denominator beside each average.

Two panels need reading carefully, and both say so in their own descriptions:

- **Rating Averages** is exact but reads the silver tier, which keeps 30 days.
  A longer time range truncates silently.
- **Rating Averages (Gold Tier, approximate)** covers thirteen months and is
  approximate by construction: `avgState` has no distinct-by form, so a
  submission re-emitted by the reconciler contributes its ratings twice.
  Measured against ClickHouse 26.3.17 with one re-emission, gold reported 3.5
  where the true average was 3.0. Counts and NPS are built on `uniqExact` and
  stay exact in both tiers.

If the panels are empty after a real submission, check Step 5 first: without
ClickHouse migration `006` the feedback columns do not exist, and the events
land carrying only their envelope.

## Step 9 — Verify the Studio read endpoints

Two authenticated endpoints let Studio read what was submitted:

| Endpoint | Returns |
| --- | --- |
| `GET /api/feedback` | one page of the caller's tenant: numeric answers by question id, the form they answered (audience, source, revision, locale, snapshot), the four legacy ratings when those ids were asked, dates, analytics state, and `has_improvements` — never the text itself |
| `GET /api/feedback/{feedback_id}` | one record including its decrypted text answers (`text_answers` by question id, and `improvements` for `improvementIdeas`) |

Both take the tenant from the verified bearer token issuer and its unique
Studio login-directory entry. The read routes additionally require the
`ssf-user` role. A tenant supplied by the request — query string, header, cookie or body
— is rejected with `400`, so an operator cannot widen their own scope. A record
belonging to another tenant answers `404`, identical to one that does not
exist, so the endpoint cannot be used to discover which ids are real elsewhere.

Confirm the gateway wired the read role:

```bash
production_compose logs api_gateway | grep -i "feedback reading"
```

Expect `Feedback reading ready`. `Feedback reading disabled:
SSF_FEEDBACK_READER_DATABASE_URL is not set` means the endpoints will answer
`503` while submissions keep working — correct for a deployment that has not
granted Studio read access, and a misconfiguration for one that has.

Every read writes a row to `feedback_access_audit`, with `access_scope` of
`list` or `detail`. Reading a record is an audited disclosure; confirm the audit
is actually being written before relying on it:

```bash
production_compose exec -T ssf-postgres sh -ec \
  'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc \
   "SELECT access_scope, count(*) FROM feedback_access_audit GROUP BY access_scope"'
```

A refused read writes nothing: nothing was disclosed, and an audit row for an
id the caller cannot read would let anyone fill the table with ids they guessed.

### Studio feedback results

Open **Applications → Smart Speech Flow → Feedback results**. Assign
`ssf.feedback.review` to the tenant role that should see submissions and
reconcile its SSF Keycloak permission projection. Users need an updated login
token after a permission change. Studio uses the existing SSF gateway origin
and user token exchange configured for SSF recording administration.

The Studio endpoints are `GET /api/admin/feedback/review/report` and
`GET /api/admin/feedback/review/{feedback_id}`. The report reads the retained
PostgreSQL records, including rows whose analytics delivery failed. It filters
by the stored questionnaire locale and treats an absent locale as a distinct
filter option.

For German translations, set `SSF_TEXT_TRANSLATION_ENABLED=1` on both
the translation and gateway containers. Configure the same
`SSF_TEXT_TRANSLATION_INTERNAL_TOKEN` on both. The gateway activity endpoint
must be enabled so the strict translator can check request cancellation.
Feedback uses the languages available to the installed model and does not
require the public laboratory API key. Verify with a synthetic
foreign-language submission that Studio shows the German translation
immediately below the original. Check the same record
with a tenant lacking access, and verify that no text is returned. If the
translator cannot detect the language or return German, Studio shows the
original and a retry action.

**Confirm every stored tenant is one an operator can actually read.** This
is the check Step 1 refers to, and the failure it catches is silent: stored
rows that no token can ever reach. List the tenants the rows were written
under:

```bash
production_compose exec -T ssf-postgres sh -ec \
  'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc \
   "SELECT tenant_id, count(*) FROM feedback GROUP BY tenant_id"'
```

Expect one row per tenant that has collected feedback, each `tenant_id`
byte-for-byte a Studio `tenant.id`. Rows under a session's tenant are correct
by construction. A row reading `default`, or any value no Studio tenant
carries, is sessionless feedback stored under a wrong `SSF_DEFAULT_TENANT_ID`:
correct it in `.env` and restart `api_gateway`. The rows already written can be
re-attributed with an `UPDATE` on `tenant_id` as the owner, restricted to that
exact wrong value — every one of them was written by the fallback setting, so
there is no ambiguity about whose they are.

## Upgrading an existing volume

`apply.sh` runs by itself only when the volume is first created. On a host whose
feedback store already exists, a new migration is applied by hand, and
migration `004` needs care: it replaces the four rating columns and
`improvements_ciphertext` with answers by question id, dropping the old
columns. There is no way back except the dump taken first, and a gateway from
before `004` answers `503` on every feedback request against the new schema
(conversations are unaffected).

Build and pin the new gateway image **before** starting, so the last step
follows within minutes. If the deployment also applies ClickHouse `008`, it
goes between steps 3 and 4 below, as
[clickhouse-operations.md](clickhouse-operations.md) orders it; feedback answers
`503` for those minutes.

1. Update the checkout, so the container sees `004` (the migrations directory is
   bind-mounted, not copied):

   ```bash
   ls deploy/postgres/migrations/
   ```

   Expect `001_feedback.sql` through `004_feedback_dynamic.sql`.

2. Dump the feedback database. `004` drops columns, so this is the only way
   back (see "Going back to before `004`" below):

   ```bash
   set -o pipefail
   mkdir -p backups/manual
   dump="backups/manual/ssf-postgres-before-004-$(date -u +%Y%m%dT%H%M%SZ).sql.gz"
   production_compose exec -T ssf-postgres sh -ec \
     'exec pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
     | gzip -c > "$dump"
   gzip -t "$dump" && ls -l "$dump"
   zcat "$dump" | grep -c '^CREATE TABLE public.feedback '
   ```

   Expect no error, a file of more than a few kilobytes, and `1`. Without
   `pipefail` a failed dump still leaves a valid, empty archive. The dump is
   restorable only together with `SSF_FEEDBACK_ENCRYPTION_KEY` (see Backups).

3. Apply the migrations:

   ```bash
   production_compose exec -T ssf-postgres /docker-entrypoint-initdb.d/apply.sh
   ```

   Every migration is re-run, and each one skips what already exists. psql
   also prints its command tags (`CREATE TABLE`, `ALTER TABLE`, `GRANT`, `DO`)
   and `NOTICE: relation "…" already exists, skipping` lines; the `apply.sh:`
   lines must read exactly:

   ```
   apply.sh: applying /docker-entrypoint-initdb.d/migrations/001_feedback.sql to ssf
   apply.sh: applying /docker-entrypoint-initdb.d/migrations/002_feedback_roles.sql to ssf
   apply.sh: applying /docker-entrypoint-initdb.d/migrations/003_feedback_reader.sql to ssf
   apply.sh: applying /docker-entrypoint-initdb.d/migrations/004_feedback_dynamic.sql to ssf
   apply.sh: done
   ```

   An `ERROR` line stops the script before `done`. Stop there, read the
   error, and do not replace the gateway; the dump from step 2 is the way back.
   Otherwise confirm the conversion:

   ```bash
   production_compose exec -T ssf-postgres sh -ec \
     'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc \
      "SELECT column_name FROM information_schema.columns WHERE table_name = '"'"'feedback'"'"' AND column_name IN ('"'"'numeric_answers'"'"', '"'"'form_snapshot'"'"', '"'"'audience'"'"', '"'"'translation_quality'"'"', '"'"'improvements_ciphertext'"'"') ORDER BY column_name"'
   ```

   Expect `audience`, `form_snapshot` and `numeric_answers`, and neither old
   column. Then re-run Step 3's privilege checks: `004` grants nothing, so they
   must read exactly as before.

4. Replace the gateway straight away, every replica at once:

   ```bash
   production_compose up -d api_gateway
   production_compose logs api_gateway | grep -i feedback
   ```

   Expect `Feedback persistence ready` and `Feedback maintenance ready`, as in
   Step 4. Then submit one piece of feedback and run Step 6.

**Going back to before `004`.** Only with the dump from step 2, and only
together with a gateway image from before `004`: pin and start that image
first, then replace the schema with the dump. Feedback stored after `004` is
lost.

```bash
production_compose exec -T ssf-postgres sh -ec \
  'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -qc "DROP TABLE feedback, feedback_access_audit, feedback_deletion_audit CASCADE"'
zcat "$dump" | production_compose exec -T ssf-postgres sh -ec \
  'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -q'
```

The dump holds the tables, their row-level security policy and their grants;
the roles live outside the database and are untouched. psql echoes a few
`set_config` and `setval` results while it restores; anything starting with
`ERROR` stops it. Then re-run Step 3's privilege checks and expect
`translation_quality` back in place of `numeric_answers`.

## Backups

`scripts/backup-production.sh` already includes `ssf-postgres.sql.gz` and runs
`pg_dump` as the owner. No change is needed, but verify the dump appears after
the first scheduled run. A backup is a directory with a `latest` symlink beside
it, not an archive:

```bash
ls -l backups/daily/latest/ssf-postgres.sql.gz
```

If the file is absent, check the backup's stderr for
`ssf-postgres is not running`. The script skips this one dump when the service
is not up, rather than aborting and taking the Keycloak, Redis and ClickHouse
backups down with it — but a skip on a host where the service *should* be
running means twelve months of feedback is going unbacked-up.

The dump is only half of what a restore needs: **the encryption key is the
other half**, and a backup taken without it restores unreadable rows.

## Rollback

The feedback store is additive: nothing else reads it, and no other service
changes behaviour when it stops. Rolling back means taking the database out of
service, not undoing a migration.

`SSF_FEEDBACK_DATABASE_URL` is assembled in the tracked compose file, so it
cannot be unset from `.env` and must not be edited on the host. Stop the
database instead:

```bash
# Submissions answer a retryable 503; conversations are unaffected.
production_compose stop ssf-postgres
```

The gateway keeps running, retries in the background, and reconnects by itself
when the database comes back — no gateway restart is needed in either
direction. Leave the variables in `.env`: removing them breaks every
`production_compose` command on the host, including the backups for every other
service.

Rolling the gateway back past migration `004` is the one exception to
"additive". `004` replaces the four rating columns and `improvements_ciphertext`
with answers by question id, converting existing rows in place, so an older
gateway's feedback statements fail against it: submissions and reads answer
`503`, reconciliation reports itself unavailable, and retention keeps running.
Conversations are unaffected. Feedback written after `004` does not survive a
schema rollback.

Leave the volume in place. Removing the volume destroys every
stored submission, and the twelve-month retention promise made to the people who
submitted them is a commitment to hold the data, not a licence to discard it
early.

## Troubleshooting

**A submission stays `pending` for more than fifteen minutes.** The reconciler
is not draining. Check `ssf_feedback_maintenance_failures_total{job="reconciliation"}`
and the gateway log for `Feedback maintenance pass failed`. The most likely
cause is that `SSF_FEEDBACK_MAINTENANCE_DATABASE_URL` is unset, in which case
the startup log says `Feedback maintenance disabled` and both passes are
skipped while submissions keep working.

**Stopping submissions without stopping retention.** Unsetting
`SSF_FEEDBACK_DATABASE_URL` turns off `POST /api/feedback` and leaves both
background passes running, so rows already stored are still deleted at their
twelve-month expiry. The two halves are wired independently on purpose: the
notice promises that deletion in ten languages, and no code path should be able
to stop enforcing it as a side effect of switching submission off.

**Retention never deletes anything.** Expected on a deployment younger than
twelve months — nothing has expired yet. `ssf_feedback_retention_deleted_total`
exists and stays at zero; the pass is running.

**Two replicas and a pass seems to skip.** By design, and true of both passes.
Each takes an advisory lock so only one replica works per cycle; the others
record a skip, which is not a failure and is not counted as one. Without it the
reconciler would re-emit every pending row once per replica, and while
ClickHouse deduplicates the counts on `event_id`, the rating averages would
skew by a factor scaling with replica count.

**`permission denied for table feedback`.** Something is connecting as the wrong
role. Check which DSN the failing path uses; the request path and the background
passes are not interchangeable.

## Known limits

These are properties of the design, not defects to report:

- **SSF client feedback is submission-only.** Review individual answers from
  the authorized Studio page or through the authenticated SSF read endpoints.
- **Rating averages are not retry-safe.** ClickHouse `avgState` has no
  distinct-by form, so a re-emitted submission contributes twice to the gold
  table's rating averages. Counts and rates stay exact. Read averages from
  silver's thirty days when exactness matters.
- **`delivered` means accepted, not received.** The analytics event is marked
  delivered once the OTLP batch processor takes it; the export happens later on
  a worker thread and its result never returns. During a Collector outage rows
  are marked delivered and the events are lost, so the reconciler sees no
  backlog — the one outage it was built for is the one it cannot detect. Watch
  `QualityTelemetryCollectorDown` for that case instead.
- **Backups outlive the retention promise.** Feedback is deleted from the
  database at twelve months, but monthly backups are kept for twelve more, so a
  deleted submission can persist in backup storage for up to about twenty-four
  months. Restoring an old backup restores deleted feedback; the next retention
  pass removes it again within the hour. If the twelve-month figure in the
  submission notice has to hold for backups too, the backup retention needs
  shortening — that is a decision for the privacy owner, not a code change.
- **Feedback cannot be withdrawn on request.** The submission notice offers a
  withdrawal route through staff, and no procedure implements it: there is no
  lookup by person or session, and `feedback_deletion_audit.reason` only ever
  records `retention_expiry`. Deletion happens on the twelve-month schedule
  alone. A GDPR erasure request arriving before then cannot currently be
  served.
- **The endpoint is open.** Submission needs no authentication, by the same
  design as the rest of the customer flow, and is bounded only by the global
  per-client rate limit. Anyone who can reach the gateway can add rows that are
  kept for a year.
- **Sessionless feedback has no tenant of its own.** A submission is stored
  under its session's tenant, and the read endpoints show each tenant's
  operators their own citizens' feedback and nobody else's. Feedback that names
  no session — from the access-code screen, the tenant login screen or the
  admin dashboard — has no session to take a tenant from. It is stored under
  `SSF_DEFAULT_TENANT_ID`, so that one tenant's operators see all of it, from
  every tenant. The submit endpoint is anonymous by design, so there is no
  token to take a tenant from either.
- **Feedback for a conversation that has ended is accepted for 30 minutes.**
  The feedback button stays in the ended-conversation screen's header, which is
  exactly where it is most likely to be used. Within the window the submission
  is stored under that conversation's own tenant; past it the form answers
  `404 The session is not known`, as it does for an id no session ever had.
  `SSF_FEEDBACK_GRACE_MINUTES` changes the window and needs an `api_gateway`
  restart; `0` turns it off, and an unusable value falls back to 30 rather
  than stopping the gateway. Termination still revokes the join link either way, so an ended
  conversation can be neither rejoined nor observed (#324).
