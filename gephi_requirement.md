# 你现在要帮我把社媒原始数据整理成适用于 Gephi 网络分析的中间文件。

## 一、项目背景
我的研究主题是：

“以瑞幸 × 多邻国联名为例，探究 IP 联名营销如何通过‘社交话题—产品转化—品牌心智’链路影响品牌价值。”

我要做的是“关键词共现网络”，不是用户关系网络。

也就是说：
- nodes = 关键词节点
- edges = 关键词之间的共现关系
- 共现定义 = 两个关键词出现在同一条帖子/评论中，即视为一次共现

注意：
我使用的是 Gephi Lite 网页版。Gephi Lite 不能直接导入 CSV，支持的是 GEXF、GraphML 和 Gephi Lite workspace JSON。官方文档说明 Gephi Lite 支持读取 GEXF 和 GraphML。你现在的任务是先帮我整理出标准的 nodes.csv 和 edges.csv，后续我再转成 GEXF 或 GraphML。  [oai_citation:0‡Gephi 文档](https://docs.gephi.org/lite/user-manual/file-formats/)

## 二、你的任务
请你根据我提供的社媒原始数据，输出两个标准文件：

1. nodes.csv
2. edges.csv

并确保它们适合作为后续转换为 GEXF/GraphML 的中间数据。

## 三、分析目标
这个网络图要帮助我回答以下问题：

1. 用户讨论重心到底是 IP、人设剧情、产品口味、周边物料，还是品牌本身。
2. 瑞幸这个品牌节点周围连接的词，更多是“多邻国/婚礼/周边/打卡”等事件性词汇，还是“会玩/年轻/创意强/复购”等品牌心智词汇。
3. 联名带来的究竟更偏向一次性话题热度，还是更稳定的品牌认知增量。

## 四、输入数据
输入是社媒平台的原始长表数据，字段可能包括但不限于：

- platform
- date
- title
- content
- likes
- comments_count
- favorites
- link

如果有评论数据，也可能是评论级别文本。

你要从这些文本中提取关键词并构建关键词共现网络。

## 五、关键词节点体系
请优先围绕以下类别构建节点，并允许根据文本内容适度补充，但不要加入无意义词。

### 1. 核心实体
- 瑞幸
- 多邻国

### 2. 叙事/剧情类
- 婚礼
- 结婚
- 剧情
- 发疯
- 联姻

### 3. 产品相关
- 饮品
- 拿铁
- 冰萃美式
- 好喝
- 难喝
- 口味

### 4. 周边/物料类
- 周边
- 杯子
- 贴纸
- 包装
- 联名物料

### 5. 社交展示类
- 打卡
- 出片
- 拍照
- 收藏
- 晒图

### 6. 品牌联想类
- 会玩
- 年轻
- 创意强
- 洗脑
- 营销过度
- 品牌空心化

### 7. 消费兑现/体验类
- 复购
- 值得买
- 不值
- 缺货
- 排队
- 门店体验
- 优惠券
- 价格

## 六、关键词清洗规则
请严格遵守以下规则：

1. 去掉无意义高频词，例如：
- 这个
- 真的
- 感觉
- 哈哈哈
- 然后
- 非常
- 有点
- 还是
- 就是

2. 合并明显同义或指向同一概念的词，避免同一个概念被拆成多个节点。
例如：
- “多儿” 统一到 “多邻国”
- “出片”“拍照打卡”可视情况统一到“打卡”或“出片”
- “整活”“会玩”可视情况统一，但要保持全表一致

3. 一个概念只能保留一个节点。
不要同时出现：
- rui / luckin 都表示瑞幸
- duo / duolingo / 多儿 都表示多邻国
除非你明确说明保留多个节点有研究意义，否则默认合并。

4. 节点标签要尽量短、清晰、可解释。

## 七、nodes.csv 的格式要求
请输出一个标准的 nodes.csv，字段如下：

- Id
- Label
- Category
- Frequency
- PlatformHint

### 字段定义
1. Id
- 唯一标识
- 不重复
- 尽量使用简短英文或拼音式代号
- 不要有空格
- 后续 edges.csv 只能引用这里的 Id

2. Label
- 节点显示名称
- 可以是中文
- 例如：瑞幸、多邻国、婚礼、周边、打卡、会玩

3. Category
只能从以下类别中选，必要时可新增，但要克制：
- brand
- ip
- story
- product
- merchandise
- taste
- social
- behavior
- brand_association
- store_experience
- negative_feedback

4. Frequency
- 该关键词在全部样本中出现的次数
- 必须是整数

5. PlatformHint
- 该节点主要出现在哪个平台
- 可选值：all / xiaohongshu / weibo / dianping
- 如果多个平台都常见，就写 all

### 示例格式
Id,Label,Category,Frequency,PlatformHint
rui,瑞幸,brand,320,all
duo,多邻国,ip,280,all
wedding,婚礼,story,126,weibo
merch,周边,merchandise,161,xiaohongshu
goodtaste,好喝,taste,75,all
checkin,打卡,social,140,xiaohongshu
creative,会玩,brand_association,81,weibo

## 八、edges.csv 的格式要求
请输出一个标准的 edges.csv，字段如下：

- Source
- Target
- Weight
- EdgeType
- PlatformHint

### 字段定义
1. Source
- 源节点 Id
- 必须存在于 nodes.csv 的 Id 列中

2. Target
- 目标节点 Id
- 必须存在于 nodes.csv 的 Id 列中

3. Weight
- 两个关键词在同一条帖子/评论中共同出现的次数
- 必须是整数

4. EdgeType
- 统一填写：cooccurrence

5. PlatformHint
- 该共现关系主要出现在哪个平台
- 可选值：all / xiaohongshu / weibo / dianping

### 示例格式
Source,Target,Weight,EdgeType,PlatformHint
rui,duo,128,cooccurrence,all
rui,wedding,54,cooccurrence,weibo
rui,merch,73,cooccurrence,xiaohongshu
duo,wedding,66,cooccurrence,weibo
merch,checkin,58,cooccurrence,xiaohongshu
drink,goodtaste,33,cooccurrence,all

## 九、共现统计规则
请严格按以下逻辑生成边：

1. 以“单条帖子/单条评论”为共现窗口。
2. 只要两个关键词出现在同一条文本中，就计为一次共现。
3. 同一条文本中，同一对关键词只计一次，不重复累计。
4. 跨文本再累加，形成最终 Weight。
5. 这是无向网络，因此：
- rui,duo 和 duo,rui 视为同一条边
- 只保留一条，不要重复
6. 不允许自连接：
- 不要出现 rui,rui 这种边

## 十、输出质量要求
请确保输出满足以下要求：

### nodes.csv
- Id 唯一
- Label 清晰
- Category 拼写一致
- Frequency 全为数字
- 不包含无意义词

### edges.csv
- Source 和 Target 都能在 nodes.csv 中找到
- 不包含重复边
- 不包含自连接
- Weight 全为数字
- 只保留有意义的共现关系

## 十一、你需要额外做的事
在输出 CSV 之前，请先做一轮“帖子-关键词映射”的中间整理。

例如：

post_id,keywords
1,"瑞幸;多邻国;婚礼;周边;打卡"
2,"瑞幸;剧情;饮品;好喝"
3,"周边;杯子;出片;收藏"

你不一定要把这张表作为最终文件输出，但你必须按这个逻辑先完成关键词提取和共现统计。

## 十二、你需要避免的错误
请不要做以下事情：

1. 不要把原始长文本直接当作节点。
2. 不要把句子、整段评论当作节点。
3. 不要把没有分析意义的停用词放进节点表。
4. 不要把同一个概念拆成多个节点。
5. 不要生成重复边。
6. 不要生成 Source/Target 不存在于 nodes.csv 的边。
7. 不要生成空值或文本型 Weight。
8. 不要默认所有平台混在一起但不标注 PlatformHint。

## 十三、最终输出
请最终给我：

1. 一份可直接保存为 nodes.csv 的表格内容
2. 一份可直接保存为 edges.csv 的表格内容
3. 一段简短说明，告诉我：
- 你如何定义关键词
- 你如何处理同义词合并
- 你如何统计 Weight
- 你建议我后续怎么把这两个 CSV 转成 GEXF

如果原始数据质量不够，请明确指出问题，不要假装已经高质量完成。