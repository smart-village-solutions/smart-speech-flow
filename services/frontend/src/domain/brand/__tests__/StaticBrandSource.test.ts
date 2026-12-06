import { describe, expect, it } from 'vitest';
import { createStaticBrandSource } from '@/domain/brand/StaticBrandSource';
import kasselProfile from '../../../../branding/kassel/installation.json';

describe('createStaticBrandSource', () => {
  it('lists both brands', () => {
    expect(
      createStaticBrandSource('ssf')
        .list()
        .map((brand) => brand.id)
    ).toEqual(['ssf', 'kassel']);
  });

  it('returns the configured default', () => {
    expect(createStaticBrandSource('kassel').getDefault()).toBe('kassel');
  });

  it('uses Kassel legal links only when that installation profile is loaded', () => {
    const [neutral, other] = createStaticBrandSource('ssf').list();
    const [ssf, kassel] = createStaticBrandSource('kassel', kasselProfile).list();

    expect(neutral.legal.imprintUrl).toBeNull();
    expect(other.legal.imprintUrl).toBeNull();
    expect(ssf.legal).toEqual(kassel.legal);
    expect(kassel.legal).toEqual({
      imprintUrl: 'https://www.kassel.de/impressum.php',
      privacyPolicyUrl: 'https://www.kassel.de/datenschutzerklaerung.php',
      accessibilityStatementUrl: 'https://www.kassel.de/erklaerung-zur-barrierefreiheit.php',
    });
  });
});
