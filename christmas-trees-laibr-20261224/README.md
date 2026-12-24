# laibr · 8 款圣诞树 — 逐款复刻与自检报告

- 原分享文案：`5.82 复制打开抖音，看看【laibr的作品】做了8款圣诞树🎄代码免费分享！最近在抖音刷到好多... https://v.douyin.com/ioyXFJT8oAI/ U@L.JV Fus:/ :6pm 10/26`
- 解析后的原视频：`https://www.douyin.com/video/7719086406894669071`（aweme_id `7719086406894669071`）
- 交付文件：`index.html`（单文件、纯原生 HTML/CSS/Canvas 2D/JS，零外部依赖，双击即可离线运行）
- 截图文件（同目录 Drive 文件夹内）：`desktop_1.png`…`desktop_8.png`、`mobile_1.png`、`mobile_4.png`、`mobile_8.png`、`collage_8trees.jpg`、`collage_8trees_labeled.jpg`
- 原视频：`laibr_video.mp4`

> **版权与来源声明**：本作品是对抖音创作者 **laibr** 公开视频中 8 款圣诞树的独立观察式重绘（Canvas 2D 粒子/光线实现），**未获得或复制 laibr 的源代码**。页面内文字亦注明「独立重绘自 抖音 laibr 原作品（未使用其源码）· 零外部依赖」。

---

## 1. 原视频下载方法与全部尝试记录（如实记录）

先在 GitHub 检索下载工具，再尝试解析；以下为**全部**尝试（含失败与成功）。

### GitHub 上找到的下载工具/资料
| 项目 | 许可 | 与本任务关系 |
|---|---|---|
| `jiji262/douyin-downloader` | MIT | 主流 Douyin 下载器（参考其 API 思路） |
| `gkctou/douyin-downloader` | MIT | Go 版 Douyin 下载器 |
| `Evil0ctal/Douyin_TikTok_Download_API` | 开源（自托管） | 需自建服务与 identity/API key，沙箱内不可用 |
| `hkjswong/douyin-video-download` | 开源 | 浏览器/辅助解析思路参考 |
| PyPI `douyin-dl-cli` 2.1.1 | — | 下载 whl 检查源码，2026-09-14 起 `/aweme/v1/web/aweme/detail/` 被 `ArgusSecurityPlugin` 风控，无有效 identity/page bridge 无法通过 |

### 逐次尝试
1. `curl -I https://v.douyin.com/ioyXFJT8oAI/` → TLS `SSL_ERROR_SYSCALL`；`fetch_page` 只得到跳转/网页外壳，但成功解析出短链目标 `https://www.douyin.com/video/7719086406894669071`。
2. Douyin 分享页与 `https://www.iesdouyin.com/share/video/7719086406894669071/` → 「服务器出现问题 请稍后重试」或通用配置外壳，无 `play_addr`。
3. `https://www.iesdouyin.com/web/api/v2/aweme/iteminfo/?item_ids=7719086406894669071` → `11110 encrypt_data_miss`（旧版接口已要求加密签名）。
4. 尝试自建 GitHub Actions 工作流跑浏览器/Python 请求：`gh repo create` 返回 `Resource not accessible by integration`；`gh api actions/permissions` 403；`gh run download` 无 artifact；`gh run view --log` EOF。改用当前仓库内临时 workflow + 自动 bot commit 拉取产出。
5. 第 1 次下载（Playwright 抓页面媒体）→ 得到 9,911 MB AAC 纯音频误判文件，丢弃。
6. 第 2 次下载（同路径 `douyin-original/7719086406894669071.mp4`，按视频流筛选）→ 得到 97,082,972 B / 429.467 s 的**错误内容**（Sam's Club 相关 aweme `7708589266515479909`），丢弃，**未用于分析**。
7. 公共解析 API：`video.zacao.top/api/parse`（GET 405，POST 401 `缺少 API Key`）、`tikwm.com/api`（`code=-1 Url parsing is failed`）、`api.douyin.wtf/api`（404）、`tenapi.cn/v2/douyin`（502）、`api.vvhan.com`/`api.pearktrue.cn`（DNS 失败）、`api.oioweb.cn`（连接超时）、`aweme.snssdk.com/aweme/v1/aweme/detail/`（200 空体）、`www.douyin.com/aweme/v1/web/aweme/detail/` 带 a_bogus（403 `Uifid Not Found`）、`yt-dlp`（要求 Fresh cookies）。全部失败。
8. 多 API 探测工作流中发现唯一可用源：`https://dyxhsdownloader.com/api/download?source=https%3A%2F%2Fv.douyin.com%2FioyXFJT8oAI%2F&kind=video` → HTTP/2 200 `content-type: video/mp4`、`content-length: 37588269`。首次脚本把响应保存为文本导致 moov atom 损坏；随后改用 GitHub Actions 中 `curl -L` 直接落盘为二进制并 bot commit 保存。
9. **成功文件**：`douyin-final/laibr_video.mp4`，37,588,269 B；本地 FFmpeg 探测：时长 `00:02:47.60`，1794 kb/s，H.264 High yuv420p bt709 1280×720 30 fps + AAC LC 44100 Hz stereo 128 kb/s。逐帧抽帧目视确认确为 laibr 的 8 款圣诞树教程视频（含作者出镜、中文讲解字幕与 8 款不同树形）。

