import { useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { MantineProvider } from '@mantine/core';
import { Notifications } from '@mantine/notifications';

import { theme } from './theme';
import { useMe } from './api/hooks';

import Dock          from './components/Dock';
import LoginPage     from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import SalesPage     from './pages/SalesPage';
import PurchasePage  from './pages/PurchasePage';
import StockPage     from './pages/StockPage';

import type { User } from './api/types';

import '@mantine/core/styles.css';
import '@mantine/notifications/styles.css';
import './glass.css';

function AuthenticatedApp({ user, onLogout }: { user: User; onLogout: () => void }) {
  return (
    <>
      <Routes>
        <Route path="/"         element={<DashboardPage user={user} />} />
        <Route path="/sales"    element={<SalesPage />} />
        <Route path="/purchase" element={<PurchasePage />} />
        <Route path="/stock"    element={<StockPage />} />
        <Route path="*"         element={<Navigate to="/" replace />} />
      </Routes>
      <Dock user={user} onLogout={onLogout} />
    </>
  );
}

function AppShell() {
  const { user: serverUser, loading } = useMe();
  const [localUser, setLocalUser] = useState<User | null | undefined>(undefined);

  const user = localUser === undefined ? serverUser : localUser;

  if (loading && localUser === undefined) return null;

  if (!user) return <LoginPage onLogin={(u) => setLocalUser(u)} />;

  return <AuthenticatedApp user={user} onLogout={() => setLocalUser(null)} />;
}

export default function App() {
  return (
    <MantineProvider theme={theme} defaultColorScheme="dark">
      <Notifications position="top-right" />
      <BrowserRouter>
        <AppShell />
      </BrowserRouter>
    </MantineProvider>
  );
}
