# 老家 3D

用 Blender 建模、Three.js 顯示的老家街角，有 2009、2016、現在三個年份。外圍是以老家為中心 9 公里見方的彰化市區、八卦山和北邊的大肚溪，看得到山上的八卦山大佛和國聲電台的天線。

## 在電腦上看

```bash
cd web
npm install
npm run dev -- --port 5180
```

打開 http://localhost:5180/ 。網址加 `#2009` 或 `#2016` 會直接開那一年。「望大佛」是站在頂樓樓梯間往南看大佛，「鳥瞰」看整個遠景。

## 改模型

需要 macOS（招牌用系統內建的中文字型）和 Blender 5.3.1。

```bash
cd blender
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python build.py
```

會重新產生 `web/public/model/*.glb` 和 `blender/old_home.blend`（後者不進版控）。

遠景（地形、河流、外圍建築、道路、樹、大佛園區、國聲電台天線）另外產生，不需要重跑上面那個。大佛、園區和兩座牌樓直接用 `film/landmarks.py`、`film/buddha.py`，雕像的格子放粗、減面給網頁用：

```bash
cd blender
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python region.py
cd ../web
npm run far      # 用 meshopt 壓縮成 web/public/model/far.glb
```

遠景資料已經抓好放在 `data/terrain.npz`、`data/region.json`。要更新的話用一般 Python 跑 `python3 data/fetch_region.py`（需要 numpy、pyarrow、requests、tifffile、imagecodecs）。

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
| `blender/region.py` | 遠景：地形、河流、外圍建築、道路、樹、八卦山大佛園區（用 `film/` 的模型）、國聲電台天線 |
| `blender/materials.py`、`textures.py` | 顏色和自己畫的貼圖 |

模型按年份拆檔：`base` 三年共用，`y09`、`y16`、`y24` 是單一年份，`y09_16`、`y16_24` 是跨兩個年份都有的東西。

## 彰化美食地圖騎車版

`food/` 和 `food_web/` 是另一個騎腳踏車的網頁：在彰化市 20 家有名的小吃店之間自由騎，從彰化車站或其中一家店出發，每次帶路去最近一家還沒吃過的。網頁和場景資料裡沒有老家的資訊，可以單獨放上網。道路和房子都照真實地圖產生，路寬是照路兩邊房子之間的距離量的，跟上面的騎車版是分開的兩套。

```bash
cd food_web
npm install
npm run world   # 產生場景到 food_web/public/world/（約 1 分鐘，不進版控），再用 meshopt 壓縮
npm run dev     # 打開 http://localhost:5173/
```

`npm run world` 要先裝 Python 套件：`python3 -m pip install numpy scipy shapely mapbox-earcut pillow`。招牌字在 macOS 上用蘋方，Linux 上用文泉驛正黑。不需要 Blender。

| 檔案 | 內容 |
|---|---|
| `food/fetch.py` | 抓彰化市區的道路、建築、地點（Overture Maps）和地形（Copernicus），存成 `food/data/changhua.json`。資料已經抓好，要更新才需要跑（另外要 pyarrow、requests、tifffile、imagecodecs） |
| `food/shops.json` | 20 家店：店名、招牌菜、地址、資料來源（食尚玩家的彰化市美食文章）、座標怎麼來的 |
| `food/build.py` | 產生場景：路寬和路中線照兩排房子之間量、路口補圓角、斑馬線和停止線、雙黃線和車道線、騎樓（往內退 2.6 公尺、柱子、地磚）、店面、窗戶和鐵窗、招牌、頂樓水塔和加蓋、路邊機車、電線桿、樹；店家掛直立招牌和橫招牌、門口畫黃圈；算出從車站出發的建議順序 |
| `food/textures.py` | 自己畫的貼圖（路面、磁磚牆、店面、屋頂、招牌字） |
| `food/preview_map.py`、`food/preview.py` | 俯視地圖和 Blender 渲染的預覽圖 |
| `food_web/src/` | 網頁：導航（路網找路、偏離就重找）、小地圖、到店蓋章（記在這台裝置的瀏覽器裡）、店家清單、自動騎；腳踏車和騎士借用 `ride_web/src/bike.js` |
| `food_web/test/` | `node test/tour.mjs` 用自動騎從車站逛完 20 家再回老家，檢查每一站都騎得到；`node test/glb.mjs` 檢查壓縮後的場景讀得進來 |

操作：方向鍵或 WASD 騎車、空白鍵煞車，L 店家清單、V 切換視角、R 自動騎、T 換時段；手機用左邊搖桿和右邊的「踩」。騎到店門口 8 公尺內就算到了，會蓋章，再按「下一站」帶路去下一家。

## 空拍影片和風格圖

`film/` 是從八卦山大佛飛回老家的空拍影片、以及相簿風格圖的 Blender 程式。原始地圖、地形、錄音和算好的畫格都不在版控裡，所以只拿這個 repo 沒辦法直接重算影片。

## 騎車版

