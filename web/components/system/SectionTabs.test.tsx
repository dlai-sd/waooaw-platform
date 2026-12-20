// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R007, WC201-R009
// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R007
// Constitutional basis: C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

import { LayoutChoiceProvider } from '@/components/shell/LayoutChoice';
import { fireEvent, render, screen } from '@testing-library/react';
import { chooseLayout, SectionTabs, type Section } from './SectionTabs';

const sections: Section[] = ['one', 'two', 'three'].map((id, index) => ({
  id,
  label: `Section ${id}`,
  count: index === 1 ? '1 of 2' : undefined,
  content: <input aria-label={`field ${id}`} />,
}));

function renderTabs(layout: 'auto' | 'top' | 'left' = 'top') {
  return render(
    <SectionTabs idPrefix="t" label="Sections" layout={layout} pickerLabel="Section" sections={sections} />
  );
}

describe('SectionTabs', () => {
  it('shows one section at a time with the ARIA tab pattern', () => {
    renderTabs();
    expect(screen.getByRole('tablist', { name: 'Sections' })).toBeInTheDocument();
    const tabs = screen.getAllByRole('tab');
    expect(tabs.map((tab) => tab.getAttribute('aria-selected'))).toEqual(['true', 'false', 'false']);
    expect(tabs.map((tab) => tab.getAttribute('tabindex'))).toEqual(['0', '-1', '-1']);
    expect(screen.getByRole('tabpanel', { name: /Section one/ })).toBeVisible();
    expect(screen.getByLabelText('field two', { selector: 'input' })).not.toBeVisible();
    expect(screen.getByRole('tab', { name: /Section two/ })).toHaveTextContent('1 of 2');
  });

  it('keeps every section mounted, so nothing typed is lost between sections', () => {
    renderTabs();
    fireEvent.change(screen.getByLabelText('field one'), { target: { value: 'kept' } });
    fireEvent.click(screen.getByRole('tab', { name: /Section two/ }));
    expect(screen.getByLabelText('field two')).toBeVisible();
    fireEvent.click(screen.getByRole('tab', { name: /Section one/ }));
    expect(screen.getByLabelText('field one')).toHaveValue('kept');
  });

  it('moves with the arrow keys, Home and End, and wraps around', () => {
    renderTabs();
    const first = screen.getByRole('tab', { name: /Section one/ });
    first.focus();
    fireEvent.keyDown(first, { key: 'ArrowRight' });
    expect(screen.getByRole('tab', { name: /Section two/ })).toHaveFocus();
    fireEvent.keyDown(screen.getByRole('tab', { name: /Section two/ }), { key: 'End' });
    expect(screen.getByRole('tab', { name: /Section three/ })).toHaveFocus();
    fireEvent.keyDown(screen.getByRole('tab', { name: /Section three/ }), { key: 'ArrowRight' });
    expect(screen.getByRole('tab', { name: /Section one/ })).toHaveFocus();
    fireEvent.keyDown(screen.getByRole('tab', { name: /Section one/ }), { key: 'ArrowLeft' });
    expect(screen.getByRole('tab', { name: /Section three/ })).toHaveFocus();
    fireEvent.keyDown(screen.getByRole('tab', { name: /Section three/ }), { key: 'Home' });
    expect(screen.getByRole('tab', { name: /Section one/ })).toHaveFocus();
    fireEvent.keyDown(screen.getByRole('tab', { name: /Section one/ }), { key: 'x' });
    expect(screen.getByRole('tab', { name: /Section one/ })).toHaveFocus();
  });

  it('uses the up and down keys when the tabs stand on the left', () => {
    renderTabs('left');
    expect(screen.getByRole('tablist')).toHaveAttribute('aria-orientation', 'vertical');
    const first = screen.getByRole('tab', { name: /Section one/ });
    first.focus();
    fireEvent.keyDown(first, { key: 'ArrowDown' });
    expect(screen.getByRole('tab', { name: /Section two/ })).toHaveFocus();
    fireEvent.keyDown(screen.getByRole('tab', { name: /Section two/ }), { key: 'ArrowUp' });
    expect(screen.getByRole('tab', { name: /Section one/ })).toHaveFocus();
  });

  it('marks five or more automatic sections as side tabs from the first paint, so measuring the width later moves nothing (WC-222 R006)', () => {
    const many: Section[] = ['a', 'b', 'c', 'd', 'e'].map((id) => ({ id, label: id, content: <p>{id}</p> }));
    const { container, rerender } = render(
      <SectionTabs idPrefix="m" label="Sections" layout="auto" pickerLabel="Section" sections={many} />
    );
    expect(container.querySelector('.section-tabs-host > .section-tabs')?.getAttribute('data-presume-left')).toBe(
      'true'
    );

    rerender(<SectionTabs idPrefix="m" label="Sections" layout="top" pickerLabel="Section" sections={many} />);
    expect(container.querySelector('.section-tabs')?.hasAttribute('data-presume-left')).toBe(false);
    rerender(
      <SectionTabs idPrefix="m" label="Sections" layout="auto" pickerLabel="Section" sections={many.slice(0, 3)} />
    );
    expect(container.querySelector('.section-tabs')?.hasAttribute('data-presume-left')).toBe(false);
  });
});

