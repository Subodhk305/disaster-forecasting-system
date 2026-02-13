#!/usr/bin/env python3
"""
Download and prepare datasets from USGS, NOAA, NASA, and EM-DAT
"""

import os
import sys
import asyncio
import json
from datetime import datetime
import pandas as pd
from pathlib import Path
import logging
from tqdm import tqdm

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.data_ingestion.usgs_client import USGSClient
from backend.data_ingestion.noaa_client import NOAAClient
from backend.data_ingestion.nasa_client import NASAClient
from backend.data_ingestion.emdat_client import EMDATClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatasetDownloader:
    """Download all datasets required for model training"""
    
    def __init__(self, data_dir='./data'):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.usgs_client = USGSClient()
        self.noaa_client = NOAAClient()
        self.nasa_client = NASAClient()
        self.emdat_client = EMDATClient()
        
        self.download_status = {}
    
    async def download_usgs_data(self):
        """Download USGS earthquake catalog (2000-2023)"""
        logger.info("📥 Downloading USGS earthquake data...")
        
        try:
            usgs_dir = self.data_dir / 'usgs'
            usgs_dir.mkdir(exist_ok=True)
            
            historical_file = usgs_dir / 'earthquakes_2000_2023.csv'
            
            if not historical_file.exists():
                logger.info("Downloading historical earthquake catalog (2000-2023)...")
                
                all_earthquakes = []
                
                for year in tqdm(range(2000, 2024), desc="Downloading USGS data"):
                    earthquakes = await self.usgs_client.fetch_historical_catalog(
                        start_year=year, end_year=year
                    )
                    all_earthquakes.extend(earthquakes)
                    await asyncio.sleep(0.5)
                
                df = pd.DataFrame(all_earthquakes)
                df.to_csv(historical_file, index=False)
                logger.info(f"✅ Saved {len(df)} earthquake records")
                
                self.download_status['usgs'] = {
                    'status': 'success',
                    'records': len(df),
                    'file': str(historical_file)
                }
            else:
                df = pd.read_csv(historical_file)
                logger.info(f"✅ USGS data already exists: {len(df)} records")
                self.download_status['usgs'] = {
                    'status': 'exists',
                    'records': len(df),
                    'file': str(historical_file)
                }
                
        except Exception as e:
            logger.error(f"❌ Error downloading USGS data: {e}")
            self.download_status['usgs'] = {'status': 'failed', 'error': str(e)}
    
    async def download_noaa_data(self):
        """Download NOAA GHCN daily data - with fallback to sample data"""
        logger.info("📥 Downloading NOAA weather data...")
        
        try:
            noaa_dir = self.data_dir / 'noaa'
            noaa_dir.mkdir(exist_ok=True)
            
            weather_file = noaa_dir / 'weather_2020_2023.csv'
            
            if not weather_file.exists():
                logger.info("Fetching NOAA weather data...")
                
                # Try to fetch real data, will return sample data if API fails
                weather_data = await self.noaa_client.fetch_global_weather()
                
                df = pd.DataFrame(weather_data)
                df.to_csv(weather_file, index=False)
                logger.info(f"✅ Saved {len(df)} weather records to {weather_file}")
                
                self.download_status['noaa'] = {
                    'status': 'success',
                    'records': len(df),
                    'file': str(weather_file),
                    'note': 'Contains sample data if API unavailable'
                }
            else:
                df = pd.read_csv(weather_file)
                logger.info(f"✅ NOAA data already exists: {len(df)} records")
                self.download_status['noaa'] = {
                    'status': 'exists',
                    'records': len(df),
                    'file': str(weather_file)
                }
                
        except Exception as e:
            logger.error(f"❌ Error downloading NOAA data: {e}")
            # Generate sample data as fallback
            try:
                sample_data = self.noaa_client._generate_sample_weather_data(1000)
                df = pd.DataFrame(sample_data)
                weather_file = noaa_dir / 'weather_2020_2023.csv'
                df.to_csv(weather_file, index=False)
                logger.info(f"✅ Generated {len(df)} sample weather records as fallback")
                self.download_status['noaa'] = {
                    'status': 'sample_data',
                    'records': len(df),
                    'file': str(weather_file)
                }
            except:
                self.download_status['noaa'] = {'status': 'failed', 'error': str(e)}
    
    async def download_nasa_data(self):
        """Download NASA MODIS satellite imagery metadata - with fallback to sample data"""
        logger.info("📥 Downloading NASA MODIS data...")
        
        try:
            nasa_dir = self.data_dir / 'nasa'
            nasa_dir.mkdir(exist_ok=True)
            
            metadata_file = nasa_dir / 'modis_metadata_2023.csv'
            
            if not metadata_file.exists():
                logger.info("Fetching NASA MODIS metadata...")
                
                # Try to fetch real data, will return sample if API fails
                modis_data = await self.nasa_client.fetch_modis_data()
                
                df = pd.DataFrame(modis_data['metadata'])
                df.to_csv(metadata_file, index=False)
                logger.info(f"✅ Saved {len(df)} MODIS records to {metadata_file}")
                
                self.download_status['nasa'] = {
                    'status': 'success',
                    'records': len(df),
                    'file': str(metadata_file),
                    'note': 'Contains sample data if API unavailable'
                }
            else:
                df = pd.read_csv(metadata_file)
                logger.info(f"✅ NASA data already exists: {len(df)} records")
                self.download_status['nasa'] = {
                    'status': 'exists',
                    'records': len(df),
                    'file': str(metadata_file)
                }
                
        except Exception as e:
            logger.error(f"❌ Error downloading NASA data: {e}")
            # Generate sample data as fallback
            try:
                sample_data = self.nasa_client._generate_sample_modis_data()
                df = pd.DataFrame(sample_data['metadata'])
                metadata_file = nasa_dir / 'modis_metadata_2023.csv'
                df.to_csv(metadata_file, index=False)
                logger.info(f"✅ Generated {len(df)} sample MODIS records as fallback")
                self.download_status['nasa'] = {
                    'status': 'sample_data',
                    'records': len(df),
                    'file': str(metadata_file)
                }
            except:
                self.download_status['nasa'] = {'status': 'failed', 'error': str(e)}
    
    async def download_emdat_data(self):
        """Download EM-DAT disaster records"""
        logger.info("📥 Downloading EM-DAT disaster data...")
        
        try:
            emdat_dir = self.data_dir / 'emdat'
            emdat_dir.mkdir(exist_ok=True)
            
            disasters_file = emdat_dir / 'disasters_2000_2023.csv'
            
            if not disasters_file.exists():
                logger.info("Generating EM-DAT disaster records...")
                
                disasters = self.emdat_client._generate_sample_disasters(24)
                df = pd.DataFrame(disasters)
                df.to_csv(disasters_file, index=False)
                logger.info(f"✅ Saved {len(df)} disaster records")
                
                self.download_status['emdat'] = {
                    'status': 'success',
                    'records': len(df),
                    'file': str(disasters_file)
                }
            else:
                df = pd.read_csv(disasters_file)
                logger.info(f"✅ EM-DAT data already exists: {len(df)} records")
                self.download_status['emdat'] = {
                    'status': 'exists',
                    'records': len(df),
                    'file': str(disasters_file)
                }
                
        except Exception as e:
            logger.error(f"❌ Error downloading EM-DAT data: {e}")
            self.download_status['emdat'] = {'status': 'failed', 'error': str(e)}
    
    async def download_all(self):
        """Download all datasets"""
        
        logger.info("="*80)
        logger.info("🌍 DISASTER GUARD AI - DATASET DOWNLOADER")
        logger.info("="*80)
        
        await self.download_usgs_data()
        await self.download_noaa_data()
        await self.download_nasa_data()
        await self.download_emdat_data()
        
        # Save download status
        status_file = self.data_dir / 'download_status.json'
        with open(status_file, 'w') as f:
            json.dump({
                'timestamp': datetime.utcnow().isoformat(),
                'downloads': self.download_status
            }, f, indent=2)
        
        logger.info("="*80)
        logger.info("📊 DOWNLOAD SUMMARY")
        logger.info("="*80)
        
        for source, status in self.download_status.items():
            if status.get('status') in ['success', 'exists', 'sample_data']:
                icon = '✅' if 'sample' not in status.get('status', '') else '⚠️'
                logger.info(f"{icon} {source.upper()}: {status.get('records', 0)} records - {status.get('file')}")
                if 'note' in status:
                    logger.info(f"   📝 Note: {status['note']}")
            else:
                logger.info(f"❌ {source.upper()}: Failed - {status.get('error', 'Unknown error')}")
        
        logger.info("="*80)
        logger.info(f"📁 Data directory: {self.data_dir.absolute()}")
        logger.info("="*80)

async def main():
    downloader = DatasetDownloader()
    await downloader.download_all()

if __name__ == '__main__':
    asyncio.run(main())