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

| 内容 | 位置 |
|---|---|
| FastAPI、会话与角色鉴权、请求审计 | `backend/domain.py`、`backend/infra/` |
| 目标区、扫档落点与标定预设 | `backend/migrations/10_bounce.sql` |
| 回归、机位限位、复测规则与交接事务 | `backend/bounce/` |
| Redis worker、演示种子入口 | `backend/worker.py`、`backend/scripts/seed_demo.py` |
| Nginx、原生 HTML/CSS/JS 球台图与四页 | `frontend/` |

枚举定义在 `backend/bounce/constants.py`、SQL 约束及 `frontend/counter.js`，角色枚举见 `backend/infra/roles.py`、`frontend/session.js`。Docker 栈含前端、API、worker、MySQL 与 Redis，后端和 worker 共用命名产物卷。许可为 MIT，见 `LICENSE`。
