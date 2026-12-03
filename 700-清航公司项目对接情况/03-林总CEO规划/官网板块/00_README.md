# 官网「物理 AI 引擎」板块 · 交付说明

> 交付日期：2026-11-06 ｜ 负责人：刘国亮 ｜ 状态：待评审

## 文件清单

| 文件 | 用途 | 给谁 |
|---|---|---|
| `FEMAI官网_物理AI引擎板块_文案总案_v1.0.md` | 策略、信息架构、8 个页面的全量文案、FAQ、术语、口径红线 | 市场、产品、前端、法务 |
| `FEMAI官网_AI可发现性实施规范_v1.0.md` | 预渲染、robots、llms.txt、JSON-LD、监测与验收清单 | 前端、SEO、运维 |
| `llms.txt` | 可直接放到站点根目录的 AI 说明书 | 前端 |
| `physical-ai.html` | 板块首页的静态原型（含完整 JSON-LD，无 JS 也能读） | 设计、前端、评审 |

## 建议阅读顺序

1. 先看 `physical-ai.html`（双击用浏览器打开），建立整体感觉。
2. 再看文案总案 §0–§4，确认定位、结构、口径。
3. 再看 §6 的页面文案，按页评审。
4. 最后看实施规范，确认"AI 能不能抓到"。

## 上线前必须定的三件事

1. **产品名**：Loopaxis / AICube / Solid / LoopAxis 目前四套并存。本板块统一用"FEMAI 物理 AI 引擎"，产品名用 `{{PRODUCT_NAME}}` 占位，定稿后一次性替换。
2. **价格**：第二翼的三档订阅是否公开具体价格。默认不公开，只写档位。
3. **案例授权**：本松是否可具名；其他客户是否可露出 Logo 或项目描述。
4. **交付状态**：三条纵深分别标注"项目中交付 / 标准母本预约试用 / Demo 预约"，不要统一写成"已上线"。

## 实施顺序（不要颠倒）

```
P0  预渲染 / SSG：让正文进 HTML
P1  robots.txt + sitemap.xml + llms.txt
P2  JSON-LD：Organization / Service / FAQPage
P3  答案先行写法 + 问答块 + 内链
P4  第三方一致性 + 每月 AI 提及监测
```

## 自测命令

```bash
# 正文是否在 HTML 里
curl -sL https://www.femai.com/physical-ai | grep -o "能仿真，就能训练"

# robots.txt 是否是纯文本
curl -sI https://www.femai.com/robots.txt | grep -i content-type

# llms.txt 是否存在
curl -sL https://www.femai.com/llms.txt | head -5
```

## 备注

- 本板块的"验收目标"（≤5%、≤8%、<30 秒、2 角秒、0.05 μm）是项目门槛，不是公开实测成绩；上线文案不得改写为"已达到"。
- 公司创始人表述统一为"欧洲科学与艺术学院院士（EASA）"，不单独使用"院士"。
- 客户名、Logo、具体减重数字，未取得书面授权不得上线。
