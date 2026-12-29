#
# ███╗   ███╗██████╗ ██████╗ ██╗  ██╗
# ████╗ ████║╚═══╗██╗██╔══██╗██║ ██╔╝
# ██╔████╔██║███████║██████╔╝█████╔╝
# ██║╚██╔╝██║██╔══██║██╔══██╗██╔═██╗
# ██║ ╚═╝ ██║ █████╔╝██║  ██║██║  ██╗
# ╚═╝     ╚═╝ ╚════╝ ╚═╝  ╚═╝╚═╝  ╚═╝
# Copyright (C) 2026  Daniel Hetrick
# https://github.com/nutjob-laboratories/merk
# https://github.com/nutjob-laboratories
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#

from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *
from PyQt5 import QtCore

import re
import uuid
import fnmatch
import pathlib
import random
from datetime import datetime, timezone
import html
import time

import emoji
from spellchecker import SpellChecker

from ..resources import *
from .. import config
from .. import styles
from .. import render
from .. import logs
from .. import commands
from .. import syntax
from .. import user
from .. import dialog
from .. import plugins

class Window(QMainWindow):

	def reload_config(self):
		config.load_settings(config.CONFIG_FILE)

	def save_config(self):
		config.save_settings(config.CONFIG_FILE)

	def window_interacted_with(self):
		if config.USE_AUTOAWAY:
			if config.WINDOW_INTERACTION_CANCELS_AUTOAWAY:
				if self.client.autoaway:
					self.client.back()

				self.client.last_interaction = 0

	def buildUserColors(self):
		network = self.encodeNetwork()

		if network in config.USER_COLORS:
			self.user_colors = {}
			for hostmask in config.USER_COLORS[network]:
				for nick in self.hostmasks:
					if self.hostmasks[nick]==hostmask:
						color = self.getNicknameColor(nick,hostmask)
						if color!=None:
							self.user_colors[nick] = color

		self.non_colored_nicks = []
		for n in self.nicks:
			if not n in self.user_colors:
				self.non_colored_nicks.append(n)

	def updateNicknameColor(self,nick,hostmask):
		network = self.encodeNetwork()

		if network in config.USER_COLORS:
			if nick in config.USER_COLORS[network]:
				color = config.USER_COLORS[network][nick]
				del config.USER_COLORS[network][nick]
				config.USER_COLORS[network][hostmask] = color
				self.save_config()
				self.buildUserColors()
				self.parent.rerenderUserlistsNetwork(self.client)

	def getNicknameColor(self,nick,hostmask):
		network = self.encodeNetwork()

		if hostmask==None:
			userid = nick
		else:
			userid = hostmask

		if network in config.USER_COLORS:
			if userid in config.USER_COLORS[network]:
				return config.USER_COLORS[network][userid]
		else:
			return None

	def clearNicknameColor(self,nick,hostmask):
		network = self.encodeNetwork()

		if hostmask==None:
			userid = nick
		else:
			userid = hostmask

		if network in config.USER_COLORS:
			if userid in config.USER_COLORS[network]:
				config.USER_COLORS[network].pop(userid,None)
				if len(config.USER_COLORS[network])==0: del config.USER_COLORS[network]

				if nick in self.user_colors:
					self.user_colors.pop(nick,None)
				for u in self.hostmasks:
					if self.hostmasks[u]==hostmask:
						self.user_colors.pop(u,None)

				self.save_config()
				self.buildUserColors()
				self.parent.rerenderUserlistsNetwork(self.client)

	def setNicknameColor(self,nick,hostmask,color=None):
		network = self.encodeNetwork()

		if hostmask==None:
			userid = nick
		else:
			userid = hostmask

		if network in config.USER_COLORS:
			pass
		else:
			config.USER_COLORS[network] = {}

		oldcolor = self.getNicknameColor(nick,hostmask)
		if oldcolor==None:
			background,oldcolor = styles.parseBackgroundAndForegroundColor(self.style["all"])

		if color==None:
			newcolor = QColorDialog.getColor(QColor(oldcolor))
		else:
			newcolor = QColor(color)

		if newcolor.isValid():
			ncolor = newcolor.name()
			config.USER_COLORS[network][userid] = ncolor
			self.save_config()
			self.buildUserColors()
			self.parent.rerenderUserlistsNetwork(self.client)

	def getForegroundColor(self):
		background,foreground = styles.parseBackgroundAndForegroundColor(self.style["all"])
		return foreground

	def encodeNetwork(self):
		if self.client.network:
			network = self.client.network.casefold()
		else:
			network = config.UNKNOWN_NETWORK_NAME.casefold()
		return network

	def encodeChannel(self):
		network = self.encodeNetwork()
		name = self.name.casefold()
		return f"{network}-{name}"

	def encodeScriptFilename(self):
		network = self.encodeNetwork()
		name = self.name.casefold()
		return os.path.join(commands.SCRIPTS_DIRECTORY,f"{network}-{name}.{SCRIPT_FILE_EXTENSION}")

	def showEvent(self, event):
		super().showEvent(event)

		if not self.first_shown:
			self.first_shown = True
			# Window has completed loading for the
			# first time, so let's execute any
			# channel script that exists
			if self.window_type==CHANNEL_WINDOW:
				if config.EXECUTE_CHANNEL_SCRIPTS and config.ENABLE_SCRIPTING_ENGINE:
					cscript = commands.find_script(self.encodeScriptFilename(),None)
					if cscript!=None:
						f = open(cscript,"r")
						script = f.read()
						f.close()
						# Only execute the script if there's something in it
						if len(script.strip())>0:
							args = [f"{self.name}",f"{self.client.server}:{self.client.port}"]
							self.executeScript(script,cscript,args)

	def __init__(self,name,client,window_type,app,parent=None):
		super(Window, self).__init__(parent)

		self.name = name
		self.client = client
		self.window_type = window_type
		self.app = app
		self.parent = parent
		self.first_shown = False
		self.subwindow_id = str(uuid.uuid4())
		self.uptime = 0
		self.channel_topic = ""		# Channel topic
		self.userlist_width = 0		# Userlist width
		self.user_count = 0
		self.language = config.DEFAULT_SPELLCHECK_LANGUAGE
		self.history_buffer = ['']
		self.history_buffer_pointer = 0
		self.log = []
		self.new_log = []
		self.full_nicks = []
		self.users = []
		self.nicks = []
		self.hostmasks = {}
		self.operator = False
		self.voiced = False
		self.owner = False
		self.admin = False
		self.halfop = False
		self.protected = False
		self.users_operator = []
		self.users_voiced = []
		self.users_owner = []
		self.users_admin = []
		self.users_halfop = []
		self.users_protected = []
		self.users_normal = []
		self.user_colors = {}
		self.banlist = []
		self.away = {}
		self.force_close = False
		self.connected = False
		self.part_message = None
		if config.SHOW_TIMESTAMPS_IN_UTC:
			self.current_date = datetime.fromtimestamp(datetime.timestamp(datetime.now()),tz=timezone.utc).strftime('%A %B %d, %Y')
		else:
			self.current_date = datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime('%A %B %d, %Y')
		self.rerendered_chat = False
		self.non_colored_nicks = []
		self.spawned_channel_list = False
		self.initial_userlist_width = 0
		self.highlighted_words = config.HIGHLIGHTED_WORDS
		self.doing_automated_save = False
		self.plugin_loaded_style = None
		self.plugin_title = None
		self.connection_time = datetime.timestamp(datetime.now())

		self.use_markdown = config.ENABLE_MARKDOWN_MARKUP
		self.use_color = config.ENABLE_IRC_COLOR_MARKUP
		self.use_emoji = config.ENABLE_EMOJI_SHORTCODES
		self.use_asciimoji = config.ENABLE_ASCIIMOJI_SHORTCODES

		# The window's opacity starts at 100%
		self.opacity = 100

		if self.window_type==CHANNEL_WINDOW or self.window_type==PRIVATE_WINDOW:
			# Set the rerender timer to a random
			# amount of seconds from 2 minutes to
			# 3 minutes
			self.force_chat_log_rerender = random.randint(MIN_RERENDER_FETCH_HOSTMASK, MAX_RERENDER_FETCH_HOSTMASK)

			# If the server supports hostmasks in NAMES
			# replies, then set the rerender timer for a
			# shorter time
			if self.client.support_hostmasks_in_names:
				self.force_chat_log_rerender = random.randint(MIN_RERENDER_NOFETCH_HOSTMASK	, MAX_RERENDER_NOFETCH_HOSTMASK	)

			# Turn off rerendering if the config file
			# says to
			if not config.AUTOMATICALLY_RERENDER_CHAT:
				self.force_chat_log_rerender = 0
				self.rerendered_chat = True

			# If nick highlighting is turned off,
			# also turn off rerendering
			if not config.HIGHLIGHT_NICKS_IN_CHAT:
				self.force_chat_log_rerender = 0
				self.rerendered_chat = True

			# If we're configured to not get hostmasks on
			# join, the server doesn't support sending
			# hostmasks in NAMES replies, AND nick
			# highlighting is turned on, do NOT rerender
			# the chat display
			if config.AUTOMATICALLY_RERENDER_CHAT and config.HIGHLIGHT_NICKS_IN_CHAT:
				if not config.GET_HOSTMASKS_ON_CHANNEL_JOIN and not self.client.support_hostmasks_in_names:
					self.force_chat_log_rerender = 0
					self.rerendered_chat = True
		else:
			self.force_chat_log_rerender = 0
			self.rerendered_chat = True

		if self.parent.dark_mode:
			self.default_style = styles.loadDarkDefault()
		else:
			self.default_style = styles.loadDefault()

		# Make sure that the client has a network set, even if the server doesn't
		if not hasattr(self.client,"network"): self.client.network = config.UNKNOWN_NETWORK_NAME

		self.dosave = QTimer(self)
		self.dosave.timeout.connect(self.saveLogs)
		self.dosave.start(config.LOG_SAVE_INTERVAL)

		if self.window_type==CHANNEL_WINDOW:
			if not config.SHOW_CHANNEL_NAME_IN_SUBWINDOW_TITLE:
				self.setWindowTitle(' ')
			else:
				self.setWindowTitle(self.name)
		else:
			self.setWindowTitle(self.name)

		f = self.parent.app.font()
		self.setFont(f)

		# For nick autocomplete
		if self.window_type==PRIVATE_WINDOW: self.nicks = [ self.name ]

		if self.window_type==SERVER_WINDOW:

			# The server window toolbar
			serverBar = QHBoxLayout()

			fm = QFontMetrics(self.font())
			TOOLBAR_BUTTON_SIZE = fm.height()
			TOOLBAR_BUTTON_ICON_SIZE = int(fm.height() * 0.95)

			# Server information button
			self.server_info_menu = buildServerSettingsMenu(self,self.client)
			self.info_button = QPushButton("")
			self.info_button.setIcon(QIcon(INFO_MENU_ICON))
			self.info_button.setMenu(self.server_info_menu)
			self.info_button.setToolTip("Server information")
			self.info_button.setFixedSize(QSize(TOOLBAR_BUTTON_SIZE,TOOLBAR_BUTTON_SIZE))
			self.info_button.setIconSize(QSize(TOOLBAR_BUTTON_ICON_SIZE,TOOLBAR_BUTTON_ICON_SIZE))
			self.info_button.setFlat(True)
			self.info_button.setFocusPolicy(Qt.NoFocus)
			self.info_button.setStyleSheet("QPushButton::menu-indicator { image: none; width: 0px; }")
			serverBar.addWidget(self.info_button)

			# Join channel button
			self.join_button = QPushButton("")
			self.join_button.setIcon(QIcon(CHANNEL_MENU_ICON))
			self.join_button.clicked.connect(self.joinChannel)
			self.join_button.setToolTip("Join a channel")
			self.join_button.setFixedSize(QSize(TOOLBAR_BUTTON_SIZE,TOOLBAR_BUTTON_SIZE))
			self.join_button.setIconSize(QSize(TOOLBAR_BUTTON_ICON_SIZE,TOOLBAR_BUTTON_ICON_SIZE))
			self.join_button.setFlat(True)
			serverBar.addWidget(self.join_button)

			# Change nickname button
			self.nick_button = QPushButton("")
			self.nick_button.setIcon(QIcon(USER_MENU_ICON))
			self.nick_button.clicked.connect(self.changeNick)
			self.nick_button.setToolTip("Change your nickname")
			self.nick_button.setFixedSize(QSize(TOOLBAR_BUTTON_SIZE,TOOLBAR_BUTTON_SIZE))
			self.nick_button.setIconSize(QSize(TOOLBAR_BUTTON_ICON_SIZE,TOOLBAR_BUTTON_ICON_SIZE))
			self.nick_button.setFlat(True)
			serverBar.addWidget(self.nick_button)

			# Go away/back button
			self.away_button = QPushButton("")
			self.away_button.setIcon(QIcon(GO_AWAY_ICON))
			self.away_button.clicked.connect(self.changeAway)
			self.away_button.setToolTip("Set status to \"away\"")
			self.away_button.setFixedSize(QSize(TOOLBAR_BUTTON_SIZE,TOOLBAR_BUTTON_SIZE))
			self.away_button.setIconSize(QSize(TOOLBAR_BUTTON_ICON_SIZE,TOOLBAR_BUTTON_ICON_SIZE))
			self.away_button.setFlat(True)
			serverBar.addWidget(self.away_button)

			# Run script button
			self.script_button = QPushButton("")
			self.script_button.setIcon(QIcon(SCRIPT_MENU_ICON))
			self.script_button.clicked.connect(self.scriptDialog)
			self.script_button.setToolTip("Run a script")
			self.script_button.setFixedSize(QSize(TOOLBAR_BUTTON_SIZE,TOOLBAR_BUTTON_SIZE))
			self.script_button.setIconSize(QSize(TOOLBAR_BUTTON_ICON_SIZE,TOOLBAR_BUTTON_ICON_SIZE))
			self.script_button.setFlat(True)
			serverBar.addWidget(self.script_button)

			if not config.ENABLE_SCRIPTING_ENGINE:
				self.script_button.hide()

			# Refresh channel list button
			self.refresh_button = QPushButton("")
			self.refresh_button.setIcon(QIcon(REFRESH_ICON))
			self.refresh_button.clicked.connect(self.refreshChannelList)
			self.refresh_button.setToolTip("Refresh channel list")
			self.refresh_button.setFixedSize(QSize(TOOLBAR_BUTTON_SIZE,TOOLBAR_BUTTON_SIZE))
			self.refresh_button.setIconSize(QSize(TOOLBAR_BUTTON_ICON_SIZE,TOOLBAR_BUTTON_ICON_SIZE))
			self.refresh_button.setFlat(True)
			serverBar.addWidget(self.refresh_button)

			if not config.SHOW_LIST_REFRESH_BUTTON_ON_SERVER_WINDOWS:
				self.refresh_button.hide()

			# Show channel list button
			self.list_button = QPushButton("")
			self.list_button.setIcon(QIcon(SEARCH_ICON))
			self.list_button.clicked.connect(self.showChannelList)
			self.list_button.setToolTip("Search server channel list")
			self.list_button.setFixedSize(QSize(TOOLBAR_BUTTON_SIZE,TOOLBAR_BUTTON_SIZE))
			self.list_button.setIconSize(QSize(TOOLBAR_BUTTON_ICON_SIZE,TOOLBAR_BUTTON_ICON_SIZE))
			self.list_button.setFlat(True)
			serverBar.addWidget(self.list_button)

			if not config.SHOW_CHANNEL_LIST_BUTTON_ON_SERVER_WINDOWS:
				self.list_button.hide()

			serverBar.addStretch()

			self.serverUptime = QLabel("<b>00:00:00</b>")
			serverBar.addWidget(self.serverUptime)

			if not config.SHOW_CONNECTION_UPTIME: self.serverUptime.hide()
			if config.SHOW_STATUS_BAR_ON_SERVER_WINDOWS: self.serverUptime.hide()

			sep1 = QFrame()
			sep1.setFrameShape(QFrame.VLine)
			sep1.setFrameShadow(QFrame.Sunken)
			sep1.setLineWidth(1)

			serverBar.addWidget(sep1)

			entry = QPushButton("")
			entry.setIcon(QIcon(DISCONNECT_WINDOW_ICON))
			entry.clicked.connect(self.disconnect)
			entry.setToolTip("Disconnect from server")
			entry.setFixedSize(QSize(TOOLBAR_BUTTON_SIZE,TOOLBAR_BUTTON_SIZE))
			entry.setIconSize(QSize(TOOLBAR_BUTTON_ICON_SIZE,TOOLBAR_BUTTON_ICON_SIZE))
			entry.setFlat(True)
			serverBar.addWidget(entry)

			serverBar.setContentsMargins(1,1,1,1)
			self.server_window_toolbar = QWidget()
			self.server_window_toolbar.setLayout(serverBar)
			self.server_window_toolbar.setMinimumHeight(TOOLBAR_BUTTON_SIZE+1)
			self.server_window_toolbar.setMaximumHeight(TOOLBAR_BUTTON_SIZE+1)

			if not config.SHOW_SERVER_WINDOW_TOOLBAR: self.server_window_toolbar.hide()

			self.nick_button.setEnabled(False)
			self.join_button.setEnabled(False)
			self.info_button.setEnabled(False)
			self.script_button.setEnabled(False)
			self.list_button.setEnabled(False)
			self.refresh_button.setEnabled(False)
			self.away_button.setEnabled(False)

		if self.window_type==CHANNEL_WINDOW:

			if test_if_window_background_is_light(self):
				border_color = "darkGray"
			else:
				border_color = "lightGray"

			fm = self.fontMetrics()

			# Channel name display
			self.channel_mode_display = QLabel(f"<small><b>{self.name}</b></small>")
			self.channel_mode_display.setStyleSheet(f"border: {MODE_AND_USER_DISPLAY_BORDER} {border_color}; padding: {MODE_AND_USER_DISPLAY_PADDING};")
			self.channel_mode_display.setContextMenuPolicy(Qt.CustomContextMenu)
			self.channel_mode_display.customContextMenuRequested.connect(self.buildChannelModeMenu)
			self.channel_mode_display.setFixedHeight(fm.height()+CHANNEL_ID_ITEM_ADDON_HEIGHT)

			# Channel users display
			self.channel_users_display = QLabel("<b><small>1</small></b>")
			self.channel_users_display.setStyleSheet(f"border: {MODE_AND_USER_DISPLAY_BORDER} {border_color}; padding: {MODE_AND_USER_DISPLAY_PADDING};")
			self.channel_users_display.setSizePolicy(QSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed))
			self.channel_users_display.setFixedHeight(fm.height()+CHANNEL_ID_ITEM_ADDON_HEIGHT)
			
			# Create topic editor
			self.topic = TopicEdit(self)
			self.topic.returnPressed.connect(self.handleTopicInput)
			self.topic.setReadOnly(True)

			# Limit topic length to the maximum
			if hasattr(self,"client"):
				if self.client.topiclen>0: self.topic.setLimit(self.client.topiclen)

			# Set topic editors color to the same as the
			# window background
			col = self.parent.palette().color(QPalette.Background).name()
			self.topic.setFrameStyle(QFrame.NoFrame)
			p = self.topic.palette()
			p.setColor(QPalette.Base, QColor(col))
			self.topic.setPalette(p)

			# Create the spacer for between the topic editor
			# and the user count
			self.topic_spacer = QLabel(' ')

			# Create the userlist
			self.userlist = QListWidget(self)
			self._default_userlist_delegate = self.userlist.itemDelegate()
			self.userlist.setFocusPolicy(Qt.NoFocus)
			self.userlist.itemDoubleClicked.connect(self.handleUserlistDoubleClick)
			self.userlist.installEventFilter(self)
			fm = QFontMetrics(self.app.font())
			self.userlist.setIconSize(QSize((fm.averageCharWidth() + USERLIST_ICON_SIZE_ADDON), (fm.averageCharWidth() + USERLIST_ICON_SIZE_ADDON)))

			if config.HIDE_USERLIST_HORIZONTAL_SCROLLBAR:
				self.userlist.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
			else:
				self.userlist.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)

			f = self.userlist.font()
			f.setBold(True)
			self.userlist.setFont(f)

			self.channelUptime = QLabel("<small>00:00:00</small>")

			if not config.SHOW_CHANNEL_UPTIME: self.channelUptime.hide()

			if not config.SHOW_USERLIST:
				self.userlist.hide()

			if not config.SHOW_USER_COUNT_DISPLAY:
				self.channel_users_display.hide()

		# Create chat display widget
		self.chat = ChatViewer(self)
		self.chat.anchorClicked.connect(self.linkClicked)
		self.chat.setContextMenuPolicy(Qt.CustomContextMenu)
		self.chat.customContextMenuRequested.connect(self.buildChatDisplayContextMenu)

		# Create text input widget
		self.input = TextInputWidget(self)
		self.input.returnPressed.connect(self.handleUserInput)
		self.input.keyUp.connect(self.keyPressUp)
		self.input.keyDown.connect(self.keyPressDown)

		# Set input language for spell checker
		self.input.changeLanguage(self.language)

		if config.ONLY_SET_KERNING_TO_CHAT:
			font = self.chat.font()
			font.setLetterSpacing(QFont.AbsoluteSpacing, convert_percent_to_font_kern_setting(config.FONT_KERNING))
			self.chat.setFont(font)
		else:
			font = self.input.font()
			font.setLetterSpacing(QFont.AbsoluteSpacing, convert_percent_to_font_kern_setting(config.FONT_KERNING))
			self.input.setFont(font)

		# Nickname display
		self.nick_display = QLabel(f"<b>{self.client.nickname}&nbsp;</b>")
		self.mode_display = QLabel("")
		self.nick_display.setFocusPolicy(Qt.NoFocus)
		self.mode_display.setFocusPolicy(Qt.NoFocus)
		self.nick_display.installEventFilter(self)

		if len(self.client.usermodes)>0:
			self.mode_display.setText(f"<small>+{self.client.usermodes}&nbsp;</small>")
		else:
			self.mode_display.hide()

		# Hide the nickname display on server windows
		if self.window_type==SERVER_WINDOW:
			if not config.DISPLAY_NICK_ON_SERVER_WINDOWS:
				self.nick_display.hide()
				self.mode_display.hide()

		if not config.SHOW_USERMODE_DISPLAY: self.mode_display.hide()

		self.settingsMenu = QMenu("")

		self.buildInputOptionsMenu()

		self.settingsButton = QPushButton(QIcon(self.parent.options_icon),"")
		self.settingsButton.setFocusPolicy(Qt.NoFocus)
		self.settingsButton.setIconSize(QSize(self.input.height()-OPTION_BUTTON_DIFFERENCE,self.input.height()))
		self.settingsButton.setFixedSize(int(self.input.height()/2)-OPTION_BUTTON_DIFFERENCE,self.input.height())
		self.settingsButton.setToolTip("Input options")
		self.settingsButton.setMenu(self.settingsMenu)
		self.settingsButton.setFlat(True)
		self.settingsButton.setStyleSheet("""
			QPushButton::menu-indicator { image: none; }
			QPushButton:pressed { border: none;}
		""")

		if not config.SHOW_INPUT_MENU: self.settingsButton.hide()

		if not self.testForInputMenu(): self.settingsButton.hide()

		if self.window_type!=SERVER_WINDOW:

			fm = QFontMetrics(self.app.font())

			icon_dimensions = int(fm.height()*CHANNEL_STATUS_ICON_SIZE_PERCENT)

			self.op_icon = QLabel(self)
			pixmap = colorPixmap(config.ULIST_OP_COLOR)
			pixmap = pixmap.scaled(icon_dimensions, icon_dimensions, Qt.KeepAspectRatio, Qt.SmoothTransformation)
			self.op_icon.setPixmap(pixmap)
			self.op_icon.setToolTip(CHANNEL_OP_TITLE)

			self.voice_icon = QLabel(self)
			pixmap = colorPixmap(config.ULIST_VOICE_COLOR)
			pixmap = pixmap.scaled(icon_dimensions, icon_dimensions, Qt.KeepAspectRatio, Qt.SmoothTransformation)
			self.voice_icon.setPixmap(pixmap)
			self.voice_icon.setToolTip(CHANNEL_VOICE_TITLE)

			self.owner_icon = QLabel(self)
			pixmap = colorPixmap(config.ULIST_OWNER_COLOR)
			pixmap = pixmap.scaled(icon_dimensions, icon_dimensions, Qt.KeepAspectRatio, Qt.SmoothTransformation)
			self.owner_icon.setPixmap(pixmap)
			self.owner_icon.setToolTip(CHANNEL_OWNER_TITLE)

			self.admin_icon = QLabel(self)
			pixmap = colorPixmap(config.ULIST_ADMIN_COLOR)
			pixmap = pixmap.scaled(icon_dimensions, icon_dimensions, Qt.KeepAspectRatio, Qt.SmoothTransformation)
			self.admin_icon.setPixmap(pixmap)
			self.admin_icon.setToolTip(CHANNEL_ADMIN_TITLE)

			self.halfop_icon = QLabel(self)
			pixmap = colorPixmap(config.ULIST_HALFOP_COLOR)
			pixmap = pixmap.scaled(icon_dimensions, icon_dimensions, Qt.KeepAspectRatio, Qt.SmoothTransformation)
			self.halfop_icon.setPixmap(pixmap)
			self.halfop_icon.setToolTip(CHANNEL_HALFOP_TITLE)

			self.key_icon = QLabel(self)
			pixmap = QPixmap(VISITED_SECURE_ICON)
			pixmap = pixmap.scaled(icon_dimensions, icon_dimensions, Qt.KeepAspectRatio, Qt.SmoothTransformation)
			self.key_icon.setPixmap(pixmap)

			self.protected_icon = QLabel(self)
			pixmap = colorPixmap(config.ULIST_PROTECTED_COLOR)
			pixmap = pixmap.scaled(icon_dimensions, icon_dimensions, Qt.KeepAspectRatio, Qt.SmoothTransformation)
			self.protected_icon.setPixmap(pixmap)
			self.protected_icon.setToolTip(CHANNEL_PROTECTED_TITLE)

			self.op_icon.setFocusPolicy(Qt.NoFocus)
			self.voice_icon.setFocusPolicy(Qt.NoFocus)
			self.owner_icon.setFocusPolicy(Qt.NoFocus)
			self.admin_icon.setFocusPolicy(Qt.NoFocus)
			self.halfop_icon.setFocusPolicy(Qt.NoFocus)
			self.key_icon.setFocusPolicy(Qt.NoFocus)
			self.protected_icon.setFocusPolicy(Qt.NoFocus)

			self.op_icon.hide()
			self.voice_icon.hide()
			self.owner_icon.hide()
			self.admin_icon.hide()
			self.halfop_icon.hide()
			self.key_icon.hide()
			self.protected_icon.hide()

			self.name_spacer = QLabel("")
			self.name_spacer.setFocusPolicy(Qt.NoFocus)

		nickLayout = QHBoxLayout()
		nickLayout.setSpacing(0)
		if self.window_type!=SERVER_WINDOW:
			nickLayout.addWidget(self.op_icon)
			nickLayout.addWidget(self.voice_icon)
			nickLayout.addWidget(self.owner_icon)
			nickLayout.addWidget(self.admin_icon)
			nickLayout.addWidget(self.halfop_icon)
			nickLayout.addWidget(self.protected_icon)
			nickLayout.addWidget(self.name_spacer)
		nickLayout.addWidget(self.nick_display)
		nickLayout.addWidget(self.mode_display)
		
		if self.window_type!=SERVER_WINDOW:
			if not config.SHOW_USER_INFO_ON_CHAT_WINDOWS:
				if hasattr(self,"name_spacer"): self.name_spacer.hide()
				self.nick_display.hide()
				self.mode_display.hide()

		if not config.SHOW_USERMODE_DISPLAY: self.mode_display.hide()

		self.too_long_icon = QLabel(self)
		pixmap = QPixmap(LENGTH_ICON)
		fm = self.fontMetrics()
		pixmap = pixmap.scaled(fm.height(), fm.height(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
		self.too_long_icon.setPixmap(pixmap)
		self.too_long_icon.setToolTip(f"Message exceeds {config.IRC_MAX_PAYLOAD_LENGTH} characters")
		self.too_long_icon.hide()
		self.too_long_icon.setFocusPolicy(Qt.NoFocus)

		inputLayout = QHBoxLayout()
		inputLayout.addLayout(nickLayout)
		inputLayout.addWidget(self.input)
		inputLayout.addWidget(self.too_long_icon)
		inputLayout.addWidget(self.settingsButton)

		if self.window_type==CHANNEL_WINDOW:

			# Channel windows will have the chat display split with
			# the user list display
			self.horizontalSplitter = QSplitter(Qt.Horizontal)
			if config.SHOW_USERLIST_ON_LEFT:
				self.horizontalSplitter.addWidget(self.userlist)
				self.horizontalSplitter.addWidget(self.chat)
			else:
				self.horizontalSplitter.addWidget(self.chat)
				self.horizontalSplitter.addWidget(self.userlist)
			self.horizontalSplitter.splitterMoved.connect(self.splitterResize)

			# Set the initial splitter ratio
			ulwidth = (fm.averageCharWidth() + 2) + (fm.averageCharWidth()*config.USERLIST_WIDTH_IN_CHARACTERS)
			mwidth = self.width()-ulwidth

			# Load in the userlist width from the config file, if it exists
			if config.LOAD_AND_SAVE_USERLIST_WIDTH:
				if self.client.network in config.CHANNEL_USERLIST_WIDTHS:
					if self.name in config.CHANNEL_USERLIST_WIDTHS[self.client.network]:
						ulwidth = config.CHANNEL_USERLIST_WIDTHS[self.client.network][self.name]

			self.horizontalSplitter.setSizes([mwidth,ulwidth])

			# Set the starting width of the userlist
			self.userlist.resize(ulwidth,self.height())
			self.userlist_width = ulwidth
			self.initial_userlist_width = ulwidth

			topicLayout = QHBoxLayout()
			topicLayout.addWidget(self.channel_mode_display)
			topicLayout.addWidget(self.topic)
			topicLayout.addWidget(self.topic_spacer)
			topicLayout.addWidget(self.channel_users_display)

			if not config.SHOW_CHANNEL_TOPIC:
				self.hideTopic()

			if not config.SHOW_CHANNEL_NAME:
				self.channel_mode_display.hide()

			finalLayout = QVBoxLayout()
			finalLayout.setSpacing(CHAT_WINDOW_WIDGET_SPACING)
			finalLayout.setContentsMargins(CHAT_WINDOW_WIDGET_SPACING,CHAT_WINDOW_WIDGET_SPACING,CHAT_WINDOW_WIDGET_SPACING,CHAT_WINDOW_WIDGET_SPACING)
			finalLayout.addLayout(topicLayout)
			finalLayout.addWidget(self.horizontalSplitter)
			finalLayout.addLayout(inputLayout)

		else:

			finalLayout = QVBoxLayout()
			finalLayout.setSpacing(CHAT_WINDOW_WIDGET_SPACING)
			finalLayout.setContentsMargins(CHAT_WINDOW_WIDGET_SPACING,CHAT_WINDOW_WIDGET_SPACING,CHAT_WINDOW_WIDGET_SPACING,CHAT_WINDOW_WIDGET_SPACING)
			if self.window_type==SERVER_WINDOW: finalLayout.addWidget(self.server_window_toolbar)
			finalLayout.addWidget(self.chat)
			finalLayout.addLayout(inputLayout)

		# Finalize the layout
		interface = QWidget()
		interface.setLayout(finalLayout)
		self.setCentralWidget(interface)

		self.input.setFocus()

		if self.window_type==SERVER_WINDOW:
			# Create the status bar, and give it a "flat" style
			self.status = self.statusBar()
			self.status.setStyleSheet("QStatusBar::item { border: none; }")

			# Here, we display the server the chat window is associated
			# with, as well as how the client is connected to it (using
			# SSL/TLS or not) and other information
			fm = QFontMetrics(self.app.font())
			if self.client.kwargs["ssl"]:
				self.status_server = QLabel(f"<small><b>{self.client.server}:{self.client.port}</b></small>")
				self.status_server.setOpenExternalLinks(True)
			else:
				self.status_server = QLabel(f"<small><b>{self.client.server}:{self.client.port}</b></small>")
				self.status_server.setOpenExternalLinks(True)
			self.status.addPermanentWidget(self.status_server,0)

			# Spacer
			self.status.addPermanentWidget(QLabel(),1)

			self.statusServerUptime = QLabel("<small>00:00:00</small>")

			self.status.addPermanentWidget(self.statusServerUptime,0)
			self.status.addPermanentWidget(QLabel(' '),0)

			if not config.SHOW_STATUS_BAR_ON_SERVER_WINDOWS: self.status.hide()

		# Channel and private chat windows get a status bar
		if self.window_type==CHANNEL_WINDOW or self.window_type==PRIVATE_WINDOW:

			# Create the status bar, and give it a "flat" style
			self.status = self.statusBar()
			self.status.setStyleSheet("QStatusBar::item { border: none; }")

			if self.window_type==CHANNEL_WINDOW:
				wid = f"{self.name}</b> on <b>"
			else:
				wid = f"</b>Chat with <b>{self.name}</b> on <b>"

			if self.client.kwargs["ssl"]:
				cid = " - <b>SSL/TLS</b>"
			else:
				cid = ''

			if not config.DISPLAY_WINDOW_INFORMATION_IN_STATUSBAR:
				wid = ''
				cid = ''

			# Here, we display the server the chat window is associated
			# with, as well as how the client is connected to it (using
			# SSL/TLS or not) and other information

			if hasattr(self.client,"hostname"):
				server_name = self.client.hostname
			else:
				server_name = f"{self.client.server}:{self.client.port}"

			if self.client.network!=config.UNKNOWN_NETWORK_NAME:
				if config.SHOW_LINKS_TO_NETWORK_WEBPAGES:
					netlink = get_network_link(self.client.network)
					if netlink!=None:
						self.status_server = QLabel(f"<small><b>{wid}{server_name}</b> (<a href=\"{netlink}\">{self.client.network}</a>){cid}</small>")
					else:
						self.status_server = QLabel(f"<small><b>{wid}{server_name}</b> ({self.client.network}){cid}</small>")
				else:
					self.status_server = QLabel(f"<small><b>{wid}{server_name}</b> ({self.client.network}){cid}</small>")
			else:
				self.status_server = QLabel(f"<small><b>{wid}{server_name}</b>{cid}</small>")
			
			self.status_server.setOpenExternalLinks(True)
			self.status.addPermanentWidget(self.status_server,0)

			# Spacer
			self.status.addPermanentWidget(QLabel(),1)

			# Channel windows will display the key for that
			# channel (if set) in the lower right corner
			if self.window_type==CHANNEL_WINDOW:
				self.status.addPermanentWidget(self.key_icon,0)
				self.key_value = QLabel("")
				self.status.addPermanentWidget(self.key_value,0)
				self.key_value.hide()
				self.key_value.installEventFilter(self)
				self.key_spacer = QLabel("")
				self.status.addPermanentWidget(self.key_spacer,0)
				self.key_spacer.hide()
				self.status.addPermanentWidget(self.channelUptime,0)
				self.status.addPermanentWidget(QLabel(' '),0)

			if not config.SHOW_STATUS_BAR_ON_CHAT_WINDOWS: self.status.hide()

		# Load and apply default style
		self.applyStyle(None,True)

		# Decide whether to load logs or not
		load_logs = True

		if self.window_type==CHANNEL_WINDOW:
			if config.LOAD_CHANNEL_LOGS:
				load_logs=True
			else:
				load_logs=False

		if self.window_type==PRIVATE_WINDOW:
			if config.LOAD_PRIVATE_LOGS:
				load_logs=True
			else:
				load_logs=False

		if config.MAXIMUM_LOADED_LOG_SIZE==0: load_logs = False

		# Only channel and private chat windows load logs
		if self.window_type==CHANNEL_WINDOW or self.window_type==PRIVATE_WINDOW:
			if load_logs: self.doLoadLoad()

	def doLoadLoad(self):
		# Load log from disk
		loadLog = logs.readLog(self.client.network,self.name,logs.LOG_DIRECTORY)
		# If the log is too long (which, after a while, it *will* be), we
		# trim it, so that the chat window doesn't take up 50GB of memory
		if len(loadLog)>config.MAXIMUM_LOADED_LOG_SIZE:
			loadLog = logs.trimLog(loadLog,config.MAXIMUM_LOADED_LOG_SIZE)
		# If there's been log data loaded, add it to the internal
		# log of the chat window
		if len(loadLog)>0:
			self.log = loadLog + []
			if config.SHOW_DATES_IN_LOGS:
				# Now, we insert day markers; starting with the first saved
				# log message, we will insert a separator before the first
				# message of a new day containing the date the following
				# messages will have taken place on. This makes reading
				# the loaded log a bit clearer. We step through the loaded
				# log data, checking the date of each message, placing
				# our markers whenever the date changes, the then replace
				# the loaded log data with our "altered" log.
				cdate = None
				marked = []
				for e in self.log:
					if config.SHOW_TIMESTAMPS_IN_UTC:
						ndate = datetime.fromtimestamp(e.timestamp,tz=timezone.utc).strftime('%A %B %d, %Y')
					else:
						ndate = datetime.fromtimestamp(e.timestamp).strftime('%A %B %d, %Y')
					if cdate!=ndate:
						cdate = ndate
						m = Message(DATE_MESSAGE,'',cdate,e.timestamp)
						marked.append(m)
					marked.append(e)
				self.log = marked
			# Mark end of loaded log
			if config.MARK_END_OF_LOADED_LOG:
				t = datetime.timestamp(datetime.now())
				if config.TIMESTAMP_24_HOUR:
					if config.SHOW_TIMESTAMPS_IN_UTC:
						pretty_timestamp = datetime.fromtimestamp(t,tz=timezone.utc).strftime('%A %m/%d/%Y, '+config.TIMESTAMP_FORMAT+' UTC')
					else:
						pretty_timestamp = datetime.fromtimestamp(t).strftime('%A %m/%d/%Y, '+config.TIMESTAMP_FORMAT)
				else:
					if config.SHOW_TIMESTAMPS_IN_UTC:
						pretty_timestamp = datetime.fromtimestamp(t,tz=timezone.utc).strftime('%A %m/%d/%Y, '+config.TIMESTAMP_FORMAT+' %p UTC')
					else:
						pretty_timestamp = datetime.fromtimestamp(t).strftime('%A %m/%d/%Y, '+config.TIMESTAMP_FORMAT+' %p')
				self.log.append(Message(TEXT_HORIZONTAL_MESSAGE,'',f"Resumed on {pretty_timestamp}"))
		# Now, rerender all text in the log, so that
		# the loaded log data is displayed
		self.rerenderChatLog()

	def showChannelList(self,do_fresh=False):
		if len(self.client.server_channel_list)==0:
			self.client.need_to_get_list = True
			self.client.sendLine("LIST")
			return
		if do_fresh:
			self.client.need_to_get_list = True
			self.client.sendLine("LIST")
			return
		if self.client.channel_list_window==None:
			self.parent.newListWindow(self.client,self)
		else:
			self.parent.showSubWindow(self.client.channel_list_window)

	def refreshChannelList(self):
		self.client.sendLine("LIST")

	def showChannelListSearch(self,search_terms,do_fresh_search=False):
		if do_fresh_search==True:
			self.client.need_to_get_list = True
			self.client.sendLine("LIST")
			self.client.list_search_terms = search_terms
			return
		if len(self.client.server_channel_list)==0:
			self.client.need_to_get_list = True
			self.client.sendLine("LIST")
			self.client.list_search_terms = search_terms
			return
		if self.client.channel_list_window==None:
			w = self.parent.newListWindow(self.client,self)
			c = w.widget()
			c.doExternalSearch(search_terms)
		else:
			self.parent.showSubWindow(self.client.channel_list_window)
			c = self.client.channel_list_window.widget()
			c.doExternalSearch(search_terms)

	def toggleRefreshButton(self):
		if self.window_type==SERVER_WINDOW:
			if config.SHOW_LIST_REFRESH_BUTTON_ON_SERVER_WINDOWS:
				self.refresh_button.show()
			else:
				self.refresh_button.hide()
			if config.SHOW_CHANNEL_LIST_BUTTON_ON_SERVER_WINDOWS:
				self.list_button.show()
			else:
				self.list_button.hide()

	def toggleServerToolbar(self):
		if hasattr(self,"server_window_toolbar"):
			if config.SHOW_SERVER_WINDOW_TOOLBAR:
				self.server_window_toolbar.show()
			else:
				self.server_window_toolbar.hide()

	def toggleStatusBar(self):
		if self.window_type==SERVER_WINDOW:
			if not config.SHOW_STATUS_BAR_ON_SERVER_WINDOWS:
				self.status.hide()
			else:
				self.status.show()
			return
		if not config.SHOW_STATUS_BAR_ON_CHAT_WINDOWS:
			self.status.hide()
		else:
			self.status.show()

		# Update the status bar info for channel
		# and private chat windows
		if self.window_type==CHANNEL_WINDOW or self.window_type==PRIVATE_WINDOW:
			if config.SHOW_STATUS_BAR_ON_CHAT_WINDOWS:
				if self.window_type==CHANNEL_WINDOW:
					wid = f"{self.name}</b> on <b>"
				else:
					wid = f"</b>Chat with <b>{self.name}</b> on <b>"

				if self.client.kwargs["ssl"]:
					cid = f" - <b>SSL/TLS</b>"
				else:
					cid = ''

				if not config.DISPLAY_WINDOW_INFORMATION_IN_STATUSBAR:
					wid = ''
					cid = ''

				if hasattr(self.client,"hostname"):
					server_name = self.client.hostname
				else:
					server_name = f"{self.client.server}:{self.client.port}"

				if self.client.network!=config.UNKNOWN_NETWORK_NAME:
					if config.SHOW_LINKS_TO_NETWORK_WEBPAGES:
						netlink = get_network_link(self.client.network)
						if netlink!=None:
							self.status_server.setText(f"<small><b>{wid}{server_name}</b> (<a href=\"{netlink}\">{self.client.network}</a>){cid}</small>")
						else:
							self.status_server.setText(f"<small><b>{wid}{server_name}</b> ({self.client.network}){cid}</small>")
					else:
						self.status_server.setText(f"<small><b>{wid}{server_name}</b> ({self.client.network}){cid}</small>")
				else:
					self.status_server.setText(f"<small><b>{wid}{server_name}</b> {cid}</small>")

	def toggleServNicks(self):
		if self.window_type==SERVER_WINDOW:
			if not config.DISPLAY_NICK_ON_SERVER_WINDOWS:
				self.nick_display.hide()
				self.mode_display.hide()
			else:
				self.nick_display.show()
				if len(self.client.usermodes)>0:
					self.mode_display.show()
				else:
					self.mode_display.hide()

				if not config.SHOW_USERMODE_DISPLAY: self.mode_display.hide()

	def unset_mode(self,mode):
		self.client.mode(self.name,False,mode)

	def set_mode(self,mode):
		self.client.mode(self.name,True,mode)

	def lock_channel(self):
		my_key = dialog.SetKeyDialog(self)
		if my_key:
			self.client.mode(self.name,True,'k '+my_key)

	def is_privileged(self):
		if self.operator: return True
		if self.halfop: return True
		if self.owner: return True
		if self.admin: return True

	def is_operator(self):
		if self.operator: return True
		if self.owner: return True
		if self.admin: return True

	def buildChannelModeMenu(self,position):

		if not config.CHANNEL_MODE_CONTEXT_MENU: return

		opmenu = QMenu()

		try:
			channel_modes = self.client.channelmodes[self.name]
		except:
			channel_modes = ''
			if not self.is_privileged() and not self.is_operator() and len(self.banlist)==0: return

		if (not self.is_privileged() and not self.is_operator()) or config.CHANGE_CHANNEL_MODE_FROM_MODE_MENU==False:

			if self.name in self.client.channelkeys:
				action = PlainIconTextAction(QIcon(VISITED_SECURE_ICON), "Channel is locked", self)
				opmenu.addAction(action)

			if 'm' in channel_modes:
				action = PlainIconTextAction(QIcon(VOICE_USER), "Channel is moderated", self)
				opmenu.addAction(action)

			if 'R' in channel_modes:
				action = PlainIconTextAction(QIcon(USER_MENU_ICON), "Registered users only", self)
				opmenu.addAction(action)

			if 'n' in channel_modes:
				action = PlainIconTextAction(QIcon(HIDE_MENU_ICON), "External messages are forbidden", self)
				opmenu.addAction(action)

			if 't' in channel_modes:
				action = PlainIconTextAction(colorIcon(config.ULIST_OP_COLOR), "Only operators can change topic", self)
				opmenu.addAction(action)

			if 'c' in channel_modes:
				action = PlainIconTextAction(QIcon(HIDE_MENU_ICON), "IRC colors are forbidden", self)
				opmenu.addAction(action)

			if 'S' in channel_modes:
				action = PlainIconTextAction(QIcon(COLOR_ICON), "IRC colors are stripped", self)
				opmenu.addAction(action)

			if 'C' in channel_modes:
				action = PlainIconTextAction(QIcon(HIDE_MENU_ICON), "CTCP is forbidden", self)
				opmenu.addAction(action)

			if 'KNOCK' in self.client.supports:
				if 'K' in channel_modes:
					action = PlainIconTextAction(QIcon(HIDE_MENU_ICON), "KNOCK is forbidden", self)
					opmenu.addAction(action)

			if 'i' in channel_modes:
				action = PlainIconTextAction(QIcon(USER_MENU_ICON), "Only invited users", self)
				opmenu.addAction(action)

			if 'p' in channel_modes:
				action = PlainIconTextAction(QIcon(CHANNEL_MENU_ICON), "Channel is private", self)
				opmenu.addAction(action)

			if 's' in channel_modes:
				action = PlainIconTextAction(QIcon(CHANNEL_MENU_ICON), "Channel is secret", self)
				opmenu.addAction(action)

			if 'T' in channel_modes:
				action = PlainIconTextAction(QIcon(HIDE_MENU_ICON), "Channel notices are forbidden", self)
				opmenu.addAction(action)

			if 'V' in channel_modes:
				action = PlainIconTextAction(QIcon(HIDE_MENU_ICON), "Channel invites are forbidden", self)
				opmenu.addAction(action)

			if 'z' in channel_modes:
				action = PlainIconTextAction(QIcon(VISITED_SECURE_ICON), "SSL/TLS users only", self)
				opmenu.addAction(action)

			if len(self.banlist)>0:
				opmenu.addSeparator()
				banMenu = opmenu.addMenu(QIcon(BAN_ICON),"Channel bans")
				banMenu.setStyle(ScrollableMenuStyle())
				bl = []
				for b in self.banlist:
					bl.append(b[0])
					e = PlainIconTextAction(QIcon(USER_MENU_ICON), f"{b[0]}", self)
					banMenu.addAction(e)

		if (self.is_privileged() or self.is_operator()) and config.CHANGE_CHANNEL_MODE_FROM_MODE_MENU==True:

			if 'm' in channel_modes:
				entry = QAction(QIcon(MINUS_ICON),"Unmoderate channel",self)
				entry.triggered.connect(lambda state,h='m': self.unset_mode(h))
				opmenu.addAction(entry)
			else:
				entry = QAction(QIcon(PLUS_ICON),"Moderate channel",self)
				entry.triggered.connect(lambda state,h='m': self.set_mode(h))
				opmenu.addAction(entry)

			if 'R' in channel_modes:
				entry = QAction(QIcon(MINUS_ICON),"Allow unregistered users",self)
				entry.triggered.connect(lambda state,h='R': self.unset_mode(h))
				opmenu.addAction(entry)
			else:
				entry = QAction(QIcon(PLUS_ICON),"Registered users only",self)
				entry.triggered.connect(lambda state,h='R': self.set_mode(h))
				opmenu.addAction(entry)

			if 'z' in channel_modes:
				entry = QAction(QIcon(MINUS_ICON),"Allow non-SSL/TLS users",self)
				entry.triggered.connect(lambda state,h='z': self.unset_mode(h))
				opmenu.addAction(entry)
			else:
				entry = QAction(QIcon(PLUS_ICON),"SSL/TLS users only",self)
				entry.triggered.connect(lambda state,h='z': self.set_mode(h))
				opmenu.addAction(entry)

			if 'n' in channel_modes:
				entry = QAction(QIcon(MINUS_ICON),"Allow external messages",self)
				entry.triggered.connect(lambda state,h='n': self.unset_mode(h))
				opmenu.addAction(entry)
			else:
				entry = QAction(QIcon(PLUS_ICON),"Forbid external messages",self)
				entry.triggered.connect(lambda state,h='n': self.set_mode(h))
				opmenu.addAction(entry)

			if 't' in channel_modes:
				entry = QAction(QIcon(MINUS_ICON),"Anyone can change topic",self)
				entry.triggered.connect(lambda state,h='t': self.unset_mode(h))
				opmenu.addAction(entry)
			else:
				entry = QAction(QIcon(PLUS_ICON),"Protect channel topic",self)
				entry.triggered.connect(lambda state,h='t': self.set_mode(h))
				opmenu.addAction(entry)

			if self.name in self.client.channelkeys:
				entry = QAction(QIcon(MINUS_ICON),"Unlock channel",self)
				entry.triggered.connect(lambda state,h='k '+self.client.channelkeys[self.name]: self.unset_mode(h))
				opmenu.addAction(entry)
			else:
				entry = QAction(QIcon(PLUS_ICON),"Lock channel",self)
				entry.triggered.connect(self.lock_channel)
				opmenu.addAction(entry)

			if 'c' in channel_modes:
				entry = QAction(QIcon(MINUS_ICON),"Allow IRC color",self)
				entry.triggered.connect(lambda state,h='c': self.unset_mode(h))
				opmenu.addAction(entry)
			else:
				entry = QAction(QIcon(PLUS_ICON),"Forbid IRC color",self)
				entry.triggered.connect(lambda state,h='c': self.set_mode(h))
				opmenu.addAction(entry)

			if 'S' in channel_modes:
				entry = QAction(QIcon(MINUS_ICON),"Do not remove IRC color",self)
				entry.triggered.connect(lambda state,h='S': self.unset_mode(h))
				opmenu.addAction(entry)
			else:
				entry = QAction(QIcon(PLUS_ICON),"Remove IRC color",self)
				entry.triggered.connect(lambda state,h='S': self.set_mode(h))
				opmenu.addAction(entry)

			if 'C' in channel_modes:
				entry = QAction(QIcon(MINUS_ICON),"Allow CTCP",self)
				entry.triggered.connect(lambda state,h='C': self.unset_mode(h))
				opmenu.addAction(entry)
			else:
				entry = QAction(QIcon(PLUS_ICON),"Forbid CTCP",self)
				entry.triggered.connect(lambda state,h='C': self.set_mode(h))
				opmenu.addAction(entry)

			if 'i' in channel_modes:
				entry = QAction(QIcon(MINUS_ICON),"Allow uninvited users",self)
				entry.triggered.connect(lambda state,h='i': self.unset_mode(h))
				opmenu.addAction(entry)
			else:
				entry = QAction(QIcon(PLUS_ICON),"Only invited users",self)
				entry.triggered.connect(lambda state,h='i': self.set_mode(h))
				opmenu.addAction(entry)

			if 'p' in channel_modes:
				entry = QAction(QIcon(MINUS_ICON),"Make channel public",self)
				entry.triggered.connect(lambda state,h='p': self.unset_mode(h))
				opmenu.addAction(entry)
			else:
				entry = QAction(QIcon(PLUS_ICON),"Make channel private",self)
				entry.triggered.connect(lambda state,h='p': self.set_mode(h))
				opmenu.addAction(entry)

			if 's' in channel_modes:
				entry = QAction(QIcon(MINUS_ICON),"Make channel unsecret",self)
				entry.triggered.connect(lambda state,h='s': self.unset_mode(h))
				opmenu.addAction(entry)
			else:
				entry = QAction(QIcon(PLUS_ICON),"Make channel secret",self)
				entry.triggered.connect(lambda state,h='s': self.set_mode(h))
				opmenu.addAction(entry)

			if 'T' in channel_modes:
				entry = QAction(QIcon(MINUS_ICON),"Allow channel notices",self)
				entry.triggered.connect(lambda state,h='T': self.unset_mode(h))
				opmenu.addAction(entry)
			else:
				entry = QAction(QIcon(PLUS_ICON),"Forbid channel notices",self)
				entry.triggered.connect(lambda state,h='T': self.set_mode(h))
				opmenu.addAction(entry)

			if 'V' in channel_modes:
				entry = QAction(QIcon(MINUS_ICON),"Allow invites",self)
				entry.triggered.connect(lambda state,h='V': self.unset_mode(h))
				opmenu.addAction(entry)
			else:
				entry = QAction(QIcon(PLUS_ICON),"Forbid invites",self)
				entry.triggered.connect(lambda state,h='V': self.set_mode(h))
				opmenu.addAction(entry)

			if 'KNOCK' in self.client.supports:
				if 'K' in channel_modes:
					entry = QAction(QIcon(MINUS_ICON),"Allow knocks",self)
					entry.triggered.connect(lambda state,h='K': self.unset_mode(h))
					opmenu.addAction(entry)
				else:
					entry = QAction(QIcon(PLUS_ICON),"Forbid knocks",self)
					entry.triggered.connect(lambda state,h='K': self.set_mode(h))
					opmenu.addAction(entry)

			if len(self.banlist)>0:
				opmenu.addSeparator()
				banMenu = opmenu.addMenu(QIcon(BAN_ICON),"Channel bans")
				banMenu.setStyle(ScrollableMenuStyle())

				bl = []
				for b in self.banlist:
					bl.append(b[0])
					uMenu = banMenu.addMenu(QIcon(USER_MENU_ICON),f"{b[0]}")
					act = QAction(QIcon(CLIPBOARD_ICON),"Copy entry to clipboard", self)
					act.triggered.connect(lambda : self.menuPasteClipboard(b[0]))
					uMenu.addAction(act)

					act = QAction(QIcon(SHOW_ICON),f"Unban {b[0]} from {self.name}", self)
					act.triggered.connect(lambda : self.unbanUser(b[0],opmenu))
					f = act.font()
					f.setBold(True)
					act.setFont(f)
					uMenu.addAction(act)

				banMenu.addSeparator()

				act = QAction(QIcon(CLIPBOARD_ICON),"Copy all entries to clipboard", self)
				act.triggered.connect(lambda : self.menuPasteClipboard("\n".join(bl)))
				banMenu.addAction(act)
				
				act = QAction(QIcon(SHOW_ICON),f"Unban all users from {self.name}", self)
				act.triggered.connect(lambda : self.unbanAll(bl))
				f = act.font()
				f.setBold(True)
				act.setFont(f)
				banMenu.addAction(act)

		action = opmenu.exec_(self.channel_mode_display.mapToGlobal(position))

	def copyBanlistToClipboard(self):
		bl = []
		for b in self.banlist:
			bl.append(b[0])
		self.menuPasteClipboard("\n".join(bl))

	def unbanAll(self,users):
		do_unban = True

		msgBox = QMessageBox()
		msgBox.setIconPixmap(QPixmap(APPLICATION_ICON))
		msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
		msgBox.setText(f"Unban all banned users in <b>{self.name}</b>?")
		msgBox.setWindowTitle("Unban All")
		
		default_button = msgBox.addButton(" Unban all users ", QMessageBox.AcceptRole)
		cancel_button = msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
		msgBox.setDefaultButton(cancel_button)

		f = default_button.font()
		f.setBold(True)
		default_button.setFont(f)

		rval = msgBox.exec()
		if rval == QMessageBox.RejectRole:
			do_unban = False

		if do_unban:
			for u in users:
				self.client.batch.append(f"MODE {self.name} -b {u}")

	def unbanUser(self,user,menu):
		do_unban = True

		msgBox = QMessageBox()
		msgBox.setIconPixmap(QPixmap(APPLICATION_ICON))
		msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
		msgBox.setText(f"Unban <b>{user}</b> from <b>{self.name}</b>?")
		msgBox.setWindowTitle("Unban User")
		
		default_button = msgBox.addButton(" Unban user ", QMessageBox.AcceptRole)
		cancel_button = msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
		msgBox.setDefaultButton(cancel_button)

		f = default_button.font()
		f.setBold(True)
		default_button.setFont(f)

		rval = msgBox.exec()
		if rval == QMessageBox.RejectRole:
			do_unban = False

		if do_unban:
			self.client.sendLine(f"MODE {self.name} -b {user}")
		menu.close()

	def rerenderChatLogMenu(self):
		self.buildUserColors()
		self.rerenderChatLog()
		if self.force_chat_log_rerender>self.uptime:
			self.rerendered_chat = True
			self.force_chat_log_rerender = 0

	def buildChatDisplayContextMenu(self,location):

		viewport_pos = self.chat.viewport().mapFrom(self.chat, location)
		doc_pos = viewport_pos
		doc_pos.setX(viewport_pos.x() + self.chat.horizontalScrollBar().value())
		doc_pos.setY(viewport_pos.y() + self.chat.verticalScrollBar().value())

		menu = self.chat.createStandardContextMenu(doc_pos)

		if config.SHOW_CHAT_CONTEXT_MENUS and self.chat.textCursor().hasSelection()==False:

			if self.window_type==SERVER_WINDOW:

				menu.addSeparator()

				entry = QAction(QIcon(UP_ICON),"Scroll log to top",menu)
				entry.triggered.connect(lambda state: self.moveChatToTop())
				menu.addAction(entry)
				scrollbar = self.chat.verticalScrollBar()
				if scrollbar.value() == scrollbar.minimum(): entry.setEnabled(False)

				entry = QAction(QIcon(DOWN_ICON),"Scroll log to bottom",menu)
				entry.triggered.connect(lambda state,u=True: self.moveChatToBottom(u))
				menu.addAction(entry)
				scrollbar = self.chat.verticalScrollBar()
				if scrollbar.value() == scrollbar.maximum(): entry.setEnabled(False)

				entry = QAction(QIcon(CLEAR_ICON),"Clear log display",menu)
				entry.triggered.connect(self.clearChat)
				menu.addAction(entry)

				if not self.client.registered: entry.setEnabled(False)

				menu.addSeparator()

				self.contextNick = QAction(QIcon(USER_MENU_ICON),"Change nickname",menu)
				self.contextNick.triggered.connect(self.changeNick)
				menu.addAction(self.contextNick)

				if not self.client.registered: self.contextNick.setEnabled(False)

				self.contextJoin = QAction(QIcon(CHANNEL_MENU_ICON),"Join channel",menu)
				self.contextJoin.triggered.connect(self.joinChannel)
				menu.addAction(self.contextJoin)

				if not self.client.registered: self.contextJoin.setEnabled(False)

				if config.SHOW_CHANNEL_LIST_BUTTON_ON_SERVER_WINDOWS:
					self.contextList = QAction(QIcon(SEARCH_ICON),"Search channel list",menu)
					self.contextList.triggered.connect(self.showChannelList)
					menu.addAction(self.contextList)

					if not self.client.registered: self.contextList.setEnabled(False)

				if config.SHOW_LIST_REFRESH_BUTTON_ON_SERVER_WINDOWS:
					self.contextRefresh = QAction(QIcon(REFRESH_ICON),"Refresh channel list",menu)
					self.contextRefresh.triggered.connect(self.refreshChannelList)
					menu.addAction(self.contextRefresh)

					if not self.client.registered: self.contextRefresh.setEnabled(False)

				menu.addSeparator()

				if config.ENABLE_SCRIPTING_ENGINE:
					entry = QAction(QIcon(SCRIPT_MENU_ICON),"Run a script on this window",menu)
					entry.triggered.connect(self.scriptDialog)
					menu.addAction(entry)

					if not self.client.registered: entry.setEnabled(False)

				if config.ENABLE_SCRIPTING_ENGINE:
					hostid = f"{self.client.server}:{self.client.port}"
					if hostid in user.COMMANDS:
						entry = QAction(QIcon(EDIT_ICON),"Edit connection script",menu)
					else:
						entry = QAction(QIcon(EDIT_ICON),"Create connection script",menu)
					entry.triggered.connect(lambda state,h=hostid: self.parent.openEditorConnect(h))
					menu.addAction(entry)

				if config.ENABLE_STYLE_EDITOR:
					if not config.FORCE_DEFAULT_STYLE:
						entry = QAction(QIcon(STYLE_MENU_ICON),"Edit text style",menu)
						entry.triggered.connect(self.pressedStyleButton)
						menu.addAction(entry)

				entry = QAction(QIcon(HIDE_WINDOW_ICON),"Hide server window",menu)
				entry.triggered.connect(lambda state: self.parent.hideSubWindow(self.subwindow_id))
				menu.addAction(entry)

				menu.addSeparator()

				if self.client.hostname:
					mname = f"{self.client.hostname}"
				else:
					mname = f"{self.client.server}:{self.client.port}"

				entry = QAction(QIcon(DISCONNECT_WINDOW_ICON),f"Disconnect from {mname}",menu)
				entry.triggered.connect(self.disconnect)
				f = entry.font()
				f.setBold(True)
				entry.setFont(f)
				menu.addAction(entry)

			if self.window_type!=SERVER_WINDOW:

				menu.addSeparator()

				if self.window_type==CHANNEL_WINDOW:
					cdMenu = menu.addMenu(QIcon(CHANNEL_MENU_ICON),"Chat display")

					entry = QAction(QIcon(UP_ICON),"Scroll chat to top",menu)
					entry.triggered.connect(lambda state: self.moveChatToTop())
					cdMenu.addAction(entry)
					scrollbar = self.chat.verticalScrollBar()
					if scrollbar.value() == scrollbar.minimum(): entry.setEnabled(False)

					entry = QAction(QIcon(DOWN_ICON),"Scroll chat to bottom",menu)
					entry.triggered.connect(lambda state,u=True: self.moveChatToBottom(u))
					cdMenu.addAction(entry)
					scrollbar = self.chat.verticalScrollBar()
					if scrollbar.value() == scrollbar.maximum(): entry.setEnabled(False)

					cdMenu.addSeparator()

					entry = QAction(QIcon(CLEAR_ICON),"Clear chat display",menu)
					entry.triggered.connect(self.clearChat)
					cdMenu.addAction(entry)

					entry = QAction(QIcon(RELOAD_ICON),"Re-render chat display",menu)
					entry.triggered.connect(self.rerenderChatLogMenu)
					cdMenu.addAction(entry)

					entry = QAction(QIcon(LOG_MENU_ICON),"Save to logs",menu)
					entry.triggered.connect(self.menuSaveLogs)
					cdMenu.addAction(entry)

					copyMenu = menu.addMenu(QIcon(CLIPBOARD_ICON),"Copy to clipboard")

					act = QAction(QIcon(CHANNEL_MENU_ICON),"Channel name", self)
					act.triggered.connect(lambda : self.menuPasteClipboard(self.name))
					copyMenu.addAction(act)
					
					if self.client.hostname:
						act = QAction(QIcon(SERVER_ICON),"Server hostname", self)
						act.triggered.connect(lambda : self.menuPasteClipboard(f"{self.client.hostname}"))
						copyMenu.addAction(act)

					if self.client.network:
						if self.client.network.casefold()!=config.UNKNOWN_NETWORK_NAME.casefold():
							act = QAction(QIcon(NETWORK_MENU_ICON),"Server network", self)
							act.triggered.connect(lambda : self.menuPasteClipboard(f"{self.client.network}"))
							copyMenu.addAction(act)

					act = QAction(QIcon(SERVER_ICON),"Server information", self)
					act.triggered.connect(lambda : self.menuPasteClipboard(f"{self.client.server}:{self.client.port}"))
					copyMenu.addAction(act)

					if self.is_privileged() or self.is_operator():
						if len(self.banlist)>0:
							act = QAction(QIcon(BAN_ICON),f"Channel banlist", self)
							act.triggered.connect(self.copyBanlistToClipboard)
							copyMenu.addAction(act)

				if self.window_type==PRIVATE_WINDOW:

					act = QAction(QIcon(USER_MENU_ICON),f"Request WHOIS", self)
					act.triggered.connect(lambda : self.client.sendLine(f"WHOIS {self.name}"))
					menu.addAction(act)

					ctcpMenu = menu.addMenu(QIcon(SERVER_ICON),f"Send CTCP request")

					act = QAction(QIcon(USER_MENU_ICON),"FINGER", self)
					act.triggered.connect(lambda : self.client.ctcpMakeQuery(self.name, [('FINGER', '')]))
					ctcpMenu.addAction(act)

					act = QAction(QIcon(SERVER_ICON),"PING", self)
					act.triggered.connect(lambda : self.sendCTCPPing(self.name))
					ctcpMenu.addAction(act)

					act = QAction(QIcon(SERVER_ICON),"SOURCE", self)
					act.triggered.connect(lambda : self.client.ctcpMakeQuery(self.name, [('SOURCE', '')]))
					ctcpMenu.addAction(act)

					act = QAction(QIcon(TIMESTAMP_ICON),"TIME", self)
					act.triggered.connect(lambda : self.client.ctcpMakeQuery(self.name, [('TIME', '')]))
					ctcpMenu.addAction(act)

					act = QAction(QIcon(USER_MENU_ICON),"USERINFO", self)
					act.triggered.connect(lambda : self.client.ctcpMakeQuery(self.name, [('USERINFO', '')]))
					ctcpMenu.addAction(act)

					act = QAction(QIcon(SERVER_ICON),"VERSION", self)
					act.triggered.connect(lambda : self.client.ctcpMakeQuery(self.name, [('VERSION', '')]))
					ctcpMenu.addAction(act)

					cdMenu = menu.addMenu(QIcon(PRIVATE_WINDOW_ICON),"Chat display")

					entry = QAction(QIcon(UP_ICON),"Scroll chat to top",menu)
					entry.triggered.connect(lambda state: self.moveChatToTop())
					cdMenu.addAction(entry)
					scrollbar = self.chat.verticalScrollBar()
					if scrollbar.value() == scrollbar.minimum(): entry.setEnabled(False)

					entry = QAction(QIcon(DOWN_ICON),"Scroll chat to bottom",menu)
					entry.triggered.connect(lambda state,u=True: self.moveChatToBottom(u))
					cdMenu.addAction(entry)
					scrollbar = self.chat.verticalScrollBar()
					if scrollbar.value() == scrollbar.maximum(): entry.setEnabled(False)

					cdMenu.addSeparator()

					entry = QAction(QIcon(CLEAR_ICON),"Clear chat display",menu)
					entry.triggered.connect(self.clearChat)
					cdMenu.addAction(entry)

					entry = QAction(QIcon(RELOAD_ICON),"Re-render chat display",menu)
					entry.triggered.connect(self.rerenderChatLogMenu)
					cdMenu.addAction(entry)

					entry = QAction(QIcon(LOG_MENU_ICON),"Save to logs",menu)
					entry.triggered.connect(self.menuSaveLogs)
					cdMenu.addAction(entry)

					copyMenu = menu.addMenu(QIcon(CLIPBOARD_ICON),"Copy to clipboard")

					act = QAction(QIcon(USER_MENU_ICON),f"{self.name}'s nickname", self)
					act.triggered.connect(lambda : self.menuPasteClipboard(self.name))
					copyMenu.addAction(act)

					user_hostmask = self.parent.getHostmask(self.client,self.name)
					if user_hostmask!=None:
						act = QAction(QIcon(USER_MENU_ICON),f"{self.name}'s hostmask", self)
						act.triggered.connect(lambda : self.menuPasteClipboard(f"{user_hostmask}"))
						copyMenu.addAction(act)

					if self.client.hostname:
						act = QAction(QIcon(SERVER_ICON),"Server hostname", self)
						act.triggered.connect(lambda : self.menuPasteClipboard(f"{self.client.hostname}"))
						copyMenu.addAction(act)

					if self.client.network:
						if self.client.network.casefold()!=config.UNKNOWN_NETWORK_NAME.casefold():
							act = QAction(QIcon(NETWORK_MENU_ICON),"Server network", self)
							act.triggered.connect(lambda : self.menuPasteClipboard(f"{self.client.network}"))
							copyMenu.addAction(act)

					act = QAction(QIcon(SERVER_ICON),"Server information", self)
					act.triggered.connect(lambda : self.menuPasteClipboard(f"{self.client.server}:{self.client.port}"))
					copyMenu.addAction(act)

			if self.window_type==CHANNEL_WINDOW:

				if not self.areAllTypesFiltered():

					if self.window_type==CHANNEL_WINDOW:
						fMenu = menu.addMenu(QIcon(HIDE_MENU_ICON),"Hide message types")
						channel_name = self.encodeChannel()
						if channel_name in config.CHANNEL_FILTERS:

							if 'j' in config.CHANNEL_FILTERS[channel_name]:
								entry = QAction(QIcon(self.parent.checked_icon),"JOIN",menu)
							else:
								entry = QAction(QIcon(self.parent.unchecked_icon),"JOIN",menu)
							entry.triggered.connect(lambda state,h='j': self.toggleFilter(h))
							fMenu.addAction(entry)

							if not config.SHOW_CHANNEL_JOIN_MESSAGES or self.isAllFiltersSet():
								entry.setIcon(QIcon(self.parent.checked_icon))
								entry.setEnabled(False)

							if 'p' in config.CHANNEL_FILTERS[channel_name]:
								entry = QAction(QIcon(self.parent.checked_icon),"PART",menu)
							else:
								entry = QAction(QIcon(self.parent.unchecked_icon),"PART",menu)
							entry.triggered.connect(lambda state,h='p': self.toggleFilter(h))
							fMenu.addAction(entry)

							if not config.SHOW_CHANNEL_PART_MESSAGES or self.isAllFiltersSet():
								entry.setIcon(QIcon(self.parent.checked_icon))
								entry.setEnabled(False)

							if 'q' in config.CHANNEL_FILTERS[channel_name]:
								entry = QAction(QIcon(self.parent.checked_icon),"QUIT",menu)
							else:
								entry = QAction(QIcon(self.parent.unchecked_icon),"QUIT",menu)
							entry.triggered.connect(lambda state,h='q': self.toggleFilter(h))
							fMenu.addAction(entry)

							if not config.SHOW_CHANNEL_QUIT_MESSAGES or self.isAllFiltersSet():
								entry.setIcon(QIcon(self.parent.checked_icon))
								entry.setEnabled(False)

							if 'm' in config.CHANNEL_FILTERS[channel_name]:
								entry = QAction(QIcon(self.parent.checked_icon),"MODE",menu)
							else:
								entry = QAction(QIcon(self.parent.unchecked_icon),"MODE",menu)
							entry.triggered.connect(lambda state,h='m': self.toggleFilter(h))
							fMenu.addAction(entry)

							if not config.SHOW_CHANNEL_MODE_CHANGE_MESSAGES or self.isAllFiltersSet():
								entry.setIcon(QIcon(self.parent.checked_icon))
								entry.setEnabled(False)

							if 'n' in config.CHANNEL_FILTERS[channel_name]:
								entry = QAction(QIcon(self.parent.checked_icon),"NICK",menu)
							else:
								entry = QAction(QIcon(self.parent.unchecked_icon),"NICK",menu)
							entry.triggered.connect(lambda state,h='n': self.toggleFilter(h))
							fMenu.addAction(entry)

							if not config.SHOW_CHANNEL_NICK_MESSAGES or self.isAllFiltersSet():
								entry.setIcon(QIcon(self.parent.checked_icon))
								entry.setEnabled(False)

							if 't' in config.CHANNEL_FILTERS[channel_name]:
								entry = QAction(QIcon(self.parent.checked_icon),"TOPIC",menu)
							else:
								entry = QAction(QIcon(self.parent.unchecked_icon),"TOPIC",menu)
							entry.triggered.connect(lambda state,h='t': self.toggleFilter(h))
							fMenu.addAction(entry)

							if not config.SHOW_CHANNEL_TOPIC_MESSAGES or self.isAllFiltersSet():
								entry.setIcon(QIcon(self.parent.checked_icon))
								entry.setEnabled(False)
						else:
							entry = QAction(QIcon(self.parent.unchecked_icon),"JOIN",menu)
							entry.triggered.connect(lambda state,h='j': self.toggleFilter(h))
							fMenu.addAction(entry)

							if not config.SHOW_CHANNEL_JOIN_MESSAGES or self.isAllFiltersSet():
								entry.setIcon(QIcon(self.parent.checked_icon))
								entry.setEnabled(False)

							entry = QAction(QIcon(self.parent.unchecked_icon),"PART",menu)
							entry.triggered.connect(lambda state,h='p': self.toggleFilter(h))
							fMenu.addAction(entry)

							if not config.SHOW_CHANNEL_PART_MESSAGES or self.isAllFiltersSet():
								entry.setIcon(QIcon(self.parent.checked_icon))
								entry.setEnabled(False)

							entry = QAction(QIcon(self.parent.unchecked_icon),"QUIT",menu)
							entry.triggered.connect(lambda state,h='q': self.toggleFilter(h))
							fMenu.addAction(entry)

							if not config.SHOW_CHANNEL_QUIT_MESSAGES or self.isAllFiltersSet():
								entry.setIcon(QIcon(self.parent.checked_icon))
								entry.setEnabled(False)

							entry = QAction(QIcon(self.parent.unchecked_icon),"MODE",menu)
							entry.triggered.connect(lambda state,h='m': self.toggleFilter(h))
							fMenu.addAction(entry)

							if not config.SHOW_CHANNEL_MODE_CHANGE_MESSAGES or self.isAllFiltersSet():
								entry.setIcon(QIcon(self.parent.checked_icon))
								entry.setEnabled(False)

							entry = QAction(QIcon(self.parent.unchecked_icon),"NICK",menu)
							entry.triggered.connect(lambda state,h='n': self.toggleFilter(h))
							fMenu.addAction(entry)

							if not config.SHOW_CHANNEL_NICK_MESSAGES or self.isAllFiltersSet():
								entry.setIcon(QIcon(self.parent.checked_icon))
								entry.setEnabled(False)

							entry = QAction(QIcon(self.parent.unchecked_icon),"TOPIC",menu)
							entry.triggered.connect(lambda state,h='t': self.toggleFilter(h))
							fMenu.addAction(entry)

							if not config.SHOW_CHANNEL_TOPIC_MESSAGES or self.isAllFiltersSet():
								entry.setIcon(QIcon(self.parent.checked_icon))
								entry.setEnabled(False)

						fMenu.addSeparator()

						if self.isAllFiltersSet():
							entry = QAction(QIcon(self.parent.checked_icon),"Hide all",menu)
							entry.triggered.connect(self.unsetAllFilters)
							fMenu.addAction(entry)
						else:
							entry = QAction(QIcon(self.parent.unchecked_icon),"Hide all",menu)
							entry.triggered.connect(self.setAllFilters)
							fMenu.addAction(entry)

						if not config.SHOW_CHANNEL_JOIN_MESSAGES and not config.SHOW_CHANNEL_PART_MESSAGES and not config.SHOW_CHANNEL_QUIT_MESSAGES and not config.SHOW_CHANNEL_MODE_CHANGE_MESSAGES and not config.SHOW_CHANNEL_NICK_MESSAGES and not config.SHOW_CHANNEL_TOPIC_MESSAGES:
							entry.setIcon(QIcon(self.parent.checked_icon))
							entry.setEnabled(False)

						menu.addMenu(fMenu)

				menu.addSeparator()

				if config.ENABLE_SCRIPTING_ENGINE:
					entry = QAction(QIcon(SCRIPT_MENU_ICON),"Run a script on this window",menu)
					entry.triggered.connect(self.scriptDialog)
					menu.addAction(entry)

				if config.EXECUTE_CHANNEL_SCRIPTS and config.ENABLE_SCRIPTING_ENGINE:
					cscript = commands.find_script(self.encodeScriptFilename(),None)
					if cscript!=None:
						entry = QAction(QIcon(EDIT_ICON),"Edit channel script",menu)
					else:
						entry = QAction(QIcon(EDIT_ICON),"Create channel script",menu)
					entry.triggered.connect(lambda state,h=self.encodeScriptFilename(): self.parent.newEditorWindowSave(h))
					menu.addAction(entry)

				if config.ENABLE_STYLE_EDITOR:
					if not config.FORCE_DEFAULT_STYLE:
						entry = QAction(QIcon(STYLE_MENU_ICON),f"Edit {self.name}'s text style",menu)
						entry.triggered.connect(self.pressedStyleButton)
						menu.addAction(entry)

				entry = QAction(QIcon(HIDE_WINDOW_ICON),f"Hide this window",menu)
				entry.triggered.connect(lambda state: self.parent.hideSubWindow(self.subwindow_id))
				menu.addAction(entry)

				menu.addSeparator()

				entry = QAction(QIcon(CHANNEL_MENU_ICON),f"Leave {self.name}",menu)
				entry.triggered.connect(self.close)
				f = entry.font()
				f.setBold(True)
				entry.setFont(f)
				menu.addAction(entry)

			if self.window_type==PRIVATE_WINDOW:

				menu.addSeparator()

				if config.ENABLE_SCRIPTING_ENGINE:
					entry = QAction(QIcon(SCRIPT_MENU_ICON),f"Run a script on this window",menu)
					entry.triggered.connect(self.scriptDialog)
					menu.addAction(entry)

				if config.ENABLE_STYLE_EDITOR:
					if not config.FORCE_DEFAULT_STYLE:
						entry = QAction(QIcon(STYLE_MENU_ICON),f"Edit {self.name}'s text style",menu)
						entry.triggered.connect(self.pressedStyleButton)
						menu.addAction(entry)

				entry = QAction(QIcon(HIDE_WINDOW_ICON),f"Hide this window",menu)
				entry.triggered.connect(lambda state: self.parent.hideSubWindow(self.subwindow_id))
				menu.addAction(entry)

				menu.addSeparator()

				entry = QAction(QIcon(CLOSE_ICON),"Close private chat window",menu)
				entry.triggered.connect(self.close)
				f = entry.font()
				f.setBold(True)
				entry.setFont(f)
				menu.addAction(entry)

		action = menu.exec_(self.chat.mapToGlobal(location))

	def scriptDialog(self):
		x = dialog.GetScript(self)
		e = x.get_script_information(self)
		if e:
			script = e[0]
			pretoken = e[1]
			args = tokenize_arguments(pretoken)

			# Check to see if the filename is a filename
			# in the application's "path"
			ffile = commands.find_script(script,SCRIPT_FILE_EXTENSION)
			if ffile:
				f=open(ffile, "r",encoding="utf-8",errors="ignore")
				text = f.read()
				f.close()

				commands.executeScript(self.parent,self,text,ffile,args)
			else:
				# If the filename isn't on the "path", we check
				# to see if the filename actually exists
				if Path(script).exists():
					f=open(script, "r",encoding="utf-8",errors="ignore")
					text = f.read()
					f.close()

					commands.executeScript(self.parent,self,text,script,args)

	def toggleFilter(self,cfilters):
		channel_name = self.encodeChannel()

		if channel_name in config.CHANNEL_FILTERS:
			for f in cfilters:
				if f in config.CHANNEL_FILTERS[channel_name]:
					config.CHANNEL_FILTERS[channel_name] = config.CHANNEL_FILTERS[channel_name].replace(f,'')
				else:
					config.CHANNEL_FILTERS[channel_name] = config.CHANNEL_FILTERS[channel_name] + f
		else:
			config.CHANNEL_FILTERS[channel_name] = ''
			for f in cfilters:
				config.CHANNEL_FILTERS[channel_name] = config.CHANNEL_FILTERS[channel_name] + f

		config.CHANNEL_FILTERS = {k: v for k, v in config.CHANNEL_FILTERS.items() if v}
		self.save_config()
		self.rerenderChatLog()

	def areAllTypesFiltered(self):
		if config.SHOW_CHANNEL_JOIN_MESSAGES: return False
		if config.SHOW_CHANNEL_PART_MESSAGES: return False
		if config.SHOW_CHANNEL_QUIT_MESSAGES: return False
		if config.SHOW_CHANNEL_MODE_CHANGE_MESSAGES: return False
		if config.SHOW_CHANNEL_NICK_MESSAGES: return False
		if config.SHOW_CHANNEL_TOPIC_MESSAGES: return False
		return True

	def setAllFilters(self):
		channel_name = self.encodeChannel()
		config.CHANNEL_FILTERS[channel_name] = "jpqmnt"

		config.CHANNEL_FILTERS = {k: v for k, v in config.CHANNEL_FILTERS.items() if v}
		self.save_config()
		self.rerenderChatLog()

	def unsetAllFilters(self):
		channel_name = self.encodeChannel()
		config.CHANNEL_FILTERS.pop(channel_name,None)

		config.CHANNEL_FILTERS = {k: v for k, v in config.CHANNEL_FILTERS.items() if v}
		self.save_config()
		self.rerenderChatLog()

	def isAllFiltersSet(self):
		channel_name = self.encodeChannel()
		if channel_name in config.CHANNEL_FILTERS:
			for f in ["j","p","q","m","n","t"]:
				if not f in config.CHANNEL_FILTERS[channel_name]: return False
				return True
		else:
			return False

	def settingsMarkdown(self):
		if self.use_markdown:
			self.use_markdown = False
		else:
			self.use_markdown = True
		self.buildInputOptionsMenu()

	def settingsInputColor(self):
		if self.use_color:
			self.use_color = False
		else:
			self.use_color = True
		self.buildInputOptionsMenu()

	def settingsEmoji(self):
		if self.use_emoji:
			self.use_emoji = False
		else:
			self.use_emoji = True
		self.buildInputOptionsMenu()

	def settingsAsciimoji(self):
		if self.use_asciimoji:
			self.use_asciimoji = False
		else:
			self.use_asciimoji = True
		self.buildInputOptionsMenu()

	def testForInputMenu(self):
		if not config.ENABLE_MARKDOWN_MARKUP and not config.ENABLE_IRC_COLOR_MARKUP and not config.ENABLE_EMOJI_SHORTCODES and not config.ENABLE_ASCIIMOJI_SHORTCODES and not config.ENABLE_SPELLCHECK and not config.ENABLE_SCRIPTING_ENGINE:
			return False
		else:
			return True

	def buildInputOptionsMenu(self):

		if hasattr(self,"settingsButton"):
			if self.testForInputMenu():
				self.settingsButton.show()
			else:
				self.settingsButton.hide()

			if not config.SHOW_INPUT_MENU: self.settingsButton.hide()

		self.settingsMenu.clear()

		if config.ENABLE_MARKDOWN_MARKUP:
			if self.use_markdown:
				self.mdInput = QAction(QIcon(self.parent.checked_icon),"Use markdown input", self)
			else:
				self.mdInput = QAction(QIcon(self.parent.unchecked_icon),"Use markdown input", self)
			self.mdInput.triggered.connect(self.settingsMarkdown)
			self.settingsMenu.addAction(self.mdInput)

		if config.ENABLE_IRC_COLOR_MARKUP:
			if self.use_color:
				self.colorInput = QAction(QIcon(self.parent.checked_icon),"Use IRC color input", self)
			else:
				self.colorInput = QAction(QIcon(self.parent.unchecked_icon),"Use IRC color input", self)
			self.colorInput.triggered.connect(self.settingsInputColor)
			self.settingsMenu.addAction(self.colorInput)

		if config.ENABLE_EMOJI_SHORTCODES:
			if self.use_emoji:
				self.emojiInput = QAction(QIcon(self.parent.checked_icon),"Use emoji shortcodes", self)
			else:
				self.emojiInput = QAction(QIcon(self.parent.unchecked_icon),"Use emoji shortcodes", self)
			self.emojiInput.triggered.connect(self.settingsEmoji)
			self.settingsMenu.addAction(self.emojiInput)

		if config.ENABLE_ASCIIMOJI_SHORTCODES:
			if self.use_asciimoji:
				self.asciimojiInput = QAction(QIcon(self.parent.checked_icon),"Use ASCIImoji shortcodes", self)
			else:
				self.asciimojiInput = QAction(QIcon(self.parent.unchecked_icon),"Use ASCIImoji shortcodes", self)
			self.asciimojiInput.triggered.connect(self.settingsAsciimoji)
			self.settingsMenu.addAction(self.asciimojiInput)

		# Spellcheck Button
		if config.ENABLE_SPELLCHECK:
			self.spellcheckMenu = QMenu("Spellcheck language")
			self.spellcheckMenu.setIcon(QIcon(SPELLCHECK_ICON))

			self.languageEnglish = QAction(QIcon(self.parent.round_unchecked_icon),"English",self)
			self.languageEnglish.triggered.connect(lambda state,u="en": self.menuSetLanguage(u))
			self.spellcheckMenu.addAction(self.languageEnglish)
			if not config.ENABLE_SPELLCHECK: self.languageEnglish.setEnabled(False)

			self.languageFrench = QAction(QIcon(self.parent.round_unchecked_icon),"Française",self)
			self.languageFrench.triggered.connect(lambda state,u="fr": self.menuSetLanguage(u))
			self.spellcheckMenu.addAction(self.languageFrench)
			if not config.ENABLE_SPELLCHECK: self.languageFrench.setEnabled(False)

			self.languageSpanish = QAction(QIcon(self.parent.round_unchecked_icon),"Español",self)
			self.languageSpanish.triggered.connect(lambda state,u="es": self.menuSetLanguage(u))
			self.spellcheckMenu.addAction(self.languageSpanish)
			if not config.ENABLE_SPELLCHECK: self.languageSpanish.setEnabled(False)

			self.languageGerman = QAction(QIcon(self.parent.round_unchecked_icon),"Deutsche",self)
			self.languageGerman.triggered.connect(lambda state,u="de": self.menuSetLanguage(u))
			self.spellcheckMenu.addAction(self.languageGerman)
			if not config.ENABLE_SPELLCHECK: self.languageGerman.setEnabled(False)

			self.languagePortuguese = QAction(QIcon(self.parent.round_unchecked_icon),"Português",self)
			self.languagePortuguese.triggered.connect(lambda state,u="pt": self.menuSetLanguage(u))
			self.spellcheckMenu.addAction(self.languagePortuguese)
			if not config.ENABLE_SPELLCHECK: self.languagePortuguese.setEnabled(False)

			self.languageItalian = QAction(QIcon(self.parent.round_unchecked_icon),"Italiano",self)
			self.languageItalian.triggered.connect(lambda state,u="it": self.menuSetLanguage(u))
			self.spellcheckMenu.addAction(self.languageItalian)
			if not config.ENABLE_SPELLCHECK: self.languageItalian.setEnabled(False)

			self.languageDutch = QAction(QIcon(self.parent.round_unchecked_icon),"Nederlands",self)
			self.languageDutch.triggered.connect(lambda state,u="nl": self.menuSetLanguage(u))
			self.spellcheckMenu.addAction(self.languageDutch)
			if not config.ENABLE_SPELLCHECK: self.languageDutch.setEnabled(False)

			self.languageRussian = QAction(QIcon(self.parent.round_unchecked_icon),"Русский",self)
			self.languageRussian.triggered.connect(lambda state,u="ru": self.menuSetLanguage(u))
			self.spellcheckMenu.addAction(self.languageRussian)
			if not config.ENABLE_SPELLCHECK: self.languageRussian.setEnabled(False)

			if self.language=="en": self.languageEnglish.setIcon(QIcon(self.parent.round_checked_icon))
			if self.language=="fr": self.languageFrench.setIcon(QIcon(self.parent.round_checked_icon))
			if self.language=="es": self.languageSpanish.setIcon(QIcon(self.parent.round_checked_icon))
			if self.language=="de": self.languageGerman.setIcon(QIcon(self.parent.round_checked_icon))
			if self.language=="pt": self.languagePortuguese.setIcon(QIcon(self.parent.round_checked_icon))
			if self.language=="it": self.languageItalian.setIcon(QIcon(self.parent.round_checked_icon))
			if self.language=="nl": self.languageDutch.setIcon(QIcon(self.parent.round_checked_icon))
			if self.language=="ru": self.languageRussian.setIcon(QIcon(self.parent.round_checked_icon))

			if config.ALLOW_MENUS_TO_CHANGE_SPELLCHECK_SETTINGS: self.settingsMenu.addMenu(self.spellcheckMenu)

		if config.ENABLE_SCRIPTING_ENGINE:

			self.settingsMenu.addSeparator()

			entry = QAction(QIcon(SCRIPT_MENU_ICON),"Run a script on this window",self)
			entry.triggered.connect(self.loadScript)
			self.settingsMenu.addAction(entry)

	def updateHostmask(self,nick,hostmask):
		if hostmask!=None:
			if nick in self.nicks:
				self.hostmasks[nick] = hostmask
				self.updateNicknameColor(nick,hostmask)
				self.rerenderUserlist()
		else:
			if nick in self.hostmasks:
				self.hostmasks.pop(nick)
				self.rerenderUserlist()
		
	def swapHostmask(self,oldnick,newnick):
		if oldnick in self.hostmasks:
			hm =  self.hostmasks[oldnick]
			self.hostmasks.pop(oldnick)
			self.hostmasks[newnick] = hm

	def hasNickHostmask(self,nick):
		if nick in self.hostmasks: return True
		return False

	def hideTopic(self):
		self.channel_mode_display.hide()
		self.topic.hide()
		self.channel_users_display.hide()
		self.topic_spacer.hide()

	def doFontUpdate(self):

		fm = self.fontMetrics()

		if hasattr(self,"channel_mode_display"):
			self.channel_mode_display.setMinimumHeight(fm.height()+CHANNEL_ID_ITEM_ADDON_HEIGHT)
			self.channel_mode_display.setMaximumHeight(fm.height()+CHANNEL_ID_ITEM_ADDON_HEIGHT)
			self.channel_mode_display.updateGeometry()

		if hasattr(self,"channel_users_display"):
			self.channel_users_display.setMinimumHeight(fm.height()+CHANNEL_ID_ITEM_ADDON_HEIGHT)
			self.channel_users_display.setMaximumHeight(fm.height()+CHANNEL_ID_ITEM_ADDON_HEIGHT)
			self.channel_users_display.updateGeometry()

		if hasattr(self,"topic"):
			self.topic.setMinimumHeight(fm.height()+CHANNEL_ID_ITEM_ADDON_HEIGHT)
			self.topic.setMaximumHeight(fm.height()+CHANNEL_ID_ITEM_ADDON_HEIGHT)
			self.topic.updateGeometry()

		if hasattr(self,"input"):
			self.input.setMinimumHeight(fm.height()+10)
			self.input.setMaximumHeight(fm.height()+10)
			self.input.updateGeometry()

		if hasattr(self,"input"):
			self.settingsButton.setMinimumHeight(self.input.height())
			self.settingsButton.setMaximumHeight(self.input.height())
			self.settingsButton.updateGeometry()

		icon_dimensions = int(fm.height()*CHANNEL_STATUS_ICON_SIZE_PERCENT)

		if hasattr(self,"op_icon"):
			pixmap = colorPixmap(config.ULIST_OP_COLOR)
			pixmap = pixmap.scaled(icon_dimensions, icon_dimensions, Qt.KeepAspectRatio, Qt.SmoothTransformation)
			self.op_icon.setPixmap(pixmap)

		if hasattr(self,"voice_icon"):
			pixmap = colorPixmap(config.ULIST_VOICE_COLOR)
			pixmap = pixmap.scaled(icon_dimensions, icon_dimensions, Qt.KeepAspectRatio, Qt.SmoothTransformation)
			self.voice_icon.setPixmap(pixmap)

		if hasattr(self,"owner_icon"):
			pixmap = colorPixmap(config.ULIST_OWNER_COLOR)
			pixmap = pixmap.scaled(icon_dimensions, icon_dimensions, Qt.KeepAspectRatio, Qt.SmoothTransformation)
			self.owner_icon.setPixmap(pixmap)

		if hasattr(self,"admin_icon"):
			pixmap = colorPixmap(config.ULIST_ADMIN_COLOR)
			pixmap = pixmap.scaled(icon_dimensions, icon_dimensions, Qt.KeepAspectRatio, Qt.SmoothTransformation)
			self.admin_icon.setPixmap(pixmap)

		if hasattr(self,"halfop_icon"):
			pixmap = colorPixmap(config.ULIST_HALFOP_COLOR)
			pixmap = pixmap.scaled(icon_dimensions, icon_dimensions, Qt.KeepAspectRatio, Qt.SmoothTransformation)
			self.halfop_icon.setPixmap(pixmap)

		if hasattr(self,"key_icon"):
			pixmap = QPixmap(VISITED_SECURE_ICON)
			pixmap = pixmap.scaled(icon_dimensions, icon_dimensions, Qt.KeepAspectRatio, Qt.SmoothTransformation)
			self.key_icon.setPixmap(pixmap)

		if hasattr(self,"protected_icon"):
			pixmap = colorPixmap(config.ULIST_PROTECTED_COLOR)
			pixmap = pixmap.scaled(icon_dimensions, icon_dimensions, Qt.KeepAspectRatio, Qt.SmoothTransformation)
			self.protected_icon.setPixmap(pixmap)

		self.repaint()

	def showTopic(self):
		self.channel_mode_display.show()
		if config.SHOW_CHANNEL_NAME:
			self.channel_mode_display.show()
		else:
			self.channel_mode_display.hide()
		self.topic.show()
		if config.SHOW_USER_COUNT_DISPLAY:
			self.channel_users_display.show()
			self.topic_spacer.show()
		else:
			self.channel_users_display.hide()
			self.topic_spacer.hide()
		self.updateTitle()
		QTimer.singleShot(100, lambda: self.moveChatToBottom(True))

	def tickUptime(self,uptime):

		plugins.call(self,"uptime",window=self,uptime=uptime)

		if config.SHOW_CHANNEL_UPTIME:
			if hasattr(self,"channelUptime"): 
				if not self.channelUptime.isVisible(): self.channelUptime.show()
		else:
			if hasattr(self,"channelUptime"):
				if self.channelUptime.isVisible(): self.channelUptime.hide()

		if config.SHOW_CONNECTION_UPTIME:
			if hasattr(self,"serverUptime"):
				if not self.serverUptime.isVisible(): self.serverUptime.show()
		else:
			if hasattr(self,"serverUptime"):
				if self.serverUptime.isVisible(): self.serverUptime.hide()

		if config.SHOW_CONNECTION_UPTIME:
			if hasattr(self,"statusServerUptime"):
				if not self.statusServerUptime.isVisible(): self.statusServerUptime.show()
		else:
			if hasattr(self,"statusServerUptime"):
				if self.statusServerUptime.isVisible(): self.statusServerUptime.hide()

		if config.SHOW_STATUS_BAR_ON_SERVER_WINDOWS:
			if hasattr(self,"serverUptime"):
				if self.serverUptime.isVisible(): self.serverUptime.hide()

		if self.window_type==SERVER_WINDOW:
			if config.SHOW_CHANNEL_LIST_ON_CONNECT and config.REQUEST_CHANNEL_LIST_ON_CONNECTION:
				if self.uptime>1 and self.spawned_channel_list==False:
					self.spawned_channel_list = True
					self.showChannelList()

		if self.window_type==SERVER_WINDOW:
			self.uptime = uptime
			self.serverUptime.setText(f"<b>{prettyUptime(self.uptime)}</b>")
			self.statusServerUptime.setText(f"<small>{prettyUptime(self.uptime)}</small>")
		else:
			self.uptime = self.uptime + 1
			if self.window_type==CHANNEL_WINDOW:
				self.channelUptime.setText(f"<small>{prettyUptime(self.uptime)}</small>")

			if self.window_type==CHANNEL_WINDOW or self.window_type==PRIVATE_WINDOW:
				if config.SHOW_DATES_IN_LOGS:
					# If the date has changed, add a date message to the chat to reflect that
					# But only do that on channel and private chat windows
					if config.SHOW_TIMESTAMPS_IN_UTC:
						cdate = datetime.fromtimestamp(datetime.timestamp(datetime.now()),tz=timezone.utc).strftime('%A %B %d, %Y')
					else:
						cdate = datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime('%A %B %d, %Y')
					if cdate!=self.current_date:
						self.current_date = cdate
						# there's a new date; create a new date separator
						m = Message(DATE_MESSAGE,'',cdate)
						d2 = render.render_message(m,self.style,None,config.STRIP_NICKNAME_PADDING_FROM_DISPLAY)
						self.chat.append(d2)

			if self.window_type==CHANNEL_WINDOW or self.window_type==PRIVATE_WINDOW:
				# Rerender the chat after a little bit
				if config.HIGHLIGHT_NICKS_IN_CHAT and config.AUTOMATICALLY_RERENDER_CHAT:
					if self.uptime>self.force_chat_log_rerender and self.force_chat_log_rerender!=0:
						if self.rerendered_chat==False:
							self.buildUserColors()
							self.rerendered_chat = True
							self.force_chat_log_rerender = 0
							self.rerenderChatLog(True)

	def toggleChatRerender(self):
		if (self.window_type==CHANNEL_WINDOW or self.window_type==PRIVATE_WINDOW) and config.AUTOMATICALLY_RERENDER_CHAT and config.HIGHLIGHT_NICKS_IN_CHAT:
			if self.force_chat_log_rerender==0 or self.rerendered_chat==True:
				self.rerendered_chat = False
				self.force_chat_log_rerender = self.uptime + random.randint(MIN_RERENDER_FETCH_HOSTMASK, MAX_RERENDER_FETCH_HOSTMASK)

				if self.client.support_hostmasks_in_names:
					self.force_chat_log_rerender = self.uptime + random.randint(MIN_RERENDER_NOFETCH_HOSTMASK	, MAX_RERENDER_NOFETCH_HOSTMASK	)
		else:
			self.rerendered_chat = True
			self.force_chat_log_rerender = 0

	def refreshInfoMenu(self):
		self.server_info_menu = buildServerSettingsMenu(self,self.client)
		self.info_button.setMenu(self.server_info_menu)

	def toggleInputMenu(self):
		if config.SHOW_INPUT_MENU: 
			self.settingsButton.show()
		else:
			self.settingsButton.hide()

	def toggleNickDisplay(self):
		if config.SHOW_USER_INFO_ON_CHAT_WINDOWS:
			if self.window_type!=SERVER_WINDOW:
				if hasattr(self,"name_spacer"): self.name_spacer.show()
				self.nick_display.show()
				self.mode_display.show()

				if not config.SHOW_USERMODE_DISPLAY: self.mode_display.hide()
		else:
			if self.window_type!=SERVER_WINDOW:
				if hasattr(self,"name_spacer"): self.name_spacer.hide()
				self.nick_display.hide()
				self.mode_display.hide()

	def clearChat(self):
		self.log = []
		self.rerenderChatLog()
		self.input.setFocus()

	def dumpChat(self):
		output = []
		for line in self.log:
			entry = []
			if line.type==CHAT_MESSAGE:
				sender = line.sender
				contents = line.contents
				entry = ['chat',sender,contents]

			if line.type==ACTION_MESSAGE:
				sender = line.sender
				contents = line.contents
				entry = ['action',sender,contents]

			if len(entry)>0: output.append(entry)
		return output

	def rerenderChatLog(self,no_focus=False):

		self.highlighted_words = config.HIGHLIGHTED_WORDS

		if no_focus==False: QApplication.setOverrideCursor(Qt.WaitCursor)

		self.chat.clear()
		for line in self.log:

			do_render = True
			if line.sender!='':
				p = line.sender.split("!")
				if len(p)==2:
					nickname = p[0].casefold()
					hostmask = p[1].casefold()
				else:
					nickname = line.sender.casefold()
					hostmask = None

				if self.is_ignored(nickname,hostmask): do_render = False

			# Bugfix for "blank" messages
			if line.contents.strip()=="":
				if line.type==CHAT_MESSAGE or line.type==SELF_MESSAGE or line.type==NOTICE_MESSAGE or line.type==PRIVATE_MESSAGE:
					do_render = False

			if not config.SHOW_DATES_IN_LOGS:
				if line.type==DATE_MESSAGE: do_render = False
			else:
				# Adjust date for UTC if necessary
				if line.type==DATE_MESSAGE:
					if config.SHOW_TIMESTAMPS_IN_UTC:
						cdate = datetime.fromtimestamp(line.timestamp,tz=timezone.utc).strftime('%A %B %d, %Y')
					else:
						cdate = datetime.fromtimestamp(line.timestamp).strftime('%A %B %d, %Y')
					line = Message(DATE_MESSAGE,'',cdate,line.timestamp)

			# Adjust resume time for UTC if necessary
			if line.type==TEXT_HORIZONTAL_MESSAGE and line.contents.startswith("Resumed on"):
				if config.TIMESTAMP_24_HOUR:
					if config.SHOW_TIMESTAMPS_IN_UTC:
						pretty_timestamp = datetime.fromtimestamp(line.timestamp,tz=timezone.utc).strftime('%A %m/%d/%Y, '+config.TIMESTAMP_FORMAT+' UTC')
					else:
						pretty_timestamp = datetime.fromtimestamp(line.timestamp).strftime('%A %m/%d/%Y, '+config.TIMESTAMP_FORMAT)
				else:
					if config.SHOW_TIMESTAMPS_IN_UTC:
						pretty_timestamp = datetime.fromtimestamp(line.timestamp,tz=timezone.utc).strftime('%A %m/%d/%Y, '+config.TIMESTAMP_FORMAT+' %p UTC')
					else:
						pretty_timestamp = datetime.fromtimestamp(line.timestamp).strftime('%A %m/%d/%Y, '+config.TIMESTAMP_FORMAT+' %p')
				line = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Resumed on {pretty_timestamp}",line.timestamp)

			if self.window_type==CHANNEL_WINDOW:

				channel_name = self.encodeChannel()

				if line.type==SYSTEM_MESSAGE and " joined " in line.contents and line.system==True:
					do_render = config.SHOW_CHANNEL_JOIN_MESSAGES

					if channel_name in config.CHANNEL_FILTERS:
						if 'j' in config.CHANNEL_FILTERS[channel_name]: do_render = False

				if line.type==SYSTEM_MESSAGE and " left " in line.contents and line.system==True:
					do_render = config.SHOW_CHANNEL_PART_MESSAGES

					if channel_name in config.CHANNEL_FILTERS:
						if 'p' in config.CHANNEL_FILTERS[channel_name]: do_render = False

				if line.type==SYSTEM_MESSAGE and "has quit IRC" in line.contents and line.system==True:
					do_render = config.SHOW_CHANNEL_QUIT_MESSAGES

					if channel_name in config.CHANNEL_FILTERS:
						if 'q' in config.CHANNEL_FILTERS[channel_name]: do_render = False

				if line.type==SYSTEM_MESSAGE and " set mode " in line.contents and line.system==True:
					do_render = config.SHOW_CHANNEL_MODE_CHANGE_MESSAGES

					if channel_name in config.CHANNEL_FILTERS:
						if 'm' in config.CHANNEL_FILTERS[channel_name]: do_render = False

				if line.type==SYSTEM_MESSAGE and " is now known as " in line.contents and line.system==True:
					do_render = config.SHOW_CHANNEL_NICK_MESSAGES

					if channel_name in config.CHANNEL_FILTERS:
						if 'n' in config.CHANNEL_FILTERS[channel_name]: do_render = False

				if line.type==SYSTEM_MESSAGE and " has changed the topic " in line.contents and line.system==True:
					do_render = config.SHOW_CHANNEL_TOPIC_MESSAGES

					if channel_name in config.CHANNEL_FILTERS:
						if 't' in config.CHANNEL_FILTERS[channel_name]: do_render = False

			if do_render:
				t = render.render_message(line,self.style,self.client,config.STRIP_NICKNAME_PADDING_FROM_DISPLAY,self.user_colors,self.non_colored_nicks,self.highlighted_words)
				self.chat.append(t)

		if no_focus==False:
			self.chat.moveCursor(QTextCursor.End)
			self.input.setFocus()
			QApplication.restoreOverrideCursor()

	def refreshModeDisplay(self):
		if len(self.client.usermodes)==0:
			self.mode_display.setText("")
			self.mode_display.hide()
		else:
			self.mode_display.setText(f"<small>+{self.client.usermodes}&nbsp;</small>")
			if config.SHOW_USER_INFO_ON_CHAT_WINDOWS and self.window_type!=SERVER_WINDOW:
				self.mode_display.show()
				if not config.SHOW_USERMODE_DISPLAY: self.mode_display.hide()
			if config.DISPLAY_NICK_ON_SERVER_WINDOWS and self.window_type==SERVER_WINDOW:
				self.mode_display.show() 
				if not config.SHOW_USERMODE_DISPLAY: self.mode_display.hide()
		self.updateTitle()

		if hasattr(self,"key_icon"):
			if self.name in self.client.channelkeys:
				self.key_icon.show()
				self.key_icon.setToolTip(f"{self.name} is locked")
				if hasattr(self,"key_value"):
					self.key_value.setText(f"<small><b>{self.client.channelkeys[self.name]}</b></small>")
					self.key_value.show()
					self.key_spacer.show()
			else:
				self.key_icon.hide()
				self.key_icon.setToolTip("")
				if hasattr(self,"key_value"):
					self.key_value.hide()
					self.key_spacer.hide()
		
	def updateTitle(self):

		if self.window_type==SERVER_WINDOW:

			if hasattr(self.client,"hostname"):
				self.name = self.client.hostname
				server_name = self.client.hostname
			else:
				server_name = f"{self.client.server}:{self.client.port}"

			if hasattr(self.client,"network"):
				if config.SHOW_LINKS_TO_NETWORK_WEBPAGES:
					netlink = get_network_link(self.client.network)
					if netlink!=None:
						self.status_server.setText(f"<small><b>{server_name}</b> (<a href=\"{netlink}\">{self.client.network}</a>)</small>")
					else:
						self.status_server.setText(f"<small><b>{server_name}</b> ({self.client.network})</small>")
				else:
					self.status_server.setText(f"<small><b>{server_name}</b> ({self.client.network})</small>")
			else:
				self.status_server.setText(f"<small><b>{server_name}</b></small>")

		if self.window_type==CHANNEL_WINDOW:
			if self.name in self.client.channelmodes:
				if len(self.client.channelmodes[self.name])>0:
					modes = f" +{self.client.channelmodes[self.name]}"
				else:
					modes = ''
			else:
				modes = ''

			if len(modes)>0:
				cmd = f"<small><b>{self.name}</b> {modes}</small>"
			else:
				cmd = f"<small><b>{self.name}</b></small>"

			if not config.SHOW_CHANNEL_MODES:
				cmd = f"<small><b>{self.name}</b></small>"

			self.channel_mode_display.setText(cmd)
			self.setTopic(self.channel_topic)
		else:
			self.setWindowTitle(self.name)
			self.parent.buildWindowsMenu()

		if self.plugin_title!=None: self.setWindowTitle(self.plugin_title)

	def menuBanUser(self,nick,hostmask):
		if hostmask!=None:
			h = hostmask.split('@')[1]
			banmask = f"*@{h}"
		else:
			banmask = f"{nick}"
		self.client.mode(self.name,True,"b",None,None,banmask)

	def menuKickBanUser(self,nick,hostmask):
		if hostmask!=None:
			h = hostmask.split('@')[1]
			banmask = f"*@{h}"
		else:
			banmask = f"{nick}"
		msg = dialog.KickDialog(self,nick,KICKBAN_DIALOG_TYPE)
		if msg and msg!=False:
			if msg and msg!=True:
				if config.INTERPOLATE_ALIASES_INTO_INPUT==True:
					commands.buildTemporaryAliases(self.parent,self)
					msg = commands.interpolateAliases(msg,self)
					commands.TEMPORARY_ALIAS = {}
				if config.ENABLE_MARKDOWN_MARKUP and self.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and self.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and self.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and self.use_asciimoji: msg = asciimojize(msg)
				self.client.mode(self.name,True,"b",None,None,banmask)
				self.client.kick(self.name,nick,msg)
			elif msg==True:
				self.client.mode(self.name,True,"b",None,None,banmask)
				self.client.kick(self.name,nick)

	def menuKickUser(self,nick):
		msg = dialog.KickDialog(self,nick,KICK_DIALOG_TYPE)
		if msg and msg!=False:
			if msg and msg!=True:
				if config.INTERPOLATE_ALIASES_INTO_INPUT==True:
					commands.buildTemporaryAliases(self.parent,self)
					msg = commands.interpolateAliases(msg,self)
					commands.TEMPORARY_ALIAS = {}
				if config.ENABLE_MARKDOWN_MARKUP and self.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and self.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and self.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and self.use_asciimoji: msg = asciimojize(msg)
				self.client.kick(self.name,nick,msg)
			elif msg==True:
				self.client.kick(self.name,nick)

	def menuDoColor(self,user_nick,user_hostmask):
		c = self.getNicknameColor(user_nick,user_hostmask)
		if c==None:
			self.setNicknameColor(user_nick,user_hostmask)
		else:
			self.clearNicknameColor(user_nick,user_hostmask)

		if config.AUTOMATICALLY_RERENDER_CHAT:
			# Step through all chat windows the nick/hostmask is
			# in and re-render the chat display
			wins = self.parent.getAllConnectedChatWindows(self.client)
			for w in wins:
				c = w.widget()
				do_rerender = False
				if user_nick!=None and user_nick in c.nicks: do_rerender = True
				if user_hostmask!=None and user_hostmask in c.hostmasks: do_rerender = True
				if do_rerender:
					if c.rerendered_chat!=False:
						c.rerendered_chat = False
						c.force_chat_log_rerender = c.uptime + random.randint(MIN_RERENDER_TIME_COLORCHANGE,MAX_RERENDER_TIME_COLORCHANGE)

	def menuDoColorChange(self,user_nick,user_hostmask):
		self.setNicknameColor(user_nick,user_hostmask)

		if config.AUTOMATICALLY_RERENDER_CHAT:
			# Step through all chat windows the nick/hostmask is
			# in and re-render the chat display
			wins = self.parent.getAllConnectedChatWindows(self.client)
			for w in wins:
				c = w.widget()
				do_rerender = False
				if user_nick!=None and user_nick in c.nicks: do_rerender = True
				if user_hostmask!=None and user_hostmask in c.hostmasks: do_rerender = True
				if do_rerender:
					if c.rerendered_chat!=False:
						c.rerendered_chat = False
						c.force_chat_log_rerender = c.uptime + random.randint(MIN_RERENDER_TIME_COLORCHANGE,MAX_RERENDER_TIME_COLORCHANGE)

	def is_hidden_by_nickname(self,user_nick):
		if user_nick.casefold() in config.IGNORE_LIST: return True
		return False

	def is_hidden_by_hostmask(self,user_hostmask):
		if user_hostmask.casefold() in config.IGNORE_LIST: return True
		return False
	
	def menuDoIgnore(self,user_nick,user_hostmask):
		if user_hostmask!=None:
			if user_hostmask.casefold() in config.IGNORE_LIST:
				config.IGNORE_LIST.remove(user_hostmask.casefold())
			else:
				config.IGNORE_LIST.append(user_hostmask.casefold())
		if user_nick!=None:
			if user_nick.casefold() in config.IGNORE_LIST:
				config.IGNORE_LIST.remove(user_nick.casefold())
			else:
				config.IGNORE_LIST.append(user_nick.casefold())
		self.save_config()
		self.parent.buildSettingsMenu()
		self.parent.reRenderAll(True)
		self.parent.rerenderUserlists()
		if self.parent.ignore_manager!=None:
			self.parent.ignore_manager.refresh()

	def menuPasteClipboard(self,data):
		cb = QApplication.clipboard()
		cb.clear(mode=cb.Clipboard)
		cb.setText(data, mode=cb.Clipboard)

	def eventFilter(self, source, event):

		# Channel key click
		if (event.type() == QtCore.QEvent.MouseButtonDblClick and source is self.key_value):
			if self.is_operator():
				if self.name in self.client.channelkeys:
					my_key = dialog.SetKeyDialog(self,self.client.channelkeys[self.name])
					if my_key:
						if my_key==" ":
							self.client.mode(self.name,False,'k '+self.client.channelkeys[self.name])
						else:
							self.client.mode(self.name,True,'k '+my_key)
					return True

		# Name click
		if (event.type() == QtCore.QEvent.MouseButtonDblClick and source is self.nick_display):
			if config.DOUBLECLICK_NICK_DISPLAY:
				info = dialog.NewNickDialog(self.client.nickname,self)
				if info!=None:
					self.client.setNick(info)
				return True

		# Userlist context menu
		if config.USERLIST_CONTEXT_MENU:
			if (event.type() == QtCore.QEvent.ContextMenu and source is self.userlist):

				item = source.itemAt(event.pos())
				if item is None: return True

				user = item.text()
				self.showUserlistMenu(user,event.pos())

				return True

		return super(Window, self).eventFilter(source, event)

	def clean_nick(self,nick):
		nick = nick.replace(self.client.admin_symbol,'')
		nick = nick.replace(self.client.owner_symbol,'')
		nick = nick.replace(self.client.op_symbol,'')
		nick = nick.replace(self.client.halfop_symbol,'')
		nick = nick.replace(self.client.protected_symbol,'')
		nick = nick.replace(self.client.voice_symbol,'')
		return nick

	def split_prefix_and_name(self,text):
		symbols = (
			f"{self.client.admin_symbol}"
			f"{self.client.owner_symbol}"
			f"{self.client.op_symbol}"
			f"{self.client.halfop_symbol}"
			f"{self.client.protected_symbol}"
			f"{self.client.voice_symbol}"
		)
		i = 0

		while i < len(text) and text[i] in symbols:
			i += 1

		end = text.find("!", i)
		if end == -1:
			end = len(text)

		return text[:i], text[i:end]

	def menuChangeSelfColor(self):
		newcolor = QColorDialog.getColor(QColor(styles.parseColor(self.style['self'])))
		if newcolor.isValid():
			self.style['self'] = replace_first_style_color(self.style['self'],newcolor.name())
			styles.saveStyle(self.client,self.name,self.style,False)
			self.applyStyle()

	def showUserlistMenu(self,user,position):
		user_nick = ''
		user_hostmask = None
		user_is_op = False
		user_is_voiced = False
		user_is_admin = False
		user_is_owner = False
		user_is_halfop = False
		user_is_protected = False

		raw_user = None

		for u in self.users:
			p = u.split('!')
			if len(p)==2:
				nick = p[0]
				hostmask = p[1]
			else:
				nick = u
				hostmask = None

			if self.client.op_symbol in nick:
				is_op = True
				nick = nick.replace(self.client.op_symbol,'')
			else:
				is_op = False
			if self.client.voice_symbol in nick:
				is_voiced = True
				nick = nick.replace(self.client.voice_symbol,'')
			else:
				is_voiced = False
			if self.client.owner_symbol in nick:
				is_owner = True
				nick = nick.replace(self.client.owner_symbol,'')
			else:
				is_owner = False
			if self.client.admin_symbol in nick:
				is_admin = True
				nick = nick.replace(self.client.admin_symbol,'')
			else:
				is_admin = False
			if self.client.halfop_symbol in nick:
				is_halfop = True
				nick = nick.replace(self.client.halfop_symbol,'')
			else:
				is_halfop = False
			if self.client.protected_symbol in nick:
				is_protected = True
				nick = nick.replace(self.client.protected_symbol,'')
			else:
				is_protected = False
			if nick==user:
				raw_user = u
				user_nick = nick
				if hostmask:
					user_hostmask = hostmask
				else:
					if nick in self.hostmasks:
						user_hostmask = self.hostmasks[nick]
				user_is_op = is_op
				user_is_voiced = is_voiced
				user_is_owner = is_owner
				user_is_admin = is_admin
				user_is_halfop = is_halfop
				user_is_protected = is_protected
				break

		if len(user_nick.strip())==0:
			if self.client.op_symbol in user:
				user_is_op = True
				user = user.replace(self.client.op_symbol,'')
			if self.client.voice_symbol in user:
				user_is_voiced = True
				user = user.replace(self.client.voice_symbol,'')
			if self.client.owner_symbol in user:
				user_is_owner = True
				user = user.replace(self.client.owner_symbol,'')
			if self.client.admin_symbol in user:
				user_is_admin = True
				user = user.replace(self.client.admin_symbol,'')
			if self.client.halfop_symbol in user:
				user_is_halfop = True
				user = user.replace(self.client.halfop_symbol,'')
			if self.client.protected_symbol in user:
				user_is_protected = True
				user = user.replace(self.client.protected_symbol,'')
			user_nick = user

			user_nick = self.clean_nick(user_nick)

			if user_nick in self.hostmasks:
				user_hostmask = self.hostmasks[user_nick]

		if user_nick==self.client.nickname:
			this_is_me = True
		else:
			this_is_me = False

		self.userlist_menu = QMenu(self)

		if user_hostmask!=None:
			if config.ELIDE_HOSTMASK_IN_USERLIST_CONTEXT:
				display_hostmask = elide_text(user_hostmask,25)
			else:
				display_hostmask = user_hostmask

		fm = QFontMetrics(self.chat.font())
		fheight = fm.height() * 2

		if user_is_admin:
			ICON = pixmapToImg(colorPixmapMenu(config.ULIST_ADMIN_COLOR,fheight))
			if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS: ICON = pixmapToImg(colorBotPixmapMenu(config.ULIST_ADMIN_COLOR,fheight))
			OTHER_TEXT = CHANNEL_ADMIN_TITLE
		elif user_is_owner:
			ICON = pixmapToImg(colorPixmapMenu(config.ULIST_OWNER_COLOR,fheight))
			if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS: ICON = pixmapToImg(colorBotPixmapMenu(config.ULIST_OWNER_COLOR,fheight))
			OTHER_TEXT = CHANNEL_OWNER_TITLE
		elif user_is_op:
			ICON = pixmapToImg(colorPixmapMenu(config.ULIST_OP_COLOR,fheight))
			if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS: ICON = pixmapToImg(colorBotPixmapMenu(config.ULIST_OP_COLOR,fheight))
			OTHER_TEXT = CHANNEL_OP_TITLE
		elif user_is_halfop:
			ICON = pixmapToImg(colorPixmapMenu(config.ULIST_HALFOP_COLOR,fheight))
			if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS: ICON = pixmapToImg(colorBotPixmapMenu(config.ULIST_HALFOP_COLOR,fheight))
			OTHER_TEXT = CHANNEL_HALFOP_TITLE
		elif user_is_voiced:
			ICON = pixmapToImg(colorPixmapMenu(config.ULIST_VOICE_COLOR,fheight))
			if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS: ICON = pixmapToImg(colorBotPixmapMenu(config.ULIST_VOICE_COLOR,fheight))
			OTHER_TEXT = CHANNEL_VOICE_TITLE
		elif user_is_protected:
			ICON = pixmapToImg(colorPixmapMenu(config.ULIST_PROTECTED_COLOR,fheight))
			if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS: ICON = pixmapToImg(colorBotPixmapMenu(config.ULIST_PROTECTED_COLOR,fheight))
			OTHER_TEXT = CHANNEL_PROTECTED_TITLE
		else:
			if self.parent.dark_mode:
				ICON = pixmapToImg(colorPixmapMenu("lightGray",fheight))
				if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS: ICON = pixmapToImg(colorBotPixmapMenu("lightGray",fheight))
			else:
				ICON = pixmapToImg(colorPixmapMenu("darkGray",fheight))
				if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS: ICON = pixmapToImg(colorBotPixmapMenu("darkGray",fheight))
			OTHER_TEXT = CHANNEL_NORMAL_TITLE

		# Mark bots in the userlist menu
		if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS and OTHER_TEXT!="": OTHER_TEXT = f"{OTHER_TEXT} (Bot)"
		if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS and OTHER_TEXT=="": OTHER_TEXT = "Bot"

		# Bold channel status text, if it's going to be displayed
		OTHER_TEXT = f"<b>{OTHER_TEXT}</b>"

		is_hidden = False
		if user_hostmask!=None:
			if user_hostmask.casefold() in config.IGNORE_LIST: is_hidden = True
		if user_nick.casefold() in config.IGNORE_LIST: is_hidden = True

		shown_box = False

		display_nickname = user_nick

		if user_nick==self.client.nickname:

			if user_hostmask!=None:
				if config.ELIDE_HOSTMASK_IN_USERLIST_CONTEXT:
					dstring = elide_text(user_hostmask,USER_MENU_HOSTMASK_ELIDE)
				else:
					dstring = user_hostmask	
			else:
				if self.client.is_away:
					dstring = "You are away"
				else:
					dstring = "This is you!"
			
			if config.SHOW_AWAY_STATUS_IN_USERLISTS:
				if self.client.is_away:
					entry = ExtendedMenuItemNoAction(self,ICON,display_nickname,dstring,fheight)
					self.userlist_menu.addAction(entry)

					full_status = []
					if config.SHOW_STATUS_IN_USERLIST_MENU:
						prefix,name = self.split_prefix_and_name(raw_user)
						if prefix!=None and name!=None:
							for s in prefix:
								if s==self.client.op_symbol:
									full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_OP_TITLE}</small></b></center>"))
								if s==self.client.owner_symbol:
									full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_OWNER_TITLE}</small></b></center>"))
								if s==self.client.admin_symbol:
									full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_ADMIN_TITLE}</small></b></center>"))
								if s==self.client.halfop_symbol:
									full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_HALFOP_TITLE}</small></b></center>"))
								if s==self.client.voice_symbol:
									full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_VOICE_TITLE}</small></b></center>"))
								if s==self.client.protected_symbol:
									full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_PROTECTED_TITLE}</small></b></center>"))

							if user_nick in self.client.bots: full_status.insert(0, noSpacePlainTextAction(self,f"<center><b><small>Bot</small></b></center>"))

					status_text = ''
					if user_is_admin:
						status_text = CHANNEL_ADMIN_TITLE
					elif user_is_owner:
						status_text = CHANNEL_OWNER_TITLE
					elif user_is_op:
						status_text = CHANNEL_OP_TITLE
					elif user_is_halfop:
						status_text = CHANNEL_HALFOP_TITLE
					elif user_is_voiced:
						status_text = CHANNEL_VOICE_TITLE
					elif user_is_protected:
						status_text = CHANNEL_PROTECTED_TITLE
					if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS and status_text!='': status_text =  f"{status_text} (Bot)"
					if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS and status_text=='': status_text = "Bot"

					if len(full_status)>0:
						for s in full_status:
							self.userlist_menu.addAction(s)
					else:
						if status_text!='':
							entry = noSpacePlainTextAction(self,f"<center><b><small>{status_text}</small></b></center>")
							self.userlist_menu.addAction(entry)

					if is_hidden:
						e = BoxPlainTextAction(self,"",f"<small><b><center>You are ignored</center></b></small>")
						self.userlist_menu.addAction(e)
						shown_box = True

					if user_is_op or user_is_owner or user_is_admin or user_is_halfop or user_is_protected:
						if user_is_voiced:
							if not config.SHOW_STATUS_IN_USERLIST_MENU:
								e = BoxPlainTextAction(self,"","<small><center>You are voiced</center></small>")
								self.userlist_menu.addAction(e)
								shown_box = True

					if config.ELIDE_AWAY_MSG_IN_USERLIST_CONTEXT:
						away_msg = strip_color(self.client.away_msg)
						ea = elide_text(away_msg,USER_MENU_AWAY_ELIDE)
						e = BoxPlainTextAction(self,"Away",f"<small><center>{ea}</center></small>")
						if len(ea)!=len(self.client.away_msg):
							self.userlist_menu.setToolTipsVisible(True)
							e.setToolTip(self.client.away_msg)
					else:
						away_msg = strip_color(self.client.away_msg)
						e = BoxPlainTextAction(self,"Away",f"<small><center>{away_msg}</center></small>")
					self.userlist_menu.addAction(e)
					shown_box = True
				else:
					entry = ExtendedMenuItemNoAction(self,ICON,display_nickname,dstring,CUSTOM_MENU_ICON_SIZE)
					self.userlist_menu.addAction(entry)

					full_status = []
					if config.SHOW_STATUS_IN_USERLIST_MENU:
						prefix,name = self.split_prefix_and_name(raw_user)
						if prefix!=None and name!=None:
							for s in prefix:
								if s==self.client.op_symbol:
									full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_OP_TITLE}</small></b></center>"))
								if s==self.client.owner_symbol:
									full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_OWNER_TITLE}</small></b></center>"))
								if s==self.client.admin_symbol:
									full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_ADMIN_TITLE}</small></b></center>"))
								if s==self.client.halfop_symbol:
									full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_HALFOP_TITLE}</small></b></center>"))
								if s==self.client.voice_symbol:
									full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_VOICE_TITLE}</small></b></center>"))
								if s==self.client.protected_symbol:
									full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_PROTECTED_TITLE}</small></b></center>"))

							if user_nick in self.client.bots: full_status.insert(0, noSpacePlainTextAction(self,f"<center><b><small>Bot</small></b></center>"))

					status_text = ''
					if user_is_admin:
						status_text = CHANNEL_ADMIN_TITLE
					elif user_is_owner:
						status_text = CHANNEL_OWNER_TITLE
					elif user_is_op:
						status_text = CHANNEL_OP_TITLE
					elif user_is_halfop:
						status_text = CHANNEL_HALFOP_TITLE
					elif user_is_voiced:
						status_text = CHANNEL_VOICE_TITLE
					elif user_is_protected:
						status_text = CHANNEL_PROTECTED_TITLE
					if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS and status_text!='': status_text =  f"{status_text} (Bot)"
					if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS and status_text=='': status_text = "Bot"

					if len(full_status)>0:
						for s in full_status:
							self.userlist_menu.addAction(s)
					else:
						if status_text!='':
							entry = noSpacePlainTextAction(self,f"<center><b><small>{status_text}</small></b></center>")
							self.userlist_menu.addAction(entry)

					if is_hidden:
						e = BoxPlainTextAction(self,"",f"<small><b><center>You are ignored</center></b></small>")
						self.userlist_menu.addAction(e)
						shown_box = True

					if user_is_op or user_is_owner or user_is_admin or user_is_halfop or user_is_protected:
						if user_is_voiced:
							if not config.SHOW_STATUS_IN_USERLIST_MENU:
								e = BoxPlainTextAction(self,"","<small><center>You are voiced</center></small>")
								self.userlist_menu.addAction(e)
								shown_box = True
			else:
				entry = ExtendedMenuItemNoAction(self,ICON,display_nickname,dstring,CUSTOM_MENU_ICON_SIZE)
				self.userlist_menu.addAction(entry)

				if is_hidden:
					e = BoxPlainTextAction(self,"",f"<small><b><center>You are ignored</center></b></small>")
					self.userlist_menu.addAction(e)
					shown_box = True

				if user_is_op or user_is_owner or user_is_admin or user_is_halfop or user_is_protected:
					if user_is_voiced:
						if not config.SHOW_STATUS_IN_USERLIST_MENU:
							e = BoxPlainTextAction(self,"","<small><center>You are voiced</center></small>")
							self.userlist_menu.addAction(e)
							shown_box = True

		else:
			if user_hostmask!=None:
				entry = ExtendedMenuItemNoAction(self,ICON,display_nickname,display_hostmask,CUSTOM_MENU_ICON_SIZE)
				self.userlist_menu.addAction(entry)

				full_status = []
				if config.SHOW_STATUS_IN_USERLIST_MENU:
					prefix,name = self.split_prefix_and_name(raw_user)
					if prefix!=None and name!=None:
						for s in prefix:
							if s==self.client.op_symbol:
								full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_OP_TITLE}</small></b></center>"))
							if s==self.client.owner_symbol:
								full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_OWNER_TITLE}</small></b></center>"))
							if s==self.client.admin_symbol:
								full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_ADMIN_TITLE}</small></b></center>"))
							if s==self.client.halfop_symbol:
								full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_HALFOP_TITLE}</small></b></center>"))
							if s==self.client.voice_symbol:
								full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_VOICE_TITLE}</small></b></center>"))
							if s==self.client.protected_symbol:
								full_status.append(noSpacePlainTextAction(self,f"<center><b><small>{CHANNEL_PROTECTED_TITLE}</small></b></center>"))

						if user_nick in self.client.bots: full_status.insert(0, noSpacePlainTextAction(self,f"<center><b><small>Bot</small></b></center>"))

				status_text = ''
				if user_is_admin:
					status_text = CHANNEL_ADMIN_TITLE
				elif user_is_owner:
					status_text = CHANNEL_OWNER_TITLE
				elif user_is_op:
					status_text = CHANNEL_OP_TITLE
				elif user_is_halfop:
					status_text = CHANNEL_HALFOP_TITLE
				elif user_is_voiced:
					status_text = CHANNEL_VOICE_TITLE
				elif user_is_protected:
					status_text = CHANNEL_PROTECTED_TITLE
				if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS and status_text!='': status_text =  f"{status_text} (Bot)"
				if user_nick in self.client.bots and config.SHOW_BOTS_IN_USERLISTS and status_text=='': status_text = "Bot"

				if len(full_status)>0:
					for s in full_status:
						self.userlist_menu.addAction(s)
				else:
					if status_text!='':
						entry = noSpacePlainTextAction(self,f"<center><b><small>{status_text}</small></b></center>")
						self.userlist_menu.addAction(entry)

				if is_hidden:
					e = BoxPlainTextAction(self,"",f"<small><b><center>User is ignored</center></b></small>")
					self.userlist_menu.addAction(e)
					shown_box = True
			else:
				entry = ExtendedMenuItemNoAction(self,ICON,user_nick,OTHER_TEXT,CUSTOM_MENU_ICON_SIZE)
				self.userlist_menu.addAction(entry)

				if is_hidden:
					e = BoxPlainTextAction(self,"",f"<small><b><center>User is ignored</center></b></small>")
					self.userlist_menu.addAction(e)
					shown_box = True

			if user_is_op or user_is_owner or user_is_admin or user_is_halfop or user_is_protected:
				if user_is_voiced:
					if not config.SHOW_STATUS_IN_USERLIST_MENU:
						e = BoxPlainTextAction(self,"","<small><center>User is voiced</center></small>")
						self.userlist_menu.addAction(e)
						shown_box = True

		if config.SHOW_AWAY_STATUS_IN_USERLISTS:
			if user_nick in self.away:
				away_msg = self.away[user_nick]
				away_msg = strip_color(away_msg)

				if config.ELIDE_AWAY_MSG_IN_USERLIST_CONTEXT:
					ea = elide_text(away_msg,USER_MENU_AWAY_ELIDE)
					e = BoxPlainTextAction(self,"Away",f"<small><center>{ea}</center></small>")
					if len(ea)!=len(away_msg):
						self.userlist_menu.setToolTipsVisible(True)
						e.setToolTip(away_msg)
				else:
					e = BoxPlainTextAction(self,"Away",f"<small><center>{away_msg}</center></small>")
				self.userlist_menu.addAction(e)
				shown_box = True

		if not shown_box: self.userlist_menu.addSeparator()

		if user_nick!=self.client.nickname:

			act = QAction(QIcon(USER_MENU_ICON),"Request WHOIS", self)
			act.triggered.connect(lambda : self.client.sendLine(f"WHOIS {user_nick}"))
			self.userlist_menu.addAction(act)

			act = QAction(QIcon(PRIVATE_WINDOW_ICON),"Open private chat", self)
			act.triggered.connect(lambda : self.parent.openPrivate(self.client,user))
			self.userlist_menu.addAction(act)

		if user_nick!=self.client.nickname:

			ctcpMenu = self.userlist_menu.addMenu(QIcon(SERVER_ICON),"Send CTCP request")

			act = QAction(QIcon(USER_MENU_ICON),"FINGER", self)
			act.triggered.connect(lambda : self.client.ctcpMakeQuery(user_nick, [('FINGER', '')]))
			ctcpMenu.addAction(act)

			act = QAction(QIcon(SERVER_ICON),"PING", self)
			act.triggered.connect(lambda : self.sendCTCPPing(user_nick))
			ctcpMenu.addAction(act)

			act = QAction(QIcon(SERVER_ICON),"SOURCE", self)
			act.triggered.connect(lambda : self.client.ctcpMakeQuery(user_nick, [('SOURCE', '')]))
			ctcpMenu.addAction(act)

			act = QAction(QIcon(TIMESTAMP_ICON),"TIME", self)
			act.triggered.connect(lambda : self.client.ctcpMakeQuery(user_nick, [('TIME', '')]))
			ctcpMenu.addAction(act)

			act = QAction(QIcon(USER_MENU_ICON),"USERINFO", self)
			act.triggered.connect(lambda : self.client.ctcpMakeQuery(user_nick, [('USERINFO', '')]))
			ctcpMenu.addAction(act)

			act = QAction(QIcon(SERVER_ICON),"VERSION", self)
			act.triggered.connect(lambda : self.client.ctcpMakeQuery(user_nick, [('VERSION', '')]))
			ctcpMenu.addAction(act)

			if config.ENABLE_IGNORE:
				igMenu = self.userlist_menu.addMenu(QIcon(HIDE_MENU_ICON),"Ignore user")
				if is_hidden:
					if self.is_hidden_by_nickname(user_nick):
						act = QAction(QIcon(SHOW_ICON),"Unignore nickname", self)
						act.triggered.connect(lambda : self.menuDoIgnore(user_nick,None))
						igMenu.addAction(act)
					else:
						if user_hostmask!=None:
							if self.is_hidden_by_hostmask(user_hostmask):
								act = QAction(QIcon(SHOW_ICON),"Unignore hostmask", self)
								act.triggered.connect(lambda : self.menuDoIgnore(None,user_hostmask))
								igMenu.addAction(act)
				else:
					act = QAction(QIcon(HIDE_MENU_ICON),"Ignore by nickname", self)
					act.triggered.connect(lambda : self.menuDoIgnore(user_nick,None))
					igMenu.addAction(act)

					act = QAction(QIcon(HIDE_MENU_ICON),"Ignore by hostmask", self)
					act.triggered.connect(lambda : self.menuDoIgnore(None,user_hostmask))
					igMenu.addAction(act)

					if user_hostmask==None: act.setEnabled(False)
			
				if config.SHOW_COLORS_IN_USERLISTS or config.HIGHLIGHT_NICKS_IN_CHAT:
					ucMenu = self.userlist_menu.addMenu(QIcon(COLOR_ICON),"Nickname color")
					c = self.getNicknameColor(user_nick,user_hostmask)
					if c==None:
						act = QAction(QIcon(COLOR_ICON),"Set color", self)
						act.triggered.connect(lambda : self.menuDoColor(user_nick,user_hostmask))
						ucMenu.addAction(act)
					else:

						act = QAction(colorSquareIcon(f"{c}"),"Change color", self)
						act.triggered.connect(lambda : self.menuDoColorChange(user_nick,user_hostmask))
						ucMenu.addAction(act)

						act = QAction(QIcon(HIDE_MENU_ICON),"Remove color", self)
						act.triggered.connect(lambda : self.menuDoColor(user_nick,user_hostmask))
						ucMenu.addAction(act)

		if user_nick==self.client.nickname:
			if config.USE_STYLE_COLOR_FOR_SELF_IN_USERLISTS or config.HIGHLIGHT_NICKS_IN_CHAT: 
				ucMenu = self.userlist_menu.addMenu(QIcon(COLOR_ICON),"Nickname color")
				c = styles.parseColor(self.style['self'])
				act = QAction(colorSquareIcon(f"{c}"),"Change color", self)
				act.triggered.connect(self.menuChangeSelfColor)
				ucMenu.addAction(act)

		copyMenu = self.userlist_menu.addMenu(QIcon(CLIPBOARD_ICON),"Copy to clipboard")

		if user_nick==self.client.nickname:
			if config.USE_STYLE_COLOR_FOR_SELF_IN_USERLISTS or config.HIGHLIGHT_NICKS_IN_CHAT:
				act = QAction(QIcon(COLOR_ICON),"Nickname color", self)
				act.triggered.connect(lambda : self.menuPasteClipboard(styles.parseColor(self.style['self'])))
				copyMenu.addAction(act)
		elif config.SHOW_COLORS_IN_USERLISTS or config.HIGHLIGHT_NICKS_IN_CHAT:
			c = self.getNicknameColor(user_nick,user_hostmask)
			if c!=None:
				act = QAction(QIcon(COLOR_ICON),"Nickname color", self)
				act.triggered.connect(lambda : self.menuPasteClipboard(c))
				copyMenu.addAction(act)

		act = QAction(QIcon(USER_MENU_ICON),"User nickname", self)
		act.triggered.connect(lambda : self.menuPasteClipboard(user_nick))
		copyMenu.addAction(act)

		if user_hostmask!=None:
			act = QAction(QIcon(USER_MENU_ICON),"User hostmask", self)
			act.triggered.connect(lambda : self.menuPasteClipboard(user_hostmask))
			copyMenu.addAction(act)

		act = QAction(QIcon(CHANNEL_MENU_ICON),"Channel name", self)
		act.triggered.connect(lambda : self.menuPasteClipboard(f"{self.name}"))
		copyMenu.addAction(act)

		if self.client.hostname:
			act = QAction(QIcon(SERVER_ICON),"Server hostname", self)
			act.triggered.connect(lambda : self.menuPasteClipboard(f"{self.client.hostname}"))
			copyMenu.addAction(act)

		if self.client.network:
			if self.client.network.casefold()!=config.UNKNOWN_NETWORK_NAME.casefold():
				act = QAction(QIcon(NETWORK_MENU_ICON),"Server network", self)
				act.triggered.connect(lambda : self.menuPasteClipboard(f"{self.client.network}"))
				copyMenu.addAction(act)

		act = QAction(QIcon(SERVER_ICON),"Server information", self)
		act.triggered.connect(lambda : self.menuPasteClipboard(f"{self.client.server}:{self.client.port}"))
		copyMenu.addAction(act)

		if self.operator or self.owner or self.admin or self.halfop:

			self.userlist_menu.addSeparator()

			if self.owner:
				icon = config.ULIST_OWNER_COLOR
			elif self.admin:
				icon = config.ULIST_ADMIN_COLOR
			elif self.halfop:
				icon = config.ULIST_HALFOP_COLOR
			else:
				icon = config.ULIST_OP_COLOR

			opMenu = self.userlist_menu.addMenu(colorIcon(icon),"Channel administration")

			# Bold the channel admin menu title
			action = self.userlist_menu.actions()[-1]
			font = QFont()
			font.setBold(True)
			action.setFont(font)

			if self.operator or self.owner or self.admin:
				if user_is_op:
					act = QAction(QIcon(MINUS_ICON),f"Take operator status", self)
					act.triggered.connect(lambda : self.client.mode(self.name,False,"o",None,user_nick))
					opMenu.addAction(act)

				if not user_is_op:
					act = QAction(QIcon(PLUS_ICON),f"Give operator status", self)
					act.triggered.connect(lambda : self.client.mode(self.name,True,"o",None,user_nick))
					opMenu.addAction(act)

			if user_is_voiced:
				act = QAction(QIcon(MINUS_ICON),f"Take voiced status", self)
				act.triggered.connect(lambda : self.client.mode(self.name,False,"v",None,user_nick))
				opMenu.addAction(act)

			if not user_is_voiced:
				act = QAction(QIcon(PLUS_ICON),f"Give voiced status", self)
				act.triggered.connect(lambda : self.client.mode(self.name,True,"v",None,user_nick))
				opMenu.addAction(act)

			opMenu.addSeparator()

			act = QAction(QIcon(KICK_ICON),f"Kick \"{user_nick}\"", self)
			act.triggered.connect(lambda : self.menuKickUser(user_nick))
			opMenu.addAction(act)

			act = QAction(QIcon(BAN_ICON),f"Ban \"{user_nick}\"", self)
			act.triggered.connect(lambda : self.menuBanUser(user_nick,user_hostmask))
			opMenu.addAction(act)

			act = QAction(QIcon(CLOSE_ICON),f"Kick && Ban \"{user_nick}\"", self)
			act.triggered.connect(lambda : self.menuKickBanUser(user_nick,user_hostmask))
			opMenu.addAction(act)

		self.userlist_menu.exec_(self.userlist.mapToGlobal(position))

	def sendCTCPPing(self,user_nick):
		args = random_alphanumeric_string(8)
		self.client.pings[args] = time.time()
		self.client.ctcpMakeQuery(user_nick, [('PING', args)])

	def loadScript(self,directly_execute=False):
		options = QFileDialog.Options()
		options |= QFileDialog.DontUseNativeDialog
		fileName, _ = QFileDialog.getOpenFileName(self,"Select Script", commands.SCRIPTS_DIRECTORY, f"{APPLICATION_NAME} Script (*.merk);;All Files (*)", options=options)
		if fileName:
			if directly_execute:
				# Function was called from the server toolbar, so
				# load and execute the script directly
				f = open(fileName,"r")
				script = f.read()
				f.close()
				commands.executeScript(self.parent,self,script,fileName)
			else:
				scriptDir = pathlib.Path(commands.SCRIPTS_DIRECTORY)
				configDir = pathlib.Path(config.CONFIG_DIRECTORY)
				fileDir = pathlib.Path(os.path.dirname(fileName))

				if scriptDir.resolve() == fileDir.resolve():
					# Script is in the script directory, no need
					# to keep the path, MERK will find the file
					self.input.setText(f"{config.ISSUE_COMMAND_SYMBOL}script {os.path.basename(fileName)} ")
				elif configDir.resolve() == fileDir.resolve():
					# Script is in the config directory
					self.input.setText(f"{config.ISSUE_COMMAND_SYMBOL}script {os.path.basename(fileName)} ")
				else:
					self.input.setText(f"{config.ISSUE_COMMAND_SYMBOL}script {fileName} ")
				self.input.setFocus()
				self.input.moveCursor(QTextCursor.End)

	def executeScript(self,script,filename=None,args=[]):
		commands.executeScript(self.parent,self,script,filename,args)

	def executeGlobal(self,script,filename=None,args=[]):
		commands.executeGlobalScript(self.parent,self,script,filename,args)

	def generateStylesheet(self,obj,fore,back):
		return f"{obj}{{ background-color: {back}; color: {fore}; }}"

	def pressedStyleButton(self):
		if config.SIMPLIFIED_DIALOGS:
			x = dialog.SimpleStylerDialog(self.client,self,self.parent)
		else:
			x = dialog.StylerDialog(self.client,self,self.parent)
		if x:
			QApplication.setOverrideCursor(Qt.WaitCursor)
			self.applyStyle()
			QApplication.restoreOverrideCursor()

	def applyStyle(self,filename=None,initial_application=False):
		if not config.FORCE_DEFAULT_STYLE:
			if filename == None:
				if self.window_type==SERVER_WINDOW:
					if self.parent.dark_mode:
						self.style = styles.loadDarkStyleServer(self.client)
					else:
						self.style = styles.loadStyleServer(self.client)
				else:
					if self.parent.dark_mode:
						self.style = styles.loadDarkStyle(self.client,self.name)
					else:
						self.style = styles.loadStyle(self.client,self.name)
			else:
				s = styles.loadStyleFile(filename)
				if s:
					self.style = s
				else:
					return False
		else:
			self.style = self.default_style

		# Apply style background and forground colors
		background,foreground = styles.parseBackgroundAndForegroundColor(self.style["all"])

		self.chat.setStyleSheet(self.generateStylesheet('QTextBrowser',foreground,background))

		if not config.DO_NOT_APPLY_STYLE_TO_INPUT_WIDGET:
			self.input.setStyleSheet(self.generateStylesheet('TextInputWidget',foreground,background))
		else:
			b,f = styles.parseBackgroundAndForegroundColor(self.default_style["all"])
			self.input.setStyleSheet(self.generateStylesheet('TextInputWidget',f,b))

		if self.window_type==CHANNEL_WINDOW:
			if not config.DO_NOT_APPLY_STYLE_TO_USERLIST:
				self.userlist.setStyleSheet(self.generateStylesheet('QListWidget',foreground,background))
			else:
				b,f = styles.parseBackgroundAndForegroundColor(self.default_style["all"])
				self.userlist.setStyleSheet(self.generateStylesheet('QListWidget',f,b))
				self.buildUserlist(self.full_nicks)

		if initial_application: return
		self.rerenderChatLog()
		self.rerenderUserlist()

	def rerenderUserlist(self):
		self.buildUserColors()
		self.buildUserlist(self.users)

	def change_to_away_display(self,w):
		if config.SHOW_AWAY_STATUS_IN_USERLISTS:
			font = self.userlist.font()
			font.setBold(False)
			font.setItalic(True)

			if config.UNDERLINE_SELF_IN_USERLISTS:
				if w.text()==self.client.nickname: font.setUnderline(True)

			if config.USE_STYLE_COLOR_FOR_SELF_IN_USERLISTS:
				if w.text()==self.client.nickname:
					c = styles.parseColor(self.style["self"])
					w.setForeground(QBrush(QColor(c)))

			w.setFont(font)

		if config.SHOW_AWAY_MESSAGE_IN_NICK_TOOLTIP:
			if w.text()==self.client.nickname:
				if self.client.is_away:
					w.setToolTip(strip_color(self.client.away_msg))
			else:
				if w.text() in self.away:
					w.setToolTip(strip_color(self.away[w.text()]))
		else:
			w.setToolTip('')

	def change_to_back_display(self,w):
		font = self.userlist.font()
		font.setBold(True)
		font.setItalic(False)

		if config.UNDERLINE_SELF_IN_USERLISTS:
			if w.text()==self.client.nickname: font.setUnderline(True)

		if config.USE_STYLE_COLOR_FOR_SELF_IN_USERLISTS:
			if w.text()==self.client.nickname:
				c = styles.parseColor(self.style["self"])
				w.setForeground(QBrush(QColor(c)))

		w.setFont(font)

		w.setToolTip('')

	def got_away(self,username,message):

		p = username.split('!')
		if len(p)==2:
			nickname = p[0]
			hostmask = p[1]
		else:
			nickname = username

		self.away[nickname] = message

		self.rerenderUserlist()

	def got_back(self,username):

		p = username.split('!')
		if len(p)==2:
			nickname = p[0]
			hostmask = p[1]
		else:
			nickname = username

		if nickname in self.away:
			del self.away[nickname]

		self.rerenderUserlist()

	def is_ignored(self,nick,hostmask):

		if not config.ENABLE_IGNORE: return False

		if nick in self.hostmasks:
			for i in config.IGNORE_LIST:
				if i.casefold()==self.hostmasks[nick].casefold(): return True

		if hostmask!=None:
			for i in config.IGNORE_LIST:
				if i.casefold()==hostmask.casefold(): return True

		for i in config.IGNORE_LIST:
			if fnmatch.fnmatch(nick,f"{i}"): return True
			if hostmask!=None:
				if fnmatch.fnmatch(hostmask,f"{i}"): return True

		for i in config.IGNORE_LIST:
			if i.casefold()==nick.casefold(): return True

		return False

	def change_to_ignore_display(self,w):
		if config.SHOW_IGNORE_STATUS_IN_USERLISTS:
			font = QFont()
			font.setBold(False)
			font.setStrikeOut(True)
			w.setFont(font)

	def buildUserlist(self,users):

		if not hasattr(self,"userlist"): return

		self.users = []
		self.operator = False
		self.voiced = False
		self.owner = False
		self.admin = False
		self.halfop = False
		self.protected = False

		self.userlist.clear()

		self.user_count = 0
		self.full_nicks = users

		owners = []
		admins = []
		ops = []
		halfops = []
		voiced = []
		normal = []
		protected = []
		ignored = []

		for u in users:
			if len(u)<1: continue
			self.users.append(u)
			p = u.split("!")
			if len(p)==2:
				nickname = p[0]
				hostmask = p[1]
				self.hostmasks[self.clean_nick(nickname)] = hostmask
				raw_nickname = p[0]
			else:
				nickname = u
				hostmask = None
				raw_nickname = u

			if self.is_ignored(self.clean_nick(nickname),hostmask): ignored.append(self.clean_nick(nickname))

			self.user_count = self.user_count + 1

			if self.client.admin_symbol in nickname:
				admins.append(self.clean_nick(nickname))
				if self.clean_nick(nickname)==self.client.nickname: self.admin = True
			elif self.client.owner_symbol in nickname:
				owners.append(self.clean_nick(nickname))
				if self.clean_nick(nickname)==self.client.nickname: self.owner = True
			elif self.client.op_symbol in nickname:
				ops.append(self.clean_nick(nickname))
				if self.clean_nick(nickname)==self.client.nickname: self.operator = True
			elif self.client.halfop_symbol in nickname:
				halfops.append(self.clean_nick(nickname))
				if self.clean_nick(nickname)==self.client.nickname: self.halfop = True
			elif self.client.voice_symbol in nickname:
				voiced.append(self.clean_nick(nickname))
				if self.clean_nick(nickname)==self.client.nickname: self.voiced = True
			elif self.client.protected_symbol in nickname:
				protected.append(self.clean_nick(nickname))
				if self.clean_nick(nickname)==self.client.nickname: self.protected = True
			else:
				normal.append(nickname)

		# Update the user count display
		self.channel_users_display.setText(f"<b><small>{self.user_count}</small></b>")
		if config.SHOW_USER_COUNT_DISPLAY and config.SHOW_CHANNEL_TOPIC:
			self.channel_users_display.show()
			self.topic_spacer.show()
		else:
			self.channel_users_display.hide()
			self.topic_spacer.hide()

		# Store a list of the nicks in this channel
		self.nicks = owners + admins + halfops + ops + voiced + normal

		# Alphabetize
		owners.sort(key=str.lower)
		admins.sort(key=str.lower)
		ops.sort(key=str.lower)
		halfops.sort(key=str.lower)
		voiced.sort(key=str.lower)
		normal.sort(key=str.lower)
		protected.sort(key=str.lower)

		self.users_operator = list(ops)
		self.users_voiced = list(voiced)
		self.users_owner = list(owners)
		self.users_admin = list(admins)
		self.users_halfop = list(halfops)
		self.users_protected = list(protected)
		self.users_normal = list(normal)

		if config.PLAIN_USER_LISTS:
			if config.PLAINTEXT_COLOR_STATUS_SYMBOL:
				self.userlist.setItemDelegate(UserlistStatusSymbolDelegate({
					self.client.owner_symbol: QColor(config.ULIST_OWNER_COLOR),
					self.client.admin_symbol: QColor(config.ULIST_ADMIN_COLOR),
					self.client.halfop_symbol: QColor(config.ULIST_HALFOP_COLOR),
					self.client.op_symbol: QColor(config.ULIST_OP_COLOR),
					self.client.voice_symbol: QColor(config.ULIST_VOICE_COLOR),
					self.client.protected_symbol: QColor(config.ULIST_PROTECTED_COLOR),
				}, self.userlist))
			else:
				foreground = self.getForegroundColor()
				self.userlist.setItemDelegate(UserlistStatusSymbolDelegate({
					self.client.owner_symbol: QColor(foreground),
					self.client.admin_symbol: QColor(foreground),
					self.client.halfop_symbol: QColor(foreground),
					self.client.op_symbol: QColor(foreground),
					self.client.voice_symbol: QColor(foreground),
					self.client.protected_symbol: QColor(foreground),
				}, self.userlist))
		else:
			self.userlist.setItemDelegate(self._default_userlist_delegate)

		# Add owners
		for u in owners:
			ui = QListWidgetItem()
			if config.PLAIN_USER_LISTS:
				ui.setText(f'{self.client.owner_symbol} {u}')
			else:
				ui.setIcon(colorIcon(config.ULIST_OWNER_COLOR))
				ui.setText(u)

				if u in self.client.bots and config.SHOW_BOTS_IN_USERLISTS:
					ui.setIcon(colorBotIcon(config.ULIST_OWNER_COLOR))

			if config.USERLIST_ITEMS_NON_SELECTABLE:
				ui.setFlags(ui.flags() & ~Qt.ItemIsSelectable)

			if u in self.hostmasks:
				h = self.hostmasks[u]
			else:
				h = None

			if u!=self.client.nickname:
				if config.SHOW_COLORS_IN_USERLISTS:
					c = self.getNicknameColor(u,h)
					if c!=None: ui.setForeground(QBrush(QColor(c)))
				
			self.change_to_back_display(ui)

			if u==self.client.nickname:
				if self.client.is_away:
					self.change_to_away_display(ui)

			if u in self.away:
				self.change_to_away_display(ui)

			if u in ignored: self.change_to_ignore_display(ui)

			self.userlist.addItem(ui)

		# Add admins
		for u in admins:
			ui = QListWidgetItem()
			if config.PLAIN_USER_LISTS:
				ui.setText(f'{self.client.admin_symbol} {u}')
			else:
				ui.setIcon(colorIcon(config.ULIST_ADMIN_COLOR))
				ui.setText(u)

				if u in self.client.bots and config.SHOW_BOTS_IN_USERLISTS:
					ui.setIcon(colorBotIcon(config.ULIST_ADMIN_COLOR))

			if config.USERLIST_ITEMS_NON_SELECTABLE:
				ui.setFlags(ui.flags() & ~Qt.ItemIsSelectable)

			if u in self.hostmasks:
				h = self.hostmasks[u]
			else:
				h = None
			
			if u!=self.client.nickname:
				if config.SHOW_COLORS_IN_USERLISTS:
					c = self.getNicknameColor(u,h)
					if c!=None: ui.setForeground(QBrush(QColor(c)))

			self.change_to_back_display(ui)

			if u==self.client.nickname:
				if self.client.is_away:
					self.change_to_away_display(ui)

			if u in self.away:
				self.change_to_away_display(ui)

			if u in ignored: self.change_to_ignore_display(ui)

			self.userlist.addItem(ui)

		# Add halfops
		for u in halfops:
			ui = QListWidgetItem()
			if config.PLAIN_USER_LISTS:
				ui.setText(f'{self.client.halfop_symbol} {u}')
			else:
				ui.setIcon(colorIcon(config.ULIST_HALFOP_COLOR))
				ui.setText(u)

				if u in self.client.bots and config.SHOW_BOTS_IN_USERLISTS:
					ui.setIcon(colorBotIcon(config.ULIST_HALFOP_COLOR))

			if config.USERLIST_ITEMS_NON_SELECTABLE:
				ui.setFlags(ui.flags() & ~Qt.ItemIsSelectable)

			if u in self.hostmasks:
				h = self.hostmasks[u]
			else:
				h = None

			if u!=self.client.nickname:
				if config.SHOW_COLORS_IN_USERLISTS:
					c = self.getNicknameColor(u,h)
					if c!=None: ui.setForeground(QBrush(QColor(c)))
				
			self.change_to_back_display(ui)

			if u==self.client.nickname:
				if self.client.is_away:
					self.change_to_away_display(ui)

			if u in self.away:
				self.change_to_away_display(ui)

			if u in ignored: self.change_to_ignore_display(ui)

			self.userlist.addItem(ui)

		# Add ops
		for u in ops:
			ui = QListWidgetItem()
			if config.PLAIN_USER_LISTS:
				ui.setText(f'{self.client.op_symbol} {u}')
			else:
				ui.setIcon(colorIcon(config.ULIST_OP_COLOR))
				ui.setText(u)

				if u in self.client.bots and config.SHOW_BOTS_IN_USERLISTS:
					ui.setIcon(colorBotIcon(config.ULIST_OP_COLOR))

			if config.USERLIST_ITEMS_NON_SELECTABLE:
				ui.setFlags(ui.flags() & ~Qt.ItemIsSelectable)

			if u in self.hostmasks:
				h = self.hostmasks[u]
			else:
				h = None

			if u!=self.client.nickname:
				if config.SHOW_COLORS_IN_USERLISTS:
					c = self.getNicknameColor(u,h)
					if c!=None: ui.setForeground(QBrush(QColor(c)))
				
			self.change_to_back_display(ui)

			if u==self.client.nickname:
				if self.client.is_away:
					self.change_to_away_display(ui)

			if u in self.away:
				self.change_to_away_display(ui)

			if u in ignored: self.change_to_ignore_display(ui)

			self.userlist.addItem(ui)

		# Add voiced
		for u in voiced:
			ui = QListWidgetItem()
			if config.PLAIN_USER_LISTS:
				ui.setText(f'{self.client.voice_symbol} {u}')
			else:
				ui.setIcon(colorIcon(config.ULIST_VOICE_COLOR))
				ui.setText(u)

				if u in self.client.bots and config.SHOW_BOTS_IN_USERLISTS:
					ui.setIcon(colorBotIcon(config.ULIST_VOICE_COLOR))

			if config.USERLIST_ITEMS_NON_SELECTABLE:
				ui.setFlags(ui.flags() & ~Qt.ItemIsSelectable)

			if u in self.hostmasks:
				h = self.hostmasks[u]
			else:
				h = None

			if u!=self.client.nickname:
				if config.SHOW_COLORS_IN_USERLISTS:
					c = self.getNicknameColor(u,h)
					if c!=None: ui.setForeground(QBrush(QColor(c)))
				
			self.change_to_back_display(ui)

			if u==self.client.nickname:
				if self.client.is_away:
					self.change_to_away_display(ui)

			if u in self.away:
				self.change_to_away_display(ui)

			if u in ignored: self.change_to_ignore_display(ui)

			self.userlist.addItem(ui)

		# Add protected
		for u in protected:
			ui = QListWidgetItem()
			if config.PLAIN_USER_LISTS:
				ui.setText(f'{self.client.protected_symbol} {u}')
			else:
				ui.setIcon(colorIcon(config.ULIST_PROTECTED_COLOR))
				ui.setText(u)

				if u in self.client.bots and config.SHOW_BOTS_IN_USERLISTS:
					ui.setIcon(colorBotIcon(config.ULIST_PROTECTED_COLOR))

			if config.USERLIST_ITEMS_NON_SELECTABLE:
				ui.setFlags(ui.flags() & ~Qt.ItemIsSelectable)

			if u in self.hostmasks:
				h = self.hostmasks[u]
			else:
				h = None

			if u!=self.client.nickname:
				if config.SHOW_COLORS_IN_USERLISTS:
					c = self.getNicknameColor(u,h)
					if c!=None: ui.setForeground(QBrush(QColor(c)))

			self.change_to_back_display(ui)

			if u==self.client.nickname:
				if self.client.is_away:
					self.change_to_away_display(ui)

			if u in self.away:
				self.change_to_away_display(ui)

			if u in ignored: self.change_to_ignore_display(ui)

			self.userlist.addItem(ui)

		# Add normal
		for u in normal:
			ui = QListWidgetItem()
			if config.PLAIN_USER_LISTS:
				if config.SPACE_USERLIST_NICKS:
					ui.setText(f'  {u}')
				else:
					ui.setText(f'{u}')
			else:
				if config.SPACE_USERLIST_NICKS:
					ui.setIcon(nocolorIcon())
				ui.setText(u)

				if u in self.client.bots and config.SHOW_BOTS_IN_USERLISTS:
					if not config.DO_NOT_APPLY_STYLE_TO_USERLIST:
						is_light = test_if_background_is_light(self.style["all"])
					else:
						is_light = test_if_background_is_light(self.default_style["all"])
					if is_light:
						ui.setIcon(nocolorDarkBotIcon())
					else:
						ui.setIcon(nocolorLightBotIcon())

			if config.USERLIST_ITEMS_NON_SELECTABLE:
				ui.setFlags(ui.flags() & ~Qt.ItemIsSelectable)

			if u in self.hostmasks:
				h = self.hostmasks[u]
			else:
				h = None

			if u!=self.client.nickname:
				if config.SHOW_COLORS_IN_USERLISTS:
					c = self.getNicknameColor(u,h)
					if c!=None: ui.setForeground(QBrush(QColor(c)))
			
			self.change_to_back_display(ui)

			if u==self.client.nickname:
				if self.client.is_away:
					self.change_to_away_display(ui)

			if u in self.away:
				self.change_to_away_display(ui)

			if u in ignored: self.change_to_ignore_display(ui)

			self.userlist.addItem(ui)

		self.userlist.update()

		self.op_icon.hide()
		self.voice_icon.hide()
		self.owner_icon.hide()
		self.admin_icon.hide()
		self.halfop_icon.hide()
		self.protected_icon.hide()

		if config.SHOW_USER_INFO_ON_CHAT_WINDOWS:
			need_spacer = True
			if self.operator:
				self.op_icon.show()
			if self.voiced:
				self.voice_icon.show()
			if self.owner:
				self.owner_icon.show()
			if self.admin:
				self.admin_icon.show()
			if self.halfop:
				self.halfop_icon.show()
			if self.protected:
				self.protected_icon.show()

			if need_spacer:
				self.name_spacer.show()
			else:
				self.name_spacer.hide()

	def disconnect(self,custom_message=None,do_not_ask=False):

		if custom_message!=None:
			if type(custom_message)!= type(''): custom_message = None

		if do_not_ask:
			do_disconnect = True
		else:
			do_disconnect = self.parent.askDisconnect(self.client)

		if do_disconnect:

			# Hide all windows associated with this disconnection
			for window in self.parent.MDI.subWindowList():
				c = window.widget()
				if hasattr(c,"client"):
					if c.client==self.client:
						window.hide()

			if self.client.registered==False:
				self.parent.quitting[self.client.client_id] = 0
				self.client.quit()
				self.parent.hideServerWindow(self.client)
			else:
				self.parent.quitting[self.client.client_id] = 0
				if custom_message==None:
					msg = config.DEFAULT_QUIT_MESSAGE
				else:
					msg = custom_message
				if config.INTERPOLATE_ALIASES_INTO_QUIT_MESSAGE:
					commands.buildTemporaryAliases(self.parent,self)
					msg = commands.interpolateAliases(msg,self)
				if config.ENABLE_MARKDOWN_MARKUP and self.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and self.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and self.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and self.use_asciimoji: msg = asciimojize(msg)
				self.client.quit(msg)

			self.parent.buildWindowbar()

	def changeNick(self):
		newnick = dialog.NewNickDialog(self.client.nickname,self)
		if newnick:
			self.client.setNick(newnick)

	def changeAway(self):
		if self.client.is_away:
			self.away_button.setToolTip("Set status to \"away\"")
			self.away_button.setIcon(QIcon(GO_AWAY_ICON))
			self.client.back()
		else:
			if config.PROMPT_FOR_AWAY_MESSAGE:
				msg = dialog.AwayDialog(self)
				if msg:
					self.away_button.setToolTip("Set status to \"back\"")
					self.away_button.setIcon(QIcon(GO_BACK_ICON))
					if config.INTERPOLATE_ALIASES_INTO_AWAY_MESSAGE:
						commands.buildTemporaryAliases(self.parent,self)
						msg = commands.interpolateAliases(msg,self)
						commands.TEMPORARY_ALIAS = {}
					if config.ENABLE_MARKDOWN_MARKUP and self.use_markdown: msg = markdown_to_irc(msg)
					if config.ENABLE_IRC_COLOR_MARKUP and self.use_color: msg = inject_irc_colors(msg)
					if config.ENABLE_EMOJI_SHORTCODES and self.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
					if config.ENABLE_ASCIIMOJI_SHORTCODES and self.use_asciimoji: msg = asciimojize(msg)
					self.client.away(msg)
					self.client.away_msg = msg
			else:
				self.away_button.setToolTip("Set status to \"back\"")
				self.away_button.setIcon(QIcon(GO_BACK_ICON))
				msg = config.DEFAULT_AWAY_MESSAGE
				if len(msg.strip())==0: msg = DEFAULT_NO_AWAY_MESSAGE
				if config.INTERPOLATE_ALIASES_INTO_AWAY_MESSAGE:
					commands.buildTemporaryAliases(self.parent,self)
					msg = commands.interpolateAliases(msg,self)
					commands.TEMPORARY_ALIAS = {}
				if config.ENABLE_MARKDOWN_MARKUP and self.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and self.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and self.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and self.use_asciimoji: msg = asciimojize(msg)
				self.client.away(msg)
				self.client.away_msg = msg

	def joinChannel(self):
		channel_info = dialog.JoinChannelDialog(self)
		if channel_info:
			if channel_info[0][:1]=='#' or channel_info[0][:1]=='&' or channel_info[0][:1]=='!' or channel_info[0][:1]=='+':
				self.client.join(channel_info[0],channel_info[1])
			else:
				self.client.join('#'+channel_info[0],channel_info[1])

	def refreshNickDisplay(self,old_nickname=None):
		if config.SHOW_AWAY_STATUS_IN_NICK_DISPLAY:
			if self.client.is_away:
				if config.SHOW_AWAY_NICKNAME_IN_ITALICS:
					self.nick_display.setText(f"<i>{self.client.nickname}&nbsp;</i>")
				else:
					self.nick_display.setText(f"{self.client.nickname} ")
				if config.SHOW_AWAY_MESSAGE_IN_NICK_DISPLAY_TOOLTIP:
					self.nick_display.setToolTip(f"{strip_color(self.client.away_msg)}")
				else:
					self.nick_display.setToolTip("")
			else:
				self.nick_display.setText(f"<b>{self.client.nickname}&nbsp;</b>")
				self.nick_display.setToolTip("")
		else:
			self.nick_display.setText(f"<b>{self.client.nickname}&nbsp;</b>")
			self.nick_display.setToolTip("")

		if hasattr(self,"userlist") and old_nickname!=None:
			for row in range(self.userlist.count()):
				item = self.userlist.item(row)
				if item.text()==old_nickname: item.setText(self.client.nickname)


	def writeText(self,message,write_to_log=True):

		self.highlighted_words = config.HIGHLIGHTED_WORDS

		if self.client.client_id in self.parent.quitting: return

		if config.PRINT_SCRIPT_ERRORS_TO_STDOUT:
			if message.type==ERROR_MESSAGE:
				if "error on line" in message.contents.casefold():
					sys.stdout.write(f"{message.contents}\n")

		try:
			if type(message)==type(str()):
				self.chat.append(message)
			else:

				do_render = True
				if message.sender!='':
					p = message.sender.split("!")
					if len(p)==2:
						nickname = p[0].casefold()
						hostmask = p[1].casefold()
					else:
						nickname = message.sender.casefold()
						hostmask = None
				
					if self.is_ignored(nickname,hostmask):
						if not config.LOG_IGNORED_USERS: write_to_log = False
						do_render = False

				# Bugfix for "blank" messages
				do_add_to_log = True
				if message.contents.strip()=="":
					if message.type==CHAT_MESSAGE or message.type==SELF_MESSAGE or message.type==NOTICE_MESSAGE or message.type==PRIVATE_MESSAGE:
						do_render = False
						do_add_to_log = False
						write_to_log = False

				# Save entered text to the current log
				if do_add_to_log: self.log.append(message)

				# Trim the log to the maximum display length
				if len(self.log)>config.MAXIMUM_LOADED_LOG_SIZE:
					while len(self.log)>config.MAXIMUM_LOADED_LOG_SIZE:
						self.log.pop(0)

				# Save entered text to the new log for saving
				if write_to_log: self.new_log.append(message)

				if self.window_type==CHANNEL_WINDOW:

					channel_name = self.encodeChannel()

					if message.type==SYSTEM_MESSAGE and " joined " in message.contents and message.system==True:
						do_render = config.SHOW_CHANNEL_JOIN_MESSAGES

						if channel_name in config.CHANNEL_FILTERS:
							if 'j' in config.CHANNEL_FILTERS[channel_name]: do_render = False

					if message.type==SYSTEM_MESSAGE and " left " in message.contents and message.system==True:
						do_render = config.SHOW_CHANNEL_PART_MESSAGES

						if channel_name in config.CHANNEL_FILTERS:
							if 'p' in config.CHANNEL_FILTERS[channel_name]: do_render = False

					if message.type==SYSTEM_MESSAGE and "has quit IRC" in message.contents and message.system==True:
						do_render = config.SHOW_CHANNEL_QUIT_MESSAGES

						if channel_name in config.CHANNEL_FILTERS:
							if 'q' in config.CHANNEL_FILTERS[channel_name]: do_render = False

					if message.type==SYSTEM_MESSAGE and " set mode " in message.contents and message.system==True:
						do_render = config.SHOW_CHANNEL_MODE_CHANGE_MESSAGES

						if channel_name in config.CHANNEL_FILTERS:
							if 'm' in config.CHANNEL_FILTERS[channel_name]: do_render = False

					if message.type==SYSTEM_MESSAGE and " is now known as " in message.contents and message.system==True:
						do_render = config.SHOW_CHANNEL_NICK_MESSAGES

						if channel_name in config.CHANNEL_FILTERS:
							if 'n' in config.CHANNEL_FILTERS[channel_name]: do_render = False

					if message.type==SYSTEM_MESSAGE and " has changed the topic " in message.contents and message.system==True:
						do_render = config.SHOW_CHANNEL_TOPIC_MESSAGES

						if channel_name in config.CHANNEL_FILTERS:
							if 't' in config.CHANNEL_FILTERS[channel_name]: do_render = False

				if do_render:
					t = render.render_message(message,self.style,self.client,config.STRIP_NICKNAME_PADDING_FROM_DISPLAY,self.user_colors,self.non_colored_nicks,self.highlighted_words)
					self.chat.append(t)

			self.moveChatToBottom(config.ALWAYS_SCROLL_TO_BOTTOM)
		except:
			pass

	def closeEvent(self, event):

		save_logs = True

		if self.window_type==CHANNEL_WINDOW:
			if config.SAVE_CHANNEL_LOGS:
				save_logs=True
			else:
				save_logs=False

		if self.window_type==PRIVATE_WINDOW:
			if config.SAVE_PRIVATE_LOGS:
				save_logs=True
			else:
				save_logs=False

		# Save logs
		if self.window_type==CHANNEL_WINDOW or self.window_type==PRIVATE_WINDOW:
			if save_logs:
				if len(self.new_log)>0 and self.doing_automated_save==False:
					logs.saveLog(self.client.network,self.name,self.new_log,logs.LOG_DIRECTORY)

		# If this is a channel window, sent a part command
		if self.window_type==CHANNEL_WINDOW:

			# Only send a part if we weren't kicked from
			# the channel
			send_part = True
			if self.name in self.parent.recently_kicked:
				send_part = False
				self.parent.recently_kicked.remove(self.name)

			if send_part:
				if self.part_message==None:
					msg = config.DEFAULT_QUIT_MESSAGE
					if config.INTERPOLATE_ALIASES_INTO_QUIT_MESSAGE:
						commands.buildTemporaryAliases(self.parent,self)
						msg = commands.interpolateAliases(msg,self)
						commands.TEMPORARY_ALIAS = {}
					if config.ENABLE_MARKDOWN_MARKUP and self.use_markdown: msg = markdown_to_irc(msg)
					if config.ENABLE_IRC_COLOR_MARKUP and self.use_color: msg = inject_irc_colors(msg)
					if config.ENABLE_EMOJI_SHORTCODES and self.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
					if config.ENABLE_ASCIIMOJI_SHORTCODES and self.use_asciimoji: msg = asciimojize(msg)
				else:
					msg = self.part_message
					if config.INTERPOLATE_ALIASES_INTO_QUIT_MESSAGE:
						commands.buildTemporaryAliases(self.parent,self)
						msg = commands.interpolateAliases(msg,self)
						commands.TEMPORARY_ALIAS = {}
					if config.ENABLE_MARKDOWN_MARKUP and self.use_markdown: msg = markdown_to_irc(msg)
					if config.ENABLE_IRC_COLOR_MARKUP and self.use_color: msg = inject_irc_colors(msg)
					if config.ENABLE_EMOJI_SHORTCODES and self.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
					if config.ENABLE_ASCIIMOJI_SHORTCODES and self.use_asciimoji: msg = asciimojize(msg)
				self.client.leave(self.name,msg)

		if self.force_close:
			# Let the parent know that this subwindow
			# has been closed by the user
			self.parent.closeSubWindow(self.subwindow_id)

			event.accept()
			self.close()
			return

		if self.client.client_id in self.parent.quitting:
			if self.window_type==SERVER_WINDOW:
				self.parent.closeSubWindow(self.subwindow_id)
				event.accept()
				self.close()
				return

		# Server windows are never closed unless
		# the server has been disconnected; they
		# are only hidden
		if self.window_type==SERVER_WINDOW:
			if config.CLOSING_SERVER_WINDOW_DISCONNECTS:
				self.disconnect()
				event.ignore()
				self.parent.MDI.activateNextSubWindow()
			else:
				event.ignore()
				self.parent.hideSubWindow(self.subwindow_id)
				self.parent.MDI.activateNextSubWindow()
			return

		# Let the parent know that this subwindow
		# has been closed by the user
		self.parent.closeSubWindow(self.subwindow_id)

		event.accept()
		self.close()

	def newLogInterval(self):
		self.dosave.stop()
		self.dosave.start(config.LOG_SAVE_INTERVAL)

	def saveLogs(self):
		if config.DO_INTERMITTENT_LOG_SAVES:
			save_logs = True

			if self.window_type==CHANNEL_WINDOW:
				if config.SAVE_CHANNEL_LOGS:
					save_logs=True
				else:
					save_logs=False

			if self.window_type==PRIVATE_WINDOW:
				if config.SAVE_PRIVATE_LOGS:
					save_logs=True
				else:
					save_logs=False

			# Save logs
			if self.window_type==CHANNEL_WINDOW or self.window_type==PRIVATE_WINDOW:
				if save_logs:
					self.doing_automated_save = True
					if len(self.new_log)>0:
						logs.saveLog(self.client.network,self.name,self.new_log,logs.LOG_DIRECTORY)
						self.new_log = []
					self.doing_automated_save = False
					
		if hasattr(self,"dosave"):
			self.dosave.stop()
			self.dosave.start(config.LOG_SAVE_INTERVAL)

	def menuSaveLogs(self):
		if self.window_type==CHANNEL_WINDOW or self.window_type==PRIVATE_WINDOW:
			if len(self.new_log)>0:
				logs.saveLog(self.client.network,self.name,self.new_log,logs.LOG_DIRECTORY)
				self.new_log = []
			self.input.setFocus()

	def menuSetLanguage(self,language):
		self.changeSpellcheckLanguage(language)
		self.buildInputOptionsMenu()
		self.input.setFocus()

	def linkClicked(self,url):
		if url.host():
			# It's an internet link, so open it
			# in the default browser
			sb = self.chat.verticalScrollBar()
			og_value = sb.value()

			QDesktopServices.openUrl(url)
			self.chat.setSource(QUrl())
			sb.setValue(og_value)
		else:
			# It's a link to a channel, so
			# join the channel, or navigate to it
			sb = self.chat.verticalScrollBar()
			og_value = sb.value()
			
			chan = url.toString()

			# Channel links
			if chan[:1]=='#' or chan[:1]=='&' or chan[:1]=='!' or chan[:1]=='+':
				found = False
				for w in self.parent.getAllSubChannelWindows(self.client):
					if w.widget().name==chan:
						found = True
						if not w.isVisible(): w.show()
						w.widget().input.setFocus()

				if not found: self.client.join(chan)
			else:
				found = False
				for w in self.parent.getAllPrivateWindows(self.client):
					if w.widget().name==chan:
						found = True
						if not w.isVisible(): w.show()
						w.widget().input.setFocus()

				if not found:
					w = self.parent.newPrivateWindow(chan,self.client)
					self.parent.showSubWindow(w)


			self.chat.setSource(QUrl())
			sb.setValue(og_value)
	

	def handleUserInput(self):
		user_input = self.input.text()
		self.input.setText('')

		# Discard empty input
		if len(user_input.strip())==0: return

		# ================================
		# BEGIN COMMAND HISTORY MANAGEMENT
		# ================================

		if config.ENABLE_COMMAND_INPUT_HISTORY:
			# Remove blank entries from history
			clean = []
			for c in self.history_buffer:
				if len(c.strip())==0: continue
				clean.append(c)
			self.history_buffer = clean

			# Insert current input into the history,
			# right at the beginning
			self.history_buffer.insert(0,user_input)

			# If history is larger than it's supposed to be,
			# remove the last entry
			if len(self.history_buffer)>config.COMMAND_HISTORY_LENGTH:
				self.history_buffer.pop()

			# "Zero" the history buffer pointer
			self.history_buffer_pointer = -1

			# Add a blank entry to the history;
			# this represents (to the user) the current
			# "blank" input
			self.history_buffer.append('')

			# Remove consecutive repeated commands
			self.history_buffer = [self.history_buffer[i] for i in range(len(self.history_buffer)) if (i==0) or self.history_buffer[i] != self.history_buffer[i-1]]

		# ==============================
		# END COMMAND HISTORY MANAGEMENT
		# ==============================

		# Plugin input event
		retval = plugins.input_call(self.parent,self,user_input)
		if retval!=None: user_input = f"{retval}"

		# Interpolate aliases
		if config.INTERPOLATE_ALIASES_INTO_INPUT==True:
			commands.buildTemporaryAliases(self.parent,self)
			user_input = commands.interpolateAliases(user_input,self)

		# Pass the input (and window) to the parent
		# to process input
		if self.window_type!=SERVER_WINDOW:
			self.parent.handleUserInput(self,user_input)
		else:
			self.parent.handleConsoleInput(self,user_input)

		self.too_long_icon.hide()

		# Move chat display to the bottom
		self.moveChatToBottom(True)

	def handleHotkeyCommand(self,text):
		if self.window_type!=SERVER_WINDOW:
			self.parent.handleUserInputHotkey(self,text)
		else:
			self.parent.handleConsoleInputHotkey(self,text)

	def injectInput(self,cmd):
		if self.window_type!=SERVER_WINDOW:
			self.parent.handleUserInput(self,cmd)
		else:
			self.parent.handleConsoleInput(self,cmd)

	def changeSpellcheckLanguage(self,lang):
		# Set the new language
		self.language = lang
		self.input.changeLanguage(lang)

		# Rewrite whatever is in the input widget
		# so that it's spellchecked
		self.resetInput()

	def resetInput(self):
		cursor = self.input.textCursor()
		pos = cursor.position()
		user_input = self.input.text()
		self.input.setText('')
		self.input.setText(user_input)
		self.input.moveCursor(pos)

	def handleTopicInput(self):
		entered_topic = self.topic.text()

		commands.buildTemporaryAliases(self.parent,self)
		entered_topic = commands.interpolateAliases(entered_topic,self)
		commands.TEMPORARY_ALIAS = {}

		entered_topic = asciimojize(entered_topic)
		entered_topic = markdown_to_irc(entered_topic)
		entered_topic = inject_irc_colors(entered_topic)
		entered_topic = emojize(entered_topic,config.EMOJI_LANGUAGE)

		self.client.topic(self.name,entered_topic)
		self.input.setFocus()

	def setTopic(self,topic):

		if not hasattr(self,"topic"): return

		self.channel_topic = topic
		
		self.topic.setText(topic)

		w = self.parent.getSubWindow(self.name,self.client)
		a = self.parent.MDI.activeSubWindow()
		if w==a:
			self.parent.merk_subWindowActivated(w)

	def resetTopic(self):
		topic = self.channel_topic

		self.topic.setText(topic)

	def handleUserlistDoubleClick(self,item):
		if not config.DOUBLECLICK_TO_OPEN_PRIVATE_CHAT: return
		item.setSelected(False)
		user = item.text()
		user = self.clean_nick(user)

		if user!=self.client.nickname:
			self.parent.openPrivate(self.client,user)

	def keyPressDown(self):
		if config.ENABLE_COMMAND_INPUT_HISTORY:
			if len(self.history_buffer) <= 1: return
			self.history_buffer_pointer = self.history_buffer_pointer - 1
			if self.history_buffer_pointer < 0:
				self.history_buffer_pointer = len(self.history_buffer) - 1
			self.input.setText(self.history_buffer[self.history_buffer_pointer])
			self.input.moveCursor(QTextCursor.End)

	def keyPressUp(self):
		if config.ENABLE_COMMAND_INPUT_HISTORY:
			if len(self.history_buffer) <= 1: return
			self.history_buffer_pointer = self.history_buffer_pointer + 1
			if len(self.history_buffer) - 1 < self.history_buffer_pointer:
				self.history_buffer_pointer = 0
			self.input.setText(self.history_buffer[self.history_buffer_pointer])
			self.input.moveCursor(QTextCursor.End)

	def moveChatToTop(self):
		self.chat.moveCursor(QTextCursor.Start)
		self.chat.ensureCursorVisible()
		sb = self.chat.verticalScrollBar()
		sb.setValue(sb.minimum())

	def moveChatToBottom(self,force=False):

		if force:
			sb = self.chat.verticalScrollBar()
			sb.setValue(sb.maximum())
			self.chat.ensureCursorVisible()
			self.chat.moveCursor(QTextCursor.End)

		fm = QFontMetrics(self.chat.font())
		fheight = fm.height() * 1.5
		sb = self.chat.verticalScrollBar()
		is_at_bottom = False
		if sb.value()>=sb.maximum()-fheight: is_at_bottom = True

		if is_at_bottom:
			sb.setValue(sb.maximum())
			self.chat.ensureCursorVisible()
			self.chat.moveCursor(QTextCursor.End)

	def changeEvent(self, event):
		if event.type() == QEvent.WindowStateChange:
			if event.oldState() and Qt.WindowMinimized:
				# Minimized

				# Make sure the topic displays correctly
				if hasattr(self,"topic"): self.topic.refresh()

			elif event.oldState() == Qt.WindowNoState or self.windowState() == Qt.WindowMaximized:
				# Maximized

				# Make sure the topic displays correctly
				if hasattr(self,"topic"): self.topic.refresh()

		# Make sure that the userlist is never set to be big enough that you can't
		# see the chat widget
		if config.SHOW_USERLIST and hasattr(self,"userlist"):
			if self.userlist_width!=self.initial_userlist_width:
				if self.userlist_width>self.width()*MAXIMUM_USERLIST_PERCENTAGE: self.userlist_width = int(self.width()*MAXIMUM_USERLIST_PERCENTAGE)
				chat_width = self.width() - self.userlist_width - (CHAT_WINDOW_WIDGET_SPACING * 3)
				self.userlist.resize(self.userlist_width,self.userlist.height())
				self.chat.resize(chat_width,self.chat.height())
				self.userlist.move(chat_width + 3,self.userlist.y())
				if config.SHOW_USERLIST_ON_LEFT:
					self.horizontalSplitter.setSizes([self.userlist.width(), self.chat.width()])
				else:
					self.horizontalSplitter.setSizes([self.chat.width(), self.userlist.width()])

	def splitterResize(self,position,index):
		# Save the width of the userlist for the resize event
		self.userlist_width = self.userlist.width()

		# Make sure that the userlist is never set to be big enough that you can't
		# see the chat widget
		if self.userlist_width>self.width()*MAXIMUM_USERLIST_PERCENTAGE:
			self.userlist_width = int(self.width()*MAXIMUM_USERLIST_PERCENTAGE)
			chat_width = self.width() - self.userlist_width - (CHAT_WINDOW_WIDGET_SPACING * 3)
			self.userlist.resize(self.userlist_width,self.userlist.height())
			self.chat.resize(chat_width,self.chat.height())
			self.userlist.move(chat_width + 3,self.userlist.y())
			if config.SHOW_USERLIST_ON_LEFT:
				self.horizontalSplitter.setSizes([self.userlist.width(), self.chat.width()])
			else:
				self.horizontalSplitter.setSizes([self.chat.width(), self.userlist.width()])

		# Save the userlist width
		if self.userlist_width!=self.initial_userlist_width and config.LOAD_AND_SAVE_USERLIST_WIDTH:
			self.__save_userlist_width = QTimer()
			self.__save_userlist_width.timeout.connect(self.save_userlist_width)
			self.__save_userlist_width.start(USERLIST_SAVE_PAUSE)

		# Move the chat display to the bottom
		self.moveChatToBottom(True)

	def save_userlist_width(self):
		if not hasattr(self,"userlist"): return
		if not config.LOAD_AND_SAVE_USERLIST_WIDTH: return

		if self.userlist_width!=self.initial_userlist_width:
			# Save the userlist width to the config file
			if self.client.network in config.CHANNEL_USERLIST_WIDTHS:
				config.CHANNEL_USERLIST_WIDTHS[self.client.network][self.name] = self.userlist_width
			else:
				config.CHANNEL_USERLIST_WIDTHS[self.client.network] = {}
				config.CHANNEL_USERLIST_WIDTHS[self.client.network][self.name] = self.userlist_width
			self.save_config()

		# Delete the timer
		if hasattr(self,"__save_userlist_width"):
			self.__save_userlist_width.stop()
			del self.__save_userlist_width

	def resizeScroll(self):
		# Scroll the chat display down to the bottom
		self.moveChatToBottom(True)
		# Delete the timer
		del self.__resize_timer

	def resizeEvent(self, event):

		if config.SCROLL_CHAT_TO_BOTTOM_ON_RESIZE:
			# Set (or reset, if the resize is still on-going)
			# a timer, so that 100 milliseconds after the resize
			# is complete, the chat display is scrolled to the
			# bottom. Calling the scroll function every time
			# the resize event is triggered works, but it
			# slows the app down and makes it "jitter". This
			# speeds it up quite a bit.
			self.__resize_timer = QTimer()
			self.__resize_timer.timeout.connect(self.resizeScroll)
			self.__resize_timer.start(PAUSE_FOR_SCROLL_ON_RESIZE_EVENT)

		if self.window_type==CHANNEL_WINDOW:

			# Make sure the topic displays correctly
			self.topic.refresh()
	   
			# QSplitter dynamically changes widget sizes on a resize
			# event; this makes the userlist widget get wider or less wide
			# depending on the new widget size. This code makes sure that
			# the userlist maintains the same width during resize events

			# Calculate the width of the chat display widget
			chat_width = self.width() - self.userlist_width - (CHAT_WINDOW_WIDGET_SPACING * 3)

			# Make sure that the userlist is never set to be big enough that you can't
			# see the chat widget
			if self.userlist_width>self.width()*MAXIMUM_USERLIST_PERCENTAGE: self.userlist_width = int(self.width()*MAXIMUM_USERLIST_PERCENTAGE)

			# Resize the userlist widget with the width value saved in
			# the splitter resize event
			self.userlist.resize(self.userlist_width,self.userlist.height())

			# Resize the chat display to compensate for the changed
			# userlist size
			self.chat.resize(chat_width,self.chat.height())

			# Move the userlist so it's along side the chat display
			self.userlist.move(chat_width + 3,self.userlist.y())

			# Move the QSplitter handle to match the new widget sizes
			if config.SHOW_USERLIST_ON_LEFT:
				self.horizontalSplitter.setSizes([self.userlist.width(), self.chat.width()])
			else:
				self.horizontalSplitter.setSizes([self.chat.width(), self.userlist.width()])

			if not config.SHOW_USERLIST:
				self.userlist.hide()

		return super(Window, self).resizeEvent(event)

	def showHideUserlist(self):
		if config.SHOW_USERLIST:
			self.userlist.show()
		else:
			self.userlist.hide()
		self.moveChatToBottom(True)

	def swapUserlist(self):
		self.userlist.setParent(None)
		self.chat.setParent(None)
		if config.SHOW_USERLIST_ON_LEFT:
			self.horizontalSplitter.addWidget(self.userlist)
			self.horizontalSplitter.addWidget(self.chat)
		else:
			self.horizontalSplitter.addWidget(self.chat)
			self.horizontalSplitter.addWidget(self.userlist)

		# Calculate the width of the chat display widget
		chat_width = self.width() - self.userlist_width - (CHAT_WINDOW_WIDGET_SPACING * 3)

		# Resize the userlist widget with the width value saved in
		# the splitter resize event
		self.userlist.resize(self.userlist_width,self.userlist.height())

		# Resize the chat display to compensate for the changed
		# userlist size
		self.chat.resize(chat_width,self.chat.height())

		# Move the userlist so it's along side the chat display
		self.userlist.move(chat_width + 3,self.userlist.y())

		# Move the QSplitter handle to match the new widget sizes
		if config.SHOW_USERLIST_ON_LEFT:
			self.horizontalSplitter.setSizes([self.userlist.width(), self.chat.width()])
		else:
			self.horizontalSplitter.setSizes([self.chat.width(), self.userlist.width()])

		self.moveChatToBottom(True)

