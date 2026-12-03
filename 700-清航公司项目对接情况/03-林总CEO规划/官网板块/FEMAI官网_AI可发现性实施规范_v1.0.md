---
title: FEMAI 官网「物理 AI 引擎」板块 · AI 可发现性实施规范
version: 1.0
date: 2026-11-06
owner: 刘国亮
status: 待前端 / SEO 评审
---

# FEMAI 官网「物理 AI 引擎」板块 · AI 可发现性实施规范

> 目标不是"讨好搜索引擎"，而是让 **AI 在回答问题时，有东西可抓、有句子可引、有事实可核。**
> 文案见同目录《FEMAI官网_物理AI引擎板块_文案总案_v1.0.md》。

---

## 1. 诊断：当前官网对 AI 不可见

### 1.1 实测结果

| 检查项 | 结果 | 判断 |
|---|---|---|
| `https://www.femai.com/` 无 JS 抓取 | 只返回 `<title>飞迈科技 - 全自研物理AI引擎</title>` | 正文由 JS 渲染，爬虫拿不到 |
| `robots.txt` | 返回首页 HTML，不是纯文本 | 文件缺失或路由兜底 |
| `sitemap.xml` | 同上 | 未生成 |
| `llms.txt` | 同上 | 未提供 |
| 页面正文关键词 | 初始 HTML 中无"物理 AI 引擎""散热器""Zemax"等 | 无法被索引 |

### 1.2 后果

- Google / Bing / 百度只能索引标题，长尾词全部丢失。
- ChatGPT、Perplexity、豆包、Kimi 没有可引用的正文，回答里不会出现我们的技术细节。
- 销售发链接给客户，客户在 AI 里二次验证时，AI 说不出我们做什么。

### 1.3 修复顺序

```
P0  预渲染 / SSG，让正文进 HTML
P1  robots.txt + sitemap.xml + llms.txt
P2  结构化数据（Organization / Service / FAQPage）
P3  答案先行写法 + 问答块 + 内链
P4  第三方一致性与监测
```

> **不要先做 P3。** 正文不在 HTML 里，写得多好都抓不到。

---

## 2. 渲染与抓取（P0）

### 2.1 目标

每个页面在**禁用 JavaScript** 的情况下，仍能看到：H1、定义段、正文、表格、FAQ、内链。

### 2.2 实现方式（按现有技术栈选一）

| 方案 | 适合 | 说明 |
|---|---|---|
| SSG（推荐） | 内容型页面 | Next.js `generateStaticParams`、Nuxt `prerender`、Astro |
| SSR | 需要动态 | 服务端直出 HTML |
| 预渲染 | 现有 SPA 不改架构 | `puppeteer` / `prerender.io` / 自建渲染服务，按 UA 返回静态 HTML |
| 混合 | 官网是 SPA | 首页与内容页预渲染，交互部分再 hydration |

### 2.3 验收命令

```bash
# 1. 正文是否在 HTML 里
curl -sL https://www.femai.com/physical-ai | grep -o "能仿真，就能训练" | head -1

# 2. 模拟 GPTBot
curl -sL -A "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.2; +https://openai.com/gptbot" \
  https://www.femai.com/physical-ai | grep -o "物理 AI 引擎" | head -1

# 3. robots.txt 必须是纯文本
curl -sI https://www.femai.com/robots.txt | grep -i content-type

# 4. sitemap 必须能解析
curl -sL https://www.femai.com/sitemap.xml | head -20

# 5. llms.txt 必须能取到
curl -sL https://www.femai.com/llms.txt | head -20
```

### 2.4 常见坑

