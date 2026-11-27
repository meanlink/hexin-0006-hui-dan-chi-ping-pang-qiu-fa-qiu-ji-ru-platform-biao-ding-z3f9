# 回弹尺 · 乒乓球发球机入台标定

望江乒训站的八人班组要给不同训练组设置固定落点。之前教练把转速和仰角记在胶带上，换机位后参数容易沿用错，失球常被从验收本漏记，换班后也找不到已复测的参数。系统从参考扫档找入台档位，保留每颗复测球并锁定有效预设，接手教练可以复查机位、转速、俯仰和培训班组。球台及机位限制属于模拟场馆，示例落点为合成测量。

## 启动

```sh
cp .env.example .env
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose exec -T backend python -m scripts.seed_demo
```

- 工作台 [localhost:18345](http://localhost:18345)，API [localhost:19345/docs](http://localhost:19345/docs)，MySQL 映射端口 17845。
- 本地修改由 `docker compose up -d --build` 重建。使用 `docker compose logs -f backend worker` 查看任务日志。
- `.env.example` 列出三个端口、Compose 名称、数据库密码、JWT 密钥和启动种子开关。独立环境须换默认凭据。

| 工作席 | 邮箱 | 操作 |
|---|---|---|
| 查看 | viewer@demo.test | 阅读目标、扫档、预设和交接 |
| 操作 | operator@demo.test | 搜索档位、记重复球、登记交接 |
| 负责人 | admin@demo.test | 操作席功能与锁定、退役预设 |

三席演示密码均为 `Demo2026!`。

## 晚间训练交接

1. 17:05 在球台目标板选择 `BS-NEAR 中路控短`，该区距网 48–89 cm，横向 −30–30 cm。
2. 17:10 在发球落点簿核对 150 组、每组两颗的参考扫档。
3. 17:15 在档位配球为「周三青训组」选择中轨、平球，搜索模型建议轮速和俯仰角。
4. 17:20 实测前尝试锁定，系统要求先登记 30 分钟内的三次重复球。
5. 17:23 实测 65/0、66/1、67/42 cm。后者出界，锁定拒绝，草稿给负责人退役。
6. 17:30 重新搜索，登记 66/−2、67.5/1、68/2 cm 三次合格落点，由负责人锁定。
7. 17:35 在教练交接登记「球馆 周教练」，核对训练组、场区、档位与锁定状态。

## 模型与业务约束

随机森林用轮速、俯仰角、机位独热编码和旋转标记预测二维落点。校准组按扫档编号整体拆分，留出 25% 单独计算两个轴的绝对误差。固定训练种子与输入记录后结果可复现。少于 20 组校准档位会阻止拟合。预测时枚举整数控制组合，剔除机位限位、超速和无法到达目标的参数，选择预测落点距离目标中心最近的档位。负责人锁定仍需检查近 30 分钟至少三球、全部在区内且间距不超 14 cm。同组同区只有一个生效预设。

## 录错扫档：整组撤出、失效重算与用档追溯

- 负责人在「发球落点簿」的“参考扫档组”表格里按组号搜索，点「撤出训练」即可把整组（每组两颗球）移出训练集；这是软标记（`sweep_withdrawals`），`feed_observations` 的原始落点保留，表格与 `GET /sweeps/{code}`、`GET /observations` 仍可查到，误撤可用「恢复入训」还原。
- 撤出后新的荐档只拟合未撤出的扫档，并把该档实际入模的组号写入 `profile_sweeps`；`GET /profiles/{code}`（`sweeps`/`used_sweeps` 字段）与 `GET /profiles/{code}/sweeps` 可查“实际用过的扫档”，档位配球单和教练交接单也会列出。
- 撤出会把所有尚未交接交付的 `draft`/`locked` 荐档置为失效（`state='stale'`、`stale=1`、`invalidated_at`、`stale_reason`），失效档不能再登记重复球、锁定或交接，页面提示重新搜索；已交接（`handed`）与已退役档保留。
- 在训扫档不足 20 组时，落点簿显示“缺样”告警，荐档任务以 `code='insufficient_samples'` 失败并返回含“缺样”的中文错误。
- 搜索接口 `POST /zones/{code}/suggest` 支持请求体字段 `request_key`/`idempotency_key`/`client_request_id`、请求头 `Idempotency-Key`，或请求体 `code`/`profile_code` 自带草稿码；同一请求键/草稿码的重试与 Worker 中断恢复（启动时把 `processing` 任务放回 `pending`）都会接回原任务与原草稿，绝不重复生成草稿。`POST /jobs/{id}/retry` 可用原消息重投同一任务。

主要兼容入口：`GET /sweeps`、`GET /observations/sweeps`、`POST /sweeps/{code}/withdraw`（另有 `/observations/...`、`/reference/...`、`DELETE /sweeps/{code}`、`PATCH /sweeps/{code}` 等等价别名）。


| 内容 | 位置 |
|---|---|
| FastAPI、会话与角色鉴权、请求审计 | `backend/domain.py`、`backend/infra/` |
| 目标区、扫档落点与标定预设 | `backend/migrations/10_bounce.sql` |
| 回归、机位限位、复测规则与交接事务 | `backend/bounce/` |
| Redis worker、演示种子入口 | `backend/worker.py`、`backend/scripts/seed_demo.py` |
| Nginx、原生 HTML/CSS/JS 球台图与四页 | `frontend/` |

枚举定义在 `backend/bounce/constants.py`、SQL 约束及 `frontend/counter.js`，角色枚举见 `backend/infra/roles.py`、`frontend/session.js`。Docker 栈含前端、API、worker、MySQL 与 Redis，后端和 worker 共用命名产物卷。许可为 MIT，见 `LICENSE`。
