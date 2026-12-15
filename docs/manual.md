# 工艺试样册与复核方法

[从密纹开始试做](https://eeeeye.github.io/isle-workshop/#J-08)　[操作实录](tour.mp4)　[双语赛事包](reader/coastal-call.zip)

## 三分钟看懂一个受限稿

1. 从 J-08 开始。16 mm 金饰吊坠的相邻轮廓中心线间距只有 0.240 mm。青屿金作的最细刀路为 0.20 mm，錾刻线宽 0.26 mm。两者相加要求 0.46 mm。试用疏纹，确认仍是 16 mm。J-09 的相邻间距变为 1.509 mm。七项都通过后仍要交工艺师复核。
2. 切换到硬木，选择 W-08。盒面宽度 60 mm，刀路要求 1.90 mm。由 12 瓣改为 4 瓣后，纹距由 0.531 mm 增至 3.339 mm。再试 W-02 的榫头，按建议修正后核对下限。切换工位，看看同一尺寸能否通过。
3. 选择 J-06，原配南湾镶艺工位。换到青屿金作后查看新增的限制。点表里的不同项目，拖动滑杆重算，再点「重置」回到原条件。
4. 网页中的「实测录像」可按操作环节跳转。另有一集完整短剧。影片有画内字幕，另附文字说明。进入「赛事资料」下载双语包。看完后可按[工作站验收步骤](verification.md)检查实际落库、角色切换和订单台账。

## 两种复核深度

已经启动工作站时，在仓库根目录先用只读命令。它只访问容器内的本机服务，不送审、不下单、不撤回数据。

```sh
docker compose exec -T workshop python -m tools.readiness
```

[只读检查](../tools/readiness.py) 将运行时 OpenAPI 与源码逐项比较，再核对 18 组工艺预期、6 份站点目录、18 页三语内容、72 张知识卡、成片摘要和双语包内的匿名评分。见[实际输出](baseline.txt)。工艺基准只读取原始配置。不会拿日常演练中临时变更的工位数据与基准混用。

需要复核工艺师审批、派单、质检、退款、分账与独立许可时，在仓库根目录执行 `./verify.sh`。它开独立卷，先做上面的只读检查，再运行单元测试、可写接口用例和两套浏览器。运行记录、分期源码版本和边界见[复验记录](results.md)。

## 浏览器怎样得到工艺判定

试样册在浏览器运行，无需注册。只含 18 个公开样例、4 个合成工位、规则、图样和演练文件。不能输入个人资料，没有订单、付款、对外联系或生产接口。页面只对固定图样的尺寸和工位重算。修改概念、参考图或轮廓要在本机工作站操作。

[导出脚本](../guide/prepare.py) 从工作站的图形生成器提取相邻轮廓间距下界。浏览器保留原公式，按直径或盒宽折算毫米，再向下保留三位小数。其他上下限以千分之一毫米整数值比较，比例相乘的中间量保留百万分位。建议值对下限向上取整、对上限向下取整。详见[浏览器计算](../guide/measure.cjs)及[服务端判定](../atelier/standards.py)。

每种概念在两个工位各做 19 次对照。保留原尺寸一次，再对 6 个尺寸逐一测试下限、中点和上限。共 18 × 2 × 19 = 684 组。逐项比对标识、数值、阈值、结论和建议值。所有结果只代表这套合成条件。

## 开发者复建试样册

直接使用已发布的试样册无需以下步骤。要从头复建，使用独立副本、Python 3.12、Node.js 24 和相应包管理器。从仓库根目录运行以下命令。会重新生成 `docs/reader` 下的只读文件。

```sh
python3.12 -m venv work/manual
work/manual/bin/python -m pip install -r requirements.txt
npm --prefix web ci --ignore-scripts --no-fund --no-audit
work/manual/bin/python -m guide.prepare
node guide/build.cjs
work/manual/bin/python -m uvicorn guide.preview:app --host 127.0.0.1 --port 8172
```

看到 `684 parameter and workshop comparisons agree` 后打开[本机试样册](http://127.0.0.1:8172/isle-workshop/)。该静态预览支持影片分段请求。保留服务运行，在第二个终端回到同一目录。浏览器依赖适用于受支持的桌面环境。无内置媒体解码器也可以做基础检查。

```sh
npm --prefix qa ci --ignore-scripts --no-fund --no-audit
node qa/node_modules/playwright/cli.js install chromium webkit
ISLE_ENGINE=chromium node qa/reader.cjs
ISLE_ENGINE=webkit node qa/reader.cjs
```

[走查脚本](../qa/reader.cjs) 检查 8 档宽度、18 个工艺样例和改法、切换工位、滑杆、赛事包、无 WebGL 设备的平面图。支持 H.264 和 AAC 的浏览器可加 `ISLE_MEDIA=1` 检查两部影片定位。完整短剧从本项目的固定版本读取，播放和安装依赖须联网。页面不接收表单提交。