def buildServerSettingsMenu(self,client):

	supports = client.supports # list
	maxchannels = client.maxchannels
	channellen = client.channellen
	topiclen = client.topiclen
	kicklen = client.kicklen
	awaylen = client.awaylen
	maxtargets = client.maxtargets
	modes = client.modes
	chanmodes = client.chanmodes #list
	prefix = client.prefix # list
	cmds = client.cmds # list
	casemapping = client.casemapping
	maxmodes = client.maxmodes
	ircv3 = client.ircv3 # list
	nicklen = client.nicklen
	ackmodules = client.acknowledged_cap # list
	reqmodules = client.requested_cap # list

	optionsMenu = QMenu("Server information")

	if hasattr(client,"network"):
		mynet = client.network
	else:
		mynet = config.UNKNOWN_NETWORK_NAME

	if config.TIMESTAMP_24_HOUR:
		if config.SHOW_TIMESTAMPS_IN_UTC:
			pretty_timestamp = datetime.fromtimestamp(self.connection_time,tz=timezone.utc).strftime(config.TIMESTAMP_FORMAT+' UTC %m/%d/%Y')
		else:
			pretty_timestamp = datetime.fromtimestamp(self.connection_time).strftime(config.TIMESTAMP_FORMAT+' %m/%d/%Y')
	else:
		if config.SHOW_TIMESTAMPS_IN_UTC:
			pretty_timestamp = datetime.fromtimestamp(self.connection_time,tz=timezone.utc).strftime(config.TIMESTAMP_FORMAT+' %p UTC %m/%d/%Y')
		else:
			pretty_timestamp = datetime.fromtimestamp(self.connection_time).strftime(config.TIMESTAMP_FORMAT+' %p %m/%d/%Y')

	e = textSeparator(self,f"<b>{client.server}:{client.port}</b>")
	optionsMenu.addAction(e)

	e = plainTextAction(self,f"<b>Connected at</b>: {pretty_timestamp}")
	optionsMenu.addAction(e)

	if client.kwargs["ssl"]:
		e = plainTextAction(self,"<b>Connection type</b>: SSL/TLS")
	else:
		e = plainTextAction(self,"<b>Connection type</b>: TCP/IP")
	optionsMenu.addAction(e)

	e = plainTextAction(self,f"<b>Daemon</b>: {client.server_software}")
	optionsMenu.addAction(e)

	if client.hostname:
		e = plainTextAction(self,f"<b>Hostname</b>: {client.hostname}")
		optionsMenu.addAction(e)

	if mynet.casefold()!= config.UNKNOWN_NETWORK_NAME.casefold():
		e = plainTextAction(self,f"<b>Network</b>: {mynet}")
		optionsMenu.addAction(e)

		netlink = get_network_link(mynet)
		if netlink!=None:
			e = plainTextAction(self,f"<b>Website</b>: <a href=\"{netlink}\">{netlink}</a>")
			optionsMenu.addAction(e)
	else:
		e = plainTextAction(self,f"<b>Network</b>: None")
		optionsMenu.addAction(e)

	e = textSeparator(self,"<b>server details</b>")
	optionsMenu.addAction(e)

	chancount = "<b>Unknown</b>"
	if client.actual_server_channel_count==0:
		if client.server_channel_count!=0:
			chancount = f"<b>{client.server_channel_count:,}</b>"
	else:
		diff = client.actual_server_channel_count - client.server_channel_count
		if client.server_channel_count==0:
			chancount =  f"<b>{client.actual_server_channel_count:,}</b>"
		else:
			chancount = f"<b>{client.server_channel_count:,} ({diff:,} hidden)</b>"

	usercount = "<b>Unknown</b>"
	if client.server_user_count!=0:
		usercount = f"<b>{client.server_user_count:,}</b>"

	maxcount = "<b>Unknown</b>"
	if client.max_user_count!=0:
		maxcount = f"<b>{client.max_user_count:,}</b>"

	if maxchannels==0: maxchannels = "Unlimited"
	if maxtargets==0: maxtargets = "Unlimited"

	text_settings = [
		"Users on server",
		usercount,
		"All-time maximum users",
		maxcount,
		"Channels on server",
		chancount,
		"Maximum nickname length",
		f"<b>{nicklen}</b>",
		"Maximum channel length",
		f"<b>{channellen}</b>",
		"Maximum topic length",
		f"<b>{topiclen}</b>",
		"Maximum kick length",
		f"<b>{kicklen}</b>",
		"Maximum away length",
		f"<b>{awaylen}</b>",
		"Maximum modes per user",
		f"<b>{modes}</b>",
		"Maximum channels",
		f"<b>{maxchannels}</b>",
		"Maximum message targets",
		f"<b>{maxtargets}</b>",
	]

	numMenu = QMenu("User && Limit Data",self)
	e = userAndLimitDisplay(self,text_settings)
	numMenu.addAction(e)
	numMenu.setStyle(ScrollableMenuStyle())
	optionsMenu.addMenu(numMenu)

	font = numMenu.menuAction().font()
	font.setBold(True)
	numMenu.menuAction().setFont(font)

	if len(prefix)>0:
		prefixmenu = QMenu("Channel status prefixes",self)
		for c in prefix:
			m = c[0]
			s = c[1]
			if m=="a": e = PlainIconTextAction(colorIcon(config.ULIST_ADMIN_COLOR), f"<small>or&nbsp;&nbsp;</small><b>{s}</b>&nbsp;&nbsp;&rarr;&nbsp;&nbsp;<i>Administrator</i>", self)
			if m=="q": e = PlainIconTextAction(colorIcon(config.ULIST_OWNER_COLOR), f"<small>or&nbsp;&nbsp;</small><b>{s}</b>&nbsp;&nbsp;&rarr;&nbsp;&nbsp;<i>Owner</i>", self)
			if m=="o": e = PlainIconTextAction(colorIcon(config.ULIST_OP_COLOR), f"<small>or&nbsp;&nbsp;</small><b>{s}</b>&nbsp;&nbsp;&rarr;&nbsp;&nbsp;<i>Operator</i>", self)
			if m=="h": e = PlainIconTextAction(colorIcon(config.ULIST_HALFOP_COLOR), f"<small>or&nbsp;&nbsp;</small><b>{s}</b>&nbsp;&nbsp;&rarr;&nbsp;&nbsp;<i>Half-Operator</i>", self)
			if m=="Y": e = PlainIconTextAction(colorIcon(config.ULIST_PROTECTED_COLOR), f"<small>or&nbsp;&nbsp;</small><b>{s}</b>&nbsp;&nbsp;&rarr;&nbsp;&nbsp;<i>Protected</i>", self)
			if m=="v": e = PlainIconTextAction(colorIcon(config.ULIST_VOICE_COLOR), f"<small>or&nbsp;&nbsp;</small><b>{s}</b>&nbsp;&nbsp;&rarr;&nbsp;&nbsp;<i>Voiced</i>", self)

			prefixmenu.addAction(e)
		optionsMenu.addMenu(prefixmenu)

		font = prefixmenu.menuAction().font()
		font.setBold(True)
		prefixmenu.menuAction().setFont(font)

	if len(cmds)>0:
		cmdmenu = QMenu("Commands",self)
		for c in cmds:
			e = plainTextAction(self,f"{c}")
			cmdmenu.addAction(e)
		cmdmenu.setStyle(ScrollableMenuStyle())
		optionsMenu.addMenu(cmdmenu)

		font = cmdmenu.menuAction().font()
		font.setBold(True)
		cmdmenu.menuAction().setFont(font)

	if len(chanmodes)>0:
		chanmodemenu = QMenu("Channel modes",self)
		ct = 0
		for c in chanmodes:
			if ct==0:
				ctype = "List modes"
			elif ct==1:
				ctype = "Always needs a parameter"
			elif ct==2:
				ctype = "Parameter only when setting"
			elif ct==3:
				ctype = "No parameter"
			e = plainTextAction(self,f"<b>{ctype}</b>: {c}")
			chanmodemenu.addAction(e)
			ct = ct + 1
		optionsMenu.addMenu(chanmodemenu)

		font = chanmodemenu.menuAction().font()
		font.setBold(True)
		chanmodemenu.menuAction().setFont(font)

	if len(maxmodes)>0:
		maxmodesmenu = QMenu("Channel mode limits",self)
		for c in maxmodes:
			e = plainTextAction(self,f"<b>{c[0]}</b>: {c[1]} entries")
			maxmodesmenu.addAction(e)
		optionsMenu.addMenu(maxmodesmenu)

		font = maxmodesmenu.menuAction().font()
		font.setBold(True)
		maxmodesmenu.menuAction().setFont(font)

	if len(supports)>0:
		supportsmenu = QMenu("Supports",self)
		for c in supports:
			e = plainTextAction(self,f"{c}")
			supportsmenu.addAction(e)
		supportsmenu.setStyle(ScrollableMenuStyle())
		optionsMenu.addMenu(supportsmenu)

		font = supportsmenu.menuAction().font()
		font.setBold(True)
		supportsmenu.menuAction().setFont(font)

	e = textSeparator(self,"<b>IRCv3 extensions</b>")
	optionsMenu.addAction(e)

	if len(ircv3)>0:
		ircv3menu = QMenu("Available",self)
		for c in ircv3:
			if '=' in c:
				po = c.split('=')
				subm = QMenu(f"{po[0]}",self)
				for cap in po[1].split(','):
					e = plainTextAction(self,f"{cap}")
					subm.addAction(e)
				ircv3menu.addMenu(subm)
			else:
				e = plainTextAction(self,f"{c}")
				ircv3menu.addAction(e)
		ircv3menu.setStyle(ScrollableMenuStyle())
		optionsMenu.addMenu(ircv3menu)

		font = ircv3menu.menuAction().font()
		font.setBold(True)
		ircv3menu.menuAction().setFont(font)

	reqmodules.sort()
	ackmodules.sort()

	if len(reqmodules)>0:
		capmenu = QMenu("Requested",self)
		for c in reqmodules:
			e = plainTextAction(self,f"{c}")
			capmenu.addAction(e)
		capmenu.setStyle(ScrollableMenuStyle())
		optionsMenu.addMenu(capmenu)

		font = capmenu.menuAction().font()
		font.setBold(True)
		capmenu.menuAction().setFont(font)

	if len(ackmodules)>0:
		capmenu = QMenu("Acknowledged",self)
		for c in ackmodules:
			e = plainTextAction(self,f"{c}")
			capmenu.addAction(e)
		capmenu.setStyle(ScrollableMenuStyle())
		optionsMenu.addMenu(capmenu)

		font = capmenu.menuAction().font()
		font.setBold(True)
		capmenu.menuAction().setFont(font)

	return optionsMenu