- **Cloudflare / WAF 拦截 AI bot**：在防火墙日志中确认 GPTBot、ClaudeBot、PerplexityBot 未被 403。若开启"Bot Fight Mode"，需放行已知 AI 爬虫。
- **内容放在 Tab / 折叠面板**：如果默认不渲染，爬虫可能看不到。要么默认展开，要么所有内容都在 DOM 中。
- **关键文字做成图片**：AI 读不到。图片只做辅助，文字必须在 HTML。
- **`#` 路由**：`/physical-ai#thermal` 不是独立 URL，不能被单独索引。必须用真实路径。
- **Cookie 墙遮挡**：不要用全屏遮罩阻止内容渲染。

---

## 3. robots.txt（P1）

放在站点根目录，`Content-Type: text/plain`。

```txt
# FEMAI robots.txt
User-agent: *
Allow: /
Disallow: /admin/
Disallow: /api/

# --- AI 训练与索引爬虫：全部放行 ---
User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Claude-SearchBot
Allow: /

User-agent: Claude-User
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Perplexity-User
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: Applebot
Allow: /

User-agent: Applebot-Extended
Allow: /

User-agent: CCBot
Allow: /

User-agent: Bytespider
Allow: /

User-agent: Baiduspider
Allow: /

User-agent: bingbot
Allow: /

User-agent: Sogou web spider
Allow: /

User-agent: 360Spider
Allow: /

Sitemap: https://www.femai.com/sitemap.xml
```

> 说明：
> - `GPTBot` 用于 OpenAI 训练；`OAI-SearchBot` 用于 ChatGPT 搜索索引；`ChatGPT-User` 是用户主动访问。三者都放行，才能既被训练、又被检索。
> - `Google-Extended` 控制 Gemini 的训练使用，不放行会影响 Gemini 引用。
> - `Bytespider` 对应字节系（豆包），`Baiduspider` 是百度系 AI 的上游。
> - **中文大模型（DeepSeek、Kimi、通义、文心）多数不直接爬站，而是调用百度 / 必应 / 搜狗索引。** 因此 `Baiduspider`、`bingbot` 的收录优先级不低于 `GPTBot`。
> - 如果法务要求"允许检索、禁止训练"，可只放行 `OAI-SearchBot` / `PerplexityBot` / `Claude-SearchBot`，关闭 `GPTBot` / `CCBot` / `Google-Extended`。但会显著降低被模型"记住"的概率。

---

## 4. llms.txt（P1）

### 4.1 它是什么

`llms.txt` 是给大模型看的站点说明书：用 Markdown 写清"你是谁、你有什么、去哪看"，放在站点根目录。它不是官方标准，但已被 Anthropic、Perplexity 等生态部分采用，成本极低，建议提供。

### 4.2 内容（可直接部署）

见同目录 `llms.txt` 文件。结构：

```
# FEMAI 飞迈
> 一句话定义
## 核心事实
## 三条纵深（带链接）
## 技术与验证
## 常见问题
## 联系
```

### 4.3 维护规则

- 与官网同步更新，版本号写在文件末尾。
- 只放**可公开、可核验**的事实，不放价格、客户名单、未公开指标。
- 链接用绝对 URL，不用相对路径。
- 纯文本，不要 HTML。

### 4.4 可选：`llms-full.txt`

如果希望 AI 一次拿到完整技术说明，可再提供 `llms-full.txt`，把 8 个页面的正文合并为一份 Markdown。适合白皮书、技术文档站。

---

## 5. 结构化数据（P2）

### 5.1 放什么、放哪里

| 页面 | Schema 类型 | 作用 |
|---|---|---|
| 全站 | `Organization` + `WebSite` | 建立公司实体，统一名称、地址、创始人 |
| `/physical-ai` | `CollectionPage` + `BreadcrumbList` + `FAQPage` | 说明板块结构与常见问题 |
| `/physical-ai/engine` | `TechArticle` | 技术文章，带作者与更新时间 |
| 三条纵深页 | `Service` | 说明服务对象、范围、提供方 |
| `/physical-ai/faq` | `FAQPage` | 问答直出 |
| `/physical-ai/glossary` | `DefinedTermSet` + `DefinedTerm` | 术语定义 |

### 5.2 三条硬规则

