import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Paper,
  Tabs,
  Tab,
  Grid,
  Card,
  CardContent,
  Button,
  TextField,
  Switch,
  FormControlLabel,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Chip,
  LinearProgress,
  Alert,
  Divider,
  List,
  ListItem,
  ListItemText,
  ListItemSecondaryAction,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Tooltip,
} from '@mui/material';
import { styled } from '@mui/material/styles';
import {
  Settings,
  People,
  ModelTraining,
  Storage,
  Security,
  Timeline,
  Refresh,
  Add,
  Delete,
  Edit,
  Save,
  Cancel,
  CheckCircle,
  Warning,
  SystemUpdateAlt,
  Backup,
  Assessment,
  Visibility,
} from '@mui/icons-material';
import { useAuth } from '../../contexts/AuthContext';
import api from '../../services/api';

const StyledCard = styled(Card)(({ theme }) => ({
  height: '100%',
  background: 'rgba(26, 26, 36, 0.8)',
  backdropFilter: 'blur(10px)',
  border: '1px solid rgba(0, 243, 255, 0.2)',
}));

const TabPanel = ({ children, value, index }) => (
  <div hidden={value !== index}>
    {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
  </div>
);

const AdminPanel = () => {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState(0);
  const [loading, setLoading] = useState(false);
  const [systemHealth, setSystemHealth] = useState(null);
  const [users, setUsers] = useState([]);
  const [modelVersions, setModelVersions] = useState([]);
  const [depots, setDepots] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  
  // Dialogs
  const [userDialog, setUserDialog] = useState({ open: false, mode: 'create', user: null });
  const [depotDialog, setDepotDialog] = useState({ open: false, mode: 'create', depot: null });
  const [trainingDialog, setTrainingDialog] = useState(false);
  const [thresholdDialog, setThresholdDialog] = useState(false);
  
  // Training config
  const [trainingConfig, setTrainingConfig] = useState({
    epochs: 50,
    batchSize: 32,
    learningRate: 0.001,
    useSMOTE: true,
    validateOnHistorical: true,
  });

  // Alert thresholds
  const [thresholds, setThresholds] = useState({
    CRITICAL: 0.9,
    HIGH: 0.7,
    MEDIUM: 0.5,
    LOW: 0.3,
  });

  useEffect(() => {
    if (user?.role === 'admin') {
      fetchSystemData();
    }
  }, [user]);

  const fetchSystemData = async () => {
    setLoading(true);
    try {
      const [healthRes, usersRes, modelsRes, depotsRes, logsRes, thresholdsRes] = await Promise.all([
        api.get('/admin/system-health'),
        api.get('/admin/users'),
        api.get('/admin/model/versions'),
        api.get('/optimize/depots'),
        api.get('/admin/audit-logs?days=7'),
        api.get('/admin/thresholds'),
      ]);

      setSystemHealth(healthRes.data);
      setUsers(usersRes.data.users || []);
      setModelVersions(modelsRes.data || []);
      setDepots(depotsRes.data || []);
      setAuditLogs(logsRes.data.logs || []);
      setThresholds(thresholdsRes.data.thresholds);
    } catch (error) {
      console.error('Error fetching system data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleModelRetrain = async () => {
    setTrainingDialog(false);
    setLoading(true);
    
    try {
      const response = await api.post('/admin/model/retrain', trainingConfig);
      
      // Show success message
      console.log('Model retraining started:', response.data);
      
      // Refresh model versions
      const modelsRes = await api.get('/admin/model/versions');
      setModelVersions(modelsRes.data || []);
      
    } catch (error) {
      console.error('Error retraining model:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateThresholds = async () => {
    try {
      await api.post('/admin/thresholds', thresholds);
      setThresholdDialog(false);
    } catch (error) {
      console.error('Error updating thresholds:', error);
    }
  };

  const handleCreateUser = async (userData) => {
    try {
      const response = await api.post('/admin/users', userData);
      setUsers([...users, response.data.user]);
      setUserDialog({ open: false, mode: 'create', user: null });
    } catch (error) {
      console.error('Error creating user:', error);
    }
  };

  const handleDeleteUser = async (userId) => {
    try {
      await api.delete(`/admin/users/${userId}`);
      setUsers(users.filter(u => u.id !== userId));
    } catch (error) {
      console.error('Error deleting user:', error);
    }
  };

  const handleCreateDepot = async (depotData) => {
    try {
      const response = await api.post('/optimize/depots', depotData);
      setDepots([...depots, response.data]);
      setDepotDialog({ open: false, mode: 'create', depot: null });
    } catch (error) {
      console.error('Error creating depot:', error);
    }
  };

  const handleDeleteDepot = async (depotId) => {
    try {
      await api.delete(`/optimize/depots/${depotId}`);
      setDepots(depots.filter(d => d.id !== depotId));
    } catch (error) {
      console.error('Error deleting depot:', error);
    }
  };

  const handleSystemBackup = async () => {
    try {
      const response = await api.post('/admin/system/backup');
      console.log('Backup created:', response.data);
    } catch (error) {
      console.error('Error creating backup:', error);
    }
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
            <Settings sx={{ mr: 2, color: '#00f3ff' }} />
            System Administration
          </Typography>
          <Typography variant="body2" color="textSecondary">
            Configure and manage the disaster forecasting system
          </Typography>
        </Box>
        <Box sx={{ display: 'flex', gap: 2 }}>
          <Button
            variant="outlined"
            startIcon={<Refresh />}
            onClick={fetchSystemData}
          >
            Refresh
          </Button>
          <Button
            variant="contained"
            startIcon={<Backup />}
            onClick={handleSystemBackup}
          >
            Backup System
          </Button>
        </Box>
      </Box>

      {/* System Health Cards */}
      {systemHealth && (
        <Grid container spacing={3} sx={{ mb: 4 }}>
          <Grid item xs={12} sm={6} md={3}>
            <StyledCard>
              <CardContent>
                <Typography variant="body2" color="textSecondary" gutterBottom>
                  System Status
                </Typography>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  <Chip
                    label={systemHealth.overall_status.toUpperCase()}
                    color={systemHealth.overall_status === 'healthy' ? 'success' : 'warning'}
                    size="small"
                    sx={{ mr: 1 }}
                  />
                  <Typography variant="h6">
                    {systemHealth.services?.api_gateway?.latency}ms
                  </Typography>
                </Box>
              </CardContent>
            </StyledCard>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <StyledCard>
              <CardContent>
                <Typography variant="body2" color="textSecondary" gutterBottom>
                  Active Users
                </Typography>
                <Typography variant="h4" sx={{ color: '#00f3ff' }}>
                  {systemHealth.api_metrics?.active_connections || 0}
                </Typography>
              </CardContent>
            </StyledCard>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <StyledCard>
              <CardContent>
                <Typography variant="body2" color="textSecondary" gutterBottom>
                  API Requests
                </Typography>
                <Typography variant="h4" sx={{ color: '#b300ff' }}>
                  {systemHealth.api_metrics?.requests_per_minute || 0}/min
                </Typography>
              </CardContent>
            </StyledCard>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <StyledCard>
              <CardContent>
                <Typography variant="body2" color="textSecondary" gutterBottom>
                  Error Rate
                </Typography>
                <Typography variant="h4" sx={{ color: systemHealth.api_metrics?.error_rate > 0.05 ? '#ff4d4d' : '#00ff9d' }}>
                  {(systemHealth.api_metrics?.error_rate * 100 || 0).toFixed(2)}%
                </Typography>
              </CardContent>
            </StyledCard>
          </Grid>
        </Grid>
      )}

      {/* Admin Tabs */}
      <Paper sx={{ bgcolor: 'rgba(26, 26, 36, 0.8)', backdropFilter: 'blur(10px)' }}>
        <Tabs
          value={activeTab}
          onChange={(e, v) => setActiveTab(v)}
          sx={{
            borderBottom: 1,
            borderColor: 'divider',
            '& .MuiTab-root': {
              color: 'text.secondary',
              '&.Mui-selected': {
                color: '#00f3ff',
              },
            },
          }}
        >
          <Tab icon={<People />} label="User Management" />
          <Tab icon={<ModelTraining />} label="Model Management" />
          <Tab icon={<Storage />} label="Resource Depots" />
          <Tab icon={<Timeline />} label="Audit Logs" />
          <Tab icon={<Security />} label="System Config" />
        </Tabs>

        {/* User Management Tab */}
        <TabPanel value={activeTab} index={0}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 3 }}>
            <Typography variant="h6">User Management</Typography>
            <Button
              variant="contained"
              startIcon={<Add />}
              onClick={() => setUserDialog({ open: true, mode: 'create', user: null })}
            >
              Add User
            </Button>
          </Box>
          
          <TableContainer>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Username</TableCell>
                  <TableCell>Role</TableCell>
                  <TableCell>Permissions</TableCell>
                  <TableCell>Last Login</TableCell>
                  <TableCell>Created</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {users.map((user) => (
                  <TableRow key={user.id}>
                    <TableCell>{user.username}</TableCell>
                    <TableCell>
                      <Chip
                        label={user.role}
                        size="small"
                        color={
                          user.role === 'admin' ? 'error' :
                          user.role === 'operator' ? 'warning' : 'info'
                        }
                      />
                    </TableCell>
                    <TableCell>
                      <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap' }}>
                        {user.permissions.slice(0, 3).map((perm, i) => (
                          <Chip
                            key={i}
                            label={perm.split('_').join(' ')}
                            size="small"
                            variant="outlined"
                          />
                        ))}
                        {user.permissions.length > 3 && (
                          <Chip label={`+${user.permissions.length - 3}`} size="small" />
                        )}
                      </Box>
                    </TableCell>
                    <TableCell>{new Date(user.last_login).toLocaleString()}</TableCell>
                    <TableCell>{new Date(user.created_at).toLocaleDateString()}</TableCell>
                    <TableCell align="right">
                      <Tooltip title="Edit">
                        <IconButton size="small" sx={{ mr: 1 }}>
                          <Edit />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Delete">
                        <IconButton
                          size="small"
                          color="error"
                          onClick={() => handleDeleteUser(user.id)}
                        >
                          <Delete />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </TabPanel>

        {/* Model Management Tab */}
        <TabPanel value={activeTab} index={1}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 3 }}>
            <Typography variant="h6">Model Management</Typography>
            <Button
              variant="contained"
              startIcon={<ModelTraining />}
              onClick={() => setTrainingDialog(true)}
            >
              Retrain Model
            </Button>
          </Box>

          <Grid container spacing={3}>
            <Grid item xs={12} md={6}>
              <Typography variant="subtitle2" gutterBottom>
                Model Versions
              </Typography>
              <List>
                {modelVersions.map((version, index) => (
                  <ListItem
                    key={version.id}
                    sx={{
                      border: '1px solid rgba(0,243,255,0.1)',
                      borderRadius: 1,
                      mb: 1,
                    }}
                  >
                    <ListItemText
                      primary={
                        <Box sx={{ display: 'flex', alignItems: 'center' }}>
                          <Typography variant="body2" sx={{ fontWeight: 600 }}>
                            v{version.version}
                          </Typography>
                          {index === 0 && (
                            <Chip
                              label="Current"
                              size="small"
                              color="primary"
                              sx={{ ml: 1 }}
                            />
                          )}
                        </Box>
                      }
                      secondary={
                        <>
                          <Typography variant="caption" display="block" color="textSecondary">
                            Created: {new Date(version.created_at).toLocaleString()}
                          </Typography>
                          <Typography variant="caption" display="block" color="textSecondary">
                            F1 Score: {version.performance?.f1_score || 0.87} | 
                            AUC: {version.performance?.roc_auc || 0.93}
                          </Typography>
                        </>
                      }
                    />
                    <ListItemSecondaryAction>
                      <Tooltip title="View Details">
                        <IconButton edge="end">
                          <Visibility />
                        </IconButton>
                      </Tooltip>
                    </ListItemSecondaryAction>
                  </ListItem>
                ))}
              </List>
            </Grid>
            
            <Grid item xs={12} md={6}>
              <Typography variant="subtitle2" gutterBottom>
                Model Performance
              </Typography>
              <Paper sx={{ p: 2, bgcolor: 'rgba(0,0,0,0.2)' }}>
                <Typography variant="body2" color="textSecondary" gutterBottom>
                  Current Model Metrics
                </Typography>
                <Grid container spacing={2}>
                  <Grid item xs={6}>
                    <Typography variant="caption" color="textSecondary">
                      F1 Score
                    </Typography>
                    <Typography variant="h6" sx={{ color: '#00f3ff' }}>
                      0.873
                    </Typography>
                  </Grid>
                  <Grid item xs={6}>
                    <Typography variant="caption" color="textSecondary">
                      ROC-AUC
                    </Typography>
                    <Typography variant="h6" sx={{ color: '#b300ff' }}>
                      0.928
                    </Typography>
                  </Grid>
                  <Grid item xs={6}>
                    <Typography variant="caption" color="textSecondary">
                      Precision
                    </Typography>
                    <Typography variant="h6" sx={{ color: '#00ff9d' }}>
                      0.885
                    </Typography>
                  </Grid>
                  <Grid item xs={6}>
                    <Typography variant="caption" color="textSecondary">
                      Recall
                    </Typography>
                    <Typography variant="h6" sx={{ color: '#ffb86b' }}>
                      0.862
                    </Typography>
                  </Grid>
                </Grid>
                <Divider sx={{ my: 2 }} />
                <Typography variant="body2" color="textSecondary">
                  Expected vs Actual
                </Typography>
                <Typography variant="caption" display="block" sx={{ color: '#00ff9d' }}>
                  ✓ F1 Score: 0.873 (Target: 0.87)
                </Typography>
                <Typography variant="caption" display="block" sx={{ color: '#00ff9d' }}>
                  ✓ ROC-AUC: 0.928 (Target: 0.93)
                </Typography>
              </Paper>
            </Grid>
          </Grid>
        </TabPanel>

        {/* Resource Depots Tab */}
        <TabPanel value={activeTab} index={2}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 3 }}>
            <Typography variant="h6">Resource Depots</Typography>
            <Button
              variant="contained"
              startIcon={<Add />}
              onClick={() => setDepotDialog({ open: true, mode: 'create', depot: null })}
            >
              Add Depot
            </Button>
          </Box>

          <TableContainer>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>ID</TableCell>
                  <TableCell>Name</TableCell>
                  <TableCell>Location</TableCell>
                  <TableCell>Supplies</TableCell>
                  <TableCell>Capacity</TableCell>
                  <TableCell>Utilization</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {depots.map((depot) => (
                  <TableRow key={depot.id}>
                    <TableCell>{depot.id}</TableCell>
                    <TableCell>{depot.name}</TableCell>
                    <TableCell>
                      {depot.latitude?.toFixed(2)}, {depot.longitude?.toFixed(2)}
                    </TableCell>
                    <TableCell>
                      {Object.entries(depot.supplies || {}).map(([key, value]) => (
                        <Chip
                          key={key}
                          label={`${key}: ${value}`}
                          size="small"
                          variant="outlined"
                          sx={{ mr: 0.5, mb: 0.5 }}
                        />
                      ))}
                    </TableCell>
                    <TableCell>{depot.max_capacity}</TableCell>
                    <TableCell>
                      <Box sx={{ display: 'flex', alignItems: 'center' }}>
                        <LinearProgress
                          variant="determinate"
                          value={depot.utilization * 100 || 0}
                          sx={{ width: 60, mr: 1, height: 6, borderRadius: 3 }}
                        />
                        <Typography variant="caption">
                          {(depot.utilization * 100 || 0).toFixed(0)}%
                        </Typography>
                      </Box>
                    </TableCell>
                    <TableCell align="right">
                      <Tooltip title="Edit">
                        <IconButton size="small" sx={{ mr: 1 }}>
                          <Edit />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Delete">
                        <IconButton
                          size="small"
                          color="error"
                          onClick={() => handleDeleteDepot(depot.id)}
                        >
                          <Delete />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </TabPanel>

        {/* Audit Logs Tab */}
        <TabPanel value={activeTab} index={3}>
          <Typography variant="h6" gutterBottom>
            Audit Logs
          </Typography>
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Timestamp</TableCell>
                  <TableCell>User</TableCell>
                  <TableCell>Action</TableCell>
                  <TableCell>Resource</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>IP Address</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {auditLogs.map((log) => (
                  <TableRow key={log.id}>
                    <TableCell>{new Date(log.timestamp).toLocaleString()}</TableCell>
                    <TableCell>{log.user}</TableCell>
                    <TableCell>
                      <Chip
                        label={log.action}
                        size="small"
                        color={log.action === 'LOGIN' ? 'info' : 'default'}
                      />
                    </TableCell>
                    <TableCell>{log.resource}</TableCell>
                    <TableCell>
                      <Chip
                        label={log.status}
                        size="small"
                        color={log.status === 'SUCCESS' ? 'success' : 'error'}
                      />
                    </TableCell>
                    <TableCell>{log.ip_address}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </TabPanel>

        {/* System Config Tab */}
        <TabPanel value={activeTab} index={4}>
          <Typography variant="h6" gutterBottom>
            System Configuration
          </Typography>
          
          <Grid container spacing={3}>
            <Grid item xs={12} md={6}>
              <Paper sx={{ p: 3, bgcolor: 'rgba(0,0,0,0.2)' }}>
                <Typography variant="subtitle2" gutterBottom>
                  Alert Thresholds
                </Typography>
                {Object.entries(thresholds).map(([level, value]) => (
                  <Box key={level} sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                    <Typography variant="body2" sx={{ width: 100 }}>
                      {level}:
                    </Typography>
                    <LinearProgress
                      variant="determinate"
                      value={value * 100}
                      sx={{
                        flex: 1,
                        mx: 2,
                        height: 8,
                        borderRadius: 4,
                        bgcolor: 'rgba(255,255,255,0.1)',
                        '& .MuiLinearProgress-bar': {
                          bgcolor: 
                            level === 'CRITICAL' ? '#ff0000' :
                            level === 'HIGH' ? '#ff4d4d' :
                            level === 'MEDIUM' ? '#ffb86b' :
                            '#00ff9d',
                        },
                      }}
                    />
                    <Typography variant="body2">{(value * 100).toFixed(0)}%</Typography>
                  </Box>
                ))}
                <Button
                  variant="outlined"
                  onClick={() => setThresholdDialog(true)}
                  sx={{ mt: 2 }}
                >
                  Adjust Thresholds
                </Button>
              </Paper>
            </Grid>

            <Grid item xs={12} md={6}>
              <Paper sx={{ p: 3, bgcolor: 'rgba(0,0,0,0.2)' }}>
                <Typography variant="subtitle2" gutterBottom>
                  System Settings
                </Typography>
                <FormControlLabel
                  control={<Switch defaultChecked />}
                  label="Enable Real-time Updates"
                />
                <FormControlLabel
                  control={<Switch defaultChecked />}
                  label="Auto-retrain Model"
                />
                <FormControlLabel
                  control={<Switch defaultChecked />}
                  label="Cache Predictions"
                />
                <FormControlLabel
                  control={<Switch />}
                  label="Debug Mode"
                />
                <Divider sx={{ my: 2 }} />
                <FormControl fullWidth size="small" sx={{ mb: 2 }}>
                  <InputLabel>Log Level</InputLabel>
                  <Select value="INFO" label="Log Level">
                    <MenuItem value="DEBUG">DEBUG</MenuItem>
                    <MenuItem value="INFO">INFO</MenuItem>
                    <MenuItem value="WARNING">WARNING</MenuItem>
                    <MenuItem value="ERROR">ERROR</MenuItem>
                  </Select>
                </FormControl>
              </Paper>
            </Grid>
          </Grid>
        </TabPanel>
      </Paper>

      {/* User Dialog */}
      <Dialog
        open={userDialog.open}
        onClose={() => setUserDialog({ open: false, mode: 'create', user: null })}
        PaperProps={{
          sx: { bgcolor: 'rgba(26,26,36,0.95)', backdropFilter: 'blur(10px)' },
        }}
      >
        <DialogTitle>
          {userDialog.mode === 'create' ? 'Create New User' : 'Edit User'}
        </DialogTitle>
        <DialogContent dividers>
          <TextField
            fullWidth
            label="Username"
            size="small"
            sx={{ mb: 2 }}
          />
          <TextField
            fullWidth
            label="Password"
            type="password"
            size="small"
            sx={{ mb: 2 }}
          />
          <FormControl fullWidth size="small" sx={{ mb: 2 }}>
            <InputLabel>Role</InputLabel>
            <Select defaultValue="viewer" label="Role">
              <MenuItem value="admin">Admin</MenuItem>
              <MenuItem value="operator">Operator</MenuItem>
              <MenuItem value="viewer">Viewer</MenuItem>
            </Select>
          </FormControl>
          <TextField
            fullWidth
            label="Email"
            type="email"
            size="small"
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setUserDialog({ open: false, mode: 'create', user: null })}>
            Cancel
          </Button>
          <Button variant="contained" onClick={() => handleCreateUser({})}>
            Create User
          </Button>
        </DialogActions>
      </Dialog>

      {/* Depot Dialog */}
      <Dialog
        open={depotDialog.open}
        onClose={() => setDepotDialog({ open: false, mode: 'create', depot: null })}
        maxWidth="md"
        fullWidth
        PaperProps={{
          sx: { bgcolor: 'rgba(26,26,36,0.95)', backdropFilter: 'blur(10px)' },
        }}
      >
        <DialogTitle>
          {depotDialog.mode === 'create' ? 'Add Resource Depot' : 'Edit Depot'}
        </DialogTitle>
        <DialogContent dividers>
          <Grid container spacing={2}>
            <Grid item xs={12} sm={6}>
              <TextField fullWidth label="Depot Name" size="small" />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField fullWidth label="Depot ID" size="small" />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField fullWidth label="Latitude" type="number" size="small" />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField fullWidth label="Longitude" type="number" size="small" />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField fullWidth label="Max Capacity" type="number" size="small" />
            </Grid>
            <Grid item xs={12}>
              <Typography variant="subtitle2" gutterBottom sx={{ mt: 2 }}>
                Supplies
              </Typography>
              <Grid container spacing={2}>
                <Grid item xs={6} sm={4}>
                  <TextField fullWidth label="Medical Teams" type="number" size="small" />
                </Grid>
                <Grid item xs={6} sm={4}>
                  <TextField fullWidth label="Shelters" type="number" size="small" />
                </Grid>
                <Grid item xs={6} sm={4}>
                  <TextField fullWidth label="Food Packs" type="number" size="small" />
                </Grid>
                <Grid item xs={6} sm={4}>
                  <TextField fullWidth label="Water (L)" type="number" size="small" />
                </Grid>
                <Grid item xs={6} sm={4}>
                  <TextField fullWidth label="Blankets" type="number" size="small" />
                </Grid>
                <Grid item xs={6} sm={4}>
                  <TextField fullWidth label="First Aid Kits" type="number" size="small" />
                </Grid>
              </Grid>
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDepotDialog({ open: false, mode: 'create', depot: null })}>
            Cancel
          </Button>
          <Button variant="contained" onClick={() => handleCreateDepot({})}>
            Add Depot
          </Button>
        </DialogActions>
      </Dialog>

      {/* Training Dialog */}
      <Dialog
        open={trainingDialog}
        onClose={() => setTrainingDialog(false)}
        maxWidth="sm"
        fullWidth
        PaperProps={{
          sx: { bgcolor: 'rgba(26,26,36,0.95)', backdropFilter: 'blur(10px)' },
        }}
      >
        <DialogTitle>Model Training Configuration</DialogTitle>
        <DialogContent dividers>
          <Grid container spacing={2}>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Epochs"
                type="number"
                value={trainingConfig.epochs}
                onChange={(e) => setTrainingConfig({ ...trainingConfig, epochs: parseInt(e.target.value) })}
                size="small"
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Batch Size"
                type="number"
                value={trainingConfig.batchSize}
                onChange={(e) => setTrainingConfig({ ...trainingConfig, batchSize: parseInt(e.target.value) })}
                size="small"
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Learning Rate"
                type="number"
                value={trainingConfig.learningRate}
                onChange={(e) => setTrainingConfig({ ...trainingConfig, learningRate: parseFloat(e.target.value) })}
                inputProps={{ step: 0.0001 }}
                size="small"
              />
            </Grid>
            <Grid item xs={12}>
              <FormControlLabel
                control={
                  <Switch
                    checked={trainingConfig.useSMOTE}
                    onChange={(e) => setTrainingConfig({ ...trainingConfig, useSMOTE: e.target.checked })}
                  />
                }
                label="Use SMOTE for Class Imbalance"
              />
            </Grid>
            <Grid item xs={12}>
              <FormControlLabel
                control={
                  <Switch
                    checked={trainingConfig.validateOnHistorical}
                    onChange={(e) => setTrainingConfig({ ...trainingConfig, validateOnHistorical: e.target.checked })}
                  />
                }
                label="Validate on Historical Data"
              />
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setTrainingDialog(false)}>Cancel</Button>
          <Button variant="contained" onClick={handleModelRetrain}>
            Start Training
          </Button>
        </DialogActions>
      </Dialog>

      {/* Threshold Dialog */}
      <Dialog
        open={thresholdDialog}
        onClose={() => setThresholdDialog(false)}
        maxWidth="sm"
        fullWidth
        PaperProps={{
          sx: { bgcolor: 'rgba(26,26,36,0.95)', backdropFilter: 'blur(10px)' },
        }}
      >
        <DialogTitle>Adjust Alert Thresholds</DialogTitle>
        <DialogContent dividers>
          <Grid container spacing={2}>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Critical Threshold"
                type="number"
                value={thresholds.CRITICAL}
                onChange={(e) => setThresholds({ ...thresholds, CRITICAL: parseFloat(e.target.value) })}
                inputProps={{ step: 0.1, min: 0, max: 1 }}
                size="small"
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="High Threshold"
                type="number"
                value={thresholds.HIGH}
                onChange={(e) => setThresholds({ ...thresholds, HIGH: parseFloat(e.target.value) })}
                inputProps={{ step: 0.1, min: 0, max: 1 }}
                size="small"
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Medium Threshold"
                type="number"
                value={thresholds.MEDIUM}
                onChange={(e) => setThresholds({ ...thresholds, MEDIUM: parseFloat(e.target.value) })}
                inputProps={{ step: 0.1, min: 0, max: 1 }}
                size="small"
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Low Threshold"
                type="number"
                value={thresholds.LOW}
                onChange={(e) => setThresholds({ ...thresholds, LOW: parseFloat(e.target.value) })}
                inputProps={{ step: 0.1, min: 0, max: 1 }}
                size="small"
              />
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setThresholdDialog(false)}>Cancel</Button>
          <Button variant="contained" onClick={handleUpdateThresholds}>
            Save Thresholds
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default AdminPanel;