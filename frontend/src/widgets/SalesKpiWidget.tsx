import { SimpleGrid, Loader } from '@mantine/core';
import { IconShoppingCart, IconCurrencyDollar, IconCheck } from '@tabler/icons-react';
import { useSaleOrders } from '../api/hooks';
import StatCard from '../components/StatCard';

export default function SalesKpiWidget() {
  const { orders, loading } = useSaleOrders();
  if (loading) return <Loader color="white" size="sm" />;

  const total     = orders.length;
  const confirmed = orders.filter((o) => o.state === 'confirmed').length;
  const revenue   = orders
    .filter((o) => ['shipped', 'invoiced'].includes(o.state))
    .reduce((s, o) => s + Number(o.grand_total), 0);

  return (
    <SimpleGrid cols={3} spacing="sm">
      <StatCard icon={<IconShoppingCart size={20} />} label="Total Orders"   value={total} />
      <StatCard icon={<IconCheck size={20} />}         label="Confirmed"      value={confirmed} />
      <StatCard icon={<IconCurrencyDollar size={20} />} label="Revenue"       value={`$${revenue.toLocaleString()}`} />
    </SimpleGrid>
  );
}
