import { Table, Badge, Text, Loader, ScrollArea } from '@mantine/core';
import { useStockMoves } from '../api/hooks';
import { stateColor } from '../components/StateBadge';

export default function MovesWidget() {
  const { moves, loading } = useStockMoves();
  if (loading) return <Loader color="white" size="sm" />;

  return (
    <ScrollArea h={220}>
      <Table className="glass-table" highlightOnHover>
        <Table.Thead>
          <Table.Tr>
            <Table.Th>Ref</Table.Th>
            <Table.Th>Product</Table.Th>
            <Table.Th>Type</Table.Th>
            <Table.Th style={{ textAlign: 'right' }}>Qty</Table.Th>
            <Table.Th>State</Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {moves.slice(0, 8).map((m) => (
            <Table.Tr key={m.id}>
              <Table.Td><Text size="sm" fw={600}>{m.reference}</Text></Table.Td>
              <Table.Td>{m.product_ref}</Table.Td>
              <Table.Td><Text size="xs" c="dimmed">{m.move_type}</Text></Table.Td>
              <Table.Td style={{ textAlign: 'right' }}>{m.qty_demand}</Table.Td>
              <Table.Td>
                <Badge color={stateColor(m.state)} size="sm" className="state-badge" variant="light">
                  {m.state}
                </Badge>
              </Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </ScrollArea>
  );
}
