import { type ReactNode, useEffect, useState, useSyncExternalStore } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { z } from 'zod';
import {
  getAccountConsoleUrl,
  getAdminIdentity,
  hasPermission,
  subscribeToKeycloakAuthorization,
} from '@/app/auth/keycloak';
import { useServices } from '@/app/providers/services';
import { AdminDashboardScreen } from '@/features/admin/AdminDashboardScreen';
import { AdminSessionScreen } from '@/features/admin/AdminSessionScreen';
import { KeysScreen } from '@/features/keys/KeysScreen';
import { RecordingKeySetupPrompt } from '@/features/keys/RecordingKeySetupPrompt';
import { INBOX_QUERY, REVIEW_PERMISSION } from '@/features/review/useReviews';
import { initialFilters, OVERVIEW } from './filterRows';
import { actionStyle } from './TaskTable';
import { ConversationTable, ReviewTable, type TaskTarget } from './TaskLists';
import { MetadataDetail, ProtectedDetail, type StaffNav } from './TaskDetail';

const filters = z.object({
  language: z.string().max(64),
  status: z.string().max(64),
  order: z.enum(['newest', 'oldest']),
});
const remembered = z.object({
  owner: z.string(),
  tab: z.enum(['conversations', 'reviews']),
  account: z.boolean(),
  target: z
    .object({
      kind: z.enum(['review', 'recording', 'session', 'result', 'details']),
      id: z.string().min(1).max(256),
    })
    .refine(({ kind, id }) => {
      if (kind === 'session') return /^[A-Z0-9]{8}$/.test(id);
      if (kind === 'details') return /^[a-zA-Z0-9_-]+$/.test(id);
      return z.uuid().safeParse(id).success;
    })
    .nullable(),
  conversations: filters,
  reviews: filters,
});
function restore(raw: string | null, owner: string) {
  try {
    const state = remembered.safeParse(JSON.parse(raw ?? 'null'));
    if (state.success && state.data.owner === owner) return state.data;
  } catch {
    /* Unrecognised or obsolete redirect reference. */
  }
  return {
    owner,
    tab: 'conversations' as const,
    account: raw === 'keys',
    target: null,
    conversations: initialFilters,
    reviews: initialFilters,
  };
}

export function TaskWorkspace({
  onSignOut,
  studioUrl,
  onLocationChange,
}: Readonly<{
  onSignOut: () => void;
  studioUrl?: string;
  onLocationChange?: (location: string) => void;
}>) {
  const { resume } = useServices();
  const client = useQueryClient();
  const owner = JSON.stringify(getAdminIdentity());
  const [start] = useState(() => restore(owner === 'null' ? null : resume.take(), owner));
  const [target, setTarget] = useState<TaskTarget | null>(start.target);
  const [account, setAccount] = useState(start.account);
  const [conversations, setConversations] = useState(start.conversations);
  const { tab, reviews, canReview, allowed, setTab, setReviews } = useReviewWorkspace(
    start,
    target,
    setTarget
  );
  const showReviews = canReview && tab === 'reviews';
  const back = () => {
    setTarget(null);
    setAccount(false);
  };
  const done = () => {
    void client.invalidateQueries({ queryKey: INBOX_QUERY });
    void client.invalidateQueries({ queryKey: OVERVIEW });
    back();
  };
  const nav = {
    onBack: back,
    onOpenKeys: () => setAccount(true),
    onSignOut,
    studioUrl,
    accountUrl: getAccountConsoleUrl() ?? undefined,
  };
  useEffect(() => {
    if (owner !== 'null') {
      onLocationChange?.(
        JSON.stringify({ owner, tab, account, target: allowed, conversations, reviews })
      );
    }
  }, [onLocationChange, owner, tab, account, allowed, conversations, reviews]);
  return (
    <>
      <TaskWorkspaceScreen
        target={allowed}
        account={account}
        closeAccount={() => setAccount(false)}
        nav={nav}
        onDone={done}
      >
        <AdminDashboardScreen
          {...nav}
          onEnterSession={(id) => setTarget({ kind: 'session', id })}
          conversationView={!showReviews}
          navigation={canReview && <TaskTabs tab={tab} onChange={setTab} />}
        >
          {showReviews ? (
            <ReviewTable filters={reviews} onChange={setReviews} open={setTarget} />
          ) : (
            <ConversationTable filters={conversations} onChange={setConversations} open={setTarget} />
          )}
        </AdminDashboardScreen>
      </TaskWorkspaceScreen>
      <RecordingKeySetupPrompt visible={!account} onOpenKeys={nav.onOpenKeys} />
    </>
  );
}

function useReviewWorkspace(
  start: ReturnType<typeof restore>,
  target: TaskTarget | null,
  setTarget: (target: TaskTarget | null) => void
) {
  const client = useQueryClient();
  const [tab, setTab] = useState<TaskTab>(start.tab);
  const [reviews, setReviews] = useState(start.reviews);
  const canReview = useSyncExternalStore(subscribeToKeycloakAuthorization, () =>
    hasPermission(REVIEW_PERMISSION)
  );
  const reviewTarget = target?.kind === 'review' || target?.kind === 'result';
  const [previousPermission, setPreviousPermission] = useState<boolean | null>(null);
  if (previousPermission !== canReview) {
    setPreviousPermission(canReview);
    if (!canReview) {
      setTab('conversations');
      setReviews(initialFilters);
      if (reviewTarget) setTarget(null);
    }
  }
  useEffect(() => {
    if (canReview) return;
    client.removeQueries({ queryKey: ['reviews'] });
    client.removeQueries({ queryKey: ['dashboard', 'access', 'review'] });
  }, [canReview, client]);
  const allowed = reviewTarget && !canReview ? null : target;
  return { tab, reviews, canReview, allowed, setTab, setReviews };
}

type TaskTab = 'conversations' | 'reviews';

function TaskTabs({
  tab,
  onChange,
}: Readonly<{ tab: TaskTab; onChange: (tab: TaskTab) => void }>) {
  const { t } = useTranslation();
  return (
    <nav aria-label={t('admin.tasks.views')} className="flex flex-wrap gap-2">
      {(['conversations', 'reviews'] as const).map((key) => (
        <button
          key={key}
          className={actionStyle}
          aria-pressed={tab === key}
          onClick={() => onChange(key)}
        >
          {t(`admin.tasks.${key}`)}
        </button>
      ))}
    </nav>
  );
}

function TaskWorkspaceScreen({
  target,
  account,
  closeAccount,
  nav,
  onDone,
  children,
}: Readonly<{
  target: TaskTarget | null;
  account: boolean;
  closeAccount: () => void;
  nav: StaffNav;
  onDone: () => void;
  children: ReactNode;
}>) {
  const accountScreen = account ? <KeysScreen {...nav} onBack={closeAccount} /> : null;
  if (target?.kind === 'session') {
    // The mounted session owns the socket, microphone and unsent draft.
    return (
      <>
        <div hidden={account} inert={account}>
          <AdminSessionScreen key={target.id} {...nav} sessionId={target.id} onLeave={onDone} />
        </div>
        {accountScreen}
      </>
    );
  }
  if (accountScreen) return accountScreen;
  if (target === null) return children;
  if (target.kind === 'recording' || target.kind === 'review') {
    return <ProtectedDetail key={target.id} target={target} {...nav} onDone={onDone} />;
  }
  return <MetadataDetail key={target.id} target={target} {...nav} />;
}
