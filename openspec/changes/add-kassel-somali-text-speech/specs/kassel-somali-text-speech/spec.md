## ADDED Requirements

### Requirement: Kassel Somali guest language availability

SSF SHALL advertise Somali as `so` with the native name `Soomaali` in the supported language catalogue when the installation explicitly enables the capability. SSF SHALL offer Somali in new guest sessions only when the installation enables it and the tenant selects it in Studio.

#### Scenario: Kassel Studio enables Somali

- **GIVEN** the Kassel installation enables Somali and Studio can read the SSF language catalogue
- **WHEN** an administrator adds Somali to the template and enables it for Smart City Kassel
- **THEN** a new guest session for Smart City Kassel offers `Soomaali`

#### Scenario: An installation leaves Somali disabled

- **WHEN** an installation has not enabled Somali
- **THEN** its supported language catalogue and new guest sessions omit Somali

#### Scenario: A tenant leaves Somali disabled

- **GIVEN** the installation advertises Somali in the catalogue
- **WHEN** a tenant has not enabled Somali in Studio
- **THEN** its new guest sessions omit Somali

### Requirement: Written Somali messages and playback

SSF SHALL accept written messages in German and Somali through the existing conversation flow when the guest selects Somali. It SHALL synthesize Somali output locally from the translated text and offer it for playback. The guest interface SHALL offer keyboard input, and the gateway SHALL reject Somali-source microphone messages before speech recognition.

#### Scenario: Staff sends a written message

- **GIVEN** the guest has selected Somali
- **WHEN** staff sends a German text containing an appointment time
- **THEN** the guest receives the Somali text and can play the Somali speech with the time spoken in Somali

#### Scenario: Guest sends a written reply

- **GIVEN** the guest has selected Somali
- **WHEN** the guest submits a written reply in Somali
- **THEN** staff receives the German translation using the existing text message flow

#### Scenario: A client submits Somali-source audio

- **WHEN** a client submits a microphone message with Somali as its source language
- **THEN** SSF returns an error indicating that Somali uses text input without calling the speech recognition service
