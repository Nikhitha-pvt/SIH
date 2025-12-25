import xarray as xr

ds = xr.open_dataset(r"C:\Users\Nikhi\OneDrive\Desktop\sih2\data\nodc_D1901290_249.nc")
print(ds)  # Summary of dataset
print(ds.variables)  # List of all variables
