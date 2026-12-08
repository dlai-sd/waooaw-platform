// Implements: work-contracts/WC-201-portal-layout-system.md WC201-R006, WC201-R009
// Constitutional basis: C-023 (Evidence First), C-049 (Honest Limitation), C-059 (Implementation Traceability)

import { render, screen } from '@testing-library/react';
import { getMessages } from '@/lib/i18n';
import { CompletenessSummary, countCompleteness, fillTemplate, type CompletenessItem } from './Completeness';

const items: CompletenessItem[] = [
  { required: true, state: 'done' },
  { required: true, state: 'done' },
  { required: true, state: 'waiting' },
  { required: true, state: 'todo' },
  { required: false, state: 'done' },
  { required: false, state: 'todo' },
];

describe('countCompleteness', () => {
  it('counts done, waiting and to do, with required and optional apart', () => {
    expect(countCompleteness(items)).toEqual({
      done: 3,
      waiting: 1,
      todo: 2,
      total: 6,
      requiredDone: 2,
      requiredTotal: 4,
      optionalDone: 1,
      optionalTotal: 2,
    });
  });

  it('never counts an unconfirmed item as done', () => {
    const counts = countCompleteness([{ required: true, state: 'waiting' }]);
    expect(counts.done).toBe(0);
    expect(counts.requiredDone).toBe(0);
    expect(counts.waiting).toBe(1);
  });

  it('handles an empty list', () => {
    expect(countCompleteness([]).total).toBe(0);
  });
});

describe('fillTemplate', () => {
  it('fills known names and leaves unknown ones visible', () => {
    expect(fillTemplate('{a} of {b} and {c}', { a: 1, b: 2 })).toBe('1 of 2 and {c}');
  });
});

describe('CompletenessSummary', () => {
  const messages = getMessages('en');

  it('says the progress in words and numbers, required and optional apart', () => {
    render(<CompletenessSummary counts={countCompleteness(items)} messages={messages} />);
    expect(screen.getByText('3 of 6 done, 3 to go')).toBeInTheDocument();
    expect(screen.getByText('2 of 4 required')).toBeInTheDocument();
    expect(screen.getByText(/1 of 2 optional/)).toBeInTheDocument();
    expect(screen.getByText(/1 waiting for you/)).toBeInTheDocument();
    expect(screen.getByRole('img', { name: '3/6' })).toBeInTheDocument();
    expect(screen.queryByText(messages.completenessRequiredDone)).not.toBeInTheDocument();
  });

  it('says so once every required item is done', () => {
    render(
      <CompletenessSummary
        counts={countCompleteness([
          { required: true, state: 'done' },
          { required: false, state: 'todo' },
        ])}
        messages={messages}
      />
    );
    expect(screen.getByText(messages.completenessRequiredDone)).toBeInTheDocument();
  });

  it('draws only the segments that exist and no colour by itself', () => {
    const { container } = render(
      <CompletenessSummary
        counts={countCompleteness([
          { required: true, state: 'done' },
          { required: true, state: 'todo' },
        ])}
        messages={messages}
      />
    );
    const kinds = Array.from(container.querySelectorAll('.completeness-band i')).map((segment) =>
      segment.getAttribute('data-kind')
    );
    expect(kinds).toEqual(['done', 'todo']);
    expect(container.querySelector('.completeness-band')).toHaveAttribute('aria-hidden', 'true');
  });

  it('shows nothing for an empty list', () => {
    const { container } = render(<CompletenessSummary counts={countCompleteness([])} messages={messages} />);
    expect(container).toBeEmptyDOMElement();
  });

  it('reads the page language when no messages are given', () => {
    document.documentElement.lang = 'hi';
    render(<CompletenessSummary counts={countCompleteness(items)} />);
    expect(
      screen.getByText(getMessages('hi').completenessRequired.replace('{done}', '2').replace('{total}', '4'))
    ).toBeInTheDocument();
    document.documentElement.lang = 'en';
  });
});