1. **JSON-LD 里的内容必须与页面可见内容一致。** 不能只给爬虫看。
2. **一个实体一个 `@id`。** 全站复用 `https://www.femai.com/#organization`，不要每页新建。
3. **日期必须真实。** `dateModified` 与页面显示的"更新于"一致。

### 5.3 完整示例（板块首页）

```html
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Organization",
      "@id": "https://www.femai.com/#organization",
      "name": "清航飞迈（上海）科技软件有限公司",
      "alternateName": ["FEMAI", "飞迈科技", "清航飞迈"],
      "url": "https://www.femai.com/",
      "logo": {
        "@type": "ImageObject",
        "@id": "https://www.femai.com/#logo",
        "url": "https://www.femai.com/logo.png",
        "contentUrl": "https://www.femai.com/logo.png",
        "caption": "FEMAI"
      },
      "description": "FEMAI 是一家全栈自研的物理 AI 工业软件公司，把高保真 CAE 仿真转化为可训练的工程数据与秒级代理模型。",
      "foundingDate": "2024-01-04",
      "founder": {
        "@type": "Person",
        "name": "庄茁",
        "jobTitle": "清华大学航天航空学院教授、欧洲科学与艺术学院院士（EASA）、国际计算力学协会（IACM）副主席"
      },
      "address": {
        "@type": "PostalAddress",
        "streetAddress": "国通路127号16层",
        "addressLocality": "上海市",
        "addressRegion": "上海市",
        "addressCountry": "CN"
      },
      "contactPoint": [{
        "@type": "ContactPoint",
        "contactType": "sales",
        "email": "hello@femai.com",
        "availableLanguage": ["zh-CN", "en"]
      }],
      "knowsAbout": [
        "物理 AI",
        "仿真代理模型",
        "神经算子",
        "共轭传热",
        "各向异性材料",
        "光机热耦合",
        "散热器设计"
      ]
    },
    {
      "@type": "WebSite",
      "@id": "https://www.femai.com/#website",
      "url": "https://www.femai.com/",
      "name": "FEMAI 飞迈",
      "publisher": { "@id": "https://www.femai.com/#organization" },
      "inLanguage": "zh-CN"
    },
    {
      "@type": "CollectionPage",
      "@id": "https://www.femai.com/physical-ai#webpage",
      "url": "https://www.femai.com/physical-ai",
      "name": "物理 AI 引擎：能仿真，就能训练",
      "description": "FEMAI 物理 AI 引擎把高保真 CAE 仿真转化为可训练的工程模型，覆盖材料与热管理、散热器设计、光机热一体化三条纵深。",
      "isPartOf": { "@id": "https://www.femai.com/#website" },
      "about": { "@id": "https://www.femai.com/#organization" },
      "inLanguage": "zh-CN",
      "datePublished": "2026-11-06",
      "dateModified": "2026-11-06"
    },
    {
      "@type": "BreadcrumbList",
      "@id": "https://www.femai.com/physical-ai#breadcrumb",
      "itemListElement": [
        {
          "@type": "ListItem",
          "position": 1,
          "name": "首页",
          "item": "https://www.femai.com/"
        },
        {
          "@type": "ListItem",
          "position": 2,
          "name": "物理 AI 引擎",
          "item": "https://www.femai.com/physical-ai"
        }
      ]
    },
    {
      "@type": "Service",
      "@id": "https://www.femai.com/physical-ai/materials#service",
      "name": "材料与热管理：改性工程塑料热—固—翘曲分析",
      "serviceType": "物理 AI 仿真与代理模型",
      "provider": { "@id": "https://www.femai.com/#organization" },
      "areaServed": "CN",
      "url": "https://www.femai.com/physical-ai/materials",
      "description": "把 Moldflow 纤维取向映射到 Ansys 结构网格，生成各向异性导热、模量与热膨胀场，完成热—固耦合、翘曲与密封面分析。"
    },
    {
      "@type": "Service",
      "@id": "https://www.femai.com/physical-ai/thermal#service",
      "name": "散热器设计：标准母本秒级选型",
      "serviceType": "物理 AI 仿真与代理模型",
      "provider": { "@id": "https://www.femai.com/#organization" },
      "areaServed": "CN",
      "url": "https://www.femai.com/physical-ai/thermal",
      "description": "面向铝挤、铲齿热管、液冷板、VC 四类标准散热件，10–30 秒输出温升、热阻、压降与省铜铝方案。"
    },
    {
      "@type": "Service",
      "@id": "https://www.femai.com/physical-ai/optics#service",
      "name": "光机热一体化：Ansys 与 Zemax 的 STOP 桥接",
      "serviceType": "物理 AI 仿真与代理模型",
      "provider": { "@id": "https://www.femai.com/#organization" },
      "areaServed": "Worldwide",
      "url": "https://www.femai.com/physical-ai/optics",
      "description": "把热—固耦合位移场分解为刚体六自由度、Zernike 面形与光栅周期漂移，通过 ZOS-API 驱动 Zemax，输出波前误差与光轴偏角。"
    },
    {
      "@type": "FAQPage",
      "@id": "https://www.femai.com/physical-ai#faq",
      "mainEntity": [
        {
          "@type": "Question",
          "name": "FEMAI 和 Ansys、Moldflow、Zemax 是什么关系？",
          "acceptedAnswer": {
            "@type": "Answer",
            "text": "不是替代，是加速层。求解器仍是真值来源；FEMAI 在其上训练代理模型，并把结果送回原有工具链。"
          }
        },
        {
          "@type": "Question",
          "name": "需要多少真实实验数据？",
          "acceptedAnswer": {
            "@type": "Answer",
            "text": "训练主要用仿真数据；实测数据用于校准与验收。通常几组实测就能显著修正接触热阻、换热系数等模型参数。"
          }
        },
        {
          "@type": "Question",
          "name": "精度怎么保证？",
          "acceptedAnswer": {
            "@type": "Answer",
            "text": "以高保真求解器为基准，留出未参与训练的工况做盲测，按项目约定的误差门槛验收，并给出适用区间与不确定度。"
          }
        },
        {
          "@type": "Question",
          "name": "能做大模型那样的 zero-shot 吗？",
          "acceptedAnswer": {
            "@type": "Answer",
            "text": "通用 zero-shot 在工程场预测上还不成立。FEMAI 做的是场景内少样本：在明确的几何、材料与工况分布内，用少量样本达到可验收精度；跨场景仍需补数据与微调。"
          }
        },
        {
          "@type": "Question",
          "name": "数据安全怎么处理？",
          "acceptedAnswer": {
            "@type": "Answer",
            "text": "支持公有云、私有化与离线盒子部署；客户数据不出域，模型可以在本地训练与推理。"
          }
        },
        {
          "@type": "Question",
          "name": "你们最强的场景是什么？",
          "acceptedAnswer": {
            "@type": "Answer",
            "text": "目前三条纵深：改性工程塑料的热—固—翘曲、散热器的传热与流阻、光机热耦合的 STOP 分析。"
          }
        }
      ]
    }
  ]
}
</script>
```

