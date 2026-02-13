import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  Chip,
  IconButton,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Grid,
  Card,
  CardContent,
  LinearProgress,
  Alert as MuiAlert,
  Snackbar,
  Tooltip,
  Badge,
} from '@mui/material';
import { styled } from '@mui/material/styles';
import {
  Warning,
  CheckCircle,
  Error,
  Info,
  Delete,
  Settings,
  NotificationsActive,
  NotificationsOff,
  Download,
  FilterList,
  Search,
  Assessment,
} from '@mui/icons-material';
import { useWebSocket } from '../../contexts/WebSocketContext';
import { useAuth } from '../../contexts/AuthContext';
import api from '../../services/api';
import { formatDateTime } from '../../utils/formatters';

const StyledCard = styled(Card)(({ theme }) => ({
  height: '100%',
  background: 'rgba(26, 26, 36, 0.8)',
  backdropFilter: 'blur(10px)',
  border: '1px solid rgba(0, 243, 255, 0.2)',
}));

const AlertBadge = styled(Badge)(({ theme, severity }) => ({
  '& .MuiBadge-badge': {
    backgroundColor: 
      severity === 'CRITICAL' ? '#ff0000' :
      severity === 'HIGH' ? '#ff4d4d' :
      severity === 'MEDIUM' ? '#ffb86b' :
      '#00ff9d',
    color: '#fff',
    boxShadow: `0 0 10px ${
      severity === 'CRITICAL' ? '#ff0000' :
      severity === 'HIGH' ? '#ff4d4d' :
      severity === 'MEDIUM' ? '#ffb86b' :
      '#00ff9d'
    }`,
  },
}));

