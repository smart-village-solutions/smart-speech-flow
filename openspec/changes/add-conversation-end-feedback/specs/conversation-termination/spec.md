## ADDED Requirements

### Requirement: Explicit conversation termination by a participant

SSF SHALL show a localized confirmation when the owning staff member or joined guest chooses to end their active conversation. It SHALL explain that the conversation ends for both participants, that a new conversation can be started, and that a live conversation recording is running when applicable. Cancel SHALL leave the conversation active. Confirm SHALL terminate the session through the existing lifecycle and display its ended state to both participants.

#### Scenario: Either participant confirms the end

- **WHEN** the staff owner or joined guest confirms the end of their active conversation
- **THEN** both participants see that the conversation ended and can send no further contributions to it

#### Scenario: A participant checks the confirmation while recording

- **WHEN** a participant opens the confirmation during a live conversation recording
- **THEN** the confirmation shows the localized recording status
- **AND THEN** cancel leaves the session and the recording state as they were

#### Scenario: A guest tries to end a different conversation

- **WHEN** a guest requests termination without the active conversation's bound guest credential
- **THEN** the request fails and the conversation remains active

#### Scenario: Both participants confirm at the same time

- **WHEN** both participants confirm the end of the same active conversation
- **THEN** the session is terminated once and both participants reach its ended state