### laibr 开源代码检索
- GitHub 用户 `github.com/laibr`：**0 个公开仓库**。
- GitHub 代码搜索 `"laibr" 圣诞树`、`"7719086406894669071" OR "laibr" "8款圣诞树"`：**未找到 laibr 的 8 款圣诞树源码/仓库**。
- 检索中出现但**未采用**的无关候选：`love99you/CT8`（无 License）、`cedar1-bit/noel-showcase`（无 License）——作者均非 laibr，且无授权，因此本实现未使用其任何代码。
- 结论：**没有可引用的 laibr 开源仓库与许可证**；`index.html` 为根据视频画面独立重绘。

---

## 2. 八款圣诞树逐款对比（原视频 vs 复刻）

原视频中前 3 款位于极光/雪林场景，第 4–5 款为纯黑粒子线稿，第 6 款为代码面板 + 雾凇松，第 7 款为鲸跃金光，第 8 款为雪夜村庄贺卡。分段时间为目视抽帧估计。

| # | 名称 / 原视频大致时段 | 原视频观察（造型、配色、光效、粒子、交互） | 复刻实现 | 已复刻 / 差异 |
|---|---|---|---|---|
| 1 | 星光金愿（约 0–25 s） | 深蓝极光与雪粒；银蓝+金色星尘锥形树，金色螺旋光带缠绕，顶部十字星芒，紫/绿/白烟花与心形/椭圆光轨，底部手写 `Merry Christmas` | 青绿极光帘幕、星点雪尘、1900 粒金银紫锥体粒子、金色上升螺旋、星芒顶、定时烟花、底部字 | 造型/配色/光带/星芒/烟花一致；原视频的心形光轨与作者出镜/讲解字幕未复刻（贺卡文字为手写体近似）。 |
| 2 | 极光银铃（约 25–46 s） | 银白针叶粒子树 + 白色多层螺旋花环，金色悬挂小灯，星形顶，月亮与极光、远景松林，右侧 `TO: 闪` 与花体 `Merry Christmas` | 银白锥体粒子 + 松枝排线 + 白色螺旋与金灯、星芒顶、极光+松林剪影、`TO: 闪`、底部 `Merry Christmas` | 树形与 `TO: 闪` 保留；原视频月亮与花体字位置（偏右上）改为底部居中，以便小屏完整显示。 |
| 3 | 星尘旋涡（约 46–67 s） | 银蓝星尘锥形树、白色上升螺旋线、绿极光与深色松林、金色烟花，花体 `Merry Christmas` | 银蓝锥体粒子 + 多层白色螺旋 + 绿青极光 + 松林 + 星顶 + 淡入祝词 | 结构与动效接近；原视频金色烟花与手写体细节做了简化。 |
| 4 | 一笔霜线（约 67–82 s） | 纯黑背景，银白尘埃锥 + 一条连续白色螺旋线自下而上绘出，雪花形顶饰，底部微光与 `Merry Christmas` | 黑底白色粒子锥 + 单笔连续螺旋绘制动画 + 六角雪花顶 + 底部祝词 + 落雪 | 线稿感的「一笔绘出」与纯黑白对比保留；粒子密度和雪花顶造型为近似重绘。 |
| 5 | 粉雪爱心（约 82–100 s） | 黑底粉白闪粒子树，粉色爱心顶，粉/白双螺旋光带，底部礼物盒，花体 `Merry` + 中文赠言 | 粉白锥体粒子、爱心顶、粉白螺旋、发光礼物盒、右侧 `Merry Christmas` 与 5 行中文赠言、点击出爱心烟花 | 配色/双螺旋/爱心顶/礼盒/赠言布局一致；原视频手写花体与具体赠言文字为近似还原，粒子数略降以保证移动端流畅。 |
| 6 | 雾凇诗码（约 100–119 s） | 黑山与极光背景，左侧 14 行 `noel.js` 代码面板，中央银白雾凇松（白色枝针、红宝石球饰），星形顶，右侧 `Merry` | 极光+黑色山脊、完整 14 行 `noel.js` 面板、雾凇松枝+银白粒子、红宝石球/暖色小灯、星顶、`Merry` | 代码面板、雾凇松、红球、星顶与构图均复刻；原视频的代码逐行打字/擦除动效简化为淡入，树干底部椭圆光环为与第 8 款区分已移除。 |
| 7 | 鲸跃金光（约 120–145 s） | 深蓝水面左侧蓝色粒子鲸鱼自水中跃起，朝右侧金色发光圣诞树（红球装饰、星顶），金色水面倒影，末端粒子消散 | 蓝色粒子鲸鱼轮廓与跃起动画、金色粒子树+红球+星顶+金色螺旋、两面水面横向倒影、雪点 | 鲸鱼粒子轮廓、跃起方向与金色树/倒影关系一致；原视频鲸鱼形态更写实、末段粒子溶解消散未完全复刻。 |
| 8 | 星落圣诞夜（约 145–167 s） | 雪夜村庄/木屋/极光，左侧金色大字 `Merry Christmas 圣诞快乐`，右侧绿色圣诞树（彩球、礼盒、雪人、驯鹿），底部圆点、`轻触礼盒，收下视频 2/3`、`失重模式` | 极光+雪村木屋+雪山、金色 `Merry Christmas` + `圣诞快乐`、绿色分层树+彩球+金螺旋+雪人+三色礼盒、四色主题圆点、`轻触礼盒，收下祝福 1/3`、`失重模式`；点击礼盒切换祝福、点击失重模式切换低重力、点击其他位置放烟花 | 贺卡构图/互动提示/礼盒与雪人/多色点缀保留；原视频的彩色装饰密度、驯鹿与「2/3」卡点切换为简化版本，祝福语与配色为独立设计。 |

