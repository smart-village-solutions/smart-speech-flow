import { useState, useSyncExternalStore } from 'react';
import { useTranslation } from 'react-i18next';
import {
  getAdminIdentity,
  hasPermission,
  subscribeToKeycloakAuthorization,
} from '@/app/auth/keycloak';
import { ConfirmDialog } from '@/ui/patterns/ConfirmDialog';
import { useKeyInventory } from './useKeyInventory';

export function RecordingKeySetupPrompt({
  visible,
  onOpenKeys,
}: Readonly<{ visible: boolean; onOpenKeys: () => void }>) {
  const { t } = useTranslation();
  const [dismissed, setDismissed] = useState(false);
  const canRequest = useSyncExternalStore(subscribeToKeycloakAuthorization, () =>
    hasPermission('ssf.recording.request')
  );
  const enabled = visible && canRequest && !dismissed;
  const inventory = useKeyInventory(getAdminIdentity(), enabled);
  if (!enabled || !inventory.isSuccess || inventory.data.activeVersion !== null) return null;

  return (
    <ConfirmDialog
      open
      title={t('admin.keys.recordingSetup.title')}
      body={t('admin.keys.recordingSetup.body')}
      confirmLabel={t('admin.keys.recordingSetup.action')}
      cancelLabel={t('admin.keys.recordingSetup.later')}
      onConfirm={() => {
        setDismissed(true);
        onOpenKeys();
      }}
      onCancel={() => setDismissed(true)}
    />
  );
}
