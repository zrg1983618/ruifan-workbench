# 瑞帆钰倬 · 山岚工作台

版本 1.1

个人导航首页，支持分类、网站卡片拖动排序、收藏管理和百度搜索。首页提供大马路快捷入口、时钟、主题切换和紧凑天气卡片。天气卡片显示当前天气及未来两天预报。

## 本地启动

需要 Python 3。

```bash
python3 navigation-server.py
```

打开 http://127.0.0.1:8765/ 。macOS 也可双击 start-navigation.command。

## 项目工作台

如需打开自己的赤北管道项目工作台，启动前设置 WORKBENCH_DIR 为包含 v2.1.html 的目录。服务通过本机地址提供页面及其相邻资源。

```bash
WORKBENCH_DIR="/你的项目工作台目录" python3 navigation-server.py
```

## 数据

收藏和主题保存在浏览器本地存储中。公开版本的默认书签省略了内网地址、本地路径和带查询参数的链接，可在页面中自行添加。天气数据来自 Open-Meteo。
