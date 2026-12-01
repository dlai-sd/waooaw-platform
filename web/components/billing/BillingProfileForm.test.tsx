// Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R003
// Constitutional basis: C-023, C-049, C-059, C-088

import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { BillingProfileForm } from './BillingProfileForm';

const originalFetch = global.fetch;
const json = (body: unknown, status = 200) => ({ ok: status < 400, status, json: async () => body });

describe('BillingProfileForm', () => {
  afterEach(() => {
    global.fetch = originalFetch;
  });

  it('offers the registered name, keeps Save closed until a state is chosen, and reports the saved profile complete', async () => {
    global.fetch = jest
      .fn()
      .mockResolvedValueOnce(json({ schemaVersion: '1.0', profile: null, suggestedName: 'Asha Studio' }))
      .mockResolvedValueOnce(
        json({
          schemaVersion: '1.0',
          profile: { legalName: 'Asha Studio', gstin: null, address: null, stateCode: '29' },
        })
      );
    const onCompleteChange = jest.fn();
    render(<BillingProfileForm onCompleteChange={onCompleteChange} />);

    const name = await screen.findByLabelText('Legal name on the invoice');
    expect(name).toHaveValue('Asha Studio');
    expect(onCompleteChange).toHaveBeenLastCalledWith(false);
    const save = screen.getByRole('button', { name: 'Save billing details' });
    expect(save).toBeDisabled();

    fireEvent.change(screen.getByLabelText('State'), { target: { value: '29' } });
    expect(save).toBeEnabled();
    fireEvent.click(save);

    expect(await screen.findByText('Billing details saved.')).toBeVisible();
    expect(onCompleteChange).toHaveBeenLastCalledWith(true);
    const [url, init] = jest.mocked(global.fetch).mock.calls[1];
    expect(url).toBe('/api/billing/profile');
    expect((init as RequestInit).method).toBe('PUT');
    expect(JSON.parse(String((init as RequestInit).body))).toEqual({
      legalName: 'Asha Studio',
      stateCode: '29',
      gstin: null,
      address: null,
    });
  });

  it('shows what is saved, and says why a refused save was refused without calling the profile complete', async () => {
    global.fetch = jest
      .fn()
      .mockResolvedValueOnce(
        json({
          schemaVersion: '1.0',
          profile: { legalName: 'Asha Traders', gstin: null, address: '12 MG Road', stateCode: '29' },
        })
      )
      .mockResolvedValueOnce(
        json({ code: 'GSTIN_STATE_MISMATCH', detail: 'That GSTIN does not belong to the state you chose.' }, 422)
      );
    const onCompleteChange = jest.fn();
    render(<BillingProfileForm onCompleteChange={onCompleteChange} />);

    expect(await screen.findByLabelText('Legal name on the invoice')).toHaveValue('Asha Traders');
    expect(screen.getByLabelText('State')).toHaveValue('29');
    expect(screen.getByLabelText(/Address/)).toHaveValue('12 MG Road');
    expect(onCompleteChange).toHaveBeenLastCalledWith(true);

    fireEvent.change(screen.getByLabelText(/GSTIN/), { target: { value: '27aakcd8188r1zh' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save billing details' }));

    expect(await screen.findByText('That GSTIN does not belong to the state you chose.')).toBeVisible();
    expect(onCompleteChange).toHaveBeenLastCalledWith(false);
    expect(JSON.parse(String((jest.mocked(global.fetch).mock.calls[1][1] as RequestInit).body)).gstin).toBe(
      '27AAKCD8188R1ZH'
    );
  });

  it('says plainly, and never reports the profile complete, when billing cannot be read', async () => {
    global.fetch = jest.fn().mockResolvedValue(json({ code: 'BILLING_UNAVAILABLE' }, 503));
    const onCompleteChange = jest.fn();
    render(<BillingProfileForm onCompleteChange={onCompleteChange} />);

    expect(await screen.findByText(/billing details could not be loaded just now/)).toBeVisible();
    await waitFor(() => expect(onCompleteChange).toHaveBeenCalledWith(false));
    expect(onCompleteChange).not.toHaveBeenCalledWith(true);
    expect(screen.queryByRole('button', { name: 'Save billing details' })).not.toBeInTheDocument();
  });
});
