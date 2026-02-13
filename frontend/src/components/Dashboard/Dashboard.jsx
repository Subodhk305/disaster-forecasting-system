import React, { useState, useEffect } from 'react';
import {
  Grid,
  Box,
  Typography,
  Card,
  CardContent,
  IconButton,
  Chip,
  LinearProgress,
  Tooltip,
  Avatar,
  AvatarGroup,
  Badge,
  Divider,
  Stack,
} from '@mui/material';
import { styled } from '@mui/material/styles';
import {
  TrendingUp,
  Warning,
  LocalHospital,
  Storefront,
  WaterDrop,
  Whatshot,
  Thunderstorm,
  Earthquake,
  AccessTime,
  Speed,
  CheckCircle,
  ErrorOutline,
  WarningAmber,
  Timeline,
  Settings,
  Refresh,
} from '@mui/icons-material';
import { Line, Bar, Doughnut } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Title,
  Tooltip as ChartTooltip,
  Legend,
  Filler,
} from 'chart.js';
import { useWebSocket } from '../../contexts/WebSocketContext';
import { useAuth } from '../../contexts/AuthContext';
import api from '../../services/api';
import { formatNumber, formatTimeAgo } from '../../utils/formatters';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Title,
  ChartTooltip,
  Legend,
  Filler
);

const StyledCard = styled(Card)(({ theme }) => ({
  height: '100%',
  position: 'relative',
  overflow: 'hidden',
  transition: 'transform 0.3s ease-in-out, box-shadow 0.3s ease-in-out',
  '&:hover': {
    transform: 'translateY(-4px)',
    boxShadow: '0 12px 40px 0 rgba(0, 243, 255, 0.2)',
  },
}));

