# Aura Backend 后端架构文档

本文档记录当前仓库的后端实现细节，面向后续功能扩展。内容只基于仓库中已有代码和配置，不描述尚未实现的服务层、仓储层、认证体系、缓存、迁移、CI 或可观测性平台。

## 1. Repository overview

Aura Backend 是一个基于 FastAPI 的天气和空气质量后端服务。当前实现的核心职责有两类：

1. 作为 QWeather API 的代理服务，对前端暴露天气、空气质量、生活指数、城市搜索接口。
2. 在本地 SQLite 数据库中按设备 ID 保存和读取用户位置。

入口应用定义在 `app/main.py`。服务启动时初始化 SQLite 表，创建共享的 `httpx.AsyncClient`，创建 `JWTManager`，再把 `QWeatherClient` 放到 `app.state.qweather_client` 中供各路由使用。

主要技术栈来自 `requirements.txt`：

- `fastapi`，HTTP API 框架。
- `uvicorn[standard]`，ASGI 运行时。
- `httpx`，异步访问 QWeather 上游 API。
- `aiosqlite`，异步访问 SQLite。
- `pyjwt[crypto]`，生成 QWeather 所需 EdDSA JWT。
- `pydantic-settings`，从环境变量和 `.env` 加载配置。

公开 API 说明另见 `API.md`。本文档侧重代码级结构和扩展方式。

## 2. Source tree

当前后端核心文件如下：

```text
aura-backend/
  app/
    main.py                  FastAPI 应用入口、生命周期、CORS、中间件、路由挂载
    config.py                Settings 配置类和 settings 单例
    database.py              SQLite 初始化和请求级数据库连接依赖
    dependencies.py          通用 FastAPI 依赖，目前提供 X-Device-ID 读取
    routers/
      user.py                本地设备位置保存和查询接口
      weather.py             QWeather 天气接口代理
      aqi.py                 QWeather 空气质量接口代理
      indices.py             QWeather 生活指数接口代理
      city.py                QWeather 城市搜索接口代理
    qweather/
      client.py              QWeatherClient，上游 HTTP 请求封装
      jwt_manager.py         JWTManager，QWeather JWT 生成和复用
  API.md                     对外 API 文档
  README.md                  项目简介和快速启动
  requirements.txt           Python 依赖
  Dockerfile                 容器镜像构建
  docker-compose.yml         docker compose 服务、环境变量、卷挂载
  .env.example               环境变量示例，不包含真实密钥
  test.sh                    curl 烟测脚本
```

`doc/backend-architecture.md` 是本文档。当前仓库根目录存在 `.env`，但架构文档不依赖也不读取真实环境变量或密钥。

## 3. Runtime bootstrap/lifespan

### 3.1 FastAPI 应用创建

`app/main.py` 中创建应用：

```python
app = FastAPI(title="Aura Weather API", version="1.0.0", lifespan=lifespan)
```

应用名称为 `Aura Weather API`，版本为 `1.0.0`。生命周期函数是同文件中的 `lifespan(app: FastAPI)`。

### 3.2 lifespan 启动流程

`app/main.py` 的 `lifespan` 按以下顺序执行：

1. 调用 `await init_db()`。
2. 创建 `httpx.AsyncClient(timeout=30.0)`。
3. 创建 `JWTManager()`。
4. 创建 `QWeatherClient(http_client, jwt_manager)`。
5. 写入 `app.state.qweather_client`。
6. `yield` 后进入运行期。
7. 应用关闭时调用 `await http_client.aclose()`。

对应代码对象：

- `app.database.init_db`
- `httpx.AsyncClient`
- `app.qweather.jwt_manager.JWTManager`
- `app.qweather.client.QWeatherClient`
- `app.state.qweather_client`

这意味着所有 QWeather 路由复用同一个异步 HTTP 客户端和同一个 JWT 管理器。JWT 私钥读取发生在 `JWTManager.__init__()`，因此私钥路径不可用会导致应用启动失败。

### 3.3 中间件和基础路由

`app/main.py` 添加了两个横切能力：

- `CORSMiddleware`
  - `allow_origins=["*"]`
  - `allow_credentials=True`
  - `allow_methods=["*"]`
  - `allow_headers=["*"]`
- HTTP 中间件 `log_requests(request, call_next)`
  - 使用 `time.perf_counter()` 计算耗时。
  - 使用 `logging.getLogger("aura")`。
  - 日志格式参数为 `method path status elapsed`。

