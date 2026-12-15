# 02 · Production Bible — HINATA-01（柊 日向）

版本 v1.0 · 2026-12-15 · 适用：Muse 图生视频（608×1376 竖版，10s/段）
用法：**本文件是全案的唯一真源（Single Source of Truth）**。改任何一条，必须同步改 `identity/IDENTITY_LOCK.txt` 和所有 `prompts/*.txt`。

---

## 0. 角色总览（Character Card）

| 项 | 值 |
|---|---|
| 内部 ID | `HINATA-01` |
| 名字（代号，可改） | 柊 日向 / Hiiragi Hinata |
| 年龄读感 | 17 岁，高二 |
| 身高 / 头身比 | 158cm / **7.2 头身**（禁止幼化到 6.5 头以下） |
| 体态 | 肩窄、锁骨清楚、颈长 0.32 头（**不许超过 0.35**）、手腕细 |
| 性格一句话 | 话少、慢热、习惯先看着别人再决定要不要笑 |
| **表演签名** | **半垂眼＋目光偏轴＋嘴角平（甚至微垂）**。全片最大表情幅度 = “嘴角上扬 1 步”，不许露齿 |
| 动作签名 | 走路时手在身后或插进袖口；看人先看别处再抬眼；被风吹到会先眯眼 |
| 声音（后期用） | 轻声、尾音下沉，几乎不笑出声 |

---

## 1. 角色表（外观逐项，可直接喂提示词）

| 部位 | 定稿描述（中文） | English tag（提示词用） | 禁止 |
|---|---|---|---|
| 发色 | 蜜金色（#E4B267），高光 #F8DCA4，暗部 #B07A3C | honey-blonde hair | 偏橙 / 偏亚麻灰 / 挑染 |
| 发长 | 后发放到肩胛骨下缘 | long straight hair to below the shoulder blades | 超长到腰 / 短发 |
| 刘海 | 直刘海、中线略微偏分，**两缕细侧发垂到锁骨** | straight fringe with a slight center part, two thin cheek locks to the collarbone | 斜刘海 / 齐耳 / 无侧发 |
| 马尾 | **高位**，扎在**右耳后上方**，尾长 55cm，发梢微卷 | HIGH ponytail tied behind the right ear, tail to the right shoulder | 双马尾 / 低马尾 / 侧编发 / 丸子头 |
| 发饰 | 一个大号**深红缎带蝴蝶结**（#A8232C），结宽约 9cm | large dark-red ribbon bow | 发夹 / 发箍 / 换色 / 变细 |
| 眼睛 | 绯红瞳（#D63B42），外圈深红（#8E1B26），**半垂眼**，外眼角微下垂，上睫毛线较重 | crimson-red eyes, half-lidded, slightly downturned outer corners | 大圆眼 / 星形高光 / 双高光 / 变紫 |
| 眉毛 | 细、平、比发色深一点（#B98A4E） | thin straight light-brown brows | 粗眉 / 拱眉 |
| 皮肤 | #FCE6D2，阴影 #E3B79E | fair warm skin | 冷白皮 / 高饱和 |
| 腮红 | **几乎没有**，只在微笑时颧骨上 10% 强度 | almost no blush | 明显红晕 / 鼻尖红 |
| 脸型 | 小鼻、短而下巴尖、嘴小，唇线平到微垂 | small nose, soft short chin, small level mouth | 长下巴 / 尖耳 / 大嘴 |
| 耳 | 正常大小，不外扩 | normal ears | 精灵耳 / 大耳 |
| 手 | 细、指节清楚（**尽量不出现**） | — | 手心朝镜头 / 抓细网 |

> 参考图里右胯下摆处有一个**米白十字小刺绣**——这是极好的“隐藏签名”。只在近景/特写时写进提示词（`a tiny ivory cross-stitch above the hem on her right hip`），远景不要写，免得模型到处乱放假刺绣。

