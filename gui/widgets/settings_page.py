"""
设置页面 — 使用 QFluentWidgets SettingCard 组件，自动适配主题
"""

import os
import logging

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel

from qfluentwidgets import ScrollArea, FluentIcon, SubtitleLabel, LineEdit
from qfluentwidgets.components.settings import (
    SettingCard, SwitchSettingCard,
    PushSettingCard, PrimaryPushSettingCard,
    SettingCardGroup,
)

from gui.widgets.setting_cards import (
    ComboSettingCard,
    DoubleSpinSettingCard, ColorPickerSettingCard,
    ImagePickerSettingCard,
)

from core.i18n import t

logger = logging.getLogger(__name__)


class SettingsPage(QWidget):
    """设置页面 — 6 组 SettingCardGroup"""

    setting_changed = pyqtSignal(str, object)
    check_update_requested = pyqtSignal()
    show_shortcuts_requested = pyqtSignal()
    show_about_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._loading = False
        self._init_ui()
        self._connect_signals()

    # ------------------------------------------------------------------
    # UI 构建
    # ------------------------------------------------------------------
    def _init_ui(self):
        self.mainLayout = QVBoxLayout(self)
        self.mainLayout.setContentsMargins(0, 15, 0, 0)

        self.titleLabel = SubtitleLabel(t("settings.title", "设置"), self)
        self.titleLabel.setContentsMargins(30, 0, 0, 0)
        self.mainLayout.addWidget(self.titleLabel)
        self.mainLayout.addSpacing(15)

        self.scrollArea = ScrollArea(self)
        self.scrollArea.setWidgetResizable(True)
        # 设置ScrollArea的水平滚动策略为按需显示
        self.scrollArea.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.scrollWidget = QWidget()
        self.scrollLayout = QVBoxLayout(self.scrollWidget)
        self.scrollLayout.setContentsMargins(30, 10, 30, 30)
        self.scrollLayout.setSpacing(20)
        # 确保scrollWidget能够正确响应大小变化
        self.scrollWidget.setSizePolicy(
            self.scrollWidget.sizePolicy().horizontalPolicy(),
            self.scrollWidget.sizePolicy().verticalPolicy()
        )

        self.appGroup = SettingCardGroup(t("settings.app_settings", "应用设置"), self.scrollWidget)

        self.autoUpdateCard = SwitchSettingCard(
            FluentIcon.UPDATE, t("settings.auto_update", "自动检查更新"),
            t("settings.auto_update_desc", "启动时自动检查新版本"), parent=self.appGroup)
        self.updateFreqCard = ComboSettingCard(
            FluentIcon.SYNC, t("settings.update_freq", "更新检查频率"),
            texts=[t("settings.daily", "每天"), t("settings.weekly", "每周"), t("settings.monthly", "每月")], parent=self.appGroup)

        self.appGroup.addSettingCards([
            self.autoUpdateCard, self.updateFreqCard])

        self.uiGroup = SettingCardGroup(t("settings.ui_settings", "界面设置"), self.scrollWidget)

        self.themeCard = ComboSettingCard(
            FluentIcon.PALETTE, t("settings.theme", "主题"),
            texts=[t("settings.theme_default", "默认"), t("settings.theme_custom", "自定义图片")], parent=self.uiGroup)
        self.themeColorCard = ColorPickerSettingCard(
            FluentIcon.PALETTE, t("settings.theme_color", "主题颜色"),
            content=t("settings.theme_color_desc", "选择自定义主题颜色"), parent=self.uiGroup)
        self.themeImageCard = ImagePickerSettingCard(
            FluentIcon.PHOTO, t("settings.theme_image", "主题图片"),
            content=t("settings.theme_image_desc", "选择自定义背景图片"), parent=self.uiGroup)
        self.scaleCard = DoubleSpinSettingCard(
            FluentIcon.ZOOM, t("settings.scale", "界面缩放"),
            content=t("settings.scale_desc", "调整界面字体大小，重启应用后生效"),
            min_val=0.8, max_val=1.5, step=0.1,
            default=1.0, suffix="x", parent=self.uiGroup)
        self.languageCard = ComboSettingCard(
            FluentIcon.LANGUAGE, t("settings.language", "语言"),
            content=t("settings.language_desc", "语言设置需要重启应用生效"),
            texts=["简体中文", "English"], parent=self.uiGroup)

        self.uiGroup.addSettingCards([
            self.themeCard, self.themeColorCard,
            self.themeImageCard, self.scaleCard, self.languageCard])

        self.personalGroup = SettingCardGroup(t("settings.personal_settings", "个性化设置"), self.scrollWidget)

        self.tempProjectCard = SwitchSettingCard(
            FluentIcon.HOME, t("settings.temp_project", "启动时自动创建临时项目"),
            parent=self.personalGroup)
        self.welcomeCard = SwitchSettingCard(
            FluentIcon.CHAT, t("settings.welcome_dialog", "显示欢迎对话框"),
            parent=self.personalGroup)
        self.statusBarCard = SwitchSettingCard(
            FluentIcon.INFO, t("settings.status_bar", "显示状态栏"),
            parent=self.personalGroup)
        self.autoSaveCard = SwitchSettingCard(
            FluentIcon.SAVE, t("settings.auto_save", "自动保存项目"),
            parent=self.personalGroup)

        self.personalGroup.addSettingCards([
            self.tempProjectCard, self.welcomeCard,
            self.statusBarCard, self.autoSaveCard])

        self.videoGroup = SettingCardGroup(t("settings.video_settings", "视频与导出"), self.scrollWidget)

        self.hwAccelCard = SwitchSettingCard(
            FluentIcon.SPEED_HIGH, t("settings.hw_accel", "预览硬件加速"),
            content=t("settings.hw_accel_desc", "使用 GPU 加速视频预览渲染，不影响导出"),
            parent=self.videoGroup)

        self.videoGroup.addSettingCards([self.hwAccelCard])

        self.networkGroup = SettingCardGroup(t("settings.network_settings", "网络设置"), self.scrollWidget)

        self.githubAccelCard = SwitchSettingCard(
            FluentIcon.GLOBE, t("settings.github_accel", "GitHub 加速"),
            parent=self.networkGroup)
        self.proxyCard = SwitchSettingCard(
            FluentIcon.WIFI, t("settings.use_proxy", "使用代理"),
            parent=self.networkGroup)

        self.networkGroup.addSettingCards([
            self.githubAccelCard, self.proxyCard])

        self.autoUploadGroup = SettingCardGroup(t("settings.auto_upload", "自动上传"), self.scrollWidget)
        self.sshIpAddressCard = LineEditSettingCard(
            FluentIcon.EDIT,
            t("settings.ssh_ip", "通行证SSH地址"),
            "",
            defaultText="192.168.137.2",
            parent=self.autoUploadGroup
        )
        self.sshPortCard = LineEditSettingCard(
            FluentIcon.EDIT,
            t("settings.ssh_port", "通行证SSH端口"),
            "",
            defaultText="22",
            parent=self.autoUploadGroup
        )
        self.sshUser = LineEditSettingCard(
            FluentIcon.EDIT,
            t("settings.ssh_user", "通行证SSH用户"),
            "",
            defaultText="root",
            parent=self.autoUploadGroup
        )
        self.sshPassword = LineEditSettingCard(
            FluentIcon.EDIT,
            t("settings.ssh_password", "通行证SSH密码"),
            "",
            defaultText="toor",
            parent=self.autoUploadGroup
        )
        self.sshDefaultUploadPath = LineEditSettingCard(
            FluentIcon.FOLDER,
            t("settings.ssh_upload_path", "通行证SSH上传路径"),
            "",
            defaultText="/assets/",
            parent=self.autoUploadGroup
        )
        self.sshAutoRestartProgram = SwitchSettingCard(
            FluentIcon.SYNC,
            t("settings.ssh_auto_restart", "上传完毕后自动重启通行证程序"),
            parent=self.autoUploadGroup)
        self.autoUploadGroup.addSettingCards([self.sshIpAddressCard, self.sshPortCard, self.sshUser,
                                              self.sshPassword, self.sshDefaultUploadPath, self.sshAutoRestartProgram])

        self.aboutGroup = SettingCardGroup(t("settings.about", "关于"), self.scrollWidget)

        self.shortcutsCard = PushSettingCard(
            t("settings.open", "打开"), FluentIcon.HELP, t("settings.shortcuts", "快捷键帮助"),
            content=t("settings.shortcuts_desc", "查看所有键盘快捷键"), parent=self.aboutGroup)
        self.updateCard = PrimaryPushSettingCard(
            t("settings.check_update", "检查更新"), FluentIcon.UPDATE, t("settings.check_update", "检查更新"),
            content=t("settings.check_update_desc", "检查是否有新版本可用"), parent=self.aboutGroup)

        from config.constants import APP_NAME, APP_VERSION
        self.aboutCard = SettingCard(
            FluentIcon.INFO, f"{APP_NAME} v{APP_VERSION}",
            "明日方舟通行证素材制作器\n"
            "作者: Rafael_ban & 初微弦音 & 涙不在为你而流 & 蓝屏的此电脑-PULLUP\n"
            "© 2026 罗德岛工程部",
            parent=self.aboutGroup)

        self.aboutGroup.addSettingCards([
            self.shortcutsCard, self.updateCard, self.aboutCard])

        for group in [self.appGroup, self.uiGroup, self.personalGroup,
                      self.videoGroup, self.networkGroup, self.autoUploadGroup, self.aboutGroup]:
            # 确保每个组能够正确响应宽度变化
            group.setSizePolicy(
                group.sizePolicy().horizontalPolicy(),
                group.sizePolicy().verticalPolicy()
            )
            self.scrollLayout.addWidget(group)

        self.scrollLayout.addStretch(1)
        self.scrollArea.setWidget(self.scrollWidget)
        self.scrollArea.enableTransparentBackground()
        self.mainLayout.addWidget(self.scrollArea)

    # ------------------------------------------------------------------
    # 信号连接
    # ------------------------------------------------------------------
    def _connect_signals(self):
        self.autoUpdateCard.checkedChanged.connect(
            lambda v: self._emit('auto_update', v))
        self.updateFreqCard.currentTextChanged.connect(
            lambda v: self._emit('update_freq', v))

        self.themeCard.currentTextChanged.connect(
            lambda v: self._emit('theme', v))
        self.themeColorCard.colorChanged.connect(
            lambda v: self._emit('theme_color', v))
        self.themeImageCard.imageSelected.connect(
            lambda v: self._emit('theme_image', v))
        self.scaleCard.valueChanged.connect(
            lambda v: self._emit('scale', v))
        self.languageCard.currentTextChanged.connect(
            lambda v: self._emit('language', v))

        self.tempProjectCard.checkedChanged.connect(
            lambda v: self._emit('auto_create_temp_project', v))
        self.welcomeCard.checkedChanged.connect(
            lambda v: self._emit('show_welcome_dialog', v))
        self.statusBarCard.checkedChanged.connect(
            lambda v: self._emit('show_status_bar', v))
        self.autoSaveCard.checkedChanged.connect(
            lambda v: self._emit('auto_save', v))

        self.hwAccelCard.checkedChanged.connect(
            lambda v: self._emit('hardware_acceleration', v))
        self.githubAccelCard.checkedChanged.connect(
            lambda v: self._emit('github_acceleration', v))
        self.proxyCard.checkedChanged.connect(
            lambda v: self._emit('use_proxy', v))

        self.sshIpAddressCard.textChanged.connect(
            lambda v: self._emit('ssh_ip_address', v))
        self.sshPortCard.textChanged.connect(
            lambda v: self._emit('ssh_port', v))
        self.sshUser.textChanged.connect(
            lambda v: self._emit('ssh_user', v))
        self.sshPassword.textChanged.connect(
            lambda v: self._emit('ssh_password', v))
        self.sshDefaultUploadPath.textChanged.connect(
            lambda v: self._emit('ssh_default_upload_path', v))
        self.sshAutoRestartProgram.checkedChanged.connect(
            lambda v: self._emit('ssh_auto_restart_program', v))

        self.shortcutsCard.clicked.connect(self.show_shortcuts_requested)
        self.updateCard.clicked.connect(self.check_update_requested)

    def _emit(self, name: str, value):
        """统一发射信号（加载期间静默）"""
        if not self._loading:
            self.setting_changed.emit(name, value)

    # ------------------------------------------------------------------
    # 数据加载
    # ------------------------------------------------------------------
    def load_settings(self, settings: dict):
        """从 dict 加载设置到所有卡片（不触发 setting_changed 信号）"""
        self._loading = True
        try:
            self.autoUpdateCard.setChecked(
                settings.get('auto_update', True))
            self.updateFreqCard.setCurrentText(
                settings.get('update_freq', '每天'))

            self.themeCard.setCurrentText(
                settings.get('theme', '默认'))
            self.themeColorCard.setColor(
                settings.get('theme_color', '#ff6b8b'))
            self.themeImageCard.setImagePath(
                settings.get('theme_image', ''))
            self.scaleCard.setValue(
                settings.get('scale', 1.0))
            self.languageCard.setCurrentText(
                settings.get('language', '简体中文'))

            self.tempProjectCard.setChecked(
                settings.get('auto_create_temp_project', True))
            self.welcomeCard.setChecked(
                settings.get('show_welcome_dialog', True))
            self.statusBarCard.setChecked(
                settings.get('show_status_bar', True))
            self.autoSaveCard.setChecked(
                settings.get('auto_save', False))

            self.hwAccelCard.setChecked(
                settings.get('hardware_acceleration', True))
            self.githubAccelCard.setChecked(
                settings.get('github_acceleration', True))
            self.proxyCard.setChecked(
                settings.get('use_proxy', False))

            self.sshIpAddressCard.setText(
                settings.get('ssh_ip_address', "192.168.137.2")
            )
            self.sshPortCard.setText(
                settings.get('ssh_port', "22")
            )
            self.sshUser.setText(
                settings.get('ssh_user', "root")
            )
            self.sshPassword.setText(
                settings.get('ssh_password', "toor")
            )
            self.sshDefaultUploadPath.setText(
                settings.get('ssh_default_upload_path', "/assets/")
            )
            self.sshAutoRestartProgram.setChecked(
                settings.get('ssh_auto_restart_program', True)
            )
        finally:
            self._loading = False


class LineEditSettingCard(SettingCard):

    textChanged = pyqtSignal(str)

    def __init__(
        self,
        icon,
        title,
        content=None,
        defaultText="",
        placeholder="",
        parent=None
    ):
        super().__init__(icon, title, content, parent)

        self.lineEdit = LineEdit(self)
        # 移除固定宽度，使用最小宽度保证可用性
        self.lineEdit.setMinimumWidth(150)
        self.lineEdit.setSizePolicy(
            self.lineEdit.sizePolicy().horizontalPolicy(),
            self.lineEdit.sizePolicy().verticalPolicy()
        )
        if defaultText:
            self.lineEdit.setText(defaultText)
        if placeholder:
            self.lineEdit.setPlaceholderText(placeholder)
        self.lineEdit.textChanged.connect(self.textChanged.emit)
        l, t, r, b = self.hBoxLayout.getContentsMargins()
        self.hBoxLayout.setContentsMargins(l, t, 12, b)
        self.hBoxLayout.addWidget(self.lineEdit, 1)  # 添加stretch factor=1，使其可以伸缩

    def text(self):
        return self.lineEdit.text()

    def setText(self, text):
        self.lineEdit.setText(text)
