import { useState } from 'react';
import { TextInput, PasswordInput, Button, Text, Stack, Alert } from '@mantine/core';
import { IconAlertCircle } from '@tabler/icons-react';
import { login } from '../api/hooks';
import type { User } from '../api/types';

interface Props {
  onLogin: (user: User) => void;
}

export default function LoginPage({ onLogin }: Props) {
  const [email, setEmail]       = useState('');
  const [password, setPassword] = useState('');
  const [error, setError]       = useState('');
  const [loading, setLoading]   = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const user = await login(email, password);
      onLogin(user);
    } catch {
      setError('Invalid email or password.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: 24,
    }}>
      <div className="glass-panel" style={{ width: '100%', maxWidth: 400, padding: '48px 40px' }}>
        {/* Logo / wordmark */}
        <Stack gap={4} mb={36} align="center">
          <Text
            size="xl"
            fw={800}
            style={{
              fontSize: 28,
              letterSpacing: '-0.5px',
              background: 'linear-gradient(135deg, #a78bfa, #60a5fa)',
              WebkitBackgroundClip: 'text',
              WebkitTextFillColor: 'transparent',
            }}
          >
            Atomic ERP
          </Text>
          <Text size="sm" c="dimmed">Sign in to continue</Text>
        </Stack>

        <form onSubmit={handleSubmit}>
          <Stack gap="md">
            {error && (
              <Alert icon={<IconAlertCircle size={16} />} color="red" variant="light">
                {error}
              </Alert>
            )}
            <TextInput
              className="glass-input"
              label="Email"
              type="email"
              placeholder="you@company.com"
              value={email}
              onChange={(e) => setEmail(e.currentTarget.value)}
              required
            />
            <PasswordInput
              className="glass-input"
              label="Password"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.currentTarget.value)}
              required
            />
            <Button
              type="submit"
              loading={loading}
              fullWidth
              mt="xs"
              size="md"
              variant="gradient"
              gradient={{ from: 'violet', to: 'blue', deg: 135 }}
              style={{ borderRadius: 12 }}
            >
              Sign In
            </Button>
          </Stack>
        </form>
      </div>
    </div>
  );
}
