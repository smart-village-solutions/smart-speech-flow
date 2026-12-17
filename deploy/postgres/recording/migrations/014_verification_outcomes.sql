-- Existing decisions retain their signed outcomes and lifecycle statuses.
ALTER TABLE verifications
    DROP CONSTRAINT IF EXISTS verifications_outcome_check,
    DROP CONSTRAINT IF EXISTS verifications_check2,
    DROP CONSTRAINT IF EXISTS verifications_outcome_matches_status,
    ADD CONSTRAINT verifications_outcome_matches_status CHECK (
        outcome IS NULL
        OR (status = 'approved' AND outcome IN ('approved', 'correct_complete', 'minor_errors'))
        OR (status = 'not_approved' AND outcome IN ('not_approved', 'requires_clarification'))
    );