describe('chooseLayout', () => {
  it('shows a select on narrow spaces so nothing scrolls sideways', () => {
    expect(chooseLayout('auto', 400, 5)).toBe('select');
    expect(chooseLayout('left', 400, 5)).toBe('select');
  });

  it('puts five or more sections on the left when there is room, otherwise on top', () => {
    expect(chooseLayout('auto', 1000, 5)).toBe('left');
    expect(chooseLayout('auto', 1000, 3)).toBe('top');
    expect(chooseLayout('auto', 650, 5)).toBe('top');
    expect(chooseLayout('top', 1000, 5)).toBe('top');
    expect(chooseLayout('left', 650, 5)).toBe('top');
    expect(chooseLayout('left', 1000, 2)).toBe('left');
  });

  it('shows the safe top row before the width is known', () => {
    expect(chooseLayout('auto', 0, 5)).toBe('top');
  });
});

describe('SectionTabs on a narrow space', () => {
  const original = globalThis.ResizeObserver;
  afterEach(() => {
    globalThis.ResizeObserver = original;
  });

  it('becomes a labelled select that switches sections', () => {
    class Narrow {
      constructor(private readonly callback: ResizeObserverCallback) {}
      observe() {
        this.callback([{ contentRect: { width: 360 } } as ResizeObserverEntry], this as unknown as ResizeObserver);
      }
      disconnect() {}
      unobserve() {}
    }
    globalThis.ResizeObserver = Narrow as unknown as typeof ResizeObserver;
    renderTabs('auto');
    const picker = screen.getByLabelText('Section', { selector: 'select' });
    expect(screen.queryByRole('tablist')).not.toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Section two (1 of 2)' })).toBeInTheDocument();
    fireEvent.change(picker, { target: { value: 'two' } });
    expect(screen.getByLabelText('field two')).toBeVisible();
    expect(screen.getByRole('region', { name: 'Section two' })).toBeVisible();
  });
});

describe('SectionTabs step by step (WC202-R007)', () => {
  const words = { back: 'Back', next: 'Next', counter: 'Step {current} of {total}' };

  function renderSteps(choice: 'steps' | 'tabs' = 'steps', withWords = true) {
    return render(
      <LayoutChoiceProvider initial={{ sections: choice }}>
        <SectionTabs
          idPrefix="s"
          label="Sections"
          pickerLabel="Section"
          sections={sections}
          stepWords={withWords ? words : undefined}
        />
      </LayoutChoiceProvider>
    );
  }

  it('shows one section with a position line, Back and Next, and no tabs', () => {
    renderSteps();
    expect(screen.queryByRole('tablist')).not.toBeInTheDocument();
    expect(screen.getByText(/Step 1 of 3/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Back' })).toBeDisabled();
    expect(screen.getByRole('region', { name: 'Section one' })).toBeVisible();
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(screen.getByText(/Step 2 of 3/)).toBeInTheDocument();
    expect(screen.getByLabelText('field two')).toBeVisible();
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled();
    fireEvent.click(screen.getByRole('button', { name: 'Back' }));
    expect(screen.getByText(/Step 2 of 3/)).toBeInTheDocument();
  });

  it('keeps every section mounted so nothing typed is lost between steps', () => {
    renderSteps();
    fireEvent.change(screen.getByLabelText('field one'), { target: { value: 'kept' } });
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    fireEvent.click(screen.getByRole('button', { name: 'Back' }));
    expect(screen.getByLabelText('field one')).toHaveValue('kept');
  });

  it('shows tabs when the person chose tabs, or when no step words are given', () => {
    renderSteps('tabs');
    expect(screen.getByRole('tablist')).toBeInTheDocument();
  });

  it('shows tabs without step words even when steps are chosen', () => {
    renderSteps('steps', false);
    expect(screen.getByRole('tablist')).toBeInTheDocument();
  });
});
