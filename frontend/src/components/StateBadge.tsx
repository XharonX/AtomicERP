import { Badge } from '@mantine/core';

export function stateColor(state: string): string {
  const map: Record<string, string> = {
    draft:     'gray',
    sent:      'cyan',
    confirmed: 'blue',
    shipped:   'orange',
    received:  'orange',
    invoiced:  'green',
    done:      'green',
    canceled:  'red',
    cancelled: 'red',
  };
  return map[state] ?? 'gray';
}

export default function StateBadge({ state }: { state: string }) {
  return (
    <Badge color={stateColor(state)} size="sm" className="state-badge" variant="light">
      {state}
    </Badge>
  );
}
