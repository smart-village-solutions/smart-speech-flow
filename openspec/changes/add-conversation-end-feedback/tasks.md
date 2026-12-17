## 1. Studio and runtime content

- [x] 1.1 Add optional end-dialog wording and feedback invitation fields for staff and each guest language in the Studio and Gateway runtime contracts.
- [x] 1.2 Add staff and guest editors to the existing tenant content page and runtime template. Support inheritance, reset and readback after saving.
- [x] 1.3 Carry the fields through the Gateway's cached content and typed staff and guest responses. Verify older configurations and missing translations.

## 2. End conversation and feedback entry point

- [x] 2.1 Update the staff confirmation and add the guest confirmation, using the existing recording state and localized copy.
- [x] 2.2 Route confirmed guest termination through the existing session lifecycle. Verify that only the session's joined guest can use it and that concurrent confirmation is safe.
- [x] 2.3 Present an optional **Feedback geben** action after confirmed termination. Preserve the audience, locale and session when opening the existing form and retain exit navigation.

## 3. Verification

- [x] 3.1 Verify cancel, confirmed end from either side, live recording status and restart in a fresh conversation.
- [x] 3.2 Verify the feedback form opens for both audiences after the session ends and respects the existing guest grace window.
- [x] 3.3 Verify a Studio override, reset to the template, a locale without an override and an older content response before applying the approved Kassel copy.

Local verification covers the coordinated Studio and Gateway contracts, both participant paths, and simulated guest feedback in Chromium. Publication of Kassel’s production overrides follows the coordinated rollout.
