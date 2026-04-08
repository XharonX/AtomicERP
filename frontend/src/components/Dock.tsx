import { useNavigate, useLocation } from 'react-router-dom';
import {
  IconLayoutDashboard,
  IconShoppingCart,
  IconTruck,
  IconPackage,
  IconLogout,
} from '@tabler/icons-react';
import { Tooltip, Text } from '@mantine/core';
import { logout } from '../api/hooks';
import type { User } from '../api/types';

interface DockItemConfig {
  icon: React.ReactNode;
  label: string;
  path: string;
  roles: User['role'][];
}

const ALL_ROLES: User['role'][] = ['admin','sales','purchase','inventory','account','viewer'];

const NAV_ITEMS: DockItemConfig[] = [
  { icon: <IconLayoutDashboard size={22} />, label: 'Dashboard', path: '/',          roles: ALL_ROLES },
  { icon: <IconShoppingCart size={22} />,   label: 'Sales',      path: '/sales',      roles: ['admin','sales','account','viewer'] },
  { icon: <IconTruck size={22} />,          label: 'Purchase',   path: '/purchase',   roles: ['admin','purchase','account','viewer'] },
  { icon: <IconPackage size={22} />,        label: 'Inventory',  path: '/stock',      roles: ['admin','inventory','account','viewer'] },
];

interface Props {
  user: User;
  onLogout: () => void;
}

export default function Dock({ user, onLogout }: Props) {
  const navigate  = useNavigate();
  const location  = useLocation();

  const handleLogout = async () => {
    await logout();
    onLogout();
  };

  const visibleItems = NAV_ITEMS.filter((item) => item.roles.includes(user.role));

  return (
    <nav className="dock" aria-label="Main navigation">
      {visibleItems.map((item) => {
        const active = location.pathname === item.path ||
          (item.path !== '/' && location.pathname.startsWith(item.path));
        return (
          <Tooltip key={item.path} label={item.label} position="top" withArrow>
            <div
              className={`dock-item${active ? ' active' : ''}`}
              onClick={() => navigate(item.path)}
              role="button"
              aria-label={item.label}
              tabIndex={0}
              onKeyDown={(e) => e.key === 'Enter' && navigate(item.path)}
            >
              {item.icon}
              <Text size="xs" style={{ lineHeight: 1 }}>{item.label}</Text>
            </div>
          </Tooltip>
        );
      })}

      {/* Separator */}
      <div style={{ width: 1, height: 36, background: 'rgba(255,255,255,0.15)', margin: '0 4px' }} />

      <Tooltip label="Logout" position="top" withArrow>
        <div
          className="dock-item"
          onClick={handleLogout}
          role="button"
          aria-label="Logout"
          tabIndex={0}
          onKeyDown={(e) => e.key === 'Enter' && handleLogout()}
        >
          <IconLogout size={22} />
          <Text size="xs" style={{ lineHeight: 1 }}>Logout</Text>
        </div>
      </Tooltip>
    </nav>
  );
}
