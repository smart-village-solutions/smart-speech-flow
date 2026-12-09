## ADDED Requirements

### Requirement: Tenant feedback results in Studio

Studio SHALL provide Feedback Results and Feedback Questionnaires as separate navigation entries in the Smart Speech Flow application group. The results view SHALL show authorized operators submission counts, rating distributions, language counts and a paginated list scoped to their tenant and selected date and questionnaire language. It SHALL offer a separate option for missing questionnaire-language metadata. Aggregates SHALL reflect the complete matching set and rating denominators SHALL count responses to the applicable question and scale.

#### Scenario: An operator filters across several pages

- **WHEN** an authorized operator selects Arabic and the last 30 days
- **THEN** the list, total and ratings reflect all Arabic questionnaire submissions in that period for the operator's tenant
- **AND** moving to another page does not change those totals

#### Scenario: A legacy submission has no stored questionnaire language

- **WHEN** the operator selects the missing-language option
- **THEN** the results include submissions without a stored questionnaire language for the selected period

### Requirement: Audited original answers and German translations

Studio SHALL let an authorized operator open a single feedback submission and return to the previously filtered view. The detail SHALL show saved question wording, numeric answers and original free text when present. SSF SHALL audit detail reads with the verified tenant and acting operator. Each non-German free-text answer SHALL be accompanied by a German translation directly below it when translation succeeds. Translation SHALL run inside SSF, and free text SHALL stay out of list responses, aggregate responses, logs, telemetry and shared caches.

#### Scenario: The operator opens an Arabic response

- **WHEN** the operator opens an Arabic submission from a filtered list
- **THEN** Studio shows the original in its writing direction followed by the German translation
- **AND** returning to the list restores the language and date filters

#### Scenario: An answer is already German

- **WHEN** an operator opens a submission containing a German answer
- **THEN** Studio displays that German original once

#### Scenario: Translation is unavailable

- **WHEN** SSF cannot translate a free-text answer
- **THEN** Studio keeps the original visible and provides a translation status and retry

#### Scenario: An operator requests feedback from another tenant

- **WHEN** the operator requests the identifier of an answer outside their verified tenant
- **THEN** the request returns the same result as an unknown identifier without translating or disclosing the answer
