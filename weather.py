import requests
import json
import os
from datetime import datetime, timedelta, UTC

# --- 配置区 ---
API_KEY = '54ec9f64-2e62-11f1-beac-0242ac120004-54ec9fd2-2e62-11f1-beac-0242ac120004' # 请确保填入正确的 Key
CACHE_FILE = 'weather.json'

# 1. 只保留三亚蜈支洲岛
DIVE_SITES = {
    "三亚蜈支洲岛": {"lat": 18.2525, "lng": 109.5121}
}

def fetch_data(site_name, start_date, end_date):
    # 检查缓存：只有当地点相同且在24小时内时才读取
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, 'r', encoding='utf-8') as f:
            cache = json.load(f)
            cache_time = datetime.fromisoformat(cache['timestamp'])
            # 统一时区进行比较
            if cache.get('site') == site_name and datetime.now(UTC).replace(tzinfo=None) - cache_time.replace(tzinfo=None) < timedelta(hours=24):
                print(f">>> 读取[{site_name}]本地缓存数据...")
                return cache['weather_data'], cache['tide_data']

    print(f">>> 缓存失效，正在请求[{site_name}] {start_date.strftime('%Y-%m-%d')} 至 {end_date.strftime('%Y-%m-%d')} 完整数据 (消耗API额度)...")
    coords = DIVE_SITES[site_name]

    # A. 获取天气/海洋数值
    weather_params = 'waveHeight,waterTemperature,windSpeed,visibility,airTemperature,cloudCover'
    weather_res = requests.get(
        'https://api.stormglass.io/v2/weather/point',
        params={'lat': coords['lat'], 'lng': coords['lng'], 'params': weather_params, 'start': start_date.isoformat(), 'end': end_date.isoformat()},
        headers={'Authorization': API_KEY}
    ).json()

    # B. 获取潮汐极端值 (高潮/低潮)
    tide_res = requests.get(
        'https://api.stormglass.io/v2/tide/extremes/point',
        params={'lat': coords['lat'], 'lng': coords['lng'], 'start': start_date.isoformat(), 'end': end_date.isoformat()},
        headers={'Authorization': API_KEY}
    ).json()

    # 存储缓存
    with open(CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump({
            'timestamp': datetime.now(UTC).isoformat(),
            'site': site_name,
            'weather_data': weather_res,
            'tide_data': tide_res
        }, f, ensure_ascii=False)
    
    return weather_res, tide_res

# --- 主程序 ---
# 指定查询地点
choice = "三亚蜈支洲岛"

# 指定日期范围：2026年4月14日 至 2026年4月20日
start_date = datetime(2026, 4, 14, tzinfo=UTC)
end_date = datetime(2026, 4, 20, tzinfo=UTC) + timedelta(days=1)  # 加一天以包含4月20日全天

print(f"查询地点: {choice}")
print(f"查询时间范围: {start_date.strftime('%Y-%m-%d')} 至 {(end_date - timedelta(days=1)).strftime('%Y-%m-%d')}")

if choice in DIVE_SITES:
    weather, tides = fetch_data(choice, start_date, end_date)
    
    print(f"\n[{choice}] {start_date.strftime('%Y-%m-%d')} 至 {(end_date - timedelta(days=1)).strftime('%Y-%m-%d')} 逐小时预测数据:")
    header = f"{'日期时间':<20} | {'浪高(m)':<7} | {'水温(℃)':<7} | {'能见度(km)':<9} | {'风速(m/s)':<8} | {'云量(%)':<6}"
    print(header)
    print("-" * len(header))

    # 1. 打印指定日期范围内所有小时的天气
    for hour in weather['hours']:
        # 格式化时间显示
        dt_str = hour['time'].replace('T', ' ').replace('+00:00', '')
        
        # 优化后的取值逻辑：优先取 sg，其次 noaa
        wh = hour.get('waveHeight', {}).get('sg', hour.get('waveHeight', {}).get('noaa', 'N/A'))
        wt = hour.get('waterTemperature', {}).get('sg', hour.get('waterTemperature', {}).get('noaa', 'N/A'))
        vi = hour.get('visibility', {}).get('sg', hour.get('visibility', {}).get('noaa', 'N/A'))
        ws = hour.get('windSpeed', {}).get('sg', hour.get('windSpeed', {}).get('noaa', 'N/A'))
        cc = hour.get('cloudCover', {}).get('sg', hour.get('cloudCover', {}).get('noaa', 'N/A'))
        
        print(f"{dt_str:<20} | {str(wh):<9} | {str(wt):<9} | {str(vi):<11} | {str(ws):<10} | {str(cc):<6}")

    # 2. 打印指定日期范围内所有的潮汐时刻表 (用于寻找平潮期)
    print(f"\n{start_date.strftime('%Y-%m-%d')} 至 {(end_date - timedelta(days=1)).strftime('%Y-%m-%d')} 潮汐时刻表 (Slack Water 预测基准):")
    print(f"{'事件时间':<20} | {'类型':<10} | {'高度(m)':<10}")
    print("-" * 45)
    for t in tides['data']:
        time_local = t['time'].replace('T', ' ').replace('+00:00', '')
        event = "高潮 (High)" if t['type'] == 'high' else "低潮 (Low)"
        height = t['height']
        print(f"{time_local:<20} | {event:<12} | {height:.2f}m")
else:
    print("未找到该地点，请检查输入是否完全一致。")