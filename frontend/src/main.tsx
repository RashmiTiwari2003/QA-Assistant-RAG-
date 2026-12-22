import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { createTheme, CssBaseline, ThemeProvider } from '@mui/material'

const theme = createTheme({
  typography: {
    fontFamily: "Sora, sans-serif",
  },
  palette: {
    primary: { main: "#1A191C" },
  },
  components: {
    MuiButton: {
      styleOverrides: {
        contained: {
          boxShadow: "none",
          fontWeight: 500,
          fontSize: "0.9rem",
          fontFamily: "Sora",
          textTransform: "none",
          "&:hover": { boxShadow: "none" },
        },
        outlined: {
          fontSize: "0.9rem",
          fontWeight: 400,
          fontFamily: "Sora",
          textTransform: "none",
          transition: "border 0.25s ease",
          border: "1px solid #0000001A",
          "&:hover": {
            border: "1px solid #0f0e0e4a",
          },
        },
      },
    },
  },
});


createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <App />
    </ThemeProvider>
  </StrictMode>,
)
