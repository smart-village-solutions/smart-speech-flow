## ADDED Requirements

### Requirement: Signed decisions distinguish translation findings

The interpreter review SHALL offer correct and complete, minor errors, and clarification required. A decision reporting errors SHALL reference at least one affected passage with an encrypted finding. Decision confirmation SHALL keep the existing signature, timestamp, immutability, and termination of reviewer access.

#### Scenario: An interpreter reports a passage that requires clarification

- **WHEN** an assigned interpreter submits a signed clarification decision with a marked finding on a reviewed passage
- **THEN** the gateway records the decision and the signed scope
- **AND** the interpreter's review access ends through the existing completion path

#### Scenario: A reader opens a historical decision

- **WHEN** an archive reader opens a binary decision made before the change
- **THEN** the original outcome and signature remain verifiable

### Requirement: Archive release requires documented clarification

The archive SHALL mark a passage that an interpreter identified as requiring clarification. The conversation owner SHALL be able to release that passage by documenting the clarification in an encrypted amendment linked to the applicable signed decisions. The archive SHALL keep the original conversation and interpreter decisions unchanged.

#### Scenario: The owner documents the clarification

- **WHEN** the archive can verify the decision and read the committed amendment referencing that passage and decision
- **THEN** the archive shows that clarification was documented and the passage was released
- **AND** the passage stays flagged while any of its clarification decisions lacks a linked amendment
