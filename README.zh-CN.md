# CubeByteWitness · ENVI 数据立方体字节校验

![真实合成样例结果](assets/demo.svg)

Python 3.11+，纯标准库，无需 GPU 或 API 密钥。本地运行：

```bash
python -m pip install .
cubebytewitness examples/clean.json
cubebytewitness examples/flagged.json --json
```

输出 JSON 中的 summary 是摘要、details 是具体结果；退出码 0 为通过、1 为发现问题、2 为输入有误。示例和实际结果均在 examples/。
输入字段和方法边界见 [英文完整 README](README.md)。测试命令：`python -m unittest discover -s tests -v`。

头文件与二进制文件须为 JSON 所在目录内的常规文件（相对路径）；探针为零起始的 [行, 列, 波段] 坐标，最多 100,000 个。拒绝含下划线等非法格式的整数头字段、异常花括号及管道等非常规文件。
