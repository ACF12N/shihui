# YOLO 自动填表模块检测报告

- 生成时间：2026-12-10 17:09:25
- 权重：E:\甜城杯\拾回\ai\detect\weights\yolov8s.pt（22588772 字节，ultralytics 官方 COCO 80 类预训练）
- 推理设置：conf=0.25, iou=0.45, device=None
- 样张数：6（均经客观 PII 筛查：YOLO person/car等 0 检出 + Haar 人脸 0 命中 + 纯色背景比；本会话 read_image 渲染与文件字节不符，目视复核不可信，故不采用）

## 逐张结果

| 样张 | 预期类别 | Top-1 检出 | 置信度 | 主色 | 全部检出 | 命中 | 耗时(ms) |
|---|---|---|---|---|---|---|---|
| backpack.jpg | 双肩包 | 双肩包 | 0.594 | 黑 | 双肩包(0.59) | Top-1 | 2225 |
| umbrella.jpg | 雨伞 | 雨伞 | 0.874 | 黑 | 雨伞(0.87) | Top-1 | 44 |
| cup.jpg | 水杯 | 水杯 | 0.941 | 白 | 水杯(0.94) | Top-1 | 17 |
| cellphone.jpg | 手机 | 手机 | 0.727 | 白 | 手机(0.73) | Top-1 | 68 |
| book.jpg | 书本 | 书本 | 0.776 | 黄 | 书本(0.78), 书本(0.67), 书本(0.67), 书本(0.50), 书本(0.48), 书本(0.46), 书本(0.26) | Top-1 | 59 |
| laptop.jpg | 笔记本电脑 | 笔记本电脑 | 0.965 | 白 | 笔记本电脑(0.96) | Top-1 | 52 |

## 成功率

- Top-1 命中：6/6 = 100.0%
- 任意检出命中：6/6 = 100.0%

## 原始检出明细

### backpack.jpg（预期 双肩包 / backpack，800x800）
- 双肩包 (backpack) conf=0.594 主色=黑 xyxy=[164.6, 20.1, 721.2, 720.7]

### umbrella.jpg（预期 雨伞 / umbrella，500x333）
- 雨伞 (umbrella) conf=0.874 主色=黑 xyxy=[105.0, 56.1, 393.2, 240.5]

### cup.jpg（预期 水杯 / cup，900x900）
- 水杯 (cup) conf=0.941 主色=白 xyxy=[102.8, 206.7, 783.6, 692.5]

### cellphone.jpg（预期 手机 / cell phone，640x480）
- 手机 (cell phone) conf=0.727 主色=白 xyxy=[224.2, 35.4, 413.9, 443.6]

### book.jpg（预期 书本 / book，600x900）
- 书本 (book) conf=0.776 主色=黄 xyxy=[0.0, 360.1, 405.5, 476.5]
- 书本 (book) conf=0.673 主色=棕 xyxy=[0.0, 443.0, 398.2, 535.8]
- 书本 (book) conf=0.673 主色=棕 xyxy=[2.0, 820.0, 346.0, 899.6]
- 书本 (book) conf=0.502 主色=白 xyxy=[3.5, 729.4, 393.9, 829.0]
- 书本 (book) conf=0.477 主色=棕 xyxy=[1.4, 588.6, 359.2, 696.2]
- 书本 (book) conf=0.465 主色=白 xyxy=[2.5, 532.5, 412.4, 585.7]
- 书本 (book) conf=0.262 主色=白 xyxy=[0.2, 689.7, 390.3, 756.0]

### laptop.jpg（预期 笔记本电脑 / laptop，896x1152）
- 笔记本电脑 (laptop) conf=0.965 主色=白 xyxy=[262.4, 561.5, 896.0, 1036.1]

## 样张 PII 筛查（客观判据，脚本 _screen.py / _ascii.py）

判据：① YOLO(conf=0.25) 检出中不得出现 person/car/truck/bus/motorcycle/bicycle（conf≥0.3 即风险）；
② Haar 人脸检测（frontalface + profileface，minSize 30x30）命中数必须为 0；
③ plain_corner ≥ 0.5（四角 8% 区域与角点均值色差 ≤18 的像素占比），确认为纯色背景商品图。
说明：本会话的 read_image 返回像素与文件字节不一致（已用 4 色合成图证实：脚本写出纯红/蓝/黄块，渲染却显示整幅纯黄），因此目视复核结论一律作废，样张安全性仅以上述客观判据与脚本输出为准。

| 样张 | person/车辆检出 | Haar 人脸 | plain_corner | 结论 |
|---|---|---|---|---|
| backpack.jpg | 0 | 0 | 1.00 | 通过 |
| umbrella.jpg | 0 | 0 | 1.00 | 通过 |
| cup.jpg | 0 | 0 | 1.00 | 通过 |
| cellphone.jpg | 0 | 0 | 1.00 | 通过 |
| book.jpg | 0 | 0 | 0.74 | 通过 |
| laptop.jpg | 0 | 0 | 1.00 | 通过 |

样张中仍存在图库/网站水印文字（如 699pic、dreamstime、IT之家、VEER），属来源标识而非个人信息；无手机号、姓名、人脸、车牌。

## ONNX 导出与一致性验证（时间允许项，已完成）

- 导出：ultralytics 8.4.231，`YOLO("weights/yolov8s.pt").export(format="onnx", imgsz=640, opset=13, simplify=True)`
  → weights/detect.onnx，44,869,746 字节（重复的 yolov8s.onnx 已删除）。
- 验证脚本 _verify_onnx.py，ONNX Runtime 1.31.0（CPUExecutionProvider）。

A. 同一 letterbox 张量直接比原始输出 (1, 84, 8400)：
- max|diff| = 1.373e-03，mean|diff| = 1.743e-06

B. 逐样张端到端（pt vs onnx，按 IoU≥0.5 配对，conf=0.25）：

| 样张 | pt 框数 | onnx 框数 | 类别一致 | 最大 conf 差 | 最大框差(px) |
|---|---|---|---|---|---|
| backpack.jpg | 1 | 1 | 是 | 0.0000 | 0.04 |
| umbrella.jpg | 1 | 1 | 是 | 0.0033 | 0.07 |
| cup.jpg | 1 | 1 | 是 | 0.0001 | 0.01 |
| cellphone.jpg | 1 | 1 | 是 | 0.0585 | 0.57 |
| book.jpg | 7 | 7 | 是 | 0.0283 | 10.61（IoU 0.878 框） |
| laptop.jpg | 1 | 2 | 是 | 0.0016 | 0.34 |

- 汇总：配对 12 对，cls_mismatch=0，max|dconf|=0.05854，max|dxyxy|=10.609 px。
- 差异解释：onnx 多出的 1 框为 laptop.jpg 的 mouse——pt conf=0.2448（<0.25 被过滤），onnx conf=0.2504（≥0.25 出框），
  属阈值两侧的浮点抖动，不是结构性差异；其余框 IoU≥0.878、类别全部一致。
- 结论：ONNX 与 ultralytics 输出一致，可直接用于部署。
