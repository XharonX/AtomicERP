import { Title, Text, Stack, Table, ScrollArea, Button, Group, Loader } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { usePurchaseOrders, transitionPurchaseOrder } from '../api/hooks';
import StateBadge from '../components/StateBadge';

export default function PurchasePage() {
  const { orders, loading, refresh } = usePurchaseOrders();

  const doTransition = async (id: string, action: string) => {
    try {
      await transitionPurchaseOrder(id, action);
      notifications.show({ color: 'green', message: `PO ${action} successful.` });
      refresh();
    } catch (e: any) {
      notifications.show({ color: 'red', message: e?.response?.data?.detail ?? 'Transition failed.' });
    }
  };

  const nextAction = (state: string): { label: string; action: string } | null => {
    const map: Record<string, { label: string; action: string }> = {
      draft:     { label: 'Send',     action: 'send' },
      sent:      { label: 'Confirm',  action: 'confirm' },
      confirmed: { label: 'Receive',  action: 'receive' },
      received:  { label: 'Invoice',  action: 'invoice' },
    };
    return map[state] ?? null;
  };

  return (
    <div className="page-root">
      <Stack gap={4} mb={28}>
        <Title order={2} c="white" style={{ fontWeight: 700, letterSpacing: '-0.4px' }}>
          Purchase Orders
        </Title>
        <Text c="dimmed" size="sm">Manage vendor orders and receipts.</Text>
      </Stack>

      {loading ? (
        <Loader color="white" />
      ) : (
        <div className="glass-panel" style={{ padding: 4 }}>
          <ScrollArea>
            <Table className="glass-table" highlightOnHover>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Reference</Table.Th>
                  <Table.Th>Vendor</Table.Th>
                  <Table.Th>Date</Table.Th>
                  <Table.Th style={{ textAlign: 'right' }}>Total</Table.Th>
                  <Table.Th>State</Table.Th>
                  <Table.Th>Actions</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {orders.map((o) => {
                  const next = nextAction(o.state);
                  return (
                    <Table.Tr key={o.id}>
                      <Table.Td><Text fw={600}>{o.reference}</Text></Table.Td>
                      <Table.Td>{o.vendor_name}</Table.Td>
                      <Table.Td><Text size="sm" c="dimmed">{o.order_date}</Text></Table.Td>
                      <Table.Td style={{ textAlign: 'right' }}>
                        <Text fw={500}>${Number(o.grand_total).toLocaleString()}</Text>
                      </Table.Td>
                      <Table.Td><StateBadge state={o.state} /></Table.Td>
                      <Table.Td>
                        <Group gap="xs">
                          {next && (
                            <Button
                              size="xs"
                              variant="light"
                              color="indigo"
                              onClick={() => doTransition(o.id, next.action)}
                            >
                              {next.label}
                            </Button>
                          )}
                          {['draft','sent','confirmed'].includes(o.state) && (
                            <Button
                              size="xs"
                              variant="light"
                              color="red"
                              onClick={() => doTransition(o.id, 'cancel')}
                            >
                              Cancel
                            </Button>
                          )}
                        </Group>
                      </Table.Td>
                    </Table.Tr>
                  );
                })}
              </Table.Tbody>
            </Table>
          </ScrollArea>
        </div>
      )}
    </div>
  );
}
