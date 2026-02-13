import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Box,
  Paper,
  Typography,
  IconButton,
  Slider,
  Chip,
  Switch,
  FormControlLabel,
  Drawer,
  List,
  ListItem,
  ListItemText,
  Divider,
  Tooltip,
  Button,
  CircularProgress,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Alert,
} from '@mui/material';
import { styled } from '@mui/material/styles';
import {
  Layers,
  Map as MapIcon,
  FilterList,
  MyLocation,
  ZoomIn,
  ZoomOut,
  Refresh,
  Info,
  LocationOn,
  Warning,
  TrendingUp,
  LocalHospital,
  Storefront,
  Timeline,
  Settings,
} from '@mui/icons-material';

// MapLibre GL - Free alternative to Mapbox (no credit card required)
import maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';

import { useWebSocket } from '../../contexts/WebSocketContext';
import api from '../../services/api';

// ===========================================
// FREE MAP PROVIDER - MAPTILER
// Sign up free at: https://cloud.maptiler.com/
// No credit card required - 100,000 map views/month
// ===========================================
const MAPTILER_KEY = process.env.REACT_APP_MAPTILER_KEY;
const MAP_STYLE = `https://api.maptiler.com/maps/dark/style.json?key=${MAPTILER_KEY}`;

// Fallback - OpenStreetMap with dark theme (completely free, no key required)
const OSM_DARK_STYLE = 'https://tiles.stadiamaps.com/styles/stamen_toner.json'; // Free dark style

const MapContainer = styled(Box)(({ theme }) => ({
  position: 'relative',
  width: '100%',
  height: 'calc(100vh - 180px)',
  borderRadius: theme.shape.borderRadius,
  overflow: 'hidden',
  border: '1px solid rgba(0, 243, 255, 0.2)',
  boxShadow: '0 0 30px rgba(0, 243, 255, 0.1)',
  '& .maplibregl-canvas': {
    outline: 'none',
  },
  '& .maplibregl-ctrl-group': {
    background: 'rgba(26, 26, 36, 0.9)',
    backdropFilter: 'blur(10px)',
    border: '1px solid rgba(0, 243, 255, 0.2)',
    borderRadius: '8px',
    '& button': {
      color: '#fff',
      '&:hover': {
        background: 'rgba(0, 243, 255, 0.1)',
      },
    },
  },
  '& .maplibregl-ctrl-attrib': {
    background: 'rgba(26, 26, 36, 0.7)',
    backdropFilter: 'blur(5px)',
    color: 'rgba(255,255,255,0.7)',
    '& a': {
      color: '#00f3ff',
    },
  },
}));

const ControlPanel = styled(Paper)(({ theme }) => ({
  position: 'absolute',
  top: theme.spacing(2),
  right: theme.spacing(2),
  width: 300,
  padding: theme.spacing(2),
  zIndex: 10,
  background: 'rgba(26, 26, 36, 0.9)',
  backdropFilter: 'blur(10px)',
  border: '1px solid rgba(0, 243, 255, 0.2)',
}));

const LegendItem = styled(Box)(({ color }) => ({
  width: 12,
  height: 12,
  borderRadius: 2,
  backgroundColor: color,
  marginRight: 8,
  boxShadow: `0 0 10px ${color}`,
}));

