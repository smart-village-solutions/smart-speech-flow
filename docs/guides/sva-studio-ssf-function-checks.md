# SSF and KasselDIALOG function checks in SVA Studio

This reference preserves the 96 original function identifiers and their observable acceptance criteria. Each check has one primary outcome in the [user story catalogue](sva-studio-ssf-user-stories.md). A workflow can use several checks across different Studio pages. The [functional inventory](../architecture/sva-studio-ssf-inventory.md) records the source snapshot and the scope of live verification.

## SSF pages in the Kassel interface

| Studio label | Route | Function checks |
| --- | --- | --- |
| Installationsübersicht | `/plugins/ssf/system/overview` | SET-01 |
| Standardkonfiguration | `/plugins/ssf/system/default-configuration` | LNG-01–03, LNG-05–06, REC-02–06 |
| Standardinhalte | `/plugins/ssf/system/default-content` | SET-03–09, REC-07–12, FB-01–03 |
| Übersicht | `/plugins/ssf/overview` | SET-02, NAV-03 |
| Erscheinungsbild und Inhalte | `/plugins/ssf/appearance` | SET-06–10 |
| Sprachen | `/plugins/ssf/languages` | LNG-01, LNG-04–06 |
| Aufzeichnungen | `/plugins/ssf/recordings` | REC-01–12 |
| Feedback | `/plugins/ssf/feedback` | FB-02–03 |
| Organisationsschlüssel | `/plugins/ssf/organisation-keys` | KEY-01–04, KEY-08 |
| Zugänge verwalten | `/plugins/ssf/access-transfers` | KEY-05–08 |

NAV applies across the relevant pages. Installation editing requires the platform role `instance_registry_admin`. The first five tenant configuration pages require `ssf.configuration.tenant.read` for viewing and `ssf.configuration.tenant.manage` for editing. Organisation keys require tenant management, and access transfers require `ssf.recording.access.transfer`. Shared host pages have their own permissions. [Route declarations][routes] · [Action and permission mapping][access]

## Studio entry and editor behaviour

The Studio home page and the SSF content editors. Read access is sufficient for navigation. Saving requires the relevant installation or tenant authority.

