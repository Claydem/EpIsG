import {
  Children,
  cloneElement,
  isValidElement,
  type ReactNode,
  type ReactElement,
} from 'react';
import { t } from '@/lib/game/i18n';

/** Translates view text before React renders it; never mutates DOM or game state. */
export function localize(node: ReactNode): ReactNode {
  if (typeof node === 'string') return t(node);
  if (Array.isArray(node)) return Children.map(node, localize);
  if (!isValidElement(node)) return node;
  const element = node as ReactElement<Record<string, unknown>>;
  const props = element.props;
  if (props['data-localize'] === 'off') return element;
  const next: Record<string, unknown> = {};
  if (props.children !== undefined)
    next.children = localize(props.children as ReactNode);
  for (const name of ['title', 'aria-label', 'alt', 'placeholder'])
    if (typeof props[name] === 'string') next[name] = t(props[name] as string);
  return cloneElement(element, next);
}
