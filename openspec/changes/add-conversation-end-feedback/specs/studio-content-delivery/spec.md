## ADDED Requirements

### Requirement: Editable conversation-end copy

Studio SHALL let authorized editors set the conversation-end confirmation text and optional feedback invitation for staff and each guest language in the existing runtime template and tenant content editors. SSF SHALL resolve each field from the effective Studio content for the audience and language and use bundled localized copy for missing fields. The optional fields SHALL travel through the existing staff and guest content routes without requiring edits to older configurations.

#### Scenario: A tenant edits a guest language

- **WHEN** an authorized editor saves a guest-language override for the conversation-end confirmation
- **THEN** that tenant's guests choosing that language see the override and other languages continue to use their effective text

#### Scenario: A staff override is reset

- **WHEN** an authorized editor resets the staff confirmation to the system default
- **THEN** staff see the runtime template's wording or the bundled localized wording when the field is absent from the template
