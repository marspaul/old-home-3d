# 老家 3D

用 Blender 建模、Three.js 顯示的老家街角，有 2009、2016、現在三個年份。內容是家裡的位置，repo 請保持 private。

## 在電腦上看

```bash
cd web
npm install
npm run dev -- --port 5180
```

打開 http://localhost:5180/ 。網址加 `#2009` 或 `#2016` 會直接開那一年。

## 改模型

需要 macOS（招牌用系統內建的中文字型）和 Blender 5.3.1。

```bash
cd blender
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python build.py
```

會重新產生 `web/public/model/*.glb` 和 `blender/old_home.blend`（後者不進版控）。

| 檔案 | 內容 |
|---|---|
| `blender/home.py` | 老家本體 |
| `blender/street.py` | 街道、鄰居、中山路 |
| `blender/y2009.py`、`y2016.py` | 只有那一年才有的東西 |
| `blender/materials.py`、`textures.py` | 顏色和自己畫的貼圖 |

模型按年份拆檔：`base` 三年共用，`y09`、`y16`、`y24` 是單一年份，`y09_16`、`y16_24` 是跨兩個年份都有的東西。

## 資料來源

- 房屋輪廓和道路：© OpenStreetMap contributors（ODbL），存在 `data/osm.json`
- 外觀參考 Google 街景 2009、2016/8、2024/2 的影像，沒有使用街景圖片當貼圖
- 屋後、室內和中山路兩旁的樓高、外牆是推測的
