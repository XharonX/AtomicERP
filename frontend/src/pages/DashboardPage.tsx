import { Suspense } from 'react';
import { SimpleGrid, Text, Title, Loader, Stack } from '@mantine/core';
import { getWidgetsForRole } from '../registry/ViewRegistry';
import type { User } from '../api/types';

interface Props { user: User; }

export default function DashboardPage({ user }: Props) {
  const widgets = getWidgetsForRole(user.role);

  return (
    <div className="page-root">
      <Stack gap={4} mb={32}>
        <Title order={2} c="white" style={{ fontWeight: 700, letterSpacing: '-0.4px' }}>
          Dashboard
        </Title>
        <Text c="dimmed" size="sm">
          Welcome back, {user.full_name || user.email} · {user.role}
        </Text>
      </Stack>

      <SimpleGrid cols={6} spacing="lg">
        {widgets.map((w) => (
          <div
            key={w.id}
            className="glass-card"
            style={{
              padding: 20,
              gridColumn: `span ${w.colSpan ?? 2}`,
            }}
          >
            <Text size="xs" c="dimmed" tt="uppercase" fw={600} mb={12} style={{ letterSpacing: 1 }}>
              {w.title}
            </Text>
            <Suspense fallback={<Loader color="white" size="xs" />}>
              <w.component />
            </Suspense>
          </div>
        ))}
      </SimpleGrid>
    </div>
  );
}
