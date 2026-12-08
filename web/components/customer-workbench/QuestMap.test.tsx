// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R010
// Constitutional basis: C-001 (Human Override), C-049 (Honest Limitation), C-059

import { fireEvent, render, screen } from '@testing-library/react';
import type { Approval } from '@/lib/workbench/experience';
import { QuestMap } from './QuestMap';

const none: Approval[] = ['soon', 'soon', 'soon', 'soon', 'soon', 'soon', 'soon', 'soon'];

describe('QuestMap', () => {
  beforeEach(() => {
    document.documentElement.lang = 'en';
  });

  it('lights nothing and counts nothing when no stage has an approval record', () => {
    render(<QuestMap approvals={none} canOpen={none.map(() => false)} onOpen={jest.fn()} />);

    expect(screen.getByText('0 of 8 approved')).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: /Coming up/ })).toHaveLength(8);
    expect(screen.queryByRole('button', { name: /Approved by you/ })).not.toBeInTheDocument();
  });

  it('has no control that plays or advances the month: only approvals move it', () => {
    render(<QuestMap approvals={none} canOpen={none.map(() => false)} onOpen={jest.fn()} />);

    expect(screen.queryByRole('button', { name: /play|start a sample|carry on/i })).not.toBeInTheDocument();
  });

  it('stamps an approved checkpoint, shows one waiting for the customer, and leaves the rest coming up', () => {
    const approvals: Approval[] = ['approved', 'approved', 'waiting', 'soon', 'soon', 'soon', 'soon', 'soon'];
    render(
      <QuestMap
        approvals={approvals}
        canOpen={[true, true, true, false, false, false, false, false]}
        onOpen={jest.fn()}
      />
    );

    expect(screen.getByText('2 of 8 approved')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Checkpoint 1: Study events\. Approved by you/ })).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: /Checkpoint 3: Plan each post\. Waiting for your review/ })
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Checkpoint 4: Write the story\. Coming up/ })).toBeInTheDocument();
    expect(document.querySelectorAll('.wx-stamp')).toHaveLength(2);
    expect(document.querySelectorAll('.wx-parcel')).toHaveLength(1);
  });

  it('opens on the first checkpoint that is not approved, and says what a checkpoint is when one is picked', () => {
    const approvals: Approval[] = ['approved', 'waiting', 'soon', 'soon', 'soon', 'soon', 'soon', 'soon'];
    render(
      <QuestMap
        approvals={approvals}
        canOpen={[true, true, false, false, false, false, false, false]}
        onOpen={jest.fn()}
      />
    );

    expect(screen.getByRole('heading', { name: 'Checkpoint 2: Master theme' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Checkpoint 6: Release gate/ }));
    expect(screen.getByRole('heading', { name: 'Checkpoint 6: Release gate' })).toBeInTheDocument();
    expect(screen.getByText(/Only your yes opens this gate/)).toBeInTheDocument();
    expect(screen.getByText(/I show this checkpoint when its approval can be recorded/)).toBeInTheDocument();
  });

  it('offers the page to review only for a checkpoint that has one', () => {
    const onOpen = jest.fn();
    const approvals: Approval[] = ['waiting', 'soon', 'soon', 'soon', 'soon', 'soon', 'soon', 'soon'];
    render(
      <QuestMap
        approvals={approvals}
        canOpen={[true, false, false, false, false, false, false, false]}
        onOpen={onOpen}
      />
    );

    fireEvent.click(screen.getByRole('button', { name: 'Open the page to review' }));
    expect(onOpen).toHaveBeenCalledWith(0);
    fireEvent.click(screen.getByRole('button', { name: /Checkpoint 2: Master theme/ }));
    expect(screen.queryByRole('button', { name: 'Open the page to review' })).not.toBeInTheDocument();
  });
});