class TopicEdit(QPlainTextEdit):

	returnPressed = pyqtSignal()

	def __init__(self, parent=None):
		super(QPlainTextEdit, self).__init__(parent)
		self.readyToEdit = True
		self.parent = parent
		self.is_enabled = True

		fm = self.fontMetrics()
		self.setFixedHeight(fm.height()+CHANNEL_ID_ITEM_ADDON_HEIGHT)
		self.setWordWrapMode(QTextOption.NoWrap)
		self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
		self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
		self.setCursorWidth(config.INPUT_CURSOR_WIDTH)
		self.filter = StrictViewportFilter(self)
		self.viewport().installEventFilter(self.filter)
		self.verticalScrollBar().valueChanged.connect(self.lock_vertical_position)

		self.highlighter = syntax.IRCFullHighlighter(self.document())

		self.max_chars = 0
		self.textChanged.connect(self._enforce_limit)

	def setLimit(self,maxchars):
		self.max_chars = maxchars

	def _enforce_limit(self):
		if self.max_chars==0: return
		text = self.toPlainText()
		if len(text) > self.max_chars:
			cursor = self.textCursor()
			position = min(cursor.position(), self.max_chars)

			self.blockSignals(True)
			self.setPlainText(text[:self.max_chars])
			cursor = self.textCursor()
			cursor.setPosition(position)
			self.setTextCursor(cursor)
			self.blockSignals(False)

	def refresh(self):
		self.setText(self.parent.channel_topic)
		self.update()

		# Handle window title
		if config.SHOW_CHANNEL_TOPIC_IN_WINDOW_TITLE:
			text = strip_color(self.parent.channel_topic)
			if len(text)>0:
				if config.SHOW_CHANNEL_NAME_IN_SUBWINDOW_TITLE:
					self.parent.setWindowTitle(f"{self.parent.name} - {text}")
				else:
					self.parent.setWindowTitle(text)
			else:
				if config.SHOW_CHANNEL_NAME_IN_SUBWINDOW_TITLE:
					self.parent.setWindowTitle(self.parent.name)
				else:
					self.parent.setWindowTitle(' ')
		else:
			if config.SHOW_CHANNEL_NAME_IN_SUBWINDOW_TITLE:
				self.parent.setWindowTitle(self.parent.name)
			else:
				self.parent.setWindowTitle(' ')

		if self.parent.plugin_title!=None: self.parent.setWindowTitle(self.parent.plugin_title)

	def enterEvent(self, event):
		if not config.ALLOW_TOPIC_EDIT:
			self.readyToEdit = False
			self.setTextInteractionFlags(QtCore.Qt.NoTextInteraction)
			self.viewport().setCursor(QtCore.Qt.ArrowCursor)
		else:
			self.readyToEdit = True
			self.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
			self.viewport().setCursor(QtCore.Qt.IBeamCursor)
		super().enterEvent(event)

	def mousePressEvent(self, e, Parent=None):
		super().mousePressEvent(e)
		if not self.is_enabled: return
		if self.readyToEdit and config.ALLOW_TOPIC_EDIT:
			self.setText(deasciimojize(emoji.demojize(decode_irc_formatting(self.parent.channel_topic))))
			self.setReadOnly(False)
			self.moveCursor(QTextCursor.End)
			self.ensureCursorVisible()
			self.readyToEdit = False

	def focusOutEvent(self, e):
		super().focusOutEvent(e)
		self.setText(self.parent.channel_topic)
		self.moveCursor(QTextCursor.Start)
		self.readyToEdit = True
		self.setReadOnly(True)

	def keyPressEvent(self, event):
		if event.key() in (Qt.Key_Return, Qt.Key_Enter):
			self.returnPressed.emit()
			self.readyToEdit = True
			event.accept()
		else:
			super().keyPressEvent(event)

	def lock_vertical_position(self, value):
		v_bar = self.verticalScrollBar()
		if value != v_bar.minimum():
			v_bar.setValue(v_bar.minimum())
			
	def ensureCursorVisible(self):
		super().ensureCursorVisible()
		self.lock_vertical_position(0)

	def enforce_single_line(self,text_edit):
		current_text = text_edit.toPlainText()
		new_text = current_text.replace('\n', '')
		if new_text != current_text:
			text_edit.blockSignals(True)
			text_edit.setPlainText(new_text)
			text_edit.blockSignals(False)

	def text(self):
		return self.toPlainText()

	def setText(self,text):
		if config.IRC_COLOR_IN_TOPICS:
			self.setPlainText(text)
		else:
			self.setPlainText(strip_color(text))

		if config.SHOW_TOPIC_IN_EDITOR_TOOLTIP:
			cleaned_topic = html.escape(strip_color(text))
			if len(cleaned_topic)==0:
				self.setToolTip('')
			else:
				self.setToolTip(f'<div style="white-space:normal;">{cleaned_topic}</div>')
		else:
			self.setToolTip('')

