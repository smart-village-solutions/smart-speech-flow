# Design

## Delivery

Land the additive SSF read contract first, then consume it in the Studio SSF plugin. Keep the existing list pagination and detail response contracts compatible with their current callers. Studio uses the existing SSF gateway token exchange bound to the authenticated tenant session. The transport allowlists the feedback report and detail paths and checks the review permission before and after the exchange. SSF checks the same permission on the verified bearer, derives tenant identity from its issuer, and attributes the audit to its subject.

## Report and navigation

Use the existing application group. Give feedback review its own tenant action and keep questionnaire editing on its existing route and access rules. The starting period is the last 30 days. Encode the date and questionnaire-language filters in the list route and retain them when opening and leaving a detail. Distinguish all languages from submissions whose stored locale is null. Keep list, totals, rating distributions and language counts in the same tenant and date scope. Calculate ratings from all eligible matches before pagination, show the answer count per rating, and group ratings only when question identity and scale are compatible. Language filtering uses the stored questionnaire locale. It never uses detected free-text language or conversation languages.

## Detail and translation

Load a single record through the audited detail path. Use the saved questionnaire snapshot for labels and ranges and support the stored legacy answer model. Preserve the submitted text and its writing direction. Render German underneath foreign-language free text. For an answer already in German, show the original once and identify it as German. Use language detection for legacy or ambiguous text where the installation can determine it, including cases where the text and questionnaire languages differ. Keep translation inside the SSF installation. Use a separate status for translation failures so a failing model does not mask an otherwise available answer. Retain the original on failure and allow retry. Keep derived translations out of the database, shared caches, logs, telemetry and external translation providers. No translation requests originate from the list or aggregate views.

## Evidence

Verify tenant isolation and permission enforcement through Studio and direct Gateway calls. Verify audit identity and confirm that lists and aggregates disclose no original or translated text. Use synthetic submissions across tenants, dates, languages, revisions and more than one page. Verify translations for German, an Arabic right-to-left answer and an answer whose text language differs from the questionnaire locale. Verify the supported missing-language, unavailable-translation, empty and expired-record states. Exercise the Studio overview and filtered detail on desktop and a narrow viewport.
