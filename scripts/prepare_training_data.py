#!/usr/bin/env python3
"""
Prepare training data from downloaded datasets
"""

import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path
import json
from datetime import datetime
import logging
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
import joblib
import random

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TrainingDataPreparer:
    """Prepare training data for model training"""
    
    def __init__(self, data_dir='./data', output_dir='./data/processed'):
        self.data_dir = Path(data_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.datasets = {}
    
    def load_datasets(self):
        """Load all downloaded datasets"""
        
        logger.info("📂 Loading datasets...")
        
        # Load USGS data
        usgs_file = self.data_dir / 'usgs' / 'earthquakes_2000_2023.csv'
        if usgs_file.exists():
            self.datasets['usgs'] = pd.read_csv(usgs_file)
            logger.info(f"✅ Loaded USGS: {len(self.datasets['usgs'])} records")
        
        # Load NOAA data
        noaa_file = self.data_dir / 'noaa' / 'weather_2020_2023.csv'
        if noaa_file.exists():
            self.datasets['noaa'] = pd.read_csv(noaa_file)
            logger.info(f"✅ Loaded NOAA: {len(self.datasets['noaa'])} records")
        
        # Load NASA data - Skip if file is empty
        nasa_file = self.data_dir / 'nasa' / 'modis_metadata_2023.csv'
        if nasa_file.exists() and nasa_file.stat().st_size > 0:
            try:
                self.datasets['nasa'] = pd.read_csv(nasa_file)
                logger.info(f"✅ Loaded NASA: {len(self.datasets['nasa'])} records")
            except pd.errors.EmptyDataError:
                logger.warning("⚠️ NASA data file is empty - generating sample data")
                self.datasets['nasa'] = self.generate_sample_nasa_data()
        else:
            logger.warning("⚠️ NASA data file not found - generating sample data")
            self.datasets['nasa'] = self.generate_sample_nasa_data()
        
        # Load EM-DAT data
        emdat_file = self.data_dir / 'emdat' / 'disasters_2000_2023.csv'
        if emdat_file.exists():
            self.datasets['emdat'] = pd.read_csv(emdat_file)
            logger.info(f"✅ Loaded EM-DAT: {len(self.datasets['emdat'])} records")
        else:
            logger.warning("⚠️ EM-DAT data not found - generating sample data")
            self.datasets['emdat'] = self.generate_sample_emdat_data()
        
        return self.datasets
    
    def generate_sample_nasa_data(self):
        """Generate sample NASA MODIS metadata for testing"""
        logger.info("🔄 Generating sample NASA MODIS metadata...")
        
        sample_data = []
        products = ['MOD11A1', 'MOD13A1', 'MOD14A1', 'MOD09GA', 'MOD44W']
        
        for i in range(100):
            product = random.choice(products)
            timestamp = datetime.utcnow() - timedelta(days=random.randint(1, 30))
            
            sample_data.append({
                'granule_id': f'GRANULE_{i:04d}',
                'product': product,
                'time_start': timestamp.isoformat(),
                'time_end': (timestamp + timedelta(hours=1)).isoformat(),
                'bbox': '-180,-90,180,90',
                'size_mb': random.uniform(10, 100),
                'format': 'HDF',
                'fire_risk_score': random.uniform(0, 1),
                'flood_risk_score': random.uniform(0, 1),
                'drought_risk_score': random.uniform(0, 1)
            })
        
        df = pd.DataFrame(sample_data)
        
        # Save sample data
        nasa_dir = self.data_dir / 'nasa'
        nasa_dir.mkdir(parents=True, exist_ok=True)
        nasa_file = nasa_dir / 'modis_metadata_2023.csv'
        df.to_csv(nasa_file, index=False)
        
        logger.info(f"✅ Generated {len(sample_data)} sample NASA records")
        return df
    
    def generate_sample_emdat_data(self):
        """Generate sample EM-DAT disaster data"""
        logger.info("🔄 Generating sample EM-DAT disaster data...")
        
        sample_data = []
        disaster_types = ['Earthquake', 'Flood', 'Storm', 'Wildfire', 'Tsunami']
        countries = ['USA', 'Japan', 'Indonesia', 'India', 'China', 'Italy', 'Mexico']
        
        for i in range(500):
            disaster_type = random.choice(disaster_types)
            year = random.randint(2000, 2023)
            
            sample_data.append({
                'disaster_id': f'DIS_{i:04d}',
                'disaster_type': disaster_type,
                'country': random.choice(countries),
                'start_date': f'{year}-{random.randint(1,12):02d}-{random.randint(1,28):02d}',
                'end_date': f'{year}-{random.randint(1,12):02d}-{random.randint(1,28):02d}',
                'total_deaths': random.randint(0, 10000),
                'total_affected': random.randint(1000, 1000000),
                'total_damage_usd': random.uniform(1e6, 1e9),
                'magnitude': random.uniform(4, 9) if disaster_type == 'Earthquake' else None,
                'latitude': random.uniform(-90, 90),
                'longitude': random.uniform(-180, 180)
            })
        
        df = pd.DataFrame(sample_data)
        
        # Save sample data
        emdat_dir = self.data_dir / 'emdat'
        emdat_dir.mkdir(parents=True, exist_ok=True)
        emdat_file = emdat_dir / 'disasters_2000_2023.csv'
        df.to_csv(emdat_file, index=False)
        
        logger.info(f"✅ Generated {len(sample_data)} sample EM-DAT records")
        return df
    
    def merge_datasets(self):
        """Merge datasets by location and time"""
        
        logger.info("🔄 Merging datasets...")
        
        merged_data = []
        
        # Process USGS earthquakes as positive samples
        if 'usgs' in self.datasets:
            usgs_df = self.datasets['usgs'].copy()
            usgs_df['event_type'] = 'earthquake'
            usgs_df['severity_score'] = usgs_df['magnitude'] / 10.0  # Normalize
            merged_data.extend(usgs_df.to_dict('records'))
        
        # Process EM-DAT disasters
        if 'emdat' in self.datasets:
            emdat_df = self.datasets['emdat'].copy()
            emdat_df['event_type'] = emdat_df['disaster_type'].str.lower()
            emdat_df['severity_score'] = emdat_df.apply(
                lambda x: min(1.0, (x['total_deaths'] / 10000 + x['total_affected'] / 1000000) / 2),
                axis=1
            )
            merged_data.extend(emdat_df.to_dict('records'))
        
        # Generate negative samples (normal conditions)
        if 'noaa' in self.datasets:
            noaa_df = self.datasets['noaa'].copy()
            # Sample 10% of weather records as normal conditions
            sample_size = min(10000, len(noaa_df))
            normal_samples = noaa_df.sample(n=sample_size) if sample_size > 0 else noaa_df
            normal_samples['event_type'] = 'normal'
            normal_samples['severity_score'] = 0.1
            merged_data.extend(normal_samples.to_dict('records'))
        
        df = pd.DataFrame(merged_data)
        logger.info(f"✅ Merged dataset: {len(df)} records")
        logger.info(f"📊 Event distribution:\n{df['event_type'].value_counts()}")
        
        return df
    
    def create_features(self, df):
        """Create feature matrix for training"""
        
        logger.info("🔧 Creating features...")
        
        # Select numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        # Remove ID columns
        exclude_cols = ['id', 'disaster_id', 'granule_id', 'index']
        numeric_cols = [col for col in numeric_cols if col not in exclude_cols]
        
        features = []
        
        # Process numeric features
        for col in numeric_cols[:50]:  # Limit to 50 features
            df[col] = pd.to_numeric(df[col], errors='coerce')
            df[col] = df[col].fillna(0)
            features.append(col)
        
        X = df[features].fillna(0)
        
        # Create target variable
        y = df['event_type'].fillna('normal')
        
        logger.info(f"✅ Features created: {X.shape}")
        logger.info(f"✅ Target distribution:\n{y.value_counts()}")
        
        return X, y, features
    
    def split_and_save(self, X, y, features):
        """Split into train/val/test and save"""
        
        logger.info("✂️ Splitting datasets...")
        
        # Encode labels
        label_encoder = LabelEncoder()
        y_encoded = label_encoder.fit_transform(y)
        
        # Split into train+val and test
        X_temp, X_test, y_temp, y_test = train_test_split(
            X, y_encoded, test_size=0.15, random_state=42, stratify=y_encoded
        )
        
        # Split into train and val
        X_train, X_val, y_train, y_val = train_test_split(
            X_temp, y_temp, test_size=0.176, random_state=42, stratify=y_temp
        )
        
        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_val_scaled = scaler.transform(X_val)
        X_test_scaled = scaler.transform(X_test)
        
        # Save datasets
        np.save(self.output_dir / 'X_train.npy', X_train_scaled)
        np.save(self.output_dir / 'X_val.npy', X_val_scaled)
        np.save(self.output_dir / 'X_test.npy', X_test_scaled)
        np.save(self.output_dir / 'y_train.npy', y_train)
        np.save(self.output_dir / 'y_val.npy', y_val)
        np.save(self.output_dir / 'y_test.npy', y_test)
        
        # Save scaler and encoder
        joblib.dump(scaler, self.output_dir / 'scaler.pkl')
        joblib.dump(label_encoder, self.output_dir / 'label_encoder.pkl')
        
        # Save feature names
        with open(self.output_dir / 'features.json', 'w') as f:
            json.dump({
                'features': features,
                'classes': label_encoder.classes_.tolist(),
                'train_samples': len(X_train),
                'val_samples': len(X_val),
                'test_samples': len(X_test),
                'timestamp': datetime.utcnow().isoformat()
            }, f, indent=2)
        
        logger.info(f"✅ Training set: {X_train.shape}")
        logger.info(f"✅ Validation set: {X_val.shape}")
        logger.info(f"✅ Test set: {X_test.shape}")
        logger.info(f"✅ Data saved to {self.output_dir}")
        
        return {
            'train': X_train.shape[0],
            'val': X_val.shape[0],
            'test': X_test.shape[0],
            'features': len(features),
            'classes': len(label_encoder.classes_)
        }

def main():
    from datetime import timedelta
    
    preparer = TrainingDataPreparer()
    
    # Load datasets
    preparer.load_datasets()
    
    # Merge datasets
    df = preparer.merge_datasets()
    
    if len(df) == 0:
        logger.error("❌ No data loaded! Please run download_datasets.py first.")
        return
    
    # Create features
    X, y, features = preparer.create_features(df)
    
    # Split and save
    stats = preparer.split_and_save(X, y, features)
    
    print("\n" + "="*80)
    print("✅ TRAINING DATA PREPARATION COMPLETE")
    print("="*80)
    print(f"\n📊 Dataset Statistics:")
    print(f"   Training samples:   {stats['train']}")
    print(f"   Validation samples: {stats['val']}")
    print(f"   Test samples:       {stats['test']}")
    print(f"   Features:           {stats['features']}")
    print(f"   Classes:            {stats['classes']}")
    print("\n📁 Output directory: ./data/processed/")
    print("="*80 + "\n")

if __name__ == '__main__':
    main()