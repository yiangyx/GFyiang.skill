# GFyiang.skill

**哥飞需求挖掘** · 从一个关键词出发，判断用户到底想完成什么、搜索结果里还有没有机会、第一版网页该验证哪件事。

[下载 GFyiang.skill](https://raw.githubusercontent.com/yiangyx/GFyiang.skill/main/GFyiang.skill) · [查看技能指令](SKILL.md) · [浏览 51 个词根](references/roots.md) · [批量筛词说明](references/filter.md)

## 直接试一次

将下面一段发给能读取 GitHub 的 AI 助手。有明确市场或业务时，把例子换成自己的方向。

> 请读取 https://github.com/yiangyx/GFyiang.skill 的 SKILL.md 和相关参考文件，按哥飞的方法，从美国英语市场的 Converter 词根里找一个值得验证的工具站需求。请查实际搜索结果，指出现有工具缺了哪一步、什么证据会推翻建议。拿不到的数据标为未知。

支持导入 `.skill` 的客户端可使用上方下载包。它是一个 ZIP 压缩包，内含 `gfyiang/` 目录。手动安装到 Codex 时，将解压出的整个目录放入 `$CODEX_HOME/skills/`，未设置该变量时使用 `~/.codex/skills/`。新会话里用 `$gfyiang` 调用。

## 三种用法

| 你手上有 | 可以这样问 |
|---|---|
| 一个行业 | 用 $gfyiang 帮我找面向独立摄影师的英语工具站机会。我只想做浏览器本地处理，先选一个最容易验证的需求。 |
| 一个具体词 | 用 $gfyiang 检查 batch subtitle converter 在美国值得做吗？对比单文件和批量转换的搜索意图，找出放弃这个方向的理由。 |
| 一份关键词表 | 用 $gfyiang 按国家筛选附件里的 Semrush 关键词，保留缺数据的行，复核最有希望的候选，给我一个优先顺序。 |

## 它怎么做判断

1. 先按国家看关键词变体、相关问题和相关词。默认保留 KD 0–29 且 CPC 至少 0.10 美元的词，按当地月搜索量降序查看。
2. 复搜原词和常用表达，检查哪个结果真正解决了用户的问题。一个错拼、专名或相似短语，可能把一篇热门文章误当成工具需求。
3. 看趋势、竞争页面、使用成本和变现条件，给出「优先验证」「待补证」或「暂缓」。如果值得试，写出首版的输入、输出和停止投入的条件。

**例如**，在[模拟表](references/demo.csv)里，`batch subtitle converter` 的美国月量为 2,400，KD 29，CPC 0.10 美元。两行重复记录只算一次。它通过了初筛，还需要看首页工具是否已经支持整批上传和打包下载。如果多数工具都能免费完成这两步，单靠“批量”就很难说服用户换工具。

## 本地筛表

从仓库根目录运行下面的命令。模拟数据应得到 3 组候选、1 组待核和 2 组未通过。

```bash
python scripts/filter_keywords.py references/demo.csv
```

Python 3.9+ 处理 CSV、TSV 时只用标准库，处理 XLSX 另需 openpyxl。脚本只读本地表格，无需密钥。实时搜索、Google Trends、Semrush 或 Similarweb 数据取决于使用者可用的工具和权限。没有这些数据时，技能会标明待验证的假设。

## 方法来源

本项目独立整理自哥飞的[《养网站防老第1步，挖掘出第1个需求》](https://new.web.cafe/tutorial/detail/adq47urFX7RVH2D54ekm6n)。沿用文中的 51 个词根与初筛方法，另写了查询示例、批量筛选脚本和决策流程。示例指标均为模拟值。
