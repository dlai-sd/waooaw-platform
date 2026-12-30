// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S02 (CSA-A08-02, P03-A03-01..03)
// Constitutional basis: C-001, C-059, C-063

import type { ReactNode } from 'react';
import type { ExperienceCopy } from '@/lib/experience/copy';
import { type RenderBlock, renderPlan } from '@/lib/experience/declarations';
import type { OutputDeclaration } from '@/lib/puzzle/declaration';

function blockIdentity(block: RenderBlock): string {
  if (block.type === 'text') return `text|${block.text}`;
  if (block.type === 'list') return `list|${block.items.map((item) => item.label).join(',')}`;
  if (block.type === 'native') return `native|${block.declaration.outputId}`;
  return `unavailable|${block.componentKind}`;
}

// Keys derived from content; a repeat gets an occurrence suffix so siblings stay unique and stable.
function stableKeys<T>(items: readonly T[], identity: (item: T) => string): { item: T; key: string }[] {
  const seen = new Map<string, number>();
  return items.map((item) => {
    const base = identity(item);
    const occurrence = (seen.get(base) ?? 0) + 1;
    seen.set(base, occurrence);
    return { item, key: `${base}#${occurrence}` };
  });
}

// Draws declared outputs by kind alone. A kind with an existing component is handed to `renderNative`; a kind nobody can
// draw becomes an inert, truthful "cannot be shown here yet" block with its fallback text and a safe way back.
export function ExperienceDeclarationRenderer({
  backHref,
  copy,
  declarations,
  renderNative,
}: {
  backHref?: string;
  copy: ExperienceCopy;
  declarations: readonly OutputDeclaration[];
  renderNative?: (declaration: OutputDeclaration) => ReactNode;
}) {
  if (declarations.length === 0) return <output>{copy.emptyOutcome}</output>;
  return (
    <div className="xp-declarations">
      {declarations.map((declaration) => {
        const plan = renderPlan(declaration);
        return (
          <section
            aria-label={plan.title || undefined}
            className="xp-declaration"
            key={plan.componentId + plan.outputId}
          >
            {plan.title ? <h3>{plan.title}</h3> : null}
            {stableKeys(plan.blocks, blockIdentity).map(({ item: block, key }) => {
              if (block.type === 'text') return <p key={key}>{block.text}</p>;
              if (block.type === 'list')
                return (
                  <ul key={key}>
                    {stableKeys(block.items, (item) => `${item.label}|${item.value}`).map(({ item, key: itemKey }) => (
                      <li key={itemKey}>
                        <span>{item.label}</span> <span>{item.value}</span>
                        {item.state ? <span className="xp-status"> [{item.state}]</span> : null}
                      </li>
                    ))}
                  </ul>
                );
              const native = block.type === 'native' ? renderNative?.(block.declaration) : null;
              if (native) return <div key={key}>{native}</div>;
              const kind = block.type === 'unavailable' ? block.componentKind : declaration.componentKind;
              return (
                <output className="xp-unavailable" data-testid="xp-unavailable" key={key}>
                  <p>
                    <span aria-hidden="true">⊘</span> {copy.unavailableOutput}
                  </p>
                  <p>
                    {copy.unavailableOutputKind}: <code>{kind}</code>
                  </p>
                  {block.type === 'unavailable'
                    ? stableKeys(block.fallbackText, (text) => text).map(({ item: text, key: textKey }) => (
                        <p key={textKey}>{text}</p>
                      ))
                    : null}
                  {backHref ? <a href={backHref}>{copy.openRelationship}</a> : null}
                </output>
              );
            })}
          </section>
        );
      })}
    </div>
  );
}
