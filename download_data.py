import requests
from bs4 import BeautifulSoup
import os

# --- 1. SETUP ---
# The URL of the directory containing the .nc files
URL = "https://www.ncei.noaa.gov/data/oceans/argo/gadr/data/indian/2020/01/"

# The local folder where we'll save the files
DOWNLOAD_DIR = "data"

# Create the directory if it doesn't exist
if not os.path.exists(DOWNLOAD_DIR):
    os.makedirs(DOWNLOAD_DIR)
    print(f"Created directory: {DOWNLOAD_DIR}")

# --- 2. SCRAPE THE WEBPAGE FOR FILE LINKS ---
print(f"Fetching file list from {URL}...")
try:
    response = requests.get(URL)
    response.raise_for_status() # Raise an error for bad status codes
    soup = BeautifulSoup(response.text, 'html.parser')

    # Find all <a> tags (links) that end with .nc
    nc_links = [
        URL + link.get('href') for link in soup.find_all('a') 
        if link.get('href').endswith('.nc')
    ]
    print(f"Found {len(nc_links)} .nc files to download.")

except requests.exceptions.RequestException as e:
    print(f"Error fetching the URL: {e}")
    exit()

# --- 3. DOWNLOAD THE FILES ---
# IMPORTANT: For testing, let's only download the first 5 files.
# To download all, remove the '[:5]' from the line below.
for file_url in nc_links:
    filename = file_url.split('/')[-1]
    local_filepath = os.path.join(DOWNLOAD_DIR, filename)

    if os.path.exists(local_filepath):
        print(f"'{filename}' already exists. Skipping.")
        continue

    print(f"Downloading '{filename}'...")
    try:
        with requests.get(file_url, stream=True) as r:
            r.raise_for_status()
            with open(local_filepath, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        print(f" -> Successfully saved to '{local_filepath}'")
    except requests.exceptions.RequestException as e:
        print(f" -> Error downloading {filename}: {e}")

print("\n✅ Download process finished.")