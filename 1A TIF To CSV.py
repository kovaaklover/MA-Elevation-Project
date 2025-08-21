#CODE COMBINES GeoTIFFs FILES INTO A CSV FILE WITH LAT AND LON COORDINATES AND ELEVATION IN METERS
import csv
import os
import numpy as np
import rasterio

# FIND CURRENT FOLDER AND TIF FILES (NOTE PUT TIF FILES IN CURRENT DIRECTORY)
folder = "."
tif_files = [f for f in os.listdir(folder) if f.endswith(".tif")]

# NEW CSV
output_csv = "1A All Elevation Points.csv"
with open(output_csv, mode='w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(["latitude", "longitude", "elevation", "town"])  # write header

# ITERATE THROUGH TIF FILES
for i, tif in enumerate(tif_files, start=1):
    print(f"Processing TIFF {i} of {len(tif_files)}: {tif}")

    # OPEN TIF FILE
    with rasterio.open(os.path.join(folder, tif)) as src:

        # READS THE ELEVATION
        elevation = src.read(1)

        # GENERATES A GRID OF PIXEL COORDINATES BASED ON SIZE OF TIF FILES
        rows, cols = np.indices(elevation.shape)

        # CONVERTS PIXELS TO REAL WORLD COORDINATES
        xs, ys = rasterio.transform.xy(src.transform, rows, cols)

        # CONVERT 2D GRID TO 1D
        lon = np.array(xs).ravel()
        lat = np.array(ys).ravel()
        elev = elevation.ravel()

        # ROUND  REMOVE EXTRA DIGITS (1m PRECISION)
        lon = np.round(lon, 5)
        lat = np.round(lat, 5)
        elev = np.round(elev, 2)

        # REMOVE POINTS WITH NO DATA
        mask = elev != src.nodata
        lon, lat, elev = lon[mask], lat[mask], elev[mask]

        # WRITE TO END OF CSV
        with open(output_csv, mode='a', newline='') as f:
            writer = csv.writer(f)
            writer.writerows(zip(lat, lon, elev))   #print data
