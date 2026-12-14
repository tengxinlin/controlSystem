import copy
import json
import os
import sys

from app_paths import CONFIG_FILENAME, data_path, seed_file


class ConfigManager:
    """应用程序配置管理器。

    配置文件固定位于"程序所在目录"（开发时为项目目录，打包后为可执行文件
    所在目录），不随当前工作目录变化，便于用户直接查看与修改。

    若首次运行目录中缺少 config.json，会依次尝试：
      1. 从打包/项目内的模板文件（config.json 或 config.json.template）复制；
      2. 仍不存在时写入内置默认配置。
    """

    def __init__(self, config_path: str = None):
        if config_path:
            # 允许显式指定路径（测试或多配置场景）
            self.config_path = os.path.abspath(config_path)
        else:
            # 程序目录下的 config.json（打包后为 exe 同目录）
            self.config_path = data_path(CONFIG_FILENAME)
            # 首次运行：把随程序分发的模板复制到可写目录
            seed_file(CONFIG_FILENAME, self.config_path)

        # 默认配置（同时作为缺失字段的兜底，避免调用方 get 到 None）
        self.default_config = {
            "map": {
                "center": [28.0, 110.0],
                "zoom": 12
            },
            "window": {
                "width": 1024,
                "height": 768,
                "maximized": False
            },
            "other_settings": {
                "theme": "light"
            },
            "network": {
                "internal": {"ip": "http://172.18.17.149:2504", "name": "内网"},
                "external": {"ip": "http://isc.cqu.edu.cn:2504", "name": "外网"}
            },
            "controlRiverName": "",
            "reachCode": None,
            "InternetType": "外网",
            "shipDataSource": "ais",
            "aisTimeliness": 5,
            "waterLevel": 3.0,
            "weather": "晴",
            "weather_list": ["晴", "阴", "雨", "霾", "雾", "多云", "雪", "大风"],
            "weather_icons": {
                "晴": "☀️",
                "阴": "☁️",
                "雨": "🌧️",
                "霾": "🌫️",
                "雾": "🌫️",
                "多云": "⛅",
                "雪": "❄️",
                "大风": "💨"
            },
            "work_status": "收班"
        }

        # 加载配置（如果文件不存在则自动创建）
        self.config = self.load_config()
        print(f"配置文件路径: {self.config_path}")

    def load_config(self):
        """加载配置文件，若不存在则创建默认配置并保存"""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                return self._merge_with_defaults(config)
            except Exception as e:
                print(f"加载配置文件失败: {e}，将使用默认配置并尝试重新生成")
                # 如果读取失败，备份原文件并创建默认配置
                self._backup_broken_file()
                return self._create_default_config()
        else:
            # 文件不存在，创建默认配置并保存
            return self._create_default_config()

    def _backup_broken_file(self):
        """损坏的配置文件改名备份，避免直接覆盖用户数据"""
        try:
            backup = self.config_path + ".bak"
            os.replace(self.config_path, backup)
            print(f"已将无法解析的配置文件备份为: {backup}")
        except OSError as e:
            print(f"备份配置文件失败: {e}")

    def _create_default_config(self):
        """创建默认配置并保存到文件，返回默认配置副本"""
        self.config = copy.deepcopy(self.default_config)
        self.save_config()
        return self.config

    def save_config(self):
        """将当前配置保存到文件（先写临时文件再替换，避免写入中断损坏）"""
        tmp_path = self.config_path + ".tmp"
        try:
            # 确保目录存在（打包后 exe 目录或回退目录）
            directory = os.path.dirname(self.config_path)
            if directory:
                os.makedirs(directory, exist_ok=True)
            with open(tmp_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=4)
            os.replace(tmp_path, self.config_path)
            print(f"配置文件已保存至: {self.config_path}")
            return True
        except Exception as e:
            print(f"保存配置文件失败: {e}")
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except OSError:
                pass
            return False

    def get(self, *keys, default=None):
        """按层级获取配置值，例如 config.get('map', 'center')"""
        value = self.config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value

    def set(self, *keys, value):
        """按层级设置配置值，自动创建中间字典"""
        current = self.config
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        current[keys[-1]] = value

    def _merge_with_defaults(self, loaded):
        """将加载的配置与默认配置合并，确保所有默认键都存在"""
        merged = copy.deepcopy(self.default_config)
        if isinstance(loaded, dict):
            self._dict_merge(merged, loaded)
        return merged

    def _dict_merge(self, target, source):
        """递归合并字典（source 覆盖 target）"""
        for key, value in source.items():
            if key in target and isinstance(target[key], dict) and isinstance(value, dict):
                self._dict_merge(target[key], value)
            else:
                target[key] = value
