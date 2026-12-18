# Add Somali text and speech output in Kassel

## Why

KasselDIALOG needs to read Somali text aloud. Kassel Studio accepts guest languages from the SSF language catalogue, and the live catalogue currently excludes Somali. The existing SSF text message flow already supports translation and speech synthesis.

## What Changes

- Add Somali (`so`, `Soomaali`) as an opt-in guest language for the Kassel installation. Use the existing Studio template and tenant language controls to enable it for Smart City Kassel.
- Support written German and Somali messages through the existing conversation flow, including playback of Somali text. Offer keyboard input on the Somali side and keep speech input for the existing supported source languages.
- Use a locally hosted Somali voice. Evaluate `facebook/mms-tts-som` with the existing MMS runtime and verify that its terms cover the intended deployment. Add Somali number and time normalization for speech output.
- Prepare the Somali guest interface and required Studio wording. Verify pronunciation with synthetic content before enabling the language for guests.

## Impact

- Affected spec: `kassel-somali-text-speech`.
- Affected components: SSF language discovery and session validation, guest frontend, text-to-speech image and Kassel deployment configuration. Studio uses its existing language catalogue and template controls.
