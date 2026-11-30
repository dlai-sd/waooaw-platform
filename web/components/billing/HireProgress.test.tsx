// Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R003
// Constitutional basis: C-023, C-049, C-059

import { act, render, screen } from '@testing-library/react';
import { HireProgress } from './HireProgress';

const refresh = jest.fn();
jest.mock('next/navigation', () => ({ useRouter: () => ({ refresh }) }));

describe('HireProgress', () => {
  afterEach(() => {
    refresh.mockClear();
    jest.useRealTimers();
  });

  it('tells a customer whose activation is still running that we are completing the Hire, and refreshes by itself', () => {
    jest.useFakeTimers();
    render(<HireProgress agentName="Marketing agent" contractAccepted skillsChosen={2} state="ACTIVATION_PENDING" />);

    expect(screen.getByRole('heading', { name: 'We are completing your Hire' })).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(
      "Your payment is received and Marketing agent's workspace is being prepared. This usually takes about a minute"
    );
    act(() => {
      jest.advanceTimersByTime(5000);
    });
    expect(refresh).toHaveBeenCalledTimes(1);

    act(() => {
      jest.advanceTimersByTime(5000 * 40);
    });
    expect(screen.getByRole('alert')).toHaveTextContent('Your payment is safe and you do not need to pay again.');
  });

  it('says a matched payment needs no second payment while the agreement is accepted and the agent is started', () => {
    render(
      <HireProgress
        agentName="Marketing agent"
        contractAccepted={false}
        skillsChosen={1}
        state="CONTRACT_ACCEPTED_PENDING_PAYMENT"
      />
    );
    expect(screen.getByRole('status')).toHaveTextContent('If you have already paid, you do not need to pay again.');
    expect(screen.getByText('Employment agreement: accepted.')).toBeInTheDocument();
  });

  it('lists skills, agreement and connections in plain words with what is still needed, and does not refresh', () => {
    jest.useFakeTimers();
    render(<HireProgress agentName="Marketing agent" contractAccepted={false} skillsChosen={0} state="CONFIGURING" />);

    expect(screen.getByRole('heading', { name: 'Setting up Marketing agent' })).toBeInTheDocument();
    expect(screen.getByText('Skills: choose what Marketing agent should do for you.')).toBeInTheDocument();
    expect(
      screen.getByText('Employment agreement: read it and accept it so we can start the work.')
    ).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'connect your Facebook Page' })).toHaveAttribute('href', '/connections');
    act(() => {
      jest.advanceTimersByTime(30000);
    });
    expect(refresh).not.toHaveBeenCalled();
  });

  it('counts the skills already chosen', () => {
    const { rerender } = render(
      <HireProgress agentName="Marketing agent" contractAccepted skillsChosen={1} state="CONTRACT_PENDING_ACCEPTANCE" />
    );
    expect(screen.getByText('Skills: you chose 1 skill for Marketing agent.')).toBeInTheDocument();
    rerender(
      <HireProgress agentName="Marketing agent" contractAccepted skillsChosen={3} state="CONTRACT_PENDING_ACCEPTANCE" />
    );
    expect(screen.getByText('Skills: you chose 3 skills for Marketing agent.')).toBeInTheDocument();
  });
});
