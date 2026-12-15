# 03 · Muse 出片流水线（剧本 → 分镜 → 提示词 → 生成 → 验收 → 拼接）

版本 v1.0 · 2026-12-15

## 0. 分工原则（省额度的核心）

一句话：**Muse 只做“出图”和“出片”两件事，其余全部在 Arena Agent 侧完成。**

| 工作性质 | 谁做 | 为什么 |
|---|---|---|
| 写剧本、拆节拍、算时间码、写提示词、改提示词 | **Agent** | 纯文本，不消耗 Muse 视频额度；可反复迭代 20 版 |
| 看抽出来的帧、比对参考图、判一致性、写返拍结论 | **Agent（有视觉）** | Muse 不会给自己挑错 |
| 管理文件、命名、台账、拼接、转码、抽帧 | **Agent / 本地工具** | ffmpeg 一条命令的事 |
| 文生图（每段的**首帧**） | **Muse（出图额度）** | 首帧定死＝身份定死，这是最划算的一笔花费 |
| 图生视频（10s/段） | **Muse（视频额度）** | 唯一必须花的地方 |

**三条省钱铁律**
1. **不要**让 Muse 一边“构思”一边生成——构思阶段的每一次重试都是额度浪费。
2. **不要**用视频额度试构图。构图先用一张静帧试，静帧废了就改提示词，改完再出图。
3. **不要**让 Muse“多试几个版本给我挑”。要挑就在静帧阶段挑（便宜 20 倍）。

### 60 秒片子的额度预算

| 项目 | 数量 | 说明 |
|---|---|---|
| 文生图（首帧） | 6 张 + 备用 3 张 | 每段 1 张，废 0.5 张/段 |
| 图生视频 | 6 段 + 备用 3 段 | 按 1.5 take/段 计 |
| **合计** | **9 张静帧 + 9 段视频** | 一次 pass 的理想值是 **6+6** |

---

## 1. 流水线总表

| # | 步骤 | 执行者 | 输入 | 产出文件 | 格式 |
|---|---|---|---|---|---|
| P0 | 立项 | Agent | 需求 | `00_brief.md`（logline、时长、光型、造型 state、交付规格） | md |
| P1 | 剧本 | Agent | brief | `script.md`（分场、时间码、每 10 秒一个 beat） | md |
| P2 | 分镜表 | Agent | script | `shotlist.csv`（每行一段：景别/机位/动作/首帧描述/尾帧状态） | csv |
| P3 | 提示词 | Agent | shotlist + Bible | `prompts/S01.txt …`（8 块结构，可直接复制） | txt |
| P4 | 首帧生图 | **Muse** | S0X 的首帧描述 + 身份参考图 | `refs/S0X_FIRST.png`（608×1376） | png |
| P5 | 首帧验收 | Agent | 首帧 vs 参考图 | 通过→进 P6；不过→**改 P3 提示词**，回 P4 | 勾选 `qc/` |
| P6 | 图生视频 | **Muse** | `refs/S0X_FIRST.png` + `prompts/S0X.txt` | `out/S0X_takeNN.mp4` | mp4 |
| P7 | 抽帧质检 | Agent | mp4 | `qc/S0X_takeNN/f00.png … f90.png`（0/25/50/75/95%） | png |
| P8 | 验收判定 | Agent | 抽帧 + 05 清单 | `qc/S0X_takeNN/VERDICT.md`（PASS / RETAKE+原因） | md |
| P9 | 记录结束状态 | Agent | PASS 的 take | `state/S0X_LAST.png` + `state/continuity.csv` 追加一行 | png + csv |
| P10 | 拼接交付 | Agent | 6 个 PASS mp4 | `final/film_v1.mp4`（1080×2432, 24fps, 混音后） | mp4 |
| P11 | 归档 | Agent | 全部 | `archive/HINATA_60s_v1/`（打包） | zip |

> 说明：**P4 首帧是本方案与“直接图生视频”的最大区别。** 参考图只保证“她是谁”，首帧保证“这一段的第一帧长什么样”。两件事分开做，模型在 10 秒里要负责的事情只剩“动”，漂移量直接下降一个档。

---

## 2. 每步到底怎么做

### P0 立项（Agent，10 行以内）
产出 `00_brief.md`：
```markdown
片名：归途，六点二十
时长：60s（6 × 10s） ｜ 画幅：608×1376 → 交付 1080×2432
光型：L1 夕照逆光（全片唯一） ｜ 时间：18:20（全片唯一）
造型：W-B 扣好（全片唯一）
POV：镜头即「他」的视线，全片不出现第二个人
一句话：她每天在同一时间经过同一座天桥，只为等那班车经过。
```

### P1 剧本（Agent）
按 **10 秒 = 一个 beat** 写，不要按“镜头”写。60 秒就是 6 个 beat，写第 7 个就砍。
每个 beat 必须能回答：**她在哪、做什么、观众看到什么变化。**

### P2 分镜表（Agent → csv）
表头固定（见 `templates/shotlist.csv`）。一行的字段就是后面提示词的全部素材，写完这张表，提示词只是“填充”。

