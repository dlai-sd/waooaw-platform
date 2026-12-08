// Implements: work-contracts/WC-202-portal-layout-choices-and-guide.md WC202-R004, WC202-R009
// Constitutional basis: C-001 (Human Override), C-042 (Vocabulary Mandate), C-059 (Implementation Traceability)

import { act, fireEvent, render, screen } from '@testing-library/react';
import { LayoutChoiceProvider } from '@/components/shell/LayoutChoice';
import { EditSurface } from './EditSurface';

function renderSurface(edit: 'panel' | 'modal' | 'inline', onClose = jest.fn()) {
  const view = render(
    <LayoutChoiceProvider initial={{ edit }}>
      <button type="button">Opener</button>
      <EditSurface onClose={onClose} title="Change Primary location">
        <label>
          Value
          <input />
        </label>
        <button type="button">Save</button>
      </EditSurface>
    </LayoutChoiceProvider>
  );
  return { ...view, onClose };
}

describe('EditSurface', () => {
  it.each(['panel', 'modal', 'inline'] as const)('is one named dialog marked %s, with the same content', (edit) => {
    renderSurface(edit);
    const dialog = screen.getByRole('dialog', { name: 'Change Primary location' });
    expect(dialog).toHaveAttribute('data-edit', edit);
    expect(dialog.getAttribute('aria-modal')).toBe(edit === 'modal' ? 'true' : null);
    expect(screen.getByLabelText('Value')).toBeInTheDocument();
  });

  it('moves focus to the title and closes on Escape or the close button', () => {
    const { onClose } = renderSurface('panel');
    expect(screen.getByRole('heading', { name: 'Change Primary location' })).toHaveFocus();
    fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Escape' });
    fireEvent.click(screen.getByRole('button', { name: 'Close' }));
    expect(onClose).toHaveBeenCalledTimes(2);
  });

  it('returns focus to what opened it', () => {
    const opener = document.createElement('button');
    document.body.append(opener);
    opener.focus();
    const view = render(
      <LayoutChoiceProvider>
        <EditSurface onClose={jest.fn()} title="Edit">
          <p>Body</p>
        </EditSurface>
      </LayoutChoiceProvider>
    );
    view.unmount();
    expect(opener).toHaveFocus();
    opener.remove();
  });

  it('keeps focus inside the pop-up style, and lets the other styles leave', () => {
    renderSurface('modal');
    const dialog = screen.getByRole('dialog');
    const close = screen.getByRole('button', { name: 'Close' });
    const save = screen.getByRole('button', { name: 'Save' });
    save.focus();
    fireEvent.keyDown(dialog, { key: 'Tab' });
    expect(close).toHaveFocus();
    fireEvent.keyDown(dialog, { key: 'Tab', shiftKey: true });
    expect(save).toHaveFocus();
    fireEvent.keyDown(dialog, { key: 'a' });
  });

  it('does not trap focus in the side panel', () => {
    renderSurface('panel');
    const save = screen.getByRole('button', { name: 'Save' });
    save.focus();
    fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Tab' });
    expect(save).toHaveFocus();
  });

  it('changes presentation live when the person changes the choice', () => {
    renderSurface('panel');
    act(() => {
      window.dispatchEvent(
        new CustomEvent('waooaw:appearance', {
          detail: { layout: { dock: 'right', edit: 'inline', voice: 'both', sections: 'tabs' } },
        })
      );
    });
    expect(screen.getByRole('dialog')).toHaveAttribute('data-edit', 'inline');
  });
});