| Check | Primary story | Observable behaviour in Studio |
| --- | --- | --- |
| NAV-01 | [S01](sva-studio-ssf-user-stories.md#s01) | The active host and permissions determine the visible group. An installation administrator can open the system pages. A tenant reader sees the assigned tenant pages. |
| NAV-02 | [S01](sva-studio-ssf-user-stories.md#s01) | The shell shows the selected organisation. A voluntary switch from a changed SSF editor invokes the leave guard before switching. |
| NAV-03 | [S02](sva-studio-ssf-user-stories.md#s02) | The tenant overview and accessible content pages show saved values. Save and discard controls are absent for a read-only account. |
| NAV-04 | [S04](sva-studio-ssf-user-stories.md#s04) | Edits survive tab and language switches. One save commits the page draft, including both tabs of installation Default content. Reopening shows the committed values. |
| NAV-05 | [S04](sva-studio-ssf-user-stories.md#s04) | Discard restores the saved baseline. On guarded navigation I can save, discard or stay. A forced context change suspends the old draft. |
| NAV-06 | [S04](sva-studio-ssf-user-stories.md#s04) | Validation identifies the owning tab and language and reveals a collapsed question when it contains the invalid field. |
| NAV-07 | [S04](sva-studio-ssf-user-stories.md#s04) | A failed read offers retry. A stale save shows a conflict and retains my draft until I choose to reload the saved version. |
| NAV-08 | [S23](sva-studio-ssf-user-stories.md#s23) | When validation reports affected tenants, Studio lists their identifiers and rejects the change. |
| NAV-09 | [S01](sva-studio-ssf-user-stories.md#s01) | The Studio home offers sign-in for an anonymous visitor. The authenticated account menu offers sign-out, which ends the Studio session. |
| NAV-10 | [S01](sva-studio-ssf-user-stories.md#s01) | The header language selector changes Studio labels. The installation locale, staff language and guest-language settings retain their saved values. |
| NAV-11 | [S23](sva-studio-ssf-user-stories.md#s23) | Studio labels an absent template as unconfigured. Installation content can still be saved independently. A tenant without a runtime template has no tenant content form. |

[Registered routes][routes] · [Access by action][access] · [Field ownership and save behaviour][editors] · [Editor acceptance tests][leave] · [Studio account pages][account] · [Header language control][header] · [Session actions][signin].

## Installation and tenant content

Installation pages are `/plugins/ssf/system/overview`, `/plugins/ssf/system/default-configuration` and `/plugins/ssf/system/default-content`. Tenant pages are `/plugins/ssf/overview` and `/plugins/ssf/appearance`. The installation administrator edits the template. An authorised tenant editor edits local values.

| Check | Primary story | Observable behaviour in Studio |
| --- | --- | --- |
| SET-01 | [S23](sva-studio-ssf-user-stories.md#s23) | Installation overview shows saved locale and logo, template staff and guest languages and retention, or indicates missing configuration. Its links open the corresponding editors. |
| SET-02 | [S02](sva-studio-ssf-user-stories.md#s02) | Overview shows logo, staff and guest languages, configured recording flag, effective retention and feedback headings, with links to the four editors. |
| SET-03 | [S07](sva-studio-ssf-user-stories.md#s07) | Default content accepts an HTTPS URL and alternative text for each image. Clearing the URL clears that image. |
| SET-04 | [S07](sva-studio-ssf-user-stories.md#s07) | The installation tab saves the imprint and privacy URLs and an optional accessibility statement URL. The saved links are visible when reopened. |
| SET-05 | [S07](sva-studio-ssf-user-stories.md#s07) | The selected locale, code-entry, submit and login labels, login heading and formatted introduction can be saved and read back. |
| SET-06 | [S08](sva-studio-ssf-user-stories.md#s08) | Default content edits the template media. Tenant Appearance accepts local URLs and alternative text and can restore each complete medium to inheritance. |
| SET-07 | [S08](sva-studio-ssf-user-stories.md#s08) | The editor saves the heading, explanation, call to action, load heading and separate green, yellow and red labels in the selected scope. |
| SET-08 | [S08](sva-studio-ssf-user-stories.md#s08) | The new-conversation heading and formatted description can be changed in template content or tenant Appearance and are present after reload. |
| SET-09 | [S05](sva-studio-ssf-user-stories.md#s05) | Choosing a guest language opens its explanation. Saving a change to one language preserves the others. |
| SET-10 | [S03](sva-studio-ssf-user-stories.md#s03) | Where the editor offers inheritance, resetting the field and saving removes its explicit override. Unrelated local overrides survive. |

[Registered routes][routes] · [Overview contents][overview] · [Installation pages][system] · [Tenant pages][tenant] · [Branding controls][branding] · [Installation fields][installation] · [Staff fields][staff] · [Guest fields][guest] · [Field ownership and save behaviour][editors].

## Staff and guest languages

Use the installation Default configuration page for the template and `/plugins/ssf/languages` for tenant selections.

| Check | Primary story | Observable behaviour in Studio |
| --- | --- | --- |
| LNG-01 | [S05](sva-studio-ssf-user-stories.md#s05) | The selector lists supported choices and saves the chosen locale. The staff language and offered guest languages must be distinct. |
| LNG-02 | [S06](sva-studio-ssf-user-stories.md#s06) | Selecting a new supported language pre-fills its names. I can supply the mandatory explanation and feedback wording before saving. Later content edits are available in Default content. |
| LNG-03 | [S06](sva-studio-ssf-user-stories.md#s06) | The remove action is available while the template contains at least two guest languages. A successful save updates the template language list. |
| LNG-04 | [S05](sva-studio-ssf-user-stories.md#s05) | I can toggle eligible template languages. The saved selection is reflected in the tenant overview. The editor protects the last active guest language. |
| LNG-05 | [S05](sva-studio-ssf-user-stories.md#s05) | For a selected guest language I can save both names, an optional icon URL and its alternative text. The tenant can restore the inherited icon. |
| LNG-06 | [S06](sva-studio-ssf-user-stories.md#s06) | Saved languages remain visible. Add-language and catalogue-dependent selectors are disabled while existing wording remains editable. |

[Supported languages][languages] · [Guest fields][guest] · [Guest-language selection][membership] · [Staff fields][staff] · [Field ownership and save behaviour][editors].

## Recording policy and participant wording

Use installation Default configuration for policy defaults, installation Default content for wording, and `/plugins/ssf/recordings` for tenant policy and wording. Acceptance ends at the Studio form or saved Studio setting.

| Check | Primary story | Observable behaviour in Studio |
| --- | --- | --- |
| REC-01 | [S16](sva-studio-ssf-user-stories.md#s16) | Only the tenant form has the enable checkbox. Enabling requires a complete valid policy. The tenant overview shows the saved setting. |
| REC-02 | [S16](sva-studio-ssf-user-stories.md#s16) | I can save a consent or statutory basis and select off, optional or required independently for signature and identity check. |
| REC-03 | [S16](sva-studio-ssf-user-stories.md#s16) | I can save the verification flag and the standard or enhanced recovery mode, then reopen both values. |
| REC-04 | [S17](sva-studio-ssf-user-stories.md#s17) | The editor accepts whole hours from 1 to 8,760. Tenant override takes precedence over installation default and then 720 hours. Resetting tenant retention restores the inherited value. |
| REC-05 | [S17](sva-studio-ssf-user-stories.md#s17) | Studio validates the HTTPS timestamp-authority URL and rejects audit retention shorter than effective recording retention. |
| REC-06 | [S16](sva-studio-ssf-user-stories.md#s16) | In the installation defaults, I can allow or disable local passphrase file export and import. In tenant recording settings, I can inherit that choice or explicitly enable or disable it. After saving and reopening, I see my choice and the original recording activation setting. |
| REC-07 | [S18](sva-studio-ssf-user-stories.md#s18) | I can add, select, edit and remove a recording-text entry with its locale, consent wording and resume prompt. Duplicate locales fail validation. |
| REC-08 | [S19](sva-studio-ssf-user-stories.md#s19) | I can initialise the legal-text block, select its source among its localisations and save a version. The source can be the staff language even when it is absent from the guest list. |
| REC-09 | [S19](sva-studio-ssf-user-stories.md#s19) | Where the set is locally owned I can add a catalogue language or remove a non-source localisation. Where a legal set is inherited, the tenant can edit the supplied localisations. |
| REC-10 | [S18](sva-studio-ssf-user-stories.md#s18) | For each language, either group can be enabled or cleared. A configured group requires a heading, body and accept and decline labels. |
| REC-11 | [S18](sva-studio-ssf-user-stories.md#s18) | The guest and staff release groups each have their own heading, body and button labels. A change to one group preserves the other. |
| REC-12 | [S18](sva-studio-ssf-user-stories.md#s18) | I can save separate messages for waiting, running, stopped and renewed release required, and reopen them for the selected language. |

[Recording controls][record] · [Policy validation][policy] · [Recording prompts][recword] · [Source and version][legal-ui] · [Legal languages][legal-lang] · [Consent, release and status groups][legal-groups] · [Field ownership and save behaviour][editors].

## Feedback forms

Installation Default content owns the public feedback form and the staff and guest template forms. Tenant Feedback at `/plugins/ssf/feedback` owns local staff and guest form edits.

| Check | Primary story | Observable behaviour in Studio |
| --- | --- | --- |
| FB-01 | [S09](sva-studio-ssf-user-stories.md#s09) | On the installation tab I can edit the form heading, notice, submit label and the supported questions, then reload the saved form. |
| FB-02 | [S09](sva-studio-ssf-user-stories.md#s09) | I can select the staff form or a guest language in the template or tenant editor. Saving a guest-form change preserves staff wording and other guest languages. |
| FB-03 | [S09](sva-studio-ssf-user-stories.md#s09) | For supported existing questions I can edit heading, prompt and required flag. Scale questions expose endpoint labels. Long-text questions expose placeholder and maximum length. |

[Feedback controls][forms] · [Installation fields][installation] · [Page and tab ownership][field-groups] · [Field ownership and save behaviour][editors].

## Organisation keys and access transfers

Use `/plugins/ssf/organisation-keys` with tenant management permission. Use `/plugins/ssf/access-transfers` with an explicit transfer grant. The latter is a separate assignment even for a tenant system administrator.

| Check | Primary story | Observable behaviour in Studio |
| --- | --- | --- |
| KEY-01 | [S20](sva-studio-ssf-user-stories.md#s20) | The key page shows version, state and fingerprint for each entry or explicitly indicates that there is no active key. |
| KEY-02 | [S20](sva-studio-ssf-user-stories.md#s20) | Create or Replace opens a preparation showing the new version and fingerprint. The existing active version remains identifiable while preparation is pending. |
| KEY-03 | [S20](sva-studio-ssf-user-stories.md#s20) | Studio offers a versioned JSON download and a print view. Once an export option has been used, I can confirm that I saved the key. |
| KEY-04 | [S20](sva-studio-ssf-user-stories.md#s20) | Activation requires custody confirmation and successful proof of possession. Success refreshes the key list. Cancelling an unconfirmed preparation keeps the previous active state. If the result of a confirmed activation is uncertain, I can retry that activation. |
| KEY-05 | [S21](sva-studio-ssf-user-stories.md#s21) | I can choose or enter the source, load further result pages and select up to 100 conversation IDs. Each candidate shows its start time and ID. |
| KEY-06 | [S21](sva-studio-ssf-user-stories.md#s21) | Studio requires a target and a non-blank reason, groups the selection by organisation key, and displays the recipient key version, fingerprint and selected items in the preview. |
| KEY-07 | [S21](sva-studio-ssf-user-stories.md#s21) | The matching local key file and explicit confirmation enable submission. Changing the selection invalidates the preview. I can discard an uncommitted preview. |
| KEY-08 | [S21](sva-studio-ssf-user-stories.md#s21) | The receipt identifies transfer, time, target version and granted key count. The retry control resubmits the confirmed operation. |

[Access by action][access] · [Key history and activation][keys] · [Local custody][custody] · [Key preparation and retry][key-state] · [Transfer confirmation and receipt][transfer] · [Source and recipient selection][selection] · [Key page tests][key-test] · [Transfer page tests][transfer-test].

## Tenant registry, provisioning and diagnostics

Platform instance administration at `/admin/instances`, `/admin/instances/new` and the selected instance detail. Operational actions depend on authorisation, the instance state and the action offered by Studio.

| Check | Primary story | Observable behaviour in Studio |
| --- | --- | --- |
| TEN-01 | [S22](sva-studio-ssf-user-stories.md#s22) | The list shows instance ID, display name, host and status. Search or filters lead to the selected instance detail. |
| TEN-02 | [S22](sva-studio-ssf-user-stories.md#s22) | I can review the instance, realm and administrator choices, see creation and activation blockers, and submit the wizard. Studio displays the provisioning result or outstanding step. |
| TEN-03 | [S22](sva-studio-ssf-user-stories.md#s22) | The instance editor saves supported instance settings. Its module controls show the SSF assignment and readiness. Authorised changes are reflected in the instance detail. |
| TEN-04 | [S22](sva-studio-ssf-user-stories.md#s22) | The available preflight, Keycloak status and planning actions show their result in the instance workspace. I can inspect the next proposed step. |
| TEN-05 | [S22](sva-studio-ssf-user-stories.md#s22) | The offered action starts or retries the selected tenant’s provisioning. Refreshing shows its run state, blockers or result. |
| TEN-06 | [S24](sva-studio-ssf-user-stories.md#s24) | Doctor and module checks expose findings and evidence. Where offered, I can probe tenant IAM access, reconcile realm or roles, or run the suggested plugin repair and refresh its result. |
| TEN-07 | [S24](sva-studio-ssf-user-stories.md#s24) | Where offered, I can provision the admin client, reset the tenant administrator or rotate the client secret. Studio reports the selected operation’s result. |
| TEN-08 | [S25](sva-studio-ssf-user-stories.md#s25) | Activation follows the applicable readiness checks. Suspension and archival are available as distinct registry actions. After an accepted action the list shows the new state. |
| TEN-09 | [S25](sva-studio-ssf-user-stories.md#s25) | The delete action appears for an archived instance and requires the confirmation requested by the dialog. Studio reports success or the blocking error. |
| TEN-10 | [S24](sva-studio-ssf-user-stories.md#s24) | The instance workspace exposes recorded runs or audit evidence and supports refreshing the result for this instance. |

[Instance creation][instances] · [Instance registry][registry] · [Provisioning actions][ops] · [Readiness and repair][readiness] · [Instance and template guide][instance-help] · [Doctor and audit evidence][doctor].

## Accounts, invitations, organisations and permissions

Shared Studio pages include `/admin/users`, `/admin/roles`, `/admin/groups`, `/admin/organizations`, `/admin/templates`, `/admin/users/invitation-template` and `/admin/users/authentication-policy`. Account and identity operations require the corresponding IAM rights.

| Check | Primary story | Observable behaviour in Studio |
| --- | --- | --- |
| IAM-01 | [S11](sva-studio-ssf-user-stories.md#s11) | Name or email search and status filters narrow the list. The detail shows account status, organisation, effective rights and available history. |
| IAM-02 | [S10](sva-studio-ssf-user-stories.md#s10) | I can enter account details, choose groups and optional direct roles, and optionally request an invitation. Studio distinguishes a created account from a separate invitation delivery failure. |
| IAM-03 | [S10](sva-studio-ssf-user-stories.md#s10) | Creation offers the configured destination. Resend uses the saved purpose for this account and reports the dispatch outcome in Studio. |
| IAM-04 | [S15](sva-studio-ssf-user-stories.md#s15) | The system templates page supports saving or resetting template copy. The invitation destination can be saved as Studio or KasselDIALOG. |
| IAM-05 | [S15](sva-studio-ssf-user-stories.md#s15) | Studio shows the template source. I can save the local wording, preview it or restore inheritance. Where Studio reports external drift I can explicitly adopt or reapply the relevant version. |
| IAM-06 | [S11](sva-studio-ssf-user-stories.md#s11) | I can edit the managed profile, add or clear competence language tags, and read the saved values back independently of the person’s interface language. |
| IAM-07 | [S11](sva-studio-ssf-user-stories.md#s11) | The account detail saves membership changes and default organisation. The permissions view distinguishes effective and inactive assignment sources. |
| IAM-08 | [S14](sva-studio-ssf-user-stories.md#s14) | Studio updates the selected account’s status. The list also offers bounded bulk deactivation, and disabling an account preserves its assignments. |
| IAM-09 | [S14](sva-studio-ssf-user-stories.md#s14) | The account action requires the prescribed confirmation and reports the result. The active system-administrator protection prevents an ineligible deletion. |
| IAM-10 | [S13](sva-studio-ssf-user-stories.md#s13) | I can find roles and inspect their protection, edit an eligible role’s name, description and level, and inspect its assignments and synchronisation state. |
| IAM-11 | [S13](sva-studio-ssf-user-stories.md#s13) | The role editor offers tenant configuration read and manage, recording request, review, sworn-review status, supervision, recovery custody and access transfer. I can search permissions, assign them individually or in bulk, choose a supported scope, and inspect effective rights. |
| IAM-12 | [S13](sva-studio-ssf-user-stories.md#s13) | The role can be given or relieved of the transfer permission. The automatic tenant system-administrator baseline excludes that permission. The effective account view shows the resulting source. |
| IAM-13 | [S12](sva-studio-ssf-user-stories.md#s12) | I can find or create a group, edit its bundled roles, and add or remove members, including supported membership periods. The group view shows its members and status. |
| IAM-14 | [S12](sva-studio-ssf-user-stories.md#s12) | I can create or edit an organisation and its parent, maintain members and their default context, and use the permitted activation, deactivation or deletion actions. |
| IAM-15 | [S24](sva-studio-ssf-user-stories.md#s24) | The relevant user or role administration view exposes synchronisation status and its authorised sync action. Studio displays the result. |
| IAM-16 | [S31](sva-studio-ssf-user-stories.md#s31) | I can choose optional or required MFA and save. The page shows the requested and applied mode with reconciliation status. |
| IAM-17 | [S13](sva-studio-ssf-user-stories.md#s13) | For an eligible role the list offers a delete action with confirmation. Protected roles retain their restrictions. |
| IAM-18 | [S12](sva-studio-ssf-user-stories.md#s12) | The group detail supports changing its active status. An authorised confirmed deletion removes the group and its memberships. |

[Account, role and group workflows][iam-guide] · [Templates and Studio legal texts][mail-guide] · [Installation mail templates][system-mail] · [Tenant email templates][tenant-mail] · [Account creation and invitation][account-create] · [Managed account fields][account-language] · [Tenant MFA controls][mfa] · [Access by action][access] · [Recording permissions][permissions] · [Role actions][role-list] · [Group controls][group-detail].

## Studio account, privacy and legal administration

Shared Studio host functions used by SSF administrators and their accounts. The IAM cockpit, tabs and editing controls depend on feature flags and permissions. Studio legal texts govern Studio accounts. Recording wording is covered in REC.

| Check | Primary story | Observable behaviour in Studio |
| --- | --- | --- |
| GOV-01 | [S28](sva-studio-ssf-user-stories.md#s28) | The account page shows my profile and saves permitted tenant changes. A platform profile is displayed read-only. |
| GOV-02 | [S28](sva-studio-ssf-user-stories.md#s28) | Account rules shows the tenant time limits and content treatment. I can save a personal choice when the tenant allows it. |
| GOV-03 | [S29](sva-studio-ssf-user-stories.md#s29) | The privacy page offers applicable requests for access, export, objection, erasure, restriction or rights changes. Case detail shows status and any blocker, with a download when available. |
| GOV-04 | [S28](sva-studio-ssf-user-stories.md#s28) | The Studio dialog lists pending texts with their available publication details. Accepting them updates the pending list or displays an error. |
| GOV-05 | [S33](sva-studio-ssf-user-stories.md#s33) | I can search and filter versions, create and edit text, language, status, publication time and target roles or groups, and inspect acceptance counts. Deleting a version preserves recorded acceptances. |
| GOV-06 | [S27](sva-studio-ssf-user-stories.md#s27) | The enabled IAM cockpit filters by organisation and acting context and offers an authorisation check for a specified action. |
| GOV-07 | [S30](sva-studio-ssf-user-stories.md#s30) | I can filter governance cases, export the results as CSV and inspect a case’s participants, timestamps and metadata. Privacy detail shows parties, status and blockers for the selected request. |
| GOV-08 | [S32](sva-studio-ssf-user-stories.md#s32) | The cockpit’s editable deletion-rules tab saves deadlines, content treatment and whether individual overrides are allowed. |

[Studio account pages][account] · [IAM and privacy cases][governance] · [Templates and Studio legal texts][mail-guide] · [Studio acceptance dialog][legal-dialog].

## Job monitoring in Studio

Use `/monitoring`, `/monitoring/jobs` and the selected job detail with the appropriate monitoring access.

| Check | Primary story | Observable behaviour in Studio |
| --- | --- | --- |
| OPS-01 | [S26](sva-studio-ssf-user-stories.md#s26) | Active and history tabs support filters for status, plugin, job type and identifiers. Selecting a result opens its details. |
| OPS-02 | [S26](sva-studio-ssf-user-stories.md#s26) | The detail shows available progress, last activity, events, outcome and failure information. A suspected stalled run is identified separately from a terminal failure. |
| OPS-03 | [S26](sva-studio-ssf-user-stories.md#s26) | The cancel control is available when the job reports that action. Studio distinguishes a cancellation request from the job’s final state. |
| OPS-04 | [S27](sva-studio-ssf-user-stories.md#s27) | Monitoring accepts the action and resource context and returns cache and recomputation timings with the available evidence formats. |

[Monitoring guide][monitor] · [Job detail and cancellation][jobs-detail].

## SSF as a provider in other Studio installations

These checks apply in a Studio installation exposing `/interfaces` and, for catalogue editing, the assigned `/plugins/app-translations` module. The named KasselDIALOG SSF distribution has its own narrower navigation. All actions below take place in Studio.

| Check | Primary story | Observable behaviour in Studio |
| --- | --- | --- |
| TR-01 | [S34](sva-studio-ssf-user-stories.md#s34) | I can create or edit the SSF interface with its HTTPS origin and key. Changing the saved origin requires a replacement key. Studio keeps the saved key concealed. |
| TR-02 | [S34](sva-studio-ssf-user-stories.md#s34) | After a successful check for the current credentials, supported targets can be selected and saved. The saved interface governs provider eligibility for fixed catalogue texts and dynamic editorial content. Changing credentials requires fresh verification. |
| TR-03 | [S34](sva-studio-ssf-user-stories.md#s34) | The interface controls show its enabled state and support deactivation or confirmed deletion. The list reflects the resulting state. |
| TR-04 | [S35](sva-studio-ssf-user-stories.md#s35) | From a saved eligible draft I can start the missing-text job. Studio shows job status, available progress, per-language counts and errors. |
| TR-05 | [S35](sva-studio-ssf-user-stories.md#s35) | The per-key action targets the selected language. Municipal transfer offers selected targets. Replacing a manual translation requires the corresponding confirmation. |
| TR-06 | [S35](sva-studio-ssf-user-stories.md#s35) | The editor shows the value and origin for the selected key and locale. I can save a manual correction, discard the edit or use the available reset. |

[SSF translation interface][translation-ui] · [Connection and credential changes][translation-store] · [Interface actions][interfaces] · [Translation job controls][catalog-job] · [Draft text controls][catalog-field] · [Per-key translation][catalog-key] · [Distribution selection][distribution].

[routes]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/descriptor.ts
[access]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/descriptor-access.ts
[editors]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/development/ssf-v2-inhaltsverwaltung-ui.md
[leave]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/tests/admin.content-v2-page.test.tsx
[account]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/user-documentation/starterpaket/dossiers/01-orientierung-und-konto.md
[header]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/components/Header.tsx
[signin]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/components/header-auth-action.tsx
[overview]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-overview.tsx
[system]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-page.tsx
[tenant]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-tenant-page.tsx
[branding]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-branding-fields.tsx
[installation]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-fields.tsx
[staff]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-staff-fields.tsx
[guest]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-guest-fields.tsx
[languages]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/server/content-v2-admin-languages.ts
[membership]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-guest-membership.tsx
[record]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-recording-fields.tsx
[policy]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/content-v2-recording.ts
[recword]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-recording-wording.tsx
[legal-ui]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-legal-fields.tsx
[legal-lang]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-legal-languages.tsx
[legal-groups]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-legal-groups.tsx
[forms]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-feedback-fields.tsx
[field-groups]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.content-v2-runtime-fields.tsx
[keys]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.organisation-keys.page.tsx
[custody]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.organisation-key-custody.ts
[key-state]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.organisation-key-state.ts
[transfer]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.access-transfers.page.tsx
[selection]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/admin.access-transfer-selection.tsx
[key-test]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/tests/organisation-key-page.test.tsx
[transfer-test]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/tests/access-transfer-page.test.tsx
[instances]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/admin/instances/-instance-create-page.tsx
[registry]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/admin/instances/-instances-page.tsx
[ops]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/admin/instances/-instance-detail-actions.ts
[readiness]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/admin/instances/-instance-plugin-readiness-card.tsx
[instance-help]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/user-documentation/starterpaket/dossiers/08-instanzen-und-rechtstexte.md
[doctor]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/admin/instances/-instance-detail-doctor-section.tsx
[iam-guide]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/user-documentation/starterpaket/dossiers/07-identitaeten-und-berechtigungen.md
[mail-guide]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/user-documentation/starterpaket/dossiers/08-instanzen-und-rechtstexte.md
[system-mail]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/admin/templates/-templates-page.tsx
[tenant-mail]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/admin/users/-invitation-template-page.tsx
[account-create]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/admin/users/-user-create-page.tsx
[account-language]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/admin/users/-user-edit-management.tsx
[mfa]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/admin/users/-login-mfa-page.tsx
[permissions]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-ssf/src/recording-permissions.ts
[role-list]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/admin/roles/-roles-page.tsx
[group-detail]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/admin/groups/-group-detail-edit-form.tsx
[governance]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/user-documentation/starterpaket/dossiers/10-iam-und-datenschutzfaelle.md
[legal-dialog]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/components/LegalTextAcceptanceDialog.tsx
[monitor]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/docs/user-documentation/starterpaket/dossiers/09-monitoring-und-schnittstellen.md
[jobs-detail]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/monitoring/-job-detail-page.tsx
[translation-ui]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/interfaces/-interfaces-page.translation-fields.tsx
[translation-store]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/lib/instance-interface-ssf-record.server.ts
[interfaces]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/routes/interfaces/-interfaces-page.actions.ts
[catalog-job]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-app-translations/src/catalog.page.translation.tsx
[catalog-field]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-app-translations/src/catalog.editor.field.tsx
[catalog-key]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/packages/plugin-app-translations/src/catalog.editor.translations.tsx
[distribution]: https://github.com/smart-village-solutions/sva-studio/blob/fa44138c9e6fdbc35c64e08cd12bfbae8d2fb02d/apps/sva-studio-react/src/lib/studio-distribution.ts
