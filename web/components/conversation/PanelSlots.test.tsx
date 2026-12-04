import { act, fireEvent, render, screen } from '@testing-library/react';
import { useState } from 'react';
import { PanelSlotsProvider, usePanelSlots, useRegisterPanelSlots } from './PanelSlots';

const rail = <nav>Stages</nav>;
const counts = { page: 0, reader: 0 };

function Page({ title }: { title: string }) {
  counts.page += 1;
  // A fresh object on every render, as a page would build it.
  useRegisterPanelSlots({
    relationshipId: 'relationship-one',
    stageTitle: title,
    rail,
    tools: null,
    aboveComposer: null,
  });
  return null;
}

function Reader() {
  counts.reader += 1;
  return <p data-testid="reader">{usePanelSlots()?.stageTitle ?? 'none'}</p>;
}

function Host() {
  const [title, setTitle] = useState('Start');
  const [shown, setShown] = useState(true);
  const [, rerender] = useState(0);
  return (
    <>
      <button onClick={() => rerender((value) => value + 1)} type="button">
        Render again
      </button>
      <button onClick={() => setTitle('Plan')} type="button">
        Change title
      </button>
      <button onClick={() => setShown(false)} type="button">
        Leave page
      </button>
      {shown ? <Page title={title} /> : null}
    </>
  );
}

describe('PanelSlots', () => {
  beforeEach(() => {
    counts.page = 0;
    counts.reader = 0;
  });

  it('is empty without a publishing page', () => {
    render(
      <PanelSlotsProvider>
        <Reader />
      </PanelSlotsProvider>
    );

    expect(screen.getByTestId('reader')).toHaveTextContent('none');
  });

  it('registers the published slots, updates them on change, and clears them on unmount', () => {
    render(
      <PanelSlotsProvider>
        <Host />
        <Reader />
      </PanelSlotsProvider>
    );
    expect(screen.getByTestId('reader')).toHaveTextContent('Start');

    fireEvent.click(screen.getByRole('button', { name: 'Change title' }));
    expect(screen.getByTestId('reader')).toHaveTextContent('Plan');

    fireEvent.click(screen.getByRole('button', { name: 'Leave page' }));
    expect(screen.getByTestId('reader')).toHaveTextContent('none');
  });

  it('does not loop or re-render readers when a page rebuilds equal slots', () => {
    render(
      <PanelSlotsProvider>
        <Host />
        <Reader />
      </PanelSlotsProvider>
    );
    const readerRenders = counts.reader;
    const pageRenders = counts.page;

    act(() => {
      fireEvent.click(screen.getByRole('button', { name: 'Render again' }));
    });

    expect(counts.page).toBe(pageRenders + 1);
    expect(counts.reader).toBe(readerRenders);
  });
});
