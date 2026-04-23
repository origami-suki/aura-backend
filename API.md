# Aura Backend API 接口文档

## 基础信息

- **Base URL**: `http://your-server:8000`
- **Content-Type**: `application/json`

## 多语言支持

所有天气、AQI、生活指数接口都支持 `lang` 参数：

**支持的语言：**
- `zh` - 中文（默认）
- `en` - 英文
- `ja` - 日语
- `ko` - 韩语
- `de` - 德语
- `fr` - 法语
- `es` - 西班牙语
- `pt` - 葡萄牙语
- `it` - 意大利语
- `ru` - 俄语
- `th` - 泰语
- `ar` - 阿拉伯语

**示例：**
```bash
# 英文
curl "http://localhost:8000/api/v1/weather/now?location=116.41,39.92&lang=en"

# 中文
curl "http://localhost:8000/api/v1/weather/now?location=116.41,39.92&lang=zh"
```

---

## 1. 用户位置管理

### 1.1 保存位置
```
POST /api/v1/user/location
```

**Headers:**
```
X-Device-ID: <uuid>
Content-Type: application/json
```

**Request Body:**
```json
{
  "longitude": 116.41,
  "latitude": 39.92,
  "city_name": "北京"
}
```

**Response 200:**
```json
{
  "message": "ok"
}
```

---

### 1.2 获取位置
```
GET /api/v1/user/location
```

**Headers:**
```
X-Device-ID: <uuid>
```

**Response 200:**
```json
{
  "device_id": "550e8400-e29b-41d4-a716-446655440000",
  "longitude": 116.41,
  "latitude": 39.92,
  "city_name": "北京",
  "updated_at": "2026-04-23T12:00:00"
}
```

---

## 2. 实时天气

```
GET /api/v1/weather/now?location=116.41,39.92&lang=zh&unit=m
```

**Query Parameters:**
- `location` (必填): 经度,纬度
- `lang` (可选): 语言，默认 `zh`
- `unit` (可选): 单位制，`m`=公制，`i`=英制

**Response 200:**
```json
{
  "code": "200",
  "updateTime": "2026-04-23T14:30+08:00",
  "fxLink": "https://www.qweather.com/weather/beijing-101010100.html",
  "now": {
    "obsTime": "2026-04-23T14:00+08:00",
    "temp": "24",
    "feelsLike": "26",
    "icon": "101",
    "text": "多云",
    "wind360": "135",
    "windDir": "东南风",
    "windScale": "3",
    "windSpeed": "15",
    "humidity": "72",
    "precip": "0.0",
    "pressure": "1003",
    "vis": "16",
    "cloud": "50",
    "dew": "18"
  }
}
```

**关键字段说明:**
- `temp`: 温度 (°C)
- `feelsLike`: 体感温度
- `windSpeed`: 风速 (km/h)
- `humidity`: 湿度 (%)
- `precip`: 降水量 (mm)
- `pressure`: 气压 (hPa)
- `vis`: 能见度 (km)

---

## 3. 24小时预报

```
GET /api/v1/weather/hourly?location=116.41,39.92&lang=zh&unit=m
```

**Response 200:**
```json
{
  "code": "200",
  "updateTime": "2026-04-23T14:30+08:00",
  "fxLink": "https://www.qweather.com/weather/beijing-101010100.html",
  "hourly": [
    {
      "fxTime": "2026-04-23T15:00+08:00",
      "temp": "25",
      "icon": "100",
      "text": "晴",
      "wind360": "90",
      "windDir": "东风",
      "windScale": "2",
      "windSpeed": "10",
      "humidity": "65",
      "pop": "10",
      "precip": "0.0",
      "pressure": "1004",
      "cloud": "20",
      "dew": "17"
    }
  ]
}
```

**关键字段说明:**
- `pop`: **降水概率 (%)** - 可能为 null
- `precip`: 降水量 (mm)

---

## 4. 10天预报

```
GET /api/v1/weather/daily?location=116.41,39.92&lang=zh&unit=m
```

**Response 200:**
```json
{
  "code": "200",
  "updateTime": "2026-04-23T14:30+08:00",
  "fxLink": "https://www.qweather.com/weather/beijing-101010100.html",
  "daily": [
    {
      "fxDate": "2026-04-23",
      "sunrise": "05:30",
      "sunset": "19:15",
      "moonrise": "20:30",
      "moonset": "06:45",
      "moonPhase": "上弦月",
      "moonPhaseIcon": "802",
      "tempMax": "28",
      "tempMin": "16",
      "iconDay": "100",
      "textDay": "晴",
      "iconNight": "150",
      "textNight": "晴",
      "wind360Day": "90",
      "windDirDay": "东风",
      "windScaleDay": "2",
      "windSpeedDay": "12",
      "wind360Night": "90",
      "windDirNight": "东风",
      "windScaleNight": "1",
      "windSpeedNight": "8",
      "humidity": "60",
      "precip": "0.0",
      "pressure": "1005",
      "vis": "20",
      "cloud": "15",
      "uvIndex": "7"
    }
  ]
}
```

**关键字段说明:**
- `sunrise`: **日出时间**
- `sunset`: **日落时间**
- `uvIndex`: **紫外线指数**
- `precip`: 降水量 (mm)

---

## 5. 空气质量

