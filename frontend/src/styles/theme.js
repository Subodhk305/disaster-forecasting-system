import { createTheme } from '@mui/material/styles';

export const darkTheme = createTheme({
  palette: {
    mode: 'dark',
    primary: {
      main: '#00f3ff',
      light: '#4dffff',
      dark: '#00c0cc',
      contrastText: '#000000',
    },
    secondary: {
      main: '#b300ff',
      light: '#c44cff',
      dark: '#7d00b3',
      contrastText: '#ffffff',
    },
    error: {
      main: '#ff4d4d',
    },
    warning: {
      main: '#ffb86b',
    },
    info: {
      main: '#00f3ff',
    },
    success: {
      main: '#00ff9d',
    },
    background: {
      default: '#0a0a0f',
      paper: '#1a1a24',
    },
    text: {
      primary: '#ffffff',
      secondary: 'rgba(255, 255, 255, 0.7)',
      disabled: 'rgba(255, 255, 255, 0.5)',
    },
  },
  typography: {
    fontFamily: '"Inter", "Rajdhani", "Roboto", sans-serif',
    h1: {
      fontFamily: '"Rajdhani", sans-serif',
      fontWeight: 700,
      letterSpacing: '0.02em',
    },
    h2: {
      fontFamily: '"Rajdhani", sans-serif',
      fontWeight: 600,
      letterSpacing: '0.02em',
    },
    h3: {
      fontFamily: '"Rajdhani", sans-serif',
      fontWeight: 600,
    },
    h4: {
      fontFamily: '"Rajdhani", sans-serif',
      fontWeight: 600,
    },
    h5: {
      fontFamily: '"Rajdhani", sans-serif',
      fontWeight: 500,
    },
    h6: {
      fontFamily: '"Rajdhani", sans-serif',
      fontWeight: 500,
    },
    body1: {
      fontFamily: '"Inter", sans-serif',
    },
    body2: {
      fontFamily: '"Inter", sans-serif',
    },
    button: {
      fontFamily: '"Rajdhani", sans-serif',
      fontWeight: 600,
      letterSpacing: '0.05em',
    },
  },
  shape: {
    borderRadius: 12,
  },
  components: {
    MuiPaper: {
      styleOverrides: {
        root: {
          background: 'rgba(26, 26, 36, 0.8)',
          backdropFilter: 'blur(10px)',
          border: '1px solid rgba(0, 243, 255, 0.2)',
          boxShadow: '0 8px 32px 0 rgba(0, 243, 255, 0.1)',
        },
      },
    },
    MuiButton: {
      styleOverrides: {
        root: {
          textTransform: 'none',
          fontWeight: 600,
          padding: '10px 24px',
          borderRadius: 8,
        },
        contained: {
          boxShadow: '0 0 20px rgba(0, 243, 255, 0.3)',
          '&:hover': {
            boxShadow: '0 0 30px rgba(0, 243, 255, 0.5)',
          },
        },
        outlined: {
          borderWidth: '2px',
          '&:hover': {
            borderWidth: '2px',
          },
        },
      },
    },
    MuiCard: {
      styleOverrides: {
        root: {
          background: 'rgba(26, 26, 36, 0.9)',
          backdropFilter: 'blur(10px)',
          border: '1px solid rgba(0, 243, 255, 0.2)',
          borderRadius: 16,
        },
      },
    },
    MuiAppBar: {
      styleOverrides: {
        root: {
          background: 'rgba(10, 10, 15, 0.8)',
          backdropFilter: 'blur(10px)',
          borderBottom: '1px solid rgba(0, 243, 255, 0.2)',
        },
      },
    },
    MuiDrawer: {
      styleOverrides: {
        paper: {
          background: 'rgba(10, 10, 15, 0.95)',
          backdropFilter: 'blur(10px)',
          borderRight: '1px solid rgba(0, 243, 255, 0.2)',
        },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        root: {
          borderBottom: '1px solid rgba(0, 243, 255, 0.2)',
        },
        head: {
          fontWeight: 600,
          color: '#00f3ff',
        },
      },
    },
    MuiChip: {
      styleOverrides: {
        root: {
          borderRadius: 6,
        },
        filled: {
          background: 'rgba(0, 243, 255, 0.1)',
          border: '1px solid rgba(0, 243, 255, 0.3)',
        },
      },
    },
    MuiAlert: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          border: '1px solid',
        },
        standardError: {
          background: 'rgba(255, 77, 77, 0.1)',
          borderColor: '#ff4d4d',
        },
        standardWarning: {
          background: 'rgba(255, 184, 107, 0.1)',
          borderColor: '#ffb86b',
        },
        standardInfo: {
          background: 'rgba(0, 243, 255, 0.1)',
          borderColor: '#00f3ff',
        },
        standardSuccess: {
          background: 'rgba(0, 255, 157, 0.1)',
          borderColor: '#00ff9d',
        },
      },
    },
    MuiLinearProgress: {
      styleOverrides: {
        root: {
          backgroundColor: 'rgba(0, 243, 255, 0.1)',
          borderRadius: 4,
        },
        bar: {
          borderRadius: 4,
          background: 'linear-gradient(90deg, #00f3ff, #b300ff)',
        },
      },
    },
  },
  breakpoints: {
    values: {
      xs: 0,
      sm: 600,
      md: 960,
      lg: 1280,
      xl: 1920,
    },
  },
});