健康检查：

- `GET /health`
- 函数名：`health`
- 返回：`{"status": "ok"}`

## 4. Request flow

### 4.1 QWeather 代理请求流程

天气、空气质量、生活指数、城市搜索请求的通用路径如下：

```text
HTTP request
  -> FastAPI router handler
  -> 读取 query 参数
  -> 可选 location 格式校验
  -> request.app.state.qweather_client
  -> QWeatherClient 对应方法
  -> QWeatherClient._request(path, params)
  -> JWTManager.get_token()
  -> httpx.AsyncClient.get("https://{api_host}{path}", params=params, Authorization Bearer token)
  -> resp.raise_for_status()
  -> resp.json()
  -> 原样返回给调用方
```

相关实现：

- `app/routers/weather.py`：`weather_now`、`weather_hourly`、`weather_daily`。
- `app/routers/aqi.py`：`aqi_now`。
- `app/routers/indices.py`：`indices`。
- `app/routers/city.py`：`city_search`。
- `app/qweather/client.py`：`QWeatherClient._request` 和各业务方法。

当前没有对 QWeather 返回体做转换或裁剪。`QWeatherClient._request()` 返回 `resp.json()`，路由函数直接把该 dict 返回给客户端。

### 4.2 本地位置请求流程

设备位置保存和查询使用本地 SQLite：

```text
HTTP request
  -> app.routers.user 路由
  -> Depends(get_device_id) 从 X-Device-ID 请求头读取设备 ID
  -> Depends(get_db) 打开 aiosqlite 连接
  -> 执行 SQL
  -> commit 或 fetchone
  -> 返回 JSON 或抛出 HTTPException
```

相关实现：

- `app.dependencies.get_device_id`
- `app.database.get_db`
- `app.routers.user.save_location`
- `app.routers.user.get_location`

## 5. Routers/API surface

路由统一在 `app/main.py` 挂载：

```python
app.include_router(user.router, prefix="/api/v1/user", tags=["user"])
app.include_router(weather.router, prefix="/api/v1/weather", tags=["weather"])
app.include_router(aqi.router, prefix="/api/v1/aqi", tags=["aqi"])
app.include_router(indices.router, prefix="/api/v1/indices", tags=["indices"])
app.include_router(city.router, prefix="/api/v1/city", tags=["city"])
```

### 5.1 User router

文件：`app/routers/user.py`

Pydantic 模型：

- `LocationInput`
  - `longitude: float = Field(..., ge=-180, le=180)`
  - `latitude: float = Field(..., ge=-90, le=90)`
  - `city_name: str | None = None`
- `LocationResponse`
  - `device_id: str`
  - `longitude: float`
  - `latitude: float`
  - `city_name: str | None`
  - `updated_at: str`

接口：

| Method | Path | Handler | 说明 |
| --- | --- | --- | --- |
| POST | `/api/v1/user/location` | `save_location` | 保存或覆盖当前设备位置 |
| GET | `/api/v1/user/location` | `get_location` | 查询当前设备位置 |

`save_location` 依赖 `X-Device-ID` 请求头和数据库连接。SQL 使用 `INSERT OR REPLACE INTO user_locations`，写入字段为 `device_id`、`longitude`、`latitude`、`city_name`、`updated_at`，其中 `updated_at` 使用 SQLite 的 `datetime('now')`。

`get_location` 按 `device_id` 查询。如果没有记录，抛出：

```python
HTTPException(status_code=404, detail="No location found for this device")
```

### 5.2 Weather router

文件：`app/routers/weather.py`

接口：

| Method | Path | Handler | QWeatherClient 方法 | QWeather path |
| --- | --- | --- | --- | --- |
| GET | `/api/v1/weather/now` | `weather_now` | `weather_now` | `/v7/weather/now` |
| GET | `/api/v1/weather/hourly` | `weather_hourly` | `weather_hourly` | `/v7/weather/24h` |
| GET | `/api/v1/weather/daily` | `weather_daily` | `weather_daily` | `/v7/weather/10d` |

查询参数：

- `location: str`，格式期望为 `longitude,latitude`。
- `lang: str = "zh"`。
- `unit: Literal["m", "i"] = "m"`。

