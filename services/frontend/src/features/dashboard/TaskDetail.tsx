import { PreferredKeyVersions } from '@/features/archive/preferredKeyVersions';
import { UnlockSigningVersion } from './unlockSigningVersion';
import { type ReactNode, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import type { KeyOwner, UnlockedKeys } from '@/core/crypto/archive-crypto.port';
import { getAdminIdentity } from '@/app/auth/keycloak';
import { useServices } from '@/app/providers/services';
import type { KeyInventory } from '@/domain/recording/keyVersions';
import { type Bytes, equalBytes } from '@/core/crypto/bytes';
import { durationMinutes } from '@/lib/sessionTimes';
import { KeysScreen } from '@/features/keys/KeysScreen';
import { useKeyInventory, useVaultRevision } from '@/features/keys/useKeyInventory';
import { ConversationViewer } from '@/features/archive/ConversationViewer';
import { StaffViewShell } from '@/features/archive/StaffViewShell';
import { ReviewScreen } from '@/features/review/ReviewScreen';
import type { TaskTarget } from './TaskLists';

export interface StaffNav {
  onBack: () => void;
  onSignOut: () => void;
  onOpenKeys: () => void;
  studioUrl?: string;
  accountUrl?: string;
}

export function MetadataDetail({ target, ...nav }: Readonly<{ target: TaskTarget } & StaffNav>) {
  const { dashboard } = useServices();
  const { t, i18n } = useTranslation();
  const result = useQuery({
    queryKey: ['reviews', 'result', target.id],
    enabled: target.kind === 'result',
    gcTime: 0,
    staleTime: 0,
    queryFn: ({ signal }) => dashboard.result(target.id, signal),
  });
  const details = useQuery({
    queryKey: ['dashboard', 'details', target.id],
    enabled: target.kind === 'details',
    gcTime: 0,
    staleTime: 0,
    queryFn: async ({ signal }) => {
      let cursor: string | null = null;
      const visited = new Set<string | null>();
      do {
        visited.add(cursor);
        const page = await dashboard.conversations(cursor, signal);
        const row = page.items.find((r) => r.id === target.id);
        if (row && row.actions.includes('open_details') && row.recording_status === 'none')
          return row;
        cursor = page.next_cursor;
      } while (cursor && !visited.has(cursor));
      throw new Error('Unavailable');
    },
  });
  const local = (time: string) => new Date(time).toLocaleString(i18n.language);
  const detail = details.data,
    decision = result.data;
  const query = target.kind === 'details' ? details : result;
  return (
    <StaffViewShell {...nav}>
      <h1 className="text-thanks font-semibold">
        {t(target.kind === 'result' ? 'admin.tasks.openResult' : 'admin.tasks.open_details')}
      </h1>
      {query.isError ? (
        <p role="alert">{t('admin.tasks.unavailable')}</p>
      ) : query.isPending ? (
        <p role="status">{t('admin.tasks.loading')}</p>
      ) : detail ? (
        <>
          <p>{t('admin.tasks.noRecording')}</p>
          <dl>
            <dt>{t('admin.tasks.time')}</dt>
            <dd>{local(detail.started_at)}</dd>
            {detail.ended_at && (
              <>
                <dt>{t('admin.tasks.ended')}</dt>
                <dd>{local(detail.ended_at)}</dd>
                <dt>{t('admin.tasks.duration')}</dt>
                <dd>
                  {t('admin.tasks.minutes', {
                    n: durationMinutes(detail.started_at, detail.ended_at),
                  })}
                </dd>
              </>
            )}
            <dt>{t('admin.tasks.language')}</dt>
            <dd>{detail.customer_language ?? t('admin.tasks.unknown')}</dd>
            <dt>{t('admin.tasks.status')}</dt>
            <dd>{t(`admin.tasks.states.${detail.conversation_status}`)}</dd>
          </dl>
        </>
      ) : (
        decision && (
          <dl>
            <dt>{t('admin.tasks.assignment')}</dt>
            <dd>{decision.verification_id}</dd>
            <dt>{t('admin.tasks.status')}</dt>
            <dd>{t(`admin.archive.verification.state.${decision.outcome}`)}</dd>
            <dt>{t('admin.tasks.requested')}</dt>
            <dd>{local(decision.requested_at)}</dd>
            <dt>{t('admin.tasks.decided')}</dt>
            <dd>{local(decision.decided_at)}</dd>
            {decision.requested_by_name && (
              <>
                <dt>{t('admin.tasks.requester')}</dt>
                <dd>{decision.requested_by_name}</dd>
              </>
            )}
          </dl>
        )
      )}
    </StaffViewShell>
  );
}

function preferredArchiveVersions(
  preferred: number | undefined,
  usable: ReadonlySet<number>,
  advertised: number[],
  held: number[]
) {
  const choices = held.filter((version) => advertised.includes(version)).sort((a, b) => b - a);
  const ordered =
    preferred !== undefined && usable.has(preferred) && advertised.includes(preferred)
      ? [preferred, ...choices.filter((version) => version !== preferred)]
      : choices;
  // Gateway accepts up to 100 ranked personal versions per ordinary archive read.
  return ordered.length === 0 ? undefined : ordered.slice(0, 100);
}

function ArchiveKeyVersionChoice({
  alternatives,
  preferred,
  required,
  signingVersion,
  onChange,
}: Readonly<{
  alternatives: number[];
  preferred?: number;
  required: number[];
  signingVersion?: number;
  onChange: (version: number) => void;
}>) {
  const { t } = useTranslation();
  if (alternatives.length <= 1 || signingVersion) return null;
  return (
    <label className="flex flex-wrap items-center gap-2">
      {t('admin.tasks.preferredKeyVersion')}
      <select
        value={preferred && alternatives.includes(preferred) ? preferred : Math.max(...required)}
        onChange={(event) => onChange(Number(event.target.value))}
      >
        {alternatives.map((version) => (
          <option key={version} value={version}>
            {version}
          </option>
        ))}
      </select>
    </label>
  );
}

function nextLockedVersion(
  required: number[],
  preferred: number | undefined,
  unlocked: (version: number) => unknown
) {
  const locked = required.filter((version) => !unlocked(version));
  return preferred !== undefined && locked.includes(preferred) ? preferred : locked[0];
}

function sameVersions(known: number[], incoming: number[]) {
  return (
    known.length === incoming.length && known.every((version, index) => version === incoming[index])
  );
}

function unlockedAlternative(
  locked: number | undefined,
  preferred: number | undefined,
  alternatives: number[],
  unlocked: (version: number) => unknown
) {
  if (locked === undefined || preferred !== undefined) return undefined;
  return [...alternatives].reverse().find(unlocked);
}

function hasRequiredKeys(
  { versions, fingerprint }: { versions: number[]; fingerprint: Bytes | null },
  usableKeys: KeyInventory['versions']
) {
  return versions.every((version) =>
    usableKeys.some(
      (key) =>
        key.version === version && (fingerprint === null || equalBytes(key.fingerprint, fingerprint))
    )
  );
}

function useProtectedTaskAccess({
  target,
  owner,
  preferences,
  heldVersions,
  vaultGeneration,
  enabled,
}: Readonly<{
  target: TaskTarget;
  owner: KeyOwner | null;
  preferences: number[] | undefined;
  heldVersions: number[];
  vaultGeneration: number;
  enabled: boolean;
}>) {
  const { archive, reviews } = useServices();
  return useQuery({
    queryKey: [
      'dashboard',
      'access',
      target.kind,
      target.id,
      preferences,
      heldVersions,
      vaultGeneration,
    ],
    enabled,
    gcTime: 0,
    staleTime: 0,
    queryFn: async () => {
      if (target.kind === 'review') {
        const { record, opened } = await reviews.open(target.id);
        if (
          record.verificationId !== target.id ||
          record.reviewerSub !== owner?.userSub ||
          (record.status !== 'awaiting' && record.status !== 'in_review')
        )
          throw new Error('Unavailable');
        return {
          versions: [record.reviewerKeyVersion],
          alternatives: [],
          preferences: undefined,
          fingerprint: record.reviewerFingerprint,
          employeeSub: opened.conversation.employeeSub,
        };
      }
      const opened = await archive.open(target.id, preferences);
      if (opened.conversation.conversationId !== target.id || !opened.requiredKeyVersions?.length)
        throw new Error('Unavailable');
      return {
        versions: opened.requiredKeyVersions,
        alternatives: opened.availableKeyVersions ?? [],
        preferences,
        employeeSub: opened.conversation.employeeSub,
        fingerprint: null,
      };
    },
  });
}

function useArchiveKeyAvailability(owner: KeyOwner | null) {
  const { keyVault } = useServices();
  const inventory = useKeyInventory(owner);
  useVaultRevision();
  const usableKeys = (inventory.data?.versions ?? []).filter(
    (key) => key.state === 'active' || key.state === 'superseded'
  );
  const usableVersions = new Set(usableKeys.map((key) => key.version));
  // A successful unlock revalidates the chosen envelopes before mounting the viewer.
  const heldVersions = owner
    ? usableKeys.filter((key) => keyVault.version(owner, key.version)).map((key) => key.version)
    : [];
  return { inventory, usableKeys, usableVersions, heldVersions };
}

export function ProtectedDetail({
  target,
  onDone,
  ...nav
}: Readonly<{ target: TaskTarget; onDone: () => void } & StaffNav>) {
  const { keyVault } = useServices();
  const { t } = useTranslation();
  const owner = getAdminIdentity();
  const { inventory, usableKeys, usableVersions, heldVersions } = useArchiveKeyAvailability(owner);
  const [preferredVersion, setPreferredVersion] = useState<number>();
  const [advertised, setAdvertised] = useState<number[]>([]);
  const [signingVersion, setSigningVersion] = useState<number>();
  const preferences = preferredArchiveVersions(
    preferredVersion,
    usableVersions,
    advertised,
    heldVersions
  );
  const access = useProtectedTaskAccess({
    target,
    owner,
    preferences,
    heldVersions,
    vaultGeneration: keyVault.generation(),
    enabled: !!owner && !!inventory.data,
  });
  const needs = access.data;
  if (!owner || inventory.isError || access.isError)
    return (
      <StaffViewShell {...nav}>
        <p role="alert">{t('admin.tasks.unavailable')}</p>
      </StaffViewShell>
    );
  if (!needs || !inventory.data)
    return (
      <StaffViewShell {...nav}>
        <p role="status">{t('admin.tasks.loading')}</p>
      </StaffViewShell>
    );
  if (!sameVersions(advertised, needs.alternatives)) setAdvertised(needs.alternatives);
  const alternatives = needs.alternatives.filter((version) => usableVersions.has(version));
  const unlockedKey = (version: number) => keyVault.version(owner, version);
  const lockedVersion = nextLockedVersion(needs.versions, preferredVersion, unlockedKey);
  const heldAlternative = unlockedAlternative(
    lockedVersion,
    preferredVersion,
    alternatives,
    unlockedKey
  );
  if (heldAlternative !== undefined) setPreferredVersion(heldAlternative);
  const choice = (
    <ArchiveKeyVersionChoice
      alternatives={alternatives}
      preferred={preferredVersion}
      required={needs.versions}
      signingVersion={signingVersion}
      onChange={setPreferredVersion}
    />
  );
  return (
    <ProtectedTaskContent
      nav={nav}
      target={target}
      choice={choice}
      hasRequiredKeys={hasRequiredKeys(needs, usableKeys)}
      missing={signingVersion ?? lockedVersion}
      unlocked={unlockedKey(needs.versions[0])}
      preferences={needs.preferences}
      employeeSub={needs.employeeSub}
      setSigningVersion={setSigningVersion}
      onDone={onDone}
    />
  );
}

function ProtectedTaskContent({
  nav,
  target,
  choice,
  hasRequiredKeys,
  missing,
  unlocked,
  preferences,
  employeeSub,
  setSigningVersion,
  onDone,
}: Readonly<{
  nav: StaffNav;
  target: TaskTarget;
  choice: ReactNode;
  hasRequiredKeys: boolean;
  missing?: number;
  unlocked: UnlockedKeys | null;
  preferences?: number[];
  employeeSub: string;
  setSigningVersion: (version: number | undefined) => void;
  onDone: () => void;
}>) {
  const { t } = useTranslation();
  if (!hasRequiredKeys)
    return (
      <StaffViewShell {...nav}>
        {choice}
        <p role="alert">{t('admin.tasks.contact')}</p>
      </StaffViewShell>
    );
  if (missing)
    return (
      <KeysScreen
        {...nav}
        requestedVersion={missing}
        onUnlocked={() => setSigningVersion(undefined)}
      >
        {choice}
      </KeysScreen>
    );
  if (!unlocked) return null;
  return (
    <StaffViewShell {...nav}>
      {target.kind === 'review' ? (
        <ReviewScreen verificationId={target.id} unlocked={unlocked} onDone={onDone} />
      ) : (
        <PreferredKeyVersions.Provider value={preferences}>
          {choice}
          <UnlockSigningVersion.Provider value={setSigningVersion}>
            <ConversationViewer
              conversationId={target.id}
              employeeSub={employeeSub}
              unlocked={unlocked}
            />
          </UnlockSigningVersion.Provider>
        </PreferredKeyVersions.Provider>
      )}
    </StaffViewShell>
  );
}
