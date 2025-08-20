import requests
import json
import pandas as pd
import polyline as poly
from shapely.geometry import LineString, Point,MultiLineString
from shapely import affinity
from shapely.wkt import loads
import numpy as np
from threading import Thread
from time import sleep
import geojson
import geopandas as gpd


def getRouting(start, end):
    
    #url = 'https://routing.openstreetmap.de/routed-car/route/v1/driving/{start};{end}?overview=false&alternatives=true&steps=true'.format(start=start, end=end)
    url = 'http://router.project-osrm.org/match/v1/driving/{start};{end}?overview=full&radiuses=49;49'.format(start=start,end=end)
    response = requests.request("GET", url)
    response = json.loads(response.content)
    polyline = response['matchings'][0]['geometry']
    decoded_poly = poly.decode(polyline, geojson=True)
    linestring = LineString(decoded_poly)
    
    return linestring

input_path = '/Users/pulkitrathi/Library/CloudStorage/GoogleDrive-pulkitrathi@mapup.ai/Shared drives/data-europe/hungary/00-live-maps/road-layer-data-final-2024-04-23/2024-04-25/mainroads/splitted-2km.geojson'

output_path_json = '/Users/pulkitrathi/Library/CloudStorage/GoogleDrive-pulkitrathi@mapup.ai/Shared drives/data-europe/hungary/00-live-maps/road-layer-data-final-2024-04-23/2024-04-25/mainroads/splitted-linestring-mainroad.geojson'
output_path_csv = '/Users/pulkitrathi/Library/CloudStorage/GoogleDrive-pulkitrathi@mapup.ai/Shared drives/data-europe/hungary/00-live-maps/road-layer-data-final-2024-04-23/2024-04-25/mainroads/splitted-mainroad-linestring.csv'

gdf = gpd.read_file(input_path)
gdf['wkt_linestring'] = np.nan

for index, row in gdf.iterrows():

    if row['distance-4'] > 100:
        
        line = row['geometry']
        center = line.interpolate(line.project(line.centroid))
        line_length = 0.00006 # 12 meters

        try:
            seg_line = center.buffer(line_length).intersection(line)

            rotate_seg = affinity.rotate(seg_line, 90, 'center')

            if rotate_seg.geom_type == 'MultiLineString':
                rotate_seg = LineString([Point(rotate_seg.geoms[0].coords[0]), Point(rotate_seg.geoms[-1].coords[-1])])
            else:
                rotate_seg = LineString([Point(rotate_seg.coords[0]), Point(rotate_seg.coords[-1])]) if not len(rotate_seg.coords) == 2 else rotate_seg
            
            gdf.loc[index, 'wkt_linestring'] = rotate_seg.wkt

        except Exception as e:
            print(f"Error processing feature {index}: {e}")
    
df = pd.DataFrame(gdf)
df = df.drop(columns=["geometry"],axis = 1)
df = df[~df['wkt_linestring'].isna()]
df.to_csv(output_path_csv,index=False,encoding='utf-8-sig')
count = 0
gdf.to_file(output_path_json,driver='GeoJSON')


#print(getRouting('88.325104,22.57363', '88.266478,22.569792'))
#print(getRouting('22.57363,88.325104', '22.56a9792,88.266478'))