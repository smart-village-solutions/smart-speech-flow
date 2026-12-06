## ADDED Requirements

### Requirement: Published explanation at ordinary guest entry

Before conversation activation, SSF SHALL display usable published Studio explanation markup for the session's office and selected guest language using the existing safe renderer. The entry SHALL retain localized guidance about possible translation errors and the separate documentation recording decision. Identical guidance SHALL appear once. The entry SHALL omit the advance welcome-audio notice.

#### Scenario: An office publishes a guest explanation

- **WHEN** a guest selects a language with a usable explanation at their office
- **THEN** the published explanation is displayed before the start button
- **AND** the guest can see the translation-error and separate documentation recording guidance

#### Scenario: Guest explanation unavailable

- **WHEN** no usable published explanation is available or the content request fails or times out
- **THEN** SSF shows the localized bundled introduction
- **AND** the guest can start the conversation

#### Scenario: Conversation activation

- **WHEN** the guest chooses the start button
- **THEN** SSF activates the conversation without granting recording consent
