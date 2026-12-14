# -*- coding: utf-8 -*-
"""文件日志管理：把界面日志同步落盘，方便调试与现场排查。

日志位置：<程序目录>/log/app_YYYY-MM-DD.log
  - 源码运行：项目目录下的 log/
  - 打包运行：exe 同目录下的 log/

设计要点：
1. 按天分文件，自动清理超过 KEEP_DAYS 天的旧日志；
2. 每行写入后立即 flush，程序被强杀也不丢已记录内容；
3. UTF-8 + errors="replace"，任何字符都不会导致写日志失败；
4. 写盘失败绝不影响主流程（异常内部吞掉，仅在控制台提示）；
5. 线程安全：QThread、MQTT 回调等并发调用同一写入器。
"""

import os
import sys
import threading
import traceback
from datetime import datetime
from typing import Optional

from app_paths import describe_paths, log_dir

KEEP_DAYS = 30
FILE_PREFIX = "app_"
_SEP = "=" * 66


class _DailyFileWriter:
    """按天分文件的日志写入器（线程安全、异常安全）"""

    def __init__(self, directory: str, prefix: str = FILE_PREFIX, keep_days: int = KEEP_DAYS):
        self.directory = directory
        self.prefix = prefix
        self.keep_days = keep_days
        self._lock = threading.Lock()
        self._date = None
        self._handle = None
        self._pruned_on = None

    # ---------- 对外接口 ----------
    @property
    def path(self) -> str:
        """今日日志文件的完整路径"""
        return os.path.join(self.directory, "%s%s.log" % (self.prefix, self._today()))

    def write(self, text) -> None:
        """追加一行日志；永不抛异常"""
        if text is None:
            return
        text = str(text)
        if not text.endswith("\n"):
            text += "\n"
        with self._lock:
            try:
                self._ensure_open()
                if self._handle is None:
                    return
                self._handle.write(text)
                self._handle.flush()
            except Exception as e:  # 磁盘满、权限变化等
                print("[日志] 写入文件失败: %s" % e)

    def close(self) -> None:
        with self._lock:
            try:
                if self._handle:
                    self._handle.close()
            except Exception:
                pass
            finally:
                self._handle = None
                self._date = None

    # ---------- 内部实现 ----------
    @staticmethod
    def _today() -> str:
        return datetime.now().strftime("%Y-%m-%d")

    def _ensure_open(self) -> None:
        """跨天时自动切换到新文件，并按需清理过期日志"""
        today = self._today()
        if self._handle is not None and self._date == today:
            return
        try:
            if self._handle:
                self._handle.close()
        except Exception:
            pass
        self._handle = None
        try:
            os.makedirs(self.directory, exist_ok=True)
            self._handle = open(
                os.path.join(self.directory, "%s%s.log" % (self.prefix, today)),
                "a", encoding="utf-8", errors="replace",
            )
            self._date = today
        except OSError as e:
            print("[日志] 无法打开日志文件: %s" % e)
            self._handle = None

        if self._pruned_on != today:
            self._prune()
            self._pruned_on = today

    def _prune(self) -> None:
        """删除超过保留期的日志文件（只用 mtime 判断，不解析文件名）"""
        if not self.keep_days or self.keep_days <= 0:
            return
        try:
            cutoff = datetime.now().timestamp() - self.keep_days * 86400
            for name in os.listdir(self.directory):
                if not (name.startswith(self.prefix) and name.endswith(".log")):
                    continue
                path = os.path.join(self.directory, name)
                try:
                    if os.path.getmtime(path) < cutoff:
                        os.remove(path)
                except OSError:
                    pass
        except OSError:
            pass


_writer: Optional[_DailyFileWriter] = None
_log_file: Optional[str] = None


def init_logging(keep_days: int = KEEP_DAYS) -> str:
    """初始化文件日志（幂等），返回今日日志文件路径"""
    global _writer, _log_file
    if _writer is not None:
        return _log_file

    _writer = _DailyFileWriter(log_dir(), keep_days=keep_days)
    _log_file = _writer.path

    # 会话分隔头：便于在一份日志中区分每次启动
    _writer.write("")
    _writer.write(_SEP)
    _writer.write("%s  程序启动" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    _writer.write(describe_paths())
    _writer.write(_SEP)
    return _log_file


def get_log_file() -> str:
    """当前日志文件路径（未初始化时先初始化）"""
    if _writer is None:
        return init_logging()
    return _writer.path


def get_log_dir() -> str:
    return log_dir()


def write_log(text) -> None:
    """写入日志文件（自动初始化，永不抛异常）"""
    try:
        if _writer is None:
            init_logging()
        _writer.write(text)
    except Exception as e:
        print("[日志] 写日志失败: %s" % e)


def install_excepthook() -> None:
    """未捕获异常也写入日志：打包为窗口程序后没有控制台，这是唯一的现场线索"""
    def _hook(exc_type, exc_value, exc_tb):
        try:
            write_log("!!! 未捕获异常，程序可能异常退出 !!!")
            detail = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
            write_log(detail.rstrip())
        except Exception:
            pass
        sys.__excepthook__(exc_type, exc_value, exc_tb)

    sys.excepthook = _hook
