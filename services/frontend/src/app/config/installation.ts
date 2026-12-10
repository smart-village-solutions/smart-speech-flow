import { z } from 'zod';
import profile from './installation.json' with { type: 'json' };
import { isSafeHttpsUrl } from '../../core/http/url.ts';

const localAsset = z.string().regex(/^\/(?:[a-zA-Z0-9_-]+\/)*[a-zA-Z0-9_-]+\.[a-zA-Z0-9]+$/);
const legalUrl = z.string().refine(isSafeHttpsUrl).nullable();

const profileSchema = z.object({
  recordingMaxSeconds: z.number().int().positive().optional(),
  logo: localAsset.nullable(),
  icon: localAsset,
  touchIcon: localAsset.nullable(),
  footerLogos: z.array(z.object({ url: localAsset, alternativeText: z.string().trim().min(1) })),
  legal: z.object({
    imprintUrl: legalUrl,
    privacyPolicyUrl: legalUrl,
    accessibilityStatementUrl: legalUrl,
  }),
});

export const installation = profileSchema.parse(profile);
