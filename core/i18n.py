"""
国际化支持模块 (i18n)
支持中英文切换
"""

import os
import json
import logging

logger = logging.getLogger(__name__)

# 语言代码映射
LANGUAGE_MAP = {
    "简体中文": "zh_CN",
    "English": "en_US",
    "zh_CN": "简体中文",
    "en_US": "English"
}

# 当前语言
_current_locale = "zh_CN"
_translations = {}


def get_i18n_dir() -> str:
    """获取i18n资源目录路径"""
    if getattr(__import__('sys'), 'frozen', False):
        # 打包后的路径
        app_dir = os.path.dirname(__import__('sys').executable)
    else:
        # 开发环境路径
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(app_dir, "resources", "i18n")


def load_translations(locale: str) -> bool:
    """
    加载指定语言的翻译文件

    Args:
        locale: 语言代码，如 "zh_CN", "en_US"

    Returns:
        bool: 是否加载成功
    """
    global _translations, _current_locale

    i18n_dir = get_i18n_dir()
    translation_file = os.path.join(i18n_dir, f"{locale}.json")

    if not os.path.exists(translation_file):
        logger.warning(f"翻译文件不存在: {translation_file}")
        # 尝试加载默认语言
        if locale != "zh_CN":
            return load_translations("zh_CN")
        return False

    try:
        with open(translation_file, "r", encoding="utf-8") as f:
            _translations = json.load(f)
        _current_locale = locale
        logger.info(f"已加载语言: {locale}")
        return True
    except Exception as e:
        logger.error(f"加载翻译文件失败: {e}")
        return False


def t(key: str, default: str = None) -> str:
    """
    获取翻译文本

    Args:
        key: 翻译键，支持点号分隔的嵌套键，如 "settings.title"
        default: 默认值，如果未找到翻译则返回此值

    Returns:
        str: 翻译后的文本
    """
    if not _translations:
        return default if default is not None else key

    # 支持嵌套键，如 "settings.title"
    keys = key.split(".")
    value = _translations

    for k in keys:
        if isinstance(value, dict) and k in value:
            value = value[k]
        else:
            return default if default is not None else key

    if isinstance(value, str):
        return value
    return default if default is not None else key


def get_current_locale() -> str:
    """获取当前语言代码"""
    return _current_locale


def get_current_language_name() -> str:
    """获取当前语言显示名称"""
    return LANGUAGE_MAP.get(_current_locale, "简体中文")


def set_locale(locale: str) -> bool:
    """
    设置语言

    Args:
        locale: 语言代码或显示名称，如 "zh_CN", "en_US", "简体中文", "English"

    Returns:
        bool: 是否设置成功
    """
    # 如果传入的是显示名称，转换为语言代码
    if locale in LANGUAGE_MAP:
        locale_code = LANGUAGE_MAP[locale]
    else:
        locale_code = locale

    return load_translations(locale_code)


def get_available_languages() -> list:
    """获取可用语言列表"""
    return ["简体中文", "English"]


# 模块加载时初始化
def _init():
    """初始化i18n模块"""
    # 尝试从配置文件读取语言设置
    try:
        if getattr(__import__('sys'), 'frozen', False):
            app_dir = os.path.dirname(__import__('sys').executable)
        else:
            app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        config_file = os.path.join(app_dir, "config", "user_settings.json")
        if os.path.exists(config_file):
            with open(config_file, "r", encoding="utf-8") as f:
                settings = json.load(f)
                language = settings.get("language", "简体中文")
                set_locale(language)
                return
    except Exception as e:
        logger.debug(f"读取语言配置失败: {e}")

    # 默认加载中文
    load_translations("zh_CN")


_init()
