#!/bin/bash

BASE_URL="http://localhost:8000"
DEVICE_ID="test-device-$(date +%s)"

echo "=== Aura Backend API 测试 ==="
echo "Device ID: $DEVICE_ID"
echo ""

echo "1. 测试保存位置"
curl -X POST "$BASE_URL/api/v1/user/location" \
  -H "X-Device-ID: $DEVICE_ID" \
  -H "Content-Type: application/json" \
  -d '{"longitude": 116.41, "latitude": 39.92, "city_name": "北京"}' \
  -w "\nStatus: %{http_code}\n\n"

echo "2. 测试获取位置"
curl "$BASE_URL/api/v1/user/location" \
  -H "X-Device-ID: $DEVICE_ID" \
  -w "\nStatus: %{http_code}\n\n"

echo "3. 测试实时天气"
curl "$BASE_URL/api/v1/weather/now?location=116.41,39.92" \
  -w "\nStatus: %{http_code}\n\n"

echo "4. 测试24小时预报"
curl "$BASE_URL/api/v1/weather/hourly?location=116.41,39.92" \
  -w "\nStatus: %{http_code}\n\n"

echo "5. 测试10天预报"
curl "$BASE_URL/api/v1/weather/daily?location=116.41,39.92" \
  -w "\nStatus: %{http_code}\n\n"

echo "6. 测试空气质量"
curl "$BASE_URL/api/v1/aqi/now?location=116.41,39.92" \
  -w "\nStatus: %{http_code}\n\n"

echo "7. 测试生活指数"
curl "$BASE_URL/api/v1/indices?location=116.41,39.92&type=0" \
  -w "\nStatus: %{http_code}\n\n"

echo "8. 测试缺少 Device ID"
curl "$BASE_URL/api/v1/user/location" \
  -w "\nStatus: %{http_code}\n\n"

echo "9. 测试不存在的设备"
curl "$BASE_URL/api/v1/user/location" \
  -H "X-Device-ID: nonexistent-device" \
  -w "\nStatus: %{http_code}\n\n"

echo "10. 测试城市搜索（中文）"
curl "$BASE_URL/api/v1/city/search?location=北京&lang=zh" \
  -w "\nStatus: %{http_code}\n\n"

echo "11. 测试城市搜索（英文）"
curl "$BASE_URL/api/v1/city/search?location=beijing&lang=en" \
  -w "\nStatus: %{http_code}\n\n"

echo "=== 测试完成 ==="
