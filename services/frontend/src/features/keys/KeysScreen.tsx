import { useEffect, useRef, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useServices } from '@/app/providers/services';
import { useTranslation } from 'react-i18next';
import type { KeyOwner, UnlockedKeys } from '@/core/crypto/archive-crypto.port';
import type { KeyInventory } from '@/domain/recording/keyVersions';
import type { OwnKey } from '@/domain/recording/recording.types';
import { getAdminIdentity } from '@/app/auth/keycloak';
import { useFeedback } from '@/app/providers/feedback';
import { useScreenLocale } from '@/app/providers/locale';
import { AdminHeader } from '@/ui/patterns/AdminHeader';
import { ScreenShell } from '@/ui/patterns/ScreenShell';
import { PassphraseBackup } from './PassphraseBackup';
import { EnrolForm } from './EnrolForm';
import { FingerprintCard } from './FingerprintCard';
import { ReenrolPanel } from './ReenrolPanel';
import { UnlockForm } from './UnlockForm';
import { useKeyInventory, useVaultRevision } from './useKeyInventory';

function KeysPanel({
  requestedVersion,
  onUnlocked,
}: Readonly<{ requestedVersion?: number; onUnlocked?: () => void }>) {
  const owner = getAdminIdentity();
  const { recordingKeys } = useServices();
  const policy = useQuery({
    queryKey: ['recording', 'keyPolicy', owner?.tenantId, owner?.userSub],
    queryFn: () => recordingKeys.passphraseFileEnabled(),
    enabled: owner !== null,
    refetchOnWindowFocus: true,
  });
  const fileEnabled = policy.data === true && !policy.isError;
  if (policy.isPending && owner !== null) return null;
  // A policy or identity change discards transient passphrase input and backup offers.
  return (
    <KeysContent
      key={`${owner?.tenantId}:${owner?.userSub}:${fileEnabled}`}
      fileEnabled={fileEnabled}
      requestedVersion={requestedVersion}
      onUnlocked={onUnlocked}
    />
  );
}

function KeysContent({
  fileEnabled,
  requestedVersion,
  onUnlocked,
}: Readonly<{ fileEnabled: boolean; requestedVersion?: number; onUnlocked?: () => void }>) {
  const { t } = useTranslation();
  const owner = getAdminIdentity();
  const { inventory, selected, ownKey, setChosen, active, unlocked, isUnavailable, isPending } =
    useSelectedKey(owner, requestedVersion);
  const { backup, offerBackup, dismissBackup } = usePassphraseBackup(fileEnabled);
  if (owner === null || isUnavailable) {
    return (
      <p role="alert" className="text-note text-fg-status-alert">
        {t('admin.keys.unavailable')}
      </p>
    );
  }
  if (isPending || !inventory.data) return null;
  return (
    <>
      <KeyVersionPicker
        versions={inventory.data.versions}
        selected={selected}
        disabled={requestedVersion !== undefined}
        onChange={(version) => {
          setChosen(version);
          dismissBackup();
        }}
      />
      <KeyActions
        key={selected ?? 'new'}
        owner={owner}
        ownKey={ownKey.data ?? null}
        unlocked={unlocked}
        fileEnabled={fileEnabled}
        onPassphraseEntered={(value) => {
          offerBackup(value);
          onUnlocked?.();
        }}
        active={active}
      />
      {backup !== null && <PassphraseBackup passphrase={backup} onClose={dismissBackup} />}
    </>
  );
}

function useSelectedKey(owner: KeyOwner | null, requestedVersion: number | undefined) {
  const { keyVault, recordingKeys } = useServices();
  const inventory = useKeyInventory(owner);
  const [chosen, setChosen] = useState<number>();
  const selected = requestedVersion ?? chosen ?? inventory.data?.activeVersion;
  const binding = inventory.data?.versions.find(
    (k) => k.version === selected && (k.state === 'active' || k.state === 'superseded')
  );
  const ownKey = useQuery({
    queryKey: ['recording', 'versionBlob', owner?.tenantId, owner?.userSub, binding?.version],
    queryFn: () => recordingKeys.version(binding!.version),
    enabled: !!binding,
    gcTime: 0,
    staleTime: 0,
    refetchOnWindowFocus: false,
  });
  useVaultRevision();
  return {
    inventory,
    selected,
    ownKey,
    setChosen,
    active: binding?.state === 'active',
    unlocked: owner && binding ? keyVault.version(owner, binding.version) : null,
    isUnavailable: inventory.isError || ownKey.isError || Boolean(selected && !binding && !inventory.isPending),
    isPending: inventory.isPending || Boolean(binding && ownKey.isPending),
  };
}