const Alerts = () => {
  const { user } = useAuth();
  const { lastMessage, isConnected, sendMessage } = useWebSocket();
  
  const [alerts, setAlerts] = useState([]);
  const [filteredAlerts, setFilteredAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(10);
  const [selectedAlert, setSelectedAlert] = useState(null);
  const [detailsOpen, setDetailsOpen] = useState(false);
  const [configOpen, setConfigOpen] = useState(false);
  const [snackbar, setSnackbar] = useState({ open: false, message: '', severity: 'info' });
  
  // Filters
  const [severityFilter, setSeverityFilter] = useState('all');
  const [typeFilter, setTypeFilter] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  
  // Alert configuration
  const [alertConfig, setAlertConfig] = useState({
    thresholds: {
      CRITICAL: 0.9,
      HIGH: 0.7,
      MEDIUM: 0.5,
      LOW: 0.3,
    },
    enableSound: true,
    enableEmail: false,
    enableSMS: false,
    emailRecipients: '',
  });

  useEffect(() => {
    fetchAlerts();
    fetchAlertConfig();
  }, []);

  useEffect(() => {
    if (lastMessage) {
      handleWebSocketMessage(lastMessage);
    }
  }, [lastMessage]);

  useEffect(() => {
    applyFilters();
  }, [alerts, severityFilter, typeFilter, searchQuery]);

  const fetchAlerts = async () => {
    try {
      setLoading(true);
      const response = await api.get('/dashboard/recent-alerts?limit=100');
      setAlerts(response.data.alerts || []);
    } catch (error) {
      console.error('Error fetching alerts:', error);
      showSnackbar('Failed to fetch alerts', 'error');
    } finally {
      setLoading(false);
    }
  };

  const fetchAlertConfig = async () => {
    try {
      const response = await api.get('/admin/thresholds');
      setAlertConfig(prev => ({
        ...prev,
        thresholds: response.data.thresholds,
      }));
    } catch (error) {
      console.error('Error fetching alert config:', error);
    }
  };

  const handleWebSocketMessage = (message) => {
    const { type, data } = message;
    
    if (type === 'alerts:disaster') {
      // Add new alert to list
      setAlerts(prev => [data, ...prev]);
      
      // Show notification
      showSnackbar(
        `New ${data.severity} alert: ${data.type} detected`,
        data.severity === 'CRITICAL' ? 'error' : 
        data.severity === 'HIGH' ? 'warning' : 'info'
      );
      
      // Play sound for critical/high alerts
      if (alertConfig.enableSound && ['CRITICAL', 'HIGH'].includes(data.severity)) {
        playAlertSound();
      }
    }
  };

  const playAlertSound = () => {
    const audio = new Audio('/sounds/alert.mp3');
    audio.play().catch(e => console.log('Audio playback failed:', e));
  };

  const applyFilters = () => {
    let filtered = [...alerts];
    
    if (severityFilter !== 'all') {
      filtered = filtered.filter(alert => alert.severity === severityFilter);
    }
    
    if (typeFilter !== 'all') {
      filtered = filtered.filter(alert => alert.type === typeFilter);
    }
    
    if (searchQuery) {
      filtered = filtered.filter(alert => 
        alert.location?.name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
        alert.type?.toLowerCase().includes(searchQuery.toLowerCase())
      );
    }
    
    setFilteredAlerts(filtered);
  };

  const handleChangePage = (event, newPage) => {
    setPage(newPage);
  };

  const handleChangeRowsPerPage = (event) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  const handleViewDetails = (alert) => {
    setSelectedAlert(alert);
    setDetailsOpen(true);
  };

  const handleAcknowledgeAlert = async (alertId) => {
    try {
      // Update alert status in backend
      setAlerts(prev =>
        prev.map(alert =>
          alert.id === alertId
            ? { ...alert, acknowledged: true, acknowledgedAt: new Date().toISOString() }
            : alert
        )
      );
      showSnackbar('Alert acknowledged', 'success');
    } catch (error) {
      showSnackbar('Failed to acknowledge alert', 'error');
    }
  };

  const handleDeleteAlert = async (alertId) => {
    try {
      setAlerts(prev => prev.filter(alert => alert.id !== alertId));
      showSnackbar('Alert deleted', 'success');
    } catch (error) {
      showSnackbar('Failed to delete alert', 'error');
    }
  };

  const handleUpdateConfig = async () => {
    try {
      await api.post('/admin/thresholds', alertConfig.thresholds);
      
      // Send WebSocket config update
      sendMessage({
        type: 'configure_alerts',
        thresholds: alertConfig.thresholds,
      });
      
      setConfigOpen(false);
      showSnackbar('Alert configuration updated', 'success');
    } catch (error) {
      showSnackbar('Failed to update configuration', 'error');
    }
  };

  const handleExportAlerts = () => {
    const dataStr = JSON.stringify(alerts, null, 2);
    const dataUri = 'data:application/json;charset=utf-8,'+ encodeURIComponent(dataStr);
    const exportFileDefaultName = `alerts_export_${new Date().toISOString()}.json`;
    
    const linkElement = document.createElement('a');
    linkElement.setAttribute('href', dataUri);
    linkElement.setAttribute('download', exportFileDefaultName);
    linkElement.click();
  };

  const showSnackbar = (message, severity) => {
    setSnackbar({ open: true, message, severity });
  };

  const getSeverityColor = (severity) => {
    switch(severity) {
      case 'CRITICAL': return 'error';
      case 'HIGH': return 'error';
      case 'MEDIUM': return 'warning';
      case 'LOW': return 'success';
      default: return 'info';
    }
  };

  const getSeverityIcon = (severity) => {
    switch(severity) {
      case 'CRITICAL': return <Error />;
      case 'HIGH': return <Warning />;
      case 'MEDIUM': return <Info />;
      case 'LOW': return <CheckCircle />;
      default: return <Info />;
    }
  };

  const stats = {
    critical: alerts.filter(a => a.severity === 'CRITICAL').length,
    high: alerts.filter(a => a.severity === 'HIGH').length,
    medium: alerts.filter(a => a.severity === 'MEDIUM').length,
    low: alerts.filter(a => a.severity === 'LOW').length,
    total: alerts.length,
    unacknowledged: alerts.filter(a => !a.acknowledged).length,
  };

  if (loading) {
    return (
      <Box sx={{ width: '100%', mt: 4 }}>
        <LinearProgress sx={{ height: 2 }} />
      </Box>
    );
  }

  return (
    <Box sx={{ flexGrow: 1 }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 4 }}>
        <Box>
          <Typography variant="h4" gutterBottom sx={{ fontWeight: 700, display: 'flex', alignItems: 'center' }}>
            <NotificationsActive sx={{ mr: 2, color: '#00f3ff' }} />
            Alert Center
          </Typography>
          <Typography variant="body2" color="textSecondary">
            Real-time disaster alerts and notifications
          </Typography>
        </Box>
        <Box sx={{ display: 'flex', gap: 2 }}>
          <Button
            variant="outlined"
            startIcon={<Download />}
            onClick={handleExportAlerts}
          >
            Export
          </Button>
          {user?.role === 'admin' && (
            <Button
              variant="contained"
              startIcon={<Settings />}
              onClick={() => setConfigOpen(true)}
            >
              Configure
            </Button>
          )}
        </Box>
      </Box>

      {/* Stats Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={2.4}>
          <StyledCard>
            <CardContent>
              <Typography variant="body2" color="textSecondary" gutterBottom>
                Critical
              </Typography>
              <Typography variant="h4" sx={{ color: '#ff0000', fontWeight: 700 }}>
                {stats.critical}
              </Typography>
            </CardContent>
          </StyledCard>
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          <StyledCard>
            <CardContent>
              <Typography variant="body2" color="textSecondary" gutterBottom>
                High
              </Typography>
              <Typography variant="h4" sx={{ color: '#ff4d4d', fontWeight: 700 }}>
                {stats.high}
              </Typography>
            </CardContent>
          </StyledCard>
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          <StyledCard>
            <CardContent>
              <Typography variant="body2" color="textSecondary" gutterBottom>
                Medium
              </Typography>
              <Typography variant="h4" sx={{ color: '#ffb86b', fontWeight: 700 }}>
                {stats.medium}
              </Typography>
            </CardContent>
          </StyledCard>
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          <StyledCard>
            <CardContent>
              <Typography variant="body2" color="textSecondary" gutterBottom>
                Low
              </Typography>
              <Typography variant="h4" sx={{ color: '#00ff9d', fontWeight: 700 }}>
                {stats.low}
              </Typography>
            </CardContent>
          </StyledCard>
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          <StyledCard>
            <CardContent>
              <Typography variant="body2" color="textSecondary" gutterBottom>
                Unacknowledged
              </Typography>
              <Typography variant="h4" sx={{ color: '#00f3ff', fontWeight: 700 }}>
                {stats.unacknowledged}
              </Typography>
            </CardContent>
          </StyledCard>
        </Grid>
      </Grid>

      {/* Filters */}
      <Paper sx={{ p: 2, mb: 3, background: 'rgba(26, 26, 36, 0.8)', backdropFilter: 'blur(10px)' }}>
        <Grid container spacing={2} alignItems="center">
          <Grid item xs={12} sm={3}>
            <FormControl fullWidth size="small">
              <InputLabel>Severity</InputLabel>
              <Select
                value={severityFilter}
                label="Severity"
                onChange={(e) => setSeverityFilter(e.target.value)}
              >
                <MenuItem value="all">All Severities</MenuItem>
                <MenuItem value="CRITICAL">Critical</MenuItem>
                <MenuItem value="HIGH">High</MenuItem>
                <MenuItem value="MEDIUM">Medium</MenuItem>
                <MenuItem value="LOW">Low</MenuItem>
              </Select>
            </FormControl>
          </Grid>
          <Grid item xs={12} sm={3}>
            <FormControl fullWidth size="small">
              <InputLabel>Disaster Type</InputLabel>
              <Select
                value={typeFilter}
                label="Disaster Type"
                onChange={(e) => setTypeFilter(e.target.value)}
              >
                <MenuItem value="all">All Types</MenuItem>
                <MenuItem value="earthquake">Earthquake</MenuItem>
                <MenuItem value="flood">Flood</MenuItem>
                <MenuItem value="storm">Storm</MenuItem>
                <MenuItem value="fire">Fire</MenuItem>
                <MenuItem value="tsunami">Tsunami</MenuItem>
              </Select>
            </FormControl>
          </Grid>
          <Grid item xs={12} sm={6}>
            <TextField
              fullWidth
              size="small"
              placeholder="Search by location or type..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              InputProps={{
                startAdornment: <Search sx={{ mr: 1, color: 'text.secondary' }} />,
              }}
            />
          </Grid>
        </Grid>
      </Paper>

      {/* Alerts Table */}
      <TableContainer component={Paper} sx={{ background: 'rgba(26, 26, 36, 0.8)', backdropFilter: 'blur(10px)' }}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Severity</TableCell>
              <TableCell>Time</TableCell>
              <TableCell>Type</TableCell>
              <TableCell>Location</TableCell>
              <TableCell>Probability</TableCell>
              <TableCell>Status</TableCell>
              <TableCell align="right">Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {filteredAlerts
              .slice(page * rowsPerPage, page * rowsPerPage + rowsPerPage)
              .map((alert) => (
                <TableRow
                  key={alert.id}
                  sx={{
                    '&:hover': {
                      background: 'rgba(0, 243, 255, 0.05)',
                    },
                    ...(!alert.acknowledged && {
                      background: 'rgba(255, 77, 77, 0.05)',
                    }),
                  }}
                >
                  <TableCell>
                    <Chip
                      icon={getSeverityIcon(alert.severity)}
                      label={alert.severity}
                      size="small"
                      color={getSeverityColor(alert.severity)}
                      sx={{ minWidth: 80 }}
                    />
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2">
                      {formatDateTime(alert.timestamp)}
                    </Typography>
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2" sx={{ textTransform: 'uppercase' }}>
                      {alert.type}
                    </Typography>
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2">
                      {alert.location?.lat?.toFixed(2)}, {alert.location?.lon?.toFixed(2)}
                    </Typography>
                  </TableCell>
                  <TableCell>
                    <Box sx={{ display: 'flex', alignItems: 'center' }}>
                      <LinearProgress
                        variant="determinate"
                        value={alert.probability * 100}
                        sx={{
                          width: 60,
                          mr: 1,
                          height: 6,
                          borderRadius: 3,
                          bgcolor: 'rgba(255,255,255,0.1)',
                          '& .MuiLinearProgress-bar': {
                            bgcolor: 
                              alert.probability >= 0.9 ? '#ff0000' :
                              alert.probability >= 0.7 ? '#ff4d4d' :
                              alert.probability >= 0.5 ? '#ffb86b' :
                              '#00ff9d',
                          },
                        }}
                      />
                      <Typography variant="body2">
                        {(alert.probability * 100).toFixed(1)}%
                      </Typography>
                    </Box>
                  </TableCell>
                  <TableCell>
                    {alert.acknowledged ? (
                      <Chip
                        icon={<CheckCircle />}
                        label="Acknowledged"
                        size="small"
                        color="success"
                        variant="outlined"
                      />
                    ) : (
                      <Chip
                        icon={<Warning />}
                        label="New"
                        size="small"
                        color="error"
                      />
                    )}
                  </TableCell>
                  <TableCell align="right">
                    <Tooltip title="View Details">
                      <IconButton
                        size="small"
                        onClick={() => handleViewDetails(alert)}
                        sx={{ mr: 1 }}
                      >
                        <Assessment />
                      </IconButton>
                    </Tooltip>
                    {!alert.acknowledged && (
                      <Tooltip title="Acknowledge">
                        <IconButton
                          size="small"
                          onClick={() => handleAcknowledgeAlert(alert.id)}
                          sx={{ mr: 1, color: '#00ff9d' }}
                        >
                          <CheckCircle />
                        </IconButton>
                      </Tooltip>
                    )}
                    {user?.role === 'admin' && (
                      <Tooltip title="Delete">
                        <IconButton
                          size="small"
                          onClick={() => handleDeleteAlert(alert.id)}
                          sx={{ color: '#ff4d4d' }}
                        >
                          <Delete />
                        </IconButton>
                      </Tooltip>
                    )}
                  </TableCell>
                </TableRow>
              ))}
          </TableBody>
        </Table>
        <TablePagination
          rowsPerPageOptions={[10, 25, 50]}
          component="div"
          count={filteredAlerts.length}
          rowsPerPage={rowsPerPage}
          page={page}
          onPageChange={handleChangePage}
          onRowsPerPageChange={handleChangeRowsPerPage}
        />
      </TableContainer>

      {/* Alert Details Dialog */}
      <Dialog
        open={detailsOpen}
        onClose={() => setDetailsOpen(false)}
        maxWidth="md"
        fullWidth
        PaperProps={{
          sx: {
            background: 'rgba(26, 26, 36, 0.95)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(0, 243, 255, 0.2)',
          },
        }}
      >
        {selectedAlert && (
          <>
            <DialogTitle sx={{ display: 'flex', alignItems: 'center' }}>
              <AlertBadge
                badgeContent={selectedAlert.severity}
                severity={selectedAlert.severity}
                sx={{ mr: 2 }}
              >
                {getSeverityIcon(selectedAlert.severity)}
              </AlertBadge>
              Alert Details - {selectedAlert.type.toUpperCase()}
            </DialogTitle>
            <DialogContent dividers>
              <Grid container spacing={3}>
                <Grid item xs={12} md={6}>
                  <Typography variant="subtitle2" color="primary" gutterBottom>
                    Event Information
                  </Typography>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="body2" color="textSecondary">
                      Type
                    </Typography>
                    <Typography variant="body1" sx={{ textTransform: 'uppercase' }}>
                      {selectedAlert.type}
                    </Typography>
                  </Box>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="body2" color="textSecondary">
                      Severity Level
                    </Typography>
                    <Chip
                      label={selectedAlert.severity}
                      color={getSeverityColor(selectedAlert.severity)}
                      sx={{ mt: 0.5 }}
                    />
                  </Box>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="body2" color="textSecondary">
                      Probability
                    </Typography>
                    <Typography variant="h6" sx={{ color: '#00f3ff' }}>
                      {(selectedAlert.probability * 100).toFixed(1)}%
                    </Typography>
                  </Box>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="body2" color="textSecondary">
                      Detected At
                    </Typography>
                    <Typography variant="body1">
                      {formatDateTime(selectedAlert.timestamp)}
                    </Typography>
                  </Box>
                </Grid>
                
                <Grid item xs={12} md={6}>
                  <Typography variant="subtitle2" color="primary" gutterBottom>
                    Location Information
                  </Typography>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="body2" color="textSecondary">
                      Coordinates
                    </Typography>
                    <Typography variant="body1">
                      {selectedAlert.location?.lat?.toFixed(4)}°, {selectedAlert.location?.lon?.toFixed(4)}°
                    </Typography>
                  </Box>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="body2" color="textSecondary">
                      Affected Population
                    </Typography>
                    <Typography variant="body1">
                      {selectedAlert.affected_population?.toLocaleString() || 'Unknown'}
                    </Typography>
                  </Box>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="body2" color="textSecondary">
                      Recommended Action
                    </Typography>
                    <Typography variant="body1" sx={{ color: '#00ff9d' }}>
                      {selectedAlert.recommended_action || 'Monitor situation'}
                    </Typography>
                  </Box>
                </Grid>

                <Grid item xs={12}>
                  <Typography variant="subtitle2" color="primary" gutterBottom>
                    Model Prediction Details
                  </Typography>
                  <Paper sx={{ p: 2, bgcolor: 'rgba(0,0,0,0.2)' }}>
                    <Typography variant="body2">
                      CNN Confidence: {(selectedAlert.confidence * 100).toFixed(1)}%
                    </Typography>
                    <Typography variant="body2">
                      LSTM Temporal Score: {(selectedAlert.temporal_score * 100).toFixed(1)}%
                    </Typography>
                    <Typography variant="body2">
                      XGBoost Ensemble: {(selectedAlert.ensemble_score * 100).toFixed(1)}%
                    </Typography>
                  </Paper>
                </Grid>
              </Grid>
            </DialogContent>
            <DialogActions>
              <Button onClick={() => setDetailsOpen(false)}>Close</Button>
              {!selectedAlert.acknowledged && (
                <Button
                  variant="contained"
                  onClick={() => {
                    handleAcknowledgeAlert(selectedAlert.id);
                    setDetailsOpen(false);
                  }}
                >
                  Acknowledge Alert
                </Button>
              )}
            </DialogActions>
          </>
        )}
      </Dialog>

      {/* Alert Configuration Dialog */}
      <Dialog
        open={configOpen}
        onClose={() => setConfigOpen(false)}
        maxWidth="sm"
        fullWidth
        PaperProps={{
          sx: {
            background: 'rgba(26, 26, 36, 0.95)',
            backdropFilter: 'blur(10px)',
          },
        }}
      >
        <DialogTitle>Alert Configuration</DialogTitle>
        <DialogContent dividers>
          <Typography variant="subtitle2" gutterBottom>
            Severity Thresholds
          </Typography>
          <Grid container spacing={2} sx={{ mb: 3 }}>
            <Grid item xs={6}>
              <TextField
                fullWidth
                label="Critical"
                type="number"
                value={alertConfig.thresholds.CRITICAL}
                onChange={(e) =>
                  setAlertConfig({
                    ...alertConfig,
                    thresholds: {
                      ...alertConfig.thresholds,
                      CRITICAL: parseFloat(e.target.value),
                    },
                  })
                }
                inputProps={{ step: 0.1, min: 0, max: 1 }}
                size="small"
              />
            </Grid>
            <Grid item xs={6}>
              <TextField
                fullWidth
                label="High"
                type="number"
                value={alertConfig.thresholds.HIGH}
                onChange={(e) =>
                  setAlertConfig({
                    ...alertConfig,
                    thresholds: {
                      ...alertConfig.thresholds,
                      HIGH: parseFloat(e.target.value),
                    },
                  })
                }
                inputProps={{ step: 0.1, min: 0, max: 1 }}
                size="small"
              />
            </Grid>
            <Grid item xs={6}>
              <TextField
                fullWidth
                label="Medium"
                type="number"
                value={alertConfig.thresholds.MEDIUM}
                onChange={(e) =>
                  setAlertConfig({
                    ...alertConfig,
                    thresholds: {
                      ...alertConfig.thresholds,
                      MEDIUM: parseFloat(e.target.value),
                    },
                  })
                }
                inputProps={{ step: 0.1, min: 0, max: 1 }}
                size="small"
              />
            </Grid>
            <Grid item xs={6}>
              <TextField
                fullWidth
                label="Low"
                type="number"
                value={alertConfig.thresholds.LOW}
                onChange={(e) =>
                  setAlertConfig({
                    ...alertConfig,
                    thresholds: {
                      ...alertConfig.thresholds,
                      LOW: parseFloat(e.target.value),
                    },
                  })
                }
                inputProps={{ step: 0.1, min: 0, max: 1 }}
                size="small"
              />
            </Grid>
          </Grid>

          <Typography variant="subtitle2" gutterBottom>
            Notification Settings
          </Typography>
          <FormControlLabel
            control={
              <Switch
                checked={alertConfig.enableSound}
                onChange={(e) =>
                  setAlertConfig({ ...alertConfig, enableSound: e.target.checked })
                }
              />
            }
            label="Enable Sound Alerts"
          />
          <FormControlLabel
            control={
              <Switch
                checked={alertConfig.enableEmail}
                onChange={(e) =>
                  setAlertConfig({ ...alertConfig, enableEmail: e.target.checked })
                }
              />
            }
            label="Email Notifications"
          />
          {alertConfig.enableEmail && (
            <TextField
              fullWidth
              label="Email Recipients"
              value={alertConfig.emailRecipients}
              onChange={(e) =>
                setAlertConfig({ ...alertConfig, emailRecipients: e.target.value })
              }
              placeholder="admin@example.com, operator@example.com"
              size="small"
              sx={{ mt: 1 }}
            />
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfigOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={handleUpdateConfig}>
            Save Configuration
          </Button>
        </DialogActions>
      </Dialog>

      {/* Snackbar */}
      <Snackbar
        open={snackbar.open}
        autoHideDuration={6000}
        onClose={() => setSnackbar({ ...snackbar, open: false })}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <MuiAlert
          onClose={() => setSnackbar({ ...snackbar, open: false })}
          severity={snackbar.severity}
          sx={{ width: '100%' }}
        >
          {snackbar.message}
        </MuiAlert>
      </Snackbar>
    </Box>
  );
};

export default Alerts;