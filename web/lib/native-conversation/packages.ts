// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.6 (WC220-R064)
// Constitutional basis: C-001, C-059, C-101

// A package as the pricing source publishes it. Names, prices and quantities are read, never written here (R064).

export type PackageComponent = { componentId: string; label: string; quantity: number; cadence: string };
export type CardPackage = {
  packageCode: string;
  displayName: string;
  priceInclGstPaise: number;
  billingPeriodDays: number;
  components: PackageComponent[];
};

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

export function parsePackages(json: unknown): CardPackage[] {
  if (!isRecord(json) || !Array.isArray(json.items)) return [];
  const packages = json.items.flatMap((raw): CardPackage[] => {
    if (
      !isRecord(raw) ||
      typeof raw.packageCode !== 'string' ||
      typeof raw.displayName !== 'string' ||
      !Number.isSafeInteger(raw.priceInclGstPaise)
    )
      return [];
    const components = (Array.isArray(raw.components) ? raw.components : []).flatMap((item): PackageComponent[] =>
      isRecord(item) && typeof item.componentId === 'string' && typeof item.label === 'string'
        ? [
            {
              componentId: item.componentId,
              label: item.label,
              quantity: typeof item.quantity === 'number' ? item.quantity : 0,
              cadence: typeof item.cadence === 'string' ? item.cadence : '',
            },
          ]
        : []
    );
    return [
      {
        packageCode: raw.packageCode,
        displayName: raw.displayName,
        priceInclGstPaise: raw.priceInclGstPaise as number,
        billingPeriodDays: typeof raw.billingPeriodDays === 'number' ? raw.billingPeriodDays : 0,
        components,
      },
    ];
  });
  // Dearest last, so each package can say "everything in" the one before it.
  return packages.sort((a, b) => a.priceInclGstPaise - b.priceInclGstPaise);
}

export type Inclusions = { includes: string | null; own: PackageComponent[] };

// The previous package's components are named once ("Everything in X") when this package holds all of them at the same or
// a higher quantity; only what is new or larger is listed.
export function inclusionsOf(previous: CardPackage | undefined, current: CardPackage): Inclusions {
  if (!previous || !previous.components.length) return { includes: null, own: current.components };
  const held = previous.components.every((old) =>
    current.components.some((item) => item.componentId === old.componentId && item.quantity >= old.quantity)
  );
  if (!held) return { includes: null, own: current.components };
  const own = current.components.filter((item) => {
    const old = previous.components.find((candidate) => candidate.componentId === item.componentId);
    return !old || item.quantity > old.quantity;
  });
  return { includes: previous.displayName, own };
}

export function componentLine(component: PackageComponent): string {
  return component.quantity > 0 ? `${component.label} · ${component.quantity}` : component.label;
}

// The price is the pricing source's number, formatted for the reader; nothing is written here.
export function formatPrice(paise: number | null, locale: string): string {
  if (paise === null) return '';
  return new Intl.NumberFormat(locale, { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(
    paise / 100
  );
}
