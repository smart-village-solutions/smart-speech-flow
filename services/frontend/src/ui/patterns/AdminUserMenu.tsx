import { useCallback, useState } from 'react';
import type { ReactNode } from 'react';
import {
  Archive,
  BadgeCheck,
  ClipboardCheck,
  ExternalLink,
  KeyRound,
  KeySquare,
  LifeBuoy,
  LogOut,
  ShieldCheck,
  User,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { cn } from '@/lib/cn';
import { IconButton } from '@/ui/primitives/IconButton';
import { useDismissOnOutsideTap } from '@/ui/hooks/useDismissOnOutsideTap';

const ROW =
  'focus-ring [--focus-ring-offset:-4px] flex h-menu-row w-full items-center justify-between px-4 text-note transition-colors duration-150';

interface MenuRowProps {
  label: string;
  onClick: () => void;
  className: string;
  children: ReactNode;
}

function MenuRow({ label, onClick, className, children }: Readonly<MenuRowProps>) {
  return (
    <button type="button" onClick={onClick} className={`${ROW} text-start ${className}`}>
      <span>{label}</span>
      {children}
    </button>
  );
}

interface MenuLinkProps {
  label: string;
  href: string;
  onClick: () => void;
}

/** Leaves SSF in a new tab so a live conversation behind the menu keeps running. */
function MenuLink({ label, href, onClick }: Readonly<MenuLinkProps>) {
  const { t } = useTranslation();

  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      onClick={onClick}
      className={`${ROW} text-fg-body hover:bg-surface-row-hover`}
    >
      <span>
        {label} <span className="sr-only">{t('admin.menu.opensInNewTab')}</span>
      </span>
      <ExternalLink aria-hidden size={16} strokeWidth={2} />
    </a>
  );
}

export interface AdminUserMenuProps {
  onSignOut: () => void;
  accountUrl?: string;
  studioUrl?: string;
  /** Personal archive keys; offered where the screen can switch to them. */
  onOpenKeys?: () => void;
  /** The recovery-key ceremony; offered to tenant administrators and custodians. */
  onOpenCeremony?: () => void;
  /** The employee's own recordings; offered to holders of a recording permission. */
  onOpenArchive?: () => void;
  /** The employee's own key recovery (#617b); offered to holders of a recording permission. */
  onOpenKeyRecovery?: () => void;
  /** Exceptional access: a supervisor's requests and a custodian's approvals (#617a). */
  onOpenRecoveryRequests?: () => void;
  onOpenRecoveryApprovals?: () => void;
  /** A reviewer's assignments (#619); offered to holders of `ssf.recording.review`. */
  onOpenReviews?: () => void;
}

/** Credentials are Keycloak's concern (#396): SSF only links to its account console. */
export function AdminUserMenu({
  onSignOut,
  accountUrl,
  studioUrl,
  onOpenKeys,
  onOpenCeremony,
  onOpenArchive,
  onOpenKeyRecovery,
  onOpenRecoveryRequests,
  onOpenRecoveryApprovals,
  onOpenReviews,
}: Readonly<AdminUserMenuProps>) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);

  const close = useCallback(() => setOpen(false), []);
  // In menu order; a screen whose callback is missing is not offered.
  const screens = [
    { label: 'admin.menu.archive', onOpen: onOpenArchive, Icon: Archive },
    { label: 'admin.menu.keyRecovery', onOpen: onOpenKeyRecovery, Icon: KeySquare },
    { label: 'admin.menu.recoveryRequests', onOpen: onOpenRecoveryRequests, Icon: LifeBuoy },
    { label: 'admin.menu.recoveryApprovals', onOpen: onOpenRecoveryApprovals, Icon: BadgeCheck },
    { label: 'admin.menu.reviews', onOpen: onOpenReviews, Icon: ClipboardCheck },
    { label: 'admin.menu.keys', onOpen: onOpenKeys, Icon: KeyRound },
    { label: 'admin.menu.ceremony', onOpen: onOpenCeremony, Icon: ShieldCheck },
  ].flatMap((entry) => (entry.onOpen ? [{ ...entry, onOpen: entry.onOpen }] : []));

  useDismissOnOutsideTap(open, close);

  return (
    <div className="relative" data-dismiss-keep="">
      <IconButton
        label={t('admin.menu.open')}
        onClick={() => (open ? close() : setOpen(true))}
        aria-expanded={open}
        className={cn(
          'group-data-[dark-surface=false]/header:[--focus-visible:var(--focus-visible-on-light)]',
          open
            ? 'bg-black/8 text-black group-data-[dark-surface=true]/header:bg-surface-card group-data-[dark-surface=true]/header:text-fg-strong'
            : 'text-black/50 hover:bg-black/8 hover:text-black group-data-[dark-surface=true]/header:text-fg-link group-data-[dark-surface=true]/header:hover:bg-surface-card group-data-[dark-surface=true]/header:hover:text-fg-strong'
        )}
      >
        <User size={16} strokeWidth={2} />
      </IconButton>

      {open && (
        <div className="absolute end-0 top-11 z-50 w-menu divide-y divide-border-divider overflow-hidden rounded-2xl border border-border-card bg-surface-card shadow-xl">
          {accountUrl && (
            <MenuLink label={t('admin.menu.accountSettings')} href={accountUrl} onClick={close} />
          )}

          {studioUrl && (
            <MenuLink label={t('admin.menu.openStudio')} href={studioUrl} onClick={close} />
          )}

          {screens.map(({ label, onOpen, Icon }) => (
            <MenuRow
              key={label}
              label={t(label)}
              onClick={() => {
                close();
                onOpen();
              }}
              className="text-fg-body hover:bg-surface-row-hover"
            >
              <Icon aria-hidden size={16} strokeWidth={2} />
            </MenuRow>
          ))}

          <MenuRow
            label={t('admin.menu.signOut')}
            onClick={onSignOut}
            className="text-fg-danger hover:bg-surface-danger-hover"
          >
            <LogOut aria-hidden size={16} strokeWidth={2} />
          </MenuRow>
        </div>
      )}
    </div>
  );
}