---

## 2. 服装表（Wardrobe States）

**一次只用一个 state，整支片子不许换。** 换 state = 观众读成“换了一天”。

### W-B「扣好」· 本片默认
```
beige knit cardigan buttoned closed with three cream buttons, ribbed hem band, ribbed cuffs,
no pockets, small ivory cross-stitch above the hem on her right hip;
white sailor blouse underneath, only the navy collar visible: navy collar with two thin white stripes;
one large dark-red butterfly bow pinned at the centre of the chest, 1.1× neck width;
navy tartan pleated skirt (navy ground, thin red and cream lines, 24 pleats, hem at mid-thigh);
black knee socks; dark-brown leather loafers
```
- 用它的理由：与参考图**完全同构**，身份一致性最高；已验证的栏杆配方就是这套。

### W-O「敞开」
```
beige knit cardigan worn open, white sailor blouse visible underneath with the navy two-stripe collar,
same dark-red chest bow sitting on the blouse, same skirt / socks / shoes
```
- 只在天台类场景用（`01-天台蓝天` 实测用的是这套）。

### W-C「袖口卷起」（备用，用于需要手部入镜的段）
```
same as W-B, cardigan cuffs pushed up to the mid-forearm, forearms bare
```
- 作用：把“手”从袖管里解放出来，反而降低“袖子变管子”的塌陷。

### 服装禁止清单（每段都写）
```
no pockets, no hood, no scarf, no extra bow, no extra hair accessory, no gloves,
no change of skirt, no jacket, no bag strap crossing the chest
```

---

## 3. 场景表（Scenes，锁定可复用）

| ID | 名称 | 时间 | 主视觉 | 必写元素 | 禁写元素 | 已验证 |
|---|---|---|---|---|---|---|
| `S1` | 高架天桥栏杆 | 18:20，太阳离地平线 5° | 铁丝网、脚下高架轨道、驶过的列车、城市天际线 | 菱形铁丝网、**顶栏在胸口高度**、列车带红腰线 | 海、山、雪、夜景霓虹 | ✅ |
| `S2` | 天台 | 13:40 | 水泥矮墙、围网、饱和蓝天空＋积云 | 水泥台面、围网、远处校舍屋顶 | 海、栏杆外的高楼 | ✅（光型需重做） |
| `S3` | 校门 | 18:10 | 铁艺校门、银杏、逆光尘埃 | 校门柱、落叶、夕光斜射 | 学生群演（多人会毁一致性） | ❌ |
| `S4` | 商店街 | 18:12 | 卷帘门、自动贩卖机、湿沥青反光 | 贩卖机的白色冷光（唯一冷光源） | 招牌文字（会乱码） | ❌ |
| `S5` | 高架下的通道 | 18:15 | 桥墩、斑马线、头顶梁的影子 | 头顶梁、被列车影子扫过的地面 | 车流特写 | ❌ |
| `S6` | 天桥楼梯 | 18:18 | 铁扶手、两级一亮的逆光 | 楼梯踏步、扶手、顶部出口的光 | 其他人 | ❌ |
| `S7` | 海边堤防 | 18:35（日落） | 海面反光带、堤防台阶 | 反光带、远处防波堤 | 船只特写 | ⚠️ 表情不稳，待重建 |

### 场景通用铁律
1. 场景里的**大结构**（栏杆高度、门的宽度、台阶数）必须写进提示词，否则它每段自己缩放。
2. **不要写任何文字招牌**（中/日/英都会乱码）。需要“街感”就写 `glowing vending machine`、`closed shutters`。
3. 人群一律写 `empty street, no other people`——多一个人就多一个崩点。

---

## 4. 灯光表（Lighting Setups）

每段只准用一个 setup ID。**光型写在提示词里的是物理项，不是形容词。**

