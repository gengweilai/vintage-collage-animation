# Vintage Collage Animation · 复古摄影拼贴教学动画

**不用 AE、一句话让 AI 做出复古撕纸拼贴教学动画。**

把历史、语文古诗、地理或科学课题，做成“旧报纸与摄影主体剪贴 + 不规则奶油白边 + 纸片投影 + 手工定格微动”的四幕教学动画。主角用真实摄影质感／古版画栅格图片，**不用SVG硬画帆船、云、人物或地球仪**。

默认15.0秒、1920×1080横屏，交付纯HTML与本地素材。支持预览拖动、重播、四幕跳转，`?export=1`进入干净的原尺寸渲染模式。

## 让AI助手调用

本仓库根目录有标准YAML frontmatter的[`SKILL.md`](SKILL.md)，提供给 **WorkBuddy / Antigravity / Claude Code / Codex** 等能读取Skill的助手；`agents/openai.yaml`另提供Codex显示元数据。没有绑定某家图片API、账号或私人目录。

把仓库地址交给助手，说：

> 安装并读取这个Skill：`https://github.com/gengweilai/vintage-collage-animation`。帮我把《蒲公英：种子的旅行》做成15秒复古摄影拼贴教学动画。先拆四幕并生成独立图片，再抠图、排层、制作和核验离线HTML。

若客户端不支持从链接安装，克隆完整目录到它支持的Skills位置，或直接让助手读取克隆目录中的`SKILL.md`。不同客户端的安装入口由其版本决定；本项目不自动修改全局助手配置，也没有逐一验证四款客户端的安装界面。

```bash
git clone https://github.com/gengweilai/vintage-collage-animation.git
cd vintage-collage-animation
python -m venv .venv
```

激活该虚拟环境后：

```bash
python -m pip install -r requirements.txt
```

需要Python 3.10+、可用的图片生成工具，以及目标设备上已安装的**黑体、华文楷体、微软雅黑**。制作阶段的生图能力由你的AI助手提供；“离线”指成片播放不请求外网，不表示生图、依赖安装或模型调用不需要网络／费用。

## 完整四步流程

1. **分镜**：一个教学目标拆成起点、过程、变化、归纳四幕，确定字幕、素材、层次和应核事实。
2. **真图素材**：按[万能换题提示词](references/image-prompts.md)生成16:9底图和纯白底独立主角，先审图。白帆／白衣用旧米色与背景区分。
3. **抠图加白边**：运行Python工具，生成透明PNG、不规则奶油白边及纸片投影，原图保留。
4. **离线动画**：填[四幕配置](references/storyboard.example.json)，生成本地GSAP成片，再做无头离线和四幕视觉检查。

### 独立抠图CLI

假设白底原图放在`work/raw/`，只处理`raw_el_`前缀：

```bash
python scripts/cutout_white_border.py \
  --input work/raw --output work/assets \
  --pattern 'raw_el_*' --border 12 --max-size 1200
```

| 参数 | 说明 |
| --- | --- |
| `--input` / `--output` | 原图目录／透明PNG输出目录，不能相同 |
| `--pattern` | 匹配原图；默认全部常见栅格图片，背景请单独存放 |
| `--border` | 输出图白边像素，默认12，通常8–14 |
| `--max-size` | 白边前主体最长边上限，默认1200，不放大原图 |
| `--holes auto/remove/preserve` | 默认按文件名识别海浪并保留内部白色浪花；其他素材清除近白空隙 |
| `--threshold` | 近白阈值，默认240 |
| `--seed` | 固定随机种子，默认1519，重复处理可复现 |
| `--no-shadow` | 不烘焙纸片投影 |
| `--overwrite` | 允许覆盖已有输出；默认拒绝覆盖 |

`raw_el_subject.png`输出为`el_subject.png`。不同主体可以按`--pattern`分批设置合适的最大尺寸，确保在最终画面中白边仍足够宽。处理完要用深色底看一遍边缘、白色衣物／浪花和细小空隙；纯白主体与纯白背景并非总能自动完美分离。