const MapView = () => {
  const mapContainer = useRef(null);
  const map = useRef(null);
  const { lastMessage } = useWebSocket();
  
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [hazardData, setHazardData] = useState(null);
  const [depots, setDepots] = useState([]);
  const [allocations, setAllocations] = useState([]);
  const [selectedLayer, setSelectedLayer] = useState('hazards');
  const [opacity, setOpacity] = useState(0.8);
  const [showDepots, setShowDepots] = useState(true);
  const [showRoutes, setShowRoutes] = useState(true);
  const [selectedLocation, setSelectedLocation] = useState(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [timeFilter, setTimeFilter] = useState('24h');
  const [mapProvider, setMapProvider] = useState('maptiler'); // or 'osm'

  // Initialize MapLibre GL map
  useEffect(() => {
    if (!mapContainer.current) return;

    const initializeMap = async () => {
      try {
        setLoading(true);
        setError(null);

        // Use MapTiler if key exists, otherwise use OSM dark style
        const styleUrl = MAPTILER_KEY ? MAP_STYLE : OSM_DARK_STYLE;

        map.current = new maplibregl.Map({
          container: mapContainer.current,
          style: styleUrl,
          center: [0, 20],
          zoom: 2,
          pitch: 45,
          bearing: 0,
          antialias: true,
        });

        // Add navigation controls
        map.current.addControl(new maplibregl.NavigationControl(), 'top-left');
        map.current.addControl(new maplibregl.FullscreenControl(), 'top-left');
        map.current.addControl(new maplibregl.ScaleControl(), 'bottom-left');

        // Add geolocation control
        map.current.addControl(
          new maplibregl.GeolocateControl({
            positionOptions: { enableHighAccuracy: true },
            trackUserLocation: true,
            showUserHeading: true,
          }),
          'top-left'
        );

        // Wait for map to load
        map.current.on('load', async () => {
          console.log('Map loaded successfully');
          await loadMapData();
          setupMapLayers();
          setLoading(false);
        });

        // Handle map errors
        map.current.on('error', (e) => {
          console.error('Map error:', e);
          setError('Failed to load map. Using fallback style...');
          // Fallback to OSM if MapTiler fails
          if (mapProvider === 'maptiler' && !MAPTILER_KEY) {
            map.current.setStyle(OSM_DARK_STYLE);
          }
        });

      } catch (err) {
        console.error('Error initializing map:', err);
        setError('Failed to initialize map. Please refresh the page.');
        setLoading(false);
      }
    };

    initializeMap();

    // Cleanup
    return () => {
      if (map.current) {
        map.current.remove();
      }
    };
  }, []);

  // Handle WebSocket messages
  useEffect(() => {
    if (lastMessage) {
      handleWebSocketMessage(lastMessage);
    }
  }, [lastMessage]);

  // Load map data from API
  const loadMapData = async () => {
    try {
      const [hazardRes, depotsRes, allocationRes] = await Promise.all([
        api.get('/dashboard/heatmap-data'),
        api.get('/optimize/depots'),
        api.get('/dashboard/resource-allocation'),
      ]);

      setHazardData(hazardRes.data);
      setDepots(depotsRes.data || []);
      setAllocations(allocationRes.data?.allocation_plan || []);
      
      // Update map layers with new data
      if (map.current?.loaded()) {
        setupMapLayers();
      }
    } catch (error) {
      console.error('Error loading map data:', error);
      setError('Failed to load map data. Please try again.');
    }
  };

  // Setup map layers
  const setupMapLayers = () => {
    if (!map.current || !map.current.loaded()) return;

    try {
      // Remove existing layers if they exist
      ['hazard-heat', 'severity-contours'].forEach(layerId => {
        if (map.current.getLayer(layerId)) {
          map.current.removeLayer(layerId);
        }
      });

      if (map.current.getSource('hazards')) {
        map.current.removeSource('hazards');
      }

      // Add hazard heatmap layer
      if (hazardData && hazardData.features?.length > 0) {
        map.current.addSource('hazards', {
          type: 'geojson',
          data: hazardData,
        });

        // Heatmap layer
        map.current.addLayer({
          id: 'hazard-heat',
          type: 'heatmap',
          source: 'hazards',
          paint: {
            'heatmap-weight': ['get', 'intensity'],
            'heatmap-intensity': ['interpolate', ['linear'], ['zoom'], 0, 1, 9, 3],
            'heatmap-color': [
              'interpolate',
              ['linear'],
              ['heatmap-density'],
              0, 'rgba(0, 0, 0, 0)',
              0.2, '#5e0c9b',
              0.4, '#8a2be2',
              0.6, '#ff00ff',
              0.8, '#ff1493',
              1.0, '#ff4500',
            ],
            'heatmap-radius': ['interpolate', ['linear'], ['zoom'], 0, 2, 9, 20],
            'heatmap-opacity': opacity,
          },
        });

        // Severity contours for high-risk areas
        map.current.addLayer({
          id: 'severity-contours',
          type: 'line',
          source: 'hazards',
          paint: {
            'line-color': '#ff00ff',
            'line-width': 2,
            'line-opacity': 0.5,
            'line-dasharray': [2, 2],
          },
          filter: ['>=', ['get', 'intensity'], 0.7],
        });
      }

      // Add depot markers
      if (showDepots && depots.length > 0) {
        depots.forEach((depot) => {
          // Create custom marker element
          const el = document.createElement('div');
          el.className = 'depot-marker';
          el.innerHTML = '🏢';
          el.style.fontSize = '24px';
          el.style.filter = 'drop-shadow(0 0 10px #00f3ff)';
          el.style.cursor = 'pointer';

          // Create popup
          const popup = new maplibregl.Popup({ offset: 25 })
            .setHTML(`
              <div style="color: #000; padding: 10px; background: rgba(26,26,36,0.95); color: #fff; border: 1px solid #00f3ff; border-radius: 8px;">
                <h3 style="margin: 0 0 5px; color: #00f3ff;">${depot.name}</h3>
                <p style="margin: 0;">Medical Teams: ${depot.supplies?.medical_teams || 0}</p>
                <p style="margin: 0;">Shelters: ${depot.supplies?.shelters || 0}</p>
                <p style="margin: 0;">Food Packs: ${depot.supplies?.food_packs || 0}</p>
                <p style="margin: 0;">Water (L): ${depot.supplies?.water_liters || 0}</p>
              </div>
            `);

          // Add marker to map
          new maplibregl.Marker({ element: el })
            .setLngLat([depot.longitude, depot.latitude])
            .setPopup(popup)
            .addTo(map.current);
        });
      }

      // Add allocation routes
      if (showRoutes && allocations.length > 0) {
        allocations.forEach((allocation) => {
          const depot = depots.find((d) => d.id === allocation.depot_id);
          const location = hazardData?.features?.find(
            (f) => f.properties?.id === allocation.location_id
          );

          if (depot && location) {
            const routeId = `route-${allocation.depot_id}-${allocation.location_id}`;
            
            // Remove existing route layer
            if (map.current.getLayer(routeId)) {
              map.current.removeLayer(routeId);
            }
            if (map.current.getSource(routeId)) {
              map.current.removeSource(routeId);
            }

            // Add new route
            map.current.addSource(routeId, {
              type: 'geojson',
              data: {
                type: 'Feature',
                geometry: {
                  type: 'LineString',
                  coordinates: [
                    [depot.longitude, depot.latitude],
                    [location.geometry.coordinates[0], location.geometry.coordinates[1]],
                  ],
                },
              },
            });

            map.current.addLayer({
              id: routeId,
              type: 'line',
              source: routeId,
              layout: {
                'line-join': 'round',
                'line-cap': 'round',
              },
              paint: {
                'line-color': '#00f3ff',
                'line-width': 3,
                'line-opacity': 0.7,
                'line-dasharray': [0, 4, 3],
              },
            });
          }
        });
      }
    } catch (error) {
      console.error('Error setting up map layers:', error);
    }
  };

  // Handle WebSocket messages
  const handleWebSocketMessage = (message) => {
    const { type, data } = message;
    
    if (type === 'alerts:disaster') {
      loadMapData();
    } else if (type === 'optimization:results') {
      loadMapData();
    }
  };

  // Toggle layer visibility
  const handleLayerToggle = (layer) => {
    setSelectedLayer(layer);
    
    if (!map.current) return;

    if (layer === 'hazards') {
      ['hazard-heat', 'severity-contours'].forEach(layerId => {
        if (map.current.getLayer(layerId)) {
          map.current.setLayoutProperty(layerId, 'visibility', 'visible');
        }
      });
    }
  };

  // Handle heatmap opacity change
  const handleOpacityChange = (event, newValue) => {
    setOpacity(newValue);
    if (map.current?.getLayer('hazard-heat')) {
      map.current.setPaintProperty('hazard-heat', 'heatmap-opacity', newValue);
    }
  };

  // Handle map click
  const handleMapClick = (e) => {
    if (!map.current) return;

    const features = map.current.queryRenderedFeatures(e.point);
    
    if (features.length > 0) {
      const hazard = features.find((f) => f.layer.id === 'hazard-heat');
      if (hazard) {
        setSelectedLocation({
          coordinates: hazard.geometry.coordinates,
          properties: hazard.properties,
        });
        setDrawerOpen(true);
      }
    }
  };

  // Fly to location
  const flyToLocation = (lng, lat) => {
    if (map.current) {
      map.current.flyTo({
        center: [lng, lat],
        zoom: 8,
        essential: true,
      });
    }
  };

  // Refresh map data
  const handleRefresh = () => {
    setError(null);
    loadMapData();
  };

  // Toggle map provider
  const toggleMapProvider = () => {
    const newProvider = mapProvider === 'maptiler' ? 'osm' : 'maptiler';
    setMapProvider(newProvider);
    
    if (map.current) {
      const styleUrl = newProvider === 'maptiler' && MAPTILER_KEY 
        ? MAP_STYLE 
        : OSM_DARK_STYLE;
      map.current.setStyle(styleUrl);
    }
  };

  return (
    <Box sx={{ position: 'relative' }}>
      {/* Map Container */}
      <MapContainer ref={mapContainer} onClick={handleMapClick}>
        {loading && (
          <Box
            sx={{
              position: 'absolute',
              top: '50%',
              left: '50%',
              transform: 'translate(-50%, -50%)',
              zIndex: 20,
              textAlign: 'center',
            }}
          >
            <CircularProgress size={60} sx={{ color: '#00f3ff' }} />
            <Typography variant="body2" sx={{ mt: 2, color: '#00f3ff' }}>
              Loading Map Data...
            </Typography>
          </Box>
        )}

        {error && (
          <Alert
            severity="warning"
            sx={{
              position: 'absolute',
              top: 20,
              left: '50%',
              transform: 'translateX(-50%)',
              zIndex: 20,
              bgcolor: 'rgba(255, 184, 107, 0.9)',
              color: '#000',
              border: '1px solid #ffb86b',
            }}
            action={
              <Button color="inherit" size="small" onClick={handleRefresh}>
                Retry
              </Button>
            }
          >
            {error}
          </Alert>
        )}
      </MapContainer>

      {/* Control Panel */}
      <ControlPanel elevation={6}>
        <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center' }}>
          <Layers sx={{ mr: 1, color: '#00f3ff' }} />
          Map Controls
          <Chip
            label={MAPTILER_KEY ? 'MapTiler' : 'OpenStreetMap'}
            size="small"
            sx={{ ml: 1, bgcolor: 'rgba(0,243,255,0.1)', color: '#00f3ff' }}
          />
        </Typography>

        <Divider sx={{ my: 2 }} />

        {/* Map Provider Info */}
        {!MAPTILER_KEY && (
          <Alert severity="info" sx={{ mb: 2, fontSize: '0.75rem' }}>
            Using free OpenStreetMap. Get MapTiler key for better dark theme.
          </Alert>
        )}

        <Typography variant="subtitle2" gutterBottom>
          Hazard Layers
        </Typography>
        <FormControlLabel
          control={
            <Switch
              checked={selectedLayer === 'hazards'}
              onChange={() => handleLayerToggle('hazards')}
              color="primary"
            />
          }
          label="Disaster Heatmap"
        />
        <FormControlLabel
          control={
            <Switch
              checked={showDepots}
              onChange={(e) => {
                setShowDepots(e.target.checked);
                if (e.target.checked) {
                  setupMapLayers();
                }
              }}
              color="secondary"
            />
          }
          label="Resource Depots"
        />
        <FormControlLabel
          control={
            <Switch
              checked={showRoutes}
              onChange={(e) => {
                setShowRoutes(e.target.checked);
                if (e.target.checked) {
                  setupMapLayers();
                }
              }}
              color="info"
            />
          }
          label="Optimization Routes"
        />

        <Box sx={{ mt: 2 }}>
          <Typography variant="subtitle2" gutterBottom>
            Heatmap Opacity
          </Typography>
          <Slider
            value={opacity}
            onChange={handleOpacityChange}
            min={0}
            max={1}
            step={0.1}
            sx={{ color: '#00f3ff' }}
          />
        </Box>

        <Box sx={{ mt: 2 }}>
          <Typography variant="subtitle2" gutterBottom>
            Time Filter
          </Typography>
          <FormControl fullWidth size="small">
            <Select
              value={timeFilter}
              onChange={(e) => setTimeFilter(e.target.value)}
              sx={{ bgcolor: 'rgba(0,0,0,0.2)' }}
            >
              <MenuItem value="24h">Last 24 Hours</MenuItem>
              <MenuItem value="7d">Last 7 Days</MenuItem>
              <MenuItem value="30d">Last 30 Days</MenuItem>
            </Select>
          </FormControl>
        </Box>

        <Divider sx={{ my: 2 }} />

        <Typography variant="subtitle2" gutterBottom>
          Legend
        </Typography>
        <List dense>
          <ListItem>
            <LegendItem color="#ff4500" />
            <ListItemText primary="Critical Hazard (90%+)" />
          </ListItem>
          <ListItem>
            <LegendItem color="#ff1493" />
            <ListItemText primary="High Hazard (70-89%)" />
          </ListItem>
          <ListItem>
            <LegendItem color="#ff00ff" />
            <ListItemText primary="Medium Hazard (50-69%)" />
          </ListItem>
          <ListItem>
            <LegendItem color="#8a2be2" />
            <ListItemText primary="Low Hazard (30-49%)" />
          </ListItem>
          <ListItem>
            <LegendItem color="#00f3ff" />
            <ListItemText primary="Resource Depot" />
          </ListItem>
          <ListItem>
            <LegendItem color="#b300ff" />
            <ListItemText primary="Optimization Route" />
          </ListItem>
        </List>

        <Button
          fullWidth
          variant="outlined"
          startIcon={<Refresh />}
          onClick={handleRefresh}
          sx={{ mt: 2 }}
        >
          Refresh Map Data
        </Button>

        {MAPTILER_KEY && (
          <Button
            fullWidth
            variant="text"
            startIcon={<MapIcon />}
            onClick={toggleMapProvider}
            sx={{ mt: 1 }}
          >
            Switch to {mapProvider === 'maptiler' ? 'OSM' : 'MapTiler'}
          </Button>
        )}
      </ControlPanel>

      {/* Location Details Drawer */}
      <Drawer
        anchor="right"
        open={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        PaperProps={{
          sx: {
            width: 350,
            bgcolor: 'rgba(26, 26, 36, 0.95)',
            backdropFilter: 'blur(10px)',
            borderLeft: '1px solid rgba(0, 243, 255, 0.2)',
          },
        }}
      >
        <Box sx={{ p: 3 }}>
          <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center' }}>
            <LocationOn sx={{ mr: 1, color: '#00f3ff' }} />
            Location Details
          </Typography>

          <Divider sx={{ my: 2 }} />

          {selectedLocation && (
            <>
              <Typography variant="subtitle2" gutterBottom>
                Coordinates
              </Typography>
              <Typography variant="body2" color="textSecondary" paragraph>
                Lat: {selectedLocation.coordinates[1].toFixed(4)}°<br />
                Lng: {selectedLocation.coordinates[0].toFixed(4)}°
              </Typography>

              <Typography variant="subtitle2" gutterBottom>
                Hazard Assessment
              </Typography>
              <Box sx={{ mb: 2 }}>
                <Chip
                  label={`Risk Level: ${
                    selectedLocation.properties?.intensity > 0.7
                      ? 'CRITICAL'
                      : selectedLocation.properties?.intensity > 0.5
                      ? 'HIGH'
                      : selectedLocation.properties?.intensity > 0.3
                      ? 'MEDIUM'
                      : 'LOW'
                  }`}
                  sx={{
                    bgcolor: selectedLocation.properties?.intensity > 0.7
                      ? 'rgba(255, 0, 0, 0.2)'
                      : selectedLocation.properties?.intensity > 0.5
                      ? 'rgba(255, 77, 77, 0.2)'
                      : selectedLocation.properties?.intensity > 0.3
                      ? 'rgba(255, 184, 107, 0.2)'
                      : 'rgba(0, 255, 157, 0.2)',
                    color: selectedLocation.properties?.intensity > 0.7
                      ? '#ff0000'
                      : selectedLocation.properties?.intensity > 0.5
                      ? '#ff4d4d'
                      : selectedLocation.properties?.intensity > 0.3
                      ? '#ffb86b'
                      : '#00ff9d',
                    border: '1px solid currentColor',
                  }}
                  size="small"
                />
                <Typography variant="body2" sx={{ mt: 1 }}>
                  Probability: {(selectedLocation.properties?.intensity * 100).toFixed(1)}%
                </Typography>
                <Typography variant="body2" sx={{ mt: 1 }}>
                  Severity Score: {selectedLocation.properties?.severity?.toFixed(2) || 'N/A'}
                </Typography>
              </Box>

              <Typography variant="subtitle2" gutterBottom>
                Nearby Resources
              </Typography>
              <List dense>
                {depots.slice(0, 3).map((depot) => (
                  <ListItem key={depot.id}>
                    <ListItemText
                      primary={depot.name}
                      secondary={`Medical: ${depot.supplies?.medical_teams || 0} | Distance: ${calculateDistance(
                        selectedLocation.coordinates[1],
                        selectedLocation.coordinates[0],
                        depot.latitude,
                        depot.longitude
                      ).toFixed(1)} km`}
                    />
                  </ListItem>
                ))}
              </List>

              <Button
                fullWidth
                variant="contained"
                startIcon={<MyLocation />}
                onClick={() =>
                  flyToLocation(
                    selectedLocation.coordinates[0],
                    selectedLocation.coordinates[1]
                  )
                }
                sx={{ mt: 2 }}
              >
                Center Map
              </Button>
            </>
          )}
        </Box>
      </Drawer>
    </Box>
  );
};

// Helper function to calculate distance between coordinates
const calculateDistance = (lat1, lon1, lat2, lon2) => {
  const R = 6371; // Earth's radius in km
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLon = ((lon2 - lon1) * Math.PI) / 180;
  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos((lat1 * Math.PI) / 180) *
      Math.cos((lat2 * Math.PI) / 180) *
      Math.sin(dLon / 2) *
      Math.sin(dLon / 2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return R * c;
};

export default MapView;
