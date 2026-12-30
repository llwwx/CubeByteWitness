<div align="center">

<img src="assets/banner.zh-CN.svg" alt="CubeByteWitness · 大端 BIP 文件中的字节偏移 8 和 18" width="100%">

**核验 ENVI 立方体文件长度和已知坐标的原始值，定位交错存储或字节序错误。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/CubeByteWitness/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

校准前可在每个波段各检查一个已知像元。即使文件完整，指定坐标的读值仍可能偏离预期。

## 一分钟上手 · 字节数正确，像元值仍可能错误

[示例数据](examples/cube.raw) 的 20 个字节完整。增加 `"expected_values":[2,13]` 检查两个探针，第二个采样点在字节偏移 18 处实际读到 14。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python cubebytewitness.py examples/known_samples.json --json
```

[完整输入](examples/known_samples.json) · [完整报告](examples/known_samples.report.json) · 退出码 `1` · `details.probes[1]`

```json
{"index": [1, 1, 1], "byte_offset": 18, "value": 14, "expected_value": 13, "matches": false}
```

按探针顺序逐一提供有限数值。默认精确比较，包括无符号 64 位整数。可选的 `absolute_tolerance` 为非负绝对容差，含边界。缺失或非有限样本一律不通过。比较的是校准前的原始存储值，少数坐标吻合不能证明整份数据正确。

<img src="assets/demo.zh-CN.svg" alt="known_samples.json 的终端结果及退出码 1" width="100%">

## 为什么用 CubeByteWitness

- 文件提前结束。
- 头偏移改变首个样本位置。
- 交错格式改变了探针读数。

<img src="assets/concept.zh-CN.svg" alt="大端 BIP 文件中的字节偏移 8 和 18" width="100%">

跳过四字节文件头，每个像元依次存放两个 16 位有符号整数。偏移 **18** 处的 `00 0E` 解码为 **14**，预期为 13。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python cubebytewitness.py examples/clean.json
python -m pip install .
cubebytewitness examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
cubebytewitness examples/flagged.json
```

## 工作原理

根据 ENVI 头推算字节布局，核对实际长度和探针值。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from cubebytewitness import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["binary"] = "short.raw"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "expected_bytes": 20,
  "actual_bytes": 18,
  "delta_bytes": -2,
  "probes": 2
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
cubebytewitness examples/clean.json --json > report.json
```

## 输入与输出

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `header` | `cube.hdr` | `cube.hdr` |
| `binary` | `cube.raw` | `short.raw` |
| `probes` | 数组 (2) | 数组 (1) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `expected_bytes` | `20` | `20` |
| `actual_bytes` | `20` | `18` |
| `delta_bytes` | `0` | `-2` |
| `probes` | `2` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
cubebytewitness [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

具体假设和边界条件见下方使用详解。

## 使用详解

### 在加载高光谱数据立方体前检查真实字节

ENVI 头文件可能引用错误的二进制数据、字节序、存储布局或尺寸。成功读取不代表指定样本位于预期位置。CubeByteWitness 验证实际文件字节布局，直接按坐标读取指定样本，无需加载整个数据立方体。

| 检查内容 | 返回证据 |
|---|---|
| 预期文件长度 | 头偏移 + 样本数 × 行数 × 波段数 × 单样本字节数 |
| 长度异常 | 真实文件长度与有符号字节差 |
| 索引布局 | BSQ、BIL、BIP 的物理字节偏移 |
| 标量解析 | 支持有符号/无符号整数及浮点数，含大小端字节序 |
| 探针有效性 | 原始值；读取不足或非有限浮点值返回 null |

适用于数据入库前校验、存储布局转换后复核及文件截断诊断。

### 快速开始

Python 3.11+。[下载源码 ZIP](https://github.com/llwwx/CubeByteWitness/archive/refs/heads/main.zip)，解压后进入仓库目录，直接运行标准库实现：

```bash
python cubebytewitness.py examples/clean.json
python cubebytewitness.py examples/flagged.json --json
```

直接运行无需安装依赖。若已具备 Python 构建工具，也可安装本地源码：

```bash
python -m pip install .
cubebytewitness examples/clean.json --json
```

运行过程离线，无 GPU、API 密钥或网络要求。上述安装命令安装当前源码，而非假定已在公共软件源发布的软件包。

### 真实字节示例

[头文件](examples/cube.hdr) 描述 2 × 2 × 2 的合成数据立方体，采用大端 int16、BIP 存储，头偏移 4 字节。预计长度为 4 + 2 × 2 × 2 × 2 = 20 字节。在 examples 目录使用[输入文件](examples/clean.json)：

```json
{
  "header": "cube.hdr",
  "binary": "cube.raw",
  "probes": [[0, 1, 0], [1, 1, 1]]
}
```

| 样例 | 预期字节数 | 实际字节数 | 字节差 | 退出码 |
|---|---:|---:|---:|---:|
| [完整数据](examples/clean.json) | 20 | 20 | 0 | 0 |
| [截断数据](examples/flagged.json) | 20 | 18 | −2 | 1 |

[完整报告](examples/clean.report.json) 中探针 [0,1,0] 对应字节偏移 8、原始值 2；探针 [1,1,1] 对应字节偏移 18、原始值 14。[截断报告](examples/flagged.report.json) 后一探针返回 null。上述为合成数据实际运行输出，不表示遥感精度。

### 输入约定与结果解读

| 字段 | 要求 |
|---|---|
| `header`、`binary` | JSON 所在目录范围内的相对路径，必须为常规文件 |
| `probes` | 最多 100,000 个 `[行, 列, 波段]` 坐标数组，均从零开始编号 |

解析器支持 ENVI Standard 实数标量类型 1、2、3、4、5、12、13、14、15。验证头文件标志、必要十进制整数字段、存储布局、字节序、精确文件长度及探针边界。格式说明见 [ENVI 官方头文件文档](https://www.nv5geospatialsoftware.com/docs/enviheaderfiles.html)。

给定宽 W、高 H、波段数 B、单样本字节数 S，实际字节偏移为头偏移加上 S 乘以对应存储布局的线性索引：

| 布局 | 行 r、列 c、波段 z 的线性索引 |
|---|---|
| BSQ（波段顺序） | (z × H + r) × W + c |
| BIL（按行交错） | (r × B + z) × W + c |
| BIP（按像元交错） | (r × W + c) × B + z |

`--json` 输出 `schema_version`、`ok`、`summary`、`details`。退出码 **0** 表示通过校验，**1** 表示有效输入发现异常，**2** 表示输入或文件有误。

### Python API

从解压后的仓库目录运行：

```python
import json
from pathlib import Path
from cubebytewitness import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["details"]["probes"])
```

### 适用范围与可靠性

本工具是字节布局检查器，不是高光谱反射率定标、地理配准或语义正确性验证工具。支持无压缩、实数标量的 ENVI Standard 文件，不支持复数样本。文件长度与选定探针通过检查，并不证明全部元数据、定标和样本值正确；应尽量与独立参考探针比对。

### 开发与验证

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

测试覆盖物理偏移、三种存储布局、字节序、截断文件、异常元数据、非常规文件和探针拒绝。[持续集成](.github/workflows/ci.yml) 在 Linux、Windows、macOS 上构建 wheel，并在仓库目录外测试安装后的 CLI。

[反馈问题](https://github.com/llwwx/CubeByteWitness/issues) · [贡献指南](CONTRIBUTING.md) · [变更记录](CHANGELOG.md) · [0BSD 许可证](LICENSE)

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