class TextInputWidget(QPlainTextEdit):

	returnPressed = pyqtSignal()
	keyUp = pyqtSignal()
	keyDown = pyqtSignal()

	def __init__(self, *args):
		QPlainTextEdit.__init__(self, *args)

		self.parent = args[0]

		self.dict = SpellChecker(language=self.parent.language,distance=config.SPELLCHECKER_DISTANCE)
		self.dict.word_frequency.load_words(config.DICTIONARY)

		self.highlighter = Highlighter(self.document())

		self.highlighter.setDict(self.dict)
		self.highlighter.setParent(self.parent)

		self.nicks = []

		self.textChanged.connect(lambda: self.enforce_single_line(self))

		# BUGFIX: This fixes the bug where the user could drag
		# inside the input widget and "drag" the view hiding
		# the text already in the widget. This *ACTUALLY* fixes
		# the "drag bug", and works!!
		fm = self.fontMetrics()
		self.setFixedHeight(fm.height()+10)
		self.setWordWrapMode(QTextOption.NoWrap)
		self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
		self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
		self.setCursorWidth(config.INPUT_CURSOR_WIDTH)
		self.filter = StrictViewportFilter(self)
		self.viewport().installEventFilter(self.filter)
		self.verticalScrollBar().valueChanged.connect(self.lock_vertical_position)

	def lock_vertical_position(self, value):
		v_bar = self.verticalScrollBar()
		if value != v_bar.minimum():
			v_bar.setValue(v_bar.minimum())
			
	def ensureCursorVisible(self):
		super().ensureCursorVisible()
		self.lock_vertical_position(0)

	def enforce_single_line(self,text_edit):
		current_text = text_edit.toPlainText()
		new_text = current_text.replace('\n', '')
		if new_text != current_text:
			text_edit.blockSignals(True)
			text_edit.setPlainText(new_text)
			text_edit.blockSignals(False)

	def paste(self):
		if config.USE_AUTOAWAY:
			if config.TYPING_INPUT_CANCELS_AUTOAWAY:
				if self.parent.client.autoaway:
					self.parent.client.back()
		super().paste()

	def insertFromMimeData(self, source):
		if source.hasText():
			if config.USE_AUTOAWAY:
				if config.TYPING_INPUT_CANCELS_AUTOAWAY:
					if self.parent.client.autoaway:
						self.parent.client.back()
		super().insertFromMimeData(source)

	def keyPressEvent(self,event):

		if config.USE_AUTOAWAY:
			if config.TYPING_INPUT_CANCELS_AUTOAWAY:
				if self.parent.client.autoaway:
					self.parent.client.back()

		self.parent.client.last_interaction = 0

		if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
			self.returnPressed.emit()
			return
		elif event.key() == Qt.Key_Up:
			self.keyUp.emit()
		elif event.key() == Qt.Key_Down:
			self.keyDown.emit()
		elif event.key() == Qt.Key_Delete or event.key() == Qt.Key_Backspace:
			super().keyPressEvent(event)
			if config.DISPLAY_LONG_MESSAGE_INDICATOR:
				ind = is_text_too_long_with_command(self.text(),config.IRC_MAX_PAYLOAD_LENGTH)
				if ind==None:
					if len(self.text())>=config.IRC_MAX_PAYLOAD_LENGTH:
						self.parent.too_long_icon.show()
					else:
						self.parent.too_long_icon.hide()
				else:
					if ind:
						self.parent.too_long_icon.show()
					else:
						self.parent.too_long_icon.hide()
			else:
				self.parent.too_long_icon.hide()
			return
		elif event.key() == Qt.Key_Tab:
			cursor = self.textCursor()

			if self.toPlainText().strip()=='': return

			if config.ENABLE_AUTOCOMPLETE:

				if config.ENABLE_USER_COMMAND:
					if config.AUTOCOMPLETE_USER:
						if self.text().strip().startswith(config.ISSUE_COMMAND_SYMBOL+'user'):
							cursor.select(QTextCursor.WordUnderCursor)
							self.setTextCursor(cursor)
							if self.textCursor().hasSelection():
								text = self.textCursor().selectedText()
								settings = user.build_settings()
								settings_list = []
								for s in settings:
									if type(settings[s]) is list or type(settings[s]) is dict: continue
									settings_list.append(s)
								for setting in settings_list:
									if fnmatch.fnmatch(setting.casefold(),f"{text.casefold()}*"):
										cursor.beginEditBlock()
										cursor.insertText(f"{setting} ")
										cursor.endEditBlock()
										self.ensureCursorVisible()
										return

				if config.ENABLE_CONFIG_COMMAND:
					if config.AUTOCOMPLETE_SETTINGS:
						if self.text().strip().startswith(config.ISSUE_COMMAND_SYMBOL+'config'):
							cursor.select(QTextCursor.WordUnderCursor)
							self.setTextCursor(cursor)
							if self.textCursor().hasSelection():
								text = self.textCursor().selectedText()
								settings = config.build_settings()
								settings_list = []
								for s in settings:
									if s=="application_font": continue
									if s=="hotkeys": continue
									if s=="log_absolutely_all_messages_of_any_type": continue
									if s=="default_python_indentation": continue
									if s=="font_kerning_percentage": continue
									if s=="font_kerning_only_for_chat": continue
									if type(settings[s]) is list or type(settings[s]) is dict: continue
									settings_list.append(s)
								for setting in settings_list:
									if fnmatch.fnmatch(setting.casefold(),f"{text.casefold()}*"):
										cursor.beginEditBlock()
										cursor.insertText(f"{setting} ")
										cursor.endEditBlock()
										self.ensureCursorVisible()
										return
				
				if config.ENABLE_SCRIPTING_ENGINE:
					if config.AUTOCOMPLETE_FILENAMES:
						# Auto-complete script filenames
						if self.text().strip().startswith(config.ISSUE_COMMAND_SYMBOL+'script') or self.text().strip().startswith(config.ISSUE_COMMAND_SYMBOL+'edit'):
							cursor.select(QTextCursor.WordUnderCursor)
							self.setTextCursor(cursor)
							if self.textCursor().hasSelection():
								text = self.textCursor().selectedText()
								for script in commands.list_scripts():
									if fnmatch.fnmatch(script.casefold(),f"{text.casefold()}*"):
										cursor.beginEditBlock()
										cursor.insertText(f"{script}")
										cursor.endEditBlock()
										self.ensureCursorVisible()
										return

				if config.AUTOCOMPLETE_COMMANDS:
					if config.HIGHLIGHT_WORDS_IN_CHAT:
						# Auto-complete highlighted words
						if self.text().strip().startswith(config.ISSUE_COMMAND_SYMBOL+'highlight') or self.text().strip().startswith(config.ISSUE_COMMAND_SYMBOL+'unhighlight'):
							cursor.select(QTextCursor.WordUnderCursor)
							self.setTextCursor(cursor)
							if self.textCursor().hasSelection():
								text = self.textCursor().selectedText()
								for hword in config.HIGHLIGHTED_WORDS:
									if fnmatch.fnmatch(hword.casefold(),f"{text.casefold()}*"):
										cursor.beginEditBlock()
										cursor.insertText(f"{hword} ")
										cursor.endEditBlock()
										self.ensureCursorVisible()
										return

				if config.ENABLE_PLUGINS:
					if config.AUTOCOMPLETE_FILENAMES:
						# Auto-complete plugin filenames
						if self.text().strip().startswith(config.ISSUE_COMMAND_SYMBOL+'python'):
							cursor.select(QTextCursor.WordUnderCursor)
							self.setTextCursor(cursor)
							if self.textCursor().hasSelection():
								text = self.textCursor().selectedText()
								for script in plugins.list_plugin_files():
									if fnmatch.fnmatch(script.casefold(),f"{text.casefold()}*"):
										cursor.beginEditBlock()
										cursor.insertText(f"{script}")
										cursor.endEditBlock()
										self.ensureCursorVisible()
										return

				if config.ENABLE_PLUGINS:
					if config.AUTOCOMPLETE_METHODS:
						# Auto-complete script filenames
						if self.text().strip().startswith(config.ISSUE_COMMAND_SYMBOL+'call'):
							cursor.select(QTextCursor.WordUnderCursor)
							self.setTextCursor(cursor)
							if self.textCursor().hasSelection():
								text = self.textCursor().selectedText()
								for method in plugins.list_all_call_methods():
									if fnmatch.fnmatch(method.casefold(),f"{text.casefold()}*"):
										cursor.beginEditBlock()
										cursor.insertText(f"{method}")
										cursor.endEditBlock()
										self.ensureCursorVisible()
										return

				if config.ENABLE_ALIASES:
					if config.INTERPOLATE_ALIASES_INTO_INPUT:
						if config.AUTOCOMPLETE_ALIAS:
							# Auto-complete channel/server
							cursor.select(QTextCursor.WordUnderCursor)
							oldpos = cursor.position()
							cursor.select(QTextCursor.WordUnderCursor)
							newpos = cursor.selectionStart() - len(config.ALIAS_INTERPOLATION_SYMBOL)
							cursor.setPosition(newpos,QTextCursor.MoveAnchor)
							cursor.setPosition(oldpos,QTextCursor.KeepAnchor)
							self.setTextCursor(cursor)
							if self.textCursor().hasSelection():
								text = self.textCursor().selectedText()
								for a in commands.ALIAS:
									if fnmatch.fnmatch(config.ALIAS_INTERPOLATION_SYMBOL+a.casefold(),f"{text.casefold()}*"):
										cursor.beginEditBlock()
										cursor.insertText(f"{config.ALIAS_INTERPOLATION_SYMBOL+a}")
										cursor.endEditBlock()
										self.ensureCursorVisible()
										return
								for a in commands.TEMPORARY_ALIAS_AUTOCOMPLETE:
									if fnmatch.fnmatch(config.ALIAS_INTERPOLATION_SYMBOL+a.casefold(),f"{text.casefold()}*"):
										cursor.beginEditBlock()
										cursor.insertText(f"{config.ALIAS_INTERPOLATION_SYMBOL+a}")
										cursor.endEditBlock()
										self.ensureCursorVisible()
										return

				if config.AUTOCOMPLETE_COMMANDS:
					# Auto-complete commands
					cursor.select(QTextCursor.BlockUnderCursor)
					self.setTextCursor(cursor)
					if self.textCursor().hasSelection():
						text = self.textCursor().selectedText()
						self.COMMAND_LIST = commands.AUTOCOMPLETE
						for c in self.COMMAND_LIST:
							cmd = c
							rep = self.COMMAND_LIST[c]
							if fnmatch.fnmatch(cmd.casefold(),f"{text.casefold()}*"):
								cursor.beginEditBlock()
								cursor.insertText(rep)
								cursor.endEditBlock()
								self.ensureCursorVisible()
								return
						self.COMMAND_LIST = commands.AUTOCOMPLETE_MULTI
						for c in self.COMMAND_LIST:
							cmd = c
							rep = self.COMMAND_LIST[c]
							if fnmatch.fnmatch(cmd.casefold(),f"{text.casefold()}*"):
								cursor.beginEditBlock()
								cursor.insertText(rep)
								cursor.endEditBlock()
								self.ensureCursorVisible()
								return

				if config.AUTOCOMPLETE_MACROS:
					# Autocomplete macros
					cursor.select(QTextCursor.BlockUnderCursor)
					self.setTextCursor(cursor)
					if self.textCursor().hasSelection():
						text = self.textCursor().selectedText()
						for c in commands.USER_MACROS:
							cmd = config.ISSUE_COMMAND_SYMBOL+commands.USER_MACROS[c].name
							if fnmatch.fnmatch(cmd.casefold(),f"{text.casefold()}*"):
								cursor.beginEditBlock()
								cursor.insertText(f"{cmd} ")
								cursor.endEditBlock()
								self.ensureCursorVisible()
								return

				if config.ENABLE_EMOJI_SHORTCODES:
					if config.AUTOCOMPLETE_SHORTCODES:
						# Autocomplete emojis
						cursor.select(QTextCursor.WordUnderCursor)
						oldpos = cursor.position()
						cursor.select(QTextCursor.WordUnderCursor)
						newpos = cursor.selectionStart() - 1
						cursor.setPosition(newpos,QTextCursor.MoveAnchor)
						cursor.setPosition(oldpos,QTextCursor.KeepAnchor)
						self.setTextCursor(cursor)
						if self.textCursor().hasSelection():
							text = self.textCursor().selectedText()
							for c in EMOJI_AUTOCOMPLETE:
								if fnmatch.fnmatchcase(c.casefold(),f"{text.casefold()}*"):
									cursor.beginEditBlock()
									cursor.insertText(c)
									cursor.endEditBlock()
									self.ensureCursorVisible()
									return

				if config.ENABLE_ASCIIMOJI_SHORTCODES:
					if config.AUTOCOMPLETE_SHORTCODES:
						# Autocomplete ASCIImojis
						cursor.select(QTextCursor.WordUnderCursor)
						oldpos = cursor.position()
						cursor.select(QTextCursor.WordUnderCursor)
						newpos = cursor.selectionStart() - 1
						cursor.setPosition(newpos,QTextCursor.MoveAnchor)
						cursor.setPosition(oldpos,QTextCursor.KeepAnchor)
						self.setTextCursor(cursor)
						if self.textCursor().hasSelection():
							text = self.textCursor().selectedText()
							for c in ASCIIMOIJI:
								if fnmatch.fnmatchcase(c.casefold(),f"{text.casefold()}*"):
									cursor.beginEditBlock()
									cursor.insertText(c)
									cursor.endEditBlock()
									self.ensureCursorVisible()
									return

				if config.AUTOCOMPLETE_NICKS:
					cursor.select(QTextCursor.WordUnderCursor)
					self.setTextCursor(cursor)
					if self.textCursor().hasSelection():
						cursor = self.textCursor()
						block = cursor.block()
						block_text = block.text()
						start = cursor.selectionStart() - block.position()
						end = cursor.selectionEnd() - block.position()
						left = start
						while left > 0 and re.match(r'[a-zA-Z0-9\[\]{}\|\\^\~\-_]', block_text[left - 1]):
							left -= 1
						text = block_text[left:end]

						if config.AUTOCOMPLETE_ALL_NICKNAMES:
							nicks = self.parent.client.all_visible_nicknames
							if self.parent.window_type == CHANNEL_WINDOW: nicks = nicks + self.parent.nicks
							nicks = list(dict.fromkeys(nicks))
						else:
							if self.parent.window_type == CHANNEL_WINDOW:
								nicks = self.parent.nicks
							else:
								nicks = self.parent.client.all_visible_nicknames
						for nick in nicks:
							if nick == self.parent.client.nickname and config.INCLUDE_SELF_IN_AUTOCOMPLETE==False:
								continue
							if fnmatch.fnmatch(nick.casefold(), f"{text.casefold()}*"):
								cursor.setPosition(block.position() + left)
								cursor.setPosition(block.position() + end, QTextCursor.KeepAnchor)
								cursor.beginEditBlock()
								cursor.insertText(nick)
								cursor.endEditBlock()
								self.ensureCursorVisible()
								return

				if config.AUTOCOMPLETE_SERVERS:
					cursor.select(QTextCursor.WordUnderCursor)
					self.setTextCursor(cursor)
					if self.textCursor().hasSelection():
						text = self.textCursor().selectedText()
						# Make sure that the current context's
						# server is the first to attempt to match
						if fnmatch.fnmatch(f"{self.parent.client.server.casefold()}",f"{text.casefold()}*"):
							cursor.beginEditBlock()
							cursor.insertText(f"{self.parent.client.server}")
							cursor.endEditBlock()
							self.ensureCursorVisible()
							return
						# hosts
						hosts = self.parent.parent.getAllHosts()
						for hostid in hosts:
							if fnmatch.fnmatch(hostid.casefold(),f"{text.casefold()}*"):
								cursor.beginEditBlock()
								cursor.insertText(f"{hostid}")
								cursor.endEditBlock()
								self.ensureCursorVisible()
								return
						# hostIDs
						hostids = self.parent.parent.getAllHostids()
						for hostid in hostids:
							if fnmatch.fnmatch(hostid.casefold(),f"{text.casefold()}*"):
								cursor.beginEditBlock()
								cursor.insertText(f"{hostid}")
								cursor.endEditBlock()
								self.ensureCursorVisible()
								return

				if config.AUTOCOMPLETE_CHANNELS:
					# Auto-complete channel/server
					cursor.select(QTextCursor.WordUnderCursor)
					oldpos = cursor.position()
					cursor.select(QTextCursor.WordUnderCursor)
					newpos = cursor.selectionStart() - 1
					cursor.setPosition(newpos,QTextCursor.MoveAnchor)
					cursor.setPosition(oldpos,QTextCursor.KeepAnchor)
					self.setTextCursor(cursor)
					if self.textCursor().hasSelection():
						text = self.textCursor().selectedText()
						# Channel/server names
						for name in self.parent.parent.getAllChatNames():
							if fnmatch.fnmatch(name.casefold(),f"{text.casefold()}*"):
								cursor.beginEditBlock()
								cursor.insertText(f"{name}")
								cursor.endEditBlock()
								self.ensureCursorVisible()
								return

					# Channels that might have multiple symbols in front of them
					counter = 1
					while counter<11:
						counter = counter + 1
						cursor.select(QTextCursor.WordUnderCursor)
						oldpos = cursor.position()
						cursor.select(QTextCursor.WordUnderCursor)
						newpos = cursor.selectionStart() - counter
						cursor.setPosition(newpos,QTextCursor.MoveAnchor)
						cursor.setPosition(oldpos,QTextCursor.KeepAnchor)
						self.setTextCursor(cursor)
						if self.textCursor().hasSelection():
							text = self.textCursor().selectedText()
							# Channel/server names
							for name in self.parent.parent.getAllChatNames():
								if fnmatch.fnmatch(name.casefold(),f"{text.casefold()}*"):
									cursor.beginEditBlock()
									cursor.insertText(f"{name}")
									cursor.endEditBlock()
									self.ensureCursorVisible()
									return

			cursor.movePosition(QTextCursor.End)
			self.setTextCursor(cursor)

		else:
			if config.DISPLAY_LONG_MESSAGE_INDICATOR:
				ind = is_text_too_long_with_command(self.text(),config.IRC_MAX_PAYLOAD_LENGTH)
				if ind==None:
					if len(self.text())>=config.IRC_MAX_PAYLOAD_LENGTH:
						self.parent.too_long_icon.show()
					else:
						self.parent.too_long_icon.hide()
				else:
					if ind:
						self.parent.too_long_icon.show()
					else:
						self.parent.too_long_icon.hide()
			else:
				self.parent.too_long_icon.hide()
			return super().keyPressEvent(event)

	def text(self):
		return self.toPlainText()

	def setText(self,text):
		self.setPlainText(text)

	def changeLanguage(self,lang):
		self.dict = SpellChecker(language=lang,distance=config.SPELLCHECKER_DISTANCE)
		self.highlighter.setDict(self.dict)
		self.dict.word_frequency.load_words(config.DICTIONARY)

	def mousePressEvent(self, event):
		if event.button() == Qt.RightButton:
			# Rewrite the mouse event to a left button event so the cursor is
			# moved to the location of the pointer.
			event = QMouseEvent(QEvent.MouseButtonPress, event.pos(),
				Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
		super().mousePressEvent(event)

	def addToDictionary(self,word):

		# Remove the dictionary from the spellchecker
		self.dict.word_frequency.remove_words(config.DICTIONARY)

		# Add the word to the internal dictionary
		config.DICTIONARY.append(word)

		# Save new settings to the config file
		self.parent.save_config()

		# Re-add the dictionary to the spellchecker
		self.dict.word_frequency.load_words(config.DICTIONARY)

		# Reset the input
		self.parent.resetInput()

	def removeFromDictionary(self,word):

		# Remove the dictionary from the spellchecker
		self.dict.word_frequency.remove_words(config.DICTIONARY)

		# Remove the word from the internal dictionary
		config.DICTIONARY.remove(word)

		# Save new settings to the config file
		self.parent.save_config()

		# Re-add the dictionary to the spellchecker
		self.dict.word_frequency.load_words(config.DICTIONARY)

		# Reset the input
		self.parent.resetInput()

	def contextMenuEvent(self, event):

		popup_menu = self.createStandardContextMenu(event.pos())

		# Don't autoselect if the user has selected text
		# Don't offer spelling corrections if the user has selected text
		if self.textCursor().hasSelection():
			do_spellcheck = False
		else:
			# Select the word under the cursor.
			cursor = self.textCursor()
			cursor.select(QTextCursor.WordUnderCursor)
			self.setTextCursor(cursor)
			do_spellcheck = True
		
		counter = 0
		unknown_word = False

		# Check if the selected word is misspelled and offer spelling
		# suggestions if it is.
		if self.textCursor().hasSelection():
			text = self.textCursor().selectedText()

			if config.ENABLE_SPELLCHECK:

				misspelled = self.dict.unknown([text])
				if len(misspelled)>0:
					unknown_word =True
					if self.dict.candidates(text)!=None:
						for word in self.dict.candidates(text):
							if word!=text:
								action = SpellAction(word, popup_menu)
								action.correct.connect(self.correctWord)
								if word==self.dict.correction(text):
									f = action.font()
									f.setBold(True)
									action.setFont(f)
								popup_menu.insertAction(popup_menu.actions()[0],action)
								counter = counter + 1
						if counter != 0:
							popup_menu.insertSeparator(popup_menu.actions()[counter])

			popup_menu.insertSeparator(popup_menu.actions()[counter])
			counter = counter + 1

			if not ' ' in text:
				if unknown_word:
					entry = QAction(QIcon(DICTIONARY_ICON),f"Add \"{text}\" to dictionary",self)
					entry.triggered.connect(lambda state,word=text: self.addToDictionary(word))
					popup_menu.insertAction(popup_menu.actions()[counter],entry)
					popup_menu.insertSeparator(popup_menu.actions()[counter+1])

				if text in config.DICTIONARY:
					entry = QAction(QIcon(DICTIONARY_ICON),f"Remove \"{text}\" from dictionary",self)
					entry.triggered.connect(lambda state,word=text: self.removeFromDictionary(word))
					popup_menu.insertAction(popup_menu.actions()[counter],entry)
					popup_menu.insertSeparator(popup_menu.actions()[counter+1])

		popup_menu.exec_(event.globalPos())

	def correctWord(self, word):
		cursor = self.textCursor()
		cursor.beginEditBlock()
		cursor.removeSelectedText()
		cursor.insertText(word)
		cursor.endEditBlock()

class Highlighter(QSyntaxHighlighter):

	WORDS = u'(?iu)[\\w\']+'
	CHANNELS = r'([#&+!]+[a-zA-Z0-9_\-]{1,49})'
	EMOJIS = r":\w+:"
	ASCIIMOJIS = r"\(\w+\)"
	SPECIAL = ['\\','^','$','.','|','?','*','+','(',')','{']
	HOSTIDS = r"([A-Za-z0-9.-]+:\d+)"
	HOSTS = r"([A-Za-z0-9.-]+)"
	NICKS = r'(?iu)\\[a-zA-Z0-9\[\]{}\|^~_-]+|[a-zA-Z0-9\[\]{}\|^~_-]+'


	def __init__(self, *args):
		QSyntaxHighlighter.__init__(self, *args)

		self.dict = None
		self.ulist = []

	def setParent(self,parent):
		self.parent = parent

	def setDict(self, dict):
		self.dict = dict

	def escape_symbol(self,target):
		symbol = ''
		for c in target:
			if c in self.SPECIAL:
				c = '\\'+c
			symbol = symbol + c
		return fr"{symbol}\w+"

	def beginning_escape_symbol(self,target):
		symbol = ''
		for c in target:
			if c in self.SPECIAL:
				c = '\\'+c
			symbol = symbol + c
		return fr"^{symbol}\w+"

	def highlightBlock(self, text):

		do_not_spellcheck = []

		if config.APPLY_SYNTAX_STYLES_TO_INPUT_WIDGET:

			# Apply syntax style to emoji shortcodes
			if config.ENABLE_EMOJI_SHORTCODES:
				emojiformat = syntax.format(config.SYNTAX_EMOJI_COLOR,config.SYNTAX_EMOJI_STYLE)
				for word_object in re.finditer(self.EMOJIS, text):
					for code in EMOJI_AUTOCOMPLETE:
						if code==word_object.group():
							do_not_spellcheck.append(code[1:-1])
							self.setFormat(word_object.start(), word_object.end() - word_object.start(), emojiformat)

			if config.ENABLE_ASCIIMOJI_SHORTCODES:
				asciimojiformat = syntax.format(config.SYNTAX_EMOJI_COLOR,config.SYNTAX_EMOJI_STYLE)
				for word_object in re.finditer(self.ASCIIMOJIS, text):
					for code in ASCIIMOIJI:
						if code==word_object.group():
							do_not_spellcheck.append(code[1:-1])
							self.setFormat(word_object.start(), word_object.end() - word_object.start(), asciimojiformat)

			# Apply syntax style to nicknames
			nickformat = syntax.format(config.SYNTAX_NICKNAME_COLOR,config.SYNTAX_NICKNAME_STYLE)
			for word_object in re.finditer(self.NICKS, text):
				if self.parent.window_type!=CHANNEL_WINDOW or config.AUTOCOMPLETE_ALL_NICKNAMES:
					hnicks = self.parent.client.all_visible_nicknames
					if self.parent.window_type == CHANNEL_WINDOW: hnicks = hnicks + self.parent.nicks
					hnicks = list(dict.fromkeys(hnicks))
				else:
					hnicks = self.parent.nicks
				for nick in hnicks:
					if nick==word_object.group():
						do_not_spellcheck.append(nick)
						self.setFormat(word_object.start(), word_object.end() - word_object.start(), nickformat)

			# Apply syntax styles to channels
			channelformat = syntax.format(config.SYNTAX_CHANNEL_COLOR,config.SYNTAX_CHANNEL_STYLE)
			for word_object in re.finditer(self.CHANNELS, text):
				for name in self.parent.parent.getAllChatNames():
					if name==word_object.group():
						do_not_spellcheck.append(name)
						do_not_spellcheck.append(name[1:])
						self.setFormat(word_object.start(), word_object.end() - word_object.start(), channelformat)

			# Apply syntax styles to hostids
			# First, check to make sure that a full hostID or is
			# currently in the text input widget
			for hhostid, hhost in zip(self.parent.parent.getAllHostids(), self.parent.parent.getAllHosts()):
				if hhostid in text or hhost in text:
					# This bit is a bit of a hack. Qt decided that the "." character will ONLY appear
					# at the end of sentence. This is the hack to work around that. Ugh.
					# First, we handle ever part of each host
					for word_object in re.finditer(self.WORDS, text):
						for name in self.parent.parent.getAllPartHostIds():
							if name == word_object.group():
								do_not_spellcheck.append(name)
								self.setFormat(word_object.start(), word_object.end() - word_object.start(), channelformat)
					# Now, we handle all ports
					for word_object in re.finditer(self.WORDS, text):
						for name in self.parent.parent.getAllPorts():
							if name == word_object.group():
								do_not_spellcheck.append(name)
								self.setFormat(word_object.start(), word_object.end() - word_object.start(), channelformat)
					# With that out of the way, now we can highlight the rest of
					# the hostID. I really hate having to do hacks like this.
					for word_object in re.finditer(self.HOSTIDS, text):
						for name in self.parent.parent.getAllHostids():
							if name == word_object.group():
								do_not_spellcheck.append(name)
								self.setFormat(word_object.start(), word_object.end() - word_object.start(), channelformat)
					# Now we highlight plain old hosts
					for word_object in re.finditer(self.HOSTS, text):
						for name in self.parent.parent.getAllHosts():
							if name == word_object.group():
								do_not_spellcheck.append(name)
								self.setFormat(word_object.start(), word_object.end() - word_object.start(), channelformat)

			if config.ENABLE_ALIASES:
				# Apply syntax styles to aliases
				if config.INTERPOLATE_ALIASES_INTO_INPUT:
					# Make sure the alias interpolation symbol
					# is properly escaped
					ALIASES = self.escape_symbol(config.ALIAS_INTERPOLATION_SYMBOL)

					aliasformat = syntax.format(config.SYNTAX_ALIAS_COLOR,config.SYNTAX_ALIAS_STYLE)
					for word_object in re.finditer(ALIASES, text):
						for a in commands.ALIAS:
							if config.ALIAS_INTERPOLATION_SYMBOL+a==word_object.group():
								do_not_spellcheck.append(a)
								self.setFormat(word_object.start(), word_object.end() - word_object.start(), aliasformat)

						for a in commands.TEMPORARY_ALIAS_AUTOCOMPLETE:
							if config.ALIAS_INTERPOLATION_SYMBOL+a==word_object.group():
								do_not_spellcheck.append(a)
								self.setFormat(word_object.start(), word_object.end() - word_object.start(), aliasformat)

			# Apply syntax styles to commands
			
			# Make sure the command symbol is
			# properly escaped
			COMMANDS = self.beginning_escape_symbol(config.ISSUE_COMMAND_SYMBOL)

			cmdformat = syntax.format(config.SYNTAX_COMMAND_COLOR,config.SYNTAX_COMMAND_STYLE)
			for word_object in re.finditer(COMMANDS, text):
				for c in commands.AUTOCOMPLETE:
					if c==word_object.group():
						do_not_spellcheck.append(c)
						do_not_spellcheck.append(c[1:])
						self.setFormat(word_object.start(), word_object.end() - word_object.start(), cmdformat)

			# Now, handle commands with subcommands
			for w in commands.AUTOCOMPLETE_MULTI:
				if commands.AUTOCOMPLETE_MULTI[w] in text:
					for word_object in re.finditer(self.WORDS, text):
						if commands.AUTOCOMPLETE_MULTI[w].split(' ')[1] == word_object.group() and commands.AUTOCOMPLETE_MULTI[w].split(' ')[0] in text.split()[0]:
							do_not_spellcheck.append(commands.AUTOCOMPLETE_MULTI[w].split(' ')[1])
							self.setFormat(word_object.start(), word_object.end() - word_object.start(), cmdformat)

			# Style macros
			cmdformat = syntax.format(config.SYNTAX_COMMAND_COLOR,config.SYNTAX_COMMAND_STYLE)
			for word_object in re.finditer(COMMANDS, text):
				for c in commands.USER_MACROS:
					cmd = config.ISSUE_COMMAND_SYMBOL+commands.USER_MACROS[c].name
					if cmd==word_object.group():
						do_not_spellcheck.append(cmd)
						do_not_spellcheck.append(cmd[1:])
						self.setFormat(word_object.start(), word_object.end() - word_object.start(), cmdformat)


		# Highlight for spelling
		if self.dict:
			misspelled_format = QTextCharFormat()
			misspelled_format.setUnderlineColor(QColor(config.SPELLCHECK_UNDERLINE_COLOR))
			misspelled_format.setUnderlineStyle(QTextCharFormat.SpellCheckUnderline)
			if config.SHOW_MISSPELLED_WORDS_IN_ITALICS: misspelled_format.setFontItalic(True)
			if config.SHOW_MISSPELLED_WORDS_IN_BOLD: misspelled_format.setFontWeight(QFont.Bold)
			if config.SHOW_MISSPELLED_WORDS_IN_STRIKEOUT: misspelled_format.setFontStrikeOut(True)
			if config.SHOW_MISSPELLED_WORDS_IN_COLOR: misspelled_format.setForeground(QColor(config.SPELLCHECK_UNDERLINE_COLOR))

			for word_object in re.finditer(self.WORDS, text):

				if config.ENABLE_SPELLCHECK:

					misspelled = self.dict.unknown([word_object.group()])
					if len(misspelled)>0:
						# Make sure that words in the custom dictionary aren't flagged as misspelled
						if not word_object.group() in config.DICTIONARY:
							if config.APPLY_SYNTAX_STYLES_TO_INPUT_WIDGET:
								if not word_object.group() in do_not_spellcheck:
									self.setFormat(word_object.start(), word_object.end() - word_object.start(), misspelled_format)
							else:
								self.setFormat(word_object.start(), word_object.end() - word_object.start(), misspelled_format)

class SpellAction(QAction):
	correct = pyqtSignal(str)

	def __init__(self, *args):
		QAction.__init__(self, *args)

		self.triggered.connect(lambda x: self.correct.emit(
			self.text()))

class ChatViewer(QTextBrowser):
	def __init__(self,parent=None):
		self.parent = parent
		super().__init__()
		self.nick_pattern = re.compile(
			r'(?iu)\\[a-zA-Z0-9\[\]{}\|^~_-]+|[a-zA-Z0-9\[\]{}\|^~_-]+', 
			re.IGNORECASE
		)
		self.trailing_punct = set('.,:;!?\'")}]')
		self.setMouseTracking(True)
		self.setFocusPolicy(Qt.NoFocus)
		self.setReadOnly(True)
	
	def _clean_nick(self, nick):
		while nick and nick[-1] in self.trailing_punct:
			nick = nick[:-1]
		return nick

	def mouseDoubleClickEvent(self, event):

		if config.CLICK_NICK_IN_CHAT_FOR_PRIVATE==False:
			return super().mouseDoubleClickEvent(event)

		cursor = self.cursorForPosition(event.pos())
		text = cursor.block().text()
		pos_in_block = cursor.positionInBlock()
		
		for match in self.nick_pattern.finditer(text):
			cleaner_nick = self._clean_nick(match.group())
			clean_end = match.start() + len(cleaner_nick)
			if match.start() <= pos_in_block <= clean_end:
				nick = cleaner_nick

				if self.parent.window_type==CHANNEL_WINDOW:
					for n in self.parent.nicks:
						# If the word being double clicked on is in the local
						# nicklist, and it's not the client's nickname...
						if n.casefold()==nick.casefold() and n!=self.parent.client.nickname:
							# ...open a private chat window
							self.parent.parent.openPrivate(self.parent.client,n)
							return
				else:
					for n in self.parent.client.all_visible_nicknames:
						# If the word being double clicked on is in the global
						# nicklist, and it's not the client's nickname...
						if n.casefold()==nick.casefold() and n!=self.parent.client.nickname:
							if self.parent.window_type==PRIVATE_WINDOW:
								if n.casefold()!=self.parent.name.casefold():
									# ...open a private chat window
									self.parent.parent.openPrivate(self.parent.client,n)
									return
							else:
								# ...open a private chat window
								self.parent.parent.openPrivate(self.parent.client,n)
								return

		super().mouseDoubleClickEvent(event)
