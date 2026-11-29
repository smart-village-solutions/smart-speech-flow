# Guest recording guidance

## Why

Tablet guests need to know when they can speak and how a voice message ends. The guest should be able to initiate the conversation after choosing a language.

## What Changes

- Offer a short localized spoken welcome after the guest starts the conversation, with a readable fallback and playback controls.
- Keep recording and typing immediately available. Offer progressive, optional first-use help above the fixed controls.
- Show a send hint only after a pause in the first voice message. Show the final three seconds before an automatic send without covering the recording controls.

## Impact

This change affects the SSF and KasselDIALOG guest frontends and reuses the existing conversation, playback and upload contracts. The staff interface and installation-specific branding remain compatible.

## Pilot audio

The pilot bundles checked-format WAV files in German, English and Spanish. All guest languages have translated interface copy. Other guest languages show the welcome text and keep the input controls available. The clips were synthesized with the same pinned Piper voices as SSF. Their model cards document the source datasets. [German](https://huggingface.co/rhasspy/piper-voices/blob/c10ece1aade47bb51c153c893d14e5bf8e5b7117/de/de_DE/thorsten/high/MODEL_CARD) · [English](https://huggingface.co/rhasspy/piper-voices/blob/c10ece1aade47bb51c153c893d14e5bf8e5b7117/en/en_US/ljspeech/high/MODEL_CARD) · [Spanish](https://huggingface.co/rhasspy/piper-voices/blob/c10ece1aade47bb51c153c893d14e5bf8e5b7117/es/es_ES/davefx/medium/MODEL_CARD)

The selected tablet views cover the welcome, progressive entry hints and the accessible countdown. [Spoken welcome](https://www.figma.com/design/PLIfE187KYnBU7aS7pGd6u?node-id=57-550) · [Progressive hints](https://www.figma.com/design/PLIfE187KYnBU7aS7pGd6u?node-id=48-316) · [Countdown](https://www.figma.com/design/PLIfE187KYnBU7aS7pGd6u?node-id=36-264)
