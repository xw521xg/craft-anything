# 塔图姆兔兔 MV 复刻 · Arena 版

纯代码逐帧合成（Node + @napi-rs/canvas），未使用图生视频，也未贴原片画面；所有角色、背景、道具都由代码绘制。个人预览用途。

- `BREAKDOWN.md` 原片逐镜拆解表
- `src/util.js` 缓动、噪声、手绘墨线、蜡笔笔触、节拍表
- `src/person.js` 男孩、女孩、幽灵、手部特写
- `src/world.js` 分层世界与视差摄像机
- `src/props.js` 房间、酒吧、泡泡、雨、胶片、星星路等
- `src/stage.js` `src/shots_a.js` `src/shots_b.js` 36 个分镜
- `src/subs.json` 字幕文本与起止
- `src/render.js` `render.sh` 逐帧渲染与合成；`verify.py` 成片解码自检

运行：

1. `npm install`
2. 把站酷快乐体 `ZCOOLKuaiLe.ttf`（google/fonts，OFL 许可）和原片 `original.mp4`（只取音轨）放进 `assets/`
3. `FFMPEG=/path/to/ffmpeg ./render.sh`
4. `python verify.py out/tatum_tutu_rebuild_v1.mp4 assets/original.mp4 /path/to/ffmpeg`

5. `python verify_subs.py out/tatum_tutu_rebuild_v1.mp4 assets/original.mp4` 逐句对比字幕起止

单帧预览：`node src/render.js frame 395 730`，输出到 `out/`。