位置校验函数：`_validate_location(location: str)`。它通过 `location.split(',')` 拆出 `lon` 和 `lat`，再分别执行 `float(lon)` 和 `float(lat)`。格式错误时抛出 422。

### 5.3 AQI router

文件：`app/routers/aqi.py`

接口：

| Method | Path | Handler | QWeatherClient 方法 | QWeather path |
| --- | --- | --- | --- | --- |
| GET | `/api/v1/aqi/now` | `aqi_now` | `aqi_now` | `/airquality/v1/current/{lat}/{lon}` |

查询参数：

- `location: str`，输入格式仍是 `longitude,latitude`。
- `lang: str = "zh"`。

实现细节：`aqi_now` 先执行 `lon, lat = location.split(',')`，调用客户端时改为 `client.aqi_now(float(lat), float(lon), lang)`。`QWeatherClient.aqi_now` 的签名是 `aqi_now(self, lat: float, lon: float, lang: str = "zh")`，并把经纬度写入 path。

### 5.4 Indices router

文件：`app/routers/indices.py`

接口：

| Method | Path | Handler | QWeatherClient 方法 | QWeather path |
| --- | --- | --- | --- | --- |
| GET | `/api/v1/indices` | `indices` | `indices` | `/v7/indices/1d` |

注意：路由装饰器是 `@router.get("")`，结合 `app/main.py` 的 prefix 后，对外路径为 `/api/v1/indices`。

查询参数：

- `location: str`，格式期望为 `longitude,latitude`。
- `type: str = "0"`。
- `lang: str = "zh"`。

位置校验函数同文件内的 `_validate_location(location: str)`。

### 5.5 City router

文件：`app/routers/city.py`

接口：

| Method | Path | Handler | QWeatherClient 方法 | QWeather path |
| --- | --- | --- | --- | --- |
| GET | `/api/v1/city/search` | `city_search` | `city_search` | `/v2/city/lookup` |

查询参数：

- `location: str`，传给 QWeather 城市查询接口。
- `lang: str = "zh"`。

当前 `city_search` 不做本地 location 格式校验，直接把参数传给 QWeather。

## 6. QWeather integration

文件：`app/qweather/client.py`

核心类：`QWeatherClient`

构造函数：

```python
def __init__(self, http_client: httpx.AsyncClient, jwt_manager: JWTManager):
    self.http = http_client
    self.jwt_mgr = jwt_manager
    self.api_host = settings.qweather_api_host
```

`api_host` 来自 `app.config.settings.qweather_api_host`。请求 URL 在 `_request` 中拼接：

```python
f"https://{self.api_host}{path}"
```

`_request(path: str, params: dict = None) -> dict` 的职责：

1. `token = await self.jwt_mgr.get_token()`。
2. 使用共享的 `httpx.AsyncClient` 发送 GET 请求。
3. 添加请求头 `Authorization: Bearer {token}`。
4. 调用 `resp.raise_for_status()`。
5. 返回 `resp.json()`。

业务方法和上游映射：

| Method | Params | Upstream path | Upstream params |
| --- | --- | --- | --- |
| `weather_now` | `location`, `lang`, `unit` | `/v7/weather/now` | `location`, `lang`, `unit` |
| `weather_hourly` | `location`, `lang`, `unit` | `/v7/weather/24h` | `location`, `lang`, `unit` |
| `weather_daily` | `location`, `lang`, `unit` | `/v7/weather/10d` | `location`, `lang`, `unit` |
| `aqi_now` | `lat`, `lon`, `lang` | `/airquality/v1/current/{lat}/{lon}` | `lang` |
| `indices` | `location`, `type`, `lang` | `/v7/indices/1d` | `location`, `type`, `lang` |
| `city_search` | `location`, `lang` | `/v2/city/lookup` | `location`, `lang` |

当前实现只捕获 `httpx.HTTPStatusError` 并映射为 502。网络连接错误、超时等其他 `httpx` 异常没有在路由层单独处理。

## 7. JWT token lifecycle

文件：`app/qweather/jwt_manager.py`

核心类：`JWTManager`

### 7.1 初始化

`JWTManager.__init__()` 初始化字段：

- `self._token = None`
- `self._expires_at = 0`
- `self._lock = asyncio.Lock()`
- 从 `settings.qweather_private_key_path` 读取私钥文本到 `self._private_key`

真实私钥文件由部署环境提供。`docker-compose.yml` 把宿主机 `./keys` 以只读方式挂载到容器内 `/app/keys`。

