# Browser microphone test

Use the approved frontend for the installation under test and a staff test account. Record the frontend and gateway revisions, browser, device, and configured microphone limit in the [browser test matrix](AUDIO_RECORDING_TEST_MATRIX.md). The limit can differ between installation profiles.

1. Open a test conversation as staff and join as a guest. Allow microphone access when the browser asks.
2. On each side, speak a short message and stop it manually. Verify the transcript, the guest or staff translation, and audio playback when a voice is available.
3. Speak until the message ends automatically. Check the duration against the installation profile, then verify the message arrives once.
4. Repeat with microphone access denied, with keyboard controls, and with a screen reader where applicable. Record observed behaviour in the matrix.
5. End the test conversation. Keep content and credentials out of evidence screenshots and logs.

The [November 2025 audio test summary](AUDIO_RECORDING_TEST_SUMMARY.md) documents the original feature tests.
