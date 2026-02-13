import asyncio
import schedule
import time
from datetime import datetime
import redis
import json
from usgs_client import USGSClient
from noaa_client import NOAAClient
from nasa_client import NASAClient
from emdat_client import EMDATClient
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataIngestionService:
    def __init__(self):
        self.redis_client = redis.Redis(host='redis', port=6379, decode_responses=True)
        self.usgs = USGSClient()
        self.noaa = NOAAClient()
        self.nasa = NASAClient()
        self.emdat = EMDATClient()
        
        # Define ingestion intervals
        self.intervals = {
            'usgs': 300,  # 5 minutes
            'noaa': 900,  # 15 minutes
            'nasa': 3600, # 1 hour
            'emdat': 86400  # Daily
        }
        
    async def fetch_usgs_data(self):
        """Fetch real-time earthquake data"""
        try:
            logger.info("Fetching USGS earthquake data...")
            earthquakes = await self.usgs.fetch_recent_earthquakes(days=7, min_magnitude=2.5)
            
            # Store in Redis for real-time access
            self.redis_client.set('usgs:latest', json.dumps(earthquakes))
            
            # Queue for preprocessing
            self.redis_client.lpush('queue:preprocess', json.dumps({
                'source': 'usgs',
                'data': earthquakes,
                'timestamp': datetime.utcnow().isoformat()
            }))
            
            logger.info(f"Fetched {len(earthquakes)} earthquake records")
            return earthquakes
        except Exception as e:
            logger.error(f"Error fetching USGS data: {e}")
            return []
    
    async def fetch_noaa_data(self):
        """Fetch meteorological data"""
        try:
            logger.info("Fetching NOAA meteorological data...")
            weather_data = await self.noaa.fetch_global_weather()
            
            self.redis_client.set('noaa:latest', json.dumps(weather_data))
            self.redis_client.lpush('queue:preprocess', json.dumps({
                'source': 'noaa',
                'data': weather_data,
                'timestamp': datetime.utcnow().isoformat()
            }))
            
            logger.info(f"Fetched {len(weather_data)} weather records")
            return weather_data
        except Exception as e:
            logger.error(f"Error fetching NOAA data: {e}")
            return []
    
    async def fetch_nasa_data(self):
        """Fetch satellite imagery"""
        try:
            logger.info("Fetching NASA satellite data...")
            satellite_data = await self.nasa.fetch_modis_data(region='global')
            
            # Store metadata in Redis, actual images in filesystem
            self.redis_client.set('nasa:latest_metadata', json.dumps(satellite_data['metadata']))
            
            # Queue for preprocessing
            self.redis_client.lpush('queue:preprocess', json.dumps({
                'source': 'nasa',
                'metadata': satellite_data['metadata'],
                'timestamp': datetime.utcnow().isoformat()
            }))
            
            logger.info(f"Fetched {len(satellite_data['metadata'])} satellite images")
            return satellite_data
        except Exception as e:
            logger.error(f"Error fetching NASA data: {e}")
            return []
    
    async def fetch_emdat_data(self):
        """Fetch historical disaster records"""
        try:
            logger.info("Fetching EM-DAT historical data...")
            historical_data = await self.emdat.fetch_disaster_records(years=10)
            
            self.redis_client.set('emdat:historical', json.dumps(historical_data))
            
            logger.info(f"Fetched {len(historical_data)} historical disaster records")
            return historical_data
        except Exception as e:
            logger.error(f"Error fetching EM-DAT data: {e}")
            return []
    
    def schedule_ingestion(self):
        """Schedule periodic data ingestion"""
        schedule.every(5).minutes.do(lambda: asyncio.run(self.fetch_usgs_data()))
        schedule.every(15).minutes.do(lambda: asyncio.run(self.fetch_noaa_data()))
        schedule.every(1).hours.do(lambda: asyncio.run(self.fetch_nasa_data()))
        schedule.every(1).days.do(lambda: asyncio.run(self.fetch_emdat_data()))
        
        logger.info("Data ingestion scheduled")
    
    async def run(self):
        """Main ingestion loop"""
        logger.info("Starting Data Ingestion Service...")
        
        # Initial data fetch
        await asyncio.gather(
            self.fetch_usgs_data(),
            self.fetch_noaa_data(),
            self.fetch_nasa_data(),
            self.fetch_emdat_data()
        )
        
        # Start scheduled ingestion
        self.schedule_ingestion()
        
        # Keep service running
        while True:
            schedule.run_pending()
            await asyncio.sleep(60)

if __name__ == "__main__":
    service = DataIngestionService()
    asyncio.run(service.run())