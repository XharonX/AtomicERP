import { SimpleGrid, Loader } from '@mantine/core';
import { IconTruck, IconFileInvoice, IconClock } from '@tabler/icons-react';
import { usePurchaseOrders } from '../api/hooks';
import StatCard from '../components/StatCard';

export default function PurchaseKpiWidget() {
  const { orders, loading } = usePurchaseOrders();
  if (loading) return <Loader color="white" size="sm" />;

  const total    = orders.length;
  const pending  = orders.filter((o) => ['draft','sent','confirmed'].includes(o.state)).length;
  const received = orders.filter((o) => o.state === 'received').length;

  return (
    <SimpleGrid cols={3} spacing="sm">
      <StatCard icon={<IconFileInvoice size={20} />} label="Total POs"  value={total} />
      <StatCard icon={<IconClock size={20} />}       label="Pending"    value={pending} />
      <StatCard icon={<IconTruck size={20} />}       label="Received"   value={received} />
    </SimpleGrid>
  );
}
