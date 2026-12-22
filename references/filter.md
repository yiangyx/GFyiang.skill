# 批量筛选 Semrush 关键词

脚本只读取本地表格。Python 3.9 及以上可直接处理 CSV、TSV 和分隔文本。XLSX 另需 openpyxl，默认读取活动表，可用 `--sheet "表名"` 指定。没有该库时可用 CSV 或直接读表。以下命令从含有 SKILL.md 的目录执行。

## 先跑模拟数据

```bash
python scripts/filter_keywords.py references/demo.csv
```

示例数字全部虚构。7 行应得到 6 组，其中 3 组进入候选、1 组待核、2 组未通过。美国的两个大小写变体合并，保留两处来源，搜索量仍是 2,400。英国同词独立。美国市场内先看临界值 KD 29、CPC 0.10 的词，然后看 KD 0 的词。月量最高的词因 KD 30 未通过。

## 处理自己的表

```bash
python scripts/filter_keywords.py variations.csv questions.csv --output first.json
python scripts/filter_keywords.py export.xlsx --sheet "Keywords" --default-market US --assume-usd --max-kd 25 --min-cpc 0.3 --min-volume 500 --output second.json
```

- 表头放在首个非空行。可用 `Keyword,Database,Volume,Keyword Difficulty,CPC (USD)` 或 `关键词,国家,搜索量,关键词难度,CPC (美元)`。支持逗号、分号、制表符及 UTF-8、带 BOM 的 UTF-16。数字用小数点，千分位逗号按 CSV 规范加引号，搜索量也可写 1.5K 或 2M。
- 一批只合并同一语言、统计期和指标口径的表。市场代码先统一，US 和 United States 不会自动合并。`--default-market` 仅用于已确认市场且整张表无市场列的情况，不能用来筛选国家。
- 普通 CPC 列须有 Currency 列标明 USD，或确认整列确为美元后传 `--assume-usd`。其他币种先保留待核。脚本不做汇率换算。
- 默认 KD 上限 29，CPC 下限 0.10 美元，均含边界。没有固定的最低搜索量。月量为零默认进待核组，指定正数下限后按门槛排除。保存时请用新文件名，脚本不会覆盖旧文件。

## 阅读 JSON

先读 `counts`，再分市场看 `rows`。每组内按状态和月量降序排列。`sources` 给出原文件、工作表与行号。只有市场相同、关键词仅有大小写、字符宽度或空白差异时才自动合并。相同词在多份表里数据冲突时回查原表，不挑更好看的数字。

| status | 后续动作 |
|---|---|
| candidate | 仅通过数值初筛，逐个复查搜索结果与趋势 |
| review | 按 reasons 补市场、月量、难度或美元 CPC，或核对 conflicting_metrics 指向的来源 |
| excluded | 按 high_kd、low_cpc、low_volume 解释未达到的门槛 |

导出表、筛选结果和用户的项目资料保留在任务工作区。公共仓库只使用模拟样例。
