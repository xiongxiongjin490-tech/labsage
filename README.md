# LabSage · 理工科实验数据智能体（原型）

> 参赛：智赋香江 AI 智能体应用大赛（Hong Kong AI Agent Challenge）
> 团队：NantongX ｜ 编号：OC-SS-1036 ｜ 赛道：Open Challenge – Student Stream
> 成员：Pan Qihang（Automation，队长）｜ 指导老师：暂无
> 代码仓库：https://github.com/xiongxiongjin490-tech/labsage

面向大学物理、电路、数字电路等实验课：上传原始实验数据，自动完成清洗、拟合、出图、误差分析与结论解读，并支持基于本轮结果的答疑。

## 设计原则
- **计算交给代码，模型只做解读**：清洗、拟合、R²、RMSE 全部由 pandas / NumPy / SciPy 确定性计算；大模型只负责把结果翻译成结论、分析误差来源、回答提问，避免数值幻觉。
- **模型可切换**：模型名、端点、Key 都在配置里，换模型只改配置。
- **离线可跑**：未配置 API Key 时进入模板模式，流程不中断，便于先搭好 Demo 骨架。

## 目录结构
```
labsage/
├── main.py              # 命令行入口
├── config.example.json  # 配置模板（复制为 config.json 后可改）
├── .env.example         # API Key 模板（复制为 .env）
├── requirements.txt
├── data/                # 示例实验数据（合成，可复现）
├── output/              # 生成的拟合图与 latest.json
├── scripts/gen_sample_data.py
├── web/
│   ├── app.py            # Flask 后端
│   └── templates/index.html
└── src/
    ├── config.py        # 配置 / 环境变量加载
    ├── data_loader.py   # 读取、清洗、异常值标记
    ├── fitter.py        # 多项式拟合、R²、RMSE
    ├── plotter.py       # 出图
    ├── llm_client.py    # 大模型客户端（豆包 Seed 2.0-mini，含离线兜底）
    └── pipeline.py      # 主流程串联
```

## 安装
```bash
cd labsage
pip install -r requirements.txt
```

## 配置大模型（火山方舟 · 豆包 Seed 2.0-mini）
1. 在火山方舟控制台开通 Doubao-Seed-2.0-mini 并创建 API Key：https://console.volcengine.com/ark ；
2. 复制环境变量模板并填入 Key：
   ```bash
   cp .env.example .env
   # 编辑 .env，写入 ARK_API_KEY=你的Key
   ```
3. 配置项在 `config.json`（由 `config.example.json` 复制）：
   - `model.model_name`: `doubao-seed-2-0-mini-260428`
   - `model.base_url`: `https://ark.cn-beijing.volces.com/api/v3/chat/completions`
   - 不填 Key 即离线模板模式。

## 运行

### 方式一：Web 界面（推荐，Demo 用）
```bash
cd labsage
python web/app.py
# 浏览器打开 http://127.0.0.1:5000
```
页面支持：上传 CSV/XLSX、填写实验名与坐标轴单位、查看拟合图与指标、阅读结论解读、多轮答疑。

### 方式二：命令行
```bash
# 生成示例数据（已随仓库提供，可跳过）
python scripts/gen_sample_data.py

# 跑一次完整分析
python main.py run data/sample_iv.csv \
    --experiment "伏安特性（电阻约100Ω）" \
    --x-name "电压" --unit-x "V" \
    --y-name "电流" --unit-y "mA"

# 基于最近一次结果答疑
python main.py ask "这条曲线的斜率代表什么？"
```

## 支持的示例数据
| 文件 | 实验类型 | 预期拟合 |
|---|---|---|
| `data/sample_iv.csv` | 伏安特性（欧姆定律） | 线性，斜率 ≈ 1/R |
| `data/sample_rt.csv` | 电阻-温度特性 | 线性，斜率 ≈ R₀α |
| `data/sample_transfer.csv` | 传输特性 | 近二次多项式 |

## 原创性与资源使用声明（提交 PPT 用）
- **大模型**：豆包 Doubao-Seed-2.0-mini，火山方舟（Volcengine Ark）；Model ID `doubao-seed-2-0-mini-260428`，端点 `ark.cn-beijing.volces.com/api/v3`。
- **开源库**：Python 3.12、pandas、NumPy、SciPy、Matplotlib、Requests（版本见 `requirements.txt`）。
- **数据**：示例为程序合成的教学数据；接入真实课程数据时仅使用公开教学/脱敏数据。
- **赛前已有**：数据处理原型、综测计算器；**赛期新增**：Agent 编排、工具链整合、结论解读与答疑。

## 在线 Demo
- 本仓库为 Flask 后端 + 单页前端，需在支持 Python 的托管平台部署，并在平台后台配置环境变量 `ARK_API_KEY`（Key 不入库、不进前端）。
- 在线 Demo 链接待托管部署后回填。

## 待补项
- 真实实验数据样本与用户测试记录；
- 在线 Demo 托管链接；
- 模型与开源库最终版本号。