### 从配置生成离线成片

将背景和处理好的PNG放入`work/assets/`；按[配置示例](references/storyboard.example.json)写`work/storyboard.json`，字段详见[模板说明](references/template-config.md)。把已合法取得的本地GSAP放入`work/deps/gsap.min.js`：

```bash
python scripts/create_project.py \
  --storyboard work/storyboard.json \
  --assets work/assets \
  --gsap work/deps/gsap.min.js \
  --output output/lesson
```

初始化器会检查四幕时间连续、主体为透明PNG、引用文件存在，只复制配置引用的图片与指定本地GSAP。它拒绝覆盖非空成片目录。

打开`output/lesson/index.html`自动播放一次。地址末尾加`?export=1`可隐藏预览控件，输出固定1920×1080。该模式供录屏或HTML视频渲染使用，**不直接编码MP4**。

## 效果与技术规范

- 摄影主体保留木纹、黄铜、织物、水花等细节；宽白边、错层遮挡与柔和阴影营造手剪纸片感。
- 多层海浪／云层复用真实PNG，8–12fps微摆与back.out弹入产生逐格挪动的感觉。
- 唯一paused构建的GSAP时间轴挂`window.__timelines.course`，绝对时间setter驱动全部图层，支持`seek(t,true)`和反向拖动；末尾0.8秒保持静止。
- 所有可排版文字只用指定三字体；字幕不交给图片模型生成，不打包字体。
- 成片无CDN、外网字体、React／Remotion或独立动画循环。SVG仅限动态路线和少量印章。

## 验证

抠图行为检查不需要浏览器：

```bash
python -m unittest discover -s tests -v
```

无头断网检查需要开发依赖及Playwright浏览器：

```bash
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python scripts/verify_animation.py output/lesson/index.html --screenshots output/checks
```

也可用`--browser-executable`指定已安装的Chromium／Chrome。验证器固定sRGB并使用软件渲染，避免GPU合成的微小色差影响逐像素比较。它检查真图加载、100点双向seek、四幕像素一致、结尾定格、指定实际字体、导出尺寸和预览控件；报告与截图放在输出目录。目标设备缺字体时检查会失败，应先处理字体环境，不能静默换字体。

**视觉检查仍须人工完成**：逐张查看四幕截图中的摄影风格、抠图干净度、构图、文字遮挡与教学事实。自动技术检查不会判断历史／科学是否讲对，也不代表风格已获认可。

## 仓库文件

```text
SKILL.md                          AI助手入口与四步工作流
README.md                         安装与调用
agents/openai.yaml                Codex显示元数据
scripts/cutout_white_border.py     独立批量抠图CLI
scripts/create_project.py          组装本地离线成片
scripts/verify_animation.py        无头断网／双向seek核验
templates/collage_stage_template.html  四幕图片图层模板
references/image-prompts.md        跨课题生图提示词
references/storyboard.example.json 四幕配置示例
references/template-config.md     字段与制作规范
tests/test_cutout.py               抠图行为测试
requirements.txt                  图片处理依赖
requirements-dev.txt              可选浏览器核验依赖
THIRD_PARTY_NOTICES.md             第三方依赖和素材边界
LICENSE                           MIT
.gitignore                        排除凭据、媒体与生成输出
```

## 许可与隐私

原创代码、模板和提示词采用[MIT License](LICENSE)。GSAP并非MIT，本仓库不分发GSAP或字体文件；其使用遵循[官方Standard License](https://gsap.com/standard-license/)。详见[第三方说明](THIRD_PARTY_NOTICES.md)。

仓库不包含私人案例媒体、个人电脑路径、客户资料、密钥、Cookie或浏览器登录态；脚本不采集、不上传这些数据。生成素材、成片和报告默认留在本机，不会自动发布或提交到任何平台。
