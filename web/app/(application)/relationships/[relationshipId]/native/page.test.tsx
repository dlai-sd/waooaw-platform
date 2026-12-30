// Implements: work-contracts/WC-232-native-ai-customer-experience.md (D2 of the experience qualification)
// Constitutional basis: C-059, C-063, C-101
import { render, screen } from '@testing-library/react';
import NativeConversationPage from './page';

jest.mock('next/navigation', () => ({ redirect: jest.fn() }));
jest.mock('@/lib/server-auth', () => ({ getServerAccessToken: async () => 'token' }));
jest.mock('@/lib/i18n-server', () => ({ getRequestI18n: async () => ({ locale: 'en' }) }));
jest.mock('@/lib/api/relationships', () => ({
  getRelationship: async () => ({ state: 'ACTIVE', professionalType: 'dimap', professionalVersion: '1' }),
}));
jest.mock('@/lib/api/native-outputs', () => ({ getWorkspaceOutputs: async () => ({ outputs: [] }) }));
jest.mock('@/lib/api/native-packages', () => ({ listAgentPackages: async () => [] }));
jest.mock('@/lib/api/native-trial', () => ({ getNativeTrialFacts: async () => null }));
jest.mock('@/lib/api/professionals', () => ({ getProfessionalDisclosure: async () => undefined }));
jest.mock('@/lib/native-conversation/outputs', () => ({
  nativeEntryAvailable: () => true,
  findByKind: () => undefined,
}));
jest.mock('@/components/native-conversation/NativeWorkspace', () => ({ NativeWorkspace: () => <p>native window</p> }));
jest.mock('@/components/experience/ExperienceNativePanels', () => ({ ExperienceNativePanels: () => null }));
jest.mock('@/components/experience/ExperienceHirePanels', () => ({ ExperienceHirePanels: () => null }));
jest.mock('@/components/experience/RelationshipShell', () => ({
  RelationshipShell: ({ outcome, stopped }: { outcome: React.ReactNode; stopped?: boolean }) => (
    <div data-stopped={String(stopped)} data-testid="shell">
      {outcome}
    </div>
  ),
}));

const params = Promise.resolve({ relationshipId: '5f33925b-fb0c-4366-8414-7f85309639b9' });

afterEach(() => {
  process.env.WC232_EXPERIENCE_ENABLED = undefined;
});

describe('native page shell (D2)', () => {
  it('wraps the native window in the relationship shell only when the experience is on', async () => {
    process.env.WC232_EXPERIENCE_ENABLED = 'true';
    render(await NativeConversationPage({ params }));
    expect(screen.getByTestId('shell')).toHaveAttribute('data-stopped', 'false');
    expect(screen.getByText('native window')).toBeInTheDocument();
  });

  it('leaves the delivered page untouched when the experience is off', async () => {
    render(await NativeConversationPage({ params }));
    expect(screen.queryByTestId('shell')).toBeNull();
    expect(screen.getByText('native window')).toBeInTheDocument();
  });
});