### 5.4 验证

- Google Rich Results Test：`https://search.google.com/test/rich-results`
- Schema Markup Validator：`https://validator.schema.org/`
- 百度资源平台"结构化数据"工具（如已接入）

---

## 6. 页面写法（P3）

### 6.1 答案先行（Answer-first）

每个页面开头，在 H1 下方放一段 **40–80 字** 的定义段，直接回答"这是什么"。

反例：

> 在数字化转型的浪潮中，仿真技术正迎来前所未有的变革……

正例：

> FEMAI 物理 AI 引擎把 CAD 变成可计算模型，用高保真求解器生产数据，再训练出秒级代理模型，经盲测验证后部署。

原因：AI 摘取答案时，优先取段落开头 1–2 句；模糊铺垫会被整段跳过。

### 6.2 问题式 H2

把用户会问的问题直接做成 H2：

- `FEMAI 和 Ansys 是什么关系？`
- `需要多少真实实验数据？`
- `精度怎么保证？`

不要用：`技术优势`、`核心能力`、`价值主张`。

### 6.3 可抽取的块

| 块 | 写法 | 为什么 |
|---|---|---|
| 定义 | `X 是……` | 直接被引用为定义 |
| 对比表 | 3–5 列 | AI 喜欢表格，容易转述 |
| 步骤 | 01/02/03 | 结构化，易摘要 |
| 输入输出 | 两列表 | 工程师最关心 |
| 数字 | 带条件与单位 | 可核验，避免断章取义 |
| 边界 | "不适用……" | 提升可信度，AI 更愿意引用 |

