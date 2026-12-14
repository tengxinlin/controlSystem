# -*- coding: utf-8 -*-
"""运行期路径解析：统一管理"可写数据文件"与"只读资源文件"的位置。

设计目标
--------
1. config.json / test.db 属于用户可查看、可修改的数据文件，必须放在
   "程序所在目录"：
     - 开发（源码运行）：本文件所在目录，即项目根目录；
     - 打包（PyInstaller 等 frozen）：可执行文件所在目录。
   绝不使用当前工作目录（CWD），也绝不写入 sys._MEIPASS（onefile 模式下
   该目录是临时解包目录，程序退出即删除，写入的数据会丢失）。
2. map.html、leaflet.js 等只读资源用 resource_path() 定位，打包后指向
   sys._MEIPASS，不参与读写。
3. 若可执行文件所在目录不可写（典型场景：安装到 Program Files），自动
   回退到用户目录，并打印明确提示，保证程序仍能运行且配置可持久化。

环境变量
--------
PORT_APP_DIR：可选。强制指定数据目录（便于多实例部署或测试），
              设置后优先级高于上述所有规则。
"""

import os
import shutil
import sys

# 数据文件名（集中定义，避免各模块各自硬编码字符串）
CONFIG_FILENAME = "config.json"
DB_FILENAME = "test.db"
LOG_DIR_NAME = "log"

# 强制指定数据目录的环境变量名
DATA_DIR_ENV = "PORT_APP_DIR"

# 目录不可写时，回退目录的父级（Windows 取 LOCALAPPDATA）
_FALLBACK_PARENT_ENV = "LOCALAPPDATA"

_cache_data_dir = None


def ensure_safe_console() -> None:
    """保证 print 不会因编码问题中断程序。

    Windows 中文环境下 stdout 编码为 GBK，而项目中大量日志使用 "✓""⚠" 等
    字符；打包成 exe 后一旦输出到控制台/管道就会抛 UnicodeEncodeError。
    这里把无法编码的字符降级为 "?"，保留原编码以免中文变乱码。
    """
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name, None)
        if stream is None:
            continue
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError, OSError):
            # 极少数环境（无 buffer 的包装流）不支持 reconfigure，忽略即可
            pass


ensure_safe_console()


def is_frozen() -> bool:
    """是否运行在打包后的可执行文件中（PyInstaller / py2exe 等）"""
    return bool(getattr(sys, "frozen", False))


def executable_dir() -> str:
    """可执行文件 / 项目根目录的绝对路径（不判断可写性）。

    - 打包模式：sys.executable 所在目录（Nuitka/PyInstaller 均适用）；
    - 源码模式：本文件所在目录（项目根），与启动时的工作目录无关。
    """
    if is_frozen():
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def resource_dir() -> str:
    """只读资源目录。

    onefile 打包时为 sys._MEIPASS（临时解包目录），仅用于读取，
    不得向其中写入任何需要持久化的文件。
    """
    if is_frozen():
        base = getattr(sys, "_MEIPASS", None)
        if base:
            return os.path.abspath(base)
    return executable_dir()


def _is_writable(directory: str) -> bool:
    """通过创建/删除探测文件判断目录是否可写"""
    if not os.path.isdir(directory):
        return False
    probe = os.path.join(directory, ".write_probe_%d" % os.getpid())
    try:
        with open(probe, "w", encoding="utf-8") as f:
            f.write("probe")
        os.remove(probe)
        return True
    except OSError:
        return False


def _fallback_dir() -> str:
    """可执行文件目录不可写时的回退目录"""
    parent = os.environ.get(_FALLBACK_PARENT_ENV) or os.path.expanduser("~")
    app_name = os.path.splitext(os.path.basename(sys.executable or "app"))[0]
    return os.path.join(parent, app_name, "data")


