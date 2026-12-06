# SSF and KasselDIALOG in SVA Studio

Inventory as of **2 December 2026**. KasselDIALOG uses SVA Studio to administer its installation, tenants, staff access, content and recording rules. The SSF application conducts conversations and enforces the resulting rules. Other Studio installations can also send editorial content to SSF for translation. [Studio source snapshot][studio-rev] · [SSF source snapshot][ssf-rev]

**Decisions after the inventory (3 December).** The field lists and function checks below describe the reviewed revision. The guest explanation and Mode 3 button labels will stay editable. SSF needs to display the explanation at entry and identify the screen where a participant actually decides about a quality session. The legacy recovery selector, tenant branding icon and verification checkbox are scheduled for removal from Studio. The verification flag is still required by the v2 recording policy. [Guest explanation](https://github.com/smart-village-solutions/smart-speech-flow/issues/762) · [Mode 3 labels](https://github.com/smart-village-solutions/smart-speech-flow/issues/763) · [Recovery selector](https://github.com/smart-village-solutions/smart-speech-flow/issues/761) · [Tenant icon](https://github.com/smart-village-solutions/smart-speech-flow/issues/764) · [Verification checkbox](https://github.com/smart-village-solutions/smart-speech-flow/issues/767)

## What is visible in Kassel

| Entry point | Observation on 2 December |
| --- | --- |
| [Studio installation][public-root] and [Smart City Kassel tenant][public-tenant] | Both public home pages returned HTTP 200 with **KasselDIALOG** as the document title and main heading. The [SSF conversation application][public-ssf] returned HTTP 200 with the same title. |
| [SSF login selection][public-dir] | The public directory returned **Smart City Kassel** (`tenant-kassel`) and **Smart City Labor** (`smart-city-labor`), each with its own Studio URL. This is the list offered for login. The registry can also contain unpublished tenants. |
| [Public installation content][public-content] | The response contained a content revision, logo and icon, legal links, locale, start and login texts, and the installation feedback form. The logo alternative text was “Logo KasselDIALOG”. |
| [Conversation language catalogue][public-lang] | The catalogue returned 20 language entries including German. Each tenant configures the guest languages it offers. The [editorial text API catalogue][api-lang] requires its own API key and returned 401 to an anonymous read. |

The observations above used public reads. The ten protected pages below were verified against the Studio route catalogue, permissions and implementation. Dated authenticated checks and outstanding acceptance work appear at the end.

## The ten SSF administration pages

The names in the first column are the German labels in the Kassel interface. Links open the relevant installation or tenant page. The installation administrator needs the platform role `instance_registry_admin`. On tenant configuration pages, `ssf.configuration.tenant.read` grants viewing and `ssf.configuration.tenant.manage` enables editing. Key management and access transfers have their own rules. [Route and access declarations][routes] · [Permission assignments][iam] · [Studio page catalogue][page-catalog]

| Studio page | What someone can do there |
| --- | --- |
| [Installationsübersicht](https://studio.dialog.kassel.de/plugins/ssf/system/overview) | Inspect saved installation settings and the tenant template, including locale, logo, staff and guest languages, and recording retention. Open the appropriate editor. |
| [Standardkonfiguration](https://studio.dialog.kassel.de/plugins/ssf/system/default-configuration) | Set template languages, guest-language names and icons, recording behaviour, retention, technical defaults and local passphrase-file policy. Adding a guest language also collects the initial explanation and feedback wording. Each tenant activates recording separately. |
| [Standardinhalte](https://studio.dialog.kassel.de/plugins/ssf/system/default-content) | Set the installation logo and icon with alternative text, imprint, privacy and optional accessibility links, locale, start-page labels, login introduction and public feedback form. The tenant-template tab supplies reusable branding, staff and guest copy, recording and legal wording, and forms. |
| [Übersicht](https://smartcity.dialog.kassel.de/plugins/ssf/overview) | Review the tenant’s saved appearance, offered languages, configured recording flag, effective retention and feedback forms. Jump to the four editors. Operational readiness is checked separately. |
| [Erscheinungsbild und Inhalte](https://smartcity.dialog.kassel.de/plugins/ssf/appearance) | Override or inherit logo and icon. Edit the staff dashboard heading, explanation, call to action, load-indicator labels, new-conversation copy and the guest explanation for each language. |
| [Sprachen](https://smartcity.dialog.kassel.de/plugins/ssf/languages) | Select the staff language and enable or disable template guest languages. Edit guest-language display names, native names and icons. Studio takes new choices from SSF’s catalogue. Existing texts remain editable during a catalogue outage. |
| [Aufzeichnungen](https://smartcity.dialog.kassel.de/plugins/ssf/recordings) | Enable recording for the tenant, set or inherit retention, and configure legal basis, signature, identity check, translation verification, recovery mode, timestamp authority and audit retention. Manage local passphrase-file permission, consent and resume wording, source language, version and legal translations. |
| [Feedback](https://smartcity.dialog.kassel.de/plugins/ssf/feedback) | Edit the staff and per-language guest forms. Existing controls cover translation quality, performance, usability, recommendation and improvement ideas. Editors handle headings, prompts, required flags, scale labels, free-text limits, notices and button text. SSF receives the responses. |
| [Organisationsschlüssel](https://smartcity.dialog.kassel.de/plugins/ssf/organisation-keys) | With tenant management permission, view active and historical public key versions, prepare a replacement, export the locally generated private key as JSON or print it, confirm custody and activate it by proving possession. An unfinished preparation can be abandoned. |
| [Zugänge verwalten](https://smartcity.dialog.kassel.de/plugins/ssf/access-transfers) | With an explicit transfer grant, choose a source person, recordings and recipient. Enter the reason, review the exact selection and key versions, confirm with the matching organisation key and retain the transfer receipt. Earlier recordings can require the corresponding historical key. |

**Editing and inheritance.** The installation template supplies defaults. A tenant can override supported fields and reset them to inheritance. Saving checks the loaded revision to protect concurrent edits. Switching tabs or languages retains the draft. Changing a locale selects content in that language. Legal translations and guest-language membership are maintained independently. [Field ownership and saving][fields] · [Language catalogue][lang-loader] · [Feedback controls][forms]

**Recording policy.** Recording requires explicit tenant enablement and a complete policy. Retention resolves from tenant override to installation default to 720 hours (30 days), with a maximum of 8,760 hours (365 days). Audit retention must cover recording retention. Local passphrase files default to disabled. The older conversation-storage switch is retired. SSF consumes separate documentation consent, guest and staff release for each recording section, and waiting, running, stopped and renewed-release messages. Studio also holds quality-session wording for a separate mode. Legal approval, configured wording and activation have separate evidence. [Policy resolver][policy] · [SSF wording and participant flow][legal]

## Activities using shared Studio functions

| Responsible party and entry point | SSF or KasselDIALOG activity |
| --- | --- |
| Platform administrator · `/admin/instances` | Create the Studio instance and initial tenant administrator. Maintain tenant identity, display name, host and realm, assign the optional SSF module, inspect provisioning state and audit, and retry failed provisioning. The registry also exposes suspension, archival and confirmed deletion of an archived instance. The current manifest calls for explicit assignment. Earlier designs assumed automatic activation. [Instance registry][registry] · [Plugin manifest][manifest] · [Kassel provisioning][ingress] |
| Tenant administrator · `/admin/users`, `/admin/roles`, `/admin/groups`, `/admin/organizations` | Create and maintain accounts, assign roles and groups, manage organisational membership and effective grants, and block or deactivate accounts. Maintain competence languages for reviewers independently of their UI language. Studio projects the appropriate tenant identity, roles, permissions and languages into Keycloak and reconciles subsequent changes. [Host navigation][host-pages] · [Account creation][create] · [Projection][projection] · [Directory eligibility][people] |
| Platform and tenant administrators · `/admin/templates`, `/admin/users/invitation-template`, user creation and resend | Maintain server defaults and tenant email templates, choose the purpose/destination for new invitations, and reissue them. The SSF purpose returns the recipient to the SSF login. Initial and reissued invitations include email verification and password setup in current Studio code. Previously issued links carry their original actions. [Template ownership][mail] · [SSF destination][p1772] · [Email verification][p2406] |
| Authorised administrator · `/admin/users/authentication-policy` | Set optional or required MFA for ordinary tenant login and compare the requested and applied mode. Keycloak handles each user’s enrolment. Recording-key and transfer operations use a valid authorised session under that policy. The November change superseded a separate demand for fresh MFA on each sensitive action. [MFA editor][mfa] · [Recording integration verification][key-journey] |
| Tenant role administrator · SSF permission catalogue | Grant configuration read/manage plus six recording capabilities covering requests, reviews, sworn reviews, supervision, recovery custody and access transfers. The tenant `system_admin` baseline includes the registered SSF permissions except transfer, which requires an explicit assignment. Reading a recording also depends on the applicable key grants. [Current grant rules][iam] · [Permission IDs][grants] · [Key protocol][key-ops] |
| Staff and guests · SSF login, account and organisation navigation | An active regular account in an admitted tenant realm can conduct an ordinary conversation. Studio supplies the login directory and canonical tenant URL. Ordinary conversation access follows the admitted realm. Privileged actions have additional permission checks. SSF offers its organisation-management link to a signed-in user with matching tenant and management permission. Guests join a limited SSF session. Personal recording keys, conversation history and review tasks belong to SSF. [Two-realm acceptance][sept-live] · [Navigation check][nav-back] · [Dashboard and key verification][key-journey] |
| Authorised Studio users · account, legal texts, IAM/privacy and monitoring | The host supplies self-service account and privacy pages, administrative privacy cases, Studio legal-text administration and technical monitoring according to access. The SSF recording editor owns the participant wording. Kassel branding suppresses generic content, App, interfaces and modules navigation. The named SSF distribution omits the general media library, while SSF logo and icon fields accept URLs. [Host navigation][host-pages] · [IAM/privacy guide][gov] · [Kassel branding][branding] · [Media distribution change][p2150] |

## Integration and operations

| Direction or owner | Activity and observable outcome |
| --- | --- |
| SSF reads Studio for login | The installation-scoped V1 login directory returns active, login-ready tenants with ID, display name, realm and Studio URL. The SSF client uses the published realm to start browser login. Publication requires confirmed plugin, identity and login readiness. [Directory contract][directory] |
| SSF reads Studio for public and tenant content | V2 installation content supplies the pre-login screens. V2 tenant runtime configuration supplies the effective content, guest-language choices and recording policy for the bound tenant. SSF checks tenant identity, caches display content and can use bundled wording and branding according to its fallback rules. Studio still exposes a V1 compatibility runtime reader. [Runtime contracts][runtime-consumer] · [V1 reader][runtime-v1] · [Browser delivery][browser-content] · [Installation branding][ssf-brand] |
| SSF reads Studio for authorised people | The V2 recording directory enumerates eligible subjects with current permissions, competence languages, display labels and sworn status. A committed revocation changes the next directory read. Already issued access tokens can retain their claims until expiry. [Recording directory][people] · [Production contract test][nov-live] |
| Studio calls SSF | The content editor fetches the supported conversation languages. For organisation keys and access transfers Studio forwards the initiating user’s authority to the Gateway via same-realm token exchange. Private organisation keys stay local to the browser. A separately configured service client supports tenant-bound SSF session revocation during reconciliation. [Catalogue reader][lang-loader] · [Gateway boundary][recording-forward] · [Optional revocation client][p2233] |
| Kassel operator | The standalone deployment has a Studio root, tenant hosts, a shared Keycloak service, a dedicated provisioner and tenant-scoped plugin storage in a separate PostgreSQL database. The provisioning workflow coordinates registry, realm and clients, plugin readiness, tenant router, TLS and login redirect. Operators can inspect failed stages, correlate parent and child runs, and retry recoverable provisioning. The standalone release uses a verified SSF image digest for app and provisioner, with backups, restore checks and coordinated rollout. [Kassel hosts and runbook][standalone] · [Provisioning stages][ingress] · [Image workflow][build] |
| Studio translation administrator and editor | In eligible Studio installations, configure a tenant SSF translation interface, store credentials, test the connection, discover and select target languages. Studio can use SSF for fixed app-text catalogues and dynamic editorial content, including news and static content. An eligible DeepL configuration covers other locales. Jobs retain their chosen provider and revision, protect placeholders and HTML, and handle rate limits. Magdeburg staging uses Havelland in the documented pilot. Portuguese and simplified Chinese have a separate Havelland API check. Kassel’s SSF sidebar has its own narrower navigation. [Interface implementation][interface] · [Provider selection][p2309] · [Language evidence][p2402] · [Rate-limit handling][p2403] |

SSF runs speech recognition, conversation translation, speech synthesis, participant consent, recording, archive access, signed reviews and feedback collection. Studio supplies settings, identities and grants for those processes. The reviewed plugin has no operator page for listening to archives, reading submitted feedback or displaying conversation minutes. SSF has a tenant-authorised feedback read API. ClickHouse reporting, cost/capacity reports and cross-tenant support access appear in the Studio target architecture as later work. [Registered pages][routes] · [Control-plane scope][scope] · [SSF feedback access][f318] · [Recording verification][key-journey]

## User stories in SVA Studio

The [Studio user story catalogue](../guides/sva-studio-ssf-user-stories.md) groups the work by the outcomes people seek, from offering a guest language to handing over selected recordings. It identifies gaps between existing controls and complete tasks. The [function checks](../guides/sva-studio-ssf-function-checks.md) map the implemented SSF and shared Studio activities to those stories and retain the acceptance criteria for each operation.

## Delivery history and remaining evidence

| Period | Delivery or acceptance evidence |
| --- | --- |
| September 2026 | Studio introduced tenant-bound runtime configuration, Keycloak clients and IAM projection, login discovery, Kassel ingress and synchronous account creation. On 28 September the protected two-realm browser check completed ordinary conversation creation, use and termination with tenant isolation. [Runtime foundation][p1257] · [Login directory][p1312] · [Kassel provisioning][p1352] · [Account creation][p1476] · [Live acceptance][sept-live] |
| October | SSF-targeted invitations, V2 installation and tenant content, editor integration and language catalogue landed. The recording legal-text change added independent consent and release wording. [Invitations][p1772] · [Content V2][p1777] · [Languages][p1786] · [Legal wording][p2011] |
| 2–18 November | Studio added the recording policy, directory and tenant MFA. On 3 November the Kassel deployment’s synthetic laboratory tenant supplied real V2 responses accepted by the SSF parsers. Recording was disabled in that test. The editor reorganisation introduced eight pages and the subsequent organisation-key and transfer work brought the total to ten. [Recording administration][p2041] · [Live contract check][nov-live] · [Claims confirmation][nov-claims] · [Eight-page reorganisation][p2149] · [Key and transfer pages][p2230] |
| 27–30 November | Studio integrated the SSF text provider, expanded language support and refined throttling. The KasselDIALOG spelling correction landed on 30 November. Shared invitation email verification merged later that day and was tested with an isolated Keycloak/SMTP setup. The current public branding is confirmed above. [Translation pilot][p2302] · [Translation provider][p2309] · [Branding][p2401] · [Invitation test][p2406] |

| Open activity | What the available evidence establishes |
| --- | --- |
| Recording release with real data | The Studio policy and live laboratory contract are evidenced. The recording epic and go-live issue remain open. The key journey covers setup, replacement, historical transfer, receipt and permission denial. The continuous two-tenant journey through archive viewing, signed review completion and revocation remains open in SSF task 6.3. [Studio recording tracker][i2361] · [Journey and its test limits][key-journey] · [Task 6.3][acceptance] · [Recording epic][f611] · [Go-live][f620] |
| Kassel legal wording | The SSF guide records a parsed, imported German draft. Studio tracking still calls for target readback, tenant isolation, unchanged storage policy and evidence of the wording displayed by SSF. Final approval for live use remains unverified. [Consumer evidence][legal] · [Studio tracker][i2363] |
| Invitations, account creation and tenant lifecycle | Shared code covers creation and resend. The SSF invitation tracker still asks for the final landing page through a real invitation. Account, IAM and lifecycle trackers retain staging, revision, suspension/reactivation and audit checks alongside merged work. [Invitation tracking][i1771] · [Account creation][i2390] · [IAM projection][i2358] · [Tenant administration][i2364] · [Generic lifecycle][i2359] |
| Provisioning and standalone operations | Controlled router migration, recovery after interruption and operational readiness evidence remain tracked. Additional items cover final probe classification, pre-start validation, queue-compatible runbooks, host diagnostics, directory scaling and operator identity drift checks. The build tracker retains release evidence separately from the existence of the manual build. [Ingress][i2372] · [Final probe][i1354] · [Pre-start validation][i1323] · [Queue/runbook][i1330] · [Directory scaling][i1342] · [Identity drift][i1293] · [Build tracking][i1534] · [Root-host diagnostics][i1299] · [Standalone documentation][i1317] · [Additional installations][i1300] |
| Runtime and content follow-up | V2 pages and endpoints exist on main. Open items concern revision diagnostics, validation and language invariants, V1 fallback terminology and historical V2 checklist reconciliation. Repeated retry logging is tracked on the SSF side. [Runtime API][i2360] · [Editor][i2362] · [Revision diagnostics][i1248] · [V1 fallback][i1555] · [Endpoint terminology][i1296] · [V2 tracker][i1775] · [Retry logging][f464] |
| Translation pilot | API-level samples and implementation tests exist. The reviewed pilot records still call for representative concurrent load and end-to-end staging jobs for news and static content, the saved interface, and a DeepL-only locale. Translation-provider activation in the Kassel tenant remains unverified. [Pilot checklist][pilot-tasks] · [Studio provider acceptance][p2309] · [Havelland API evidence][p2402] |

**Coverage.** This inventory covers the registered SSF pages, shared Studio routes used for SSF, both directions of integration, the Kassel standalone profile and associated delivery records. It uses both repositories’ main snapshots, scoped GitHub issue and PR searches, and public Kassel reads on the inventory date. Repository links identify implemented behaviour. Dated acceptance records identify the environment and journey that were exercised. Authenticated administration and production writes were outside the live checks performed for this inventory.

[studio-rev]: https://github.com/smart-village-solutions/sva-studio/commit/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d
[ssf-rev]: https://github.com/smart-village-solutions/smart-speech-flow/commit/bcdeb2bd9f2d8ace55935452286a760b376a762e
[public-root]: https://studio.dialog.kassel.de/
[public-tenant]: https://smartcity.dialog.kassel.de/
[public-ssf]: https://dialog.kassel.de/
[public-dir]: https://api.dialog.kassel.de/api/login/tenants
[public-content]: https://api.dialog.kassel.de/api/content/installation
[public-lang]: https://api.dialog.kassel.de/api/languages/supported
[api-lang]: https://api.dialog.kassel.de/api/v1/languages
[routes]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/descriptor.ts
[iam]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/descriptor-access.ts
[page-catalog]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/user-documentation/page-catalog.json
[fields]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/development/ssf-v2-inhaltsverwaltung-ui.md
[lang-loader]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/server/content-v2-admin-languages.ts
[forms]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-feedback-fields.tsx
[policy]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/content-v2-recording.ts
[legal]: ../guides/studio-recording-legal-texts.md
[registry]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/admin/instances/-instances-page.tsx
[manifest]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/plugin.manifest.json
[ingress]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/adr/ADR-062-kasseler-mandanten-provisionierung-mit-traefik-file-provider.md
[host-pages]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/components/sidebar-system-items.tsx
[create]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/account-create.ts
[projection]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/authorization-projection.ts
[people]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/api/ssf-recording-directory-v2.md
[mail]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/user-documentation/starterpaket/dossiers/08-instanzen-und-rechtstexte.md
[p1772]: https://github.com/smart-village-solutions/sva-studio/pull/1772
[p2406]: https://github.com/smart-village-solutions/sva-studio/pull/2406
[mfa]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/admin/users/-login-mfa-page.tsx
[key-journey]: ../meeting-notes/2026-11-18-dashboard-key-management-verification.md
[grants]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/recording-permissions.ts
[key-ops]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/organisation-key-contracts.ts
[sept-live]: https://github.com/smart-village-solutions/sva-studio/issues/1350#issuecomment-5864904927
[nav-back]: ../../services/frontend/src/app/auth/keycloak.ts
[gov]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/user-documentation/starterpaket/dossiers/10-iam-und-datenschutzfaelle.md
[branding]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/lib/studio-branding.ts
[p2150]: https://github.com/smart-village-solutions/sva-studio/pull/2150
[directory]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/api/ssf-admin-login-mandanten-v1.md
[runtime-consumer]: ../../openspec/specs/studio-runtime-integration/spec.md
[runtime-v1]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/api/ssf-studio-runtime-configuration-contract-v1.en.md
[browser-content]: ../../openspec/specs/studio-content-delivery/spec.md
[ssf-brand]: ../operations/runbooks/production-installation-configuration.md
[nov-live]: https://github.com/smart-village-solutions/smart-speech-flow/issues/612#issuecomment-6598080178
[recording-forward]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/auth-runtime/src/ssf-recording-gateway.ts
[p2233]: https://github.com/smart-village-solutions/sva-studio/pull/2233
[standalone]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/operations/ssf-standalone-hosts.md
[build]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/.github/workflows/build-ssf.yml
[interface]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/lib/instance-interface-ssf-record.server.ts
[p2309]: https://github.com/smart-village-solutions/sva-studio/pull/2309
[p2402]: https://github.com/smart-village-solutions/sva-studio/pull/2402
[p2403]: https://github.com/smart-village-solutions/sva-studio/pull/2403
[scope]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/architecture/ssf-studio-control-plane-zielbild.md
[f318]: https://github.com/smart-village-solutions/smart-speech-flow/issues/318
[p1257]: https://github.com/smart-village-solutions/sva-studio/pull/1257
[p1312]: https://github.com/smart-village-solutions/sva-studio/pull/1312
[p1352]: https://github.com/smart-village-solutions/sva-studio/pull/1352
[p1476]: https://github.com/smart-village-solutions/sva-studio/pull/1476
[p1777]: https://github.com/smart-village-solutions/sva-studio/pull/1777
[p1786]: https://github.com/smart-village-solutions/sva-studio/pull/1786
[p2011]: https://github.com/smart-village-solutions/sva-studio/pull/2011
[p2041]: https://github.com/smart-village-solutions/sva-studio/pull/2041
[nov-claims]: https://github.com/smart-village-solutions/smart-speech-flow/issues/612#issuecomment-6598121233
[p2149]: https://github.com/smart-village-solutions/sva-studio/pull/2149
[p2230]: https://github.com/smart-village-solutions/sva-studio/pull/2230
[p2302]: https://github.com/smart-village-solutions/sva-studio/pull/2302
[p2401]: https://github.com/smart-village-solutions/sva-studio/pull/2401
[i2361]: https://github.com/smart-village-solutions/sva-studio/issues/2361
[acceptance]: ../../openspec/changes/update-recording-key-lifecycle/tasks.md
[f611]: https://github.com/smart-village-solutions/smart-speech-flow/issues/611
[f620]: https://github.com/smart-village-solutions/smart-speech-flow/issues/620
[i2363]: https://github.com/smart-village-solutions/sva-studio/issues/2363
[i1771]: https://github.com/smart-village-solutions/sva-studio/issues/1771
[i2390]: https://github.com/smart-village-solutions/sva-studio/issues/2390
[i2358]: https://github.com/smart-village-solutions/sva-studio/issues/2358
[i2364]: https://github.com/smart-village-solutions/sva-studio/issues/2364
[i2359]: https://github.com/smart-village-solutions/sva-studio/issues/2359
[i2372]: https://github.com/smart-village-solutions/sva-studio/issues/2372
[i1354]: https://github.com/smart-village-solutions/sva-studio/issues/1354
[i1323]: https://github.com/smart-village-solutions/sva-studio/issues/1323
[i1330]: https://github.com/smart-village-solutions/sva-studio/issues/1330
[i1342]: https://github.com/smart-village-solutions/sva-studio/issues/1342
[i1293]: https://github.com/smart-village-solutions/sva-studio/issues/1293
[i1534]: https://github.com/smart-village-solutions/sva-studio/issues/1534
[i1299]: https://github.com/smart-village-solutions/sva-studio/issues/1299
[i1317]: https://github.com/smart-village-solutions/sva-studio/issues/1317
[i1300]: https://github.com/smart-village-solutions/sva-studio/issues/1300
[i1296]: https://github.com/smart-village-solutions/sva-studio/issues/1296
[i2360]: https://github.com/smart-village-solutions/sva-studio/issues/2360
[i2362]: https://github.com/smart-village-solutions/sva-studio/issues/2362
[i1248]: https://github.com/smart-village-solutions/sva-studio/issues/1248
[i1555]: https://github.com/smart-village-solutions/sva-studio/issues/1555
[i1775]: https://github.com/smart-village-solutions/sva-studio/issues/1775
[f464]: https://github.com/smart-village-solutions/smart-speech-flow/issues/464
[pilot-tasks]: ../../openspec/changes/add-studio-text-translation/tasks.md
