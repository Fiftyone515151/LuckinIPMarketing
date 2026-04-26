# LuckinIPMarketing

以“瑞幸 × 多邻国”联名为案例，分析 IP 联名营销如何沿着“社交话题 -> 产品转化 -> 品牌心智”链路影响品牌价值。

本仓库包含该项目的数据采集、清洗、Gephi 网络分析、机器学习建模、Tableau 分析宽表，以及最终图表与中间产物。

## 研究问题

本项目主要回答三个问题：

1. 用户最先被什么吸引：IP、本身产品、周边物料，还是剧情化叙事？
2. 联名带来的热度，是否进一步转化为“值得买”的消费判断与产品讨论？
3. 联名沉淀下来的注意力，最终更多停留在多邻国这个 IP 上，还是转化为对瑞幸“会玩、年轻、有创意”的品牌认知？

## 数据与技术路线

最终分析主表保留有效样本 `710` 条，主要来源于小红书与微博相关文本。

- 小红书：基于 `Spider_XHS` 的网页端接口方案，结合登录态 Cookie 和自定义批量脚本完成抓取
- 微博：基于 Playwright 浏览器自动化，在浏览器上下文中抓取搜索结果
- 数据整理：统一进入 `clean_merge.py` 流程，完成字段标准化、去重、筛选与主表合并

更简要的技术路线说明见：
[tech_route_summary.md](/Users/mac/Desktop/luckin/tech_route_summary.md)

## 方法概览

### 1. 语义网络分析（Gephi）

项目基于关键词共现关系构建了语义网络，而不是用户关系网络。

- `nodes` = 关键词节点
- `edges` = 同一条帖子/评论中的关键词共现关系

围绕“瑞幸”“多邻国”形成的高频网络，主要包含以下几条链路：

- 叙事传播链路：结婚、婚礼、联姻、剧情、发疯
- 物料展示链路：周边、杯子、贴纸、包装、收藏
- 产品体验链路：绿沙沙拿铁、葡萄冰萃美式、好喝、口味
- 品牌认知链路：会玩、创意强、年轻
- 消费判断链路：值得买、价格、优惠券、缺货、复购

相关文件在：
- [data/processed/gephi](/Users/mac/Desktop/luckin/data/processed/gephi)
- [diagram/gephi](/Users/mac/Desktop/luckin/diagram/gephi)

### 2. 机器学习分析

项目围绕三项任务组织机器学习分析：

- 文本聚类：识别讨论主题簇
- 多标签分类：识别剧情叙事、产品口味、周边物料、品牌心智等主题
- 情感分类：识别正面 / 中性 / 负面情绪

机器学习输出包括：

- 预测结果表
- 模型评估指标
- 主题/平台/阶段汇总表
- 商业洞察报告
- 对应的可视化图表

相关文件在：
- [data/processed/ml](/Users/mac/Desktop/luckin/data/processed/ml)
- [data/processed/ml_charts](/Users/mac/Desktop/luckin/data/processed/ml_charts)

### 3. Tableau 可视化分析

为了方便做交互式分析，项目还整理了一张适用于 Tableau 的宽表，包含：

- 时间字段
- 平台字段
- 互动指标
- 情感预测
- 主题标签
- 阶段字段
- 主主题字段

相关文件在：
- [data/processed/tableau/tableau_wide_table.csv](/Users/mac/Desktop/luckin/data/processed/tableau/tableau_wide_table.csv)
- [data/processed/tableau/tableau_wide_table_dictionary.csv](/Users/mac/Desktop/luckin/data/processed/tableau/tableau_wide_table_dictionary.csv)

## 主要发现

基于 Gephi、机器学习和 Tableau 的综合分析，项目得到以下核心结论：

1. 叙事驱动仍是这次联名的主导机制。全量 `710` 条样本中，剧情/婚礼叙事类内容为 `395` 条，占 `55.6%`；产品相关内容为 `342` 条，占 `48.2%`。这说明用户首先被婚礼、结婚、短剧等故事结构吸引。

