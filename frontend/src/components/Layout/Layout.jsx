import React, { useState } from 'react';
import { Outlet, useNavigate } from 'react-router-dom';
import {
  Box,
  Drawer,
  AppBar,
  Toolbar,
  List,
  Typography,
  Divider,
  IconButton,
  ListItem,
  ListItemIcon,
  ListItemText,
  Avatar,
  Menu,
  MenuItem,
  Badge,
  Chip,
  Tooltip,
} from '@mui/material';
import { styled } from '@mui/material/styles';
import {
  Menu as MenuIcon,
  Dashboard,
  Map,
  Timeline,
  Warning,
  LocalHospital,
  Settings,
  Assessment,
  Logout,
  Person,
  Notifications,
  ChevronLeft,
  Science,
} from '@mui/icons-material';
import { useAuth } from '../../contexts/AuthContext';
import { useWebSocket } from '../../contexts/WebSocketContext';
import { useSelector } from 'react-redux';
import { selectUnreadCount } from '../../store';

const drawerWidth = 280;

const StyledAppBar = styled(AppBar, {
  shouldForwardProp: (prop) => prop !== 'open',
})(({ theme, open }) => ({
  background: 'rgba(10, 10, 15, 0.8)',
  backdropFilter: 'blur(10px)',
  borderBottom: '1px solid rgba(0, 243, 255, 0.2)',
  zIndex: theme.zIndex.drawer + 1,
  transition: theme.transitions.create(['width', 'margin'], {
    easing: theme.transitions.easing.sharp,
    duration: theme.transitions.duration.leavingScreen,
  }),
  ...(open && {
    marginLeft: drawerWidth,
    width: `calc(100% - ${drawerWidth}px)`,
    transition: theme.transitions.create(['width', 'margin'], {
      easing: theme.transitions.easing.sharp,
      duration: theme.transitions.duration.enteringScreen,
    }),
  }),
}));

const StyledDrawer = styled(Drawer, {
  shouldForwardProp: (prop) => prop !== 'open',
})(({ theme, open }) => ({
  width: drawerWidth,
  flexShrink: 0,
  whiteSpace: 'nowrap',
  boxSizing: 'border-box',
  ...(open && {
    '& .MuiDrawer-paper': {
      width: drawerWidth,
      transition: theme.transitions.create('width', {
        easing: theme.transitions.easing.sharp,
        duration: theme.transitions.duration.enteringScreen,
      }),
      overflowX: 'hidden',
      background: 'rgba(10, 10, 15, 0.95)',
      backdropFilter: 'blur(10px)',
      borderRight: '1px solid rgba(0, 243, 255, 0.2)',
    },
  }),
  ...(!open && {
    '& .MuiDrawer-paper': {
      width: theme.spacing(7),
      transition: theme.transitions.create('width', {
        easing: theme.transitions.easing.sharp,
        duration: theme.transitions.duration.leavingScreen,
      }),
      overflowX: 'hidden',
      background: 'rgba(10, 10, 15, 0.95)',
      backdropFilter: 'blur(10px)',
      borderRight: '1px solid rgba(0, 243, 255, 0.2)',
    },
  }),
}));

const Logo = styled(Box)(({ theme }) => ({
  display: 'flex',
  alignItems: 'center',
  padding: theme.spacing(2, 2.5),
  '& img': {
    width: 32,
    height: 32,
    marginRight: theme.spacing(1.5),
  },
}));

