# Conversation end and feedback design

## Participant flow

1. The initiating participant opens a confirmation with the configured end text. When feedback will be available, show the invitation underneath. If a conversation recording is active, show the localized recording status from live state.
2. Cancel closes the confirmation. Confirm ends the current session for both participants through the existing termination lifecycle. Staff still require ownership. A guest may end only the active conversation they joined with its bound guest token. Navigating away or losing the connection keeps its existing behavior.
3. Both participants see that the session has ended. Participants eligible to give feedback can open the same audience-specific feedback form they could reach from their session header. Keep the end screen available when they dismiss the form. Staff can return to their overview from the end screen and start another conversation there.

The guest end action interprets Notice I's reference to a confirmation for both participants as applying to either participant. The state change is committed once when both confirm concurrently. Feedback uses the existing submission eligibility and its configured post-session window. The end flow does not call feedback submission or make it a condition of closing the session.

## Studio placement and wording

Use the existing **Erscheinungsbild und Inhalte** page, in **Mitarbeitende** and **Gäste** for the selected guest language. Place the same fields in the respective sections of the runtime template under **Standardinhalte**. Reuse the tenant override indicators and reset to the system default.

Keep confirmation text and the feedback invitation in separate localized fields so SSF can hide the invitation when the form is unavailable. Use bundled copy in the current screen language where an older configuration omits a field and no Studio default applies. Display status and controls through the existing localized components.

Kassel's German master text from Notice I is reproduced verbatim:

> Maschinelle Übersetzung: Das Gespräch wird für beide Seiten beendet und kann nicht fortgesetzt werden. Ein neues Gespräch kann jederzeit gestartet werden.

Proposed separate feedback invitation:

> Nach dem Gespräch können Sie uns freiwillig Feedback geben.

The completed conversation offers the localized action **Feedback geben**. The conversation-ending text does not define feedback processing or recording retention.

## Delivery order

Add the optional fields to the Gateway's accepted runtime contract before Studio publishes them. Carry them through the existing tenant revision and the guest and staff content responses. Deploy the Gateway before publishing the expanded Studio contract. The frontend keeps the bundled wording when it runs against an earlier content response. Verify publication and fallback on existing configurations before setting Kassel's overrides.