### 7.2 token 复用和刷新

`get_token(self) -> str` 使用异步锁保护 token 生成：

```python
async with self._lock:
    if time.time() > self._expires_at - 60:
        self._generate_token()
    return self._token
```

刷新条件是当前时间超过过期时间前 60 秒。这样可以在 token 接近过期时提前生成新 token。

### 7.3 token 内容

`_generate_token(self)` 中：

- `now = int(time.time())`
- payload
  - `iat = now - 30`
  - `exp = now + 900`
  - `sub = settings.qweather_sub`
- headers
  - `alg = "EdDSA"`
  - `kid = settings.qweather_kid`
- 编码调用
  - `jwt.encode(payload, self._private_key, algorithm="EdDSA", headers=headers)`
- 本地过期时间
  - `self._expires_at = now + 900`

因此单个 token 的目标有效期为 900 秒，本地会在过期前约 60 秒刷新。

## 8. Persistence/data model

文件：`app/database.py`

配置项：`settings.database_path`，默认值是 `/app/data/aura.db`。

### 8.1 初始化

`init_db()` 在应用 lifespan 启动时执行。它通过 `aiosqlite.connect(settings.database_path)` 打开数据库，并执行：

```sql
CREATE TABLE IF NOT EXISTS user_locations (
    device_id  TEXT PRIMARY KEY,
    longitude  REAL NOT NULL,
    latitude   REAL NOT NULL,
    city_name  TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
)
```

执行后调用 `await db.commit()`。

### 8.2 请求级连接

`get_db()` 是 FastAPI 依赖：

```python
async with aiosqlite.connect(settings.database_path) as db:
    db.row_factory = aiosqlite.Row
    yield db
```

每次依赖调用都会打开一个连接，并把 `row_factory` 设置为 `aiosqlite.Row`，因此 `get_location` 可以通过 `row["device_id"]` 读取字段。

### 8.3 当前数据表语义

表：`user_locations`

| Column | Type | Constraint | 说明 |
| --- | --- | --- | --- |
| `device_id` | `TEXT` | `PRIMARY KEY` | 来自请求头 `X-Device-ID` |
| `longitude` | `REAL` | `NOT NULL` | 经度 |
| `latitude` | `REAL` | `NOT NULL` | 纬度 |
| `city_name` | `TEXT` | nullable | 可选城市名 |
| `updated_at` | `TEXT` | `NOT NULL DEFAULT datetime('now')` | 更新时间 |

`save_location` 使用 `INSERT OR REPLACE`，所以同一个 `device_id` 只保留一条最新位置记录。

当前仓库没有数据库迁移工具。表结构变更需要同步修改 `init_db()`，并考虑已有 SQLite 数据的兼容处理。

## 9. Configuration/deployment

### 9.1 Settings

文件：`app/config.py`

`Settings(BaseSettings)` 字段：

| Field | Default | 说明 |
| --- | --- | --- |
| `port` | `8000` | 应用端口配置，compose 端口映射使用 `${PORT:-8000}` |
| `qweather_api_host` | required | QWeather API host |
| `qweather_kid` | required | JWT header `kid` |
| `qweather_sub` | required | JWT payload `sub` |
| `qweather_private_key_path` | required | Ed25519 私钥文件路径 |
| `database_path` | `/app/data/aura.db` | SQLite 数据库文件路径 |

内部配置：

```python
class Config:
    env_file = ".env"
    case_sensitive = False
```

`settings = Settings()` 在模块导入时实例化。缺少必填配置会在导入配置模块时触发 Pydantic settings 校验错误。

### 9.2 .env.example

`.env.example` 展示了需要配置的环境变量，包括：

- `PORT=8000`
- `QWEATHER_API_HOST`
- `QWEATHER_KID`
- `QWEATHER_SUB`
- `QWEATHER_PRIVATE_KEY_PATH=/app/keys/ed25519-private.pem`
- `DATABASE_PATH=/app/data/aura.db`

不要把真实 `.env` 或私钥内容写入文档、代码或提交记录。

### 9.3 Dockerfile

`Dockerfile` 使用 `python:3.12-slim`：

1. `WORKDIR /app`
2. 复制 `requirements.txt`
3. `pip install --no-cache-dir -r requirements.txt`
4. 复制 `app/` 到镜像内 `./app/`
5. `EXPOSE 8000`
6. 启动命令：`uvicorn app.main:app --host 0.0.0.0 --port 8000`

