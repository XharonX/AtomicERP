import { Table, Text, Loader, ScrollArea } from '@mantine/core';
import { useOnHand } from '../api/hooks';

export default function OnHandWidget() {
  const { rows, loading } = useOnHand();
  if (loading) return <Loader color="white" size="sm" />;

  if (rows.length === 0) {
    return <Text c="dimmed" size="sm">No stock data yet.</Text>;
  }

  return (
    <ScrollArea h={220}>
      <Table className="glass-table" highlightOnHover>
        <Table.Thead>
          <Table.Tr>
            <Table.Th>SKU</Table.Th>
            <Table.Th>Product</Table.Th>
            <Table.Th style={{ textAlign: 'right' }}>On Hand</Table.Th>
            <Table.Th>UoM</Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {rows.map((r) => (
            <Table.Tr key={r.product_id}>
              <Table.Td><Text size="xs" c="dimmed">{r.internal_ref}</Text></Table.Td>
              <Table.Td>{r.product_name}</Table.Td>
              <Table.Td style={{ textAlign: 'right' }}>{Number(r.qty_on_hand).toFixed(2)}</Table.Td>
              <Table.Td><Text size="xs" c="dimmed">{r.uom}</Text></Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </ScrollArea>
  );
}
