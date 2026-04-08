import { createTheme } from '@mantine/core';

export const theme = createTheme({
  primaryColor: 'indigo',
  fontFamily: '-apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", sans-serif',
  defaultRadius: 'md',
  colors: {
    glass: [
      'rgba(255,255,255,0.05)',
      'rgba(255,255,255,0.08)',
      'rgba(255,255,255,0.12)',
      'rgba(255,255,255,0.18)',
      'rgba(255,255,255,0.24)',
      'rgba(255,255,255,0.32)',
      'rgba(255,255,255,0.42)',
      'rgba(255,255,255,0.55)',
      'rgba(255,255,255,0.70)',
      'rgba(255,255,255,0.88)',
    ],
  },
  components: {
    Paper: {
      defaultProps: {
        radius: 'lg',
      },
    },
    Button: {
      defaultProps: {
        radius: 'md',
      },
    },
  },
});
