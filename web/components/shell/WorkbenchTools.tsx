'use client';

// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R013, R019
// Constitutional basis: C-001, C-042, C-059, C-063

import { Building2, CircleUserRound, SlidersHorizontal, Target } from 'lucide-react';
import { usePathname } from 'next/navigation';
import { useRef, type KeyboardEvent } from 'react';
import { setWorkTool, useWorkTool, WORK_TOOLS, type WorkTool } from '@/lib/workbench/tool';

const ICONS = { who: CircleUserRound, business: Building2, goals: Target, tune: SlidersHorizontal } as const;

// A workbench belongs to one agent relationship, so the tools appear only on that page.
const WORKBENCH_PATH = /^\/relationships\/[^/]+\/?$/;

export function WorkbenchTools() {
  const pathname = usePathname();
  const selected = useWorkTool() ?? 'business';
  const buttons = useRef<(HTMLButtonElement | null)[]>([]);
  if (!pathname || !WORKBENCH_PATH.test(pathname)) return null;

  function choose(tool: WorkTool) {
    setWorkTool(tool);
  }
  function onKeyDown(event: KeyboardEvent, index: number) {
    const last = WORK_TOOLS.length - 1;
    const next =
      event.key === 'ArrowRight'
        ? (index + 1) % WORK_TOOLS.length
        : event.key === 'ArrowLeft'
          ? (index + last) % WORK_TOOLS.length
          : event.key === 'Home'
            ? 0
            : event.key === 'End'
              ? last
              : null;
    if (next === null) return;
    event.preventDefault();
    choose(WORK_TOOLS[next].id);
    buttons.current[next]?.focus();
  }

  return (
    <div aria-label="Workbench tools" className="work-tools" role="tablist">
      {WORK_TOOLS.map((tool, index) => {
        const Icon = ICONS[tool.id];
        const active = selected === tool.id;
        return (
          <button
            aria-selected={active}
            className="work-tool"
            key={tool.id}
            onClick={() => choose(tool.id)}
            onKeyDown={(event) => onKeyDown(event, index)}
            ref={(element) => {
              buttons.current[index] = element;
            }}
            role="tab"
            tabIndex={active ? 0 : -1}
            type="button"
          >
            <Icon aria-hidden="true" size={18} />
            <span>{tool.label}</span>
          </button>
        );
      })}
    </div>
  );
}