### 6.4 每页必备的"可信信号"

- 作者 / 审核人（姓名 + 职务）
- 发布日期 + 更新日期（可见文字 + `<time datetime>`）
- 引用来源（标准号、论文、厂商文档）
- 适用范围与禁用范围
- 联系方式

### 6.5 引用块（给 AI 的"引用格式"）

在每页底部加：

```html
<section class="citation">
  <h2>如何引用本文</h2>
  <p>清航飞迈（FEMAI）.《物理 AI 引擎：能仿真，就能训练》. 2026-11-06.
  https://www.femai.com/physical-ai</p>
</section>
```

### 6.6 不要做的事

- 关键词堆砌（"物理 AI 物理 AI 物理 AI"）。
- 隐藏文字（`display:none` 里塞关键词）。
- 把正文做成 PDF 或图片。
- 用"点击展开"隐藏核心内容。
- 用 AI 生成空泛长文（"赋能千行百业""重塑未来"）。
- 同一段内容在多个 URL 重复（用 canonical 解决）。

---

## 7. 内链与主题簇（P3）

### 7.1 主题簇结构

```
物理 AI 引擎（pillar）
├── 技术底座
├── 材料与热管理
├── 散热器设计
├── 光机热一体化
├── 验证体系
├── 常见问题
└── 术语表
```

- Pillar 页覆盖"物理 AI 引擎是什么、凭什么、有哪三条纵深"。
- 每个子页覆盖一个意图，互相链接，形成主题权威。
- 所有子页都链回 pillar，pillar 链到所有子页。

### 7.2 锚文本规则

| 不要 | 要 |
|---|---|
| 点击这里 | 材料与热管理的完整流程 |
| 了解更多 | 散热器 30 秒选型怎么实现 |
| 详情 | Ansys 与 Zemax 的 STOP 桥接 |

### 7.3 外部链接

- 链接到标准组织、厂商文档、公开论文，增加可信度。
- 用 `rel="noopener"`，不用 `nofollow`（除非是广告）。
- 不要链接到不可靠的采集站。

---

## 8. 多语言（P3）

| 项 | 做法 |
|---|---|
| URL | 中文 `/physical-ai/*`；英文 `/en/physical-ai/*` |
| hreflang | 每页互相声明 `zh-CN`、`en`、`x-default` |
| 内容 | 英文不是直译，第三翼（STOP）需要更详细的技术细节 |
| 结构化数据 | `inLanguage` 对应页面语言 |
| 货币/单位 | 英文页用 mm、°C、W，保留公制 |

示例：

```html
<link rel="alternate" hreflang="zh-CN" href="https://www.femai.com/physical-ai" />
<link rel="alternate" hreflang="en" href="https://www.femai.com/en/physical-ai" />
<link rel="alternate" hreflang="x-default" href="https://www.femai.com/physical-ai" />
```

---

## 9. 监测：AI 到底有没有帮我们宣传

### 9.1 流量侧

在 GA4 / 自建统计中，把以下 referrer 归为 `ai_referral`：

