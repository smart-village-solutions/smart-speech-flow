import { useId, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { REVIEW_DECISIONS, type ReviewDecision } from '@/core/crypto/verification';
import { QuestionDialog } from '@/ui/patterns/QuestionDialog';

interface DecisionDialogProps {
  pending: boolean;
  error: string | null;
  hasPassageFindings: boolean;
  hasMarkedPassage: boolean;
  onDecide: (outcome: ReviewDecision) => void;
  onCancel: () => void;
}

function decisionGuidance(
  outcome: ReviewDecision | null,
  hasPassageFindings: boolean,
  hasMarkedPassage: boolean
): string | null {
  if (outcome === null) return null;
  if (outcome === 'requires_clarification')
    return hasMarkedPassage ? null : 'admin.review.decision.markedPassageRequired';
  if (hasMarkedPassage) return 'admin.review.decision.markedPassageConflict';
  return outcome === 'minor_errors' && !hasPassageFindings
    ? 'admin.review.error.PASSAGE_FINDING_REQUIRED'
    : null;
}

/** The decision is signed and final; the reviewer's access ends with it (spec §10.7). */
export function DecisionDialog({
  pending,
  error,
  hasPassageFindings,
  hasMarkedPassage,
  onDecide,
  onCancel,
}: Readonly<DecisionDialogProps>) {
  const { t } = useTranslation();
  const name = useId();
  const [outcome, setOutcome] = useState<ReviewDecision | null>(null);
  const guidance = decisionGuidance(outcome, hasPassageFindings, hasMarkedPassage);
  return (
    <QuestionDialog
      open
      title={t('admin.review.decision.title')}
      confirmLabel={t('admin.review.decision.submit')}
      cancelLabel={t('admin.review.cancel')}
      error={error === null ? null : t(`admin.review.error.${error}`)}
      confirmDisabled={outcome === null || guidance !== null || pending}
      onConfirm={() => outcome && onDecide(outcome)}
      onCancel={onCancel}
    >
      <div className="mt-4 flex flex-col gap-2">
        {REVIEW_DECISIONS.map((value) => (
          <label key={value} className="flex items-center gap-2 text-note text-fg-body">
            <input
              type="radio"
              name={name}
              checked={outcome === value}
              onChange={() => setOutcome(value)}
            />
            {t(`admin.review.decision.${value}`)}
          </label>
        ))}
        {guidance !== null && (
          <p role="status" className="text-label text-fg-status-alert">{t(guidance)}</p>
        )}
        <p className="text-label text-fg-muted">{t('admin.review.decision.documentation')}</p>
        <p className="text-label text-fg-muted">{t('admin.review.decision.hint')}</p>
      </div>
    </QuestionDialog>
  );
}
