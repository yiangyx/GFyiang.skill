# 第 6 步 · 给工具站增加多语言支持

## 选语言和页面

按地区搜索量、当地真实用词、现有访问与转化、翻译维护成本排序。地区和语言分别记录，某国流量大不能直接推导出需要翻译。先试一条高价值路径，包含首页、一个内页和错误状态。

用稳定的任务 ID 关联各语言 URL。沿用现有默认语言与路径，若新站没有约定，可用默认语言在根目录、其他语言放子目录。展示名称用当地读者习惯的文字。语言码匹配实际内容，地区只在真正有地区差异时加入。不要把功能所针对的国家和界面语言混成一个维度。

| 任务 ID | English | हिन्दी |
|---|---|---|
| home | `/` | `/hi/` |
| srt-vtt | `/srt-to-vtt/` | `/hi/srt-to-vtt/` |

从英语转换页切换到 हिन्दी 时进入对应的转换页。该页的首页链接回到 `/hi/`。切回英语应回到原转换页。缺少翻译时隐藏对应选项或明确说明回退页，不把不存在的版本写入 hreflang。

## 翻译与实现

1. 抽取公共菜单、页面字段和交互消息。翻译 title、description、标题、导航、按钮、标签、图片替代文本、状态、报错、页尾、示例说明和分享文案。保留品牌约定、文件格式、变量、代码与占位符。URL 根据映射生成，禁止直接翻译路径或修改脚本标识符。
2. 每页设置匹配的 `html lang`，按需加 `dir`。共用 CSS、字体和脚本。深层目录检查资源路径、Logo、父级导航和结果页链接。译文变长后复查窄屏、文字方向、数字和单位。
3. 当各语言有独立可索引的正文时，各自指向本语言规范 URL。对应组内每页都列自己和所有已发布对等页，使用绝对地址并相互回链。可选 x-default 指向合适的默认页。不要把多语言内页统一指向英语首页。
4. 保持各版本可以直接访问，给出可点击的语言切换。测试直接打开深链接、刷新、双向切换和默认语言回退。必要时反向翻译抽查含义，再用当地真实查询与母语样例核对术语。

下面是英语工具页的示例。印地语对应页保留同一组 alternate，把 canonical 改为自身印地语 URL。上线时替换示例域名。

```html
<link rel="canonical" href="https://example.com/srt-to-vtt/">
<link rel="alternate" hreflang="en" href="https://example.com/srt-to-vtt/">
<link rel="alternate" hreflang="hi" href="https://example.com/hi/srt-to-vtt/">
```

交付每个页面的版本矩阵，标出翻译完成度、资源加载、往返切换、canonical 和 hreflang 的检测结果。使用 [Google 本地化版本说明](https://developers.google.com/search/docs/specialty/international/localized-versions)和[规范网址说明](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls)复核容易变化的细节。