def app_dir() -> str:
    """可写数据目录（config.json / test.db 的存放位置）。

    优先级：PORT_APP_DIR 环境变量 > 可执行文件所在目录 > 用户目录回退。
    结果会被缓存，避免重复做可写性探测。
    """
    global _cache_data_dir
    if _cache_data_dir and os.path.isdir(_cache_data_dir):
        return _cache_data_dir

    env_dir = os.environ.get(DATA_DIR_ENV)
    if env_dir:
        target = os.path.abspath(os.path.expanduser(env_dir))
        try:
            os.makedirs(target, exist_ok=True)
            _cache_data_dir = target
            print("[路径] 使用环境变量 %s 指定的数据目录: %s" % (DATA_DIR_ENV, target))
            return target
        except OSError as e:
            print("[路径] 环境变量 %s 指定的目录不可用(%s)，改用默认规则" % (DATA_DIR_ENV, e))

    base = executable_dir()
    if _is_writable(base):
        _cache_data_dir = base
        return base

    fallback = _fallback_dir()
    try:
        os.makedirs(fallback, exist_ok=True)
    except OSError as e:
        print("[路径] 回退目录创建失败: %s" % e)
    print("[路径] 警告: 程序目录不可写(%s)，数据将保存到: %s" % (base, fallback))
    _cache_data_dir = fallback
    return fallback


def data_path(filename: str) -> str:
    """返回数据文件的绝对路径（所在目录会自动创建）"""
    directory = app_dir()
    try:
        os.makedirs(directory, exist_ok=True)
    except OSError as e:
        print("[路径] 数据目录创建失败: %s" % e)
    return os.path.join(directory, filename)


def resource_path(relative: str) -> str:
    """返回只读资源的绝对路径（如 map.html），优先打包解包目录"""
    return os.path.join(resource_dir(), relative)


def log_dir() -> str:
    """日志目录：<程序目录>/log（开发=项目目录，打包=exe 同目录）。

    与 config.json、test.db 遵循同一套可写目录规则，确保调试与发布后
    都能在同一位置查看日志。
    """
    directory = os.path.join(app_dir(), LOG_DIR_NAME)
    try:
        os.makedirs(directory, exist_ok=True)
    except OSError as e:
        print("[路径] 日志目录创建失败: %s" % e)
    return directory


def seed_file(filename: str, target: str = None, extra_sources=()) -> str:
    """首次运行时把模板文件复制到数据目录。

    查找顺序：
      - 打包模式：只读资源目录 > 可执行文件目录，均支持 `<name>` 与
        `<name>.template`（部署时把 test.db 与 exe 放在一起即可作为种子）；
      - 源码模式：只认显式的 `<name>.template`，不复制项目中的实体数据文件
        （避免把大体积的 test.db 复制到其他目录）。

    目标文件已存在时不做任何操作。
    返回目标路径（可能仍不存在，由调用方按默认逻辑创建）。
    """
    target = target or data_path(filename)
    if os.path.exists(target):
        return target

    candidates = []
    if is_frozen():
        for directory in (resource_dir(), executable_dir()):
            candidates.append(os.path.join(directory, filename))
            candidates.append(os.path.join(directory, filename + ".template"))
    else:
        candidates.append(os.path.join(executable_dir(), filename + ".template"))
    candidates.extend(extra_sources)

    target_abs = os.path.abspath(target)
    for src in candidates:
        if not src or not os.path.isfile(src):
            continue
        if os.path.abspath(src) == target_abs:
            continue
        try:
            os.makedirs(os.path.dirname(target_abs), exist_ok=True)
            shutil.copy2(src, target_abs)
            print("[路径] 已从模板初始化文件: %s -> %s" % (src, target_abs))
            return target_abs
        except OSError as e:
            print("[路径] 复制模板文件失败(%s): %s" % (src, e))

    return target_abs


def describe_paths() -> str:
    """返回路径诊断信息，便于启动日志与现场排查"""
    lines = [
        "========== 路径诊断 ==========",
        "运行模式      : %s" % ("打包(frozen)" if is_frozen() else "源码(debug)"),
        "可执行文件目录: %s" % executable_dir(),
        "只读资源目录  : %s" % resource_dir(),
        "数据目录      : %s" % app_dir(),
        "配置文件      : %s" % os.path.join(app_dir(), CONFIG_FILENAME),
        "数据库文件    : %s" % os.path.join(app_dir(), DB_FILENAME),
        "当前工作目录  : %s" % os.getcwd(),
        "==============================",
    ]
    return "\n".join(lines)
