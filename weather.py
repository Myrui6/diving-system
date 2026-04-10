import requests
import json
import os
from datetime import datetime, timedelta, UTC

API_KEY = '54ec9f64-2e62-11f1-beac-0242ac120004-54ec9fd2-2e62-11f1-beac-0242ac120004' #  Key
CACHE_FILE = 'weather.json'

DIVE_SITES = {
    "三亚蜈支洲岛": {"lat": 18.2525, "lng": 109.5121}
}

def fetch_data(site_name, start_date, end_date):
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, 'r', encoding='utf-8') as f:
            cache = json.load(f)
            cache_time = datetime.fromisoformat(cache['timestamp'])
            if cache.get('site') == site_name and datetime.now(UTC).replace(tzinfo=None) - cache_time.replace(tzinfo=None) < timedelta(hours=24):
                print(f">>> Read the local cache data of [{site_name}]")
                return cache['weather_data'], cache['tide_data']

    print(f">>> Cache has expired. Requesting [{site_name}] from {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')} ...")
    coords = DIVE_SITES[site_name]

    weather_params = 'waveHeight,waterTemperature,windSpeed,visibility,airTemperature,cloudCover'
    weather_res = requests.get(
        'https://api.stormglass.io/v2/weather/point',
        params={'lat': coords['lat'], 'lng': coords['lng'], 'params': weather_params, 'start': start_date.isoformat(), 'end': end_date.isoformat()},
        headers={'Authorization': API_KEY}
    ).json()

    tide_res = requests.get(
        'https://api.stormglass.io/v2/tide/extremes/point',
        params={'lat': coords['lat'], 'lng': coords['lng'], 'start': start_date.isoformat(), 'end': end_date.isoformat()},
        headers={'Authorization': API_KEY}
    ).json()

    with open(CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump({
            'timestamp': datetime.now(UTC).isoformat(),
            'site': site_name,
            'weather_data': weather_res,
            'tide_data': tide_res
        }, f, ensure_ascii=False)
    
    return weather_res, tide_res

choice = "三亚蜈支洲岛"

start_date = datetime(2026, 4, 14, tzinfo=UTC)
end_date = datetime(2026, 4, 20, tzinfo=UTC) + timedelta(days=1)  

print(f"location: {choice}")
print(f"time range: {start_date.strftime('%Y-%m-%d')} to {(end_date - timedelta(days=1)).strftime('%Y-%m-%d')}")

if choice in DIVE_SITES:
    weather, tides = fetch_data(choice, start_date, end_date)
    
    print(f"\n[{choice}] {start_date.strftime('%Y-%m-%d')} to {(end_date - timedelta(days=1)).strftime('%Y-%m-%d')} Hourly forecast data:")
    header = f"{'date time':<20} | {'wave height(m)':<7} | {'water temperture(℃)':<7} | {'visibility(km)':<9} | {'wind speed(m/s)':<8} | {'cloud cover(%)':<6}"
    print(header)
    print("-" * len(header))

    for hour in weather['hours']:
        dt_str = hour['time'].replace('T', ' ').replace('+00:00', '')
        
        wh = hour.get('waveHeight', {}).get('sg', hour.get('waveHeight', {}).get('noaa', 'N/A'))
        wt = hour.get('waterTemperature', {}).get('sg', hour.get('waterTemperature', {}).get('noaa', 'N/A'))
        vi = hour.get('visibility', {}).get('sg', hour.get('visibility', {}).get('noaa', 'N/A'))
        ws = hour.get('windSpeed', {}).get('sg', hour.get('windSpeed', {}).get('noaa', 'N/A'))
        cc = hour.get('cloudCover', {}).get('sg', hour.get('cloudCover', {}).get('noaa', 'N/A'))
        
        print(f"{dt_str:<20} | {str(wh):<9} | {str(wt):<9} | {str(vi):<11} | {str(ws):<10} | {str(cc):<6}")

    print(f"\n{start_date.strftime('%Y-%m-%d')} to {(end_date - timedelta(days=1)).strftime('%Y-%m-%d')} Tidal Schedule :")
    print(f"{'time':<20} | {'type':<10} | {'height(m)':<10}")
    print("-" * 45)
    for t in tides['data']:
        time_local = t['time'].replace('T', ' ').replace('+00:00', '')
        event = "High tide" if t['type'] == 'high' else "low tide"
        height = t['height']
        print(f"{time_local:<20} | {event:<12} | {height:.2f}m")
else:
    print("The location was not found. Please check if the input is completely correct.")