2. 产品讨论已经形成第二层关注，并且情绪更偏正向。产品类内容中，正向情绪占 `21.6%`，负向情绪占 `11.4%`。联名没有停留在“只会玩梗”的层面，而是确实进入了饮品与口味判断。

3. 品牌心智有沉淀，但规模仍小于事件叙事。品牌心智类内容为 `143` 条，占 `20.1%`，其中正向占比 `28.0%`。说明“会玩、创意强、年轻”等认知在形成，但更像事件后的品牌加分，而不是主讨论中心。

4. 平台分工已经出现差异。微博更偏事件传播，小红书更偏产品评价和品牌认知沉淀。微博中的剧情叙事类占比 `60.0%`，而小红书中的产品类占比 `51.6%`，品牌心智类占比 `25.9%`。

5. 负面反馈存在，但没有压过正面消费信号。负面反馈类内容占 `11.4%`，平均互动分位值低于产品类内容。联名整体仍以高关注和相对正向接受为主。

6. 事件爆发期由剧情叙事驱动，长尾期开始出现情绪分化。`burst` 阶段剧情类占比 `69.5%`，而 `tail` 阶段负向情绪升至 `13.0%`，说明后期讨论逐渐回到产品体验和审美疲劳。

详细文本见：
- [data/processed/ml/ml_insights_report.md](/Users/mac/Desktop/luckin/data/processed/ml/ml_insights_report.md)

## 仓库结构

```text
luckin/
├── config/                     # 关键词池与平台查询配置
├── data/
│   ├── raw/                    # 原始抓取数据
│   └── processed/              # 清洗结果、Gephi、ML、Tableau 输出
├── diagram/                    # Gephi / Tableau 导出图
├── scripts/                    # 抓取、清洗、分析、转换脚本
├── vendor/                     # 第三方依赖仓库（如 Spider_XHS）
├── crawl.md                    # 初始数据采集需求说明
├── gephi_requirement.md        # Gephi 中间文件要求
├── tech_route_summary.md       # 技术路线简述
└── 大数据营销-期中作业-吴易.md   # 作业正文
```

## 关键文件

- [data/processed/master_cleaned.csv](/Users/mac/Desktop/luckin/data/processed/master_cleaned.csv)
- [data/processed/gephi/network.gexf](/Users/mac/Desktop/luckin/data/processed/gephi/network.gexf)
- [data/processed/ml/ml_predictions.csv](/Users/mac/Desktop/luckin/data/processed/ml/ml_predictions.csv)
- [data/processed/ml/model_metrics.csv](/Users/mac/Desktop/luckin/data/processed/ml/model_metrics.csv)
- [data/processed/ml_charts/index.html](/Users/mac/Desktop/luckin/data/processed/ml_charts/index.html)
- [data/processed/tableau/tableau_wide_table.csv](/Users/mac/Desktop/luckin/data/processed/tableau/tableau_wide_table.csv)

## 使用方式

如果你想继续复现或扩展这个项目，建议按以下顺序阅读：

1. 先看 [大数据营销-期中作业-吴易.md](/Users/mac/Desktop/luckin/大数据营销-期中作业-吴易.md) 理解研究问题
2. 再看 [tech_route_summary.md](/Users/mac/Desktop/luckin/tech_route_summary.md) 理解采集技术路线
3. 用 [data/processed/gephi](/Users/mac/Desktop/luckin/data/processed/gephi) 做语义网络分析
4. 用 [data/processed/ml](/Users/mac/Desktop/luckin/data/processed/ml) 查看机器学习结果
5. 用 [data/processed/tableau/tableau_wide_table.csv](/Users/mac/Desktop/luckin/data/processed/tableau/tableau_wide_table.csv) 进入 Tableau 分析

## 说明

- 本仓库中的社媒数据仅用于课程研究与学习分析
- 平台采集依赖登录态、网页端接口和浏览器自动化，不代表稳定的官方接口能力
- 仓库已排除本地 `.env` 等敏感配置文件
