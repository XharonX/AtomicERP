import type { ReactNode } from 'react';
import { Text } from '@mantine/core';

interface Props {
  icon: ReactNode;
  label: string;
  value: string | number;
}

export default function StatCard({ icon, label, value }: Props) {
  return (
    <div className="glass-card stat-widget">
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: 'rgba(255,255,255,0.55)' }}>
        {icon}
        <Text className="stat-label">{label}</Text>
      </div>
      <Text className="stat-value">{value}</Text>
    </div>
  );
}
