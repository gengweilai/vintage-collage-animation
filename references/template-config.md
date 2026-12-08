# 离线模板字段

参考[完整四幕配置示例](storyboard.example.json)。示例中的图片名是制作约定，不附带图片。先生成并抠好素材，再生成最终HTML；模板不会画矢量主体来补图。

## 根配置

- `title`：课题名称。
- `duration`：秒，默认15；调整后四幕应连续覆盖整个时长。
- `fps`：定格微动采样率，建议8–12，默认12。入场和航线仍按绝对时间计算。
- `hold`：结尾定格秒数，默认0.8，必须短于最后一幕。
- `scenes`：恰好四幕。每幕含`start`、`end`、`label`、`caption`、`background`、`elements`；可加`cards`、`routes`、`zoom`、`shakeAt`。

所有`background`、`src`、`texture`都以`assets/`开头，使用项目内相对路径。`create_project.py --assets work/assets`会把`assets/example.png`解析成`work/assets/example.png`，只复制被配置实际引用的图片，不复制整个素材目录。

## 摄影图层elements

| 字段 | 用法 |
| --- | --- |
| `src` | 透明PNG图片，必填；初始化器验证文件真实存在且有alpha |
| `x`,`y`,`width` | 1920×1080舞台坐标；默认等比缩放，别拉扁图片 |
| `height` | 可选容器高度，使用object-fit:contain |
| `z` | 层级，背景最底、前景海浪在船体前，关键文字保持可读 |
| `enterFrom` | `[位移x,位移y,初始缩放,附加角度]`，例如`[-1000,0,1,-5]` |
| `delay`,`enterDuration` | 相对本幕开始的入场延时与时长，默认0、0.7秒 |
| `rotation` | 固定角度 |
| `bob`,`sway`,`phase` | 上下像素、微摆角度、相位；采用定格采样 |
| `driftX` | 进入后每秒横向位移；是绝对时间函数，不累计偏移 |
| `followRoute` | `{index:0,offsetX:-140,offsetY:-160}`，按本幕第0条路线行进；偏移用于对准图片锚点 |

同一图片可作为多个图层重复使用。海浪分2–3层，采用不同的y、z、phase；不要复制三条完全同步的海浪。按构图安排真实阴影和遮挡，不用海浪把主体关键结构全部盖掉。

## 文字cards

使用`text`、`x`、`y`、`width`、`fontSize`、`z`、`rotation`和与图层相同的入场参数。`kind: heading`为黑体标题；普通卡为华文楷体；`kind: stamp`为红色文字印章。`texture`可指定本地纸张图片，默认是暖米黄色纸卡。实体火漆、邮票或复杂印章优先用摄影PNG，准确文字另叠卡片，不生成图片内错误文字。

字幕固定为微软雅黑，位于底部。控制条也是微软雅黑。图片中的扫描印刷纹理属于原图；可读教学文字必须独立排字。字体在目标设备安装，本模板没有字体文件或外网字体。

## routes与镜头

`routes`的每条路线含：

- `d`：1920×1080舞台坐标的SVG路径。只用于路线与关系解释，不能借此硬画主角。
- `delay`、`duration`：本幕内绘制开始时间与时长，默认0.3、2.6秒。
- `dashed`：默认true；闭合环球环线可设false。
- `glowAt`：可选，金色细线开始描亮的本幕秒数。
- `z`：层级，默认12。

镜头`zoom: 0.025`表示本幕逐渐推进2.5%；`shakeAt: 1`表示第1秒有约0.3秒轻微盖章震动。所有相机运动都由同一时间轴驱动，结尾hold期间冻结。

## 依赖与验证

成片目录应包含`index.html`、`storyboard.json`、`assets/`与`lib/gsap.min.js`。GSAP由初始化脚本从使用者指定的本地文件复制，模板不会联网下载。直接打开index.html即可离线播放；末尾加`?export=1`是1920×1080纯净输出，编码成MP4由另行录屏／渲染工具完成。

技术门禁用`scripts/verify_animation.py`，视觉门禁人工逐张看截图。脚本检查真图加载和确定性，但不会判断地图上哪个点才是西班牙，也不会替用户认可审美。
