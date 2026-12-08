// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R003, WC205-R005, WC205-R006
// Constitutional basis: C-001, C-042, C-049, C-059

import { act, fireEvent, render, screen, within } from '@testing-library/react';
import { subscribeNotices, type ConversationNotice } from '@/lib/conversation/notices';
import { resetExpertForTest } from '@/lib/workbench/expert';
import { WhoAmISlides, type WhoAmIProps } from './WhoAmISlides';

const relationshipId = '77699132-98cf-4cb2-b53d-6a2e1f0c7f92';

function props(over: Partial<WhoAmIProps> = {}): WhoAmIProps {
  return {
    relationshipId,
    lifecycle: ['current', 'todo', 'todo', 'todo', 'todo', 'todo', 'todo'],
    goals: [
      { label: 'Customer profiling', state: 'confirmed', text: 'goal confirmed' },
      { label: 'Visual and video content', state: 'none', text: 'goal not set yet' },
    ],
    approvals: ['approved', 'waiting', 'soon', 'soon', 'soon', 'soon', 'soon', 'soon'],
    canOpen: [true, true, false, false, false, false, false, false],
    tune: { hasResult: false, suggestions: 0, waiting: 0 },
    onTool: jest.fn(),
    onOpenCheckpoint: jest.fn(),
    ...over,
  };
}

describe('WhoAmISlides', () => {
  const notices: ConversationNotice[] = [];
  let stop: () => void;

  beforeEach(() => {
    document.documentElement.lang = 'en';
    window.localStorage.clear();
    resetExpertForTest();
    notices.length = 0;
    stop = subscribeNotices((notice) => notices.push(notice));
    global.fetch = jest.fn(async () => ({ ok: true, json: async () => ({}) })) as never;
  });
  afterEach(() => stop());

  it('asks the customer to name the professional first, with the family name as the default and ideas to pick', () => {
    render(<WhoAmISlides {...props()} />);

    expect(screen.getByRole('heading', { name: 'Hello! I am so happy you chose me' })).toBeInTheDocument();
    expect(screen.getByLabelText('My name')).toHaveValue('WOW-DMA');
    const ideas = within(screen.getByRole('group', { name: 'Name ideas' }));
    fireEvent.click(ideas.getByRole('button', { name: 'Mitra' }));
    expect(screen.getByLabelText('My name')).toHaveValue('Mitra');
  });

  it('refuses a name that is not allowed and shows a gentle message', () => {
    render(<WhoAmISlides {...props()} />);

    fireEvent.change(screen.getByLabelText('My name'), { target: { value: 'x' } });
    fireEvent.click(screen.getByRole('button', { name: 'That is my name' }));

    expect(screen.getByRole('alert')).toHaveTextContent('Please use 2 to 24 letters or numbers.');
  });

  it('keeps the chosen name, thanks the customer in the conversation, and greets them by name', async () => {
    const onTool = jest.fn();
    render(<WhoAmISlides {...props({ onTool })} />);

    fireEvent.change(screen.getByLabelText('My name'), { target: { value: 'Mitra' } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'That is my name' }));
    });

    expect(screen.getByRole('heading', { name: 'Hello, I am Mitra!' })).toBeInTheDocument();
    expect(notices).toHaveLength(1);
    expect(notices[0].text).toContain('Mitra, I love it!');
    notices[0].action?.run();
    expect(onTool).toHaveBeenCalledWith('business');
  });

  it('can be skipped, so naming is encouraged and never required', () => {
    render(<WhoAmISlides {...props()} />);

    fireEvent.click(screen.getByRole('button', { name: 'Skip for now' }));

    expect(screen.queryByLabelText('My name')).not.toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /Who I am/ })).toBeInTheDocument();
  });

  it('closes the welcome and leaves Rename me', async () => {
    render(<WhoAmISlides {...props()} />);
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'That is my name' }));
    });

    fireEvent.click(screen.getByRole('button', { name: 'Hide this welcome' }));

    expect(screen.queryByRole('heading', { name: /Hello, I am/ })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Rename me' }));
    expect(screen.getByLabelText('My name')).toBeInTheDocument();
  });

  it('has five slides and one forward control: round arrows, never a second Next', () => {
    render(<WhoAmISlides {...props()} />);

    const tabs = screen.getAllByRole('tab');
    expect(tabs.map((tab) => tab.textContent?.replace(/\d$/, ''))).toEqual([
      'Who I am',
      'Induction',
      'Goals',
      'Tune my performance',
      'What I never do without your approval',
    ]);
    expect(screen.queryAllByRole('button', { name: /^Next:/ })).toHaveLength(0);
    const forward = screen.getByRole('button', { name: 'Next step: Induction' });
    expect(forward).toBeEnabled();
    expect(screen.getByRole('button', { name: 'Previous step' })).toBeDisabled();
    expect(screen.getByText('Step 1 of 5: Who I am')).toBeInTheDocument();

    fireEvent.click(forward);
    expect(screen.getByRole('tab', { name: /Induction/ })).toHaveAttribute('aria-selected', 'true');
  });

  it('shows the lifecycle as seven stages from real state and opens the real page of a stage', () => {
    const onTool = jest.fn();
    render(
      <WhoAmISlides {...props({ onTool, lifecycle: ['done', 'current', 'todo', 'todo', 'todo', 'todo', 'todo'] })} />
    );
    fireEvent.click(screen.getByRole('tab', { name: /Induction/ }));

    expect(screen.getByRole('group', { name: /I am at stage 2: Teach me/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Checkpoint 1: Name me\. Done/ })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Take me there' }));
    expect(onTool).toHaveBeenCalledWith('business');
  });

  it('lists the goals the platform holds and says which are approved', () => {
    render(<WhoAmISlides {...props()} />);
    fireEvent.click(screen.getByRole('tab', { name: /Goals/ }));

    expect(screen.getByText('1 of 2 goals approved')).toBeInTheDocument();
    expect(screen.getByText('Customer profiling')).toBeInTheDocument();
    expect(screen.getAllByText('Not set')).toHaveLength(1);
  });

  it('explains Emergency Stop with a decoration that cannot be operated or mistaken for the real switch', () => {
    render(<WhoAmISlides {...props()} />);
    fireEvent.click(screen.getByRole('tab', { name: /What I never do/ }));

    expect(screen.getByRole('heading', { name: 'Emergency Stop, with one click' })).toBeInTheDocument();
    expect(screen.queryByRole('switch')).not.toBeInTheDocument();
    expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
    expect(document.querySelector('.wx-miniswitch')).toHaveAttribute('aria-hidden', 'true');
    expect(screen.getByRole('button', { name: 'Let us start with your business' })).toBeInTheDocument();
  });
});
