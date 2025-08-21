# CODE READS IN 1B FILES AND GENERATES IMAGES OF TOWNS WITH HIGHPOINTS AND CONTOURS ALSO INPUTS 3 TYPES OF SHAPE FILES
import geopandas as gpd
from shapely.geometry import box
from shapely.geometry import Point
import matplotlib.pyplot as plt
from matplotlib import patheffects as path_effects
import csv

# LOAD IN TOWN BOUNDARY SHAPE FILE
# https://www.mass.gov/info-details/massgis-data-municipalities#downloads
town_shapes = gpd.read_file("TOWNSSURVEY_POLYM.shp")
town_shapes = town_shapes.to_crs(epsg=3857)  # match CRS

# LOAD IN WATER SHAPE FILE
#https://www.mass.gov/info-details/massgis-data-massdep-hydrography-125000#overview
water_gdf = gpd.read_file("HYDRO25K_POLY.shp")
water_gdf = water_gdf.to_crs(epsg=3857)  # match CRS

# LOAD IN ROADs SHAPE FILE
#https://www.mass.gov/info-details/massgis-data-massgis-massdot-roads
roads_gdf = gpd.read_file("EOTROADS_ARC.shp")
roads_gdf = roads_gdf.to_crs(epsg=3857)  # match CRS

# CSV FILE NAMING
input_csv1 = "1Ba Town High Points.csv"
input_csv2 = "1Bb Town Contours.csv"

# READ IN TOWN HIGH POINTS
town_coords = []
with open(input_csv1, mode="r", newline='') as f:
    reader = csv.reader(f)
    header = next(reader)  # skip header
    for row in reader:  # row[0] = town, row[1] = elevation, row[2] = lat, row[3] = lon
        town_coords.append([row[0], float(row[1]), float(row[2]), float(row[3])])

# READ IN TOWN CONTOUR POINTS
contour_coords = []
with open(input_csv2, mode="r", newline='') as f:
    reader = csv.reader(f)
    header = next(reader)   # skip header
    for row in reader:  # row[0] = town, row[1] = elevation, row[2] = lat, row[3] = lon
        contour_coords.append([row[0], float(row[1]), float(row[2]), float(row[3])])

# CONVERTS HIGHPOINT OF CSV DATA TO GEO FRAME DATA
highpoints_gdf = gpd.GeoDataFrame(town_coords,columns=["town", "elevation", "lat", "lon"],geometry=[Point(r[3], r[2]) for r in town_coords],crs="EPSG:4326")
highpoints_gdf = highpoints_gdf.to_crs(epsg=3857)   # Project to meters

# CONVERTS CONTOUR OF CSV DATA TO GEO FRAME DATA
contours_gdf = gpd.GeoDataFrame(contour_coords,columns=["town", "elevation", "lat", "lon"],geometry=[Point(r[3], r[2]) for r in contour_coords],crs="EPSG:4326")
contours_gdf = contours_gdf.to_crs(epsg=3857)   # Project to meters

# ZOOM LEVELS FOR PLOTS
zoom_levels = [
    (200*1609, 150*1609),  # 200 mi x 150 mi
    (15*1609, 15*1609),    # 15 mi x 15 mi
    (6*1609, 6*1609)      # 6 mi x 6 mi
]

