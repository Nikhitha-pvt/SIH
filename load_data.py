import xarray as xr
import pandas as pd
from sqlalchemy import create_engine
import os
from urllib.parse import quote_plus
import numpy as np

# --- 1. DATABASE CONNECTION DETAILS ---
DB_USER = "postgres"
DB_PASSWORD = "your_password" 
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "argo_data"
TABLE_NAME = "float_data"

# URL-encode the password to handle any special characters
encoded_password = quote_plus(DB_PASSWORD)
db_url = f"postgresql+psycopg2://{DB_USER}:{encoded_password}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(db_url)

# --- 2. PATH TO YOUR DATA FOLDER ---
DATA_DIR = "data"

# Get a list of all .nc files in the directory
try:
    nc_files = [os.path.join(DATA_DIR, f) for f in os.listdir(DATA_DIR) if f.endswith('.nc')]
    if not nc_files:
        print(f"No .nc files found in the '{DATA_DIR}' directory.")
        exit()
except FileNotFoundError:
    print(f"Error: The directory '{DATA_DIR}' was not found.")
    print("Please run the download_data.py script first.")
    exit()

# --- 3. PROCESS EACH FILE AND LOAD TO DATABASE ---
total_rows_added = 0
for file_path in nc_files:
    print(f"Processing file: {file_path}...")
    try:
        ds = xr.open_dataset(file_path)
        
        num_profiles = ds.sizes['n_prof']
        all_profiles_data = []

        for i in range(num_profiles):
            profile_data = ds.isel(n_prof=i)
            
            # Extracting metadata using the correct variable names from your output
            latitude = profile_data['latitude'].values
            longitude = profile_data['longitude'].values
            timestamp = profile_data['juld'].values
            
            # Using ADJUSTED values for higher data quality
            # These have been scientifically reviewed and corrected
            pressure = profile_data['pres_adjusted'].values
            temperature = profile_data['temp_adjusted'].values
            salinity = profile_data['psal_adjusted'].values

            df_levels = pd.DataFrame({
                'pressure': pressure,
                'temperature': temperature,
                'salinity': salinity
            })
            
            # Add the metadata that is the same for all levels
            df_levels['latitude'] = latitude
            df_levels['longitude'] = longitude
            df_levels['timestamp'] = timestamp
            
            # Remove rows where all measurements are missing (often represented as NaN)
            df_levels.dropna(subset=['pressure', 'temperature', 'salinity'], how='all', inplace=True)

            if not df_levels.empty:
                all_profiles_data.append(df_levels)

        if all_profiles_data:
            final_df = pd.concat(all_profiles_data, ignore_index=True)

            # Write data to PostgreSQL
            final_df.to_sql(TABLE_NAME, engine, if_exists='append', index=False)
            rows_written = len(final_df)
            total_rows_added += rows_written
            print(f" -> Wrote {rows_written} rows to the database.")
        else:
            print(" -> No valid data to write for this file.")
    
    except Exception as e:
        print(f" -> An error occurred while processing {file_path}: {e}")

print(f"\n✅ Data loading complete. Total rows added: {total_rows_added}")