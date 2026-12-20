// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

import Link from 'next/link';
import { FounderCard, FounderChip, FounderPage, FounderTable } from '@/components/founder/page-template';
import { ViewAsStartButton } from '@/components/founder/ViewAsStartButton';
import type { ViewAsPickerState } from '@/lib/view-as-server';
import { VIEW_AS_SWITCH, viewAsLabel } from '@/lib/view-as';

const dateFormat = new Intl.DateTimeFormat('en-IN', {
  dateStyle: 'medium',
  timeStyle: 'short',
  timeZone: 'Asia/Kolkata',
});

const nextPage = (name: string, cursor: string) =>
  `/founder/view-as?${new URLSearchParams({ ...(name ? { name } : {}), cursor }).toString()}`;

function lastActive(value: string | null): string {
  const at = value ? new Date(value) : null;
  return at && !Number.isNaN(at.getTime()) ? dateFormat.format(at) : 'Not read';
}

export function ViewAsPicker({ picker, name }: { picker: ViewAsPickerState; name: string }) {
  return (
    <FounderPage
      title="View as customer"
      intro="Choose one registered customer and see their pages as they see them. It is read only, ends after 15 minutes, and every request is recorded. The customer is not told."
    >
      {picker.kind === 'unavailable' ? (
        <FounderCard title="Not available">
          <output>The customer list could not be read just now. Try again in a moment.</output>
        </FounderCard>
      ) : !picker.switchOn ? (
        <FounderCard title="Switched off">
          <output>
            View as customer is off.{' '}
            <Link className="secondary-link" href={`/founder/switches?switch=${VIEW_AS_SWITCH}`}>
              Turn it on in Feature switches
            </Link>
            .
          </output>
        </FounderCard>
      ) : (
        <FounderCard title="Registered customers">
          <form action="/founder/view-as" className="founder-filter" method="get">
            <label>
              Name starts with
              <input defaultValue={name} maxLength={120} name="name" type="search" />
            </label>
            <button className="secondary-command" type="submit">
              Search
            </button>
          </form>
          {picker.customers.length === 0 ? (
            <output>No registered customers match.</output>
          ) : (
            <FounderTable label="Registered customers">
              <table>
                <thead>
                  <tr>
                    <th scope="col">Customer</th>
                    <th scope="col">Contact</th>
                    <th scope="col">Status</th>
                    <th scope="col">Last active</th>
                    <th scope="col">
                      <span className="sr-only">View</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {picker.customers.map((customer) => (
                    <tr key={customer.registrationId}>
                      <td>{viewAsLabel({ displayName: customer.displayName }) || 'Not read'}</td>
                      <td>{customer.maskedEmail ?? customer.maskedMobile ?? 'Not read'}</td>
                      <td>
                        <FounderChip tone="ok">Registered</FounderChip>
                      </td>
                      <td>{lastActive(customer.lastActiveAt)}</td>
                      <td>
                        <ViewAsStartButton label={viewAsLabel(customer)} registrationId={customer.registrationId} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </FounderTable>
          )}
          {picker.nextCursor ? (
            <p>
              <Link className="secondary-link" href={nextPage(name, picker.nextCursor)}>
                Next customers
              </Link>
            </p>
          ) : null}
        </FounderCard>
      )}
    </FounderPage>
  );
}
