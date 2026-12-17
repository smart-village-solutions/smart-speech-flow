import type { ReactNode } from 'react';
import { ArrowLeft, Home, Lightbulb, Moon, Sun } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { IconButton } from '@/ui/primitives/IconButton';
import { useTheme } from '@/app/providers/theme';
import { useBrand } from '@/app/providers/brand';
import { cn } from '@/lib/cn';
import { BrandLogo } from '@/ui/patterns/BrandLogo';
import { usePublicContent } from '@/features/content/usePublicContent';
import type { ContentMedia } from '@/domain/content/content.types';

interface AppHeaderProps {
  onBack: () => void;
  onHome: () => void;
  onFeedback?: () => void;
  /** The start page has no meaningful previous page or home destination. */
  showNavigation?: boolean;
  /** The admin header puts its user menu here, after the theme toggle. */
  trailing?: ReactNode;
  tenantLogo?: ContentMedia | null;
}

function HeaderLogo({
  tenantLogo,
  darkSurface,
}: Readonly<{ tenantLogo?: ContentMedia | null; darkSurface: boolean }>) {
  const { displayName, logo } = useBrand();
  const installationLogo = usePublicContent().content?.branding.logo;
  const studioLogo = tenantLogo ?? installationLogo;
  const logoUrl = studioLogo?.url ?? logo;

  if (logoUrl) {
    return (
      <img
        src={logoUrl}
        alt={studioLogo?.alternativeText || displayName}
        className="h-full w-full object-contain"
      />
    );
  }

  return (
    <BrandLogo
      className={cn(
        'h-[60px] w-[139px] self-center md:h-[72px] md:w-[167px]',
        darkSurface ? 'text-fg-strong' : 'text-black'
      )}
    />
  );
}

export function AppHeader({
  onBack,
  onHome,
  onFeedback,
  showNavigation = true,
  trailing,
  tenantLogo,
}: Readonly<AppHeaderProps>) {
  const { t } = useTranslation();
  const { brand } = useBrand();
  const { theme, toggleTheme } = useTheme();
  const darkHeader = brand === 'ssf' && theme === 'dark';
  const iconTone = darkHeader
    ? 'text-fg-link hover:bg-surface-card hover:text-fg-strong'
    : 'text-black/50 hover:bg-black/8 hover:text-black [--focus-visible:var(--focus-visible-on-light)]';

  return (
    // z-20, above the z-10 the status overlays use. `fixed` with a z-index makes
    // this a stacking context, so the user menu's own z-50 is scoped inside the
    // header and cannot lift it over a sibling: at an equal z-10 the overlay won
    // on document order alone, and painted straight over the open menu. The
    // header's z is therefore what decides it, not the menu's.
    <header
      data-dark-surface={darkHeader}
      className="group/header fixed inset-x-0 top-0 z-20 border-b border-black/10 bg-white shadow-[0_2px_6px_rgba(0,0,0,0.08)] data-[dark-surface=true]:border-border-card data-[dark-surface=true]:bg-surface-page"
    >
      <div className="mx-auto flex h-header max-w-app flex-wrap content-start items-center px-5 md:flex-nowrap">
        <div className="order-2 flex flex-1 items-center gap-3 sm:gap-6 md:order-1 md:flex-none">
          {showNavigation && (
            <>
              <button
                type="button"
                onClick={onBack}
                aria-label={t('header.back')}
                className={cn(
                  'ssf-relief-secondary hit-target relative flex items-center gap-1.5 rounded-row px-2 py-1 transition-colors duration-150',
                  darkHeader
                    ? 'text-fg-link hover:text-fg-strong'
                    : 'text-black/60 hover:text-black [--focus-visible:var(--focus-visible-on-light)]'
                )}
              >
                <ArrowLeft size={17} strokeWidth={2.5} className="rtl:-scale-x-100" />
                <span className="text-note font-medium tracking-back">{t('header.back')}</span>
              </button>

              <IconButton label={t('header.home')} onClick={onHome} className={iconTone}>
                <Home size={17} strokeWidth={2} />
              </IconButton>
            </>
          )}
        </div>

        <div className="order-1 flex h-header-logo w-full flex-none justify-center group-data-[keyboard=open]/shell:hidden md:order-2 md:h-full md:flex-1">
          <HeaderLogo tenantLogo={tenantLogo} darkSurface={darkHeader} />
        </div>

        <div className="order-3 flex flex-1 items-center justify-end gap-3 sm:gap-6 md:flex-none">
          {onFeedback && (
            <IconButton label={t('header.feedback')} onClick={onFeedback} className={iconTone}>
              <Lightbulb size={18} strokeWidth={2} />
            </IconButton>
          )}

          <IconButton label={t('header.theme')} onClick={toggleTheme} className={iconTone}>
            {theme === 'dark' ? (
              <Sun size={18} strokeWidth={2} />
            ) : (
              <Moon size={18} strokeWidth={2} />
            )}
          </IconButton>

          {trailing}
        </div>
      </div>
    </header>
  );
}