```
GET /api/v1/aqi/now?location=116.41,39.92&lang=zh
```

**Response 200:**
```json
{
  "code": "200",
  "updateTime": "2026-04-23T14:30+08:00",
  "fxLink": "https://www.qweather.com/air/beijing-101010100.html",
  "now": {
    "pubTime": "2026-04-23T14:00+08:00",
    "aqi": "85",
    "level": "2",
    "category": "良",
    "primary": "PM2.5",
    "pm10": "78",
    "pm2p5": "55",
    "no2": "42",
    "so2": "8",
    "co": "0.6",
    "o3": "95"
  },
  "station": [
    {
      "pubTime": "2026-04-23T14:00+08:00",
      "name": "万寿西宫",
      "id": "CNA1001",
      "aqi": "88",
      "level": "2",
      "category": "良",
      "primary": "PM2.5",
      "pm10": "80",
      "pm2p5": "58",
      "no2": "45",
      "so2": "9",
      "co": "0.7",
      "o3": "92"
    }
  ]
}
```

**关键字段说明:**
- `aqi`: **AQI 指数**
- `category`: 空气质量等级
- `pm2p5`: PM2.5 浓度
- `pm10`: PM10 浓度

---

## 6. 生活指数

```
GET /api/v1/indices?location=116.41,39.92&type=0&lang=zh
```

**Query Parameters:**
- `type`: 指数类型
  - `0`: 全部指数
  - `1`: **运动指数**
  - `3`: **穿衣指数**
  - `5`: **紫外线指数**

**Response 200:**
```json
{
  "code": "200",
  "updateTime": "2026-04-23T14:30+08:00",
  "fxLink": "https://www.qweather.com/indices/beijing-101010100.html",
  "daily": [
    {
      "date": "2026-04-23",
      "type": "3",
      "name": "穿衣指数",
      "level": "2",
      "category": "舒适",
      "text": "建议着长袖T恤、衬衫加单裤等服装。年老体弱者宜着针织长袖衬衫、马甲和长裤。"
    },
    {
      "date": "2026-04-23",
      "type": "1",
      "name": "运动指数",
      "level": "1",
      "category": "适宜",
      "text": "天气较好，赶快投身大自然参与户外运动，尽情感受运动的快乐吧。"
    },
    {
      "date": "2026-04-23",
      "type": "5",
      "name": "紫外线指数",
      "level": "3",
      "category": "中等",
      "text": "属中等强度紫外线辐射天气，外出时建议涂擦SPF高于15、PA+的防晒护肤品，戴帽子、太阳镜。"
    }
  ]
}
```

**常用指数类型:**
- `1`: 运动指数
- `2`: 洗车指数
- `3`: **穿衣指数**
- `5`: **紫外线指数**
- `8`: 舒适度指数
- `9`: 感冒指数

---

## 7. 城市搜索

```
GET /api/v1/city/search?location=beijing&lang=en
```

**Query Parameters:**
- `location` (必填): 城市名称（支持中英文、拼音）
- `lang` (可选): 语言，默认 `zh`

**Response 200:**
```json
{
  "code": "200",
  "location": [
    {
      "name": "Beijing",
      "id": "101010100",
      "lat": "39.90498",
      "lon": "116.40528",
      "adm2": "Beijing",
      "adm1": "Beijing",
      "country": "China",
      "tz": "Asia/Shanghai",
      "utcOffset": "+08:00",
      "isDst": "0",
      "type": "city",
      "rank": "10",
      "fxLink": "https://www.qweather.com/weather/beijing-101010100.html"
    }
  ]
}
```

**关键字段说明:**
- `name`: 城市名称
- `lat`: 纬度
- `lon`: 经度
- `adm1`: 一级行政区（省/州）
- `adm2`: 二级行政区（市）
- `country`: 国家

**使用场景:**
前端可以：
1. 搜索城市获取经纬度
2. 缓存多个城市信息
3. 用 `lat,lon` 调用天气 API

---

## 数据字段映射表

| 前端需求 | API 端点 | 字段路径 |
|---------|---------|---------|
| 降水概率 | `/weather/hourly` | `hourly[].pop` |
| 降水量 | `/weather/now` | `now.precip` |
| 风速 | `/weather/now` | `now.windSpeed` |
| 日出日落 | `/weather/daily` | `daily[].sunrise`, `daily[].sunset` |
| 紫外线指数 | `/weather/daily` | `daily[].uvIndex` |
| 能见度 | `/weather/now` | `now.vis` |
| 气压 | `/weather/now` | `now.pressure` |
| 湿度 | `/weather/now` | `now.humidity` |
| AQI | `/aqi/now` | `now.aqi` |
| 穿衣指数 | `/indices?type=3` | `daily[].text` |
| 紫外线指数 | `/indices?type=5` | `daily[].text` |
| 运动指数 | `/indices?type=1` | `daily[].text` |

---

## 错误响应

**400 Bad Request:**
```json
{
  "detail": "X-Device-ID header is required"
}
```

**404 Not Found:**
```json
{
  "detail": "No location found for this device"
}
```

**422 Unprocessable Entity:**
```json
{
  "detail": "Invalid location format"
}
```

**502 Bad Gateway:**
```json
{
  "detail": "Upstream QWeather API error"
}
```
