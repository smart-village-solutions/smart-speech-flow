import type { ReactNode } from 'react';
import { useBrand } from '@/app/providers/brand';
import './StartPageFooter.css';

interface StartPageFooterProps {
  /** A row below the funding logos; the start and login pages put the legal links here. */
  legal?: ReactNode;
}

export function StartPageFooter({ legal }: Readonly<StartPageFooterProps>) {
  const { footerLogos } = useBrand();
  return (
    <footer className="start-page-footer relative start-1/2 mt-auto w-screen shrink-0 -translate-x-1/2 bg-white shadow-[0_-2px_6px_rgba(0,0,0,0.08)] rtl:translate-x-1/2">
      {footerLogos.length > 0 && (
        <div className="mx-auto grid w-full max-w-app grid-cols-2 items-center gap-x-4 px-5 py-6 sm:gap-x-12 sm:px-8 lg:gap-x-28 lg:px-12">
          {footerLogos.map(({ url, alternativeText }) => (
            <img
              key={url}
              src={url}
              alt={alternativeText}
              className="h-auto w-full max-w-[389px] odd:justify-self-start even:justify-self-end"
            />
          ))}
        </div>
      )}
      {legal}
    </footer>
  );
}