### `L1` 夕照逆光 ← 本片唯一主光型
| 项 | 内容 |
|---|---|
| 主光 | 太阳在画面左后 160°，高 5°，2700K，硬光 |
| 补光 | 天空漫射，冷紫 6500K，强度 25% |
| 轮廓 | 发丝与肩线一道 1px 金色边（`#FFC46B`） |
| 实用光 | 列车车窗 3000K、远处城市窗点 |
| 暗部 | 保留紫罗兰调，不许提亮成灰 |
| **一句话贴进提示词** | `low sun 5° above the horizon behind her left shoulder, 2700K hard backlight; a thin golden rim on every hair strand and her shoulder line; cool violet 6500K skylight filling the shadow side at 25%; train windows 3200K as practical lights; shadows keep a violet cast` |
| 10 秒契约 | `the sun does not move and the sky colours do not change during the shot; only hair and skirt move` |

### `L2` 顶光蓝天（仅用于“回忆/白天”插叙）
`sun 65° high behind upper-left, 5600K hard; warm concrete bounce 4800K at 30%; shadows short and blue; no lens flare unless specified`

### `L3` 暮色海面
`sun already below the horizon, 1900K orange band on the horizon, 8000K blue ambient on her shadow side, a specular path on the water`

### `L4` 窗光（室内备用）
`single soft window at frame right, 5200K, ratio 4:1, dust in the beam`

### 灯光禁止
`no lens flare, no bokeh balls, no god rays, no colour shift, no brightness change, no flicker`

---

## 5. 色彩锚点（Colour Anchors）

调色和提示词都以此为准。**一帧内饱和色不超过 3 个**（本片：蜜金 / 深红 / 藏青）。

| 元素 | Hex | 备注 |
|---|---|---|
| 发 底/亮/暗 | `#E4B267` / `#F8DCA4` / `#B07A3C` | 暗部不许压成棕色 |
| 瞳 | `#D63B42`，外环 `#8E1B26` | 不许偏紫或偏橙 |
| 肤 / 肤色阴影 | `#FCE6D2` / `#E3B79E` | 肤色饱和度上限：别让脸变成橙色 |
| 开衫 / 阴影 / 罗纹 | `#DCC7A4` / `#B79A78` / `#CBB491` | 逆光下也不许过曝成白 |
| 水手领藏青 / 白条 | `#2C3358` / `#F3F1E8` | 白条恒为 2 条 |
| 胸前结 / 缎带 | `#A8232C` | 唯一的“品牌红” |
| 裙底 / 格线 | `#2B3054` / `#7C2A33` + `#E8E0CC` | 格纹尺度恒定 |
| 逆光轮廓 | `#FFC46B` | |
| 天空渐变（夕） | 天顶 `#6E3B7A` → 中 `#E4536F` → 地平线 `#FF7A3C` | 三段写死，不许糊成一片橙 |
| 天空（昼） | `#2E7BD6`，云 `#FFFFFF`，云影 `#B9CDE8` | |

**全局分级**：黑位微抬（+3），高光柔滚降，肤色保护开启，颗粒 3%，**不加暗角，不加光晕**。

---

## 6. 镜头语言规则（竖屏 608×1376）

| 参数 | 上限 | 说明 |
|---|---|---|
| 单段景别变化 | **≤1.5×** | 中景→中近景可以；中景→脸部特写不行 |
| 单段机位旋转 | **≤45°** | 超过就进入“重新发明服装”区间 |
| 单段动作数 | **1 个**（最多 1 个 + 1 个微反应） | 第 2 个动作只能在 7s 前完成 |
| 人物占画面高 | 中景 60–70%，中近 75–85% | |
| 头顶留白 | 8–12%（仰头姿势给 15%） | |
| 身份锚在框内 | **至少 1 个，优先马尾红结** | 硬性 |
| 切点 | 每段结束在“动作完成 + 静止 0.5s” | 便于接尾帧 |