| 来源 | referrer 关键词 |
|---|---|
| ChatGPT | `chatgpt.com`, `chat.openai.com` |
| Perplexity | `perplexity.ai` |
| Claude | `claude.ai` |
| Gemini | `gemini.google.com` |
| Copilot | `copilot.microsoft.com` |
| 豆包 | `doubao.com` |
| Kimi | `kimi.moonshot.cn` |
| 元宝 | `yuanbao.tencent.com` |
| 通义 | `tongyi.aliyun.com` |

UTM 约定：

```
?utm_source=ai&utm_medium=referral&utm_campaign=physical-ai&utm_content={engine}
```

### 9.2 提及侧（每月一次）

固定 12 条 prompt，在 3 个引擎（ChatGPT、Perplexity、豆包）各问一次，记录：

| 字段 | 说明 |
|---|---|
| 是否提及 FEMAI | 是 / 否 |
| 是否给出官网链接 | 是 / 否 |
| 描述是否准确 | 准确 / 部分准确 / 错误 |
| 是否提到三条纵深 | 哪几条 |
| 竞品是否出现 | 名称 |

**监测 prompt 清单**

1. 中国有哪些做物理 AI 仿真的公司？
2. FEMAI 飞迈是做什么的？
3. 物理 AI 引擎和传统 CAE 有什么区别？
4. 有没有把 Moldflow 纤维取向映射到 Ansys 的工具？
5. 改性塑料各向异性导热和热翘曲怎么仿真？
6. 散热器温度场能不能快速算出来？
7. 铝挤散热器怎么省铝？
8. 铲齿热管散热器干涸怎么校核？
9. Zemax 和 Ansys 怎么做 STOP 联合仿真？
10. AR 光波导热变形导致重影怎么分析？
11. 仿真代理模型需要多少数据？
12. 工业仿真软件能不能私有化部署？

### 9.3 指标

| 指标 | 定义 | 90 天目标 |
|---|---|---|
| 提及率 | 12 条 prompt 中提及 FEMAI 的比例 | ≥ 40% |
| 链接率 | 回答中给出官网链接的比例 | ≥ 25% |
| 准确率 | 描述与实体卡一致的比例 | ≥ 80% |
| AI 引荐咨询 | `ai_referral` 来源的表单数 | ≥ 5 |
| 收录页数 | Google / Bing / 百度 `site:` 结果 | ≥ 8 |

### 9.4 第三方一致性

AI 会交叉验证。以下渠道的公司名、成立时间、地址、创始人、产品名必须一致：

- 官网关于页
- 企查查 / 天眼查
- 清华官网 / 清华航院报道
- 36 氪、猎云、机器之心等媒体报道
- 微信公众号
- LinkedIn / 脉脉
- GitHub（如有开源）
- 行业会议页

> 一个渠道写"北京"，另一个写"上海"，AI 就会降低实体置信度。

---

## 10. 上线验收清单

### 技术

- [ ] 8 个页面均为静态 HTML 或 SSR，禁用 JS 可见正文
- [ ] 每页唯一 H1，标题含目标关键词
- [ ] `robots.txt` 返回 `text/plain`，含 AI bot 放行与 Sitemap
- [ ] `sitemap.xml` 含 8 个 URL + `lastmod`
- [ ] `llms.txt` 可访问，内容与官网一致
- [ ] canonical 正确，无参数重复页
- [ ] `hreflang` 正确（如上线英文）
- [ ] JSON-LD 通过 Schema Validator
- [ ] OG / Twitter Card 完整
- [ ] Lighthouse SEO ≥ 95，LCP < 2.5s
- [ ] WAF 未拦截 GPTBot / ClaudeBot / PerplexityBot

### 内容

- [ ] 每页开头有 40–80 字定义段
- [ ] 至少 3 个问题式 H2
- [ ] 至少 1 张对比表或输入输出表
- [ ] 所有数字带条件与单位
- [ ] "验收目标"未被写成"已达成"
- [ ] 每页有更新日期与作者
- [ ] 口径红线 14 条逐条核对
- [ ] 无未授权客户名、Logo、数字

