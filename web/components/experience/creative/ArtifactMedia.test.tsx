// Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S09/S10 (M04-A04-01, ADD-13)
// Constitutional basis: C-023, C-059, C-063

// covers M04-A04-01, M04-A04-04, ADD-13: a picture shows only after the authorised read succeeds; a refused read keeps the truthful unavailable state and a failed read offers a retry.
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { ArtifactView } from './ArtifactView';
import { creativeCopy } from '@/lib/experience/creative/copy';
import type { RealWorkArtifactItem } from '@/lib/api/real-work-types';

const { copy } = creativeCopy('en');
const item = {
  artifact: {
    artifactId: '5f33925b-fb0c-4366-8414-7f85309639b9',
    artifactType: 'CALENDAR_POST_DRAFT',
    version: 1,
    digest: 'a'.repeat(64),
    status: 'PROPOSED',
    plainLanguageSummary: 'A post.',
    limitations: [],
    content: { media: [{ assetId: 'asset-1', digest: 'b'.repeat(64), aiGenerated: true }] },
  },
  decisions: null,
} as unknown as RealWorkArtifactItem;

describe('ArtifactView owner picture', () => {
  beforeEach(() => {
    URL.createObjectURL = jest.fn(() => 'blob:local');
    URL.revokeObjectURL = jest.fn();
  });

  it('renders the picture only from the authorised owner read', async () => {
    global.fetch = jest.fn().mockResolvedValue({
      ok: true,
      status: 200,
      headers: { get: () => 'image/png' },
      blob: async () => new Blob(['x']),
    });
    render(
      <ArtifactView
        caption={null}
        chain={[item]}
        copy={copy}
        item={item}
        relationshipId="0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11"
      />
    );
    await waitFor(() => expect(screen.getByRole('img')).toHaveAttribute('src', 'blob:local'));
    expect((global.fetch as jest.Mock).mock.calls[0][0]).toContain(
      '/real-work/artifacts/5f33925b-fb0c-4366-8414-7f85309639b9/media/asset-1'
    );
  });

  it('keeps Preview unavailable when the read is refused', async () => {
    global.fetch = jest.fn().mockResolvedValue({ ok: false, status: 404, headers: { get: () => null } });
    render(
      <ArtifactView
        caption={null}
        chain={[item]}
        copy={copy}
        item={item}
        relationshipId="0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11"
      />
    );
    await waitFor(() => expect(global.fetch).toHaveBeenCalled());
    expect(screen.getByText(/Preview unavailable/)).toBeInTheDocument();
    expect(screen.queryByRole('img')).toBeNull();
  });

  it('offers a retry after a failed read and shows the picture when the retry succeeds (M04-A04-04)', async () => {
    global.fetch = jest
      .fn()
      .mockRejectedValueOnce(new Error('down'))
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: { get: () => 'image/png' },
        blob: async () => new Blob(['x']),
      });
    render(
      <ArtifactView
        caption={null}
        chain={[item]}
        copy={copy}
        item={item}
        relationshipId="0b1f9c1e-3c3a-4a3e-9c5a-8e3d0a4b1d11"
      />
    );
    fireEvent.click(await screen.findByRole('button', { name: copy.retry }));
    await waitFor(() => expect(screen.getByRole('img')).toHaveAttribute('src', 'blob:local'));
    expect(global.fetch).toHaveBeenCalledTimes(2);
  });
});
