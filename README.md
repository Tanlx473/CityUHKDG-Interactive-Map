# CityUHKDG-Map

香港城市大学（东莞）学生发起的校园地图原型。第一个使用场景是，新生拿到一个楼号，能找到对应建筑并确认有哪些入口。

**[下载一期校园交互地图](milestones/m1.2/CityUHKDG-M1.2.html)**　打开文件页后点击 GitHub 的 Download raw file，在浏览器中打开下载的 HTML。页面已内嵌全部展示数据，无需启动服务器。

| 入口 | 用途 | 命令 |
| --- | --- | --- |
| [M1.2 一期地图](milestones/m1.2/) | [建筑轮廓](milestones/m1.2/data/building-outlines.json)、[双语目录与地图图层](milestones/m1.2/data/scene.json)、立体与俯视交互 | `npm run build:m1.2` |
| [模拟演示](preview/) | 4 栋虚构建筑和 5 处入口，供开发测试 | `npm run build` |

一期图使用总图中的建筑轮廓和设计高度。17 个目录对象中 16 个有候选图形，行政楼两处入口图示仍待实地核查。**目前不能用于导航。**

## 检查项目与运行模拟演示

使用 Node.js 22 或更高版本与 npm。当前没有第三方依赖，首次运行无需联网或申请地图密钥。

```sh
npm run check
```

用浏览器打开生成的 `dist/index.html`。在 macOS 上可运行 `open dist/index.html`。

- 搜索 `A01` 或 `Library`，图书馆应高亮，并显示南门和东门。
- 搜索 `学活`，切换立体和俯视，选中建筑应始终是 S01。
- 点击体育馆，目录应同步选中 P01。搜索不存在的楼号时，应清空详情。

`npm run check` 依次运行单元测试、数据校验和离线构建。GitHub Actions 配置在 push 和 pull request 时运行相同检查。检查还会验证一期交互图与展示源码是否一致，并在三种画布尺寸下测试组件。修改一期地图后，先运行 `npm run build:m1.2` 更新 HTML。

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

## 数据范围

一期地图只用局部米制坐标绘图。原始图纸、证件、配准记录、经纬度试算和现场笔记在本地保存。请将原始资料放在 `data/raw/`，实地记录放在 `data/local/`。这两个目录均由 Git 忽略。
