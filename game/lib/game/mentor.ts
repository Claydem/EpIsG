/// <reference types="vite/client" />
import type { MentorMood } from './progression';
// Discover file names without fetching any image or URL module in the menu.
const images = import.meta.glob('/public/art/mentor/*.{png,webp}', {
  query: '?url',
  import: 'default',
});
// Missing variants borrow a compatible expression, not a duplicate image file.
const alternatives: Partial<Record<MentorMood, MentorMood[]>> = {
  explaining: ['thinking'],
  pleased: ['explaining'],
  frustrated: ['serious'],
  news: ['thinking'],
  'news-angry': ['frustrated', 'serious'],
  'news-shocked': ['serious'],
  bashful: ['serious'],
  'bashful-close': ['bashful', 'serious'],
};
export function mentorArt(mood: MentorMood, ghost: boolean): { src: string; drawnGhost: boolean } | null {
  const expressions = [mood, ...(alternatives[mood] ?? [])];
  const names = ghost
    ? [...expressions.map(name => `ghost-${name}`), 'ghost-neutral', ...expressions, 'neutral']
    : [...expressions, 'neutral'];
  for (const name of names)
    for (const ext of ['png', 'webp']) {
      const path = `/public/art/mentor/${name}.${ext}`;
      if (images[path]) return { src: path.slice('/public'.length), drawnGhost: name.startsWith('ghost-') };
    }
  return null;
}
export const MENTOR_NAME = 'Ваш покровитель';
