# CODE IMPORTS THE PRIOR CSV "1A" AND INCLUDES THE TOWN FOR EACH ROW BASED ON TOWN SHAPE FILES AND THEN EXTRACTS HIGH POINTS FROM AND CONTOUR DATA
import csv
import geopandas as gpd
from shapely.geometry import Point
from shapely import points
import pandas as pd
import math

# SET CONTOUR RANGE (M)
C_R = 10

# LOAD IN TOWN BOUNDARY SHAPE FILE
# https://www.mass.gov/info-details/massgis-data-municipalities#downloads
towns = gpd.read_file("TOWNSSURVEY_POLYM.shp")
towns = towns.to_crs(epsg=4326)  # Ensure lat/lon

# CSV FILE NAMING
input_csv = "1A All Elevation Points.csv"
output_csv1 = "1Ba Town High Points.csv"
output_csv2 = "1Bb Town Contours.csv"

# CHUNK SETUP
chunksize = 100000  # Adjust based on your memory (1 Million should be fine)
total_rows = sum(1 for _ in open(input_csv)) - 1  # minus header
total_chunks = math.ceil(total_rows / chunksize)

# OUTPUT SETUP
max_elev = {}
towncontour = []
rows_processed=0

# PROCESS CSV IN CHUNKS
for i, chunk in enumerate(pd.read_csv(input_csv, chunksize=chunksize), start=1):
    print(f"Processing chunk {i} of {total_chunks}")

    # CONVERTS CHUNK OF CSV DATA TO GEO FRAME DATA (VECTORIZE)
    gdf_points = gpd.GeoDataFrame(chunk,geometry=points(chunk["longitude"].to_numpy(), chunk["latitude"].to_numpy()),crs="EPSG:4326")

    # Spatial join using spatial index and removes points that don't exist in town
    points_with_town = gpd.sjoin(gdf_points, towns, how="inner", predicate="within")

    # KEEP ONLY RELEVANT COLUMNS
    output_chunk = points_with_town[["latitude", "longitude", "elevation", "TOWN"]]

    # ITERATE THROUGH ALL ROWS ON THE OUTPUT CHUNK AFTER CONVERTING IT TO TUPLE
    for i, row in enumerate(output_chunk.itertuples(index=False, name=None)):
        lat, lon, elev, town = row

        if town not in max_elev or elev > max_elev[town][0]:
            max_elev[town] = [elev, lat, lon]

        if i > 0 and lat == plat:  # same lat as prior row
            rounded = round(elev / C_R) * C_R
            if (elev < rounded <= pelev) or (elev > rounded >= pelev):
                towncontour.append([town, elev, lat, lon])

        plat, plon, pelev = lat, lon, elev

# SORT DICTIONARY BY TOWN
sorted_max_elev = dict(sorted(max_elev.items(), key=lambda x: x[0]))

# EXPORT RESULTS DATA1
with open(output_csv1, mode='w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(["town", "elevation", "lat", "lon"])    # Write header
    for town, data in sorted_max_elev.items():  # Write data
        writer.writerow([town] + data)

# EXPORT TOWN CONTOUR DATA
with open(output_csv2, mode='w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(["town", "elevation", "lat", "lon"])    # Write header
    writer.writerows(towncontour)   # Write all rows
