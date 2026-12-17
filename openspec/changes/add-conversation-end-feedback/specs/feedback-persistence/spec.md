## ADDED Requirements

### Requirement: Voluntary feedback after conversation end

When session feedback is available, SSF SHALL show a localized feedback invitation during the explicit end confirmation and offer an action on the ended screen that opens the existing form for the participant's audience. The form SHALL retain the existing locale, session association, eligibility and processing notice. Ending the conversation SHALL complete independently of opening or submitting feedback.

#### Scenario: The participant gives feedback after ending

- **WHEN** a participant on an ended conversation screen chooses the feedback action within their existing eligibility
- **THEN** the existing form opens in the participant's language for that conversation and audience

#### Scenario: The participant leaves without giving feedback

- **WHEN** a participant returns to the overview or leaves the ended screen without giving feedback
- **THEN** the session remains ended and no feedback submission is made

#### Scenario: Ended-session feedback is unavailable

- **WHEN** the session's feedback window is disabled or has expired for the guest
- **THEN** the guest can leave the ended screen and no action promises feedback for that session