function usePassphraseBackup(fileEnabled: boolean) {
  const { keyVault } = useServices();
  const [backup, setBackup] = useState<string | null>(null);
  const dismissBackup = () => setBackup(null);
  useEffect(() => keyVault.subscribe(() => setBackup(null)), [keyVault]);
  const offerBackup = (passphrase: string) => {
    if (fileEnabled) setBackup(passphrase);
  };
  return { backup, offerBackup, dismissBackup };
}

function KeyVersionPicker({
  versions,
  selected,
  disabled,
  onChange,
}: Readonly<{
  versions: KeyInventory['versions'];
  selected?: number | null;
  disabled: boolean;
  onChange: (version: number) => void;
}>) {
  const { t } = useTranslation();
  if (versions.length === 0) return null;
  return (
    <label>
      {t('admin.tasks.keyVersion')}{' '}
      <select
        aria-label={t('admin.tasks.keyVersion')}
        value={selected ?? ''}
        disabled={disabled}
        onChange={(event) => onChange(Number(event.target.value))}
      >
        {versions
          .filter((key) => key.state === 'active' || key.state === 'superseded')
          .map((key) => (
            <option key={key.version} value={key.version}>
              {key.version} · {t(`admin.tasks.${key.state}`)}
            </option>
          ))}
      </select>
    </label>
  );
}

interface KeyActionsProps {
  owner: KeyOwner;
  ownKey: OwnKey | null;
  unlocked: UnlockedKeys | null;
  fileEnabled: boolean;
  onPassphraseEntered: (passphrase: string) => void;
  active: boolean;
}

function KeyActions({
  owner,
  ownKey,
  unlocked,
  fileEnabled,
  onPassphraseEntered,
  active,
}: Readonly<KeyActionsProps>) {
  if (ownKey === null) {
    if (unlocked !== null) return <FingerprintCard keys={unlocked} />;
    return <EnrolForm owner={owner} onPassphraseEntered={onPassphraseEntered} />;
  }
  return (
    <>
      {unlocked === null ? (
        <UnlockForm
          owner={owner}
          ownKey={ownKey}
          fileEnabled={fileEnabled}
          onPassphraseEntered={onPassphraseEntered}
        />
      ) : (
        <FingerprintCard keys={unlocked} />
      )}
      {active && (
        <ReenrolPanel owner={owner} ownKey={ownKey} onPassphraseEntered={onPassphraseEntered} />
      )}
    </>
  );
}

interface KeysScreenProps {
  children?: React.ReactNode;
  onBack: () => void;
  onSignOut: () => void;
  requestedVersion?: number;
  onUnlocked?: () => void;
  accountUrl?: string;
  studioUrl?: string;
}

/** Personal access passphrase, historical key versions and external account settings. */
export function KeysScreen({
  children,
  onBack,
  onSignOut,
  requestedVersion,
  onUnlocked,
  accountUrl,
  studioUrl,
}: Readonly<KeysScreenProps>) {
  const { t } = useTranslation();
  const heading = useRef<HTMLHeadingElement>(null);
  const { openFeedback } = useFeedback();
  useScreenLocale('de');

  return (
    <ScreenShell>
      <AdminHeader
        onBack={onBack}
        onHome={onBack}
        onFeedback={() => openFeedback({ kind: 'staff', sessionId: null })}
        onOpenKeys={() => heading.current?.focus()}
        onSignOut={onSignOut}
        accountUrl={accountUrl}
        studioUrl={studioUrl}
      />
      <div className="flex flex-col gap-6 px-5 pb-16 pt-content-top">
        <div className="rounded-2xl border border-border-card bg-surface-card p-5">
          <h1
            ref={heading}
            tabIndex={-1}
            className="mb-1.5 text-thanks font-semibold text-fg-strong"
          >
            {t('admin.tasks.account')}
          </h1>
          <p className="text-note leading-chat text-fg-muted">{t('admin.tasks.keyIntro')}</p>
        </div>
        {accountUrl && (
          <a className="underline" href={accountUrl} target="_blank" rel="noreferrer">
            {t('admin.menu.accountSettings')}
          </a>
        )}
        {children}
        <KeysPanel requestedVersion={requestedVersion} onUnlocked={onUnlocked} />
      </div>
    </ScreenShell>
  );
}