const Layout = () => {
  const navigate = useNavigate();
  const { user, logout, getRoleDisplayName, getRoleColor } = useAuth();
  const { isConnected } = useWebSocket();
  const unreadCount = useSelector(selectUnreadCount);
  
  const [open, setOpen] = useState(true);
  const [anchorEl, setAnchorEl] = useState(null);
  const [notificationAnchor, setNotificationAnchor] = useState(null);

  const handleDrawerToggle = () => {
    setOpen(!open);
  };

  const handleProfileMenuOpen = (event) => {
    setAnchorEl(event.currentTarget);
  };

  const handleProfileMenuClose = () => {
    setAnchorEl(null);
  };

  const handleNotificationsOpen = (event) => {
    setNotificationAnchor(event.currentTarget);
  };

  const handleNotificationsClose = () => {
    setNotificationAnchor(null);
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const menuItems = [
    { path: '/dashboard', name: 'Dashboard', icon: Dashboard, roles: ['admin', 'operator', 'viewer'] },
    { path: '/map', name: 'Live Map', icon: Map, roles: ['admin', 'operator', 'viewer'] },
    { path: '/forecasts', name: 'Forecasts', icon: Timeline, roles: ['admin', 'operator', 'viewer'] },
    { path: '/alerts', name: 'Alerts', icon: Warning, roles: ['admin', 'operator', 'viewer'], badge: unreadCount },
    { path: '/allocation', name: 'Resource Allocation', icon: LocalHospital, roles: ['admin', 'operator', 'viewer'] },
    { path: '/simulation', name: 'Simulation', icon: Science, roles: ['admin', 'operator'] },
    { path: '/performance', name: 'Performance', icon: Assessment, roles: ['admin', 'operator', 'viewer'] },
    { path: '/admin', name: 'Admin', icon: Settings, roles: ['admin'] },
  ];

  const filteredMenuItems = menuItems.filter(item => 
    item.roles.includes(user?.role || 'viewer')
  );

  return (
    <Box sx={{ display: 'flex' }}>
      <StyledAppBar position="fixed" open={open}>
        <Toolbar>
          <IconButton
            color="inherit"
            aria-label="toggle drawer"
            onClick={handleDrawerToggle}
            edge="start"
            sx={{ marginRight: 2 }}
          >
            <MenuIcon />
          </IconButton>
          
          <Typography variant="h6" noWrap sx={{ flexGrow: 1, color: '#00f3ff' }}>
            DisasterGuard AI
          </Typography>

          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <Chip
              size="small"
              label={isConnected ? 'Live' : 'Reconnecting...'}
              color={isConnected ? 'success' : 'warning'}
              sx={{ display: { xs: 'none', sm: 'flex' } }}
            />

            <Tooltip title="Notifications">
              <IconButton color="inherit" onClick={handleNotificationsOpen}>
                <Badge badgeContent={unreadCount} color="error">
                  <Notifications />
                </Badge>
              </IconButton>
            </Tooltip>

            <Tooltip title="Account">
              <IconButton
                onClick={handleProfileMenuOpen}
                size="small"
                sx={{ ml: 2 }}
              >
                <Avatar sx={{ width: 32, height: 32, bgcolor: getRoleColor() }}>
                  <Person />
                </Avatar>
              </IconButton>
            </Tooltip>
          </Box>
        </Toolbar>
      </StyledAppBar>

      <StyledDrawer variant="permanent" open={open}>
        <Logo>
          <img src="/logo.svg" alt="DisasterGuard AI" />
          <Typography
            variant="h6"
            sx={{
              color: '#00f3ff',
              fontWeight: 700,
              letterSpacing: 2,
              opacity: open ? 1 : 0,
              transition: 'opacity 0.2s',
            }}
          >
            DISASTERGUARD
          </Typography>
        </Logo>
        
        <Divider sx={{ borderColor: 'rgba(0, 243, 255, 0.2)' }} />
        
        <List>
          {filteredMenuItems.map((item) => (
            <ListItem
              button
              key={item.path}
              onClick={() => navigate(item.path)}
              sx={{
                minHeight: 48,
                justifyContent: open ? 'initial' : 'center',
                px: 2.5,
                '&:hover': {
                  background: 'rgba(0, 243, 255, 0.1)',
                },
              }}
            >
              <ListItemIcon
                sx={{
                  minWidth: 0,
                  mr: open ? 3 : 'auto',
                  justifyContent: 'center',
                  color: 'inherit',
                }}
              >
                <Badge badgeContent={item.badge} color="error" invisible={!item.badge}>
                  <item.icon />
                </Badge>
              </ListItemIcon>
              <ListItemText
                primary={item.name}
                sx={{ opacity: open ? 1 : 0 }}
              />
            </ListItem>
          ))}
        </List>

        <Divider sx={{ borderColor: 'rgba(0, 243, 255, 0.2)' }} />
        
        {open && (
          <Box sx={{ p: 2, mt: 'auto' }}>
            <Typography variant="body2" color="textSecondary" gutterBottom>
              System Status
            </Typography>
            <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
              <Box
                sx={{
                  width: 8,
                  height: 8,
                  borderRadius: '50%',
                  bgcolor: isConnected ? '#00ff9d' : '#ffb86b',
                  mr: 1,
                }}
              />
              <Typography variant="caption" color="textSecondary">
                {isConnected ? 'Connected' : 'Reconnecting...'}
              </Typography>
            </Box>
            <Typography variant="caption" color="textSecondary" display="block">
              Model F1: 0.873
            </Typography>
            <Typography variant="caption" color="textSecondary" display="block">
              Cost Reduction: 23.4%
            </Typography>
          </Box>
        )}
      </StyledDrawer>

      <Box
        component="main"
        sx={{
          flexGrow: 1,
          p: 3,
          mt: 8,
          ml: open ? 0 : -7,
          transition: 'margin-left 0.2s',
          minHeight: '100vh',
          background: 'linear-gradient(45deg, #0a0a0f, #12121a)',
        }}
      >
        <Outlet />
      </Box>

      {/* Profile Menu */}
      <Menu
        anchorEl={anchorEl}
        open={Boolean(anchorEl)}
        onClose={handleProfileMenuClose}
        PaperProps={{
          sx: {
            bgcolor: 'rgba(26, 26, 36, 0.95)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(0, 243, 255, 0.2)',
            mt: 1.5,
          },
        }}
      >
        <MenuItem disabled>
          <Typography variant="body2">
            Signed in as <strong>{user?.username}</strong>
          </Typography>
        </MenuItem>
        <MenuItem disabled>
          <Chip
            size="small"
            label={getRoleDisplayName()}
            sx={{ bgcolor: getRoleColor(), color: '#000' }}
          />
        </MenuItem>
        <Divider sx={{ borderColor: 'rgba(0, 243, 255, 0.2)' }} />
        <MenuItem onClick={handleLogout}>
          <ListItemIcon>
            <Logout fontSize="small" />
          </ListItemIcon>
          <ListItemText>Logout</ListItemText>
        </MenuItem>
      </Menu>

      {/* Notifications Menu */}
      <Menu
        anchorEl={notificationAnchor}
        open={Boolean(notificationAnchor)}
        onClose={handleNotificationsClose}
        PaperProps={{
          sx: {
            width: 320,
            maxHeight: 400,
            bgcolor: 'rgba(26, 26, 36, 0.95)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(0, 243, 255, 0.2)',
            mt: 1.5,
          },
        }}
      >
        <MenuItem disabled>
          <Typography variant="subtitle2">Notifications</Typography>
        </MenuItem>
        <Divider sx={{ borderColor: 'rgba(0, 243, 255, 0.2)' }} />
        {unreadCount === 0 ? (
          <MenuItem disabled>
            <Typography variant="body2" color="textSecondary">
              No new notifications
            </Typography>
          </MenuItem>
        ) : (
          <MenuItem onClick={() => navigate('/alerts')}>
            <ListItemIcon>
              <Warning fontSize="small" color="error" />
            </ListItemIcon>
            <ListItemText 
              primary={`${unreadCount} unread alert${unreadCount > 1 ? 's' : ''}`}
              secondary="Click to view"
            />
          </MenuItem>
        )}
      </Menu>
    </Box>
  );
};

export default Layout;