注意：启动命令中的容器内端口固定为 8000。`Settings.port` 当前没有被 `Dockerfile` 的 uvicorn 命令读取。

### 9.4 docker-compose.yml

服务名：`aura-backend`

关键配置：

- `build: .`
- `ports: ${PORT:-8000}:8000`
- `env_file: .env`
- `volumes`
  - `db-data:/app/data`
  - `./keys:/app/keys:ro`
- `restart: unless-stopped`

数据卷 `db-data` 用于持久化 SQLite 数据库。私钥目录以只读方式挂载。

## 10. Error handling/logging/cross-cutting concerns

### 10.1 错误处理

当前显式错误处理集中在路由层：

- 位置格式错误：
  - `app/routers/weather.py::_validate_location`
  - `app/routers/indices.py::_validate_location`
  - `app/routers/aqi.py::aqi_now` 的 `ValueError` 分支
  - 状态码：422
  - detail：`Invalid location format, expected 'longitude,latitude'`
- QWeather HTTP 状态错误：
  - 捕获 `httpx.HTTPStatusError`
  - 状态码：502
  - detail：`Upstream QWeather API error: {status_code}`
- 用户位置不存在：
  - `app/routers/user.py::get_location`
  - 状态码：404
  - detail：`No location found for this device`
- 缺少 `X-Device-ID`：
  - `app.dependencies.get_device_id` 使用 `Header(..., alias="X-Device-ID")`
  - 由 FastAPI 自动返回请求校验错误

当前没有全局异常处理器。除上面列出的显式处理外，其他异常按 FastAPI 和 Starlette 默认行为处理。

### 10.2 日志

`app/main.py` 定义：

```python
logger = logging.getLogger("aura")
```

中间件 `log_requests` 对每个请求记录：

- HTTP method
- URL path
- response status code
- elapsed seconds，保留在格式化字符串 `%.3fs` 中

当前代码没有显式配置日志 level、handler 或结构化日志输出。

### 10.3 CORS

`CORSMiddleware` 当前允许所有来源、方法、请求头，并允许 credentials。这适合开发和简单前端接入，但生产环境是否需要收窄来源要按部署要求评估。

### 10.4 认证和设备标识

当前没有用户认证系统。`X-Device-ID` 只是设备位置接口使用的请求头标识，由客户端提供，后端没有验证签名或归属关系。

QWeather 上游认证通过 `JWTManager` 生成 JWT，再由 `QWeatherClient._request` 加入 `Authorization` 请求头。

## 11. Extension guide

### 11.1 添加新的 QWeather-backed endpoint

当前没有服务层或仓储层。新增 QWeather 代理接口时，按现有结构直接扩展 `QWeatherClient` 和对应 router。

推荐步骤：

1. 在 `app/qweather/client.py` 的 `QWeatherClient` 中添加一个方法。
   - 方法内部调用 `await self._request(path, params)`。
   - path 和 params 按 QWeather 官方接口定义填写。
   - 如果上游 path 需要经纬度路径参数，参考 `aqi_now`。
2. 选择或新增一个 router 文件。
   - 天气类接口可放在 `app/routers/weather.py`。
   - 新业务域可以新增 `app/routers/<name>.py`。
3. 在 router handler 中读取 query 参数。
   - 坐标字符串如果沿用现有约定，应使用 `longitude,latitude`。
   - 需要本地格式校验时可参考 `weather.py::_validate_location` 或 `indices.py::_validate_location`。
4. 通过 `request.app.state.qweather_client` 获取客户端。
5. 捕获 `httpx.HTTPStatusError` 并按当前风格转换为 502。
6. 如果新增 router 文件，在 `app/main.py` 中导入并 `app.include_router(...)`。
7. 更新公开 API 文档或调用说明。本文任务没有修改 `API.md`，后续实际开发时应同步维护。

示例形态，展示结构，不代表当前已有接口：

```python
# app/qweather/client.py
async def some_feature(self, location: str, lang: str = "zh") -> dict:
    return await self._request("/some/qweather/path", {"location": location, "lang": lang})
```

```python
# app/routers/some_feature.py
@router.get("/example")
async def example(location: str, lang: str = "zh", request: Request = None):
    _validate_location(location)
    try:
        client = request.app.state.qweather_client
        return await client.some_feature(location, lang)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Upstream QWeather API error: {e.response.status_code}")
```

