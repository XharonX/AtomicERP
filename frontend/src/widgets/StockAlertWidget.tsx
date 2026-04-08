import { Stack, Text, Badge, Loader } from '@mantine/core';
import { IconAlertTriangle } from '@tabler/icons-react';
import { useProducts } from '../api/hooks';

export default function StockAlertWidget() {
  const { products, loading } = useProducts();
  if (loading) return <Loader color="white" size="sm" />;

  // Products whose on-hand is tracked via reorder_point (frontend approximation)
  const alerts = products.filter((p) => Number(p.reorder_point) > 0);

  if (alerts.length === 0) {
    return <Text c="dimmed" size="sm">No stock alerts.</Text>;
  }

  return (
    <Stack gap={8}>
      {alerts.slice(0, 6).map((p) => (
        <div key={p.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
            <IconAlertTriangle size={14} color="orange" />
            <Text size="sm" c="white">{p.name}</Text>
          </div>
          <Badge color="orange" size="sm" variant="light">
            Reorder @ {p.reorder_point} {p.uom}
          </Badge>
        </div>
      ))}
    </Stack>
  );
}
