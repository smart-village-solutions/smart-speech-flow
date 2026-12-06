import { cn } from '@/lib/cn';
import { useBrand } from '@/app/providers/brand';
import ssfLogoPaths from '@/ui/assets/ssfLogoPaths';

interface BrandLogoProps {
  className?: string;
}

/**
 * The SSF mark is inline SVG so it inherits the theme foreground. All 18 paths
 * share currentColor with no opacity, so their paint order is immaterial.
 */
export function BrandLogo({ className }: Readonly<BrandLogoProps>) {
  const { logo, displayName } = useBrand();

  if (logo) {
    return (
      <img
        src={logo}
        alt={displayName}
        className={cn('h-8 object-contain', className)}
      />
    );
  }

  return (
    <svg
      className={cn('h-[46px] w-[107px]', className)}
      viewBox="0 0 106.566 46"
      fill="none"
      preserveAspectRatio="xMidYMid meet"
      role="img"
      aria-label={displayName}
    >
      {Object.entries(ssfLogoPaths).map(([key, d]) => (
        <path key={key} d={d} fill="currentColor" />
      ))}
    </svg>
  );
}