# ITERATE THROUGH ALL TOWNS
total = len(highpoints_gdf)
for i, (_, row) in enumerate(highpoints_gdf.iterrows(), start=1):
    town_name = row.iloc[0]
    elevation = row.iloc[1]
    lat = row.iloc[2]
    lon = row.iloc[3]
    print(f"Processing town/highpoint {i} of {total}: {town_name}")

    x_center, y_center = row.geometry.x, row.geometry.y

    # CREATE FIGURE
    fig, axes = plt.subplots(1, 3, figsize=(18,7),dpi=400)
    fig.suptitle(f"{town_name} Highpoint: {row['elevation']} m", fontsize=16)

    # ITERATE THROUGH EACH PLOT
    for ax_index, (ax, (x_dist, y_dist)) in enumerate(zip(axes, zoom_levels)):

        # BOUNDING BOX/BUFFER
        xmin, xmax = x_center - x_dist, x_center + x_dist
        ymin, ymax = y_center - y_dist, y_center + y_dist
        buffer = box(xmin, ymin, xmax, ymax)
        nearby_polys = town_shapes[town_shapes.intersects(buffer)]
        nearby_polys = gpd.clip(nearby_polys, buffer)

        # NEARBY TOWN NAMES
        nearby_towns = town_shapes[town_shapes.intersects(buffer)]["TOWN"].tolist()
        nearby_town_gdf = town_shapes[town_shapes["TOWN"].isin(nearby_towns)].copy()    # Make a copy to avoid SettingWithCopyWarning
        nearby_town_gdf["rep_point"] = nearby_town_gdf.geometry.representative_point()  # Get centroids or representative points
        nearby_town_gdf = nearby_town_gdf[nearby_town_gdf["rep_point"].within(buffer)]  # Keep only towns whose representative point is inside the buffer

        # PLOT TOWN POLYGONE
        nearby_polys.plot(ax=ax, color='lightgreen', edgecolor='none')

        # PLOT CONTOURS ROADS AND WATER IN SMALLER RANGES ONLY
        if ax_index > 0:

            # PLOT CONTOURS
            point_size = 0.2 if ax_index == 1 else 0.5  # second zoom -> 0.1, third zoom -> 0.5
            nearby_contours = contours_gdf[contours_gdf.intersects(buffer)]
            ax.scatter(
                nearby_contours.geometry.x,
                nearby_contours.geometry.y,
                c=nearby_contours["elevation"],  # color by elevation
                cmap="Greys",
                s=point_size,  # very small points
                marker=',',
                edgecolors='none',
                linewidth=0
            )

            # WATER
            water_clipped = gpd.clip(water_gdf, buffer)  # clip exactly to bounding box
            water_clipped["main_type"] = water_clipped["MINOR_TOT"].astype(str).str[:3]

            color_map = {
                # Standing water / lakes / reservoirs
                "101": "#66c2ff",  # Reservoir — light blue
                "102": "#66c2ff",  # Covered Reservoir — light blue
                "421": "#66c2ff",  # Lake/Pond — light blue

                # Flowing water / rivers / channels
                "412": "#66c2ff",  # Stream — dark blue
                "419": "#66c2ff",  # Channel in Water / River — dark blue

                # Coastal / ocean areas
                "116": "#66c2ff",  # Bay/Estuary/Gulf — light blue
                "115": "#66c2ff",  # Flats — pale blue / tidal areas

                # Wetlands / marshes
                "111": "#b2ff99",  # Marsh/Wetland — very light green
                "114": "#b2ff99",  # Cranberry Bog — very light green
            }

            water_clipped["plot_color"] = water_clipped["main_type"].map(color_map)
            plot_data = water_clipped[water_clipped["plot_color"].notna()]
            plot_data.plot(ax=ax,color=plot_data["plot_color"],edgecolor="none")

            # ROADS
            nearby_roads = gpd.clip(roads_gdf, buffer)  # clip all roads to bounding box

            # MID LEVEL ROADS
            if ax_index == 2:
                midroads_gdf = nearby_roads[nearby_roads['CLASS'].isin([3, 4])]
                midroads_gdf.plot(ax=ax, color='#e6a33d', linewidth=0.5)

            # HIGHWAYS
            highways_gdf = nearby_roads[nearby_roads['CLASS'].isin([1, 2])]
            highways_gdf.plot(ax=ax, color='#e6a33d', linewidth=1)

            # PLOT TOWN NAMES
            fontsize = 6 if ax_index == 1 else 12  # second zoom -> 6, third zoom -> 12
            for idx, row in nearby_town_gdf.iterrows():
                # Use the centroid of the polygon for the label
                x, y = row.geometry.centroid.x, row.geometry.centroid.y
                ax.text(
                    x, y, row["TOWN"],
                    fontsize=fontsize,
                    fontweight='bold',  # makes text bold
                    color='#0033cc',  # nice medium blue
                    ha='center',
                    va='bottom',
                    zorder=5,
                    path_effects = [path_effects.withStroke(linewidth=1, foreground="white")]
                )

        # PLOT TOWN HIGHPOINT
        ax.scatter(x_center, y_center, color='red', s=20)

        # PLOT TOWN LINES AGAIN #
        nearby_polys.plot(ax=ax,  facecolor='none', edgecolor='black',  linewidth=1)

        # TURN OFF AXIS
        ax.set_axis_off()

    # SAVE FIGURES IN DIRECTORY
    plt.tight_layout(pad=0.0, w_pad=0.00, h_pad=0.01)  # Reduced padding
    plt.savefig(f"{town_name}_Highpoint_{lat:.4f}_{lon:.4f}.png", dpi=400)
    plt.close()
