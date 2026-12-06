import { useTranslation } from 'react-i18next';
import { RichText } from '@/ui/patterns/RichText';
import { DROPPED_RICH_TEXT_ELEMENTS } from '@/ui/patterns/richTextContent';

const HAN_TEXT_GAP = /(?<=[\p{Script_Extensions=Han}，；：！？（）“”‘’])\s+(?=[\p{Script_Extensions=Han}，；：！？（）“”‘’])/gu;

function normalize(text: string): string {
  // Wrapping Chinese text can introduce whitespace between otherwise adjacent characters.
  return text.replace(HAN_TEXT_GAP, '').replace(/\s+/gu, ' ').trim();
}

function visibleText(html: string | undefined): string {
  if (!html) return '';
  const { body } = new DOMParser().parseFromString(html, 'text/html');
  for (const element of body.querySelectorAll([...DROPPED_RICH_TEXT_ELEMENTS].join(','))) {
    element.remove();
  }
  // Preserve the boundaries rendered by RichText when flattening the markup.
  for (const element of body.querySelectorAll('p, ul, ol, li, br')) {
    element.before(' ');
    element.after(' ');
  }
  return normalize(body.textContent ?? '');
}

export function ConsentProse({ explanationHtml }: Readonly<{ explanationHtml?: string }>) {
  const { t } = useTranslation();
  const studioText = visibleText(explanationHtml);
  const usableHtml = studioText ? explanationHtml : undefined;
  const translationWarning = t('consent.translationWarning');
  const recordingNotice = t('consent.howTo');

  return (
    <div className="flex flex-col gap-5 text-body font-normal leading-prose tracking-prose text-fg-body">
      {usableHtml ? <RichText html={usableHtml} /> : <p>{t('consent.intro')}</p>}
      {usableHtml && !studioText.includes(normalize(translationWarning)) && (
        <p>{translationWarning}</p>
      )}
      {!studioText.includes(normalize(recordingNotice)) && <p>{recordingNotice}</p>}
    </div>
  );
}