扩展时避免声称存在自动重试、缓存、熔断或响应规范化，除非代码中实际实现。

### 11.2 添加新的本地持久化功能

当前本地持久化只有 SQLite 和 `aiosqlite`，没有 ORM、repository 层或迁移框架。新增本地持久化能力时，应贴合现有模式。

推荐步骤：

1. 在 `app/database.py::init_db()` 中追加 `CREATE TABLE IF NOT EXISTS ...`。
2. 在需要访问数据库的 router handler 中声明依赖：
   - `db: aiosqlite.Connection = Depends(get_db)`
3. 如需设备级数据，复用：
   - `device_id: str = Depends(get_device_id)`
4. 使用参数化 SQL，保持 `?` 占位符风格，避免拼接用户输入。
5. 写操作后调用 `await db.commit()`。
6. 读操作如果需要按列名访问，`get_db()` 已设置 `db.row_factory = aiosqlite.Row`。
7. 为请求和响应定义 Pydantic 模型，参考 `LocationInput` 和 `LocationResponse`。
8. 明确不存在记录时返回的 HTTP 状态码和 detail，参考 `get_location` 的 404。

如果新增表结构需要兼容已有数据，当前仓库没有迁移机制。可以在 `init_db()` 中谨慎加入兼容 SQL，但需要单独评估重复执行的安全性。

## 12. Testing/verification guidance

当前仓库可见的验证方式包括：

- FastAPI 自动生成的 OpenAPI 页面，运行服务后访问 `/docs`。
- `test.sh`，基于 curl 的烟测脚本。
- README 中列出的 curl 示例。

`test.sh` 覆盖方向包括：

- 保存位置。
- 获取位置。
- 天气 now、hourly、daily。
- AQI now。
- 生活指数。
- 缺少设备 ID。
- 不存在设备位置。
- 城市搜索中文和英文。

运行验证前需要确保：

1. `.env` 已配置 QWeather host、kid、sub、私钥路径、数据库路径等。
2. Ed25519 私钥文件存在于部署配置指向的位置。
3. 服务已启动，例如使用 `docker compose up --build`。
4. SQLite 数据目录可写，compose 场景下由 `db-data:/app/data` 提供。

本文档创建过程不包含实际烟测或上游 API 调用结果，因此不记录任何通过或失败结论。

## 13. Source reference map

按主题快速定位源码：

| 主题 | 文件 | 关键对象 |
| --- | --- | --- |
| 应用入口 | `app/main.py` | `app`, `lifespan`, `health`, `log_requests` |
| CORS | `app/main.py` | `CORSMiddleware` 配置 |
| 路由挂载 | `app/main.py` | `app.include_router(...)` |
| 配置 | `app/config.py` | `Settings`, `settings` |
| 数据库初始化 | `app/database.py` | `init_db` |
| 数据库依赖 | `app/database.py` | `get_db` |
| 设备 ID 依赖 | `app/dependencies.py` | `get_device_id` |
| 位置保存 | `app/routers/user.py` | `LocationInput`, `save_location` |
| 位置查询 | `app/routers/user.py` | `LocationResponse`, `get_location` |
| 天气代理 | `app/routers/weather.py` | `weather_now`, `weather_hourly`, `weather_daily`, `_validate_location` |
| 空气质量代理 | `app/routers/aqi.py` | `aqi_now` |
| 生活指数代理 | `app/routers/indices.py` | `indices`, `_validate_location` |
| 城市搜索代理 | `app/routers/city.py` | `city_search` |
| QWeather HTTP 客户端 | `app/qweather/client.py` | `QWeatherClient`, `_request` |
| QWeather JWT | `app/qweather/jwt_manager.py` | `JWTManager`, `get_token`, `_generate_token` |
| 容器镜像 | `Dockerfile` | `uvicorn app.main:app --host 0.0.0.0 --port 8000` |
| Compose 部署 | `docker-compose.yml` | `aura-backend`, `db-data`, `./keys:/app/keys:ro` |
| 环境变量示例 | `.env.example` | `QWEATHER_API_HOST`, `QWEATHER_KID`, `QWEATHER_SUB`, `QWEATHER_PRIVATE_KEY_PATH`, `DATABASE_PATH` |
| 烟测脚本 | `test.sh` | curl 请求集合 |
