// Implements: work-contracts/WC-179-login-defects.md WC179-R006 step 1
// Constitutional basis: C-023, C-049, C-059, C-063

export type BarItem = { label: string; value: number };

const width = 480;
const barFull = 380;
const rowHeight = 44;
const labelBaseline = 14;
const barTop = 22;
const barHeight = 14;

// A value that is not a positive number draws no bar; a positive value always shows at least a sliver.
export function barLength(value: number, largest: number, full: number): number {
  if (!Number.isFinite(value) || value <= 0 || largest <= 0) return 0;
  return Math.max(2, Math.round((value / largest) * full));
}

const usableValue = (value: number) => (Number.isFinite(value) && value > 0 ? value : 0);

type BarChartProps = {
  title: string;
  items: readonly BarItem[];
  labelHeading?: string;
  valueHeading?: string;
  empty?: string;
};

// A plain SVG bar chart. The picture is for sighted users; the data table is for everyone else, so nothing is
// conveyed by the bars alone.
export function BarChart({
  title,
  items,
  labelHeading = 'Item',
  valueHeading = 'Count',
  empty = 'None recorded.',
}: BarChartProps) {
  if (items.length === 0) {
    return (
      <figure className="ops-chart">
        <figcaption>{title}</figcaption>
        <p>{empty}</p>
      </figure>
    );
  }
  const values = items.map((item) => usableValue(item.value));
  const largest = Math.max(...values);
  const topIndex = values.indexOf(largest);
  const top = items[topIndex];
  const summary = `${title}. Bar chart with ${items.length} ${items.length === 1 ? 'bar' : 'bars'}. Largest: ${top?.label}, ${largest}.`;
  return (
    <figure className="ops-chart">
      <figcaption>{title}</figcaption>
      <svg
        aria-label={summary}
        className="ops-chart-svg"
        role="img"
        viewBox={`0 0 ${width} ${items.length * rowHeight}`}
      >
        {items.map((item, index) => {
          const y = index * rowHeight;
          const length = barLength(values[index] ?? 0, largest, barFull);
          return (
            <g key={item.label}>
              <text className="ops-chart-label" x={0} y={y + labelBaseline}>
                {item.label}
              </text>
              <rect className="ops-chart-bar" height={barHeight} rx={3} width={length} x={0} y={y + barTop} />
              <text className="ops-chart-value" x={length + 8} y={y + barTop + barHeight - 2}>
                {values[index]}
              </text>
            </g>
          );
        })}
      </svg>
      <table className="visually-hidden">
        <caption>{`${title}, as a table`}</caption>
        <thead>
          <tr>
            <th scope="col">{labelHeading}</th>
            <th scope="col">{valueHeading}</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item, index) => (
            <tr key={item.label}>
              <th scope="row">{item.label}</th>
              <td>{values[index]}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}
