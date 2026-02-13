import asyncio
import json
import redis
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Any
import logging
from backend.data_preprocessing.smote_handler import SMOTEHandler
from .geo_align import GeoAligner

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataPreprocessor:
    def __init__(self):
        self.redis_client = redis.Redis(host='redis', port=6379, decode_responses=True)
        self.smote_handler = SMOTEHandler()
        self.geo_aligner = GeoAligner()
        
        # Data schema definitions
        self.data_schemas = {
            'usgs': ['magnitude', 'depth', 'latitude', 'longitude', 'timestamp'],
            'noaa': ['precipitation', 'max_temp', 'min_temp', 'avg_wind', 'date'],
            'nasa': ['product', 'time_start', 'bbox', 'size_mb'],
            'emdat': ['disaster_type', 'total_deaths', 'total_affected', 'latitude', 'longitude']
        }
        
    async def process_data_stream(self):
        """Continuously process incoming data from Redis queue"""
        logger.info("Starting Data Preprocessing Service...")
        
        while True:
            try:
                # Get data from queue (blocking)
                raw_data = self.redis_client.brpop('queue:preprocess', timeout=30)
                
                if raw_data:
                    _, data_str = raw_data
                    data_package = json.loads(data_str)
                    
                    source = data_package.get('source')
                    data = data_package.get('data')
                    timestamp = data_package.get('timestamp')
                    
                    logger.info(f"Processing {source} data from {timestamp}")
                    
                    # Process based on source
                    if source == 'usgs':
                        processed = await self.process_usgs_data(data)
                    elif source == 'noaa':
                        processed = await self.process_noaa_data(data)
                    elif source == 'nasa':
                        processed = await self.process_nasa_data(data)
                    elif source == 'emdat':
                        processed = await self.process_emdat_data(data)
                    else:
                        logger.warning(f"Unknown data source: {source}")
                        continue
                    
                    # Apply SMOTE for class imbalance (for training data)
                    if source in ['usgs', 'emdat']:
                        processed = self.smote_handler.apply_smote_if_needed(processed, source)
                    
                    # Geospatial alignment
                    processed = await self.geo_aligner.align_geospatial(processed, source)
                    
                    # Store processed data
                    self.store_processed_data(source, processed)
                    
                    # Queue for model training/inference
                    self.queue_for_model(processed, source)
                    
            except Exception as e:
                logger.error(f"Error processing data: {e}")
                await asyncio.sleep(5)
    
    async def process_usgs_data(self, earthquakes: List[Dict]) -> List[Dict]:
        """Process USGS earthquake data"""
        processed = []
        
        for quake in earthquakes:
            try:
                processed_quake = {
                    'source': 'usgs',
                    'event_id': quake.get('id', f"usgs-{datetime.utcnow().timestamp()}"),
                    'event_type': 'earthquake',
                    'timestamp': quake.get('timestamp') or quake.get('time'),
                    'latitude': float(quake.get('latitude', 0)),
                    'longitude': float(quake.get('longitude', 0)),
                    'depth_km': float(quake.get('depth', 0)),
                    'magnitude': float(quake.get('magnitude', 0)),
                    'magnitude_type': quake.get('magnitude_type', 'ml'),
                    'place': quake.get('place', 'Unknown'),
                    'tsunami_risk': bool(quake.get('tsunami', 0)),
                    'significance': int(quake.get('significance', 0)),
                    
                    # Derived features
                    'magnitude_category': self._categorize_magnitude(float(quake.get('magnitude', 0))),
                    'depth_category': self._categorize_depth(float(quake.get('depth', 0))),
                    'region': self._get_region(float(quake.get('latitude', 0)), float(quake.get('longitude', 0))),
                    'seismic_energy': self._calculate_seismic_energy(float(quake.get('magnitude', 0))),
                    
                    # Quality flags
                    'has_depth': quake.get('depth') is not None,
                    'has_location': all([quake.get('latitude'), quake.get('longitude')]),
                    'quality_score': self._calculate_quality_score(quake)
                }
                
                # Add temporal features
                if processed_quake['timestamp']:
                    dt = datetime.fromtimestamp(processed_quake['timestamp'] / 1000)
                    processed_quake['hour_of_day'] = dt.hour
                    processed_quake['day_of_week'] = dt.weekday()
                    processed_quake['month'] = dt.month
                    processed_quake['season'] = self._get_season(dt.month)
                
                processed.append(processed_quake)
                
            except Exception as e:
                logger.warning(f"Error processing earthquake {quake.get('id')}: {e}")
                continue
        
        logger.info(f"Processed {len(processed)} earthquakes")
        return processed
    
    async def process_noaa_data(self, weather_data: List[Dict]) -> List[Dict]:
        """Process NOAA weather data"""
        processed = []
        
        for record in weather_data:
            try:
                processed_record = {
                    'source': 'noaa',
                    'station_id': record.get('station_id'),
                    'date': record.get('date'),
                    'latitude': self._get_station_coords(record.get('station_id'))[0],
                    'longitude': self._get_station_coords(record.get('station_id'))[1],
                    
                    # Weather metrics
                    'precipitation_mm': float(record.get('precipitation', 0)),
                    'snow_depth_cm': float(record.get('snow_depth', 0)) * 10,  # Convert to cm
                    'snowfall_cm': float(record.get('snowfall', 0)) * 10,
                    'max_temp_c': float(record.get('max_temp', 0)),
                    'min_temp_c': float(record.get('min_temp', 0)),
                    'avg_temp_c': (float(record.get('max_temp', 0)) + float(record.get('min_temp', 0))) / 2,
                    'temp_range_c': abs(float(record.get('max_temp', 0)) - float(record.get('min_temp', 0))),
                    'avg_wind_ms': float(record.get('avg_wind', 0)),
                    
                    # Derived features
                    'precipitation_category': self._categorize_precipitation(float(record.get('precipitation', 0))),
                    'temperature_category': self._categorize_temperature(float(record.get('max_temp', 0))),
                    'is_extreme_temp': abs(float(record.get('max_temp', 0))) > 35 or abs(float(record.get('min_temp', 0))) < -20,
                    'is_heavy_precip': float(record.get('precipitation', 0)) > 50,
                    'wind_category': self._categorize_wind(float(record.get('avg_wind', 0))),
                    
                    # Risk indicators
                    'flood_risk_score': self._calculate_flood_risk(
                        float(record.get('precipitation', 0)),
                        float(record.get('snow_depth', 0))
                    ),
                    'storm_risk_score': self._calculate_storm_risk(
                        float(record.get('avg_wind', 0)),
                        float(record.get('precipitation', 0))
                    ),
                    
                    'data_quality': record.get('data_quality', 'Unknown')
                }
                
                # Add temporal features
                if processed_record['date']:
                    try:
                        dt = datetime.strptime(processed_record['date'], '%Y-%m-%d')
                        processed_record['day_of_year'] = dt.timetuple().tm_yday
                        processed_record['month'] = dt.month
                        processed_record['season'] = self._get_season(dt.month)
                    except:
                        pass
                
                processed.append(processed_record)
                
            except Exception as e:
                logger.warning(f"Error processing weather record: {e}")
                continue
        
        logger.info(f"Processed {len(processed)} weather records")
        return processed
    
    async def process_nasa_data(self, nasa_data: Dict) -> List[Dict]:
        """Process NASA satellite data"""
        processed = []
        
        # Process metadata
        for metadata in nasa_data.get('metadata', []):
            try:
                processed_metadata = {
                    'source': 'nasa',
                    'product': metadata.get('product'),
                    'granule_id': metadata.get('granule_id'),
                    'time_start': metadata.get('time_start'),
                    'time_end': metadata.get('time_end'),
                    'latitude_center': 0,  # Would extract from bbox
                    'longitude_center': 0,  # Would extract from bbox
                    'bbox': metadata.get('bbox'),
                    'size_mb': metadata.get('size_mb'),
                    'format': metadata.get('format'),
                    
                    # Derived features based on product type
                    'is_thermal': 'MOD11' in metadata.get('product', ''),
                    'is_vegetation': 'MOD13' in metadata.get('product', ''),
                    'is_fire': 'MOD14' in metadata.get('product', ''),
                    'is_reflectance': 'MOD09' in metadata.get('product', ''),
                    'is_water': 'MOD44' in metadata.get('product', ''),
                    
                    # Risk indicators
                    'fire_risk_score': 0.0,
                    'drought_risk_score': 0.0,
                    'flood_risk_score': 0.0,
                    
                    'processing_level': 'L3'  # MODIS processing level
                }
                
                # Parse bounding box for coordinates
                if metadata.get('bbox'):
                    bbox = metadata['bbox'].split()
                    if len(bbox) >= 4:
                        try:
                            processed_metadata['min_lon'] = float(bbox[0])
                            processed_metadata['min_lat'] = float(bbox[1])
                            processed_metadata['max_lon'] = float(bbox[2])
                            processed_metadata['max_lat'] = float(bbox[3])
                            processed_metadata['latitude_center'] = (float(bbox[1]) + float(bbox[3])) / 2
                            processed_metadata['longitude_center'] = (float(bbox[0]) + float(bbox[2])) / 2
                        except:
                            pass
                
                processed.append(processed_metadata)
                
            except Exception as e:
                logger.warning(f"Error processing NASA metadata: {e}")
                continue
        
        logger.info(f"Processed {len(processed)} NASA records")
        return processed
    
    async def process_emdat_data(self, disasters: List[Dict]) -> List[Dict]:
        """Process EM-DAT historical disaster data"""
        processed = []
        
        for disaster in disasters:
            try:
                processed_disaster = {
                    'source': 'emdat',
                    'disaster_id': disaster.get('disaster_id'),
                    'disaster_type': disaster.get('disaster_type'),
                    'disaster_subtype': disaster.get('disaster_subtype'),
                    'country': disaster.get('country'),
                    'iso': disaster.get('iso'),
                    'region': disaster.get('region'),
                    'start_date': disaster.get('start_date'),
                    'end_date': disaster.get('end_date'),
                    'duration_days': self._calculate_duration(
                        disaster.get('start_date'), 
                        disaster.get('end_date')
                    ),
                    'latitude': float(disaster.get('latitude', 0)),
                    'longitude': float(disaster.get('longitude', 0)),
                    
                    # Impact metrics
                    'total_deaths': int(disaster.get('total_deaths', 0)),
                    'total_affected': int(disaster.get('total_affected', 0)),
                    'total_damage_usd': float(disaster.get('total_damage_usd', 0)),
                    'magnitude': float(disaster.get('magnitude', 0)) if disaster.get('magnitude') else None,
                    
                    # Derived impact scores
                    'severity_score': self._calculate_severity_score(
                        int(disaster.get('total_deaths', 0)),
                        int(disaster.get('total_affected', 0)),
                        float(disaster.get('total_damage_usd', 0))
                    ),
                    'economic_impact_score': self._calculate_economic_impact(
                        float(disaster.get('total_damage_usd', 0))
                    ),
                    'human_impact_score': self._calculate_human_impact(
                        int(disaster.get('total_deaths', 0)),
                        int(disaster.get('total_affected', 0))
                    ),
                    
                    # Categorical features
                    'disaster_category': self._categorize_disaster(disaster.get('disaster_type')),
                    'impact_level': self._categorize_impact_level(
                        int(disaster.get('total_deaths', 0)),
                        int(disaster.get('total_affected', 0))
                    ),
                    
                    'data_source': disaster.get('data_source', 'EM-DAT'),
                    'notes': disaster.get('notes', '')
                }
                
                # Add temporal features
                if processed_disaster['start_date']:
                    try:
                        dt = datetime.fromisoformat(processed_disaster['start_date'].replace('Z', '+00:00'))
                        processed_disaster['year'] = dt.year
                        processed_disaster['month'] = dt.month
                        processed_disaster['season'] = self._get_season(dt.month)
                        processed_disaster['day_of_year'] = dt.timetuple().tm_yday
                    except:
                        pass
                
                processed.append(processed_disaster)
                
            except Exception as e:
                logger.warning(f"Error processing disaster {disaster.get('disaster_id')}: {e}")
                continue
        
        logger.info(f"Processed {len(processed)} historical disasters")
        return processed
    
    # Helper methods for feature engineering
    def _categorize_magnitude(self, magnitude: float) -> str:
        if magnitude < 4.0:
            return 'Minor'
        elif magnitude < 6.0:
            return 'Light'
        elif magnitude < 7.0:
            return 'Moderate'
        elif magnitude < 8.0:
            return 'Strong'
        else:
            return 'Great'
    
    def _categorize_depth(self, depth: float) -> str:
        if depth < 70:
            return 'Shallow'
        elif depth < 300:
            return 'Intermediate'
        else:
            return 'Deep'
    
    def _get_region(self, lat: float, lon: float) -> str:
        if -180 <= lon < -30:
            if 0 <= lat < 90:
                return 'North America'
            else:
                return 'South America'
        elif -30 <= lon < 60:
            if 0 <= lat < 90:
                return 'Europe/Africa'
            else:
                return 'Africa'
        elif 60 <= lon < 150:
            return 'Asia'
        else:
            return 'Pacific'
    
    def _calculate_seismic_energy(self, magnitude: float) -> float:
        """Calculate seismic energy in joules (log scale)"""
        return 10 ** (1.5 * magnitude + 4.8)
    
    def _calculate_quality_score(self, quake: Dict) -> float:
        """Calculate data quality score (0-1)"""
        score = 0.0
        if quake.get('magnitude'): score += 0.3
        if quake.get('depth'): score += 0.2
        if quake.get('latitude') and quake.get('longitude'): score += 0.3
        if quake.get('nst', 0) > 10: score += 0.1
        if quake.get('gap', 180) < 90: score += 0.1
        return min(score, 1.0)
    
    def _get_season(self, month: int) -> str:
        if month in [12, 1, 2]:
            return 'Winter'
        elif month in [3, 4, 5]:
            return 'Spring'
        elif month in [6, 7, 8]:
            return 'Summer'
        else:
            return 'Fall'
    
    def _get_station_coords(self, station_id: str) -> tuple:
        """Get station coordinates (simplified - would use database in production)"""
        # Mock coordinates for example
        import random
        return (random.uniform(-90, 90), random.uniform(-180, 180))
    
    def _categorize_precipitation(self, precip: float) -> str:
        if precip < 0.1:
            return 'None'
        elif precip < 2.5:
            return 'Light'
        elif precip < 7.6:
            return 'Moderate'
        elif precip < 50:
            return 'Heavy'
        else:
            return 'Extreme'
    
    def _categorize_temperature(self, temp: float) -> str:
        if temp < -10:
            return 'Extreme Cold'
        elif temp < 0:
            return 'Cold'
        elif temp < 15:
            return 'Cool'
        elif temp < 25:
            return 'Mild'
        elif temp < 35:
            return 'Warm'
        else:
            return 'Hot'
    
    def _categorize_wind(self, wind: float) -> str:
        if wind < 0.5:
            return 'Calm'
        elif wind < 3.5:
            return 'Light'
        elif wind < 8.0:
            return 'Moderate'
        elif wind < 13.9:
            return 'Strong'
        else:
            return 'Gale'
    
    def _calculate_flood_risk(self, precip: float, snow_depth: float) -> float:
        """Calculate flood risk score (0-1)"""
        risk = 0.0
        if precip > 50:
            risk += 0.7
        elif precip > 20:
            risk += 0.4
        elif precip > 10:
            risk += 0.2
        
        if snow_depth > 100:  # mm of snow water equivalent
            risk += 0.3
        elif snow_depth > 50:
            risk += 0.1
        
        return min(risk, 1.0)
    
    def _calculate_storm_risk(self, wind: float, precip: float) -> float:
        """Calculate storm risk score (0-1)"""
        risk = 0.0
        if wind > 13.9:
            risk += 0.6
        elif wind > 8.0:
            risk += 0.3
        elif wind > 3.5:
            risk += 0.1
        
        if precip > 20:
            risk += 0.3
        elif precip > 10:
            risk += 0.1
        
        return min(risk, 1.0)
    
    def _calculate_duration(self, start_date: str, end_date: str) -> int:
        """Calculate disaster duration in days"""
        try:
            start = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            end = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            return (end - start).days
        except:
            return 1
    
    def _calculate_severity_score(self, deaths: int, affected: int, damage: float) -> float:
        """Calculate normalized severity score (0-1)"""
        # Normalize each component
        death_score = min(deaths / 10000, 1.0)  # Cap at 10,000 deaths
        affected_score = min(affected / 1000000, 1.0)  # Cap at 1 million affected
        damage_score = min(damage / 1000000000, 1.0)  # Cap at $1 billion
        
        # Weighted combination
        return 0.4 * death_score + 0.3 * affected_score + 0.3 * damage_score
    
    def _calculate_economic_impact(self, damage: float) -> float:
        """Calculate normalized economic impact score (0-1)"""
        return min(damage / 10000000000, 1.0)  # Cap at $10 billion
    
    def _calculate_human_impact(self, deaths: int, affected: int) -> float:
        """Calculate normalized human impact score (0-1)"""
        death_score = min(deaths / 5000, 1.0)
        affected_score = min(affected / 500000, 1.0)
        return 0.6 * death_score + 0.4 * affected_score
    
    def _categorize_disaster(self, disaster_type: str) -> str:
        """Categorize disaster into broader categories"""
        geophysical = ['Earthquake', 'Tsunami', 'Volcanic eruption']
        meteorological = ['Storm', 'Extreme temperature']
        hydrological = ['Flood', 'Landslide', 'Wave action']
        climatological = ['Wildfire', 'Drought']
        
        if disaster_type in geophysical:
            return 'Geophysical'
        elif disaster_type in meteorological:
            return 'Meteorological'
        elif disaster_type in hydrological:
            return 'Hydrological'
        elif disaster_type in climatological:
            return 'Climatological'
        else:
            return 'Other'
    
    def _categorize_impact_level(self, deaths: int, affected: int) -> str:
        """Categorize impact level"""
        if deaths > 1000 or affected > 100000:
            return 'Catastrophic'
        elif deaths > 100 or affected > 10000:
            return 'Major'
        elif deaths > 10 or affected > 1000:
            return 'Moderate'
        else:
            return 'Minor'
    
    def store_processed_data(self, source: str, data: List[Dict]):
        """Store processed data in Redis"""
        try:
            key = f"processed:{source}:{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
            self.redis_client.set(key, json.dumps(data))
            self.redis_client.expire(key, 86400)  # Keep for 24 hours
            
            # Also store latest
            self.redis_client.set(f"processed:{source}:latest", json.dumps(data))
            
            logger.info(f"Stored {len(data)} processed records for {source}")
        except Exception as e:
            logger.error(f"Error storing processed data: {e}")
    
    def queue_for_model(self, data: List[Dict], source: str):
        """Queue data for model training/inference"""
        try:
            queue_data = {
                'source': source,
                'data': data,
                'timestamp': datetime.utcnow().isoformat(),
                'record_count': len(data)
            }
            
            self.redis_client.lpush('queue:model_input', json.dumps(queue_data))
            logger.info(f"Queued {len(data)} records for model processing")
        except Exception as e:
            logger.error(f"Error queuing for model: {e}")

async def main():
    """Main preprocessing service loop"""
    preprocessor = DataPreprocessor()
    await preprocessor.process_data_stream()

if __name__ == "__main__":
    asyncio.run(main())