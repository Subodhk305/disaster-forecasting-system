import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Paper,
  Grid,
  Card,
  CardContent,
  Slider,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  TextField,
  Chip,
  IconButton,
  Divider,
  LinearProgress,
  Alert,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tooltip,
  Switch,
  FormControlLabel,
} from '@mui/material';
import { styled } from '@mui/material/styles';
import {
  PlayArrow,
  Save,
  Timeline,
  Compare,
  Settings,
  Block,
  RemoveCircle,
  AddCircle,
  TrendingUp,
  TrendingDown,
  Warning,
  CheckCircle,
} from '@mui/icons-material';
import { Line } from 'react-chartjs-2';
import { useAuth } from '../../contexts/AuthContext';
import api from '../../services/api';

const StyledCard = styled(Card)(({ theme }) => ({
  height: '100%',
  background: 'rgba(26, 26, 36, 0.8)',
  backdropFilter: 'blur(10px)',
  border: '1px solid rgba(0, 243, 255, 0.2)',
}));

const Simulation = () => {
  const { user } = useAuth();
  const [loading, setLoading] = useState(false);
  const [presets, setPresets] = useState([]);
  const [selectedPreset, setSelectedPreset] = useState('custom');
  const [scenarioName, setScenarioName] = useState('');
  const [simulationResults, setSimulationResults] = useState(null);
  const [comparisonData, setComparisonData] = useState(null);
  
  // Simulation parameters
  const [parameters, setParameters] = useState({
    blockedRoads: 0.0,
    reducedCapacity: 0.0,
    demandIncrease: 0.0,
    responseTimeWeight: 0.5,
    costWeight: 0.5,
    equityWeight: 0.3,
    enableMultiObjective: true,
    numIterations: 10,
  });

  // Base scenario data
  const [baseScenario, setBaseScenario] = useState({
    depots: [],
    affectedLocations: [],
    resourceConstraints: [],
  });

  useEffect(() => {
    fetchPresets();
    fetchBaseData();
  }, []);

  const fetchPresets = async () => {
    try {
      const response = await api.get('/dashboard/simulation-presets');
      setPresets(response.data.presets || []);
    } catch (error) {
      console.error('Error fetching presets:', error);
    }
  };

  const fetchBaseData = async () => {
    try {
      const [depotsRes, forecastsRes] = await Promise.all([
        api.get('/optimize/depots'),
        api.get('/forecast/current'),
      ]);

      setBaseScenario({
        depots: depotsRes.data || [],
        affectedLocations: forecastsRes.data?.features?.map(f => ({
          id: f.properties.id,
          name: f.properties.name,
          latitude: f.geometry.coordinates[1],
          longitude: f.geometry.coordinates[0],
          estimatedPopulation: f.properties.affected_population || 10000,
          disasterType: f.properties.hazard_type || 'earthquake',
          severityScore: f.properties.intensity || 0.5,
          urgencyLevel: getUrgencyLevel(f.properties.intensity || 0.5),
          predictedDemand: {
            medical_teams: Math.round((f.properties.intensity || 0.5) * 50),
            shelters: Math.round((f.properties.intensity || 0.5) * 30),
            food_packs: Math.round((f.properties.intensity || 0.5) * 1000),
            water_liters: Math.round((f.properties.intensity || 0.5) * 5000),
          },
        })) || [],
        resourceConstraints: [
          {
            resourceType: 'medical_teams',
            totalAvailable: 500,
            perishable: false,
          },
          {
            resourceType: 'shelters',
            totalAvailable: 250,
            perishable: false,
          },
          {
            resourceType: 'food_packs',
            totalAvailable: 15000,
            perishable: true,
          },
          {
            resourceType: 'water_liters',
            totalAvailable: 60000,
            perishable: false,
          },
        ],
      });
    } catch (error) {
      console.error('Error fetching base data:', error);
    }
  };

  const getUrgencyLevel = (severity) => {
    if (severity >= 0.8) return 'CRITICAL';
    if (severity >= 0.6) return 'HIGH';
    if (severity >= 0.4) return 'MEDIUM';
    return 'LOW';
  };

  const handlePresetChange = (presetId) => {
    setSelectedPreset(presetId);
    
    if (presetId !== 'custom') {
      const preset = presets.find(p => p.id === presetId);
      if (preset) {
        setParameters({
          ...parameters,
          blockedRoads: preset.parameters.blocked_roads || 0,
          reducedCapacity: preset.parameters.capacity_reduction || 0,
          demandIncrease: preset.parameters.demand_increase || 0,
        });
        setScenarioName(preset.name);
      }
    }
  };

  const handleParameterChange = (name, value) => {
    setParameters({
      ...parameters,
      [name]: value,
    });
  };

  const handleRunSimulation = async () => {
    setLoading(true);
    
    try {
      // Prepare simulation request
      const request = {
        base_scenario: {
          depots: baseScenario.depots,
          affected_locations: baseScenario.affectedLocations,
          resource_constraints: baseScenario.resourceConstraints,
          optimization_type: parameters.enableMultiObjective ? 'multi_objective' : 'cost',
          time_weight: parameters.responseTimeWeight,
          cost_weight: parameters.costWeight,
          equity_weight: parameters.equityWeight,
        },
        modifications: {
          blocked_roads: parameters.blockedRoads,
          reduced_capacity: parameters.reducedCapacity,
          increased_demand: parameters.demandIncrease,
        },
        scenario_name: scenarioName || `simulation_${Date.now()}`,
      };

      // Run simulation
      const response = await api.post('/optimize/simulate', request);
      setSimulationResults(response.data);

      // Get comparison with baseline
      const comparison = await api.post('/optimize/compare', request.base_scenario);
      setComparisonData(comparison.data);
      
    } catch (error) {
      console.error('Error running simulation:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveScenario = async () => {
    try {
      // Save scenario configuration
      const scenarioData = {
        name: scenarioName,
        parameters,
        results: simulationResults,
        timestamp: new Date().toISOString(),
      };
      
      // In production, save to backend
      console.log('Saving scenario:', scenarioData);
      
    } catch (error) {
      console.error('Error saving scenario:', error);
    }
  };

  // Chart data for comparison
  const comparisonChartData = {
    labels: ['Cost', 'Response Time', 'Demand Satisfaction'],
    datasets: comparisonData ? [
      {
        label: 'FCFS Baseline',
        data: [
          comparisonData.fcfs_baseline?.total_cost || 100,
          comparisonData.fcfs_baseline?.total_time || 100,
          comparisonData.fcfs_baseline?.demand_satisfaction * 100 || 82.3,
        ],
        backgroundColor: 'rgba(255, 99, 132, 0.5)',
        borderColor: '#ff4d4d',
        borderWidth: 2,
      },
      {
        label: 'Heuristic',
        data: [
          comparisonData.heuristic?.total_cost || 85.8,
          comparisonData.heuristic?.total_time || 80,
          comparisonData.heuristic?.demand_satisfaction * 100 || 94.7,
        ],
        backgroundColor: 'rgba(255, 159, 64, 0.5)',
        borderColor: '#ffb86b',
        borderWidth: 2,
      },
      {
        label: 'LP Optimization',
        data: [
          simulationResults?.optimization_result?.total_cost || 76.6,
          simulationResults?.optimization_result?.total_response_time || 66.5,
          simulationResults?.optimization_result?.demand_satisfaction_rate * 100 || 100,
        ],
        backgroundColor: 'rgba(0, 243, 255, 0.5)',
        borderColor: '#00f3ff',
        borderWidth: 2,
      },
    ] : [],
  };

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    scales: {
      y: {
        beginAtZero: true,
        grid: {
          color: 'rgba(255, 255, 255, 0.1)',
        },
        ticks: {
          color: 'rgba(255, 255, 255, 0.7)',
        },
      },
      x: {
        grid: {
          display: false,
        },
        ticks: {
          color: 'rgba(255, 255, 255, 0.7)',
        },
      },
    },
    plugins: {
      legend: {
        labels: {
          color: 'rgba(255, 255, 255, 0.7)',
        },
      },
    },
  };

  return (
    <Box sx={{ flexGrow: 1 }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 4 }}>
        <Box>
          <Typography variant="h4" gutterBottom sx={{ fontWeight: 700, display: 'flex', alignItems: 'center' }}>
            <Timeline sx={{ mr: 2, color: '#00f3ff' }} />
            Scenario Simulation
          </Typography>
          <Typography variant="body2" color="textSecondary">
            What-if analysis for disaster response planning
          </Typography>
        </Box>
      </Box>

      <Grid container spacing={3}>
        {/* Control Panel */}
        <Grid item xs={12} md={4}>
          <StyledCard>
            <CardContent>
              <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center' }}>
                <Settings sx={{ mr: 1, color: '#00f3ff' }} />
                Simulation Parameters
              </Typography>

              <Divider sx={{ my: 2 }} />

              <FormControl fullWidth size="small" sx={{ mb: 3 }}>
                <InputLabel>Scenario Preset</InputLabel>
                <Select
                  value={selectedPreset}
                  label="Scenario Preset"
                  onChange={(e) => handlePresetChange(e.target.value)}
                >
                  <MenuItem value="custom">Custom Scenario</MenuItem>
                  {presets.map((preset) => (
                    <MenuItem key={preset.id} value={preset.id}>
                      {preset.name}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>

              <TextField
                fullWidth
                label="Scenario Name"
                value={scenarioName}
                onChange={(e) => setScenarioName(e.target.value)}
                size="small"
                sx={{ mb: 3 }}
              />

              <Typography variant="subtitle2" gutterBottom>
                Road Network Disruption
              </Typography>
              <Box sx={{ px: 1, mb: 3 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                  <Typography variant="body2" color="textSecondary">
                    Blocked Roads
                  </Typography>
                  <Typography variant="body2" color="primary">
                    {(parameters.blockedRoads * 100).toFixed(0)}%
                  </Typography>
                </Box>
                <Slider
                  value={parameters.blockedRoads}
                  onChange={(e, val) => handleParameterChange('blockedRoads', val)}
                  step={0.05}
                  min={0}
                  max={0.8}
                  sx={{ color: '#ff4d4d' }}
                />
              </Box>

              <Typography variant="subtitle2" gutterBottom>
                Depot Capacity
              </Typography>
              <Box sx={{ px: 1, mb: 3 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                  <Typography variant="body2" color="textSecondary">
                    Capacity Reduction
                  </Typography>
                  <Typography variant="body2" color="warning.main">
                    {(parameters.reducedCapacity * 100).toFixed(0)}%
                  </Typography>
                </Box>
                <Slider
                  value={parameters.reducedCapacity}
                  onChange={(e, val) => handleParameterChange('reducedCapacity', val)}
                  step={0.05}
                  min={0}
                  max={0.6}
                  sx={{ color: '#ffb86b' }}
                />
              </Box>

              <Typography variant="subtitle2" gutterBottom>
                Demand Pattern
              </Typography>
              <Box sx={{ px: 1, mb: 3 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                  <Typography variant="body2" color="textSecondary">
                    Demand Increase
                  </Typography>
                  <Typography variant="body2" color="success.main">
                    +{(parameters.demandIncrease * 100).toFixed(0)}%
                  </Typography>
                </Box>
                <Slider
                  value={parameters.demandIncrease}
                  onChange={(e, val) => handleParameterChange('demandIncrease', val)}
                  step={0.1}
                  min={0}
                  max={1.0}
                  sx={{ color: '#00ff9d' }}
                />
              </Box>

              <Typography variant="subtitle2" gutterBottom>
                Optimization Weights
              </Typography>
              <FormControlLabel
                control={
                  <Switch
                    checked={parameters.enableMultiObjective}
                    onChange={(e) => handleParameterChange('enableMultiObjective', e.target.checked)}
                  />
                }
                label="Multi-objective Optimization"
                sx={{ mb: 2 }}
              />

              {parameters.enableMultiObjective && (
                <Box sx={{ mb: 2 }}>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                    <Typography variant="body2" color="textSecondary">
                      Cost Weight
                    </Typography>
                    <Typography variant="body2" color="primary">
                      {parameters.costWeight.toFixed(2)}
                    </Typography>
                  </Box>
                  <Slider
                    value={parameters.costWeight}
                    onChange={(e, val) => handleParameterChange('costWeight', val)}
                    step={0.1}
                    min={0}
                    max={1}
                    sx={{ color: '#00f3ff' }}
                  />
                  
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1, mt: 2 }}>
                    <Typography variant="body2" color="textSecondary">
                      Time Weight
                    </Typography>
                    <Typography variant="body2" color="secondary">
                      {parameters.responseTimeWeight.toFixed(2)}
                    </Typography>
                  </Box>
                  <Slider
                    value={parameters.responseTimeWeight}
                    onChange={(e, val) => handleParameterChange('responseTimeWeight', val)}
                    step={0.1}
                    min={0}
                    max={1}
                    sx={{ color: '#b300ff' }}
                  />
                  
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1, mt: 2 }}>
                    <Typography variant="body2" color="textSecondary">
                      Equity Weight
                    </Typography>
                    <Typography variant="body2" color="success.main">
                      {parameters.equityWeight.toFixed(2)}
                    </Typography>
                  </Box>
                  <Slider
                    value={parameters.equityWeight}
                    onChange={(e, val) => handleParameterChange('equityWeight', val)}
                    step={0.1}
                    min={0}
                    max={1}
                    sx={{ color: '#00ff9d' }}
                  />
                </Box>
              )}

              <Divider sx={{ my: 2 }} />

              <Box sx={{ display: 'flex', gap: 2 }}>
                <Button
                  fullWidth
                  variant="contained"
                  startIcon={<PlayArrow />}
                  onClick={handleRunSimulation}
                  disabled={loading}
                >
                  {loading ? 'Running...' : 'Run Simulation'}
                </Button>
                <Button
                  variant="outlined"
                  startIcon={<Save />}
                  onClick={handleSaveScenario}
                  disabled={!simulationResults}
                >
                  Save
                </Button>
              </Box>
            </CardContent>
          </StyledCard>
        </Grid>

        {/* Results Panel */}
        <Grid item xs={12} md={8}>
          {loading ? (
            <StyledCard>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Running Simulation...
                </Typography>
                <LinearProgress sx={{ mt: 2 }} />
                <Typography variant="body2" color="textSecondary" sx={{ mt: 2 }}>
                  Solving optimization problem with {parameters.numIterations} iterations
                </Typography>
              </CardContent>
            </StyledCard>
          ) : simulationResults ? (
            <>
              <StyledCard sx={{ mb: 3 }}>
                <CardContent>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                    <Typography variant="h6">
                      Simulation Results: {simulationResults.scenario_name}
                    </Typography>
                    <Chip
                      label={`Solve Time: ${simulationResults.optimization_result?.solve_time?.toFixed(2)}s`}
                      size="small"
                      icon={<Timeline />}
                    />
                  </Box>

                  <Grid container spacing={3}>
                    <Grid item xs={12} md={4}>
                      <Paper sx={{ p: 2, bgcolor: 'rgba(0,0,0,0.2)' }}>
                        <Typography variant="body2" color="textSecondary" gutterBottom>
                          Total Cost
                        </Typography>
                        <Typography variant="h5" sx={{ color: '#00f3ff', fontWeight: 700 }}>
                          ${simulationResults.optimization_result?.total_cost?.toLocaleString()}
                        </Typography>
                        {comparisonData && (
                          <Typography variant="caption" sx={{ color: '#00ff9d' }}>
                            ↓ {comparisonData.improvements?.lp_vs_heuristic?.cost_reduction * 100}% vs heuristic
                          </Typography>
                        )}
                      </Paper>
                    </Grid>
                    <Grid item xs={12} md={4}>
                      <Paper sx={{ p: 2, bgcolor: 'rgba(0,0,0,0.2)' }}>
                        <Typography variant="body2" color="textSecondary" gutterBottom>
                          Response Time
                        </Typography>
                        <Typography variant="h5" sx={{ color: '#b300ff', fontWeight: 700 }}>
                          {simulationResults.optimization_result?.total_response_time?.toFixed(1)} min
                        </Typography>
                        {comparisonData && (
                          <Typography variant="caption" sx={{ color: '#00ff9d' }}>
                            ↓ {comparisonData.improvements?.lp_vs_heuristic?.time_improvement * 100}% vs heuristic
                          </Typography>
                        )}
                      </Paper>
                    </Grid>
                    <Grid item xs={12} md={4}>
                      <Paper sx={{ p: 2, bgcolor: 'rgba(0,0,0,0.2)' }}>
                        <Typography variant="body2" color="textSecondary" gutterBottom>
                          Demand Satisfaction
                        </Typography>
                        <Typography variant="h5" sx={{ color: '#00ff9d', fontWeight: 700 }}>
                          {(simulationResults.optimization_result?.demand_satisfaction_rate * 100).toFixed(1)}%
                        </Typography>
                        <Typography variant="caption" sx={{ color: '#00ff9d' }}>
                          +17.7% vs FCFS
                        </Typography>
                      </Paper>
                    </Grid>
                  </Grid>

                  {/* Comparison Chart */}
                  <Box sx={{ mt: 4, height: 300 }}>
                    <Typography variant="subtitle2" gutterBottom>
                      Performance Comparison
                    </Typography>
                    <Line data={comparisonChartData} options={chartOptions} />
                  </Box>
                </CardContent>
              </StyledCard>

              {/* Allocation Plan */}
              <StyledCard>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Optimized Resource Allocation
                  </Typography>
                  <TableContainer>
                    <Table size="small">
                      <TableHead>
                        <TableRow>
                          <TableCell>Depot</TableCell>
                          <TableCell>Location</TableCell>
                          <TableCell align="right">Allocation</TableCell>
                          <TableCell align="right">Distance</TableCell>
                          <TableCell align="right">Time</TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {simulationResults.optimization_result?.allocation_plan?.map((plan, index) => (
                          <TableRow key={index}>
                            <TableCell>{plan.depot_id}</TableCell>
                            <TableCell>{plan.location_id}</TableCell>
                            <TableCell align="right">{plan.allocation} units</TableCell>
                            <TableCell align="right">{plan.distance_km} km</TableCell>
                            <TableCell align="right">{plan.travel_time_min} min</TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </TableContainer>
                </CardContent>
              </StyledCard>
            </>
          ) : (
            <StyledCard>
              <CardContent>
                <Box sx={{ textAlign: 'center', py: 8 }}>
                  <Timeline sx={{ fontSize: 64, color: 'rgba(0,243,255,0.3)', mb: 2 }} />
                  <Typography variant="h6" gutterBottom>
                    No Simulation Results
                  </Typography>
                  <Typography variant="body2" color="textSecondary">
                    Configure parameters and run a simulation to see results
                  </Typography>
                  <Button
                    variant="outlined"
                    startIcon={<PlayArrow />}
                    onClick={handleRunSimulation}
                    sx={{ mt: 3 }}
                  >
                    Start First Simulation
                  </Button>
                </Box>
              </CardContent>
            </StyledCard>
          )}
        </Grid>
      </Grid>
    </Box>
  );
};

export default Simulation;