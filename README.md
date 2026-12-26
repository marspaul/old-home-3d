# 老家 3D

用 Blender 建模、Three.js 顯示的老家街角，有 2009、2016、現在三個年份。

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
| `blender/corners.py`、`crossing.py` | 對面蛋糕店、診所等路口建築，和路面標線 |
| `blender/nextdoor.py`、`rooftop.py` | 隔壁和頂樓 |
| `blender/lane.py`、`lane_west.py`、`lot.py`、`south_end.py` | 巷子、空地和南側 |
| `blender/cars.py`、`props.py` | 車子、機車、路燈、電桿 |
| `blender/dogs.py`、`dogs_grid.py` | 門口的三隻狗，和牠們能走的範圍 |
| `blender/materials.py`、`textures.py` | 顏色和自己畫的貼圖 |

模型按年份拆檔：`base` 三年共用，`y09`、`y16`、`y24` 是單一年份，`y09_16`、`y16_24` 是跨兩個年份都有的東西。

## 空拍影片和風格圖

`film/` 是從八卦山大佛飛回老家的空拍影片、以及相簿風格圖的 Blender 程式。原始地圖、地形、錄音和算好的畫格都不在版控裡，所以只拿這個 repo 沒辦法直接重算影片。

## 騎車版

`ride_web/` 是可以自己騎的網頁（電腦鍵盤、手機平板觸控），`ride/` 是把整個場景切成 100 公尺一塊的匯出程式。場景檔約 250 MB，不進版控，要重做就跑 `ride/build.sh`（約 5 分鐘，需要 `film/data/` 的地圖和地形）。匯出最後會檢查每一站騎不騎得回老家。

## 資料來源

- 房屋輪廓和道路：© OpenStreetMap contributors（ODbL），存在 `data/osm.json`
- 外觀參考 Google 街景 2009、2016/8、2024/2 的影像，沒有使用街景圖片當貼圖
- 屋後、室內和中山路兩旁的樓高、外牆是推測的
- 騎車版的路面、牆面材質：Poly Haven、ambientCG（CC0）；路人和騎士：MakeHuman（CC0）。原始檔放在 `cc0/`，不進版控；店面、窗內擺設、路面補丁和人孔蓋是隨機產生的
- 騎車版重新匯出：先跑 `ride/home_base.py`（老家街角，車只記位置），再跑 `ride/build.sh`
- 鋼琴：Salamander Grand Piano，Alexander Holm，CC BY 3.0
