## ADDED Requirements

### Requirement: Spoken welcome for the guest

The SSF and KasselDIALOG guest interfaces SHALL enable the guest to start the conversation after choosing a language. It SHALL offer a short welcome with readable text, a stop action during playback, and a way to play it on demand. Automatic playback SHALL be attempted once after the guest explicitly starts the session, when a clip in the selected language is available.

#### Scenario: Guest starts while the welcome is playing

- **WHEN** the guest activates recording or opens the text composer during the welcome
- **THEN** the welcome stops and the chosen input becomes available immediately

#### Scenario: Welcome audio is unavailable

- **WHEN** the browser blocks playback or a localized clip is unavailable
- **THEN** the welcome remains readable and the guest can use either input option

### Requirement: Progressive first-use guidance

The SSF and KasselDIALOG guest interfaces SHALL identify recording and typing with visible labels and keep the controls in fixed positions as hints appear. It SHALL offer help after three and six seconds of waiting and honor reduced-motion preferences. During the first voice contribution, the send hint SHALL appear at most once after approximately 2.5 seconds without detected speech following speech activity.

#### Scenario: Guest pauses after speaking

- **WHEN** the guest takes the first qualifying pause during the first voice contribution
- **THEN** the interface may show the send hint while recording continues

### Requirement: Visible countdown before automatic send

In the last three seconds of a guest voice recording in SSF or KasselDIALOG the screen SHALL show a 3–2–1 countdown. Stop and send and discard SHALL stay available in the foreground. At the 20-second limit, a valid recording SHALL be submitted automatically.

#### Scenario: Manual stop and time limit coincide

- **WHEN** the guest stops and sends as the recording reaches its limit
- **THEN** the recording is finalized and submitted at most once

#### Scenario: Guest discards the recording

- **WHEN** the guest discards an active recording
- **THEN** the audio is released without sending it