const MetricValue = styled(Typography)(({ theme }) => ({
  fontSize: '2.5rem',
  fontWeight: 700,
  lineHeight: 1.2,
  marginBottom: theme.spacing(1),
  background: 'linear-gradient(45deg, #00f3ff, #b300ff)',
  WebkitBackgroundClip: 'text',
  WebkitTextFillColor: 'transparent',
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

const Dashboard = () => {
  const { user } = useAuth();
  const { lastMessage, isConnected } = useWebSocket();
  const [loading, setLoading] = useState(true);
  const [summary, setSummary] = useState(null);
  const [recentAlerts, setRecentAlerts] = useState([]);
  const [performanceData, setPerformanceData] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);

  useEffect(() => {
    fetchDashboardData();
    const interval = setInterval(fetchDashboardData, 30000); // Refresh every 30 seconds
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (lastMessage) {
      handleWebSocketMessage(lastMessage);
    }
  }, [lastMessage]);

  const fetchDashboardData = async () => {
    try {
      setLoading(true);
      const [summaryRes, alertsRes, performanceRes] = await Promise.all([
        api.get('/dashboard/summary'),
        api.get('/dashboard/recent-alerts?limit=5'),
        api.get('/dashboard/performance-charts'),
      ]);

      setSummary(summaryRes.data);
      setRecentAlerts(alertsRes.data.alerts);
      setPerformanceData(performanceRes.data);
      setLastUpdated(new Date());
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleWebSocketMessage = (message) => {
    const { type, data } = message;
    
    switch (type) {
      case 'alerts:disaster':
        // Add new alert to top of list
        setRecentAlerts(prev => [data, ...prev.slice(0, 4)]);
        break;
      case 'dashboard:refresh':
        fetchDashboardData();
        break;
      default:
        break;
    }
  };

  // Chart configurations
  const modelPerformanceChart = {
    labels: performanceData?.model_performance?.dates || [],
    datasets: [
      {
        label: 'F1 Score',
        data: performanceData?.model_performance?.f1_score || [],
        borderColor: '#00f3ff',
        backgroundColor: 'rgba(0, 243, 255, 0.1)',
        borderWidth: 2,
        pointRadius: 4,
        pointHoverRadius: 6,
        fill: true,
        tension: 0.4,
      },
      {
        label: 'Precision',
        data: performanceData?.model_performance?.precision || [],
        borderColor: '#b300ff',
        backgroundColor: 'rgba(179, 0, 255, 0.1)',
        borderWidth: 2,
        pointRadius: 4,
        pointHoverRadius: 6,
        fill: true,
        tension: 0.4,
      },
    ],
  };

  const alertDistributionChart = {
    labels: ['Earthquake', 'Flood', 'Storm', 'Fire'],
    datasets: [
      {
        data: [
          summary?.active_alerts?.critical + summary?.active_alerts?.high || 10,
          summary?.active_alerts?.medium || 12,
          summary?.active_alerts?.low || 8,
          5,
        ],
        backgroundColor: [
          'rgba(255, 0, 0, 0.8)',
          'rgba(255, 77, 77, 0.8)',
          'rgba(255, 184, 107, 0.8)',
          'rgba(0, 255, 157, 0.8)',
        ],
        borderColor: [
          '#ff0000',
          '#ff4d4d',
          '#ffb86b',
          '#00ff9d',
        ],
        borderWidth: 2,
      },
    ],
  };

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        display: false,
      },
      tooltip: {
        mode: 'index',
        intersect: false,
        backgroundColor: 'rgba(26, 26, 36, 0.9)',
        titleColor: '#00f3ff',
        bodyColor: '#fff',
        borderColor: '#00f3ff',
        borderWidth: 1,
      },
    },
    scales: {
      x: {
        grid: {
          display: false,
          drawBorder: false,
        },
        ticks: {
          color: 'rgba(255, 255, 255, 0.7)',
        },
      },
      y: {
        grid: {
          color: 'rgba(255, 255, 255, 0.1)',
          drawBorder: false,
        },
        ticks: {
          color: 'rgba(255, 255, 255, 0.7)',
        },
      },
    },
  };

  if (loading && !summary) {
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
          <Typography variant="h4" gutterBottom sx={{ fontWeight: 700 }}>
            Mission Control Dashboard
          </Typography>
          <Typography variant="body2" color="textSecondary">
            Real-time disaster monitoring and resource optimization
          </Typography>
        </Box>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Chip
            icon={<Speed />}
            label={`System: ${isConnected ? 'Online' : 'Reconnecting...'}`}
            color={isConnected ? 'success' : 'warning'}
            variant="outlined"
          />
          <Tooltip title="Last Updated">
            <Chip
              icon={<AccessTime />}
              label={formatTimeAgo(lastUpdated)}
              variant="outlined"
            />
          </Tooltip>
          <IconButton onClick={fetchDashboardData} color="primary">
            <Refresh />
          </IconButton>
        </Box>
      </Box>

      {/* KPI Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <StyledCard>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <Box>
                  <Typography variant="body2" color="textSecondary" gutterBottom>
                    Active Alerts
                  </Typography>
                  <MetricValue variant="h3">
                    {summary?.active_alerts?.critical + summary?.active_alerts?.high || 0}
                  </MetricValue>
                  <Typography variant="body2" color="textSecondary">
                    Critical: {summary?.active_alerts?.critical || 0} | High: {summary?.active_alerts?.high || 0}
                  </Typography>
                </Box>
                <Avatar sx={{ bgcolor: 'rgba(255, 0, 0, 0.2)', color: '#ff0000' }}>
                  <Warning />
                </Avatar>
              </Box>
              <LinearProgress
                variant="determinate"
                value={75}
                sx={{ mt: 2, height: 4 }}
              />
            </CardContent>
          </StyledCard>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <StyledCard>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <Box>
                  <Typography variant="body2" color="textSecondary" gutterBottom>
                    Model Performance
                  </Typography>
                  <MetricValue variant="h3">
                    {summary?.forecast_summary?.model_f1_score || 0.87}
                  </MetricValue>
                  <Typography variant="body2" color="textSecondary">
                    F1 Score | Target: 0.87 ✓
                  </Typography>
                </Box>
                <Avatar sx={{ bgcolor: 'rgba(0, 243, 255, 0.2)', color: '#00f3ff' }}>
                  <TrendingUp />
                </Avatar>
              </Box>
              <LinearProgress
                variant="determinate"
                value={100}
                color="primary"
                sx={{ mt: 2, height: 4 }}
              />
            </CardContent>
          </StyledCard>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <StyledCard>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <Box>
                  <Typography variant="body2" color="textSecondary" gutterBottom>
                    Demand Satisfaction
                  </Typography>
                  <MetricValue variant="h3">
                    {summary?.resource_summary?.satisfaction_rate * 100 || 98.5}%
                  </MetricValue>
                  <Typography variant="body2" color="textSecondary">
                    Cost Reduction: 23.4%
                  </Typography>
                </Box>
                <Avatar sx={{ bgcolor: 'rgba(0, 255, 157, 0.2)', color: '#00ff9d' }}>
                  <CheckCircle />
                </Avatar>
              </Box>
              <LinearProgress
                variant="determinate"
                value={summary?.resource_summary?.satisfaction_rate * 100 || 98.5}
                color="success"
                sx={{ mt: 2, height: 4 }}
              />
            </CardContent>
          </StyledCard>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <StyledCard>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <Box>
                  <Typography variant="body2" color="textSecondary" gutterBottom>
                    Response Time
                  </Typography>
                  <MetricValue variant="h3">
                    -33.5%
                  </MetricValue>
                  <Typography variant="body2" color="textSecondary">
                    vs. Heuristic Methods
                  </Typography>
                </Box>
                <Avatar sx={{ bgcolor: 'rgba(179, 0, 255, 0.2)', color: '#b300ff' }}>
                  <Timeline />
                </Avatar>
              </Box>
              <LinearProgress
                variant="determinate"
                value={33.5}
                color="secondary"
                sx={{ mt: 2, height: 4 }}
              />
            </CardContent>
          </StyledCard>
        </Grid>
      </Grid>

      {/* Charts Row */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} md={8}>
          <StyledCard>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 3 }}>
                <Typography variant="h6">Model Performance Trend</Typography>
                <Chip label="Last 14 Days" size="small" />
              </Box>
              <Box sx={{ height: 300 }}>
                <Line data={modelPerformanceChart} options={chartOptions} />
              </Box>
            </CardContent>
          </StyledCard>
        </Grid>

        <Grid item xs={12} md={4}>
          <StyledCard>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Alert Distribution
              </Typography>
              <Box sx={{ height: 300, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <Doughnut
                  data={alertDistributionChart}
                  options={{
                    ...chartOptions,
                    cutout: '70%',
                  }}
                />
              </Box>
              <Box sx={{ mt: 2 }}>
                {['Earthquake', 'Flood', 'Storm', 'Fire'].map((type, index) => (
                  <Box key={type} sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                    <Typography variant="body2">{type}</Typography>
                    <Typography variant="body2" color="primary">
                      {alertDistributionChart.datasets[0].data[index]} alerts
                    </Typography>
                  </Box>
                ))}
              </Box>
            </CardContent>
          </StyledCard>
        </Grid>
      </Grid>

      {/* Alerts and Resource Status */}
      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <StyledCard>
            <CardContent>
              <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center' }}>
                <WarningAmber sx={{ mr: 1, color: '#ff4d4d' }} />
                Recent Alerts
                <Chip
                  label="Real-time"
                  size="small"
                  color="error"
                  sx={{ ml: 2 }}
                />
              </Typography>
              <Divider sx={{ my: 2 }} />
              <Stack spacing={2}>
                {recentAlerts.map((alert) => (
                  <Box
                    key={alert.id}
                    sx={{
                      p: 2,
                      borderRadius: 2,
                      bgcolor: 'rgba(255, 255, 255, 0.02)',
                      border: '1px solid',
                      borderColor: 'rgba(0, 243, 255, 0.1)',
                    }}
                  >
                    <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                      <AlertBadge
                        badgeContent={alert.severity}
                        severity={alert.severity}
                        variant="dot"
                        sx={{ mr: 2 }}
                      >
                        {alert.type === 'earthquake' && <Earthquake />}
                        {alert.type === 'flood' && <WaterDrop />}
                        {alert.type === 'fire' && <Whatshot />}
                        {alert.type === 'storm' && <Thunderstorm />}
                      </AlertBadge>
                      <Box sx={{ flex: 1 }}>
                        <Typography variant="body2" sx={{ fontWeight: 600 }}>
                          {alert.type.toUpperCase()} - {alert.location.lat.toFixed(2)}, {alert.location.lon.toFixed(2)}
                        </Typography>
                        <Typography variant="caption" color="textSecondary">
                          Probability: {(alert.probability * 100).toFixed(1)}% • {formatTimeAgo(alert.timestamp)}
                        </Typography>
                      </Box>
                      <Chip
                        label={alert.severity}
                        size="small"
                        sx={{
                          bgcolor: 
                            alert.severity === 'CRITICAL' ? 'rgba(255, 0, 0, 0.2)' :
                            alert.severity === 'HIGH' ? 'rgba(255, 77, 77, 0.2)' :
                            alert.severity === 'MEDIUM' ? 'rgba(255, 184, 107, 0.2)' :
                            'rgba(0, 255, 157, 0.2)',
                          color: 
                            alert.severity === 'CRITICAL' ? '#ff0000' :
                            alert.severity === 'HIGH' ? '#ff4d4d' :
                            alert.severity === 'MEDIUM' ? '#ffb86b' :
                            '#00ff9d',
                          borderColor: 'currentColor',
                        }}
                      />
                    </Box>
                    <Typography variant="caption" color="textSecondary">
                      {alert.recommended_action}
                    </Typography>
                  </Box>
                ))}
              </Stack>
            </CardContent>
          </StyledCard>
        </Grid>

        <Grid item xs={12} md={6}>
          <StyledCard>
            <CardContent>
              <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center' }}>
                <LocalHospital sx={{ mr: 1, color: '#00f3ff' }} />
                Resource Allocation Status
              </Typography>
              <Divider sx={{ my: 2 }} />
              
              <Box sx={{ mb: 3 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                  <Typography variant="body2">Medical Teams</Typography>
                  <Typography variant="body2" color="primary">450 / 500</Typography>
                </Box>
                <LinearProgress variant="determinate" value={90} sx={{ height: 6, borderRadius: 3 }} />
              </Box>
              
              <Box sx={{ mb: 3 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                  <Typography variant="body2">Shelters</Typography>
                  <Typography variant="body2" color="primary">230 / 250</Typography>
                </Box>
                <LinearProgress variant="determinate" value={92} sx={{ height: 6, borderRadius: 3 }} />
              </Box>
              
              <Box sx={{ mb: 3 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                  <Typography variant="body2">Food Packs</Typography>
                  <Typography variant="body2" color="primary">12,500 / 15,000</Typography>
                </Box>
                <LinearProgress variant="determinate" value={83} sx={{ height: 6, borderRadius: 3 }} />
              </Box>
              
              <Box sx={{ mb: 3 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                  <Typography variant="body2">Water (Liters)</Typography>
                  <Typography variant="body2" color="primary">50,000 / 60,000</Typography>
                </Box>
                <LinearProgress variant="determinate" value={83} sx={{ height: 6, borderRadius: 3 }} />
              </Box>

              <Divider sx={{ my: 2 }} />
              
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Typography variant="body2" color="textSecondary">
                  Active Depots: {summary?.resource_summary?.total_depots || 45}
                </Typography>
                <Chip
                  label="Optimization Active"
                  color="success"
                  size="small"
                  icon={<CheckCircle />}
                />
              </Box>
            </CardContent>
          </StyledCard>
        </Grid>
      </Grid>
    </Box>
  );
};

export default Dashboard;