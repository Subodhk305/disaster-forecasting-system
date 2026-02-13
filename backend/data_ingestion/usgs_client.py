import aiohttp
import asyncio
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class USGSClient:
    def __init__(self):
        self.base_url = "https://earthquake.usgs.gov/fdsnws/event/1"
        
    async def fetch_recent_earthquakes(self, days=7, min_magnitude=2.5, max_results=1000):
        """Fetch recent earthquakes from USGS API"""
        try:
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(days=days)
            
            params = {
                'format': 'geojson',
                'starttime': start_time.strftime('%Y-%m-%dT%H:%M:%S'),
                'endtime': end_time.strftime('%Y-%m-%dT%H:%M:%S'),
                'minmagnitude': min_magnitude,
                'orderby': 'time',
                'limit': max_results
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.base_url}/query", params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        earthquakes = self._parse_earthquake_data(data)
                        logger.info(f"Successfully fetched {len(earthquakes)} earthquakes")
                        return earthquakes
                    else:
                        logger.error(f"USGS API error: {response.status}")
                        return []
                        
        except Exception as e:
            logger.error(f"Error fetching USGS data: {e}")
            return []
    
    def _parse_earthquake_data(self, geojson_data):
        """Parse GeoJSON earthquake data into structured format"""
        earthquakes = []
        
        if 'features' in geojson_data:
            for feature in geojson_data['features']:
                props = feature.get('properties', {})
                geometry = feature.get('geometry', {})
                coordinates = geometry.get('coordinates', [])
                
                earthquake = {
                    'id': feature.get('id'),
                    'time': props.get('time'),
                    'timestamp': props.get('time'),
                    'latitude': coordinates[1] if len(coordinates) > 1 else None,
                    'longitude': coordinates[0] if len(coordinates) > 0 else None,
                    'depth': coordinates[2] if len(coordinates) > 2 else None,
                    'magnitude': props.get('mag'),
                    'magnitude_type': props.get('magType'),
                    'place': props.get('place'),
                    'type': props.get('type'),
                    'status': props.get('status'),
                    'tsunami': props.get('tsunami', 0),
                    'significance': props.get('sig', 0),
                    'url': props.get('url'),
                    'gap': props.get('gap'),
                    'rms': props.get('rms'),
                    'nst': props.get('nst')
                }
                earthquakes.append(earthquake)
        
        return earthquakes
    
    async def fetch_historical_catalog(self, start_year=2000, end_year=2023):
        """Fetch historical earthquake catalog"""
        historical_data = []
        
        # USGS API has limits, so fetch year by year
        for year in range(start_year, end_year + 1):
            try:
                params = {
                    'format': 'geojson',
                    'starttime': f'{year}-01-01T00:00:00',
                    'endtime': f'{year}-12-31T23:59:59',
                    'minmagnitude': 4.0,
                    'orderby': 'time'
                }
                
                async with aiohttp.ClientSession() as session:
                    async with session.get(f"{self.base_url}/query", params=params) as response:
                        if response.status == 200:
                            data = await response.json()
                            earthquakes = self._parse_earthquake_data(data)
                            historical_data.extend(earthquakes)
                            logger.info(f"Fetched {len(earthquakes)} earthquakes for {year}")
                            
                # Rate limiting
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"Error fetching data for {year}: {e}")
                continue
        
        return historical_data