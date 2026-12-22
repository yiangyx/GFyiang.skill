# 老站改造与十项 SEO 检查

依据《如何给一个已经上线的网站出SEO改造建议》和《你需要了解的10个重要SEO元标签》上、中、下整理。十项包含 HTML 元素、属性和结构化数据。不要把每一项都当成 meta 标签或套用固定排名权重。

## 从现有流量和路径开始

1. **先保护已有 URL。** 记录首页、目录、主要自然流量页、获外链页、代表内页与语言版本。能原地修就保留路径。若用户要求迁移，列出逐页新旧映射、永久重定向、内链、canonical、站点地图与回退方案。不要全部重定向到首页。
2. **挑能代表模板的样本。** 对照 HTTP 最终响应、原始 HTML、浏览器渲染和可用的 Search Console 数据。说明实际抽样范围。只有首页材料时不要推断全站都如此。区分站点级、模板级和单页问题。
3. **改旧页和加新页分别评估。** 用查询与落地页对应关系寻找意图错位、重复竞争、曝光高点击少、点击高完成少。新需求能由旧页满足时补功能或区块。独立任务优先考虑现有站点下的合适子目录，说明入口、独有价值和关联内链。
4. **从首页实走一遍。** 画出首页、分类、详情、回上级与相关任务的路径。记录重要页点击深度、无入口页、断链、站点地图遗漏。超过四次点击可以优先检查，按实际层级与需求判断。核实链接是可访问的 `a href`，爬取与索引问题转到[发布与收录](launch.md)。

## 有本地页面时先查可观察信号

从技能根目录运行 `python scripts/audit_html.py snapshots/` 或 `python scripts/audit_html.py page.html`。传专用于检查的 UTF-8 静态 HTML 文件或导出目录。仅用 Python 标准库，无联网操作。结果 JSON 可能含页面标题、描述和网址，按项目资料处理。

- `shared_values` 找样本间重复的标题、描述和 canonical。`pages` 下看文件名、标题大纲、语言链接、图片与链接计数、JSON-LD 数量和 `checks`。如有行号，回到对应标签核查。
- 工具只看文件里的显式标记，假定 head 标签完整。不会运行 JS、请求线上页面、检查响应头、核验真实性或判断链接关系。动态注入、HTTP 标记、微数据与实际可访问性需另验。缺少可选项、重复规范地址或刻意设置 noindex 可能完全合理，不能把提示数量当分数。

## 逐项复核

| 项目 | 怎么判断 | 怎么修、怎么验证 |
|---|---|---|
| 1. title | 搜索者能否看懂这个页面的独特用途？是否重复、空白、堆词或与主标题冲突？ | 首页写核心任务与品牌，目录写范围与品牌，内页写具体功能或结果。重要信息前置，按实际设备看截断。检查[标题链接](https://developers.google.com/search/docs/appearance/title-link) |
| 2. description | 是否准确概括独有价值、输入输出和限制？ | 用一两句自然表达。避免照搬竞品和承诺未实现功能。搜索摘要可能来自正文。英文标题 50–60、描述 150–160 字符仅作排版参考，见[摘要说明](https://developers.google.com/search/docs/appearance/snippet) |
| 3. H1–H6 | 单看大纲能否预判内容？ | 通常一个清楚的主标题，H2 按子任务，H3 展开细节。H1 可与 title 一致。多个 H1 先看语义，别把数量直接判成惩罚 |
| 4. 图片 alt | 是否漏写？图片是信息、动作还是装饰？ | 信息图说明要点，图片链接说明用途，纯装饰用空 alt。图区分空属性和缺属性，用读屏或关闭图片复查 |
| 5. 链接 rel | 普通内链、广告、用户提交、无法背书的链接分别有哪些？ | 正常内链保留可抓取入口。付费链接用 sponsored，用户内容可用 ugc，其他不希望关联的情况考虑 nofollow。noopener、noreferrer 用途不同。参照[出站链接说明](https://developers.google.com/search/docs/crawling-indexing/qualify-outbound-links) |
| 6. robots | 对照页面 meta、Googlebot 指令、X-Robots-Tag 和 robots.txt | 重要页排查误设 noindex。需要让爬虫读到 noindex 时不能同时阻止抓取。私密内容应有访问控制。参照[索引控制](https://developers.google.com/search/docs/crawling-indexing/block-indexing) |
| 7. canonical | 参数、大小写、末尾斜杠、语言、重定向、内链和 sitemap 是否一致？ | 独立页通常自指，追踪副本指向内容等价的干净绝对地址。保留影响实质内容的参数。检查目标可访问、可索引，再核对搜索引擎选定版本。参照[网址规范化](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls) |
| 8. Schema | 类型和属性是否对应页面上真实可见的内容？ | 按适用类型检查 JSON-LD、微数据等。验证语法、必需字段和内容一致性，按需用富媒体搜索结果测试。有效标记不保证展示。参照[结构化数据指南](https://developers.google.com/search/docs/appearance/structured-data/sd-policies) |
| 9. 社交分享 | 分享出去是否出现准确的标题、描述、落地页和可加载的配图？ | 核对 og:title、og:description、og:url、og:image，按平台补充卡片字段。实测公开图片地址和分享预览 |
| 10. viewport | 窄屏是否出现横向滚动、截断或无法操作？ | 核对 `width=device-width, initial-scale=1`，保留缩放。实测输入、导航、长结果、按钮和语言切换 |

**改写示例。** 若工具实际支持批量导出，标题可从 `Home | Subtitle Lab` 改为 `Batch SRT to VTT Converter | Subtitle Lab`，描述写 `Convert multiple SRT files to VTT, check failed files, and download the successful results together.`。如果工具只能处理单文件就删去批量承诺。

## 报告和优先级

按「受影响的 URL 或模板、实测证据、影响、具体修改、验收方法、回退办法」逐条写。先处理妨碍访问和索引的全站问题，再处理有展示或转化机会的模板，最后整理可选增强。标出待核项和未覆盖页面。没有可复现的问题就明确保留现状。

例如，抽查的三个工具页全部 canonical 到首页时，先确认各自内容独立，再修生成规范地址的公共模板。复测三页、带追踪参数的副本和其他语言页，对照修复前后的链接、sitemap 及后续索引状态。不要只改其中一个 HTML 文件就宣称全站修复。
