import { Title, Text, Stack, Table, ScrollArea, Tabs, Loader } from '@mantine/core';
import { useProducts, useStockMoves, useOnHand } from '../api/hooks';
import StateBadge from '../components/StateBadge';

export default function StockPage() {
  const { products, loading: pLoad }  = useProducts();
  const { moves, loading: mLoad }     = useStockMoves();
  const { rows, loading: ohLoad }     = useOnHand();

  return (
    <div className="page-root">
      <Stack gap={4} mb={28}>
        <Title order={2} c="white" style={{ fontWeight: 700, letterSpacing: '-0.4px' }}>
          Inventory
        </Title>
        <Text c="dimmed" size="sm">Products, stock moves, and on-hand quantities.</Text>
      </Stack>

      <Tabs defaultValue="onhand" variant="pills"
        styles={{
          tab: { color: 'rgba(255,255,255,0.60)', '&[dataActive]': { color: '#fff', background: 'rgba(130,120,255,0.30)' } },
        }}
      >
        <Tabs.List mb="lg">
          <Tabs.Tab value="onhand">On Hand</Tabs.Tab>
          <Tabs.Tab value="products">Products</Tabs.Tab>
          <Tabs.Tab value="moves">Stock Moves</Tabs.Tab>
        </Tabs.List>

        {/* On Hand */}
        <Tabs.Panel value="onhand">
          {ohLoad ? <Loader color="white" /> : (
            <div className="glass-panel" style={{ padding: 4 }}>
              <ScrollArea>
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
                        <Table.Td><Text size="sm" c="dimmed">{r.internal_ref}</Text></Table.Td>
                        <Table.Td><Text fw={500}>{r.product_name}</Text></Table.Td>
                        <Table.Td style={{ textAlign: 'right' }}>{Number(r.qty_on_hand).toFixed(2)}</Table.Td>
                        <Table.Td><Text size="sm" c="dimmed">{r.uom}</Text></Table.Td>
                      </Table.Tr>
                    ))}
                  </Table.Tbody>
                </Table>
              </ScrollArea>
            </div>
          )}
        </Tabs.Panel>

        {/* Products */}
        <Tabs.Panel value="products">
          {pLoad ? <Loader color="white" /> : (
            <div className="glass-panel" style={{ padding: 4 }}>
              <ScrollArea>
                <Table className="glass-table" highlightOnHover>
                  <Table.Thead>
                    <Table.Tr>
                      <Table.Th>SKU</Table.Th>
                      <Table.Th>Name</Table.Th>
                      <Table.Th>Category</Table.Th>
                      <Table.Th>UoM</Table.Th>
                      <Table.Th style={{ textAlign: 'right' }}>Sale Price</Table.Th>
                      <Table.Th style={{ textAlign: 'right' }}>Purchase Price</Table.Th>
                    </Table.Tr>
                  </Table.Thead>
                  <Table.Tbody>
                    {products.map((p) => (
                      <Table.Tr key={p.id}>
                        <Table.Td><Text size="sm" c="dimmed">{p.internal_ref}</Text></Table.Td>
                        <Table.Td><Text fw={500}>{p.name}</Text></Table.Td>
                        <Table.Td><Text size="sm" c="dimmed">{p.category_name ?? '—'}</Text></Table.Td>
                        <Table.Td>{p.uom}</Table.Td>
                        <Table.Td style={{ textAlign: 'right' }}>${Number(p.sale_price).toFixed(2)}</Table.Td>
                        <Table.Td style={{ textAlign: 'right' }}>${Number(p.purchase_price).toFixed(2)}</Table.Td>
                      </Table.Tr>
                    ))}
                  </Table.Tbody>
                </Table>
              </ScrollArea>
            </div>
          )}
        </Tabs.Panel>

        {/* Moves */}
        <Tabs.Panel value="moves">
          {mLoad ? <Loader color="white" /> : (
            <div className="glass-panel" style={{ padding: 4 }}>
              <ScrollArea>
                <Table className="glass-table" highlightOnHover>
                  <Table.Thead>
                    <Table.Tr>
                      <Table.Th>Reference</Table.Th>
                      <Table.Th>Type</Table.Th>
                      <Table.Th>Product</Table.Th>
                      <Table.Th>From</Table.Th>
                      <Table.Th>To</Table.Th>
                      <Table.Th style={{ textAlign: 'right' }}>Demand</Table.Th>
                      <Table.Th style={{ textAlign: 'right' }}>Done</Table.Th>
                      <Table.Th>State</Table.Th>
                    </Table.Tr>
                  </Table.Thead>
                  <Table.Tbody>
                    {moves.map((m) => (
                      <Table.Tr key={m.id}>
                        <Table.Td><Text fw={600} size="sm">{m.reference}</Text></Table.Td>
                        <Table.Td><Text size="sm" c="dimmed">{m.move_type}</Text></Table.Td>
                        <Table.Td>{m.product_ref}</Table.Td>
                        <Table.Td><Text size="xs" c="dimmed">{m.location_src}</Text></Table.Td>
                        <Table.Td><Text size="xs" c="dimmed">{m.location_dest}</Text></Table.Td>
                        <Table.Td style={{ textAlign: 'right' }}>{m.qty_demand}</Table.Td>
                        <Table.Td style={{ textAlign: 'right' }}>{m.qty_done}</Table.Td>
                        <Table.Td><StateBadge state={m.state} /></Table.Td>
                      </Table.Tr>
                    ))}
                  </Table.Tbody>
                </Table>
              </ScrollArea>
            </div>
          )}
        </Tabs.Panel>
      </Tabs>
    </div>
  );
}
