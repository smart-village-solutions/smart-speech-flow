import type { VerificationRecord } from '@/domain/archive/archive.types';
import type { EntryView } from './timeline';
import type { RecordView } from './verifyRecords';

function decisionsByPassage(reviews: readonly RecordView[]): Map<string, VerificationRecord[]> {
  const flagged = new Map<string, VerificationRecord[]>();
  for (const { record, state, findings } of reviews) {
    if (state !== 'verified' || record.decided?.outcome !== 'requires_clarification') continue;
    const marked = new Set(
      [...findings]
        .filter(([, values]) => values.some((finding) => finding.requiresClarification))
        .map(([entryId]) => entryId)
    );
    // Treat unreadable findings and a decision without specific markers conservatively.
    const affected = record.decided.notes.filter(
      ({ entryId }) => marked.size === 0 || !findings.has(entryId) || marked.has(entryId)
    );
    for (const { entryId } of affected) {
      const decisions = flagged.get(entryId) ?? [];
      decisions.push(record);
      flagged.set(entryId, decisions);
    }
  }
  return flagged;
}

function released({ entry, amendments }: EntryView, { verificationId, decidedAt }: VerificationRecord) {
  if (decidedAt === null) return false;
  const decisionTime = Date.parse(decidedAt);
  return amendments.some(
    ({ record, foreignAuthor, createdAt }) =>
      !foreignAuthor &&
      record.references[0] === entry.entryId &&
      record.clarifies?.includes(verificationId) &&
      Date.parse(createdAt) > decisionTime
  );
}

/** An empty list means the passage's clarification was documented and released. */
export function passageClarifications(
  entries: readonly EntryView[],
  reviews: readonly RecordView[]
): ReadonlyMap<string, readonly string[]> {
  const flagged = decisionsByPassage(reviews);
  const result = new Map<string, string[]>();
  for (const passage of entries) {
    const { entryId, kind } = passage.entry;
    const decisions = flagged.get(entryId);
    if (!decisions || (kind !== 'message' && kind !== 'failed')) continue;
    result.set(
      entryId,
      decisions.filter((decision) => !released(passage, decision)).map(({ verificationId }) => verificationId)
    );
  }
  return result;
}
