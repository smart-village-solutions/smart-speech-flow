# Change: Add feedback review in Studio

## Why

SSF collects guest and staff feedback and provides authenticated reads, but operators need an in-product view to understand ratings and act on individual answers. The approved Figma design places results and questionnaire editing next to each other in the Smart Speech Flow application menu.

## What Changes

- Add a Feedback Results page under Applications → Smart Speech Flow, with Questionnaire Editing as a separate menu item. Preserve direct links to the existing questionnaire editor.
- Show a date range and a questionnaire-language filter above submission counts, ratings, distributions and a paginated submission list. Include submissions without a recorded questionnaire language.
- Provide an accessible desktop and mobile detail view for all answers, with German translations directly beneath non-German free text and the selected list filters preserved on return.
- Extend the existing SSF feedback read model for server-side filtering and exact aggregate results. Keep free text in the audited detail path and translate it inside the SSF installation.

## Impact

- Affected capability: feedback persistence and tenant-scoped feedback reads.
- Affected code: SSF Gateway feedback routes and repository, SSF translation integration, and the Studio SSF plugin's navigation, access control, and read views.
- Product reference: [Approved Studio feedback design](https://www.figma.com/design/hbINODHTpmJZgDEWuvc45G?node-id=3-1136).
