import { Table, Badge, Text, Loader, ScrollArea } from '@mantine/core';
import { usePurchaseOrders } from '../api/hooks';
import { stateColor } from '../components/StateBadge';

export default function RecentPOWidget() {
  const { orders, loading } = usePurchaseOrders();
  if (loading) return <Loader color="white" size="sm" />;

  return (
    <ScrollArea h={220}>
      <Table className="glass-table" highlightOnHover>
        <Table.Thead>
          <Table.Tr>
            <Table.Th>Reference</Table.Th>
            <Table.Th>Vendor</Table.Th>
            <Table.Th>Date</Table.Th>
            <Table.Th style={{ textAlign: 'right' }}>Total</Table.Th>
            <Table.Th>State</Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {orders.slice(0, 8).map((o) => (
            <Table.Tr key={o.id}>
              <Table.Td><Text size="sm" fw={600}>{o.reference}</Text></Table.Td>
              <Table.Td>{o.vendor_name}</Table.Td>
              <Table.Td><Text size="xs" c="dimmed">{o.order_date}</Text></Table.Td>
              <Table.Td style={{ textAlign: 'right' }}>${Number(o.grand_total).toLocaleString()}</Table.Td>
              <Table.Td>
                <Badge color={stateColor(o.state)} size="sm" className="state-badge" variant="light">
                  {o.state}
                </Badge>
              </Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </ScrollArea>
  );
}
