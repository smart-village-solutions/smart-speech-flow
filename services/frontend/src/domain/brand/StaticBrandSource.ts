import type { BrandId } from '@/app/config/env';
import { installation } from '@/app/config/installation';
import type { BrandSource } from './brand.port';
import type { BrandDefinition } from './brand.types';

export function createStaticBrandSource(defaultBrand: BrandId, profile = installation): BrandSource {
  const ids: BrandId[] = ['ssf', 'kassel'];
  const brands: BrandDefinition[] = ids.map((id) => ({
    id,
    legal: profile.legal,
    logo: profile.logo,
    footerLogos: profile.footerLogos,
  }));
  return {
    list: () => brands,
    getDefault: () => defaultBrand,
  };
}
