# Aura Backend

基于 FastAPI 的天气/AQI 后端服务，代理和风天气 API。

## 快速开始

1. 配置环境变量：
```bash
cp .env.example .env
# 编辑 .env，填入你的和风天气 API Host
```

2. 将 Ed25519 私钥放入 `keys/` 目录

3. 启动服务：
```bash
docker compose up --build
```

## API 文档

启动后访问 http://localhost:8000/docs 查看 OpenAPI 文档。

## 测试命令

```bash
# 保存位置
curl -X POST http://localhost:8000/api/v1/user/location \
  -H "X-Device-ID: test-uuid-001" \
  -H "Content-Type: application/json" \
  -d '{"longitude": 116.41, "latitude": 39.92, "city_name": "北京"}'

# 获取位置
curl http://localhost:8000/api/v1/user/location \
  -H "X-Device-ID: test-uuid-001"

# 实时天气
curl "http://localhost:8000/api/v1/weather/now?location=116.41,39.92"

# 空气质量
curl "http://localhost:8000/api/v1/aqi/now?location=116.41,39.92"

# 生活指数
curl "http://localhost:8000/api/v1/indices?location=116.41,39.92&type=0"
```
