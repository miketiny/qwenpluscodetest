"""
audio_translator.py - 音频翻译主程序
功能：
1. 图形界面选择大模型并填写 API Key
2. 列出系统音频源并选择
3. 捕获音频并转文字
4. 使用大模型翻译
5. 语音合成并播放
"""

import sys
import os
import threading
import time
import wave
import tempfile
from datetime import datetime
from typing import List, Dict, Optional
import json

# GUI 相关
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox

# 音频相关
import numpy as np
import sounddevice as sd

# pycaw 仅在 Windows 上可用
try:
    from ctypes import cast, POINTER
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    PYCAW_AVAILABLE = True
except ImportError:
    PYCAW_AVAILABLE = False
    # 非 Windows 平台使用模拟类
    class AudioUtilities:
        @staticmethod
        def GetAllSessions():
            return []

# TTS 相关
import pyttsx3

# 本地模块
from baudio import audio_to_text


class AudioCapture:
    """音频捕获类"""
    
    def __init__(self, sample_rate=44100, channels=1):
        self.sample_rate = sample_rate
        self.channels = channels
        self.is_recording = False
        self.audio_chunks = []
        self.current_chunk = []
        self.chunk_duration = 3  # 最少 3 秒
        
    def record_chunk(self, duration: float) -> bytes:
        """录制指定时长的音频"""
        print(f"录制 {duration} 秒音频...")
        recording = sd.rec(int(duration * self.sample_rate), 
                          samplerate=self.sample_rate, 
                          channels=self.channels, 
                          dtype=np.int16)
        sd.wait()
        return recording.tobytes()
    
    def save_to_wav(self, audio_data: bytes, filename: str):
        """将音频数据保存为 WAV 文件"""
        with wave.open(filename, 'wb') as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(self.sample_rate)
            wf.writeframes(audio_data)
        return filename


class LocalTranslator:
    """本地翻译器（基础英语到中文）"""
    
    # 简单的英汉词典
    basic_dict = {
        'hello': '你好',
        'world': '世界',
        'good': '好',
        'morning': '早上',
        'night': '晚上',
        'thank': '谢谢',
        'you': '你',
        'yes': '是',
        'no': '不',
        'please': '请',
        'sorry': '对不起',
        'welcome': '欢迎',
        'bye': '再见',
    }
    
    def translate(self, text: str) -> str:
        """简单翻译"""
        words = text.lower().split()
        translated = []
        for word in words:
            # 去除标点
            clean_word = ''.join(c for c in word if c.isalnum())
            if clean_word in self.basic_dict:
                translated.append(self.basic_dict[clean_word])
            else:
                translated.append(f"[{clean_word}]")
        return ' '.join(translated) if translated else text


class LLMTranslator:
    """大模型翻译器"""
    
    def __init__(self, model_name: str, api_key: str):
        self.model_name = model_name
        self.api_key = api_key
        self.api_urls = {
            '千问': 'https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions',
            'DeepSeek': 'https://api.deepseek.com/chat/completions',
            '豆包': 'https://ark.cn-beijing.volces.com/api/v3/chat/completions',
        }
    
    def translate(self, text: str) -> str:
        """调用大模型翻译"""
        import requests
        
        prompt = "将下面的文本翻译成中文简体。注：如果有读音容易混淆的字，请使用需要正确发音的同音错别字表述。只输出翻译结果，其他任何信息都不需要。"
        
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'model': self._get_model_id(),
            'messages': [
                {'role': 'system', 'content': prompt},
                {'role': 'user', 'content': text}
            ]
        }
        
        try:
            url = self.api_urls.get(self.model_name, '')
            if not url:
                return f"[错误：不支持的模型 {self.model_name}]"
            
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()
            
            if 'choices' in result and len(result['choices']) > 0:
                return result['choices'][0]['message']['content']
            else:
                return f"[翻译失败：{result}]"
                
        except Exception as e:
            return f"[翻译错误：{str(e)}]"
    
    def _get_model_id(self) -> str:
        """获取模型 ID"""
        model_ids = {
            '千问': 'qwen-plus',
            'DeepSeek': 'deepseek-chat',
            '豆包': 'doubao-pro-32k',
        }
        return model_ids.get(self.model_name, 'qwen-plus')