**景别词典**（提示词用词）：
- `full shot`（全身，人物 55%）
- `medium shot, from the waist up`（中景，主力）
- `medium close-up, head and shoulders`（中近，含马尾红结）
- `close-up on her face`（**限用，全片 ≤1 次，用于结尾**）

---

## 7. 身份锁定块 · 定稿版 v1.0

> 三个长度版本。**FULL** 用于新镜头首段/新场景；**MID** 用于同场景接力；**TAG** 用于尾帧接续或提示词超预算时。
> 文本文件：`identity/IDENTITY_LOCK.txt`

### 7.1 FULL（约 160 词，逐字复制，不要改写）

```
IDENTITY — HINATA (fixed, do not redesign):
A 17-year-old Japanese schoolgirl, 158 cm, 7.2-head proportion, slim build, slender neck.
Hair: honey-blonde (#E4B267) long straight hair to below the shoulder blades; straight fringe with a
slight centre part; two thin cheek locks falling to the collarbone; a HIGH ponytail tied behind her
right ear with one large dark-red (#A8232C) ribbon bow, the tail falling onto her right shoulder.
Eyes: crimson-red iris (#D63B42) with a darker crimson rim, half-lidded relaxed gaze, slightly
downturned outer corners, one hard catchlight; thin straight light-brown brows; almost no blush.
Face: small nose, soft short chin, small mouth with a level or very slightly downward lip line;
calm and reserved, never a big grin, never showing teeth.
Wardrobe: beige knit cardigan (#DCC7A4) buttoned closed with three cream buttons, ribbed hem band,
no pockets; navy (#2C3358) sailor collar with two thin white stripes over a white blouse; one large
dark-red butterfly bow pinned at the centre of her chest; navy tartan pleated skirt; black knee socks;
dark-brown loafers.
Keep this exact face, hair, ribbon and costume in every frame.
```

### 7.2 MID（约 60 词，同场景接力用）

```
HINATA: 17-y-o schoolgirl, honey-blonde long straight hair, straight fringe, two collarbone-length
cheek locks, HIGH ponytail behind the right ear with a large dark-red ribbon bow, crimson-red
half-lidded eyes with slightly downturned corners, thin straight brows, level small mouth, almost no
blush; beige buttoned knit cardigan, navy two-stripe sailor collar, one large dark-red chest bow,
navy tartan pleated skirt. Keep her identical in every frame.
```

### 7.3 TAG（约 30 词，尾帧接续/预算紧张用）

```
honey-blonde HIGH ponytail with a large dark-red ribbon bow, crimson-red half-lidded eyes, beige
buttoned knit cardigan, navy two-stripe sailor collar with one large dark-red chest bow, navy tartan
pleated skirt.
```

### 7.4 身份块使用规则
1. **逐字复制**，不改词序、不换同义词（`half-lidded` 不许改成 `sleepy eyes`）。
2. 身份块**永远放在提示词第 2 块**（第 1 块是参考图说明），**禁止项永远放最后**。
3. 换场景/换光型 → 用 FULL；同场景第 2 段起 → 用 MID；用上一段尾帧起手 → 用 TAG。
4. 每次实测通过后，把“实际有效的措辞”回写进本文件并升版本号（v1.1…），**不要凭感觉改**。

---

## 8. 角色禁止清单（Negative，每段必带）

```
no redesign, no chibi, no shorter legs, no longer neck, no big round eyes, no heavy blush,
no teeth, no big smile, no wink, no twin tails, no low ponytail, no bun, no hair accessory,
no extra bow, no pockets, no open chest, no other people, no text, no subtitle, no watermark,
no lens flare, no brightness change, no colour shift, no camera cut, no zoom, no slow motion
```

---

## 9. 版本记录

| 版本 | 日期 | 改动 |
|---|---|---|
| v1.0 | 2026-12-15 | 首版：基于两段实测关键帧建立，W-B 为默认造型，L1 为唯一主光型 |