`ride_web/` 是可以自己騎的網頁（電腦鍵盤、手機平板觸控），`ride/` 是把整個場景切成 100 公尺一塊的匯出程式。場景檔約 250 MB，不進版控，要重做就跑 `ride/build.sh`（約 5 分鐘，需要 `film/data/` 的地圖和地形）。匯出最後會檢查每一站騎不騎得回老家。

從頭重做騎車版的場景（`film/data/`、`cc0/` 和 `ride_web/public/world/` 都不進版控，刪掉了就照這個順序重來，要 macOS 和 Blender 5.3.1）：

```
python3 ride/fetch_sources.py   # 重抓 OpenStreetMap 地圖（film/data/osm.json）和 Poly Haven、ambientCG 的材質、小模型（cc0/）
cd ride
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python home_base.py   # 老家街角 → ride/home.blend
zsh build.sh                    # 匯出到 ride_web/public/world/，最後檢查每一站騎不騎得回老家
cd ../ride_web && npm ci && npm run build   # 網頁在 ride_web/dist/
```

地形圖磚會在第一次用到時自己下載。路人（`ride_web/public/people/`）、狗和鋼琴配樂已經在版控裡，不用重做。

玩法：預設是跟在騎士後面的跟拍鏡頭（V 切成第一人稱，網址加 `?v=1` 一開始就是第一人稱）。每次出發都是計時賽：倒數三秒後開始計時，騎到目的地會顯示時間，最佳紀錄存在這台裝置的瀏覽器裡（用過自動騎的那趟不算）。經過老家、牌樓、大佛、學校時，畫面上方會降下中英文的綠色路牌；撞到東西鏡頭會晃一下。

## 資料來源

- 房屋輪廓和道路：© OpenStreetMap contributors（ODbL），存在 `data/osm.json`
- 遠景的建築、道路、鐵路：© Overture Maps Foundation（ODbL，含 OpenStreetMap contributors 的資料；部分建築輪廓是 east_asian_buildings，doi:10.5281/zenodo.8174931，CC BY 4.0），2026-12-16 版，存在 `data/region.json`。外圍大多沒有樓層資料：有樓層或高度的照資料，其他照 `film/city.py` 的估法（每層 3.2 公尺；住宅大樓 5–12 層、學校 3–5 層、工廠倉庫 1 層、一般街屋 2–5 層，大的一層樓當鐵皮廠房），700 公尺內的連棟街屋切成約 4.5 公尺一間。店面、水塔、頂樓加蓋和夜裡亮哪些窗是隨機的
- 遠景地形：Copernicus GLO-30 DEM（© DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018，ESA 提供），1 弧秒約 30 公尺，平地照 `film/geo.py` 抹掉房子造成的起伏，存在 `data/terrain.npz`
- 遠景的河流、池塘、田、樹林、公園：Overture Maps 的 water、land_cover、land_use（含 ESA WorldCover 和 OpenStreetMap 的資料）
- 國聲廣播電台天線：位置用 Overture 地點資料（溫泉路 35 號一帶），紅白相間的拉線鐵塔，高 64 公尺是照中波天線估的
- 遠景的樹：照 `film/geo.py` 手描的山林範圍種密一點，其他沒蓋房子的坡地種疏一點，位置是隨機的
- 不在 macOS 上產生遠景時，牌樓匾額會改用系統有的中文字型（例如文泉驛正黑）
- 外觀參考 Google 街景 2009、2016/8、2024/2 的影像，沒有使用街景圖片當貼圖
- 屋後、室內和中山路兩旁的樓高、外牆是推測的
- 騎車版的路面、牆面材質：Poly Haven、ambientCG（CC0）；路人和騎士：MakeHuman（CC0）。原始檔放在 `cc0/`，不進版控；店面、窗內擺設、路面補丁和人孔蓋是隨機產生的
- 騎車版重新匯出：先跑 `ride/home_base.py`（老家街角，車只記位置），再跑 `ride/build.sh`
- 美食地圖騎車版的道路、建築：© Overture Maps Foundation（ODbL，含 OpenStreetMap contributors 的資料），2026-12-16 版，存在 `food/data/changhua.json`；地形是 Copernicus GLO-30。路寬照路兩邊房子之間的距離估，量不到的照同名道路或相連的路。房子壓到路的那一塊切掉。樓高沒有資料的照用途和大小估，店面、招牌、窗戶、水塔、路邊機車和電線桿的位置是隨機的
- 美食地圖的店家名單：食尚玩家〈脆皮肉圓天花板在這裡！踩點彰化市美食，精選16家〉、〈這些老店憑什麼？突擊彰化市七大美食〉、〈彰化美食推薦11間〉。座標用 Overture 地點資料（CDLA Permissive 2.0）核對，正彰化肉圓沒有資料，照陳稜路 195 號和 209 號兩家店的位置推估；招牌掛在地址那條路上最近的店面
- 鋼琴：Salamander Grand Piano，Alexander Holm，CC BY 3.0
