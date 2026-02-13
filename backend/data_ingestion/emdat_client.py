import aiohttp
import asyncio
import csv
import io
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class EMDATClient:
    def __init__(self):
        self.base_url = "https://public.emdat.be"
        # Note: EM-DAT requires authentication for full access
        # This is a simplified implementation
        
    async def fetch_disaster_records(self, years=10, disaster_types=None):
        """Fetch historical disaster records"""
        try:
            # In production, this would use EM-DAT API with proper credentials
            # For this example, we'll simulate with sample data
            
            sample_data = self._generate_sample_disasters(years)
            
            logger.info(f"Generated {len(sample_data)} sample disaster records")
            return sample_data
            
        except Exception as e:
            logger.error(f"Error fetching EM-DAT data: {e}")
            return []
    
    def _generate_sample_disasters(self, years):
        """Generate realistic sample disaster data for development"""
        import random
        from datetime import datetime, timedelta
        
        disaster_types = [
            'Earthquake', 'Flood', 'Storm', 'Wildfire', 
            'Tsunami', 'Landslide', 'Volcanic eruption'
        ]
        
        countries = ['USA', 'Japan', 'Indonesia', 'Philippines', 
                    'India', 'China', 'Italy', 'Turkey', 'Mexico']
        
        disasters = []
        
        # Generate data for each year
        current_year = datetime.now().year
        for year_offset in range(years):
            year = current_year - year_offset
            
            # Generate 5-15 disasters per year
            num_disasters = random.randint(5, 15)
            
            for _ in range(num_disasters):
                disaster_type = random.choice(disaster_types)
                country = random.choice(countries)
                
                # Generate realistic parameters based on disaster type
                if disaster_type == 'Earthquake':
                    magnitude = round(random.uniform(5.0, 9.0), 1)
                    deaths = int(random.uniform(0, 100000))
                    affected = int(random.uniform(1000, 1000000))
                    damage = random.uniform(1000000, 10000000000)
                elif disaster_type == 'Flood':
                    magnitude = None
                    deaths = int(random.uniform(0, 5000))
                    affected = int(random.uniform(10000, 5000000))
                    damage = random.uniform(500000, 5000000000)
                elif disaster_type == 'Storm':
                    magnitude = round(random.uniform(1, 5), 1)  # Category
                    deaths = int(random.uniform(0, 10000))
                    affected = int(random.uniform(5000, 2000000))
                    damage = random.uniform(1000000, 50000000000)
                else:
                    magnitude = None
                    deaths = int(random.uniform(0, 2000))
                    affected = int(random.uniform(1000, 1000000))
                    damage = random.uniform(100000, 1000000000)
                
                # Random date within the year
                start_date = datetime(year, random.randint(1, 12), random.randint(1, 28))
                duration_days = random.randint(1, 30)
                end_date = start_date + timedelta(days=duration_days)
                
                disaster = {
                    'disaster_id': f"EMDAT-{year}-{_+1:03d}",
                    'disaster_type': disaster_type,
                    'disaster_subtype': self._get_disaster_subtype(disaster_type),
                    'country': country,
                    'iso': self._get_country_iso(country),
                    'region': self._get_region(country),
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'total_deaths': deaths,
                    'total_affected': affected,
                    'total_damage_usd': damage,
                    'magnitude': magnitude,
                    'latitude': round(random.uniform(-90, 90), 4),
                    'longitude': round(random.uniform(-180, 180), 4),
                    'location': f"Near {random.choice(['City', 'Region'])}",
                    'data_source': 'EM-DAT',
                    'entry_date': datetime.now().isoformat(),
                    'notes': f"Sample {disaster_type} data for testing"
                }
                
                disasters.append(disaster)
        
        return disasters
    
    def _get_disaster_subtype(self, disaster_type):
        """Get disaster subtype based on type"""
        subtypes = {
            'Earthquake': ['Ground shaking', 'Tsunami', 'Liquefaction'],
            'Flood': ['River flood', 'Flash flood', 'Coastal flood'],
            'Storm': ['Tropical cyclone', 'Tornado', 'Blizzard'],
            'Wildfire': ['Forest fire', 'Brush fire', 'Urban fire'],
            'Tsunami': ['Seismic tsunami', 'Volcanic tsunami'],
            'Landslide': ['Mudslide', 'Rockslide', 'Debris flow'],
            'Volcanic eruption': ['Lava flow', 'Ashfall', 'Pyroclastic flow']
        }
        import random
        return random.choice(subtypes.get(disaster_type, ['General']))
    
    def _get_country_iso(self, country):
        """Get ISO country code"""
        iso_codes = {
            'USA': 'US', 'Japan': 'JP', 'Indonesia': 'ID',
            'Philippines': 'PH', 'India': 'IN', 'China': 'CN',
            'Italy': 'IT', 'Turkey': 'TR', 'Mexico': 'MX'
        }
        return iso_codes.get(country, 'XX')
    
    def _get_region(self, country):
        """Get region for country"""
        regions = {
            'USA': 'North America',
            'Japan': 'Asia',
            'Indonesia': 'Asia',
            'Philippines': 'Asia',
            'India': 'Asia',
            'China': 'Asia',
            'Italy': 'Europe',
            'Turkey': 'Europe/Asia',
            'Mexico': 'North America'
        }
        return regions.get(country, 'Unknown')
    
    async def fetch_disaster_statistics(self, country=None, year=None):
        """Fetch disaster statistics"""
        # This would use EM-DAT API for aggregated statistics
        return {
            'total_disasters': 12500,
            'total_affected': 4500000000,
            'total_deaths': 8500000,
            'total_damage_usd': 3500000000000,
            'period': '1900-2023'
        }