import numpy as np
import pandas as pd
from typing import List, Dict, Any, Tuple
import logging
from shapely.geometry import Point, shape
import pyproj
from functools import lru_cache
import json

logger = logging.getLogger(__name__)

class GeoAligner:
    def __init__(self):
        # Coordinate reference systems
        self.wgs84 = pyproj.CRS('EPSG:4326')  # WGS84 - lat/lon
        self.web_mercator = pyproj.CRS('EPSG:3857')  # Web Mercator
        self.utm_zones = {}  # Cache for UTM zones
        
        # Transformer cache
        self._transformers = {}
        
        # Grid definitions
        self.grid_resolution = 0.1  # 0.1 degree grid (~11km at equator)
        
        # Regional boundaries (simplified)
        self.regions = self._load_regions()
        
    def _load_regions(self) -> Dict:
        """Load regional boundaries"""
        return {
            'global': {'min_lon': -180, 'max_lon': 180, 'min_lat': -90, 'max_lat': 90},
            'north_america': {'min_lon': -168, 'max_lon': -52, 'min_lat': 24, 'max_lat': 72},
            'europe': {'min_lon': -25, 'max_lon': 40, 'min_lat': 34, 'max_lat': 72},
            'asia': {'min_lon': 60, 'max_lon': 150, 'min_lat': 5, 'max_lat': 55},
            'africa': {'min_lon': -20, 'max_lon': 55, 'min_lat': -35, 'max_lat': 40},
            'south_america': {'min_lon': -85, 'max_lon': -30, 'min_lat': -55, 'max_lat': 15},
            'australia': {'min_lon': 110, 'max_lon': 155, 'min_lat': -45, 'max_lat': -10}
        }
    
    async def align_geospatial(self, data: List[Dict], source: str) -> List[Dict]:
        """
        Align geospatial data to common grid and coordinate system
        """
        if not data:
            return data
        
        try:
            aligned_data = []
            
            for record in data:
                aligned_record = record.copy()
                
                # Add grid cell ID
                if 'latitude' in record and 'longitude' in record:
                    lat = float(record.get('latitude', 0))
                    lon = float(record.get('longitude', 0))
                    
                    # Validate coordinates
                    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
                        logger.warning(f"Invalid coordinates: lat={lat}, lon={lon}")
                        # Try to fix or use default
                        lat = max(min(lat, 90), -90)
                        lon = ((lon + 180) % 360) - 180
                    
                    # Add grid information
                    grid_info = self._get_grid_cell(lat, lon)
                    aligned_record.update(grid_info)
                    
                    # Add region information
                    region_info = self._get_region(lat, lon)
                    aligned_record.update(region_info)
                    
                    # Convert to Web Mercator for distance calculations
                    mercator_coords = self._to_web_mercator(lat, lon)
                    aligned_record['x_mercator'] = mercator_coords[0]
                    aligned_record['y_mercator'] = mercator_coords[1]
                    
                    # Add UTM zone for local projections
                    utm_info = self._get_utm_zone(lat, lon)
                    aligned_record.update(utm_info)
                    
                    # Add spatial hash for fast lookups
                    aligned_record['geohash'] = self._compute_geohash(lat, lon, precision=6)
                    
                    # Add elevation zone (simplified)
                    if 'depth_km' in record:
                        aligned_record['elevation_zone'] = self._get_elevation_zone(
                            float(record.get('depth_km', 0))
                        )
                    
                    # Add proximity to tectonic plates (simplified)
                    aligned_record['plate_boundary_distance'] = self._estimate_plate_boundary_distance(lat, lon)
                    
                aligned_data.append(aligned_record)
            
            logger.info(f"Geospatially aligned {len(aligned_data)} records from {source}")
            return aligned_data
            
        except Exception as e:
            logger.error(f"Error in geospatial alignment: {e}")
            return data
    
    def _get_grid_cell(self, lat: float, lon: float) -> Dict:
        """Assign record to grid cell"""
        grid_lat = round(lat / self.grid_resolution) * self.grid_resolution
        grid_lon = round(lon / self.grid_resolution) * self.grid_resolution
        
        cell_id = f"cell_{grid_lat:.1f}_{grid_lon:.1f}"
        
        return {
            'grid_cell_id': cell_id,
            'grid_latitude': float(grid_lat),
            'grid_longitude': float(grid_lon),
            'grid_resolution': self.grid_resolution,
            'cell_center_lat': float(grid_lat + self.grid_resolution/2),
            'cell_center_lon': float(grid_lon + self.grid_resolution/2)
        }
    
    def _get_region(self, lat: float, lon: float) -> Dict:
        """Determine region based on coordinates"""
        for region_name, bounds in self.regions.items():
            if (bounds['min_lon'] <= lon <= bounds['max_lon'] and 
                bounds['min_lat'] <= lat <= bounds['max_lat']):
                return {
                    'region': region_name,
                    'region_bounds': bounds
                }
        
        # Default to global
        return {
            'region': 'global',
            'region_bounds': self.regions['global']
        }
    
    @lru_cache(maxsize=128)
    def _to_web_mercator(self, lat: float, lon: float) -> Tuple[float, float]:
        """Convert WGS84 to Web Mercator"""
        # Earth radius in meters
        R = 6378137.0
        
        x = R * np.radians(lon)
        y = R * np.log(np.tan(np.pi/4 + np.radians(lat)/2))
        
        return (float(x), float(y))
    
    def _get_utm_zone(self, lat: float, lon: float) -> Dict:
        """Determine UTM zone for coordinates"""
        # UTM zone calculation
        zone_number = int((lon + 180) / 6) + 1
        
        # Handle special cases
        if lat >= 56.0 and lat < 64.0 and lon >= 3.0 and lon < 12.0:
            zone_number = 32
        elif lat >= 72.0 and lat < 84.0:
            if lon >= 0.0 and lon < 9.0:
                zone_number = 31
            elif lon >= 9.0 and lon < 21.0:
                zone_number = 33
            elif lon >= 21.0 and lon < 33.0:
                zone_number = 35
            elif lon >= 33.0 and lon < 42.0:
                zone_number = 37
        
        zone_letter = 'N' if lat >= 0 else 'S'
        
        return {
            'utm_zone': f"{zone_number}{zone_letter}",
            'utm_zone_number': zone_number,
            'utm_zone_letter': zone_letter
        }
    
    def _compute_geohash(self, lat: float, lon: float, precision: int = 6) -> str:
        """Compute geohash for spatial indexing"""
        # Simplified geohash implementation
        # In production, use proper geohash library
        import hashlib
        
        coord_str = f"{lat:.6f},{lon:.6f}"
        hash_obj = hashlib.md5(coord_str.encode())
        return hash_obj.hexdigest()[:precision]
    
    def _get_elevation_zone(self, depth_km: float) -> str:
        """Categorize elevation/depth zone"""
        if depth_km < 0:  # Above sea level
            if depth_km > -0.1:
                return 'Coastal'
            elif depth_km > -1.0:
                return 'Lowland'
            elif depth_km > -2.0:
                return 'Highland'
            else:
                return 'Mountain'
        else:  # Below sea level (for earthquakes)
            if depth_km < 70:
                return 'Shallow'
            elif depth_km < 300:
                return 'Intermediate'
            else:
                return 'Deep'
    
    def _estimate_plate_boundary_distance(self, lat: float, lon: float) -> float:
        """Estimate distance to nearest tectonic plate boundary (simplified)"""
        # Simplified calculation - in production, use actual plate boundary data
        # This returns a normalized distance (0-1)
        
        # Known plate boundary hotspots (simplified)
        plate_boundaries = [
            (40.0, -125.0),  # San Andreas
            (36.0, 138.0),   # Japan Trench
            (-6.0, 105.0),   # Sunda Trench
            (61.0, -150.0),  # Alaska-Aleutian
            (-30.0, -70.0),  # Chile Trench
            (45.0, 10.0),    # Alps
            (40.0, 45.0)     # Caucasus
        ]
        
        if not plate_boundaries:
            return 0.5
        
        # Calculate minimum distance
        min_distance = float('inf')
        for boundary_lat, boundary_lon in plate_boundaries:
            distance = self._haversine_distance(lat, lon, boundary_lat, boundary_lon)
            min_distance = min(min_distance, distance)
        
        # Normalize: 0 = at boundary, 1 = far away (> 1000km)
        normalized = min(min_distance / 1000.0, 1.0)
        return float(normalized)
    
    def _haversine_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate haversine distance between two points in km"""
        R = 6371.0  # Earth radius in km
        
        lat1_rad = np.radians(lat1)
        lon1_rad = np.radians(lon1)
        lat2_rad = np.radians(lat2)
        lon2_rad = np.radians(lon2)
        
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        a = np.sin(dlat/2)**2 + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(dlon/2)**2
        c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1-a))
        
        return R * c
    
    def align_multiple_sources(self, datasets: Dict[str, List[Dict]]) -> List[Dict]:
        """Align multiple data sources to common grid"""
        all_aligned = []
        
        for source, data in datasets.items():
            aligned = self.align_geospatial(data, source)
            
            # Add source identifier
            for record in aligned:
                record['data_source'] = source
            
            all_aligned.extend(aligned)
        
        # Sort by location and time
        all_aligned.sort(key=lambda x: (
            x.get('grid_latitude', 0),
            x.get('grid_longitude', 0),
            x.get('timestamp', '')
        ))
        
        return all_aligned
    
    def create_spatial_index(self, data: List[Dict]) -> Dict:
        """Create spatial index for fast lookups"""
        spatial_index = {}
        
        for record in data:
            if 'grid_cell_id' in record:
                cell_id = record['grid_cell_id']
                
                if cell_id not in spatial_index:
                    spatial_index[cell_id] = {
                        'records': [],
                        'bounds': {
                            'min_lat': record.get('grid_latitude', 0),
                            'max_lat': record.get('grid_latitude', 0) + self.grid_resolution,
                            'min_lon': record.get('grid_longitude', 0),
                            'max_lon': record.get('grid_longitude', 0) + self.grid_resolution
                        },
                        'center': {
                            'lat': record.get('cell_center_lat', 0),
                            'lon': record.get('cell_center_lon', 0)
                        }
                    }
                
                spatial_index[cell_id]['records'].append(record)
        
        return spatial_index
    
    def find_nearby_records(self, data: List[Dict], center_lat: float, center_lon: float, 
                           radius_km: float = 100.0) -> List[Dict]:
        """Find records within radius of a point"""
        nearby = []
        
        for record in data:
            if 'latitude' in record and 'longitude' in record:
                lat = record['latitude']
                lon = record['longitude']
                
                distance = self._haversine_distance(center_lat, center_lon, lat, lon)
                if distance <= radius_km:
                    record_with_distance = record.copy()
                    record_with_distance['distance_km'] = distance
                    nearby.append(record_with_distance)
        
        # Sort by distance
        nearby.sort(key=lambda x: x.get('distance_km', float('inf')))
        
        return nearby
    
    def calculate_spatial_density(self, data: List[Dict], grid_size: float = None) -> Dict:
        """Calculate spatial density of events"""
        if grid_size is None:
            grid_size = self.grid_resolution
        
        # Create density grid
        density_grid = {}
        
        for record in data:
            if 'latitude' in record and 'longitude' in record:
                lat = float(record['latitude'])
                lon = float(record['longitude'])
                
                # Snap to grid
                grid_lat = round(lat / grid_size) * grid_size
                grid_lon = round(lon / grid_size) * grid_size
                
                cell_key = f"{grid_lat:.2f},{grid_lon:.2f}"
                
                if cell_key not in density_grid:
                    density_grid[cell_key] = {
                        'latitude': grid_lat,
                        'longitude': grid_lon,
                        'count': 0,
                        'records': []
                    }
                
                density_grid[cell_key]['count'] += 1
                density_grid[cell_key]['records'].append(record)
        
        # Convert to list
        density_list = []
        for cell_key, cell_data in density_grid.items():
            density_list.append({
                'cell_key': cell_key,
                'latitude': cell_data['latitude'],
                'longitude': cell_data['longitude'],
                'event_count': cell_data['count'],
                'density': cell_data['count'] / (grid_size ** 2),  # Events per square degree
                'sample_records': cell_data['records'][:5]  # Sample records
            })
        
        return {
            'grid_size': grid_size,
            'total_cells': len(density_list),
            'total_events': len(data),
            'density_grid': density_list
        }