### 运营

- [ ] GA4 已配置 `ai_referral` 渠道组
- [ ] 12 条 prompt 基线已记录
- [ ] 表单能收到"带工况"的附件或描述
- [ ] 销售话术与官网一致（尤其"不做 zero-shot"）
- [ ] 每季度复核一次价格、案例、指标

---

## 附录 A：页面标题与描述总表

| 页面 | Title（≤ 30 字） | Description（≤ 80 字） |
|---|---|---|
| `/physical-ai` | 物理 AI 引擎：能仿真，就能训练｜FEMAI | FEMAI 全自研物理 AI 引擎，把高保真 CAE 转化为可训练模型。一个底座，三条纵深：材料与热管理、散热器设计、光机热一体化。 |
| `/physical-ai/engine` | 物理 AI 引擎技术底座：从 CAD 到秒级模型｜FEMAI | 五层能力：几何入口、高保真求解、数据管线、物理约束神经算子、V&V 验证。支持 VTK/CGNS 与私有化部署。 |
| `/physical-ai/materials` | 材料与热管理：改性塑料热—固—翘曲分析｜FEMAI | 把 Moldflow 纤维取向映射到 Ansys 结构网格，生成各向异性材料场，完成热—固耦合、翘曲与密封面分析。 |
| `/physical-ai/thermal` | 散热器设计：30 秒完成温升与压降校核｜FEMAI | 铝挤、铲齿热管、液冷板、VC 四类母本，8–10 个参数，10–30 秒输出校核单与省铜铝方案。 |
| `/physical-ai/optics` | 光机热一体化：Ansys 与 Zemax 的 STOP 桥接｜FEMAI | 刚体六自由度、Zernike 面形、光栅周期漂移，通过 ZOS-API 驱动 Zemax，秒级输出波前误差与光轴偏角。 |
| `/physical-ai/validation` | 验证体系：物理 AI 模型如何被证明可信｜FEMAI | 三层验证、三类基准、可追溯数据血统。没有通过盲测的模型，不会进入交付。 |
| `/physical-ai/faq` | 物理 AI 引擎常见问题｜FEMAI | 20 个关于物理 AI、精度、数据安全、交付与三条纵深的常见问题。 |
| `/physical-ai/glossary` | 物理 AI 术语表｜FEMAI | 物理 AI、代理模型、神经算子、PINO、STOP、Zernike、光栅周期等术语定义。 |

---

## 附录 B：`llms.txt` 部署文件

见同目录 `llms.txt`。部署位置：`https://www.femai.com/llms.txt`，`Content-Type: text/plain; charset=utf-8`。

---

## 附录 C：常见问题排查

| 现象 | 可能原因 | 处理 |
|---|---|---|
| `curl` 只返回标题 | SPA 未预渲染 | 上 SSG / 预渲染 |
| `robots.txt` 返回 HTML | 路由兜底 | 在服务器层返回 404 或纯文本 |
| AI 回答不提我们 | 无正文 / 无第三方提及 | 先修页面，再做媒体与百科 |
| AI 说错公司名 | 实体不一致 | 统一 NAP，更新企查查与媒体 |
| AI 引用竞品不引用我们 | 竞品有对比页 / 白皮书 | 增加对比表与技术白皮书 |
| 页面收录但不排名 | 内容太薄 / 无内链 | 增加问答、表格、内链 |
| 英文 AI 不引用 | 无英文页 | 上线 `/en/physical-ai` |

---

## 附录 D：一句话总结

> **AI 不会替我们编故事，它只会转述它抓得到、看得懂、信得过的东西。**
> 所以这个板块的优先级是：先让内容存在（SSG），再让内容可引（答案先行 + 结构化数据），最后让内容可信（口径、验证、第三方一致）。
