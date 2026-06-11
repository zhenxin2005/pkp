
import threading
import queue
import time
import yaml
from pathlib import Path
from typing import Optional


_LOG_FILE = Path(__file__).resolve().parent.parent / "logs" / "diagnostic.log"


def _ts():
    return time.strftime("%H:%M:%S") + f".{time.time() % 1:.3f}"[2:5]


def _tlog(msg):
    """TTS 日志，同时输出到终端和文件"""
    line = f"[{_ts()}] [TTS] {msg}"
    print(line)
    try:
        _LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass

try:
    import pyttsx3
except ImportError:
    pyttsx3 = None


class TTSEngine:
    def __init__(self, rate=150, enabled=True):
        self.rate = rate
        self.enabled = enabled and pyttsx3 is not None
        self.engine = None
        self.queue = queue.Queue()
        self.thread = None
        self.running = False
        self.last_spoken = {}
        self.cooldown = 0.3
        self._engine_lock = threading.Lock()
        # 引擎在 _worker 线程中初始化，避免跨线程 COM 对象问题

    @classmethod
    def from_config(cls, config_path="config/settings.yaml"):
        config = cls._load_config(config_path)
        tts_config = config.get('tts', {})
        return cls(
            rate=tts_config.get('rate', 150),
            enabled=tts_config.get('enabled', True)
        )

    @staticmethod
    def _load_config(config_path):
        config_path = Path(config_path)
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        return {}

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        self.running = True
        self.thread = threading.Thread(target=self._worker, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1)
        if self.engine:
            try:
                self.engine.endLoop()
            except Exception:
                pass
            self.engine.stop()

    def _worker(self):
        # 在工作线程中初始化引擎，确保 COM 对象在同一个线程创建和使用
        _tlog("开始初始化引擎...")
        if self.enabled:
            try:
                self.engine = pyttsx3.init()
                voices = self.engine.getProperty('voices')
                for voice in voices:
                    if 'Chinese' in voice.name or 'chinese' in voice.name or '中文' in voice.name:
                        self.engine.setProperty('voice', voice.id)
                        break
                self.engine.setProperty('rate', self.rate)
                _tlog("引擎初始化成功")
            except Exception as e:
                _tlog(f"引擎初始化失败: {e}")
                self.enabled = False

        # 启动引擎事件循环（只需一次，后续用 isBusy() 轮询）
        _tlog(f"工作线程就绪, enabled={self.enabled}, engine={self.engine is not None}")
        if self.enabled and self.engine:
            try:
                self.engine.startLoop(False)
                _tlog("引擎事件循环已启动")
            except Exception as e:
                _tlog(f"启动事件循环失败: {e}")

        while self.running:
            try:
                text = self.queue.get(timeout=0.1)
                if self.enabled and self.engine:
                    _tlog(f"播报: '{text}'")
                    with self._engine_lock:
                        try:
                            self.engine.say(text)
                            # 用 iterate() 驱动事件循环 + isBusy() 轮询判断完成
                            while self.engine.isBusy():
                                self.engine.iterate()
                                time.sleep(0.05)
                            _tlog(f"播报完成: '{text}'")
                        except Exception as e:
                            _tlog(f"播报异常: {e}")
                            try:
                                self._reinit_engine()
                            except Exception:
                                pass
            except queue.Empty:
                continue
        _tlog("工作线程退出")

    def _reinit_engine(self):
        try:
            self.engine = pyttsx3.init()
            voices = self.engine.getProperty('voices')
            for voice in voices:
                if 'Chinese' in voice.name or 'chinese' in voice.name:
                    self.engine.setProperty('voice', voice.id)
                    break
            self.engine.setProperty('rate', self.rate)
        except Exception:
            self.enabled = False

    def speak(self, text):
        if self.enabled:
            self.queue.put(text)
            _tlog(f"speak 入队: '{text}' (队列大小={self.queue.qsize()})")
        else:
            _tlog(f"speak 被忽略 (未启用): '{text}'")

    def announce_card(self, hand_id, card):
        key = (hand_id, card)
        now = time.time()
        if key in self.last_spoken and now - self.last_spoken[key] < self.cooldown:
            return
        text = f"手环{hand_id}，{card}"
        self.speak(text)
        self.last_spoken[key] = now

    def announce_number(self, number):
        key = f"number_{number}"
        now = time.time()
        if key in self.last_spoken and now - self.last_spoken[key] < self.cooldown:
            _tlog(f"announce_number('{number}'): 被 cooldown 拦截 (剩余{self.cooldown - (now - self.last_spoken[key]):.1f}s)")
            return
        text = f"数字{number}"
        _tlog(f"announce_number('{number}'): 入队 -> '{text}'")
        self.speak(text)
        self.last_spoken[key] = now

    def set_cooldown(self, seconds):
        self.cooldown = seconds

    def clear_cooldown(self):
        self.last_spoken.clear()


def test_tts():
    print("=== 测试语音播报模块 ===")

    tts = TTSEngine()
    tts.start()

    try:
        print("测试播报...")
        tts.announce_card(1, "红桃A")
        time.sleep(1)
        tts.announce_card(2, "黑桃K")
        time.sleep(1)
        tts.announce_card(3, "方块7")
        
        print("等待播报完成...")
        time.sleep(3)
        
    except KeyboardInterrupt:
        print("\n用户中断")
    finally:
        tts.stop()


if __name__ == "__main__":
    test_tts()
