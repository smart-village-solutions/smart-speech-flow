# Change: Connect conversation end with optional feedback

## Why

KasselDIALOG's conversation-end confirmation needs the approved wording from Notice I and an invitation to give feedback. Studio editors need to maintain that copy for staff and for each configured guest language. The existing feedback form already supports submissions for recently ended conversations.

## What Changes

- Show a localized confirmation when either participant explicitly chooses to end their active conversation. Confirming ends the session for both sides. Show the live recording status in the confirmation when a recording is in progress.
- Mention voluntary feedback in the confirmation and offer a direct action to the existing feedback form once the conversation has ended. Returning to the overview or leaving the page remains available immediately.
- Add editable confirmation text and feedback invitation fields to the existing staff and guest content editors in Studio. Use the server template, tenant overrides and bundled locale fallback already used for session content.

## Impact

- Affected specs are `conversation-termination`, `studio-content-delivery` and `feedback-persistence`.
- Affected code is the Studio SSF plugin, SSF Gateway content and session handlers, and frontend conversation screens.
- Feedback retention and processing stay governed by the existing feedback policy. Issue #887 tracks the separate retention change.
