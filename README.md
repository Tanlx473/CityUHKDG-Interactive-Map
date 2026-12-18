# CityUHKDG-Map

香港城市大学（东莞）学生发起的校园地图原型。第一个使用场景是，新生拿到一个楼号，能找到对应建筑并确认有哪些入口。

**当前进度为 [M1.2 · 一期建筑与行政楼核查](milestones/m1.2/README.md)。** [建筑目录](milestones/m1.2/data/catalog.csv)收录 17 个规划对象，10 栋可独立测试。行政楼东侧、南侧两处图示均待现场核实。当前原型不能用于校园导航。

| 入口 | 用途 | 本地命令 |
| --- | --- | --- |
| [模拟演示](preview/) | 4 栋虚构建筑和 5 处入口，验证搜索、选择和高度投影 | `npm run check` |
| [M1.2 核查工具](milestones/m1.2/) | 三版总图配准、GeoJSON 导出、立体和俯视交互 | 按[输入说明](milestones/m1.2/README.md)准备数据后运行 `npm run check:m1.2` |

两套数据分开构建，日常开发和持续集成无需原始图纸。

## 运行模拟演示

使用 Node.js 22 或更高版本与 npm。当前没有第三方依赖，首次运行无需联网或申请地图密钥。

```sh
npm run check
```

用浏览器打开生成的 `dist/index.html`。在 macOS 上可运行 `open dist/index.html`。

- 搜索 `A01` 或 `Library`，图书馆应高亮，并显示南门和东门。
- 搜索 `学活`，切换立体和俯视，选中建筑应始终是 S01。
- 点击体育馆，目录应同步选中 P01。搜索不存在的楼号时，应清空详情。

`npm run check` 依次运行单元测试、数据校验和离线构建。GitHub Actions 配置在 push 和 pull request 时运行相同检查。修改数据或预览代码后重新构建并刷新页面。

## 模拟演示的设计

- [GeoJSON 样例](data/demo/campus.geojson) 是数据源。搜索、轮廓、立体高度和入口列表共用同一份数据。
- [数据校验](src/campus.js) 只处理地理要素。建筑和入口各有稳定 ID，建筑更名或调整楼号后仍能找到入口。后续步行路线可把入口作为终点，避免把人引到建筑中心。
- [预览器](preview/) 用 SVG 从轮廓和高度生成两个固定视角，供核对数据。局部平面近似和遮挡顺序只适合小样本。正式三维引擎、底图服务与路网还未选定。

## 数据约定 v1

每个文件是一个 GeoJSON `FeatureCollection`。顶层 `metadata` 记录 `version: 1`、非空来源说明 `source` 和布尔值 `synthetic`。一个文件只放同类来源。坐标统一为 WGS 84 十进制度，顺序为 `[经度, 纬度]`，高度单独以米记录。

| 要素 | geometry | properties |
| --- | --- | --- |
| 建筑 | Polygon，单个逆时针闭合外环，不能自交 | `kind=building`、唯一楼号 `code`、`nameZh`、`nameEn`、字符串数组 `aliases`、正数 `heightM` |
| 入口 | Point，室外可抵达的门口位置 | `kind=entrance`、门名 `nameZh`、指向建筑 ID 的 `buildingId` |

每个 Feature 的顶层 `id` 全局唯一，以小写字母开头，仅使用小写字母、数字和连字符。入口可有多个，顺序不限。未知入口可暂缺，不能用建筑中心代填。当前校验器不支持内环和多面建筑。

## 现场核查

首个试点为行政楼（规划 02 栋）。[入口核查模板](milestones/m1.2/data/entrance-template.csv)按图示方向记录，使用时复制到 Git 忽略的 `data/local/`。实际门牌、开放对象、时段和无障碍通行情况都要分别核对。若只确认一个开放入口，就只登记一个。

原始资料保留在 `data/raw/`。规划填色与地面外墙、图示箭头与实际门位都需要独立核对。当前没有接入实时定位、路线规划、账号或后端。
