// Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R013, R019
// Constitutional basis: C-059 (Implementation Traceability)
import { act, fireEvent, render, screen } from '@testing-library/react';
import { usePathname } from 'next/navigation';
import { readWorkTool, setWorkTool } from '@/lib/workbench/tool';
import { WorkbenchTools } from './WorkbenchTools';

jest.mock('next/navigation', () => ({ usePathname: jest.fn() }));

describe('WorkbenchTools', () => {
  beforeEach(() => {
    window.history.replaceState(null, '', '/');
    jest.mocked(usePathname).mockReturnValue('/relationships/rel-1');
  });

  it('shows the four tools as one tab list on an agent workbench, Our Business first by default', () => {
    render(<WorkbenchTools />);

    const tabs = screen.getAllByRole('tab');
    expect(screen.getByRole('tablist', { name: 'Workbench tools' })).toBeInTheDocument();
    expect(tabs.map((tab) => tab.textContent)).toEqual([
      'Who am I',
      'Our Business',
      'Set My Goals',
      'Tune my performance',
    ]);
    expect(screen.getByRole('tab', { name: 'Our Business' })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('tab', { name: 'Who am I' })).toHaveAttribute('tabindex', '-1');
  });

  it('keeps the chosen tool in the address and moves between tools with the arrow keys', () => {
    render(<WorkbenchTools />);

    fireEvent.click(screen.getByRole('tab', { name: 'Set My Goals' }));
    expect(readWorkTool()).toBe('goals');
    expect(screen.getByRole('tab', { name: 'Set My Goals' })).toHaveAttribute('aria-selected', 'true');

    fireEvent.keyDown(screen.getByRole('tab', { name: 'Set My Goals' }), { key: 'ArrowRight' });
    expect(readWorkTool()).toBe('tune');
    fireEvent.keyDown(screen.getByRole('tab', { name: 'Tune my performance' }), { key: 'ArrowRight' });
    expect(readWorkTool()).toBe('who');
    fireEvent.keyDown(screen.getByRole('tab', { name: 'Who am I' }), { key: 'ArrowLeft' });
    expect(readWorkTool()).toBe('tune');
    fireEvent.keyDown(screen.getByRole('tab', { name: 'Tune my performance' }), { key: 'Home' });
    expect(readWorkTool()).toBe('who');
    fireEvent.keyDown(screen.getByRole('tab', { name: 'Who am I' }), { key: 'End' });
    expect(readWorkTool()).toBe('tune');
    fireEvent.keyDown(screen.getByRole('tab', { name: 'Tune my performance' }), { key: 'a' });
    expect(readWorkTool()).toBe('tune');
  });

  it('follows a change made by the page and ignores an unknown value in the address', () => {
    render(<WorkbenchTools />);

    act(() => setWorkTool('who'));
    expect(screen.getByRole('tab', { name: 'Who am I' })).toHaveAttribute('aria-selected', 'true');
    act(() => {
      window.history.replaceState(null, '', '/?tool=nothing');
      window.dispatchEvent(new PopStateEvent('popstate'));
    });
    expect(readWorkTool()).toBeNull();
    expect(screen.getByRole('tab', { name: 'Our Business' })).toHaveAttribute('aria-selected', 'true');
  });

  it('appears only on an agent workbench page', () => {
    jest.mocked(usePathname).mockReturnValue('/professionals/mine');
    const { container } = render(<WorkbenchTools />);
    expect(container).toBeEmptyDOMElement();
  });
});
