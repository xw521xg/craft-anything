# 02 Production Bible — HINATA-B v1.0

## 角色表

| 项目 | 定稿规格 | 不可变锚点 | 可变范围 |
|---|---|---|---|
| 角色代号 | Hinata-B | 每段同一身份块、同一参考图 | 无 |
| 年龄呈现 | 青年/高中生风格动漫角色；保持非性感、日常叙事 | 不强调身体曲线 | 表情与视线 |
| 发型 | 暖金色长发，高位马尾，发长至腰附近，马尾由红色大蝴蝶结扎起；额前轻薄侧分刘海，两侧长碎发 | 暖金发色、长马尾、红色发结 | 发丝轻微随风，不改变长度/扎位 |
| 眼睛/脸 | 红色虹膜，柔和圆润脸型，细眉，小鼻、小嘴 | 红眼、脸型整体稳定 | 视线方向、轻微腮红 |
| 体态 | 纤细自然，站姿放松，肩部不耸 | 不突然改变身高/体型 | 重心轻微转移 |
| 气质 | 安静、温柔、略带内敛的日常浪漫 | 不做夸张表情 | 平静/略羞/浅笑 |
| 画风 | 高质量日系 2D 动画插画感，干净线稿，柔和赛璐璐阴影 | 全片同一画风 | 景深强度轻微变化 |

## 服装表

| 层次 | 固定细节 | 常见漂移点 / 检查 |
|---|---|---|
| 发饰 | 头顶偏后高马尾根部，深红色大蝴蝶结，双飘带 | 每段首帧确认结仍在画面内；不要让镜头裁掉马尾 |
| 外套 | 米 beige 纽扣开衫，长袖，罗纹袖口/下摆，略宽松 | 不变成棕色西装/校服外套；纽扣、针织纹理保留 |
| 内搭 | 藏青水手服翻领，领缘两道细白条 | 不变成普通衬衫领 |
| 胸饰 | 胸前大红色蝴蝶结 | 形状、位置、颜色固定，不省略 |
| 下装 | 深藏青/黑色格纹百褶裙，细红/浅灰格线 | 不变成纯色裙；裙褶方向自然 |
| 袜/鞋 | 黑色过膝袜；如参考构图未显示鞋则不主动补充鞋型 | 全身镜头可见时保持黑袜，不改变长度 |

## 场景表

| 场景 ID | 场景规格 | 推荐用途 | 避免 |
|---|---|---|---|
| S01 铁丝网栏杆·夕阳 | 屋顶/站台边安全栏杆、铁丝网、远处城市和电车；晚霞橙粉；背景轻虚化 | 主线 60s；已验证稳定 | 不更换城市/天气/时段；不让角色攀爬栏杆 |
| S02 天台·蓝天 | 混凝土矮墙、铁丝网、蓝天白云、校园远景 | 独立短段试验 | 坐姿仰头导致马尾出画；不作为 60s 主线 |
| S03 海边·落日 | 远处海面、暖色落日、轻风 | 单段试验，表情冻结 | 不叠加回头、挥手、跑动、强风、浪花特效 |

## 灯光表（写物理因果，不只写“唯美”）

| 场景 | 主光 | 补光/反光 | 连续性规则 |
|---|---|---|---|
| S01 夕阳 | 低角度夕阳从角色后侧（画面左后）打入，发丝有暖金轮廓光 | 天空漫反射柔和照亮脸部；栏杆/城市窗灯有少量橙色反射 | 全段保持光源方向、色温、时段一致；只允许天色缓慢变暗，不跳夜景 |
| S02 蓝天 | 高位太阳从画面左上方照射 | 天空冷白漫反射，脸部不要过曝 | 头发仍明确暖金，不洗成灰/白；不额外添加镜头光斑 |
| S03 海边 | 低角度落日侧逆光 | 海面暖色反射轻补脸 | 风力轻且稳定；不做突然强逆光/剪影 |

## 色彩锚点

- **头发**：warm golden blonde / honey gold（暖蜂蜜金），不是 pale blonde、ash blonde、silver、white；夕阳下可偏金橙，但不能整体变橘棕。
- **发结**：深红 / burgundy red；胸前蝴蝶结同色系、明显饱和红。
- **眼睛**：清晰红色虹膜（ruby red），不可变棕/粉/紫。
- **开衫**：浅米色/燕麦奶油色，不偏灰、不变深棕。
- **水手服**：深藏青，细白领线；格裙深蓝黑底，细红/灰格线。
- **S01 环境**：暖橙、珊瑚粉、紫粉云层；暗部仍能分辨衣服纹理。
- **S02 环境**：天空蓝、云白；人物头发保持暖金对比。

## 身份块定稿（英文版，逐段原样复用）

```text
HINATA IDENTITY LOCK — keep exactly the same character in every frame: a gentle anime girl with warm honey-golden blonde hair in a very long high ponytail reaching her waist, tied with a large deep-red bow; long side bangs framing her face; clear ruby-red eyes and a soft rounded face. She wears the same light beige buttoned knit cardigan with ribbed cuffs and hem over a navy sailor-collar school uniform with two thin white stripes, a large deep-red chest bow, and a dark navy pleated plaid skirt with subtle red and gray lines. Preserve her hair color, ponytail length and position, red hair bow, red eyes, face shape, outfit colors and garment details exactly. No hairstyle change, no missing bow, no outfit change, no extra accessories, no character redesign. 2D Japanese anime illustration, consistent clean line art and soft cel shading.
```

## 固定参考图使用规则

- 每段均上传同一张固定角色参考图：`/home/user/uploads/95025173-EFFB-463A-B8C2-784ABD54B164-photo-90A40946-CD8A-4C50-A478-25C127D77E14.jpg`（原始全身栏杆夕阳图）。
- 若 Muse 支持多参考：最多再加上一段最后一帧作“姿势/构图连续性”参考；身份参考仍放第一位。若只能一张，永远只用固定原图。
- 不用关键帧拼图作为角色参考（会把拼贴边界/多姿势带入）；拼图只用于人工验收。
- 建议每段开头明确“same girl as reference, same outfit”; 结尾明确“keep ponytail and bow fully inside frame”。
