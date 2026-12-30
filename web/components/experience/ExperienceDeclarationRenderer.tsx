// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S02 (CSA-A08-02, P03-A03-01..03)
// Constitutional basis: C-001, C-059, C-063

import type { ReactNode } from 'react';
import type { ExperienceCopy } from '@/lib/experience/copy';
import { renderPlan } from '@/lib/experience/declarations';
import type { OutputDeclaration } from '@/lib/puzzle/declaration';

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
  if (declarations.length === 0) return <p role="status">{copy.emptyOutcome}</p>;
  return (
    <div className="xp-declarations">
      {declarations.map((declaration) => {
        const plan = renderPlan(declaration);
        return (
          <section aria-label={plan.title || undefined} className="xp-declaration" key={plan.componentId + plan.outputId}>
            {plan.title ? <h3>{plan.title}</h3> : null}
            {plan.blocks.map((block, index) => {
              if (block.type === 'text') return <p key={index}>{block.text}</p>;
              if (block.type === 'list')
                return (
                  <ul key={index}>
                    {block.items.map((item, itemIndex) => (
                      <li key={itemIndex}>
                        <span>{item.label}</span> <span>{item.value}</span>
                        {item.state ? <span className="xp-status"> [{item.state}]</span> : null}
                      </li>
                    ))}
                  </ul>
                );
              const native = block.type === 'native' ? renderNative?.(block.declaration) : null;
              if (native) return <div key={index}>{native}</div>;
              const kind = block.type === 'unavailable' ? block.componentKind : declaration.componentKind;
              return (
                <div className="xp-unavailable" data-testid="xp-unavailable" key={index} role="status">
                  <p>
                    <span aria-hidden="true">⊘</span> {copy.unavailableOutput}
                  </p>
                  <p>
                    {copy.unavailableOutputKind}: <code>{kind}</code>
                  </p>
                  {block.type === 'unavailable' ? block.fallbackText.map((text, textIndex) => <p key={textIndex}>{text}</p>) : null}
                  {backHref ? <a href={backHref}>{copy.openRelationship}</a> : null}
                </div>
              );
            })}
          </section>
        );
      })}
    </div>
  );
}
