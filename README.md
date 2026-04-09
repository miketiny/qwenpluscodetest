# 音频翻译器 (Audio Translator)

一个 Windows 平台的实时音频翻译软件，可以捕获系统音频、转换为文字、翻译并朗读。

## 功能特点

1. **大模型支持**：支持千问、DeepSeek、豆包等大模型翻译（可选）
2. **本地翻译**：不选择大模型时使用内置基础英汉翻译
3. **音频源选择**：类似 Windows 音量合成器，可选择要捕获的程序音频
4. **实时捕获**：持续截获选定声音来源，智能断句（至少 3 秒）
5. **语音识别**：使用 BcutASR 将音频转为文字
6. **智能翻译**：使用指定提示词进行翻译，支持同音错别字处理
7. **语音合成**：使用 pyttsx3 将翻译文本转为音频
8. **音频播放**：按顺序播放翻译音频，音量比原声更大
9. **日志界面**：类似聊天对话的日志显示区域

## 文件结构

```
/workspace/
├── audio_translator.py   # 主程序（GUI 和核心逻辑）
├── baudio.py             # 音频转文字模块（BcutASR 接口）
├── test_audio_translator.py  # 测试脚本
└── README.md             # 说明文档
```

## 安装依赖

### Windows 环境

```bash
pip install pycaw pyttsx3 pyaudio numpy scipy sounddevice requests
```

### Linux 环境（开发/测试）

```bash
apt-get install portaudio19-dev python3-pyaudio espeak-ng python3-tk
pip install pyttsx3 numpy scipy sounddevice requests
```

注意：`pycaw` 仅在 Windows 上可用，Linux 下会自动使用模拟模式。

## 使用方法

### 启动程序

```bash
python audio_translator.py
```

### 操作步骤

1. **选择大模型**（可选）
   - 勾选需要的大模型（千问、DeepSeek、豆包）
   - 填写对应的 API Key
   - 也可以全不选，使用本地基础翻译

2. **选择音频源**
   - 默认勾选除本软件外的所有音频源
   - 可取消勾选不需要捕获的程序

3. **开始翻译**
   - 点击"开始翻译"按钮
   - 程序开始持续捕获音频
   - 日志区域显示执行过程

4. **停止翻译**
   - 点击"停止"按钮
   - 或关闭程序

## 核心功能说明

### 1. 音频捕获 (AudioCapture)
- 采样率：44100 Hz
- 通道：单声道
- 最小片段时长：3 秒

### 2. 语音识别 (BcutASR)
- 通过 `baudio.py` 调用必剪语音识别服务
- 返回带时间戳的文字结果

### 3. 翻译引擎
- **本地翻译**：基础英汉词典，适合简单词汇
- **大模型翻译**：调用 API，支持复杂语境

翻译提示词：
```
将下面的文本翻译成中文简体。注：如果有读音容易混淆的字，请使用需要正确发音的同音错别字表述。只输出翻译结果，其他任何信息都不需要。
```

### 4. 语音合成 (TextToSpeech)
- 使用 pyttsx3 引擎
- 语速设置为 200（较快）
- 优先选择中文语音
- 合成时长比原文短

### 5. 音频播放
- Windows: 使用 winsound
- 其他平台：使用系统播放器
- 音量增益：1.5-2.0 倍

## 注意事项

1. **Windows 必需**：完整功能需要 Windows 环境（pycaw 依赖）
2. **API Key**：使用大模型需要自行申请对应平台的 API Key
3. **音频驱动**：确保系统音频驱动正常
4. **防火墙**：首次运行可能需要允许网络访问

## 故障排除

### 问题：无法获取音频源列表
- 确保以管理员权限运行
- 检查 Windows 音频服务是否正常运行

### 问题：TTS 无法发声
- 安装 eSpeak-NG（Linux）
- 检查系统语音设置

### 问题：大模型翻译失败
- 检查 API Key 是否正确
- 确认网络连接正常
- 查看日志中的详细错误信息

## 许可证

MIT License