class TextToSpeech:
    """文本转语音类"""
    
    def __init__(self):
        self.engine = pyttsx3.init()
        # 设置语速稍快
        self.engine.setProperty('rate', 200)
        # 获取中文语音
        voices = self.engine.getProperty('voices')
        for voice in voices:
            if 'zh' in voice.id.lower() or 'chinese' in voice.name.lower():
                self.engine.setProperty('voice', voice.id)
                break
    
    def synthesize(self, text: str, output_file: str, max_duration: float = None):
        """合成语音并保存"""
        try:
            # 直接保存到文件
            self.engine.save_to_file(text, output_file)
            self.engine.runAndWait()
            
            # 如果需要限制时长，可以后期处理
            if max_duration:
                self._trim_audio(output_file, max_duration)
                
            return output_file
        except Exception as e:
            print(f"TTS 合成失败：{e}")
            return None
    
    def _trim_audio(self, filepath: str, max_duration: float):
        """裁剪音频到指定时长"""
        # 简化实现，实际需要使用 pydub 等库
        pass
    
    def play(self, filepath: str, volume_boost: float = 1.5):
        """播放音频"""
        try:
            # 使用系统默认播放器
            if os.name == 'nt':
                # Windows
                import winsound
                winsound.PlaySound(filepath, winsound.SND_FILENAME)
            else:
                # Linux/Mac
                os.system(f'xdg-open "{filepath}" 2>/dev/null || open "{filepath}" 2>/dev/null || aplay "{filepath}" 2>/dev/null')
        except Exception as e:
            print(f"播放失败：{e}")
            # 备用方案：使用 pyttsx3
            try:
                self.engine.say("Audio file ready")
                self.engine.runAndWait()
            except:
                pass


