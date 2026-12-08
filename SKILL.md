---
name: vintage-collage-animation
description: 将教学或科普课题制作为真实摄影／古版画素材组成的复古撕纸拼贴动画，批量抠图加白边，并生成可双向seek的16:9离线GSAP教学HTML。适合历史、古诗、地理、科学课题；不用于纯SVG主角插画或常规PPT排版。
---

# 复古摄影拼贴教学动画

输入可以是一句话课题，也可以是现有分镜与素材。默认交付15秒、1920×1080四幕离线HTML；用户已有脚本、时长或配色时沿用其要求。把产物放在用户指定项目，保留来源、实际生图提示词与核验结果，不把成片写进本Skill目录。

## ① 拆四幕故事线

先确定一个教学目标，按“起点／问题 → 关键过程／阻碍 → 变化／结果 → 结论／迁移”拆四幕。默认时间为0–3.8、3.8–7.8、7.8–11.5、11.5–15秒。每幕写出：一句教学字幕、摄影主体、背景、动作、层次、应核事实。人物生卒、事件先后、古诗原文、地理位置或科学因果不确定时先核实，不用生成图里的文字充当依据。

写项目自己的storyboard.json；字段与可运行结构见[配置示例](references/storyboard.example.json)。该示例仅为结构，不附成品图片。地理课题必须先对照实际背景图校准坐标；大西洋在美洲与欧非之间，不能把路线盲贴到任意古地图。

## ② 先生成真实图片，再排动画

读取[万能换题生图提示词](references/image-prompts.md)，替换课题、场景与独立主体。使用当前助手可用、用户允许的生图工具；没有生图能力时说明缺项，保留分镜与提示词，不伪装已生成，不擅自调用付费API。

- 背景：16:9全幅，真实旧报纸／羊皮纸／复古摄影或古铜版画质感。
- 主体：每种主体独立一张raw_el_*.png或jpg，纯白底、充分留边，不带外部阴影或底座场景（主体本身的底座除外）。
- **红线：严禁用SVG、Canvas或CSS硬画帆船、人物、云、海浪、岛屿、建筑、地球仪等主角。**主体必须是实际栅格图片。SVG只用于少量动态路线与印章；纸张边缘蒙版、字幕底色与UI可以用代码。
- 标题、字幕、地名、印章文字在HTML里排，图片不生成需要准确阅读的文字。摄影质感AI图不要冒称真实历史照片。
- 先逐张看图再合成，不以“文件生成成功”代替素材可用。

## ③ 批量去白底、加剪纸边与投影

在Skill根目录安装requirements.txt。仅处理白底主体，背景另存，原图保留。

```bash
python scripts/cutout_white_border.py --input work/raw --output work/assets --pattern 'raw_el_*' --border 12 --max-size 1200
```

脚本移除近白背景、处理内部空隙、输出透明PNG，并加固定种子的不规则奶油白边与柔和投影。raw_el_subject.png变成el_subject.png；没有raw_前缀时保留原文件名主体。默认不覆盖已有输出。

白浪花等主体用`--holes preserve`；auto按wave/ocean/surf/海浪/浪花文件名识别。米白帆布应在生图时与纯白背景拉开色差。算法不能从相同白像素中完美推断语义，遇到浪花或白衣误删时修正素材或参数，不能忽略。按最终舞台尺寸选`--max-size`，不同大小素材可用`--pattern`分批处理，避免超大PNG缩小后白边只剩一两像素。检查深色背景上的透明边、索具与树叶空隙、白色细节和阴影裁切。

## ④ 填入离线模板并核验

使用[collage_stage_template.html](templates/collage_stage_template.html)。它是图片图层和四幕时间结构，不包含私人案例、SVG主角或外网依赖。配置字段与实际流程见[模板字段](references/template-config.md)。初始化只复制指定素材与使用者已有的本地GSAP，不读取浏览器或凭据。

```bash
python scripts/create_project.py --storyboard work/storyboard.json --assets work/assets --gsap work/deps/gsap.min.js --output output/lesson
```

保持以下规范：

- 1920×1080、默认居中缩放、顶部预览控件，`?export=1`隐藏控件并按原尺寸输出。导出模式不是MP4编码器。
- 唯一`gsap.timeline({paused:true})`挂到`window.__timelines.course`，随后默认播放一次。所有运动从绝对时间推导；用属性setter驱动渲染，`seek(t,true)`抑制回调时也必须更新画面。
- 手工微动按8–12fps量化，主体弹入使用back.out；所有随机纹理／白边固定种子。无独立requestAnimationFrame、定时器循环、CSS自由动画或播放时随机数。
- 正反seek都重新计算四幕，包含隐藏图层；末尾0.8秒固定。文字分层独立，不能压住关键教学标签；主角有足够摄影细节、白边、遮挡与纸片投影。
- 可排版文字只用SimHei／黑体、STKaiti／华文楷体、Microsoft YaHei／微软雅黑。设备须装齐字体，不分发或嵌入字体文件。
- 成片只引用本地图片与GSAP，无CDN、React、Remotion或外网字体。GSAP不是MIT，依赖边界见[第三方说明](THIRD_PARTY_NOTICES.md)。

### 交付前检查

安装requirements-dev.txt与Playwright浏览器后执行：

```bash
python scripts/verify_animation.py output/lesson/index.html --screenshots output/checks
```

脚本在无头浏览器断网模式核验图片加载、100个正反seek采样、四幕同刻截图一致性、定格、实际字体与控件。它不能替代人工审图：逐幕查看生成的scene-1到scene-4截图，检查摄影风格、抠图、层次、字图遮挡与事实对应。未通过则就地修复后再交付；只报告实际检查范围，不把技术通过称为用户视觉认可或“已爆款”。

提供成片位置、四幕截图、实际提示词和已知限制。仅制作不代表获准发布；不自动上架、创建账号或上传用户素材。