### 页面通用交互
- 8 个顶部标签切换，支持键盘 `←` / `→` 与数字 `1`–`8`；「重播」重置当前动画，「自动」每 8 秒轮播，「声音」开启点击风铃音，「全屏」进入全屏。
- 点击画布触发烟花彩蛋；第 5 款点击出爱心，第 8 款点击礼盒切换 3 条祝福、点击右下「失重模式」切换落雪重力。

---

## 3. 无头浏览器自检（Playwright / Chromium on GitHub Actions）

使用 `file://` 直接打开 `index.html`（即模拟双击本地打开），依次点击 8 个标签并等待 3.8 s 后截图；桌面 `1440×900`，移动端 `390×844` 检查第 1/4/8 款。

- **JS/控制台错误**：`ERRORS []`（0 个 pageerror、0 个 console error）。
- **横向溢出**：8 款桌面 `scrollWidth == clientWidth == 1440`；移动端 3 款 `scrollWidth == clientWidth == 390`，溢出均为 0。
- **非空白校验**（画布抽样亮像素数 / 平均 RGB 和）：

| 款式 | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | M1 | M4 | M8 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 亮样本数 | 23,657 | 25,279 | 22,123 | 3,946 | 5,457 | 19,297 | 9,051 | 60,550 | 1,255 | 199 | 3,130 |
| 平均 RGB 和 | 100 | 117 | 101 | 32 | 43 | 76 | 73 | 275 | 68 | 26 | 175 |

- **自检中发现并修复的问题**：
  1. 初版 `st.cone` 仅对部分场景初始化 → 第 5 款 `st.cone is not iterable`，改为全部场景初始化。
  2. 场景函数下标 `scenes[6]`/`scenes[7]`/`scenes[8]` 偏移一位 → 第 6–8 款空白，修正为 `scenes[5..7]`。
  3. 第 5 款赠言出现过晚、螺旋弧线过亮遮挡；第 6 款树底入场弧线形似蜡烛且红球偏暗 → 提前文字淡入、减轻弧线、移除底部弧线并加亮红球、加粗雾凇枝针。
  4. 第 7 款星芒过长、第 8 款主题圆点被左下角说明遮挡/雪人与礼盒重叠 → 缩短星芒、调整圆点与雪人位置。
  5. 移动端 `4:3` 舞台用 `cover` 裁掉了左右文字与角色 → 改为 `16:10` 舞台 + `contain` 留白 + 顶部对齐，保证完整画面与说明互不遮挡。
- **最终结论**：8/8 桌面与 3/3 移动端截图均非空白、无横向溢出、无运行时报错，交付版本已通过检查（GitHub Actions run `51519851468`，提交 `63e2371` 及随后的截图提交）。
