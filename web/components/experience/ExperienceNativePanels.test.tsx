// covers WC-232 wiring: the native page mounts TileList and ProfileAuthority beside the workspace (S07, S08)
import { act, fireEvent, render, screen } from '@testing-library/react';
import { currentPointTarget, setPointTarget } from '@/lib/conversation-events';
import { acquisitionCopy } from '@/lib/experience/acquisition/copy';
import { inductionCopy } from '@/lib/experience/induction/copy';
import type { OutputDeclaration } from '@/lib/puzzle/declaration';
import { ExperienceNativePanels } from './ExperienceNativePanels';

const puzzle: OutputDeclaration = {
  outputId: '0001',
  componentId: 'intake',
  componentKind: 'PUZZLE',
  kindVersion: 1,
  data: {
    phase: 'OPEN',
    categories: [{ categoryId: 'a', label: 'Alpha group', optional: false, hueIndex: 1 }],
    pieces: [
      { pieceId: 'p1', categoryId: 'a', label: 'First label', needed: true, weight: 1, state: 'SEEN', value: '' },
    ],
    progress: { inPlace: 0, total: 1, neededDone: 0, neededOf: 1 },
  },
};
const profile: OutputDeclaration = {
  outputId: '0002',
  componentId: 'profile',
  componentKind: 'PROFILE',
  kindVersion: 1,
  data: { dimensions: [{ dimensionId: 'd1', name: 'Voice', signals: [] }] },
};

afterEach(() => setPointTarget(null, 'cleared'));

describe('ExperienceNativePanels', () => {
  it('renders the tile list and the profile from the page declarations', () => {
    render(<ExperienceNativePanels locale="en" outputs={[puzzle, profile]} />);
    expect(screen.getByRole('region', { name: inductionCopy('en').copy.tilesLabel })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: acquisitionCopy('en').copy.profileTitle })).toBeInTheDocument();
  });

  it('choosing a tile sets the point target that directs the composer, and again releases it', () => {
    render(<ExperienceNativePanels locale="en" outputs={[puzzle, profile]} />);
    fireEvent.click(screen.getByRole('button', { name: /^First label\./ }));
    expect(currentPointTarget()).toMatchObject({ outputId: '0001', targetId: 'p1' });
    fireEvent.click(screen.getByRole('button', { name: /^First label\./ }));
    expect(currentPointTarget()).toBeNull();
  });

  it('renders nothing when the page has neither declaration', () => {
    const { container } = render(<ExperienceNativePanels locale="en" outputs={[]} />);
    expect(container).toBeEmptyDOMElement();
    act(() => setPointTarget(null));
  });
});
