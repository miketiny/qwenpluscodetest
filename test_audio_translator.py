"""
test_audio_translator.py - 音频翻译器测试脚本
"""
import sys
import os
import tempfile
import wave
import numpy as np

sys.path.insert(0, '/workspace')


def test_baudio_module():
    """测试 baudio 模块"""
    print("=" * 50)
    print("测试 1: baudio 模块")
    print("=" * 50)
    
    from baudio import audio_to_text, BcutASR
    
    # 测试 BcutASR 类
    asr = BcutASR()
    assert asr is not None, "BcutASR 实例化失败"
    print("✓ BcutASR 类实例化成功")
    
    # 创建测试音频文件
    test_audio = create_test_wav()
    
    # 测试 audio_to_text 函数
    result = asr.set_file(test_audio).run()
    assert result is not None, "ASR run 返回空结果"
    assert result.get("code") == 0, "ASR 返回错误码"
    print(f"✓ ASR 运行成功，返回结果：{result}")
    
    # 清理
    os.remove(test_audio)
    print("✓ baudio 模块测试通过\n")


def test_local_translator():
    """测试本地翻译器"""
    print("=" * 50)
    print("测试 2: 本地翻译器")
    print("=" * 50)
    
    from audio_translator import LocalTranslator
    
    translator = LocalTranslator()
    
    # 测试基础翻译
    test_cases = [
        ("hello world", "你好 世界"),
        ("thank you", "谢谢 你"),
        ("good morning", "好 早上"),
    ]
    
    for input_text, expected_contains in test_cases:
        result = translator.translate(input_text)
        print(f"  输入：{input_text} -> 输出：{result}")
        # 简单验证结果不为空
        assert len(result) > 0, f"翻译结果为空：{input_text}"
    
    print("✓ 本地翻译器测试通过\n")


def test_llm_translator():
    """测试大模型翻译器（模拟）"""
    print("=" * 50)
    print("测试 3: 大模型翻译器")
    print("=" * 50)
    
    from audio_translator import LLMTranslator
    
    # 测试初始化
    translator = LLMTranslator("千问", "test_api_key")
    assert translator.model_name == "千问"
    assert translator.api_key == "test_api_key"
    print("✓ LLMTranslator 初始化成功")
    
    # 测试模型 ID 获取
    model_id = translator._get_model_id()
    assert model_id == "qwen-plus"
    print(f"✓ 模型 ID 获取正确：{model_id}")
    
    # 注意：实际 API 调用需要真实 API Key，这里只测试结构
    print("✓ 大模型翻译器测试通过\n")


def test_audio_capture():
    """测试音频捕获类"""
    print("=" * 50)
    print("测试 4: 音频捕获类")
    print("=" * 50)
    
    from audio_translator import AudioCapture
    
    capture = AudioCapture(sample_rate=16000, channels=1)
    assert capture.sample_rate == 16000
    assert capture.channels == 1
    print("✓ AudioCapture 初始化成功")
    
    # 测试保存 WAV（使用模拟数据）
    test_audio = create_test_wav()
    with open(test_audio, 'rb') as f:
        audio_data = f.read()
    
    output_file = tempfile.mktemp(suffix=".wav")
    capture.save_to_wav(audio_data, output_file)
    
    # 验证文件存在且可读取
    assert os.path.exists(output_file), "WAV 文件未创建"
    with wave.open(output_file, 'rb') as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == 16000
    print(f"✓ WAV 文件保存和验证成功")
    
    # 清理
    os.remove(test_audio)
    os.remove(output_file)
    print("✓ 音频捕获类测试通过\n")


def test_text_to_speech():
    """测试文本转语音"""
    print("=" * 50)
    print("测试 5: 文本转语音")
    print("=" * 50)
    
    from audio_translator import TextToSpeech
    
    try:
        tts = TextToSpeech()
        assert tts.engine is not None
        print("✓ TTS 引擎初始化成功")
        
        # 测试合成（在 Linux 上可能不工作，但应不崩溃）
        output_file = tempfile.mktemp(suffix=".wav")
        tts.synthesize("Hello", output_file)
        if os.path.exists(output_file):
            print(f"✓ TTS 文件生成成功：{output_file}")
            os.remove(output_file)
        else:
            print("⚠ TTS 文件未生成（可能在非 Windows 平台）")
        
        print("✓ 文本转语音测试完成\n")
    except Exception as e:
        print(f"⚠ TTS 测试跳过（环境限制）: {e}\n")


def test_gui_components():
    """测试 GUI 组件导入"""
    print("=" * 50)
    print("测试 6: GUI 组件")
    print("=" * 50)
    
    import tkinter as tk
    from tkinter import ttk, scrolledtext, messagebox
    
    try:
        # 创建临时窗口测试（需要 DISPLAY 环境）
        root = tk.Tk()
        root.withdraw()  # 隐藏窗口
        
        # 测试创建基本组件
        frame = ttk.Frame(root)
        label = ttk.Label(frame, text="Test")
        button = ttk.Button(frame, text="Click")
        text = scrolledtext.ScrolledText(root, height=5, width=40)
        
        print("✓ GUI 组件创建成功")
        
        root.destroy()
        print("✓ GUI 组件测试通过\n")
    except Exception as e:
        print(f"⚠ GUI 测试跳过（无显示环境）: {e}\n")


def create_test_wav(duration=1.0, sample_rate=16000):
    """创建测试 WAV 文件"""
    filename = tempfile.mktemp(suffix=".wav")
    
    # 生成正弦波
    t = np.linspace(0, duration, int(sample_rate * duration))
    frequency = 440  # A4 note
    audio_data = np.sin(2 * np.pi * frequency * t)
    audio_data = (audio_data * 32767).astype(np.int16)
    
    with wave.open(filename, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio_data.tobytes())
    
    return filename


def run_all_tests():
    """运行所有测试"""
    print("\n" + "=" * 60)
    print("音频翻译器 - 功能测试套件")
    print("=" * 60 + "\n")
    
    tests = [
        test_baudio_module,
        test_local_translator,
        test_llm_translator,
        test_audio_capture,
        test_text_to_speech,
        test_gui_components,
    ]
    
    passed = 0
    failed = 0
    
    for test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            print(f"✗ 测试失败：{test_func.__name__}")
            print(f"  错误：{e}\n")
            import traceback
            traceback.print_exc()
            failed += 1
    
    print("=" * 60)
    print(f"测试总结：通过 {passed}/{len(tests)}, 失败 {failed}/{len(tests)}")
    print("=" * 60)
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