关键列：
- `景别`：full / medium / medium close / close
- `机位旋转`：0° / 15° / 30°（>45° 打回重写）
- `动作`：只能 1 个动词短语
- `首帧`：一句话描述我们要的那张静帧
- `尾帧状态`：这一段结束时她的姿态/朝向/表情，下一段必须从这里起
- `接头`：`切`（新机位，重新出首帧）或 `接`（用上段尾帧当首帧）

### P3 提示词（Agent → txt）
用 `04_提示词规范与模板.md` 的 8 块模板。每段一个 txt，**一个文件只放一段**（复制粘贴时不会串行）。
硬指标：长度 180–260 词英文，含禁止项。

### P4 首帧生图（Muse）
- 输入：身份参考图（单张，主锚）+ 首帧描述（就是 `shotlist.csv` 的“首帧”列 + FULL/MID 身份块 + 场景块 + 光块）
- 参数：竖版 608×1376，`no text`，不加滤镜
- 一次只生成 1 张；不满意改一句再生成，**不要在视频上试**
- 存为 `refs/S0X_FIRST.png`

### P5 首帧验收（Agent）
只查 6 项（详见 05）：脸、马尾红结、胸前红结、领子白条数、光方向、构图头位。
**首帧错一项，后面 10 秒一定错。**这一关不过，绝不进 P6。

### P6 图生视频（Muse）
- 输入：`refs/S0X_FIRST.png` 作为**起始帧**；`prompts/S0X.txt` 全文
- 如果 Muse 有 seed 参数：每段固定一个 seed 并记进台账（同一段返拍时不要变 seed，先只改提示词）
- 一次生成 1 条，拿到就抽帧，不要连续生成 3 条再挑（会记不清哪条是哪条）

### P7 抽帧质检（Agent / 本地）
```bash
# 0/25/50/75/95% 五帧，拼成一张对比图
ffmpeg -i out/S01_take01.mp4 -vf "select='eq(n\,0)+eq(n\,0.25*N)+eq(n\,0.5*N)+eq(n\,0.75*N)+eq(n\,0.95*N)'" \
  -vsync 0 qc/S01_take01/f%02d.png
ffprobe -v error -show_entries stream=width,height,r_frame_rate,nb_frames -of default=nw=1 out/S01_take01.mp4
```
- 5 帧看状态；**再抽 10 帧/秒看运动**（有无闪烁、抖动、嘴部抽动），但这只在 5 帧过关后做，避免浪费注意力。

### P8 验收判定（Agent）
填 `qc/S0X_takeNN/VERDICT.md`，用 05 的清单打分。结论只有三种：`PASS` / `RETAKE(原因码)` / `REPLAN(拆分或换机位)`。

### P9 记录结束状态（Agent）
- 导出 95% 帧 → `state/S0X_LAST.png`
- 追加一行到 `state/continuity.csv`（12 列，见 05）
- 若下一段接头是 `接`，把这张图作为下一段的首帧（或第二参考图）

### P10 拼接（Agent / 本地）
```bash
# 1. 统一规格
for f in out/S*_PASS.mp4; do
  ffmpeg -i "$f" -vf "scale=1080:2432:flags=lanczos,fps=24,noise=alls=3:allf=t" \
         -c:v libx264 -crf 16 -pix_fmt yuv420p "final/$(basename ${f%.mp4})_1080.mp4"
done
# 2. 硬切拼接（同场景/同光型，不需要叠化）
printf "file '%s'\n" final/S*_1080.mp4 > final/list.txt
ffmpeg -f concat -safe 0 -i final/list.txt -c copy final/film_silent.mp4
# 3. 混音（音乐 + 每段的音效：列车、风、脚步）
ffmpeg -i final/film_silent.mp4 -i audio/mix.wav -c:v copy -c:a aac -shortest final/film_v1.mp4
```
- 哪两段之间叠化：**只在“同机位但尾帧有小漂移”时**用 6–8 帧叠化遮一下；其余硬切。
- 交付：`final/film_v1.mp4`（1080×2432, 24fps, H.264 CRF16, AAC 192k）。

### P11 归档（Agent）
`archive/HINATA_60s_v1/`：`prompts/`、`refs/`、`state/`、`qc/VERDICT*.md`、`final/film_v1.mp4`、`Bible 版本号`。
下一步做系列片时直接复制这个目录，只换剧本与场景。

---

## 3. 目录结构（照建即可）

```
muse-hinata/
├── 00_brief.md
├── script.md
├── shotlist.csv
├── prompts/        S01.txt … S06.txt   ← 复制粘贴用
├── refs/           S01_FIRST.png …      ← Muse 出的首帧
├── out/            S01_take01.mp4 …     ← Muse 出的视频
├── qc/             S01_take01/{f01..f05.png, VERDICT.md}
├── state/          S01_LAST.png, continuity.csv
├── final/          film_v1.mp4
└── archive/
```

---

## 4. 一轮实际耗时（参考）

| 步骤 | 人工/Agent 时间 | Muse 等待 |
|---|---|---|
| P0–P3 全 6 段 | 40–60 min | 0 |
| P4–P5 首帧 | 15 min | 6 张 |
| P6 视频 | — | 6 段 |
| P7–P9 | 20 min | 0 |
| P10 拼接混音 | 20 min | 0 |

60 秒片 ≈ 半天。**时间几乎全花在 P3 提示词上，这也是唯一值得花时间的地方。**

---

下一份：`04_提示词规范与模板.md`