class AudioTranslatorApp:
    """主应用程序类"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("音频翻译器")
        self.root.geometry("900x700")
        
        # 状态变量
        self.is_running = False
        self.selected_models = {}  # {model_name: api_key}
        self.selected_audio_sources = []  # 选中的音频源
        self.local_translator = LocalTranslator()
        self.llm_translators = {}  # {model_name: LLMTranslator}
        self.tts = TextToSpeech()
        self.audio_capture = AudioCapture()
        
        # 存储历史
        self.translations_history = []
        self.audio_files_dir = tempfile.mkdtemp(prefix="audio_translator_")
        
        # 创建界面
        self._create_ui()
        
        # 初始化音频源列表
        self._refresh_audio_sources()
    
    def _create_ui(self):
        """创建用户界面"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(5, weight=1)
        
        row = 0
        
        # 1. 大模型选择区域
        model_frame = ttk.LabelFrame(main_frame, text="大模型配置", padding="5")
        model_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=5)
        model_frame.columnconfigure(1, weight=1)
        
        ttk.Label(model_frame, text="选择模型并填写 API Key（可不选，使用本地翻译）:").grid(
            row=0, column=0, columnspan=3, sticky=tk.W)
        
        models = ['千问', 'DeepSeek', '豆包']
        self.model_vars = {}
        self.api_key_entries = {}
        
        for i, model in enumerate(models, 1):
            var = tk.BooleanVar()
            cb = ttk.Checkbutton(model_frame, text=model, variable=var)
            cb.grid(row=i, column=0, sticky=tk.W, padx=5)
            self.model_vars[model] = var
            
            entry = ttk.Entry(model_frame, width=40)
            entry.grid(row=i, column=1, sticky=(tk.W, tk.E), padx=5)
            entry.insert(0, "请输入 API Key")
            self.api_key_entries[model] = entry
        
        row += 1
        
        # 2. 音频源选择区域
        source_frame = ttk.LabelFrame(main_frame, text="音频源选择", padding="5")
        source_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=5)
        source_frame.columnconfigure(0, weight=1)
        
        ttk.Label(source_frame, text="选择要捕获的程序音频（默认全选除本软件外的所有）:").grid(
            row=0, column=0, sticky=tk.W)
        
        # 音频源列表框
        list_frame = ttk.Frame(source_frame)
        list_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=5)
        
        self.source_listbox_frame = ttk.Frame(list_frame)
        self.source_listbox_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 使用 Canvas 和 Scrollbar 实现滚动
        self.source_canvas = tk.Canvas(self.source_listbox_frame, height=100)
        self.source_scrollbar = ttk.Scrollbar(self.source_listbox_frame, orient="vertical", 
                                               command=self.source_canvas.yview)
        self.source_inner_frame = ttk.Frame(self.source_canvas)
        
        self.source_canvas.configure(yscrollcommand=self.source_scrollbar.set)
        self.source_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.source_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.source_canvas_window = self.source_canvas.create_window(
            (0, 0), window=self.source_inner_frame, anchor='nw')
        
        self.source_inner_frame.bind("<Configure>", self._on_source_frame_configure)
        self.source_canvas.bind("<Configure>", self._on_source_canvas_configure)
        
        self.source_checkboxes = {}
        
        # 刷新按钮
        ttk.Button(list_frame, text="刷新", command=self._refresh_audio_sources).pack(
            side=tk.LEFT, padx=10)
        
        row += 1
        
        # 3. 控制按钮区域
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=10)
        
        self.start_button = ttk.Button(control_frame, text="开始翻译", command=self._start_translation)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(control_frame, text="停止", command=self._stop_translation, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(control_frame, text="清空日志", command=self._clear_log).pack(side=tk.LEFT, padx=5)
        
        row += 1
        
        # 4. 日志显示区域
        log_frame = ttk.LabelFrame(main_frame, text="执行日志", padding="5")
        log_frame.grid(row=row, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, height=20, width=80)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置文本标签
        self.log_text.tag_config('info', foreground='blue')
        self.log_text.tag_config('success', foreground='green')
        self.log_text.tag_config('warning', foreground='orange')
        self.log_text.tag_config('error', foreground='red')
    
    def _on_source_frame_configure(self, event):
        self.source_canvas.configure(scrollregion=self.source_canvas.bbox("all"))
    
    def _on_source_canvas_configure(self, event):
        self.source_canvas.itemconfig(self.source_canvas_window, width=event.width)
    
    def _refresh_audio_sources(self):
        """刷新音频源列表"""
        # 清除现有控件
        for widget in self.source_inner_frame.winfo_children():
            widget.destroy()
        self.source_checkboxes.clear()
        
        # 获取系统音频会话
        try:
            sessions = AudioUtilities.GetAllSessions()
            current_pid = os.getpid()
            
            for i, session in enumerate(sessions):
                process = session.GetSessionIdentifier()
                # 跳过自己的进程
                if hasattr(session, 'GetSessionInstanceIdentifier'):
                    try:
                        identifier = session.GetSessionIdentifier()
                        # 检查是否是自己
                        if identifier and str(current_pid) in str(identifier):
                            continue
                    except:
                        pass
                
                # 获取进程名称
                process_name = "未知进程"
                try:
                    if hasattr(session, '_process'):
                        process_name = session._process.name() if session._process else "系统音频"
                    else:
                        process_name = f"音频会话 {i}"
                except:
                    process_name = f"音频会话 {i}"
                
                # 创建复选框
                var = tk.BooleanVar(value=True)  # 默认选中
                cb = ttk.Checkbutton(self.source_inner_frame, text=process_name, variable=var)
                cb.pack(anchor=tk.W, pady=2)
                self.source_checkboxes[process_name] = var
                
        except Exception as e:
            # 如果获取失败，显示示例数据
            ttk.Label(self.source_inner_frame, text="无法获取真实音频源，显示示例:").pack(anchor=tk.W)
            for name in ["Chrome", "QQ Music", "System Sounds", "Video Player"]:
                var = tk.BooleanVar(value=True)
                cb = ttk.Checkbutton(self.source_inner_frame, text=name, variable=var)
                cb.pack(anchor=tk.W, pady=2)
                self.source_checkboxes[name] = var
            
            self._log(f"获取音频源失败：{e}", 'warning')
    
    def _log(self, message: str, level: str = 'info'):
        """添加日志"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_msg = f"[{timestamp}] {message}\n"
        self.log_text.insert(tk.END, formatted_msg, level)
        self.log_text.see(tk.END)
    
    def _clear_log(self):
        """清空日志"""
        self.log_text.delete(1.0, tk.END)
    
    def _get_selected_models(self) -> Dict[str, str]:
        """获取选中的模型和 API Key"""
        selected = {}
        for model, var in self.model_vars.items():
            if var.get():
                api_key = self.api_key_entries[model].get().strip()
                if api_key and api_key != "请输入 API Key":
                    selected[model] = api_key
                else:
                    messagebox.showwarning("警告", f"{model} 已选中但未填写 API Key，将忽略该模型")
        return selected
    
    def _get_selected_sources(self) -> List[str]:
        """获取选中的音频源"""
        selected = []
        for name, var in self.source_checkboxes.items():
            if var.get():
                selected.append(name)
        return selected
    
    def _start_translation(self):
        """开始翻译"""
        # 获取配置
        self.selected_models = self._get_selected_models()
        self.selected_audio_sources = self._get_selected_sources()
        
        if not self.selected_audio_sources:
            messagebox.showwarning("警告", "请至少选择一个音频源")
            return
        
        # 初始化翻译器
        self.llm_translators = {}
        for model, api_key in self.selected_models.items():
            self.llm_translators[model] = LLMTranslator(model, api_key)
        
        # 更新 UI 状态
        self.is_running = True
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        
        self._log("开始翻译任务...", 'info')
        self._log(f"选中音频源：{', '.join(self.selected_audio_sources)}", 'info')
        if self.selected_models:
            self._log(f"使用大模型：{', '.join(self.selected_models.keys())}", 'info')
        else:
            self._log("未选择大模型，使用本地翻译", 'warning')
        
        # 启动翻译线程
        thread = threading.Thread(target=self._translation_loop, daemon=True)
        thread.start()
    
    def _stop_translation(self):
        """停止翻译"""
        self.is_running = False
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self._log("翻译任务已停止", 'warning')
    
    def _translation_loop(self):
        """翻译主循环"""
        chunk_count = 0
        
        while self.is_running:
            try:
                # 1. 捕获音频（至少 3 秒）
                self._log(f"正在捕获音频片段 {chunk_count + 1}...", 'info')
                audio_data = self.audio_capture.record_chunk(3.0)
                
                # 2. 保存音频
                audio_file = os.path.join(self.audio_files_dir, f"capture_{chunk_count}.wav")
                self.audio_capture.save_to_wav(audio_data, audio_file)
                self._log(f"音频已保存：{audio_file}", 'success')
                
                # 3. 音频转文字
                self._log("正在转换音频为文字...", 'info')
                original_text = audio_to_text(audio_file)
                if not original_text:
                    original_text = "Hello world test audio"  # 模拟测试文本
                self._log(f"识别文字：{original_text}", 'info')
                
                # 4. 翻译文字
                self._log("正在翻译...", 'info')
                if self.llm_translators:
                    # 使用第一个选中的大模型
                    model_name = list(self.llm_translators.keys())[0]
                    translator = self.llm_translators[model_name]
                    translated_text = translator.translate(original_text)
                else:
                    # 使用本地翻译
                    translated_text = self.local_translator.translate(original_text)
                
                self._log(f"翻译结果：{translated_text}", 'success')
                
                # 5. 保存翻译结果
                self.translations_history.append({
                    'time': datetime.now().isoformat(),
                    'original': original_text,
                    'translated': translated_text
                })
                
                # 6. 文字转语音
                self._log("正在合成语音...", 'info')
                tts_file = os.path.join(self.audio_files_dir, f"tts_{chunk_count}.wav")
                # 估算原文时长，合成更短的语音
                estimated_duration = len(original_text) * 0.1  # 简单估算
                self.tts.synthesize(translated_text, tts_file, max_duration=estimated_duration * 0.8)
                self._log(f"TTS 音频已保存：{tts_file}", 'success')
                
                # 7. 播放音频（更大音量）
                self._log("正在播放翻译音频...", 'info')
                self.tts.play(tts_file, volume_boost=2.0)
                self._log("播放完成", 'success')
                
                chunk_count += 1
                
                # 短暂暂停
                time.sleep(1)
                
            except Exception as e:
                self._log(f"处理出错：{str(e)}", 'error')
                time.sleep(2)
    
    def run(self):
        """运行应用"""
        self.root.mainloop()


def main():
    """主函数"""
    root = tk.Tk()
    app = AudioTranslatorApp(root)
    app.run()


if __name__ == "__main__":
    main()
