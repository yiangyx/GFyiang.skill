# GFyiang.skill

**哥飞需求挖掘与 SEO 建站** · 从一个搜索词出发，判断值不值得做，设计能完成任务的页面，上线后检查用户能否找到并用好它。已有网站也可以直接从 SEO 诊断开始。

[下载 GFyiang.skill](https://raw.githubusercontent.com/yiangyx/GFyiang.skill/main/GFyiang.skill) · [查看技能入口](SKILL.md) · [51 个词根](references/roots.md) · [批量筛词](references/filter.md) · [老站检查](references/audit.md)

## 直接试一次

将下面这段交给能读取 GitHub 仓库的助手。换掉示例里的市场和工具类型，就可以用在自己的项目上。

> 请读取 https://github.com/yiangyx/GFyiang.skill 的 SKILL.md 和任务对应的参考文件。用哥飞的方法研究美国英语市场的字幕转换工具，给出最值得先验证的需求、放弃其他词的理由和一个能验证需求的页面方案。标明哪些是实查结果，哪些需要补证。

支持导入 `.skill` 的客户端可使用上方下载包。包内是一个 `gfyiang/` 目录。手动安装到 Codex 时按 ZIP 解压，把整个目录放进 `$CODEX_HOME/skills/`，未设置该变量时使用 `~/.codex/skills/`。更新时替换原来的 `gfyiang/`，新会话里仍用 `$gfyiang`。

## 从零选出第一个关键词

> 用 `$gfyiang` 帮我选美国英语市场第一个工具站的主词。我只能做浏览器本地处理。请对比月搜索量、KD 和 CPC，核实趋势与搜索结果，最后只选一个先验证，并说明什么证据会让你放弃它。

[完整选词流程与模拟决策表](references/first-keyword.md)涵盖词根扩展、竞品反查、新词发现、标题竞争、前排质量和商业价值判断。已经有表格时，可以一次生成各市场三份榜单的候选合集。

```bash
python scripts/filter_keywords.py references/demo.csv --shortlist 1
```

在这份模拟数据中，美国月量最高的低竞争词是 batch subtitle converter。KD 最低、CPC 最高的都是 subtitle file viewer。两者都值得复查，单看上榜次数无法决定做哪个。

## 根据手上已有的材料开始

| 你的起点 | 可以这样问 |
|---|---|
| 只有行业 | 用 `$gfyiang` 漫游找词，面向独立摄影师，优先考虑浏览器本地能完成的任务。 |
| 有关键词表 | 用 `$gfyiang` 先做低竞争筛选，再做大流量宽筛。按市场比较两组差异，说明哪些 KGR 和 KDRoi 算不出来。 |
| 有一个主词 | 用 `$gfyiang` 分析 srt to vtt 的搜索意图。批量、Python 和反向转换该放同页还是拆页？给出 URL 和内链。 |
| 有代码 | 用 `$gfyiang` 实现已经选定的工具内页，保留旧路径，测试正常、异常和移动端操作。 |
| 要增加语言 | 用 `$gfyiang` 为英语工具站设计印地语版本，检查页面对应、切换、资源路径和 hreflang。 |
| 上线后没流量 | 用 `$gfyiang` 根据我提供的 Search Console 信息分清抓取、索引和点击问题，按影响给出修复及复测步骤。 |
| 已有网站 | 用 `$gfyiang` 审查首页、栏目和内页的十项 SEO 标记，区分需要原地修改的页面和真正值得新增的页面。 |

## 15 份资料如何落到技能里

| 资料 | 技能里的操作 |
|---|---|
| 《哥飞.ai 教你怎么挖掘出第一个关键词》 | [为第一个站选主词](references/first-keyword.md)，用三份榜单选出值得复查的候选 |
| 《养网站防老》第 1 步、《漫游找词SOP》 | [六种找词入口、趋势、搜索结果和经营判断](references/discovery.md)，配合两套筛选条件与六种排序 |
| 第 2 步分析搜索意图、第 3 步生成网页、第 4 步调整布局、第 5 步内页和内链 | [从联想词到可用页面](references/pages.md)，含拆页例子、实现要求与验收场景 |
| 第 6 步增加多语言支持 | [语言与页面对应表、翻译和回归检查](references/languages.md) |
| 第 7 步注册域名与部署、第 8 步统计、Search Console、外链和收录 | [上线前后检查与诊断](references/launch.md) |
| 第 9 步 AI 内容质量 | [根据参考资料制作单项介绍、比较文章和工具说明](references/content.md) |
| 《你需要了解的10个重要SEO元标签》上、中、下，《如何给一个已经上线的网站出SEO改造建议》 | [十项检查、保护旧网址、修复优先级与验收](references/audit.md) |

## 两个本地工具

从仓库根目录运行。Python 3.9+ 处理 CSV、TSV 和静态 HTML 只需标准库，XLSX 另需 openpyxl。

```bash
python scripts/filter_keywords.py references/demo.csv
python scripts/filter_keywords.py references/demo.csv --preset wide --sort kdroi
python scripts/audit_html.py page.html
```

[模拟表](references/demo.csv)的 7 条记录合并为 6 组。第一条命令得到 3 组候选、1 组待核、2 组未通过。第二条命令只留下 1 组大流量候选。第三条命令需把 `page.html` 换成自己的页面文件或导出目录，用于找重复标题、可疑规范链接、遗漏的图片描述等线索。

两个脚本都只分析本地文件。实时排名、流量、竞品和收录情况需要相应的数据来源或访问权限。技能会区分实测与假设，不承诺排名或收录时长。

方法独立整理自 Web.Cafe 的哥飞系列及社区资料。仓库提供重新编写的工作流程、示例和检查工具，平台设置以各模块链接的官方说明及项目实际配置为准。
