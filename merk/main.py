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

import os
import sys

from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *
from PyQt5 import QtCore
from PyQt5.QtMultimedia import QSound

import twisted
import platform
import subprocess
import fnmatch
import time
import random
import zipfile
from datetime import datetime, timezone
import html

import emoji

from .resources import *
from . import config
from . import styles
from . import widgets
from . import render
from . import irc
from . import logs
from . import user
from . import plugins
from . import commands
from . import connection_script
from .dialog import *

class Merk(QMainWindow):

	# ===========
	# Constructor
	# ===========

	def __init__(
			self,
			app,
			configuration_location=None,
			configuration_directory_name=DEFAULT_CONFIGURATION_DIRECTORY,
			connection_info=None,
			application_font=None,
			channels=[],
			noexecute=False,
			donotsave=False,
			ontop=False,
			fullscreen=False,
			parent=None,
		):
		super(Merk, self).__init__(parent)

		# Save any arguments passed to the class
		self.app = app
		self.parent = parent
		self.configuration_location = configuration_location
		self.configuration_directory_name = configuration_directory_name
		self.application_font = application_font
		self.join_channels = channels
		self.noexecute = noexecute
		self.donotsave = donotsave
		self.ontop = ontop
		self.fullscreen = fullscreen

		self.event_filter = GlobalActivityFilter()
		QApplication.instance().installEventFilter(self.event_filter)

		commands.build_help_and_autocomplete()

		f = self.font()
		fm = QFontMetrics(f)
		config.FONT_HEIGHT = fm.height()

		if not test_if_window_background_is_light(self):
			self.checked_icon = DARK_CHECKED_ICON
			self.unchecked_icon = DARK_UNCHECKED_ICON
			self.round_checked_icon = DARK_ROUND_CHECKED_ICON
			self.round_unchecked_icon = DARK_ROUND_UNCHECKED_ICON
			self.options_icon = DARK_OPTIONS_ICON
			self.dark_mode = True
		else:
			self.checked_icon = CHECKED_ICON
			self.unchecked_icon = UNCHECKED_ICON
			self.round_checked_icon = ROUND_CHECKED_ICON
			self.round_unchecked_icon = ROUND_UNCHECKED_ICON
			self.options_icon = OPTIONS_ICON
			self.dark_mode = False

		# Set the application font
		self.app.setFont(self.application_font)

		# Set the widget font
		self.setFont(self.application_font)

		if not config.CURSOR_BLINK:
			QApplication.setCursorFlashTime(0)
		else:
			QApplication.setCursorFlashTime(config.CURSOR_BLINK_RATE)

		# Internal attributes
		self.quitting = {}
		self.hiding = {}
		self.scripts = {}
		self.reconnecting = {}
		self.is_hidden = False
		self.was_maximized = False
		self.maximized_window = None
		self.connected_to_something = False
		self.saved_window = None
		self.application_title_name = APPLICATION_NAME
		self.readme_window = None
		self.log_manager = None
		self.unread_messages = []
		self.current_window = None
		self.shortcuts = []
		self.hotkey_manager = None
		self.ignore_manager = None
		self.plugin_manager = None
		self.app_exiting = False
		self.unread_mentions = []
		self.tips = None
		self.executed_global = False
		self.at_least_one_window_has_spawned = False
		self.hostmasks = {}
		self.log_dump = {}
		self.log_dump_window = None
		self.multiple_servers = False
		self.recently_kicked = []
		self.initial_connections = 0

		self.resize_timer = QTimer(self)
		self.resize_timer.timeout.connect(self.on_resize_complete)
		self.resize_delay = WBAR_REBUILD_RESIZE_TIME

		# Create the central object of the client,
		# the MDI widget
		self.MDI = MdiArea(self)
		self.setCentralWidget(self.MDI)
		self.MDI.subWindowActivated.connect(self.merk_subWindowActivated)

		# Drag-n-drop for MERK scripts and Python files
		self.MDI.openPython.connect(self.openPythonEditor)
		self.MDI.openScript.connect(self.openEditor)

		# Set the background image of the MDI widget
		if self.dark_mode:
			backgroundPix = QPixmap(DARK_MDI_BACKGROUND)
		else:
			backgroundPix = QPixmap(MDI_BACKGROUND)
		backgroundBrush = QBrush(backgroundPix)
		self.MDI.setBackground(backgroundBrush)

		# Set the window title
		if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
			self.setWindowTitle(' ')
		else:
			self.setWindowTitle(self.application_title_name)
			
		self.setWindowIcon(QIcon(APPLICATION_ICON))

		if config.SAVE_MAIN_WINDOW_LOCATION:
			if config.MAIN_WINDOW_LOCATION[0]!=None and config.MAIN_WINDOW_LOCATION[1]!=None:
				try:
					self.move(config.MAIN_WINDOW_LOCATION[0], config.MAIN_WINDOW_LOCATION[1])
				except:
					pass

		if config.MAXIMIZE_ON_STARTUP:
			self.showMaximized()

		if config.ALWAYS_ON_TOP:
			self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)

		if self.ontop:
			if not config.ALWAYS_ON_TOP:
				self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)

		if config.SHOW_FULL_SCREEN:
			self.showFullScreen()

		if self.fullscreen:
			if not config.SHOW_FULL_SCREEN:
				self.showFullScreen()

		if config.SET_SUBWINDOW_ORDER.casefold()=='creation':
			self.MDI.setActivationOrder(QMdiArea.CreationOrder)
		elif config.SET_SUBWINDOW_ORDER.casefold()=='stacking':
			self.MDI.setActivationOrder(QMdiArea.StackingOrder)
		elif config.SET_SUBWINDOW_ORDER.casefold()=='activation':
			self.MDI.setActivationOrder(QMdiArea.ActivationHistoryOrder)
		else:
			# Default
			self.MDI.setActivationOrder(QMdiArea.CreationOrder)

		# Systray
		self.flash = QTimer(self)
		self.flash.timeout.connect(self.blink)
		self.alternate = False
		self.flash_time = config.FLASH_SYSTRAY_SPEED
		self.notifications = False

		self.tray_blank_icon = nocolorIcon()
		self.tray_icon = QIcon(APPLICATION_ICON)

		self.tray = QSystemTrayIcon() 
		self.tray.setIcon(self.tray_icon)
		self.tray.setToolTip(APPLICATION_NAME+" IRC Client")
		if config.SHOW_SYSTRAY_ICON==False:
			self.tray.setVisible(False)
		else:
			self.tray.setVisible(True)
		
		self.tray_notifications = []
		self.tray_width = self.width()
		self.tray_height = self.height()

		self.trayMenu = QMenu()
		self.tray.setContextMenu(self.trayMenu)

		self.buildSystrayMenu()

		self.tray.activated.connect(self.systray_clicked)

		if config.SHOW_SYSTRAY_ICON==False:
			self.tray.hide()

		# Build the main menu
		self.buildMenu()

		# Windowbar
		self.initWindowbar()

		# Application shortcuts
		self.new_connection_shortcut = QShortcut(QKeySequence("Ctrl+N"), self)
		self.new_connection_shortcut.activated.connect(self.connectMainMenu)

		self.log_manager_shortcut = QShortcut(QKeySequence("Ctrl+L"), self)
		self.log_manager_shortcut.activated.connect(self.menuExportLog)

		self.style_shortcut = QShortcut(QKeySequence("Ctrl+E"), self)
		self.style_shortcut.activated.connect(self.menuEditStyle)

		self.hotkey_shortcut = QShortcut(QKeySequence("Ctrl+H"), self)
		self.hotkey_shortcut.activated.connect(self.openHotkeys)

		self.ignore_shortcut = QShortcut(QKeySequence("Ctrl+I"), self)
		self.ignore_shortcut.activated.connect(self.openIgnore)

		if not config.APPLICATION_SHORTCUTS:
			self.style_shortcut.setEnabled(False)
			self.hotkey_shortcut.setEnabled(False)
			self.ignore_shortcut.setEnabled(False)
			self.new_connection_shortcut.setEnabled(False)
			self.log_manager_shortcut.setEnabled(False)
		else:
			self.new_connection_shortcut.setEnabled(True)
			self.log_manager_shortcut.setEnabled(True)

			if config.ENABLE_STYLE_EDITOR:
				self.style_shortcut.setEnabled(True)
			else:
				self.style_shortcut.setEnabled(False)

			if config.ENABLE_HOTKEYS:
				self.hotkey_shortcut.setEnabled(True)
			else:
				self.hotkey_shortcut.setEnabled(False)

			if config.ENABLE_IGNORE:
				self.ignore_shortcut.setEnabled(True)
			else:
				self.ignore_shortcut.setEnabled(False)

		# Tips 'n Tricks
		if config.SHOW_TIPS_AT_START: self.openTips()

		if connection_info:
			if isinstance(connection_info, list):
				if len(self.join_channels)>0:
					self.initial_connections = len(connection_info)
				for c in connection_info:
					self.connectToIrc(c)
			else:
				do_not_connect = False
				if connection_info.nickname==CONNECTION_MISSING_INFO_ERROR: do_not_connect = True
				if connection_info.nickname==CONNECTION_DIALOG_CANCELED: do_not_connect = True
				if not do_not_connect:
					if connection_info.nickname!=None:
						if len(self.join_channels)>0: self.initial_connections = 1
						self.connectToIrc(connection_info)

		self.client_uptime = 0
		self.uptimeTimer = UptimeHeartbeat()
		self.uptimeTimer.beat.connect(self.uptime_beat)
		self.uptimeTimer.start()

		# Load in plugins
		errors = plugins.load_plugins(self)
		if errors!=None:
			if len(errors)>0:
				msgBox = QMessageBox()
				msgBox.setIconPixmap(QPixmap(PLUGIN_ICON))
				msgBox.setWindowIcon(QIcon(APPLICATION_ICON))
				if len(errors)>1:
					msgBox.setText("There were errors loading plugins!")
				else:
					msgBox.setText("There was an error loading plugins!")
				msgBox.setInformativeText("\n".join(errors))
				msgBox.setWindowTitle("Plugin load error")
				msgBox.setStandardButtons(QMessageBox.Ok)
				msgBox.exec()

		# Finally, load in hotkeys
		errors = []
		for seq in config.HOTKEYS:
			r = self.add_shortcut(seq,config.HOTKEYS[seq])
			if r==BAD_SHORTCUT:
				errors.append(f"\"{seq}\" is not a valid key sequence")
			elif r==SHORTCUT_IN_USE:
				errors.append(f"\"{seq}\" is already in use as a shortcut")
		if len(errors)>0:
			msgBox = QMessageBox()
			msgBox.setIconPixmap(QPixmap(APPLICATION_ICON))
			msgBox.setWindowIcon(QIcon(APPLICATION_ICON))
			if len(errors)>1:
				msgBox.setText("There were errors loading hotkeys from the configuration file!")
			else:
				msgBox.setText("There was an error loading hotkeys from the configuration file!")
			msgBox.setInformativeText("\n".join(errors))
			msgBox.setWindowTitle("Hotkey load error")
			msgBox.setStandardButtons(QMessageBox.Ok)
			msgBox.exec()

	def save_config(self):
		config.save_settings(config.CONFIG_FILE)

	def window_interacted_with(self):

		if config.USE_AUTOAWAY:
			if config.APP_INTERACTION_CANCELS_AUTOAWAY:

				listOfConnections = {}
				for i in irc.CONNECTIONS:
					add_to_list = True
					for j in self.hiding:
						if self.hiding[j] is irc.CONNECTIONS[i]: add_to_list = False
					for j in self.quitting:
						if irc.CONNECTIONS[i].client_id == j: add_to_list = False
					if add_to_list: listOfConnections[i] = irc.CONNECTIONS[i]

				if len(listOfConnections)==0: return

				for i in listOfConnections:
					client = listOfConnections[i]

					if client.autoaway:
						client.back()

					client.last_interaction = 0

	def save_shortcuts(self):
		config.HOTKEYS = {}
		for e in self.shortcuts:
			config.HOTKEYS[e[0]]=e[2]
		self.save_config()

	def add_shortcut(self,keys,script):
		if not is_valid_shortcut_sequence(keys): return BAD_SHORTCUT
		ks = QKeySequence(keys)
		if ks.isEmpty(): return BAD_SHORTCUT
		if len(script.strip())==0: return BAD_SHORTCUT

		for w in QApplication.topLevelWidgets():
			for other in w.findChildren(QShortcut):
				if ks == other.key():
					if other.isEnabled():
						return SHORTCUT_IN_USE

		x = QShortcut(ks, self)
		x.activated.connect(lambda u=script: self.execute_shortcut(u))
		x.shortcutContext = Qt.WindowShortcut
		e = [keys,x,script]
		self.shortcuts.append(e)

		if self.hotkey_manager!=None:
			self.hotkey_manager.refresh()

		return GOOD_SHORTCUT

	def is_shortcut(self,keys):
		for e in self.shortcuts:
			if e[0].casefold()==keys.casefold(): return True
		return False

	def remove_shortcut(self,keys):
		copy = []
		ds = None
		for e in self.shortcuts:
			if e[0].casefold()==keys.casefold():
				e[1].setEnabled(False)
				e[1].setKey(QKeySequence())
				ds = e[1]
			else:
				copy.append(e)
		self.shortcuts = list(copy)
		del ds

		if self.hotkey_manager!=None:
			self.hotkey_manager.refresh()

	def remove_all_shortcuts(self):
		for e in self.shortcuts:
			e[1].setEnabled(False)
			e[1].setKey(QKeySequence())
		self.shortcuts = []

		if self.hotkey_manager!=None:
			self.hotkey_manager.refresh()

	def list_all_shortcuts(self):
		ret = []
		for e in self.shortcuts:
			e = f"{e[0]} executes {e[2]}"
			ret.append(e)
		return ret

	def execute_shortcut(self,script):
		if not config.ENABLE_HOTKEYS: return
		w = self.MDI.activeSubWindow()
		if w:
			c = w.widget()
			if hasattr(c,"window_type"):
				if c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW or c.window_type==CHANNEL_WINDOW:
					c.handleHotkeyCommand(script)

	def uptime_beat(self):
		self.client_uptime = self.client_uptime + 1
		plugins.call(self,"ctick",uptime=self.client_uptime)

	# Windowbar

	def resizeEvent(self, event):
		super().resizeEvent(event)
		self.resize_timer.start(self.resize_delay)

	def on_resize_complete(self):
		self.resize_timer.stop()
		self.buildWindowbar()

	def initWindowbar(self):

		# Build the main menu
		self.buildMenu()

		if hasattr(self,"windowbar"): self.removeToolBar(self.windowbar)

		if hasattr(self,"menuTool"):
			self.insertToolBarBreak(self.menuTool)

		self.addToolBarBreak(Qt.TopToolBarArea)

		self.windowbar = widgets.menubar.generate_window_toolbar(self)
		self.windowbar.setMovable(config.WINDOWBAR_CAN_FLOAT)
		if config.WINDOWBAR_TOP_OF_SCREEN:
			self.addToolBar(Qt.TopToolBarArea,self.windowbar)
		else:
			self.addToolBar(Qt.BottomToolBarArea,self.windowbar)

		f = self.font()
		fm = QFontMetrics(f)
		fheight = fm.height()
			
		self.windowbar.setFixedHeight(fheight+WINDOWBAR_ADDON_HEIGHT)

		self.windowbar.hide()

		self.buildWindowbar()

	def size_of_list(self,wl):
		window_titles = []
		for window in wl:
			if hasattr(window,"widget"):
				c = window.widget()
				window_titles.append(c.name)
		all_windows = ' '.join(window_titles)
		fm = QFontMetrics(self.font())
		window_width = fm.horizontalAdvance(all_windows) + (len(wl) * 20)
		if config.WINDOWBAR_SHOW_ICONS: window_width = window_width + (len(wl)*16)

		return window_width

	def raw_size_of_list(self,wl):
		all_windows = ' '.join(wl)
		fm = QFontMetrics(self.font())
		window_width = fm.horizontalAdvance(all_windows) + (len(wl) * 20)
		if config.WINDOWBAR_SHOW_ICONS: window_width = window_width + (len(wl)*16)

		return window_width

	def split_up_windowbar(self,windows):
		# Get length of entries
		window_width = self.size_of_list(windows)
		if self.width()>window_width:
			return [ windows, [] ]

		full = []
		abbv = []
		window_titles = []
		for window in windows:
			if hasattr(window,"widget"):
				c = window.widget()
				window_titles.append(c.name)

				if self.raw_size_of_list(window_titles)<(self.width()*WINDOWBAR_SPILLOVER_TRIGGER_SIZE):
					full.append(window)
				else:
					abbv.append(window)
		return [full,abbv]

	def buildWindowbar(self):

		if not hasattr(self,"windowbar"): return

		if config.SHOW_WINDOWBAR==False:
			self.windowbar.hide()
			return

		self.windowbar.clear()

		self.windowbar.setMovable(config.WINDOWBAR_CAN_FLOAT)

		# Check to see if the windowbar is floating; if it
		# is, we won't place the spacers
		is_floating = False
		if self.windowbar.isFloating(): is_floating = True

		listOfConnections = {}
		for i in irc.CONNECTIONS:
			add_to_list = True
			for j in self.hiding:
				if self.hiding[j] is irc.CONNECTIONS[i]: add_to_list = False
			for j in self.quitting:
				if irc.CONNECTIONS[i].client_id == j: add_to_list = False
			if add_to_list: listOfConnections[i] = irc.CONNECTIONS[i]

		if len(listOfConnections)==0: self.connected_to_something = False

		window_list = []
		for i in listOfConnections:
			entry = listOfConnections[i]

			if config.WINDOWBAR_INCLUDE_SERVERS:
				w = self.getServerSubWindow(entry)
				if hasattr(w,"isVisible"):
					if config.SHOW_HIDDEN_SERVER_WINDOWS_IN_WINDOWBAR:
						window_list.append(self.getServerSubWindow(entry))
					else:
						if w.isVisible():
							window_list.append(self.getServerSubWindow(entry))

			if config.WINDOWBAR_INCLUDE_LIST:
				w = self.getServerSubWindow(entry)
				if hasattr(w,"widget"):
					c = w.widget()
					if c.client.channel_list_window!=None:
						if self.hasSubWindow(c.client.channel_list_window):
							window_list.append(c.client.channel_list_window)
			
			for window in self.getAllSubChatWindows(entry):
				if hasattr(window,"widget"):
					c = window.widget()
					if c.window_type==CHANNEL_WINDOW:
						if config.WINDOWBAR_INCLUDE_CHANNELS:
							if config.SHOW_HIDDEN_CHANNEL_WINDOWS_IN_WINDOWBAR:
								window_list.append(window)
							else:
								if window.isVisible():
									window_list.append(window)
					elif c.window_type==PRIVATE_WINDOW:
						if config.WINDOWBAR_INCLUDE_PRIVATE:
							if config.SHOW_HIDDEN_PRIVATE_WINDOWS_IN_WINDOWBAR:
								window_list.append(window)
							else:
								if window.isVisible():
									window_list.append(window)

		if config.WINDOWBAR_INCLUDE_EDITORS:
			for window in self.getAllEditorWindows():
				window_list.append(window)

		if config.WINDOWBAR_INCLUDE_MANAGER:
			if self.log_manager!=None:
				if self.log_manager.isVisible():
					window_list.append(self.log_manager)

		if config.WINDOWBAR_INCLUDE_README:
			if self.readme_window!=None:
				if self.readme_window.isVisible():
					window_list.append(self.readme_window)

		if config.HIDE_WINDOWBAR_IF_EMPTY:
			if len(window_list)>0:
				self.windowbar.show()
			else:
				self.windowbar.hide()
				return
		else:
			self.windowbar.show()
			if len(window_list)==0: return

		if not is_floating:
			if config.WINDOWBAR_JUSTIFY.casefold()=='center' or config.WINDOWBAR_JUSTIFY.casefold()=='right':
				widgets.menubar.add_toolbar_stretch(self.windowbar)

		# Sort entries in the windowbar based on the config
		# If we end up with an invalid sorting type, then
		# just set it to the default and save
		if config.WINDOWBAR_SORT.casefold()=='reverse':
			# Reverse creation order
			window_list = list(reversed(window_list))
		elif config.WINDOWBAR_SORT.casefold()=='alpha':
			# Alphabetical order
			window_list = sorted(window_list, key=lambda obj: re.sub(r"[#\&\!\+]", "", obj.widget().name.casefold()))
		elif config.WINDOWBAR_SORT.casefold()=='ralpha':
			# Reverse alphabetical order
			window_list = sorted(window_list, reverse=True, key=lambda obj: re.sub(r"[#\&\!\+]", "", obj.widget().name.casefold()))
		elif config.WINDOWBAR_SORT.casefold()=='creation':
			# The default, do nothing
			pass
		else:
			# Invalid setting, so set the default and save
			config.WINDOWBAR_SORT = 'creation'
			self.save_config()

		# Rearrange the windowlist so that the current
		# window is always first
		if config.ALWAYS_SHOW_CURRENT_WINDOW_FIRST:
			x = self.MDI.activeSubWindow()
			rearranged = []
			for w in window_list:
				if w==x:
					rearranged.insert(0,w)
				else:
					rearranged.append(w)
			window_list = rearranged

		te = self.split_up_windowbar(window_list)
		
		full_display = te[0]
		partial_display = te[1]

		# Make sure the current active window is
		# in the full display list if it's not first
		if not config.ALWAYS_SHOW_CURRENT_WINDOW_FIRST:
			x = self.MDI.activeSubWindow()
			aw = 0
			domove = False
			for w in partial_display:
				if w==x:
					full_display.append(partial_display.pop(aw))
					domove = True
				aw = aw + 1
			if domove: partial_display.append(full_display.pop(0))
		
		button_list = []

		# Add all the windows in the "full display"
		for window in full_display:
			if hasattr(window,"widget"):
				c = window.widget()

				do_pulse = False
				do_mention = False

				if c.window_type==CHANNEL_WINDOW:
					icon = CHANNEL_MENU_ICON
					wname = c.name
					if c.client.hostname:
						serv_name = name = c.client.hostname
					else:
						serv_name = f"{c.client.server}:{entry.port}"

					if c.client.network:
						serv_name = f"{serv_name} ({c.client.network})"
					if self.has_unread_messages(c.client,c.name): do_pulse = True
					if self.has_unread_mentions(c.client,c.name): do_mention = True
				elif c.window_type==PRIVATE_WINDOW:
					icon = PRIVATE_WINDOW_ICON
					wname = c.name
					if c.client.hostname:
						serv_name = name = c.client.hostname
					else:
						serv_name = f"{c.client.server}:{entry.port}"

					if c.client.network:
						serv_name = f"{serv_name} ({c.client.network})"
					if self.has_unread_messages(c.client,c.name): do_pulse = True
					if self.has_unread_mentions(c.client,c.name): do_mention = True
				elif c.window_type==SERVER_WINDOW:
					icon = CONSOLE_WINDOW_ICON
					wname = c.name
					if c.client.hostname:
						serv_name = name = c.client.hostname
					else:
						serv_name = f"{c.client.server}:{entry.port}"

					if hasattr(c.client,"network"):
						if c.client.network:
							serv_name = f"{serv_name} ({c.client.network})"
				elif c.window_type==EDITOR_WINDOW:
					icon = SCRIPT_MENU_ICON
					sname = f"{APPLICATION_NAME}"
					if hasattr(c,"python"):
						if c.python:
							icon = PYTHON_ICON
							sname = "Python"
					if c.editing_user_script:
						wname = c.current_user_script
						serv_name = c.current_user_script
					else:
						if c.filename==None:
							wname = f"Untitled {sname} script"
							serv_name = "Unsaved"
						else:
							wname = os.path.basename(c.filename)
							serv_name = c.filename
				elif c.window_type==LIST_WINDOW:
					icon = SEARCH_ICON
					serv_name = "Channel list"
					if c.client.hostname:
						wname = f"{c.client.hostname} channel list"
						serv_name = c.client.hostname
					else:
						wname = f"{c.client.server}:{entry.port} channel list"
						serv_name = f"{c.client.server}:{entry.port}"
				elif c.window_type==LOG_MANAGER_WINDOW:
					icon = LOG_MENU_ICON
					serv_name = "Logs"
					wname = "Logs"
					if c.target!=None:
						wname = f"Logs ({c.target})"
						serv_name = f"Logs ({c.target})"
				elif c.window_type==README_WINDOW:
					icon = README_MENU_ICON
					serv_name = c.name
					wname = c.name

				if config.WINDOWBAR_SHOW_ICONS:
					button = widgets.menubar.get_icon_windowbar_button(icon,wname)
				else:
					button = widgets.menubar.get_windowbar_button(wname)
				button.setWindow(window)
				button.clicked.connect(lambda u=window: self.showSubWindow(u))
				if config.WINDOWBAR_DOUBLECLICK_TO_SHOW_MAXIMIZED:
					button.doubleClicked.connect(lambda u=window: self.showSubWindowMaximized(u))
				else:
					button.doubleClicked.connect(lambda u=window: self.showSubWindow(u))
				if c.window_type==LOG_MANAGER_WINDOW:
					if config.WINDOWBAR_DOUBLECLICK_TO_SHOW_MAXIMIZED:
						button.doubleClicked.connect(self.menuExportLogMaxBar)
					else:
						button.doubleClicked.connect(self.menuExportLogBar)
				if c.window_type==CHANNEL_WINDOW:
					if config.WINDOWBAR_TOPIC_IN_TOOLTIP:
						if c.channel_topic!='':
							button.setToolTip(f'<div style="white-space:normal;">{html.escape(strip_color(c.channel_topic))}</div>')
						else:
							button.setToolTip(serv_name)
					else:
						button.setToolTip(serv_name)
				if c.window_type==PRIVATE_WINDOW:
					button.setToolTip(serv_name)
				if c.window_type==EDITOR_WINDOW:
					button.setToolTip(serv_name)
				if c.window_type==SERVER_WINDOW:
					button.setToolTip(serv_name)
				if c.window_type==EDITOR_WINDOW:
					button.setToolTip(wname)
				if c.window_type==LIST_WINDOW:
					button.setToolTip(serv_name)
				if c.window_type==LOG_MANAGER_WINDOW:
					button.setToolTip(serv_name)
				if c.window_type==README_WINDOW:
					button.setToolTip(serv_name)

				if not config.ALWAYS_SHOW_CURRENT_WINDOW_FIRST:
					if window == self.MDI.activeSubWindow():
						font = button.font()
						if config.WINDOWBAR_BOLD_ACTIVE_WINDOW: font.setBold(True)
						if config.WINDOWBAR_ITALICS_ACTIVE_WINDOW: font.setItalic(True)
						if config.WINDOWBAR_UNDERLINE_ACTIVE_WINDOW: font.setUnderline(True)
						button.setFont(font)

				button_list.append(button)

				if config.WINDOWBAR_SHOW_UNREAD_MESSAGES:
					if do_pulse: button.pulse()

				if config.WINDOWBAR_SHOW_UNREAD_MENTIONS:
					if do_mention: button.pulse()

		# If we're in a lot of channels, then we
		# do the windows in the "icon only" display
		for window in partial_display:
			if hasattr(window,"widget"):
				c = window.widget()

				do_pulse = False
				do_mention = False

				if c.window_type==CHANNEL_WINDOW:
					icon = CHANNEL_MENU_ICON
					wname = c.name
					if c.client.hostname:
						serv_name = name = c.client.hostname
					else:
						serv_name = f"{c.client.server}:{entry.port}"

					if c.client.network:
						serv_name = f"{serv_name} ({c.client.network})"
					if self.has_unread_messages(c.client,c.name): do_pulse = True
					if self.has_unread_mentions(c.client,c.name): do_mention = True

				elif c.window_type==PRIVATE_WINDOW:
					icon = PRIVATE_WINDOW_ICON
					wname = c.name
					if c.client.hostname:
						serv_name = name = c.client.hostname
					else:
						serv_name = f"{c.client.server}:{entry.port}"

					if c.client.network:
						serv_name = f"{serv_name} ({c.client.network})"
					if self.has_unread_messages(c.client,c.name): do_pulse = True
					if self.has_unread_mentions(c.client,c.name): do_mention = True
				elif c.window_type==SERVER_WINDOW:
					icon = CONSOLE_WINDOW_ICON
					wname = c.name
					if c.client.hostname:
						serv_name = name = c.client.hostname
					else:
						serv_name = f"{c.client.server}:{entry.port}"

					if c.client.network:
						serv_name = f"{serv_name} ({c.client.network})"
				elif c.window_type==EDITOR_WINDOW:
					icon = SCRIPT_MENU_ICON
					sname = f"{APPLICATION_NAME}"
					if hasattr(c,"python"):
						if c.python:
							icon = PYTHON_ICON
							sname = "Python"
					if c.editing_user_script:
						wname = c.current_user_script
						serv_name = c.current_user_script
					else:
						if c.filename==None:
							wname = f"Untitled {sname} script"
							serv_name = "Unsaved"
						else:
							wname = os.path.basename(c.filename)
							serv_name = c.filename
				elif c.window_type==LIST_WINDOW:
					icon = SEARCH_ICON
					serv_name = "Channel list"
					if c.client.hostname:
						wname = name = f"{c.client.hostname} channel list"
					else:
						wname = f"{c.client.server}:{entry.port} channel list"

					if c.client.network:
						serv_name = f"{serv_name} ({c.client.network})"
				elif c.window_type==LOG_MANAGER_WINDOW:
					icon = LOG_MENU_ICON
					serv_name = "Logs"
					wname = "Logs"
					if c.target!=None:
						wname = f"Logs ({c.target})"
						serv_name = f"Logs ({c.target})"
				elif c.window_type==README_WINDOW:
					icon = README_MENU_ICON
					serv_name = c.name
					wname = c.name

				button = widgets.menubar.get_icon_only_toolbar_button(icon)
				button.setWindow(window)
				button.clicked.connect(lambda u=window: self.showSubWindow(u))
				if config.WINDOWBAR_DOUBLECLICK_TO_SHOW_MAXIMIZED:
					button.doubleClicked.connect(lambda u=window: self.showSubWindowMaximized(u))
				else:
					button.doubleClicked.connect(lambda u=window: self.showSubWindow(u))
				if c.window_type==LOG_MANAGER_WINDOW:
					if config.WINDOWBAR_DOUBLECLICK_TO_SHOW_MAXIMIZED:
						button.doubleClicked.connect(self.menuExportLogMaxBar)
					else:
						button.doubleClicked.connect(self.menuExportLogBar)
				if c.window_type==CHANNEL_WINDOW:
					if config.WINDOWBAR_TOPIC_IN_TOOLTIP:
						if c.channel_topic!='':
							button.setToolTip(f'<div style="white-space:normal;">{html.escape(strip_color(c.channel_topic))}</div>')
						else:
							button.setToolTip(f"{c.name}\n{serv_name}")
					else:
						button.setToolTip(f"{c.name}\n{serv_name}")
				if c.window_type==PRIVATE_WINDOW:
					button.setToolTip(serv_name)
					button.setToolTip(f"{c.name}\n{serv_name}")
				if c.window_type==EDITOR_WINDOW:
					button.setToolTip(f"{c.name}\n{serv_name}")
				if c.window_type==SERVER_WINDOW:
					button.setToolTip(serv_name)
				if c.window_type==EDITOR_WINDOW:
					button.setToolTip(wname)
				if c.window_type==LIST_WINDOW:
					button.setToolTip(wname)
				if c.window_type==LOG_MANAGER_WINDOW:
					button.setToolTip(wname)
				if c.window_type==README_WINDOW:
					button.setToolTip(wname)

				button_list.append(button)

				if config.WINDOWBAR_SHOW_UNREAD_MESSAGES:
					if do_pulse: button.pulse()

				if config.WINDOWBAR_SHOW_UNREAD_MENTIONS:
					if do_mention: button.pulse()

		if config.ALWAYS_SHOW_CURRENT_WINDOW_FIRST:
			if len(button_list)>0:
				font = button_list[0].font()
				if config.WINDOWBAR_BOLD_ACTIVE_WINDOW: font.setBold(True)
				if config.WINDOWBAR_ITALICS_ACTIVE_WINDOW: font.setItalic(True)
				if config.WINDOWBAR_UNDERLINE_ACTIVE_WINDOW: font.setUnderline(True)
				button_list[0].setFont(font)

		if len(button_list)>0:
			for b in button_list:
				self.windowbar.addWidget(b)
		else:
			self.windowbar.hide()

		if not is_floating:
			if config.WINDOWBAR_JUSTIFY.casefold()=='center':
				widgets.menubar.add_toolbar_stretch(self.windowbar)
		else:
			widgets.menubar.add_toolbar_spacer(self.windowbar)

		self.windowbar.topLevelChanged.connect(self.windowDocked)

	def windowDocked(self,is_floating):
		if not is_floating:
			p = self.toolBarArea(self.windowbar)
			if p == Qt.TopToolBarArea:
				# it's at the top
				config.WINDOWBAR_TOP_OF_SCREEN = True
				self.save_config()
			else:
				# it's at the bottom
				config.WINDOWBAR_TOP_OF_SCREEN = False
				self.save_config()

		# Rebuild the windowbar
		self.buildWindowbar()

	# SYSTRAY MENU

	def show_notifications(self,note=''):
		if config.FLASH_SYSTRAY_NOTIFICATION:
			if self.is_hidden:
				self.notifications = True
				if config.FLASH_SYSTRAY_LIST:
					if note!='':
						if not note in self.tray_notifications:
							self.tray_notifications.append(note)
					if len(self.tray_notifications)>0:
						self.tray.setToolTip("\n".join(self.tray_notifications))
				if not self.flash.isActive():
					self.flash.start(self.flash_time)
			else:
				self.notifications = False
		else:
			self.notifications = False

	def hide_notifications(self):
		self.notifications = False
		self.tray.setIcon(self.tray_icon)
		self.tray_notifications = []
		self.tray.setToolTip(APPLICATION_NAME+" IRC client")

	def blink(self):
		if self.notifications==False:
			self.flash.stop()
			self.tray.setIcon(self.tray_icon)
			return
		if self.alternate:
			self.tray.setIcon(self.tray_blank_icon)
			self.flash.start(self.flash_time)
			self.alternate = False
		else:
			self.tray.setIcon(self.tray_icon)
			self.flash.start(self.flash_time)
			self.alternate = True

	def systray_clicked(self,reason):
		if reason == QSystemTrayIcon.Trigger:
			if config.CLICK_SYSTRAY_ICON_TO_TOGGLE_VISIBILITY:
				if self.is_hidden:
					self.toggleHide()
					if self.was_maximized:
						self.showMaximized()
					else:
						self.showNormal()
				else:
					self.toggleHide()

	def changeEvent(self, event):
		if event.type() == QEvent.WindowStateChange:
			if self.windowState() & Qt.WindowMinimized:
				if config.MINIMIZE_TO_SYSTRAY==True:
					if config.SHOW_SYSTRAY_ICON==True:
						self.toggleHide()
		super().changeEvent(event)

	def toggleHide(self):
		if not config.MINIMIZE_TO_SYSTRAY: return
		if self.is_hidden:
			self.show()
			self.resize(self.tray_width,self.tray_height)
			self.is_hidden = False
			self.hide_notifications()

			if self.maximized_window!=None:
				self.maximized_window.showMaximized()
				if self.was_maximized:
					self.showNormal()
					self.showMaximized()
		else:
			if self.isMaximized():
				self.was_maximized = True
			if self.isMinimized():
				self.was_maximized = False
			active_subwindow = self.MDI.activeSubWindow()
			if active_subwindow:
				if active_subwindow.windowState() & QtCore.Qt.WindowMaximized:
					self.maximized_window = active_subwindow
				else:
					self.maximized_window = None
			else:
				self.maximized_window = None

			self.tray_width = self.width()
			self.tray_height = self.height()

			self.hide()
			self.is_hidden = True
		self.buildSystrayMenu()

	def open_folder(self,path):
		abs_path = os.path.abspath(path)

		url = QUrl.fromLocalFile(abs_path)
		QDesktopServices.openUrl(url)

	def refreshAllInfoMenus(self):
		windows = self.getAllServerWindows()
		for w in windows:
			c = w.widget()
			if c.client.client_id in self.quitting: continue
			c.refreshInfoMenu()

	def buildSystrayMenu(self):

		if config.SYSTRAY_MENU==False:
			self.trayMenu.clear()
			self.tray.setContextMenu(None)
			return

		self.tray.setContextMenu(self.trayMenu)

		self.trayMenu.clear()

		am = self.trayMenu.addMenu(QIcon(APPLICATION_ICON),f"{APPLICATION_NAME} IRC Client")

		entry = QAction(QIcon(CONNECT_MENU_ICON),f"Connect to an IRC server",self)
		entry.triggered.connect(self.connectMainMenu)
		am.addAction(entry)

		if config.MINIMIZE_TO_SYSTRAY:
			if self.is_hidden:
				entry = QAction(QIcon(WINDOW_ICON),"Show window",self)
			else:
				entry = QAction(QIcon(HIDE_WINDOW_ICON),"Hide window",self)
			entry.triggered.connect(self.toggleHide)
			am.addAction(entry)

		entry = QAction(QIcon(SETTINGS_MENU_ICON),f"Settings",self)
		entry.triggered.connect(self.openSettings)
		am.addAction(entry)

		sm = am.addMenu(QIcon(PDF_MENU_ICON),"Documentation")

		entry = QAction(QIcon(PDF_MENU_ICON),f"{APPLICATION_NAME} User Guide",self)
		entry.triggered.connect(self.openScripting)
		sm.addAction(entry)

		entry = QAction(QIcon(PDF_MENU_ICON),f"RFC 1459",self)
		entry.triggered.connect(self.open1459)
		sm.addAction(entry)

		entry = QAction(QIcon(PDF_MENU_ICON),f"RFC 2812",self)
		entry.triggered.connect(self.open2812)
		sm.addAction(entry)

		sm = am.addMenu(QIcon(FOLDER_ICON),"Directories")

		if not is_running_from_pyinstaller():
			entry = QAction(QIcon(APPLICATION_ICON),APPLICATION_NAME+" installation",self)
			entry.triggered.connect((lambda : self.open_folder(INSTALL_DIRECTORY)))
			sm.addAction(entry)
		else:
			entry = QAction(QIcon(APPLICATION_ICON),APPLICATION_NAME+" installation",self)
			entry.triggered.connect((lambda : self.open_folder(os.path.dirname(sys.executable))))
			sm.addAction(entry)

		entry = QAction(QIcon(SETTINGS_MENU_ICON),"Settings directory",self)
		entry.triggered.connect((lambda : self.open_folder(config.CONFIG_DIRECTORY)))
		sm.addAction(entry)

		entry = QAction(QIcon(STYLE_MENU_ICON),"Styles directory",self)
		entry.triggered.connect((lambda : self.open_folder(styles.STYLE_DIRECTORY)))
		sm.addAction(entry)

		entry = QAction(QIcon(LOG_MENU_ICON),"Logs directory",self)
		entry.triggered.connect((lambda : self.open_folder(logs.LOG_DIRECTORY)))
		sm.addAction(entry)

		entry = QAction(QIcon(PLUGIN_ICON),"Plugins directory",self)
		entry.triggered.connect((lambda : self.open_folder(plugins.PLUGIN_DIRECTORY)))
		sm.addAction(entry)

		entry = QAction(QIcon(SCRIPT_MENU_ICON),"Scripts directory",self)
		entry.triggered.connect((lambda : self.open_folder(commands.SCRIPTS_DIRECTORY)))
		sm.addAction(entry)

		self.trayLinks = am.addMenu(QIcon(LINK_MENU_ICON),"Links")

		entry = QAction(QIcon(LINK_MENU_ICON),f"{APPLICATION_NAME} source code",self)
		entry.triggered.connect(lambda state,u=APPLICATION_SOURCE: self.openLinkInBrowser(u))
		self.trayLinks.addAction(entry)

		entry = QAction(QIcon(LINK_MENU_ICON),"GPL v3",self)
		entry.triggered.connect(lambda state,u="https://www.gnu.org/licenses/gpl-3.0.en.html": self.openLinkInBrowser(u))
		self.trayLinks.addAction(entry)

		entry = QAction(QIcon(LINK_MENU_ICON),"Emoji shortcodes",self)
		entry.triggered.connect(lambda state,u="https://carpedm20.github.io/emoji/all.html?enableList=enable_list_alias": self.openLinkInBrowser(u))
		self.trayLinks.addAction(entry)

		entry = QAction(QIcon(LINK_MENU_ICON),"ASCIImoji shortcodes",self)
		entry.triggered.connect(lambda state,u="https://asciimoji.com/": self.openLinkInBrowser(u))
		self.trayLinks.addAction(entry)

		am.addSeparator()

		entry = QAction(QIcon(APPLICATION_ICON),f"About {APPLICATION_NAME} {APPLICATION_VERSION}",self)
		entry.triggered.connect(self.showAbout)
		am.addAction(entry)

		if self.connected_to_something:
			if self.multiple_servers:
				entry = QAction(QIcon(DISCONNECT_WINDOW_ICON),f"Disconnect from all servers",self)
			else:
				entry = QAction(QIcon(DISCONNECT_WINDOW_ICON),f"Disconnect from server",self)
			entry.triggered.connect(self.disconnectAllMainMenu)
			am.addAction(entry)

		entry = QAction(QIcon(QUIT_ICON),f"Quit {APPLICATION_NAME}",self)
		entry.triggered.connect(self.close)
		am.addAction(entry)

		if config.SHOW_CONNECTIONS_IN_SYSTRAY_MENU:

			windows = self.getAllServerWindows()
			clean = []
			for w in windows:
				c = w.widget()
				if c.client.client_id in self.quitting: continue
				clean.append(w)
			windows = clean

			listOfConnections = {}
			for i in irc.CONNECTIONS:
				add_to_list = True
				for j in self.hiding:
					if self.hiding[j] is irc.CONNECTIONS[i]: add_to_list = False
				for j in self.quitting:
					if irc.CONNECTIONS[i].client_id == j: add_to_list = False
				if add_to_list: listOfConnections[i] = irc.CONNECTIONS[i]

			if len(listOfConnections)>0:

				self.trayMenu.addSeparator()

				for i in listOfConnections:
					entry = listOfConnections[i]
					if entry.hostname:
						name = entry.hostname
					else:
						name = f"{entry.server}:{entry.port}"

					sw = self.getServerSubWindow(entry)
					wl = self.getAllSubChatWindows(entry)
					total = self.getAllSubWindows(entry)

					if len(total)>0:
						if hasattr(sw,"widget"):

							sm = self.trayMenu.addMenu(QIcon(SERVER_ICON),name)

							c = sw.widget()

							if hasattr(c.client,"network"):
								mynet = c.client.network
							else:
								mynet = config.UNKNOWN_NETWORK_NAME

							disco = QAction(QIcon(DISCONNECT_WINDOW_ICON),f"Disconnect from {name}",self)
							disco.triggered.connect(c.disconnect)

							if config.SHOW_LINKS_TO_NETWORK_WEBPAGES:
								if mynet.casefold()!=config.UNKNOWN_NETWORK_NAME.casefold():
									netlink = get_network_link(mynet)
									if netlink!=None:
										entry = QAction(QIcon(NETWORK_MENU_ICON),f"{mynet} website",self)
										entry.triggered.connect(lambda state,u=netlink: self.openLinkInBrowser(u))
										sm.addAction(entry)

							if config.SHOW_JOIN_IN_SYSTRAY_MENU:
								entry = QAction(QIcon(CHANNEL_MENU_ICON),"Join channel",self)
								entry.triggered.connect(c.joinChannel)
								sm.addAction(entry)

								if not c.client.registered: entry.setEnabled(False)

							if config.SHOW_NICK_IN_SYSTRAY_MENU:
								entry = QAction(QIcon(USER_MENU_ICON),"Change nickname",self)
								entry.triggered.connect(c.changeNick)
								sm.addAction(entry)

								if not c.client.registered: entry.setEnabled(False)

							if config.SHOW_AWAY_IN_SYSTRAY_MENU:
								if c.client.is_away:
									entry = QAction(QIcon(GO_BACK_ICON),"Set status to \"back\"",self)
								else:
									entry = QAction(QIcon(GO_AWAY_ICON),"Set status to \"away\"",self)
								entry.triggered.connect(c.changeAway)
								sm.addAction(entry)

								if not c.client.registered: entry.setEnabled(False)

							sm.addAction(disco)

							sm.addSeparator()

							entry = QAction(QIcon(CONSOLE_WINDOW_ICON),name,self)
							entry.triggered.connect(lambda state,u=sw: self.systrayShowWindow(u))
							sm.addAction(entry)

							for w in wl:
								c = w.widget()

								if c.window_type==CHANNEL_WINDOW:
									icon = CHANNEL_MENU_ICON
								elif c.window_type==PRIVATE_WINDOW:
									icon = PRIVATE_WINDOW_ICON

								entry = QAction(QIcon(icon),c.name,self)
								entry.triggered.connect(lambda state,u=w: self.systrayShowWindow(u))
								sm.addAction(entry)


	def systrayShowWindow(self,window):
		if self.is_hidden: self.toggleHide()
		if self.isMaximized():
			self.showMaximized()
		else:
			self.showNormal()
		self.showSubWindow(window)
		window.showMaximized()

	# |==================|
	# | BEGIN IRC EVENTS |
	# |==================|

	def connectionMade(self,client):
		w = self.newServerWindow(f"{client.server}:{client.port}",client)
		c = w.widget()
		t = Message(SYSTEM_MESSAGE,'',f"Connecting to {client.server}:{client.port}...")
		c.writeText(t)

		client.reset_environment()

		plugins.call(self,"connecting",client=client)

	def connectionLost(self,client):

		# Attempt to save the HTML log dump, so that it
		# can be viewed from some dialogs
		w = self.getServerWindow(client)
		if w:
			try:
				background,foreground = styles.parseBackgroundAndForegroundColor(w.style["all"])
				log_dump = f'<body style="background-color: {background}; color: {foreground}">'+w.chat.toHtml()+'</body>'
				self.log_dump[f"{client.client_id}"] = log_dump
			except:
				self.log_dump[f"{client.client_id}"] = "Server log not found"
		else:
			self.log_dump[f"{client.client_id}"] = "Server log not found"

		# Close all subwindows associated with the client
		windows = self.getAllSubWindows(client)
		for w in windows:
			if hasattr(w,"widget"):
				if hasattr(w.widget(),"force_close"):
					w.widget().force_close = True
			w.close()

		plugins.call(self,"lost",client=client)

		# Build the "Windows" menu
		self.buildWindowsMenu()

		# Trigger notifications
		if client.hostname:
			sname = client.hostname
		else:
			sname = f"{client.server}:{client.port}"
		try:
			if config.FLASH_SYSTRAY_DISCONNECT: self.show_notifications(f"Connection to {sname} lost")
		except:
			pass

		try:
			if config.SOUND_NOTIFICATIONS:
				if config.SOUND_NOTIFICATION_DISCONNECT:
					QSound.play(config.SOUND_NOTIFICATION_FILE)
		except:
			pass

		if len(self.getAllServerWindows())==0: self.connected_to_something = False

	def signedOn(self,client):

		self.connected_to_something = True

		w = self.getServerWindow(client)
		if w:
			if client.hostname:
				w.name = client.hostname

			w.updateTitle()

			w.nick_button.setEnabled(True)
			w.join_button.setEnabled(True)
			w.info_button.setEnabled(True)
			w.script_button.setEnabled(True)
			w.list_button.setEnabled(True)
			w.refresh_button.setEnabled(True)
			w.away_button.setEnabled(True)

			w.connected = True

			self.buildWindowsMenu()

			if config.HIDE_SERVER_WINDOWS_ON_SIGNON:
				self.hideSubWindow(w.subwindow_id)
				self.MDI.activateNextSubWindow()

			# Execute global script, if it exists
			if self.executed_global==False:
				if config.EXECUTE_GLOBAL_SCRIPT and config.ENABLE_SCRIPTING_ENGINE:
					f = commands.find_script(config.GLOBAL_SCRIPT_FILE,None)
					if f:
						try:
							ff = open(f"{f}","r")
							global_script = ff.read()
							ff.close()
							w.executeGlobal(global_script,f,[f"{w.client.server}",f"{w.client.port}"])
							self.executed_global = True
						except Exception as e:
							t = Message(ERROR_MESSAGE,'',f"Error reading {os.path.basename(f)}: {e}")
							w.writeText(t)
		
		self.nickChanged(client,True)

		if config.ENABLE_SCRIPTING_ENGINE:
			if client.kwargs["execute_script"]==True:

				hostid = f"{client.server}:{client.port}"
				script = connection_script.get_connection_script(hostid)
				
				if len(script)>0:
					commands.executeScript(self,w,script,f"{hostid}")
				else:
					w = self.getServerWindow(client)
					if w:
						if hostid in user.COMMANDS:
							commands.executeScript(self,w,user.COMMANDS[hostid],f"{hostid}")

		if self.initial_connections>0:
			self.initial_connections = self.initial_connections - 1

		if len(self.join_channels)>0:
			for e in self.join_channels:
				client.join(e[0],e[1])
			if self.initial_connections==0: self.join_channels = []

		if config.REQUEST_CHANNEL_LIST_ON_CONNECTION:
			client.sendLine(f"LIST")

		plugins.call(self,"connected",client=client,window=self.getServerWindow(client))

	def receivedClientVersion(self,client,user,msg):

		if not config.SHOW_FULL_USER_IN_CTCP_REPLY:
			p = user.split('!')
			if len(p)==2:
				user = p[0]

		s = self.getServerWindow(client)
		if s:
			t = Message(SYSTEM_MESSAGE,'',f"Received CTCP VERSION reply from {user}: {msg}")
			s.writeText(t)

		w = self.MDI.activeSubWindow()
		if w and w!=self.getServerWindow(client):
			c = w.widget()
			if c==s: return
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				t = Message(SYSTEM_MESSAGE,'',f"Received CTCP VERSION reply from {user}: {msg}")
				c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def receivedClientTime(self,client,user,msg):

		if not config.SHOW_FULL_USER_IN_CTCP_REPLY:
			p = user.split('!')
			if len(p)==2:
				user = p[0]

		s = self.getServerWindow(client)
		if s:
			t = Message(SYSTEM_MESSAGE,'',f"Received CTCP TIME reply from {user}: {msg}")
			s.writeText(t)

		w = self.MDI.activeSubWindow()
		if w and w!=self.getServerWindow(client):
			c = w.widget()
			if c==s: return
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				t = Message(SYSTEM_MESSAGE,'',f"Received CTCP TIME reply from {user}: {msg}")
				c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def receivedClientFinger(self,client,user,msg):

		if not config.SHOW_FULL_USER_IN_CTCP_REPLY:
			p = user.split('!')
			if len(p)==2:
				user = p[0]

		s = self.getServerWindow(client)
		if s:
			t = Message(SYSTEM_MESSAGE,'',f"Received CTCP FINGER reply from {user}: {msg}")
			s.writeText(t)

		w = self.MDI.activeSubWindow()
		if w and w!=self.getServerWindow(client):
			c = w.widget()
			if c==s: return
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				t = Message(SYSTEM_MESSAGE,'',f"Received CTCP FINGER reply from {user}: {msg}")
				c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def receivedClientUserinfo(self,client,user,msg):

		if not config.SHOW_FULL_USER_IN_CTCP_REPLY:
			p = user.split('!')
			if len(p)==2:
				user = p[0]

		s = self.getServerWindow(client)
		if s:
			t = Message(SYSTEM_MESSAGE,'',f"Received CTCP USERINFO reply from {user}: {msg}")
			s.writeText(t)

		w = self.MDI.activeSubWindow()
		if w and w!=self.getServerWindow(client):
			c = w.widget()
			if c==s: return
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				t = Message(SYSTEM_MESSAGE,'',f"Received CTCP USERINFO reply from {user}: {msg}")
				c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def receivedClientSource(self,client,user,msg):

		if not config.SHOW_FULL_USER_IN_CTCP_REPLY:
			p = user.split('!')
			if len(p)==2:
				user = p[0]

		s = self.getServerWindow(client)
		if s:
			t = Message(SYSTEM_MESSAGE,'',f"Received CTCP SOURCE reply from {user}: {msg}")
			s.writeText(t)

		w = self.MDI.activeSubWindow()
		if w and w!=self.getServerWindow(client):
			c = w.widget()
			if c==s: return
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				t = Message(SYSTEM_MESSAGE,'',f"Received CTCP SOURCE reply from {user}: {msg}")
				c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def receivedClientPing(self,client,user,data):

		if not config.SHOW_FULL_USER_IN_CTCP_REPLY:
			p = user.split('!')
			if len(p)==2:
				user = p[0]

		if data in client.pings and not data in client.received_pings:
			timestamp1 = client.pings[data]
			timestamp2 = time.time()

			difference_milliseconds = (timestamp2 - timestamp1) * 1000
			difference_display = f"{difference_milliseconds:{PING_RESULT_PRECISION}}"

			client.received_pings[data] = time.time()

			plugins.call(self,"ctcp",client=client,user=user,ctype="PING",request=False,data=f"{difference_display}")

			s = self.getServerWindow(client)
			if data==None: data=''
			if s:
				t = Message(SYSTEM_MESSAGE,'',f"Received CTCP PING reply from {user}: {difference_display} ms")
				s.writeText(t)

			w = self.MDI.activeSubWindow()
			if w and w!=self.getServerWindow(client):
				c = w.widget()
				if c==s: return
				if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
					t = Message(SYSTEM_MESSAGE,'',f"Received CTCP PING reply from {user}: {difference_display} ms")
					c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

			return

		plugins.call(self,"ctcp",client=client,user=user,ctype="PING",request=False,data=f"{data}")

		s = self.getServerWindow(client)
		if data==None: data=''
		if s:
			if len(data.strip())>0:
				t = Message(SYSTEM_MESSAGE,'',f"Received CTCP PING reply from {user}: {data}")
			else:
				t = Message(SYSTEM_MESSAGE,'',f"Received CTCP PING reply from {user}")
			s.writeText(t)

		w = self.MDI.activeSubWindow()
		if w and w!=self.getServerWindow(client):
			c = w.widget()
			if c==s: return
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				if len(data.strip())>0:
					t = Message(SYSTEM_MESSAGE,'',f"Received CTCP PING reply from {user}: {data}")
				else:
					t = Message(SYSTEM_MESSAGE,'',f"Received CTCP PING reply from {user}")
				c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def receivedMOTD(self,client,motd):
		plugins.call(self,"motd",text="\n".join(motd),client=client)
		w = self.getServerWindow(client)
		if w:
			m = "<br>".join(motd)
			t = Message(SERVER_MESSAGE,'',m)
			w.writeText(t)

		w = self.getServerWindow(client)
		if w:
			w.refreshInfoMenu()

	def serverMessage(self,client,msg):
		plugins.call(self,"server",client=client,message=msg)
		w = self.getServerWindow(client)
		if w:
			t = Message(SERVER_MESSAGE,'',msg)
			w.writeText(t)

	def systemMessage(self,client,msg):
		w = self.getServerWindow(client)
		if w:
			t = Message(SYSTEM_MESSAGE,'',msg)
			w.writeText(t)

	def joined(self,client,channel):
		
		# Create a new channel window
		w = self.newChannelWindow(channel,client)
		if w:
			c = w.widget()
			t = Message(SYSTEM_MESSAGE,'',f"Joined {channel}")
			c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		w = self.getServerWindow(client)
		if w:
			t = Message(SYSTEM_MESSAGE,'',f"You joined {channel}")
			w.writeText(t)

	def left(self,client,channel):

		plugins.call(self,"left",client=client,channel=channel)

		w = self.getSubWindow(channel,client)
		if w:
			c = w.widget()
			c.close()
			self.buildWindowsMenu()

		w = self.getServerWindow(client)
		if w:
			t = Message(SYSTEM_MESSAGE,'',f"You left {channel}")
			w.writeText(t)
		
	def away(self,client,msg):
		self.buildWindowsMenu()
		w = self.getServerWindow(client)
		if w:
			if config.SHOW_AWAY_AND_BACK_MESSAGES:
				t = Message(SYSTEM_MESSAGE,'',f"You are marked as being away")
				w.writeText(t)
			if hasattr(w,"away_button"):
				w.away_button.setToolTip("Set status to \"back\"")
				w.away_button.setIcon(QIcon(GO_BACK_ICON))

		wins = self.getAllConnectedChatWindows(client)
		for w in wins:
			c = w.widget()
			if config.SHOW_AWAY_AND_BACK_MESSAGES:
				t = Message(SYSTEM_MESSAGE,'',f"You are marked as being away")
				c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		self.buildWindowsMenu()

	def back(self,client):
		self.buildWindowsMenu()
		w = self.getServerWindow(client)
		if w:
			if config.SHOW_AWAY_AND_BACK_MESSAGES:
				t = Message(SYSTEM_MESSAGE,'',f"You are marked as being back")
				w.writeText(t)
			if hasattr(w,"away_button"):
				w.away_button.setToolTip("Set status to \"away\"")
				w.away_button.setIcon(QIcon(GO_AWAY_ICON))

		wins = self.getAllConnectedChatWindows(client)
		for w in wins:
			c = w.widget()
			if config.SHOW_AWAY_AND_BACK_MESSAGES:
				t = Message(SYSTEM_MESSAGE,'',f"You are marked as being back")
				c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		self.buildWindowsMenu()

	def gotServerVersion(self,client,server,version):

		w = self.MDI.activeSubWindow()
		if w:
			c = w.widget()
			if hasattr(c,"window_type"):
				if c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW or c.window_type==CHANNEL_WINDOW:
					t = Message(SYSTEM_MESSAGE,'',f"{server} VERSION: {version}")
					c.writeText(t)
		
		w = self.getServerWindow(client)
		if w and w!=self.getServerWindow(client):
			t = Message(SYSTEM_MESSAGE,'',f"{server} VERSION: {version}")
			w.writeText(t)

	def isActiveWindow(self,window):
		w = self.MDI.activeSubWindow()
		if hasattr(w,"widget"):
			c = w.widget()
			if c==window: return True
		return False

	def is_ignored(self,nick,hostmask):

		if not config.ENABLE_IGNORE: return False

		if nick!=None:
			for i in config.IGNORE_LIST:
				if i.casefold()==nick.casefold(): return True

		if hostmask!=None:
			for i in config.IGNORE_LIST:
				if i.casefold()==hostmask.casefold(): return True

		for i in config.IGNORE_LIST:
			if fnmatch.fnmatch(nick,f"{i}"): return True
			if hostmask!=None:
				if fnmatch.fnmatch(hostmask,f"{i}"): return True

		return False

	def privmsg(self,client,user,target,msg,myself=False):

		# If the message is blank, do nothing
		if len(msg.strip())==0: return

		p = user.split("!")
		if len(p)==2:
			nickname = p[0]
			hostmask = p[1]
		else:
			nickname = user
			hostmask = None

		if hostmask!=None:
			ignored = self.is_ignored(nickname,hostmask)
		else:
			ignored = self.is_ignored(nickname,None)

		self.updateHostmask(client,nickname,hostmask)

		if user==client.nickname:
			mtype = SELF_MESSAGE
		else:
			mtype = CHAT_MESSAGE

		if target[:1]=='#' or target[:1]=='&' or target[:1]=='!' or target[:1]=='+':

			# Notify if the message has the user's nick in it
			if detect_word(client.nickname,msg):
				if not ignored:
					if config.FLASH_SYSTRAY_NICKNAME:
						self.show_notifications(f"Mentioned by {nickname} in {target}")
					if config.SOUND_NOTIFICATIONS:
						if config.SOUND_NOTIFICATION_NICKNAME:
							QSound.play(config.SOUND_NOTIFICATION_FILE)

			if not ignored:
				if config.FLASH_SYSTRAY_CHANNEL:
					self.show_notifications(f"New chat in {target}")

			# Channel message
			w = self.getWindow(target,client)
			if w:
				t = Message(mtype,user,msg)
				w.writeText(t)

				if myself==False: plugins.call(self,"message",client=client,nickname=nickname,hostmask=hostmask,user=user,channel=target,message=msg,window=w)

				if not self.isActiveWindow(w):
					if not ignored:
						# Not the current window
						self.add_unread_message(client,w.name)
				if not self.isActiveWindow(w):
					if not ignored:
						# Not the current window
						if detect_word(client.nickname,msg):
							self.add_unread_mention(client,w.name)
				return

		if target==client.nickname:
			displayed_private_message = False

			if config.FLASH_SYSTRAY_PRIVATE: self.show_notifications("Received private message from "+nickname)

			if config.SOUND_NOTIFICATIONS:
				if not ignored:
					if config.SOUND_NOTIFICATION_PRIVATE:
						QSound.play(config.SOUND_NOTIFICATION_FILE)

			# It's a private message, so try to write the message
			# to the private message window, if there is one
			w = self.getWindow(nickname,client)
			if w:
				t = Message(mtype,user,msg)
				w.writeText(t)
				displayed_private_message = True

				if myself==False: plugins.call(self,"message",client=client,nickname=nickname,hostmask=hostmask,user=user,channel=target,message=msg,window=w)

				if not self.isActiveWindow(w):
					if not ignored:
						# Not the current window
						self.add_unread_message(client,w.name)
				if not self.isActiveWindow(w):
					if not ignored:
						# Not the current window
						if detect_word(client.nickname,msg):
							self.add_unread_mention(client,w.name)

			if config.WRITE_PRIVATE_MESSAGES_TO_SERVER_WINDOW:
				# Write the private message to the server window
				w = self.getServerWindow(client)
				if w:
					t = Message(mtype,user,msg)
					w.writeText(t)

			if displayed_private_message: return

			if config.CREATE_WINDOW_FOR_INCOMING_PRIVATE_MESSAGES:
				if config.DO_NOT_CREATE_PRIVATE_CHAT_WINDOWS_FOR_IGNORED_USERS and ignored:
					pass
				else:
					# Create a new private message window and write
					# the message to it
					w = self.newPrivateWindow(nickname,client)
					if w:
						c = w.widget()
						t = Message(mtype,user,msg)
						c.writeText(t)
						if myself==False: plugins.call(self,"message",client=client,nickname=nickname,hostmask=hostmask,user=user,channel=target,message=msg,window=c)
						return
			else:
				if myself==False: plugins.call(self,"message",client=client,nickname=nickname,hostmask=hostmask,user=user,channel=target,message=msg,window=None)

			# Client has received a private message, and will
			# NOT see it, so write it to all chat windows
			# associated with this client
			for w in self.getAllSubChatWindows(client):
				t = Message(PRIVATE_MESSAGE,user,msg)
				w.widget().writeText(t)

	def action(self,client,user,target,msg):

		# If the message is blank, do nothing
		if len(msg.strip())==0: return

		p = user.split("!")
		if len(p)==2:
			nickname = p[0]
			hostmask = p[1]
		else:
			nickname = user
			hostmask = None

		self.updateHostmask(client,nickname,hostmask)

		if hostmask!=None:
			ignored = self.is_ignored(nickname,hostmask)
		else:
			ignored = self.is_ignored(nickname,None)

		# Channel message
		if target[:1]=='#' or target[:1]=='&' or target[:1]=='!' or target[:1]=='+':
			w = self.getWindow(target,client)
			if w:
				t = Message(ACTION_MESSAGE,user,msg)
				w.writeText(t)
				plugins.call(self,"action",client=client,nickname=nickname,hostmask=hostmask,user=user,channel=target,message=msg,window=w)

				if not self.isActiveWindow(w):
					if not ignored:
						# Not the current window
						self.add_unread_message(client,w.name)
				if not self.isActiveWindow(w):
					if not ignored:
						# Not the current window
						if detect_word(client.nickname,msg):
							self.add_unread_mention(client,w.name)

				if not ignored:
					if config.FLASH_SYSTRAY_CHANNEL:
						self.show_notifications(f"New chat in {target}")
				return

		# Try to display it as a private message
		w = self.getWindow(nickname,client)
		if w:
			t = Message(ACTION_MESSAGE,user,msg)
			w.writeText(t)
			if not self.isActiveWindow(w):
				if not ignored:
					# Not the current window
					self.add_unread_message(client,w.name)
			if not self.isActiveWindow(w):
				if not ignored:
					# Not the current window
					if detect_word(client.nickname,msg):
						self.add_unread_mention(client,w.name)
			if config.FLASH_SYSTRAY_PRIVATE: self.show_notifications(f"Received private message from {nickname}")
			plugins.call(self,"action",client=client,nickname=nickname,hostmask=hostmask,user=user,channel=target,message=msg,window=w)
		else:
			if config.CREATE_WINDOW_FOR_INCOMING_PRIVATE_MESSAGES:
				if config.DO_NOT_CREATE_PRIVATE_CHAT_WINDOWS_FOR_IGNORED_USERS and ignored:
					pass
				else:
					# Create a new private message window and write
					# the message to it
					w = self.newPrivateWindow(nickname,client)
					if w:
						c = w.widget()
						t = Message(ACTION_MESSAGE,user,msg)
						c.writeText(t)
						plugins.call(self,"action",client=client,nickname=nickname,hostmask=hostmask,user=user,channel=target,message=msg,window=c)
						return
			else:
				plugins.call(self,"action",client=client,nickname=nickname,hostmask=hostmask,user=user,channel=target,message=msg,window=None)

	def noticed(self,client,user,target,msg):

		# If the message is blank, do nothing
		if len(msg.strip())==0: return

		p = user.split("!")
		if len(p)==2:
			nickname = p[0]
			hostmask = p[1]
		else:
			nickname = user
			hostmask = None

		self.updateHostmask(client,nickname,hostmask)

		if hostmask!=None:
			ignored = self.is_ignored(nickname,hostmask)
		else:
			ignored = self.is_ignored(nickname,None)

		# Pre-registration notices also get written to the
		# server window only; they also don't trigger the
		# plugin "notice" event. They *do* trigger the
		# server message event, however
		if client.registered==False:
			self.serverMessage(client,msg)
			return

		# Server notices get written to the ALL connected
		# subwindows; the plugin "notice" event will be
		# triggered. Notifications will be triggered
		if target=='*':
			wins = self.getAllConnectedChatWindows(client)
			t = Message(NOTICE_MESSAGE,user,msg)
			for w in wins:
				c = w.widget()
				w.writeText(t)

			if config.FLASH_SYSTRAY_NOTICE: self.show_notifications(f"Received a notice from {user}")

			if config.SOUND_NOTIFICATIONS:
				if not ignored:
					if config.SOUND_NOTIFICATION_NOTICE:
						QSound.play(config.SOUND_NOTIFICATION_FILE)

			plugins.call(self,"notice",client=client,nickname=nickname,hostmask=hostmask,user=user,channel=target,message=msg,window=w)
			return

		if config.FLASH_SYSTRAY_NOTICE: self.show_notifications(f"Received a notice from {nickname}")

		if config.SOUND_NOTIFICATIONS:
			if not ignored:
				if config.SOUND_NOTIFICATION_NOTICE:
					QSound.play(config.SOUND_NOTIFICATION_FILE)

		# Channel notice
		if target[:1]=='#' or target[:1]=='&' or target[:1]=='!' or target[:1]=='+':
			if config.REJECT_ALL_CHANNEL_NOTICES: return
			w = self.getWindow(target,client)
			if w:
				t = Message(NOTICE_MESSAGE,user,msg)
				w.writeText(t,config.LOG_CHANNEL_NOTICE)
				plugins.call(self,"notice",client=client,nickname=nickname,hostmask=hostmask,user=user,channel=target,message=msg,window=w)

				if not self.isActiveWindow(w):
					if not ignored:
						# Not the current window
						self.add_unread_message(client,w.name)
				if not self.isActiveWindow(w):
					if not ignored:
						# Not the current window
						if detect_word(client.nickname,msg):
							self.add_unread_mention(client,w.name)
				return

		# Try and send the message to the right window
		w = self.getWindow(nickname,client)
		if w:
			t = Message(NOTICE_MESSAGE,user,msg)
			w.writeText(t)
			plugins.call(self,"notice",client=client,nickname=nickname,hostmask=hostmask,user=user,channel=target,message=msg,window=w)
		else:
			if config.CREATE_WINDOW_FOR_INCOMING_PRIVATE_NOTICES:
				if config.DO_NOT_CREATE_PRIVATE_CHAT_WINDOWS_FOR_IGNORED_USERS and ignored:
					pass
				else:
					# Create a new private message window and write
					# the message to it
					w = self.newPrivateWindow(nickname,client)
					if w:
						c = w.widget()
						t = Message(NOTICE_MESSAGE,user,msg)
						c.writeText(t)
						plugins.call(self,"notice",client=client,nickname=nickname,hostmask=hostmask,user=user,channel=target,message=msg,window=c)
			else:
				plugins.call(self,"notice",client=client,nickname=nickname,hostmask=hostmask,user=user,channel=target,message=msg,window=None)

		# Write the notice to the server window
		# Thanks to Brian for the bugfix!
		sw = self.getServerWindow(client)
		if sw and sw is not w:
			t = Message(NOTICE_MESSAGE,user,msg)
			sw.writeText(t)

	def gotTime(self,client,server,time):

		w = self.MDI.activeSubWindow()
		if w:
			c = w.widget()
			if hasattr(c,"window_type"):
				if c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW or c.window_type==CHANNEL_WINDOW:
					t = Message(SYSTEM_MESSAGE,"",f"{server} reports time {time}")
					c.writeText(t)

		w = self.getServerWindow(client)
		if w and w!=self.getServerWindow(client):
			t = Message(SYSTEM_MESSAGE,"",f"{server} reports time {time}")
			w.writeText(t)

	def gotBanlist(self,client,channel,banlist):
		w = self.getWindow(channel,client)
		if w:
			w.banlist = banlist.copy()
			return

	def names(self,client,channel,users):
		w = self.getWindow(channel,client)
		if w:
			w.buildUserlist(users)

	def rerenderNickDisplay(self,client):
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				if c.client.client_id == client.client_id:
					c.refreshNickDisplay()

	def rerenderAllNickDisplays(self):
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				if hasattr(c,"refreshNickDisplay"):
					c.refreshNickDisplay()
				if hasattr(c,"toggleServNicks"):
					c.toggleServNicks()

	def nickChanged(self,client,initial=False,old_nickname=None):
		if initial==False:
			plugins.call(self,"nick",client=client,nickname=client.nickname)

		write_to_server_window = True
		wid = None
		already_wrote = False

		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				if c.client.client_id == client.client_id:
					c.refreshNickDisplay(old_nickname)
				if c.window_type==CHANNEL_WINDOW:
					c.client.sendLine(f"NAMES {c.name}")

			if initial==False:
				if self.current_window!=None:
					if hasattr(c,"client") and hasattr(self.current_window,"client"):
						if self.current_window.client == client:
							if hasattr(self.current_window,"window_type"):
								if self.current_window.window_type==SERVER_WINDOW or self.current_window.window_type==CHANNEL_WINDOW or self.current_window.window_type==PRIVATE_WINDOW:
									if not already_wrote:
										t = Message(SYSTEM_MESSAGE,"",f"You are now known as \"{client.nickname}\"")
										self.current_window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
										wid = self.current_window.subwindow_id
										already_wrote = True

		# Write a notification to the server window,
		# but *only* if the current window is *not*
		# the server window
		if initial==False:
			w = self.getServerWindow(client)
			if wid:
				if w:
					if wid==w.subwindow_id: write_to_server_window = False

			if write_to_server_window:
				if w:
					t = Message(SYSTEM_MESSAGE,"",f"You are now known as \"{client.nickname}\"")
					w.writeText(t)

			# Rerender chats for nick highlight
			if config.HIGHLIGHT_NICKS_IN_CHAT:
				self.reRenderClient(client,True)

	def topicChanged(self,client,user,channel,newTopic):
		x = user.split('!')
		if len(x) >= 2:
			nick = x[0]
		else:
			nick = user
		w = None
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				if c.client.client_id == client.client_id:
					if c.window_type==CHANNEL_WINDOW:
						if c.name==channel:
							c.setTopic(newTopic)
							newTopic = html.escape(newTopic)
							if user!='':
								t = Message(SYSTEM_MESSAGE,"",f"{user} has changed the topic to \"{newTopic}\"")
								c.writeText(t,config.LOG_CHANNEL_TOPICS)
		plugins.call(self,"topic",client=client,user=user,channel=channel,topic=newTopic,window=w)
		self.buildWindowbar()

	def userJoined(self,client,user,channel):
		w = self.getWindow(channel,client)
		if w:
			t = Message(SYSTEM_MESSAGE,'',f"{user} joined {channel}")
			w.writeText(t,config.LOG_CHANNEL_JOIN)
			plugins.call(self,"join",client=client,channel=channel,user=user,window=w)
		else:
			plugins.call(self,"join",client=client,channel=channel,user=user,window=None)

	def userLeft(self,client,user,channel):
		w = self.getWindow(channel,client)
		if w:
			t = Message(SYSTEM_MESSAGE,'',f"{user} left {channel}")
			w.writeText(t,config.LOG_CHANNEL_PART)
			plugins.call(self,"part",client=client,channel=channel,user=user,window=w)
		else:
			plugins.call(self,"part",client=client,channel=channel,user=user,window=None)

	def userRenamed(self,client,oldname,newname):
		plugins.call(self,"rename",client=client,old=oldname,new=newname)
		windows = self.getAllSubWindows(client)

		self.swapHostmask(client,oldname,newname)

		for subwindow in windows:
			c = subwindow.widget()
			if hasattr(c,"client"):
				if c.window_type==CHANNEL_WINDOW:
					if oldname in c.nicks:
						# Changer is present, get the new user list
						c.client.sendLine(f"NAMES {c.name}")
						# Now notify the client
						t = Message(SYSTEM_MESSAGE,"",f"{oldname} is now known as {newname}")
						c.writeText(t,config.LOG_CHANNEL_NICKNAME_CHANGE)
				# If we're chatting with the changer, then
				# change the settings of the chat window
				# to relect the new nick
				if c.window_type==PRIVATE_WINDOW:
					if c.name==oldname:
						c.name=newname
						c.updateTitle()
						# Notify the client of the change
						t = Message(SYSTEM_MESSAGE,"",f"{oldname} is now known as {newname}")
						c.writeText(t)

	def irc_QUIT(self,client,nickname,msg):
		plugins.call(self,"quit",client=client,user=nickname,message=msg)
		windows = self.getAllSubWindows(client)

		self.updateHostmask(client,nickname,None)

		for subwindow in windows:
			c = subwindow.widget()
			if hasattr(c,"client"):
				if c.window_type==CHANNEL_WINDOW:
					if nickname in c.nicks:
						c.client.sendLine("NAMES "+c.name)
						# Now notify the client
						if msg!='':
							t = Message(SYSTEM_MESSAGE,"",f"{nickname} has quit IRC ({msg})")
						else:
							t = Message(SYSTEM_MESSAGE,"",f"{nickname} has quit IRC")
						c.writeText(t,config.LOG_CHANNEL_QUIT)
				if c.window_type==PRIVATE_WINDOW:
					if c.name==nickname:
						if msg!='':
							t = Message(SYSTEM_MESSAGE,"",f"{nickname} has quit IRC ({msg})")
						else:
							t = Message(SYSTEM_MESSAGE,"",f"{nickname} has quit IRC")
						c.writeText(t)

	def serverSetMode(self,client,target,mode,argument):
		self.refreshModeDisplay(client)

		if len(mode.strip())==0: return

		if mode[0]==':': return

		argument = list(dict.fromkeys(argument))
		clean = []
		for e in argument:
			if e!=None: clean.append(e)
		argument = clean

		if client.hostname:
			server = client.hostname
		else:
			server = f"{client.server}:{client.port}"

		if len(' '.join(argument))>0:
			t = Message(SYSTEM_MESSAGE,'',f"{server} set mode +{mode} {' '.join(argument)} on {target}")
		else:
			t = Message(SYSTEM_MESSAGE,'',f"{server} set mode +{mode} on {target}")

		w = self.getWindow(target,client)
		if w: w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		w = self.getServerWindow(client)
		if w: w.writeText(t)

		plugins.call(self,"mode",client=client,user="*",target=target,mode=mode,arguments=list(argument))

	def serverUnsetMode(self,client,target,mode):
		self.refreshModeDisplay(client)

		if len(mode.strip())==0: return

		if mode[0]==':': return

		if client.hostname:
			server = client.hostname
		else:
			server = f"{client.server}:{client.port}"

		t = Message(SYSTEM_MESSAGE,'',f"{server} set mode -{mode} on {target}")

		w = self.getWindow(target,client)
		if w: w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		w = self.getServerWindow(client)
		if w: w.writeText(t)

		plugins.call(self,"unmode",client=client,user="*",target=target,mode=mode,arguments=[])

	def setMode(self,client,user,target,mode,argument):
		self.refreshModeDisplay(client)

		p = user.split("!")
		if len(p)==2:
			nickname = p[0]
			hostmask = p[1]
		else:
			nickname = user
			hostmask = None

		self.updateHostmask(client,nickname,hostmask)

		if len(mode.strip())==0: return

		if len(' '.join(argument))>0:
			if ' '.join(argument)[0]==':': return

		if config.DISPLAY_FULL_USER_INFO_IN_MODE_MESSAGES:
			udisplay = user
		else:
			udisplay = nickname

		if len(' '.join(argument))>0:
			t = Message(SYSTEM_MESSAGE,'',f"{udisplay} set mode +{mode} {' '.join(argument)} on {target}")
		else:
			t = Message(SYSTEM_MESSAGE,'',f"{udisplay} set mode +{mode} on {target}")

		w = self.getWindow(target,client)
		if w: w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		w = self.getServerWindow(client)
		if w: w.writeText(t)

		if client.nickname in argument:
			if config.FLASH_SYSTRAY_MODE:
				if len(' '.join(argument))>0:
					self.show_notifications(f"{udisplay} set mode +{mode} {' '.join(argument)} on {target}")
				else:
					self.show_notifications(f"{udisplay} set mode +{mode} on {target}")

			if config.SOUND_NOTIFICATIONS:
				if config.SOUND_NOTIFICATION_MODE:
					QSound.play(config.SOUND_NOTIFICATION_FILE)

		plugins.call(self,"mode",client=client,user=user,target=target,mode=mode,arguments=list(argument))

	def unsetMode(self,client,user,target,mode,argument):
		self.refreshModeDisplay(client)

		p = user.split("!")
		if len(p)==2:
			nickname = p[0]
			hostmask = p[1]
		else:
			nickname = user
			hostmask = None

		self.updateHostmask(client,nickname,hostmask)

		if len(mode.strip())==0: return

		if len(' '.join(argument))>0:
			if ' '.join(argument)[0]==':': return

		if config.DISPLAY_FULL_USER_INFO_IN_MODE_MESSAGES:
			udisplay = user
		else:
			udisplay = nickname

		if len(' '.join(argument))>0:
			t = Message(SYSTEM_MESSAGE,'',f"{udisplay} set mode -{mode} {' '.join(argument)} on {target}")
		else:
			t = Message(SYSTEM_MESSAGE,'',f"{udisplay} set mode -{mode} on {target}")

		w = self.getWindow(target,client)
		if w: w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		w = self.getServerWindow(client)
		if w: w.writeText(t)

		if client.nickname in argument:
			if config.FLASH_SYSTRAY_MODE:
				if len(' '.join(argument))>0:
					self.show_notifications(f"{udisplay} set mode -{mode} {' '.join(argument)} on {target}")
				else:
					self.show_notifications(f"{udisplay} set mode -{mode} on {target}")

			if config.SOUND_NOTIFICATIONS:
				if config.SOUND_NOTIFICATION_MODE:
					QSound.play(config.SOUND_NOTIFICATION_FILE)

		plugins.call(self,"unmode",client=client,user=user,target=target,mode=mode,arguments=list(argument))

	def userKicked(self,client,kickee,channel,kicker,message):

		if message==client.nickname: message = ''
		
		if len(message)>0:
			t = Message(SYSTEM_MESSAGE,'',f"{kicker} kicked {kickee} from {channel} ({message})")
		else:
			t = Message(SYSTEM_MESSAGE,'',f"{kicker} kicked {kickee} from {channel}")

		w = self.getWindow(channel,client)
		if w:
			w.writeText(t)
			plugins.call(self,"kick",client=client,user=kicker,target=kickee,channel=channel,message=message,window=w)
		else:
			plugins.call(self,"kick",client=client,user=kicker,target=kickee,channel=channel,message=message,window=None)

		w = self.getServerWindow(client)
		if w: w.writeText(t)

	def kickedFrom(self,client,channel,kicker,message):

		self.recently_kicked.append(channel)
		
		if config.FLASH_SYSTRAY_KICK:
			if len(message)>0:
				self.show_notifications(f"Kicked from {channel} by {kicker}: {message}")
			else:
				self.show_notifications(f"Kicked from {channel} by {kicker}")

		if config.SOUND_NOTIFICATIONS:
			if config.SOUND_NOTIFICATION_KICK:
				QSound.play(config.SOUND_NOTIFICATION_FILE)

		w = self.getSubWindow(channel,client)
		if w:
			w.close()
			self.buildWindowsMenu()

		w = self.getServerWindow(client)
		if w:
			if len(message)>0:
				t = Message(SYSTEM_MESSAGE,'',f"{kicker} kicked you from {channel} ({message})")
			else:
				t = Message(SYSTEM_MESSAGE,'',f"{kicker} kicked you from {channel}")
			w.writeText(t)

		plugins.call(self,"kicked",client=client,user=kicker,channel=channel,message=message)

	def receivedUsingErroneous(self,client,nick):
		if client.registered==False:
			server_window = self.getServerWindow(client)
			if server_window:
				t = Message(SYSTEM_MESSAGE,'',f"Attempting to use erroneous nickname fallback ({nick})")
				server_window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def receivedError(self,client,code,message):

		# Suppress this error showing up during the
		# registration process; I think this is a flaw
		# in Twisted I'm trying to hide
		if client.registered==False and code=="461":
			if message=="PASS :Not enough parameters":
				if not config.SHOW_ALL_SERVER_ERRORS: return

		# Suppress the "nickname is already taken" error message
		# during registration, as the client is handling it
		if client.registered==False and code=="433":
			if not config.SHOW_ALL_SERVER_ERRORS: return

		# Suppress the "nickname is too long" error message
		# during registration, as the client is handling it
		if client.registered==False and code=="432":
			if not config.SHOW_ALL_SERVER_ERRORS: return

		# This only pops up sometimes, and seemingly with
		# only specific kinds of servers. It doesn't seem
		# to effect the client, and I suspect it's a problem
		# from Twisted. We're just gonna suppress it.
		if client.registered==False and code=="461":
			if not config.SHOW_ALL_SERVER_ERRORS: return

		# Don't show errors from the "auto-fetch hostmasks" feature
		if code=="401":
			for nick in client.request_whois:
				if f"{nick}:" in message and 'No such' in message:
					client.request_whois.remove(nick)
					if not config.SHOW_ALL_SERVER_ERRORS: return

		plugins.call(self,"error",client=client,message=message)

		server_window = self.getServerWindow(client)
		if server_window:
			t = Message(ERROR_MESSAGE,'',f"{code} {message}")
			server_window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		if config.DISPLAY_IRC_ERRORS_IN_CURRENT_WINDOW:
			current = self.MDI.activeSubWindow()
			if current:
				widget = current.widget()
				if widget==server_window: return
				if widget:
					if hasattr(widget,"window_type"):
						if widget.window_type==CHANNEL_WINDOW or widget.window_type==PRIVATE_WINDOW:
							if hasattr(widget,"client"):
								if widget.client==client:
									t = Message(ERROR_MESSAGE,'',f"{message}")
									widget.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def uptime(self,client,uptime):

		if config.USE_AUTOAWAY:
			if client.last_interaction!=-1:
				if client.last_interaction>config.AUTOAWAY_TIME:
					if not client.is_away:
						msg = config.DEFAULT_AWAY_MESSAGE
						if len(msg.strip())==0: msg = DEFAULT_NO_AWAY_MESSAGE
						if config.INTERPOLATE_ALIASES_INTO_AWAY_MESSAGE:
							w = self.getServerSubWindow(client)
							if w:
								c = w.widget()
								commands.buildTemporaryAliases(self,c)
								msg = commands.interpolateAliases(msg,c)
								commands.TEMPORARY_ALIAS = {}
						if config.ENABLE_MARKDOWN_MARKUP and c.use_markdown: msg = markdown_to_irc(msg)
						if config.ENABLE_IRC_COLOR_MARKUP and c.use_color: msg = inject_irc_colors(msg)
						if config.ENABLE_EMOJI_SHORTCODES and c.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
						if config.ENABLE_ASCIIMOJI_SHORTCODES and c.use_asciimoji: msg = asciimojize(msg)
						client.away(msg)
						client.away_msg = msg
						client.autoaway = True

		for w in self.getAllSubWindows(client):
			c = w.widget()
			if hasattr(c,"tickUptime"):
				c.tickUptime(uptime)

		plugins.call(self,"tick",client=client,uptime=uptime)

	def userhostInfo(self,client,data):
		w = self.getServerWindow(client)
		a = self.MDI.activeSubWindow()
		if w:
			for e in data:
				if client.hostname:
					m = Message(SERVER_MESSAGE,'', f"{client.hostname}: {e}")
				else:
					m = Message(SERVER_MESSAGE,'', f"{client.server}:{client.port}: {e}")
				w.writeText(m)
		if a:
			c = a.widget()
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				c.writeText(m,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def luserInfo(self,client,data):
		m = Message(SERVER_MESSAGE,'', data)
		w = self.getServerWindow(client)
		if w:
			w.writeText(m)
		if client.registered and client.uptime>5:
			if config.SHOW_LUSER_INFO_IN_CURRENT_WINDOW:
				a = self.MDI.activeSubWindow()
				if a and a.widget()!=self.getServerWindow(client):
					c = a.widget()
					if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
						c.writeText(m,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def linksInfo(self,client,data):
		if len(data)==0: return
		w = self.getServerWindow(client)
		if w:
			for d in data:
				e = f"{d[1]} ({d[0]}) - {d[2]}"
				m = Message(SERVER_MESSAGE,'', e)
				w.writeText(m,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		w = self.MDI.activeSubWindow()
		if w and w!=self.getServerWindow(client):
			c = w.widget()
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				for d in data:
					e = f"{d[1]} ({d[0]}) - {d[2]}"
					m = Message(SERVER_MESSAGE,'', e)
					c.writeText(m,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def isonInfo(self,client,data):
		plugins.call(self,"ison",client=client,users=data)
		if len(data)==0: return
		if len(data)==1:
			m = Message(SERVER_MESSAGE,'', f"{join_with_and(data)} is currently online")
		else:
			m = Message(SERVER_MESSAGE,'', f"{join_with_and(data)} are currently online")
		w = self.getServerWindow(client)
		if w:
			w.writeText(m)

		if config.SHOW_ISON_INFO_IN_CURRENT_WINDOW:
			w = self.MDI.activeSubWindow()
			if w and w!=self.getServerWindow(client):
				c = w.widget()
				if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
					c.writeText(m,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def isNoton(self,client,data):
		if len(data)==0: return
		m = Message(SERVER_MESSAGE,'', f"{data} is not currently online")
		if config.SHOW_ISON_INFO_IN_CURRENT_WINDOW:
			w = self.MDI.activeSubWindow()
			if w:
				c = w.widget()
				if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
					c.writeText(m,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

			sw = self.getServerWindow(client)
			if sw and sw!=w.widget():
				sw.writeText(m)
		else:

			sw = self.getServerWindow(client)
			if sw:
				sw.writeText(m)

	def isNotonInfo(self,client,data):
		if len(data)==0: return
		m = Message(ERROR_MESSAGE,'', f"{config.ISSUE_COMMAND_SYMBOL}query: {data} is not currently online")
		w = self.MDI.activeSubWindow()
		if w:
			c = w.widget()
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				c.writeText(m,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		sw = self.getServerWindow(client)
		if sw and sw!=w.widget():
			sw.writeText(m)

	def infoInfo(self,client,data):
		if len(data)==0: return
		w = self.MDI.activeSubWindow()
		if w:
			c = w.widget()
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				for d in data:
					m = Message(SERVER_MESSAGE,'', d)
					c.writeText(m,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
		s = self.getServerWindow(client)
		if s and s!=w:
			for d in data:
				m = Message(SERVER_MESSAGE,'', d)
				s.writeText(m)

	def adminInfo(self,client,admin,data):
		d = Message(SERVER_MESSAGE,admin, f"\x02{data}\x0F")
		w = self.MDI.activeSubWindow()
		if w:
			c = w.widget()
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				c.writeText(d,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
		
		if w != self.MDI.activeSubWindow():
			w.writeText(d)

	def whois(self,client,whoisdata):

		displaynick = "["+whoisdata.nickname+"]"

		if config.TIMESTAMP_24_HOUR:
			if config.SHOW_TIMESTAMPS_IN_UTC:
				so = Message(WHOIS_MESSAGE,displaynick, "\x02Signed on:\x0F "+datetime.fromtimestamp(int(whoisdata.signon),tz=timezone.utc).strftime('%m/%d/%Y, %H:%M:%S'))
			else:
				so = Message(WHOIS_MESSAGE,displaynick, "\x02Signed on:\x0F "+datetime.fromtimestamp(int(whoisdata.signon)).strftime('%m/%d/%Y, %H:%M:%S'))
		else:
			if config.SHOW_TIMESTAMPS_IN_UTC:
				so = Message(WHOIS_MESSAGE,displaynick, "\x02Signed on:\x0F "+datetime.fromtimestamp(int(whoisdata.signon),tz=timezone.utc).strftime('%m/%d/%Y, %I:%M:%S %p'))
			else:
				so = Message(WHOIS_MESSAGE,displaynick, "\x02Signed on:\x0F "+datetime.fromtimestamp(int(whoisdata.signon)).strftime('%m/%d/%Y, %I:%M:%S %p'))

		wd = [
			Message(WHOIS_MESSAGE,displaynick, whoisdata.username+"@"+whoisdata.host+": \x02"+whoisdata.realname+"\x0F"),
			Message(WHOIS_MESSAGE,displaynick, "\x02"+whoisdata.server+"\x0F"),
			Message(WHOIS_MESSAGE,displaynick, "\x02"+whoisdata.channels+"\x0F"),
			so,
			Message(WHOIS_MESSAGE,displaynick, "\x02Idle:\x0F "+whoisdata.idle+" seconds"),
			Message(WHOIS_MESSAGE,displaynick, "\x02"+whoisdata.privs+"\x0F"),
		]

		if whoisdata.bot:
			wd.append(Message(WHOIS_MESSAGE,displaynick, "\x02is a bot\x0F"))
		else:
			wd.append(Message(WHOIS_MESSAGE,displaynick, "\x02is not a bot\x0F"))

		w = self.getServerWindow(client)
		if w:
			for msg in wd:
				w.writeText(msg,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		w = self.MDI.activeSubWindow()
		if w and w!= self.getServerWindow(client):
			c = w.widget()
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				for msg in wd:
					c.writeText(msg,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def who(self,client,nick,whodata):

		w = self.getServerWindow(client)
		if w:
			for entry in whodata:
				t = Message(WHOIS_MESSAGE,nick, entry.username+"@"+entry.host+": \x02"+entry.channel+"\x0F ("+entry.server+")")
				w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		w = self.MDI.activeSubWindow()
		if w and w!= self.getServerWindow(client):
			c = w.widget()
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				for entry in whodata:
					t = Message(WHOIS_MESSAGE,nick, entry.username+"@"+entry.host+": \x02"+entry.channel+"\x0F ("+entry.server+")")
					c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def whowas(self,client,nick,whodata):

		w = self.getServerWindow(client)
		if w:
			for entry in whodata:
				t = Message(WHOIS_MESSAGE,nick, entry.username+"@"+entry.host+": \x02"+entry.realname+"\x0F")
				w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		w = self.MDI.activeSubWindow()
		if w and w!= self.getServerWindow(client):
			c = w.widget()
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				for entry in whodata:
					t = Message(WHOIS_MESSAGE,nick, entry.username+"@"+entry.host+": \x02"+entry.realname+"\x0F")
					c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def invited(self,client,user,channel):
		plugins.call(self,"invite",client=client,user=user,channel=channel)
		p = user.split("!")
		if len(p)==2:
			nickname = p[0]
			hostmask = p[1]
		else:
			nickname = user
			hostmask = None

		self.updateHostmask(client,nickname,hostmask)

		if hostmask!=None:
			ignored = self.is_ignored(nickname,hostmask)
		else:
			ignored = self.is_ignored(nickname,None)

		if ignored: return

		if config.FLASH_SYSTRAY_INVITE: self.show_notifications(f"Invited to {channel} by {user}")

		if config.SOUND_NOTIFICATIONS:
			if config.SOUND_NOTIFICATION_INVITE:
				QSound.play(config.SOUND_NOTIFICATION_FILE)

		w = self.getServerWindow(client)
		if w:
			t = Message(SYSTEM_MESSAGE,'', f"{user} invited you to {channel}")
			w.writeText(t)

		w = self.MDI.activeSubWindow()
		if w and w!= self.getServerWindow(client):
			c = w.widget()
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				t = Message(SYSTEM_MESSAGE,'', f"{user} invited you to {channel}")
				c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		# window.client.join(channel)
		if config.JOIN_ON_INVITE:
			client.join(channel)

	def inviting(self,client,user,channel):

		w = self.getServerWindow(client)
		if w:
			t = Message(SYSTEM_MESSAGE,'', f"You invited {user} to {channel}")
			w.writeText(t)

		w = self.MDI.activeSubWindow()
		if w and w!= self.getServerWindow(client):
			c = w.widget()
			if c.window_type==CHANNEL_WINDOW or c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW:
				t = Message(SYSTEM_MESSAGE,'', f"You invited {user} to {channel}")
				c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def getHostmask(self,client,nick):
		if client in self.hostmasks:
			for entry in self.hostmasks[client]:
				if entry[0].casefold()==nick.casefold():
					return entry[1]
		return None

	def updateHostmask(self,client,nick,hostmask):
		entry = [nick,hostmask]

		if client in self.hostmasks:
			self.hostmasks[client].append(entry)
		else:
			self.hostmasks[client] = []
			self.hostmasks[client].append(entry)

		for window in self.getAllSubChatWindows(client):
			c = window.widget()
			if hasattr(c,"updateHostmask"):
				c.updateHostmask(nick,hostmask)

	def doesChannelHaveHostmask(self,client,channel,nick):
		w = self.getWindow(channel,client)
		if w:
			if hasattr(w,"hasNickHostmask"):
				return w.hasNickHostmask(nick)
		return True

	def swapHostmask(self,client,oldnick,newnick):
		for window in self.getAllSubChatWindows(client):
			c = window.widget()
			if hasattr(c,"swapHostmask"):
				c.swapHostmask(oldnick,newnick)

	def gotRefreshEnd(self,client):
		w = self.getServerWindow(client)
		if w:
			if len(client.server_channel_list)>0:
				t = Message(SYSTEM_MESSAGE,"",f"Channel list refresh is complete!")
			else:
				t = Message(SYSTEM_MESSAGE,"",f"Channel list not received, please try again later.")
			w.writeText(t)
			w.refreshInfoMenu()

			if client.need_to_get_list:
				client.need_to_get_list = False
				if client.list_search_terms!=None:
					w.showChannelListSearch(client.list_search_terms)
					client.list_search_terms = None
				else:
					w.showChannelList()
		self.refreshChannelList(client)
		self.buildWindowsMenu()

	def gotAway(self,client,nick,msg):
		plugins.call(self,"away",client=client,user=nick,message=msg)
		windows = self.getAllSubWindows(client)

		p = nick.split('!')
		if len(p)==2:
			nickname = p[0]
			hostmask = p[1]
		else:
			nickname = nick
			hostmask = None

		if hostmask!=None:
			ignored = self.is_ignored(nickname,hostmask)
		else:
			ignored = self.is_ignored(nickname,None)

		for subwindow in windows:
			c = subwindow.widget()
			if hasattr(c,"client"):
				if c.window_type==CHANNEL_WINDOW:
					c.got_away(nick,msg)

					if config.SHOW_AWAY_AND_BACK_MESSAGES:
						if not ignored:
							if nickname in c.nicks:
								t = Message(SYSTEM_MESSAGE,"",f"{nickname} is away ({msg})")
								c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def gotBack(self,client,nick):
		plugins.call(self,"back",client=client,user=nick)
		windows = self.getAllSubWindows(client)

		p = nick.split('!')
		if len(p)==2:
			nickname = p[0]
			hostmask = p[1]
		else:
			nickname = nick
			hostmask = None

		if hostmask!=None:
			ignored = self.is_ignored(nickname,hostmask)
		else:
			ignored = self.is_ignored(nickname,None)

		for subwindow in windows:
			c = subwindow.widget()
			if hasattr(c,"client"):
				if c.window_type==CHANNEL_WINDOW:
					c.got_back(nick)

					if config.SHOW_AWAY_AND_BACK_MESSAGES:
						if not ignored:
							if nickname in c.nicks:
								t = Message(SYSTEM_MESSAGE,"",f"{nickname} is back")
								c.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def resetAllAutoawayTimers(self):
		for i in irc.CONNECTIONS:
			add_to_list = True
			for j in self.hiding:
				if self.hiding[j] is irc.CONNECTIONS[i]: add_to_list = False
			for j in self.quitting:
				if irc.CONNECTIONS[i].client_id == j: add_to_list = False
			if add_to_list:
				if irc.CONNECTIONS[i].last_interaction!=-1:
					irc.CONNECTIONS[i].last_interaction = 0

	# |================|
	# | END IRC EVENTS |
	# |================|

	def alreadyConnected(self,server,port):
		listOfConnections = {}
		for i in irc.CONNECTIONS:
			add_to_list = True
			for j in self.hiding:
				if self.hiding[j] is irc.CONNECTIONS[i]: add_to_list = False
			for j in self.quitting:
				if irc.CONNECTIONS[i].client_id == j: add_to_list = False
			if add_to_list: listOfConnections[i] = irc.CONNECTIONS[i]

		for i in listOfConnections:
			entry = listOfConnections[i]
			if f"{entry.server}:{entry.port}".casefold()==f"{server}:{port}".casefold(): return True

		return False

	def connectToIrcFail(self,message,reason):
		connection = ConnectInfo(CONNECTION_MISSING_INFO_ERROR,None,None,None,None,None,None,None,None,None)
		while connection.nickname==CONNECTION_MISSING_INFO_ERROR:
			if config.SIMPLIFIED_DIALOGS:
				connection = ConnectDialogSimplified(self.app,self,message,reason,self.noexecute,self.donotsave)
			else:
				connection = ConnectDialog(self.app,self,message,reason,self.noexecute,self.donotsave)

		if connection:

			# User has canceled the dialog, so
			# we return without connecting to anything
			if connection.nickname==CONNECTION_DIALOG_CANCELED: return

			# Check to see if we're already connected to this server
			if config.ASK_BEFORE_MULTIPLE_CONNECTIONS:
				if self.alreadyConnected(connection.host,connection.port):
					msgBox = QMessageBox()
					msgBox.setIconPixmap(QPixmap(SERVER_ICON))
					msgBox.setWindowIcon(QIcon(APPLICATION_ICON))

					if self.dark_mode:
						tcolor = HTML_RED_COLOR_DARK_MODE
					else:
						tcolor = HTML_RED_COLOR

					msgBox.setText(f"""
						<span style="color: {tcolor};"><b>You are already connected to <u>{connection.host}:{connection.port}</u></b>!</span><br><br>

						Are you sure you want to connect to this server again?
						""")
					msgBox.setWindowTitle("Already Connected")

					default_button = msgBox.addButton(" Connect anyway ", QMessageBox.AcceptRole)
					cancel_button = msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
					msgBox.setDefaultButton(cancel_button)

					f = cancel_button.font()
					f.setBold(True)
					cancel_button.setFont(f)

					rval = msgBox.exec()
					if rval == QMessageBox.RejectRole: return

			# Make sure we save the user's "do not save" choice
			self.donotsave = bool(config.DO_NOT_SAVE)
			
			if connection.reconnect:
				if connection.ssl:
					irc.reconnectSSL(
						nickname=connection.nickname,
						server=connection.host,
						port=connection.port,
						alternate=connection.alternate,
						password=connection.password,
						username=connection.username,
						realname=connection.realname,
						ssl=connection.ssl,
						gui=self,
						failreconnect=True,
						execute_script=connection.execute_script,
						sasl_username=connection.sasl_username,
						sasl_password=connection.sasl_password,
					)
				else:
					irc.reconnect(
						nickname=connection.nickname,
						server=connection.host,
						port=connection.port,
						alternate=connection.alternate,
						password=connection.password,
						username=connection.username,
						realname=connection.realname,
						ssl=connection.ssl,
						gui=self,
						failreconnect=True,
						execute_script=connection.execute_script,
						sasl_username=connection.sasl_username,
						sasl_password=connection.sasl_password,
					)
			else:
				if connection.ssl:
					irc.connectSSL(
						nickname=connection.nickname,
						server=connection.host,
						port=connection.port,
						alternate=connection.alternate,
						password=connection.password,
						username=connection.username,
						realname=connection.realname,
						ssl=connection.ssl,
						gui=self,
						failreconnect=True,
						execute_script=connection.execute_script,
						sasl_username=connection.sasl_username,
						sasl_password=connection.sasl_password,
					)
				else:
					irc.connect(
						nickname=connection.nickname,
						server=connection.host,
						port=connection.port,
						alternate=connection.alternate,
						password=connection.password,
						username=connection.username,
						realname=connection.realname,
						ssl=connection.ssl,
						gui=self,
						failreconnect=True,
						execute_script=connection.execute_script,
						sasl_username=connection.sasl_username,
						sasl_password=connection.sasl_password,
					)

	def connectToIrc(self,connection_info=None):
		if connection_info:
			connection = connection_info
		else:
			connection = ConnectInfo(CONNECTION_MISSING_INFO_ERROR,None,None,None,None,None,None,None,None,None)
			while connection.nickname==CONNECTION_MISSING_INFO_ERROR:
				if config.SIMPLIFIED_DIALOGS:
					connection = ConnectDialogSimplified(self.app,self,'','',self.noexecute,self.donotsave)
				else:
					connection = ConnectDialog(self.app,self,'','',self.noexecute,self.donotsave)
		if connection:

			# User has canceled the dialog, so
			# we return without connecting to anything
			if connection.nickname==CONNECTION_DIALOG_CANCELED: return

			# Check to see if we're already connected to this server
			if config.ASK_BEFORE_MULTIPLE_CONNECTIONS:
				if self.alreadyConnected(connection.host,connection.port):
					msgBox = QMessageBox()
					msgBox.setIconPixmap(QPixmap(SERVER_ICON))
					msgBox.setWindowIcon(QIcon(APPLICATION_ICON))

					if self.dark_mode:
						tcolor = HTML_RED_COLOR_DARK_MODE
					else:
						tcolor = HTML_RED_COLOR

					msgBox.setText(f"""
						<span style="color: {tcolor};"><b>You are already connected to <u>{connection.host}:{connection.port}</u></b>!</span><br><br>

						Are you sure you want to connect to this server again?
						""")
					msgBox.setWindowTitle("Already Connected")

					default_button = msgBox.addButton(" Connect anyway ", QMessageBox.AcceptRole)
					cancel_button = msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
					msgBox.setDefaultButton(cancel_button)

					f = cancel_button.font()
					f.setBold(True)
					cancel_button.setFont(f)

					rval = msgBox.exec()
					if rval == QMessageBox.RejectRole: return

			# Make sure we save the user's "do not save" choice
			self.donotsave = bool(config.DO_NOT_SAVE)
			
			if connection.reconnect:
				if connection.ssl:
					irc.reconnectSSL(
						nickname=connection.nickname,
						server=connection.host,
						port=connection.port,
						alternate=connection.alternate,
						password=connection.password,
						username=connection.username,
						realname=connection.realname,
						ssl=connection.ssl,
						gui=self,
						failreconnect=True,
						execute_script=connection.execute_script,
						sasl_username=connection.sasl_username,
						sasl_password=connection.sasl_password,
					)
				else:
					irc.reconnect(
						nickname=connection.nickname,
						server=connection.host,
						port=connection.port,
						alternate=connection.alternate,
						password=connection.password,
						username=connection.username,
						realname=connection.realname,
						ssl=connection.ssl,
						gui=self,
						failreconnect=True,
						execute_script=connection.execute_script,
						sasl_username=connection.sasl_username,
						sasl_password=connection.sasl_password,
					)
			else:
				if connection.ssl:
					irc.connectSSL(
						nickname=connection.nickname,
						server=connection.host,
						port=connection.port,
						alternate=connection.alternate,
						password=connection.password,
						username=connection.username,
						realname=connection.realname,
						ssl=connection.ssl,
						gui=self,
						failreconnect=True,
						execute_script=connection.execute_script,
						sasl_username=connection.sasl_username,
						sasl_password=connection.sasl_password,
					)
				else:
					irc.connect(
						nickname=connection.nickname,
						server=connection.host,
						port=connection.port,
						alternate=connection.alternate,
						password=connection.password,
						username=connection.username,
						realname=connection.realname,
						ssl=connection.ssl,
						gui=self,
						failreconnect=True,
						execute_script=connection.execute_script,
						sasl_username=connection.sasl_username,
						sasl_password=connection.sasl_password,
					)

	def refreshModeDisplay(self,client):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				if c.client.client_id == client.client_id:
					if hasattr(c,"refreshModeDisplay"): c.refreshModeDisplay()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def refreshChannelList(self,client):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				if c.client.client_id == client.client_id:
					if hasattr(c,"refresh_list"): c.refresh_list()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def refreshAllNicknameDisplays(self):

		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()

			if hasattr(c,"doFontUpdate"): c.doFontUpdate()

	def setAllFont(self,newfont):

		self.setFont(newfont)
		for widget in self.findChildren(QWidget):
			widget.setFont(newfont)

		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()

			c.setFont(newfont)
			for widget in c.findChildren(QWidget):
				widget.setFont(newfont)

			if hasattr(c,"moveChatToBottom"): c.moveChatToBottom(True)
			if hasattr(c,"doFontUpdate"): c.doFontUpdate()

			if hasattr(c,"chat"):
				if config.ONLY_SET_KERNING_TO_CHAT:
					f = c.chat.font()
					f.setLetterSpacing(QFont.AbsoluteSpacing, convert_percent_to_font_kern_setting(config.FONT_KERNING))
					c.chat.setFont(f)

			if hasattr(c,"input"):
				if not config.ONLY_SET_KERNING_TO_CHAT:
					f = c.input.font()
					f.setLetterSpacing(QFont.AbsoluteSpacing, convert_percent_to_font_kern_setting(config.FONT_KERNING))
					c.input.setFont(f)

		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def setCursorBlink(self):
		if config.CURSOR_BLINK:
			QApplication.setCursorFlashTime(config.CURSOR_BLINK_RATE)
		else:
			QApplication.setCursorFlashTime(0)

	def rerenderUserlists(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"userlist"):
				c.rerenderUserlist()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def saveAllUserlistWidths(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"userlist"):
				c.save_userlist_width()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def rerenderUserlistsNetwork(self,client):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				if c.client==client:
					if hasattr(c,"userlist"):
						c.rerenderUserlist()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def rerenderChatsNetwork(self,client):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if c.client==client:
				if c.window_type==CHANNEL_WINDOW:
					c.rerenderChatLog()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def rebuildAllInputMenus(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"buildInputOptionsMenu"):
				c.buildInputOptionsMenu()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def toggleNickDisplay(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"nick_display"):
				c.toggleNickDisplay()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def toggleServNickDisplay(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"toggleServNicks"):
				c.toggleServNicks()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def setAllLanguage(self,newlang):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"menuSetLanguage"):
				c.menuSetLanguage(newlang)
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def reRenderAll(self,show_wait=False):
		if show_wait: QApplication.setOverrideCursor(Qt.WaitCursor)
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"rerenderChatLog"):
				c.rerenderChatLog()
			if hasattr(c,"rerenderEditor"):
				c.rerenderEditor()
			if hasattr(c,"updateTitle"):
				c.updateTitle()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)
		if show_wait: QApplication.restoreOverrideCursor()

	def reRenderAllChats(self,show_wait=False):
		if show_wait: QApplication.setOverrideCursor(Qt.WaitCursor)
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"rerenderChatLog"):
				c.rerenderChatLog()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)
		if show_wait: QApplication.restoreOverrideCursor()

	def reRenderClient(self,client,show_wait=False):
		if show_wait: QApplication.setOverrideCursor(Qt.WaitCursor)
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				if c.client==client:
					if hasattr(c,"rerenderChatLog"):
						c.rerenderChatLog()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)
		if show_wait: QApplication.restoreOverrideCursor()

	def reApplyStyle(self):
		QApplication.setOverrideCursor(Qt.WaitCursor)
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"default_style"):
				if self.dark_mode:
					c.default_style = styles.loadDarkDefault()
				else:
					c.default_style = styles.loadDefault()
			if hasattr(c,"applyStyle"):
				c.applyStyle()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)
		QApplication.restoreOverrideCursor()

	def updateInterval(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"newLogInterval"):
				c.newLogInterval()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def updateStatusBar(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"toggleStatusBar"):
				c.toggleStatusBar()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def reload_settings(self):
		QApplication.setOverrideCursor(Qt.WaitCursor)

		config.load_settings(config.CONFIG_FILE)
		user.load_user(user.USER_FILE)

		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"reload_settings"):
				c.reload_settings()
			if hasattr(c,"client"):
				if user.USERINFO=='':
					c.client.userinfo = None
				else:
					c.client.userinfo = user.USERINFO
				if user.FINGER=='':
					c.client.fingerReply = None
				else:
					c.client.fingerReply = user.FINGER

		if config.SET_SUBWINDOW_ORDER.casefold()=='creation':
			self.MDI.setActivationOrder(QMdiArea.CreationOrder)
		elif config.SET_SUBWINDOW_ORDER.casefold()=='stacking':
			self.MDI.setActivationOrder(QMdiArea.StackingOrder)
		elif config.SET_SUBWINDOW_ORDER.casefold()=='activation':
			self.MDI.setActivationOrder(QMdiArea.ActivationHistoryOrder)
		else:
			# Default
			self.MDI.setActivationOrder(QMdiArea.CreationOrder)

		if not self.ontop:
			if config.ALWAYS_ON_TOP:
				self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
				if self.hotkey_manager!=None: self.hotkey_manager.toggleTop()
				if self.ignore_manager!=None: self.ignore_manager.toggleTop()
				if self.plugin_manager!=None: self.plugin_manager.toggleTop()

			else:
				self.setWindowFlags(self.windowFlags() & ~Qt.WindowStaysOnTopHint)
				if self.hotkey_manager!=None: self.hotkey_manager.toggleTop()
				if self.ignore_manager!=None: self.ignore_manager.toggleTop()
				if self.plugin_manager!=None: self.plugin_manager.toggleTop()

		if not self.fullscreen:
			if config.SHOW_FULL_SCREEN:
				self.showFullScreen()
			else:
				if self.was_maximized:
					self.showMaximized()
				else:
					self.show()

		if config.SHOW_SYSTRAY_ICON==False:
			self.tray.setVisible(False)
		else:
			self.tray.setVisible(True)

		self.buildSettingsMenu()
		self.buildWindowsMenu()
		self.toggleSpellcheck()
		self.toggleInputMenu()
		self.toggleServNickDisplay()
		self.toggleRefreshButton()
		self.toggleBackground()
		self.updateStatusBar()
		self.toggleServerToolbar()
		self.toggleRubberbanding()
		self.toggleScrollbar()
		self.toggleCursorWidth()
		self.toggleUserinfo()
		self.setCursorBlink()
		self.refreshAllTopic()
		self.toggleRerender()
		self.saveAllUserlistWidths()

		if config.SHOW_CHANNEL_TOPIC:
			self.showAllTopic()
		else:
			self.hideAllTopic()

		if not config.ENABLE_HOTKEYS:
			if self.hotkey_manager!=None:
				self.hotkey_manager.close()

		if config.SHOW_SYSTRAY_ICON:
			self.tray.setVisible(True)
			self.tray.show()
			self.buildSystrayMenu()
		else:
			self.tray.setVisible(False)
			self.tray.hide()

		irc.new_error_nickname()
		irc.toggleHeartbeat()

		self.MDI.viewport().update()

		QApplication.restoreOverrideCursor()

	def handleUserInputHotkey(self,window,user_input):

		# Handle chat commands
		if commands.handleChatCommands(self,window,user_input): return

		# Handle common commands
		if commands.handleCommonCommands(self,window,user_input): return

		t = Message(ERROR_MESSAGE,'',f"\"{user_input}\" is not a recognized command")
		window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def handleConsoleInputHotkey(self,window,user_input):
		
		# Handle common commands
		if commands.handleCommonCommands(self,window,user_input): return

		t = Message(ERROR_MESSAGE,'',f"\"{user_input}\" is not a recognized command")
		window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

	def handleUserInput(self,window,user_input):

		# Handle chat commands
		if commands.handleChatCommands(self,window,user_input): return

		# Handle common commands
		if commands.handleCommonCommands(self,window,user_input): return

		if len(user_input)>0:
			if config.COMMAND_ERROR_PROTECTION:
				if user_input.strip().startswith(config.ISSUE_COMMAND_SYMBOL):
					# Allow users to "escape" the initial "issue command symbol"
					# if they want to send a "command-like" message
					if not user_input.strip().startswith(config.ISSUE_COMMAND_SYMBOL*2):
						ui = user_input.strip().split(' ').pop(0)
						t = Message(ERROR_MESSAGE,'',f"\"{ui}\" is not a recognized command")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return
					else:
						# "Issue command" symbol has been doubled, so the user intends
						# to send it as part of the message; strip the first one from
						# the message before we send it
						user_input = user_input.replace(config.ISSUE_COMMAND_SYMBOL,'',1)

			# Client has issued a chat message, so send it

			# Handle MERK markup
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: user_input = markdown_to_irc(user_input)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: user_input = inject_irc_colors(user_input)
			
			# Add emojis to the message
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: user_input = emojize(user_input,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: user_input = asciimojize(user_input)

			window.client.msg(window.name, user_input)

			# Write private messages to the server window, if the
			# user has that option enabled
			if window.window_type==PRIVATE_WINDOW:
				if config.WRITE_PRIVATE_MESSAGES_TO_SERVER_WINDOW:
					w = self.getServerWindow(window.client)
					if w:
						t = Message(SELF_MESSAGE,window.client.nickname,user_input)
						w.writeText(t)

	def handleConsoleInput(self,window,user_input):
		
		# Handle common commands
		if commands.handleCommonCommands(self,window,user_input): return

		# Unrecognized command, show an error
		if user_input.strip().startswith(config.ISSUE_COMMAND_SYMBOL):
			ui = user_input.strip().split(' ').pop(0)
		else:
			ui = user_input
		t = Message(ERROR_MESSAGE,'',f"\"{ui}\" is not a recognized command")
		window.writeText(t)

	def closeAndRemoveAllWindows(self):
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				if c.window_type==SERVER_WINDOW:
					msg = config.DEFAULT_QUIT_MESSAGE
					if config.INTERPOLATE_ALIASES_INTO_QUIT_MESSAGE:
						commands.buildTemporaryAliases(self,c)
						msg = commands.interpolateAliases(msg,c)
						commands.TEMPORARY_ALIAS = {}
					if config.ENABLE_MARKDOWN_MARKUP and c.use_markdown: msg = markdown_to_irc(msg)
					if config.ENABLE_IRC_COLOR_MARKUP and c.use_color: msg = inject_irc_colors(msg)
					if config.ENABLE_EMOJI_SHORTCODES and c.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
					if config.ENABLE_ASCIIMOJI_SHORTCODES and c.use_asciimoji: msg = asciimojize(msg)
					c.client.quit(msg)
			else:
				if hasattr(c,"force_close"): c.force_close = True
				window.close()

	def openPrivate(self,client,nick):

		# Find and raise the private chat window
		# if it already exists
		w = self.getSubWindow(nick,client)
		if w:
			self.showSubWindow(w)
			return

		# Create a new private chat window
		w = self.newPrivateWindow(nick,client)
		self.showSubWindow(w)

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		return w

	def getCurrentChat(self):
		w = self.MDI.activeSubWindow()
		if w==None: return None
		for window in self.MDI.subWindowList():
			if w==window:
				c = window.widget()
				if c.window_type==CHANNEL_WINDOW:
					return c
				elif c.window_type==PRIVATE_WINDOW:
					return c
				elif c.window_type==SERVER_WINDOW:
					return c
		return None

	def getWindow(self,channel,client):
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"name"):
				if c.name.casefold() == channel.casefold():
					if hasattr(c,"client"):
						if c.client.client_id == client.client_id:
							return c
		return None

	def getServerWindow(self,client):
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==SERVER_WINDOW:
					if hasattr(c,"client"):
						if c.client.client_id == client.client_id:
							return c
		return None

	def hideServerWindow(self,client):
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==SERVER_WINDOW:
					if hasattr(c,"client"):
						if c.client.client_id == client.client_id:
							if hasattr(c,"force_close"): c.force_close = True
							window.hide()
							window.close()
							self.hiding[client.client_id] = client
							self.buildWindowsMenu()

	def getSubWindow(self,channel,client):
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"name"):
				if c.name.casefold() == channel.casefold():
					if hasattr(c,"client"):
						if c.client.client_id == client.client_id:
							return window
		return None

	def getSubWindowHostid(self,hostid,client):
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"name"):
				if hasattr(c,"client"):
					if c.client.client_id == client.client_id:
						if f"{c.client.server.casefold()}:{c.client.port}"==hostid.casefold():
							if c.window_type==SERVER_WINDOW:
								return window
		return None

	def getSubWindowCommand(self,channel,client):
		if channel==BLANK_OR_SERVER_WINDOW_SYMBOL:
			for window in self.MDI.subWindowList():
				c = window.widget()
				if hasattr(c,"client"):
					if c.client.client_id == client.client_id:
						if c.window_type==SERVER_WINDOW:
							return window
			return None

		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"name"):
				if c.name.casefold() == channel.casefold():
					if hasattr(c,"client"):
						if c.client.client_id == client.client_id:
							return window
		return None

	def getServerSubWindow(self,client):
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==SERVER_WINDOW:
					if hasattr(c,"client"):
						if c.client.client_id == client.client_id:
							return window
		return None

	def getAllClients(self):
		output = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==SERVER_WINDOW:
					if hasattr(c,"client"):
						if c.client.registered:
							output.append(c.client)
		return output

	def getAllHostids(self):
		output = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==SERVER_WINDOW:
					if hasattr(c,"client"):
						if c.client.registered:
							output.append(f"{c.client.server}:{c.client.port}")
		return output

	def getAllHosts(self):
		output = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==SERVER_WINDOW:
					if hasattr(c,"client"):
						if c.client.registered:
							output.append(f"{c.client.server}")
		return output

	def getAllPartHostIds(self):
		output = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==SERVER_WINDOW:
					if hasattr(c,"client"):
						if c.client.registered:
							if '.' in c.client.server:
								for s in c.client.server.split('.'):
									output.append(s)
		return list(set(output))

	def getAllPorts(self):
		output = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==SERVER_WINDOW:
					if hasattr(c,"client"):
						if c.client.registered:
							output.append(f':{c.client.port}')
		return output

	def getAllServerNames(self):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==SERVER_WINDOW:
					retval.append(c.name)
		return retval

	def getAllServerWindows(self):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==SERVER_WINDOW:
					retval.append(window)
		return retval

	def getAllChannelWindows(self):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==CHANNEL_WINDOW:
					retval.append(window)
		return retval

	def getAllPrivateWindows(self):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==PRIVATE_WINDOW:
					retval.append(window)
		return retval

	def getAllConnectedServerWindows(self):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==SERVER_WINDOW:
					if c.client.registered==True:
						retval.append(window)
		return retval

	def getAllConnectedChatWindows(self,client):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==CHANNEL_WINDOW:
					if c.client.registered==True:
						if c.client==client:
							retval.append(window)
				elif c.window_type==PRIVATE_WINDOW:
					if c.client.registered==True:
						if c.client==client:
							retval.append(window)
		return retval

	def getAllConnectedWindows(self,client):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==CHANNEL_WINDOW:
					if c.client.registered==True:
						if c.client==client:
							retval.append(c)
				elif c.window_type==PRIVATE_WINDOW:
					if c.client.registered==True:
						if c.client==client:
							retval.append(c)
				elif c.window_type==SERVER_WINDOW:
					if c.client.registered==True:
						if c.client==client:
							retval.append(c)
		return retval

	def getAllAllConnectedWindows(self):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==CHANNEL_WINDOW:
					if c.client.registered==True:
						retval.append(c)
				elif c.window_type==PRIVATE_WINDOW:
					if c.client.registered==True:
						retval.append(c)
				elif c.window_type==SERVER_WINDOW:
					if c.client.registered==True:
						retval.append(c)
		return retval

	def getAllAllConnectedSubWindows(self):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==CHANNEL_WINDOW:
					if c.client.registered==True:
						retval.append(window)
				elif c.window_type==PRIVATE_WINDOW:
					if c.client.registered==True:
						retval.append(window)
				elif c.window_type==SERVER_WINDOW:
					if c.client.registered==True:
						retval.append(window)
		return retval

	def getTotalWindows(self):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==CHANNEL_WINDOW:
					retval.append(c)
				elif c.window_type==PRIVATE_WINDOW:
					retval.append(c)
				elif c.window_type==SERVER_WINDOW:
					retval.append(c)
		return retval

	def getAllSubWindows(self,client):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				if c.client.client_id == client.client_id:
					retval.append(window)
		return retval

	def getAllHiddenSubWindows(self):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if not window.isVisible():
				retval.append(window)
		return retval

	def getAllSubChatWindows(self,client):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				if c.client.client_id == client.client_id:
					if c.window_type==CHANNEL_WINDOW:
						retval.append(window)
					elif c.window_type==PRIVATE_WINDOW:
						retval.append(window)
		return retval

	def getAllSubChannelWindows(self,client):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				if c.client.client_id == client.client_id:
					if c.window_type==CHANNEL_WINDOW:
						retval.append(window)
		return retval

	def hideAllTopic(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==CHANNEL_WINDOW:
					c.hideTopic()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def showAllTopic(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==CHANNEL_WINDOW:
					c.showTopic()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def refreshAllTopic(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==CHANNEL_WINDOW:
					c.setTopic(c.channel_topic)
					c.topic.refresh()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def getAllChatNames(self):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				retval.append(window.widget().name)
		return retval

	def getAllSubChannelWindows(self,client):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				if c.client.client_id == client.client_id:
					if c.window_type==CHANNEL_WINDOW:
						retval.append(window)
		return retval

	def getAllSubPrivateWindows(self,client):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				if c.client.client_id == client.client_id:
					if c.window_type==PRIVATE_WINDOW:
						retval.append(window)
		return retval

	def showSubWindow(self,window):
		window.showNormal()
		self.MDI.setActiveSubWindow(window)
		self.buildWindowsMenu()

	def showSubWindowMaximized(self,window):
		if window.isMaximized():
			window.showNormal()
		else:
			window.showMaximized()
		self.MDI.setActiveSubWindow(window)

	def hideSubWindow(self,subwindow_id):
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"subwindow_id"):
				if c.subwindow_id==subwindow_id:
					window.hide()
		self.buildWindowsMenu()

	def closeSubWindow(self,subwindow_id):
		# Step through the list of MDI windows
		# and remove the subwindow associated with this ID
		for window in self.MDI.subWindowList():

			# Get the chat window instance associated
			# with the current subwindow
			c = window.widget()

			if hasattr(c,"name") and hasattr(c,"client"):
				copy = []
				for e in self.unread_messages:
					if e[0]==c.client and e[1]==c.name:
						pass
					else:
						copy.append(e)

				self.unread_messages = list(copy)

			# Check to see if the subwindow_id passed
			# to this function is the one we're looking
			# to remove
			if hasattr(c,"subwindow_id"):
				if c.subwindow_id==subwindow_id:
					# Pass the *SUBWINDOW* widget to actually
					# delete it from the MDI area
					self.MDI.removeSubWindow(window)
					if hasattr(c,"hide"):
						c.hide()
			
					if hasattr(c,"window_type"):

						if c.window_type==SERVER_WINDOW or c.window_type==CHANNEL_WINDOW or c.window_type==PRIVATE_WINDOW:
							plugins.call(self,"close",name=c.name)

						# If the editor was just closed, is in
						# "plugin mode", and the plugin manager
						# is open, move focus to the plugin manager
						# instead of another subwindow
						if c.window_type==EDITOR_WINDOW:
							if self.plugin_manager!=None:
								if hasattr(c,"python"):
									if c.python==True:
										self.plugin_manager.activateWindow()
										if c.changed==False:
											if c.is_in_plugin_directory():
												if config.AUTO_RELOAD_ON_CLOSE:
													self.plugin_manager.reload_plugins()
							else:
								if hasattr(c,"python"):
									if c.python==True:
										if c.changed==False:
											if c.is_in_plugin_directory():
												if config.AUTO_RELOAD_ON_CLOSE:
													plugins.call(self,"unload")
													errors = plugins.load_plugins(self)
													if len(errors)>0:
														msgBox = QMessageBox()
														msgBox.setIconPixmap(QPixmap(PLUGIN_ICON))
														msgBox.setWindowIcon(QIcon(APPLICATION_ICON))
														if len(errors)>1:
															msgBox.setText("There were errors loading plugins!")
														else:
															msgBox.setText("There was an error loading plugins!")
														msgBox.setInformativeText("\n".join(errors))
														msgBox.setWindowTitle("Plugin load error")
														msgBox.setStandardButtons(QMessageBox.Ok)
														msgBox.exec()
		has_visible = False
		for window in self.MDI.subWindowList():
			if window.isVisible(): has_visible = True
		if has_visible:
			self.MDI.activatePreviousSubWindow()
		else:
			if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
				self.setWindowTitle(' ')
			else:
				self.setWindowTitle(self.application_title_name)
		self.buildWindowsMenu()

	def hasSubWindow(self,subwindow):
		for window in self.MDI.subWindowList():
			if window==subwindow: return True
		return False

	def toggleRubberbanding(self):
		for window in self.MDI.subWindowList():
			if config.RUBBER_BAND_RESIZE:
				window.setOption(QMdiSubWindow.RubberBandResize, True)
			else:
				window.setOption(QMdiSubWindow.RubberBandResize, False)
			if config.RUBBER_BAND_MOVE:
				window.setOption(QMdiSubWindow.RubberBandMove, True)
			else:
				window.setOption(QMdiSubWindow.RubberBandMove, False)

	def handle_pre_activation(self, subwindow):
		if hasattr(subwindow,"widget"):
			c = subwindow.widget()
			if hasattr(c,"input"): c.input.setFocus()

	def newChannelWindow(self,name,client):
		w = MerkSubwindow(self)
		w.setWidget(widgets.Window(name,client,CHANNEL_WINDOW,self.app,self))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(CHANNEL_WINDOW_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		w.aboutToActivate.connect(lambda: self.handle_pre_activation(w))
		self.MDI.addSubWindow(w)
		w.show()
		self.buildWindowsMenu()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		plugins.call(self,"subwindow",window=w.widget())

		self.at_least_one_window_has_spawned = True

		return w

	def newServerWindow(self,name,client):
		w = MerkSubwindow(self)
		w.setWidget(widgets.Window(name,client,SERVER_WINDOW,self.app,self))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(CONSOLE_WINDOW_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		w.aboutToActivate.connect(lambda: self.handle_pre_activation(w))
		self.MDI.addSubWindow(w)
		w.show()
		self.buildWindowsMenu()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		plugins.call(self,"subwindow",window=w.widget())

		self.at_least_one_window_has_spawned = True

		return w

	def newPrivateWindow(self,name,client):
		w = MerkSubwindow(self)
		w.setWidget(widgets.Window(name,client,PRIVATE_WINDOW,self.app,self))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(PRIVATE_WINDOW_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		w.aboutToActivate.connect(lambda: self.handle_pre_activation(w))
		self.MDI.addSubWindow(w)
		w.show()
		self.buildWindowsMenu()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		plugins.call(self,"subwindow",window=w.widget())

		self.at_least_one_window_has_spawned = True

		# Add in nick to all_visible_nicks
		added_nick = False
		if not name in client.all_visible_nicknames:
			client.all_visible_nicknames.append(name)
			added_nick = True

		if added_nick:
			# Re-sort the all_visible_nicks list
			client.all_visible_nicknames = sorted(list(set(client.all_visible_nicknames)),key=str.lower)

		return w

	def newEditorWindow(self):
		w = MerkSubwindow(self)
		w.setWidget(widgets.ScriptEditor(None,self,w))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(SCRIPT_MENU_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		self.toolsMenu.close()
		self.buildWindowsMenu()
		w.show()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		return w

	def newEditorPluginFileBlank(self,filename):
		w = MerkSubwindow(self)
		w.setWidget(widgets.ScriptEditor(filename,self,w,True,True))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(PYTHON_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		self.toolsMenu.close()
		self.buildWindowsMenu()
		w.show()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		return w

	def newEditorPlugin(self):
		w = MerkSubwindow(self)
		w.setWidget(widgets.ScriptEditor(None,self,w,True))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(PYTHON_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		self.toolsMenu.close()
		self.buildWindowsMenu()
		w.show()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		return w

	def newEditorPluginBlank(self):
		w = MerkSubwindow(self)
		w.setWidget(widgets.ScriptEditor(None,self,w,True,True))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(PYTHON_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		self.toolsMenu.close()
		self.buildWindowsMenu()
		w.show()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		return w

	def newEditorPluginFile(self,filename):
		w = MerkSubwindow(self)
		w.setWidget(widgets.ScriptEditor(filename,self,w,True))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(PYTHON_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		self.toolsMenu.close()
		self.buildWindowsMenu()
		w.show()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		return w

	def openPythonEditor(self,filename):
		if not config.ENABLE_PLUGIN_EDITOR: return
		for window in self.getAllEditorWindows():
			if hasattr(window,"widget"):
				c = window.widget()
				if c.python:
					if c.filename==filename:
						window.show()
						self.toolsMenu.close()
						window.setFocus()
						return
		self.newEditorPluginFile(filename)

	def openPythonEditorCommand(self,filename):
		if not config.ENABLE_PLUGIN_EDITOR: return
		for window in self.getAllEditorWindows():
			if hasattr(window,"widget"):
				c = window.widget()
				if c.python:
					if c.filename==filename:
						window.show()
						self.toolsMenu.close()
						window.setFocus()
						return
		self.newEditorPluginFileBlank(filename)

	def newEditorWindowFile(self,filename):
		w = MerkSubwindow(self)
		w.setWidget(widgets.ScriptEditor(filename,self,w))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(SCRIPT_MENU_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		self.toolsMenu.close()
		self.buildWindowsMenu()
		w.show()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		return w

	def newEditorWindowContents(self,contents):
		w = MerkSubwindow(self)
		w.setWidget(widgets.ScriptEditor(None,self,w,False,False,contents))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(SCRIPT_MENU_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		self.toolsMenu.close()
		self.buildWindowsMenu()
		w.show()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		return w

	def newEditorWindowSave(self,filename):
		w = MerkSubwindow(self)
		w.setWidget(widgets.ScriptEditor(filename,self,w,False,False,None,True))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(SCRIPT_MENU_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		self.toolsMenu.close()
		self.buildWindowsMenu()
		w.show()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		return w

	def openEditor(self,filename):
		for window in self.getAllEditorWindows():
			if hasattr(window,"widget"):
				c = window.widget()
				if not c.python:
					if c.filename==filename:
						window.show()
						self.toolsMenu.close()
						window.setFocus()
						return
		self.newEditorWindowFile(filename)

	def newEditorWindowConnect(self,hostid):
		w = MerkSubwindow(self)
		w.setWidget(widgets.ScriptEditor(None,self,w))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(SCRIPT_MENU_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		self.toolsMenu.close()
		self.buildWindowsMenu()
		w.show()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		c = w.widget()
		c.openScript(hostid)

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		return w

	def openEditorConnect(self,hostid):
		for window in self.getAllEditorWindows():
			if hasattr(window,"widget"):
				c = window.widget()
				if not c.python:
					if c.filename==None and c.current_user_script==hostid:
						window.show()
						self.toolsMenu.close()
						window.setFocus()
						return
		self.newEditorWindowConnect(hostid)

	def newListWindow(self,client,parent):
		QApplication.setOverrideCursor(Qt.WaitCursor)
		w = MerkSubwindow(self)
		w.setWidget(widgets.ChannelList(client,client.server_channel_list,self))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(SEARCH_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		w.show()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		client.channel_list_window = w
		self.buildWindowsMenu()

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()
		QApplication.restoreOverrideCursor()
		return w

	def newReadmeWindow(self):
		w = MerkSubwindow(self)
		w.setWidget(widgets.ReadMe(self))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(README_MENU_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		w.show()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		self.readme_window = w
		self.buildWindowsMenu()

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		return w

	def newLogdumpWindow(self,contents,title):
		w = MerkSubwindow(self)
		w.setWidget(widgets.LogDump(self,contents,title))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(README_MENU_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		w.show()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		self.log_dump_window = w
		self.buildWindowsMenu()

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		return w

	def newLogManager(self):
		w = MerkSubwindow(self)
		if config.SIMPLIFIED_DIALOGS:
			w.setWidget(widgets.LogManager(logs.LOG_DIRECTORY,self,True,self.app))
		else:
			w.setWidget(widgets.LogManager(logs.LOG_DIRECTORY,self,False,self.app))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(LOG_MENU_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		w.show()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		self.log_manager = w
		self.buildWindowsMenu()

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		return w

	def newLogManagerTarget(self,target):
		w = MerkSubwindow(self)
		if config.SIMPLIFIED_DIALOGS:
			w.setWidget(widgets.LogManager(logs.LOG_DIRECTORY,self,True,self.app,target))
		else:
			w.setWidget(widgets.LogManager(logs.LOG_DIRECTORY,self,False,self.app,target))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(LOG_MENU_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		w.show()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		self.log_manager = w
		self.buildWindowsMenu()

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		return w

	def newLogManagerMax(self):
		w = MerkSubwindow(self)
		if config.SIMPLIFIED_DIALOGS:
			w.setWidget(widgets.LogManager(logs.LOG_DIRECTORY,self,True,self.app))
		else:
			w.setWidget(widgets.LogManager(logs.LOG_DIRECTORY,self,False,self.app))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		w.setWindowIcon(QIcon(LOG_MENU_ICON))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		w.showMaximized()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		self.log_manager = w
		self.buildWindowsMenu()

		return w

	def getConsole(self,plugin):
		for window in self.MDI.subWindowList():
			if hasattr(window,"widget"):
				c = window.widget()
				if c.window_type==PLUGIN_CONSOLE:
					if c.plugin._id==plugin._id:
						return [window,c]
		return [None,None]

	def closeConsole(self,plugin):
		for window in self.MDI.subWindowList():
			if hasattr(window,"widget"):
				c = window.widget()
				if c.window_type==PLUGIN_CONSOLE:
					if c.plugin._id==plugin._id:
						c.force_close = True
						c.close()
						window.close()

	def openConsole(self,plugin):
		for window in self.MDI.subWindowList():
			if hasattr(window,"widget"):
				c = window.widget()
				if c.window_type==PLUGIN_CONSOLE:
					if c.plugin._id==plugin._id:
						return [window,c]
		w = self.newPluginConsole(plugin)
		c = w.widget()
		return [w,c]

	def newPluginConsole(self,plugin):
		w = MerkSubwindow(self)
		w.setWidget(widgets.ConsoleWindow(self,plugin))
		w.resize(config.DEFAULT_SUBWINDOW_WIDTH,config.DEFAULT_SUBWINDOW_HEIGHT)
		icon = PLUGIN_ICON
		if plugin._icon!=None: icon = plugin._icon
		w.setWindowIcon(QIcon(icon))
		w.setAttribute(Qt.WA_DeleteOnClose)
		w.setBackground(config.SUBWINDOW_BACKGROUND)
		self.MDI.addSubWindow(w)
		if config.SHOW_PLUGIN_CONSOLE_ON_CREATION: w.show()

		if config.RUBBER_BAND_RESIZE:
			w.setOption(QMdiSubWindow.RubberBandResize, True)

		if config.RUBBER_BAND_MOVE:
			w.setOption(QMdiSubWindow.RubberBandMove, True)

		self.buildWindowsMenu()

		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: w.showMaximized()

		return w

	def openLinkInBrowser(self,url):
		u = QUrl()
		u.setUrl(url)
		QDesktopServices.openUrl(u)

		self.helpMenu.close()

	def openNetworkInBrowser(self,url):
		u = QUrl()
		u.setUrl(url)
		QDesktopServices.openUrl(u)

		self.windowsMenu.close()

	def toggleBackground(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			window.setBackground(config.SUBWINDOW_BACKGROUND)
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def toggleScrollbar(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==CHANNEL_WINDOW:
					if config.HIDE_USERLIST_HORIZONTAL_SCROLLBAR:
						c.userlist.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
					else:
						c.userlist.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def swapAllUserlists(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==CHANNEL_WINDOW:
					c.swapUserlist()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def toggleAllUserlists(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==CHANNEL_WINDOW:
					c.showHideUserlist()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def toggleSpellcheck(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if hasattr(c,"buildInputOptionsMenu"):
					c.buildInputOptionsMenu()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def toggleRerender(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"toggleChatRerender"):
				c.toggleChatRerender()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def toggleInputMenu(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if hasattr(c,"toggleInputMenu"):
					c.toggleInputMenu()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def toggleRefreshButton(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if hasattr(c,"toggleRefreshButton"):
					c.toggleRefreshButton()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def toggleServerToolbar(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if hasattr(c,"toggleServerToolbar"):
					c.toggleServerToolbar()
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)

	def toggleCursorWidth(self):
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"input"):
				if hasattr(c.input,"setCursorWidth"):
					c.input.setCursorWidth(config.INPUT_CURSOR_WIDTH)

	def toggleUserinfo(self):
		user.load_user(user.USER_FILE)
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"client"):
				if user.USERINFO=='':
					c.client.userinfo = None
				else:
					c.client.userinfo = user.USERINFO
				if user.FINGER=='':
					c.client.fingerReply = None
				else:
					c.client.fingerReply = user.FINGER

	def clearCommandHistory(self):
		w = self.MDI.activeSubWindow()
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if hasattr(c,"history_buffer"):
					c.history_buffer = []
		if is_deleted(w)==False:
			self.MDI.setActiveSubWindow(w)


	# |--------------|
	# | MENU METHODS |
	# |--------------|

	def settingsAskDisco(self):
		if config.ASK_BEFORE_DISCONNECT:
			config.ASK_BEFORE_DISCONNECT = False
		else:
			config.ASK_BEFORE_DISCONNECT = True
		self.save_config()
		self.buildSettingsMenu()

	def settingsAskRecon(self):
		if config.ASK_BEFORE_RECONNECT:
			config.ASK_BEFORE_RECONNECT = False
		else:
			config.ASK_BEFORE_RECONNECT = True
		self.save_config()
		self.buildSettingsMenu()

	def settingsMinimToTray(self):
		if config.MINIMIZE_TO_SYSTRAY:
			config.MINIMIZE_TO_SYSTRAY = False
		else:
			config.MINIMIZE_TO_SYSTRAY = True
		self.save_config()
		self.buildSettingsMenu()

	def settingsSpell(self):
		if config.ENABLE_SPELLCHECK:
			config.ENABLE_SPELLCHECK = False
		else:
			config.ENABLE_SPELLCHECK = True
		self.save_config()
		self.toggleSpellcheck()
		self.buildSettingsMenu()

	def settingsSaveChan(self):
		if config.SAVE_CHANNEL_LOGS:
			config.SAVE_CHANNEL_LOGS = False
		else:
			config.SAVE_CHANNEL_LOGS = True
		self.save_config()
		self.buildSettingsMenu()

	def settingsLoadChan(self):
		if config.LOAD_CHANNEL_LOGS:
			config.LOAD_CHANNEL_LOGS = False
		else:
			config.LOAD_CHANNEL_LOGS = True
		self.save_config()
		self.buildSettingsMenu()

	def settingsSavePriv(self):
		if config.SAVE_PRIVATE_LOGS:
			config.SAVE_PRIVATE_LOGS = False
		else:
			config.SAVE_PRIVATE_LOGS = True
		self.save_config()
		self.buildSettingsMenu()

	def settingsLoadPriv(self):
		if config.LOAD_PRIVATE_LOGS:
			config.LOAD_PRIVATE_LOGS = False
		else:
			config.LOAD_PRIVATE_LOGS = True
		self.save_config()
		self.buildSettingsMenu()

	def settingsNotifyLost(self):
		if config.NOTIFY_ON_LOST_OR_FAILED_CONNECTION:
			config.NOTIFY_ON_LOST_OR_FAILED_CONNECTION = False
		else:
			config.NOTIFY_ON_LOST_OR_FAILED_CONNECTION = True
		self.save_config()
		self.buildSettingsMenu()

	def menuSetLanguage(self,lang):
		config.DEFAULT_SPELLCHECK_LANGUAGE = lang
		self.save_config()
		self.setAllLanguage(config.DEFAULT_SPELLCHECK_LANGUAGE)
		self.buildSettingsMenu()

	def settingsColor(self):
		QApplication.setOverrideCursor(Qt.WaitCursor)
		if config.DISPLAY_IRC_COLORS:
			config.DISPLAY_IRC_COLORS = False
		else:
			config.DISPLAY_IRC_COLORS = True
		self.save_config()
		self.reRenderAll()
		QApplication.restoreOverrideCursor()
		self.buildSettingsMenu()

	def settingsMarkdown(self):
		if config.ENABLE_MARKDOWN_MARKUP:
			config.ENABLE_MARKDOWN_MARKUP = False
		else:
			config.ENABLE_MARKDOWN_MARKUP = True
		self.save_config()
		self.buildSettingsMenu()
		self.rebuildAllInputMenus()

	def settingsSnap(self):
		if config.SUBWINDOW_SNAPPING:
			config.SUBWINDOW_SNAPPING = False
		else:
			config.SUBWINDOW_SNAPPING = True
		self.save_config()
		self.buildSettingsMenu()

	def settingsResize(self):
		if config.RUBBER_BAND_RESIZE:
			config.RUBBER_BAND_RESIZE = False
		else:
			config.RUBBER_BAND_RESIZE = True
		self.save_config()
		self.toggleRubberbanding()
		self.buildSettingsMenu()

	def settingsMove(self):
		if config.RUBBER_BAND_MOVE:
			config.RUBBER_BAND_MOVE = False
		else:
			config.RUBBER_BAND_MOVE = True
		self.save_config()
		self.toggleRubberbanding()
		self.buildSettingsMenu()

	def settingsInputColor(self):
		if config.ENABLE_IRC_COLOR_MARKUP:
			config.ENABLE_IRC_COLOR_MARKUP = False
		else:
			config.ENABLE_IRC_COLOR_MARKUP = True
		self.save_config()
		self.buildSettingsMenu()
		self.rebuildAllInputMenus()

	def settingsUseEmojis(self):
		if config.ENABLE_EMOJI_SHORTCODES:
			config.ENABLE_EMOJI_SHORTCODES = False
		else:
			config.ENABLE_EMOJI_SHORTCODES = True
		self.save_config()
		self.buildSettingsMenu()
		self.rebuildAllInputMenus()

	def settingsUseAsciimoji(self):
		if config.ENABLE_ASCIIMOJI_SHORTCODES:
			config.ENABLE_ASCIIMOJI_SHORTCODES = False
		else:
			config.ENABLE_ASCIIMOJI_SHORTCODES = True
		self.save_config()
		self.buildSettingsMenu()
		self.rebuildAllInputMenus()

	def settingsLinks(self):
		QApplication.setOverrideCursor(Qt.WaitCursor)
		if config.CONVERT_URLS_TO_LINKS:
			config.CONVERT_URLS_TO_LINKS = False
		else:
			config.CONVERT_URLS_TO_LINKS = True
		self.save_config()
		self.reRenderAll()
		QApplication.restoreOverrideCursor()
		self.buildSettingsMenu()

	def settingsNicks(self):
		QApplication.setOverrideCursor(Qt.WaitCursor)
		if config.HIGHLIGHT_NICKS_IN_CHAT:
			config.HIGHLIGHT_NICKS_IN_CHAT = False
		else:
			config.HIGHLIGHT_NICKS_IN_CHAT = True
		self.save_config()
		self.reRenderAll()
		QApplication.restoreOverrideCursor()
		self.buildSettingsMenu()

	def settingsWHighlight(self):
		QApplication.setOverrideCursor(Qt.WaitCursor)
		if config.HIGHLIGHT_WORDS_IN_CHAT:
			config.HIGHLIGHT_WORDS_IN_CHAT = False
		else:
			config.HIGHLIGHT_WORDS_IN_CHAT = True
		self.save_config()
		self.reRenderAll()
		QApplication.restoreOverrideCursor()
		self.buildSettingsMenu()

	def settingsAudio(self):
		if config.SOUND_NOTIFICATIONS:
			config.SOUND_NOTIFICATIONS = False
		else:
			config.SOUND_NOTIFICATIONS = True
		self.save_config()
		self.buildSettingsMenu()

	def settingsPlugins(self):
		if config.ENABLE_PLUGINS:
			config.ENABLE_PLUGINS = False
		else:
			config.ENABLE_PLUGINS = True
		self.save_config()
		self.buildSettingsMenu()

		if not config.ENABLE_PLUGINS:
			if self.plugin_manager!=None:
				self.plugin_manager.close()

			for window in self.getAllEditorWindows():
				if hasattr(window,"widget"):
					c = window.widget()
					if c.python:
						c.force_close = True
						c.close()

	def settingsShortcuts(self):
		if config.APPLICATION_SHORTCUTS:
			config.APPLICATION_SHORTCUTS = False
		else:
			config.APPLICATION_SHORTCUTS = True
		self.save_config()
		self.buildSettingsMenu()

	def settingsScripting(self):
		if config.ENABLE_SCRIPTING_ENGINE:
			config.ENABLE_SCRIPTING_ENGINE = False
		else:
			config.ENABLE_SCRIPTING_ENGINE = True
		self.save_config()
		self.buildSettingsMenu()

		if not config.ENABLE_SCRIPTING_ENGINE:
			for window in self.getAllEditorWindows():
				if hasattr(window,"widget"):
					c = window.widget()
					if not c.python:
						c.force_close = True
						c.close()

			for w in self.getAllServerWindows():
				c = w.widget()
				c.script_button.hide()
		else:
			for w in self.getAllServerWindows():
				c = w.widget()
				c.script_button.show()

	def settingsStyle(self):
		if config.ENABLE_STYLE_EDITOR:
			config.ENABLE_STYLE_EDITOR = False
		else:
			config.ENABLE_STYLE_EDITOR = True
		self.save_config()
		self.buildSettingsMenu()

	def settingsHotkeys(self):
		if config.ENABLE_HOTKEYS:
			config.ENABLE_HOTKEYS = False
		else:
			config.ENABLE_HOTKEYS = True
		self.save_config()
		self.buildSettingsMenu()

		if not config.ENABLE_HOTKEYS:
			if self.hotkey_manager!=None:
				self.hotkey_manager.close()

		for window in self.getAllEditorWindows():
			if hasattr(window,"widget"):
				c = window.widget()
				if hasattr(c,"refreshHighlighter"):
					c.refreshHighlighter()

	def settingsIgnores(self):
		if config.ENABLE_IGNORE:
			config.ENABLE_IGNORE = False
		else:
			config.ENABLE_IGNORE = True
		self.save_config()
		self.buildSettingsMenu()

		if not config.ENABLE_IGNORE:
			if self.ignore_manager!=None:
				self.ignore_manager.close()

		self.reRenderAll()
		self.rerenderUserlists()
		for window in self.getAllEditorWindows():
			if hasattr(window,"widget"):
				c = window.widget()
				if hasattr(c,"refreshHighlighter"):
					c.refreshHighlighter()

	def settingsFull(self):
		if config.SHOW_FULL_SCREEN:
			config.SHOW_FULL_SCREEN = False
			if self.was_maximized:
				self.showMaximized()
			else:
				self.showNormal()
		else:
			config.SHOW_FULL_SCREEN = True
			if self.isMaximized(): self.was_maximized = True
			self.showFullScreen()
		self.save_config()
		self.buildSettingsMenu()

	def settingsTop(self):
		if config.ALWAYS_ON_TOP:
			config.ALWAYS_ON_TOP = False
			self.setWindowFlags(self.windowFlags() & ~Qt.WindowStaysOnTopHint)
			if self.hotkey_manager!=None: self.hotkey_manager.toggleTop()
			if self.ignore_manager!=None: self.ignore_manager.toggleTop()
			if self.plugin_manager!=None: self.plugin_manager.toggleTop()
			self.show()
		else:
			config.ALWAYS_ON_TOP = True
			self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
			if self.hotkey_manager!=None: self.hotkey_manager.toggleTop()
			if self.ignore_manager!=None: self.ignore_manager.toggleTop()
			if self.plugin_manager!=None: self.plugin_manager.toggleTop()
			self.show()
		self.save_config()
		self.buildSettingsMenu()

	def settingsDarkMode(self):
		do_reconnect = False
		msgBox = QMessageBox()
		msgBox.setIconPixmap(QPixmap(APPLICATION_ICON))
		msgBox.setWindowIcon(QIcon(APPLICATION_ICON))
		if self.connected_to_something:
			if config.DARK_MODE:
				msgBox.setText(f"<b>Deactivating dark mode requires a restart!<br>This will disconnect from all servers.</b><br><br>Restart {APPLICATION_NAME} now?")
			else:
				msgBox.setText(f"<b>Activating dark mode requires a restart!<br>This will disconnect from all servers.</b><br><br>Restart {APPLICATION_NAME} now?")
			reconnect = QCheckBox("Reconnect to all servers")
			msgBox.setCheckBox(reconnect)
		else:
			if config.DARK_MODE:
				msgBox.setText(f"<b>Deactivating dark mode requires a restart!</b><br><br>Restart {APPLICATION_NAME} now?")
			else:
				msgBox.setText(f"<b>Activating dark mode requires a restart!</b><br><br>Restart {APPLICATION_NAME} now?")
		msgBox.setWindowTitle("Restart")

		default_button = msgBox.addButton(f" Restart {APPLICATION_NAME} ", QMessageBox.AcceptRole)
		cancel_button = msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
		msgBox.setDefaultButton(cancel_button)

		f = default_button.font()
		f.setBold(True)
		default_button.setFont(f)

		rval = msgBox.exec()
		if self.connected_to_something: do_reconnect = reconnect.isChecked()
		if rval != QMessageBox.RejectRole:
			if self.is_hidden: self.toggleHide()
			if config.DARK_MODE:
				config.DARK_MODE = False
			else:
				config.DARK_MODE = True
			self.save_config()

			if do_reconnect:

				listOfConnections = {}
				for i in irc.CONNECTIONS:
					add_to_list = True
					for j in self.hiding:
						if self.hiding[j] is irc.CONNECTIONS[i]: add_to_list = False
					for j in self.quitting:
						if irc.CONNECTIONS[i].client_id == j: add_to_list = False
					if add_to_list: listOfConnections[i] = irc.CONNECTIONS[i]

				args = []
				if not is_running_from_pyinstaller(): args.append(sys.argv[0])
				for i in listOfConnections:
					entry = listOfConnections[i]

					if entry.kwargs["ssl"]:
						args.append("-S")
						args.append(f"{entry.server}:{entry.port}")
					else:
						args.append("-C")
						args.append(f"{entry.server}:{entry.port}")

				if self.is_hidden: self.toggleHide()
				if is_running_from_pyinstaller():
					subprocess.Popen([sys.executable] + args)
					self.close()
					app.exit()
				else:
					os.execl(sys.executable, sys.executable,*args)
			else:
				if self.is_hidden: self.toggleHide()
				if is_running_from_pyinstaller():
					subprocess.Popen([sys.executable] + ["-R"])
					self.close()
					app.exit()
				else:
					os.execl(sys.executable, sys.executable,sys.argv[0],"-R")

	def settingsRestart(self):
		do_reconnect = False
		msgBox = QMessageBox()
		msgBox.setIconPixmap(QPixmap(ADVANCED_ICON))
		msgBox.setWindowIcon(QIcon(APPLICATION_ICON))
		if self.connected_to_something:
			msgBox.setText(f"<b>This will disconnect from all servers.</b><br><br>Restart {APPLICATION_NAME} now?<br>")
			reconnect = QCheckBox("Reconnect to all servers")
			msgBox.setCheckBox(reconnect)
		else:
			msgBox.setText(f"<b>Restart {APPLICATION_NAME} now?</b>")
		msgBox.setWindowTitle(f"Restart {APPLICATION_NAME}")

		default_button = msgBox.addButton(f" Restart {APPLICATION_NAME} ", QMessageBox.AcceptRole)
		cancel_button = msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
		msgBox.setDefaultButton(cancel_button)

		f = default_button.font()
		f.setBold(True)
		default_button.setFont(f)

		rval = msgBox.exec()
		if self.connected_to_something: do_reconnect = reconnect.isChecked()
		if rval != QMessageBox.RejectRole:

			if do_reconnect:

				listOfConnections = {}
				for i in irc.CONNECTIONS:
					add_to_list = True
					for j in self.hiding:
						if self.hiding[j] is irc.CONNECTIONS[i]: add_to_list = False
					for j in self.quitting:
						if irc.CONNECTIONS[i].client_id == j: add_to_list = False
					if add_to_list: listOfConnections[i] = irc.CONNECTIONS[i]

				args = []
				if not is_running_from_pyinstaller(): args.append(sys.argv[0])
				for i in listOfConnections:
					entry = listOfConnections[i]

					if entry.kwargs["ssl"]:
						args.append("-S")
						args.append(f"{entry.server}:{entry.port}")
					else:
						args.append("-C")
						args.append(f"{entry.server}:{entry.port}")

				if self.is_hidden: self.toggleHide()
				if is_running_from_pyinstaller():
					subprocess.Popen([sys.executable] + args)
					self.close()
					app.exit()
				else:
					os.execl(sys.executable, sys.executable,*args)
			else:
				if self.is_hidden: self.toggleHide()
				if is_running_from_pyinstaller():
					subprocess.Popen([sys.executable] + ["-R"])
					self.close()
					app.exit()
				else:
					os.execl(sys.executable, sys.executable,sys.argv[0],"-R")

	def settingsTimestamps(self):
		QApplication.setOverrideCursor(Qt.WaitCursor)
		if config.DISPLAY_TIMESTAMP:
			config.DISPLAY_TIMESTAMP = False
		else:
			config.DISPLAY_TIMESTAMP = True
		self.save_config()
		self.reRenderAll()
		QApplication.restoreOverrideCursor()
		self.buildSettingsMenu()

	def settingsSimplified(self):
		if config.SIMPLIFIED_DIALOGS:
			config.SIMPLIFIED_DIALOGS = False
		else:
			config.SIMPLIFIED_DIALOGS = True
		self.save_config()
		self.buildSettingsMenu()

	def settingsAway(self):
		if config.USE_AUTOAWAY:
			config.USE_AUTOAWAY = False
		else:
			config.USE_AUTOAWAY = True
		self.save_config()
		self.buildSettingsMenu()

	def settingsIntermittent(self):
		if config.DO_INTERMITTENT_LOG_SAVES:
			config.DO_INTERMITTENT_LOG_SAVES = False
		else:
			config.DO_INTERMITTENT_LOG_SAVES = True
		self.save_config()
		self.buildSettingsMenu()

	def menuSetWidget(self,newstyle):
		do_reconnect = False
		msgBox = QMessageBox()
		msgBox.setWindowIcon(QIcon(APPLICATION_ICON))
		msgBox.setIconPixmap(QPixmap(APPLICATION_ICON))
		msgBox.setText(f"Apply widget style \"<b>{newstyle}</b>\" now?<br>")
		if self.connected_to_something:
			reconnect = QCheckBox("Reconnect to all servers")
			msgBox.setCheckBox(reconnect)
		msgBox.setWindowTitle("Widget style")

		default_button = msgBox.addButton(" Apply && Restart ", QMessageBox.YesRole)
		apply_button = msgBox.addButton(" Apply ", QMessageBox.NoRole)
		cancel_button = msgBox.addButton(" Cancel ", QMessageBox.RejectRole)

		f = default_button.font()
		f.setBold(True)
		default_button.setFont(f)

		msgBox.setDefaultButton(default_button)

		rval = msgBox.exec_()
		if self.connected_to_something: do_reconnect = reconnect.isChecked()
		if msgBox.clickedButton() == cancel_button:
			return
		elif msgBox.clickedButton() == apply_button:
			self.app.setStyle(newstyle)
			font = self.app.font()
			font.setLetterSpacing(QFont.AbsoluteSpacing, convert_percent_to_font_kern_setting(config.FONT_KERNING))
			self.app.setFont(font)
			self.setAllFont(font)
			if config.QT_WINDOW_STYLE:
				config.QT_WINDOW_STYLE = newstyle
			else:
				config.QT_WINDOW_STYLE = newstyle
			self.save_config()
			self.buildSettingsMenu()
		elif msgBox.clickedButton() == default_button:
			if do_reconnect:

				config.QT_WINDOW_STYLE = newstyle
				self.save_config()

				listOfConnections = {}
				for i in irc.CONNECTIONS:
					add_to_list = True
					for j in self.hiding:
						if self.hiding[j] is irc.CONNECTIONS[i]: add_to_list = False
					for j in self.quitting:
						if irc.CONNECTIONS[i].client_id == j: add_to_list = False
					if add_to_list: listOfConnections[i] = irc.CONNECTIONS[i]

				args = []
				if not is_running_from_pyinstaller(): args.append(sys.argv[0])
				for i in listOfConnections:
					entry = listOfConnections[i]

					if entry.kwargs["ssl"]:
						args.append("-S")
						args.append(f"{entry.server}:{entry.port}")
					else:
						args.append("-C")
						args.append(f"{entry.server}:{entry.port}")

				if self.is_hidden: self.toggleHide()
				if is_running_from_pyinstaller():
					subprocess.Popen([sys.executable] + args)
					self.close()
					app.exit()
				else:
					os.execl(sys.executable, sys.executable,*args)
			else:

				config.QT_WINDOW_STYLE = newstyle
				self.save_config()

				if self.is_hidden: self.toggleHide()
				if is_running_from_pyinstaller():
					subprocess.Popen([sys.executable] + ["-R"])
					self.close()
					app.exit()
				else:
					os.execl(sys.executable, sys.executable,sys.argv[0],"-R")

	def menuSetOrder(self,order):
		config.SET_SUBWINDOW_ORDER = order
		self.save_config()
		if config.SET_SUBWINDOW_ORDER.casefold()=='creation':
			self.MDI.setActivationOrder(QMdiArea.CreationOrder)
		elif config.SET_SUBWINDOW_ORDER.casefold()=='stacking':
			self.MDI.setActivationOrder(QMdiArea.StackingOrder)
		elif config.SET_SUBWINDOW_ORDER.casefold()=='activation':
			self.MDI.setActivationOrder(QMdiArea.ActivationHistoryOrder)
		self.buildSettingsMenu()

	def buildSettingsMenu(self):

		self.settingsMenu.clear()

		entry = ExtendedMenuItem(self,SETTINGS_MENU_ICON,'Settings',f'Configure {APPLICATION_NAME}&nbsp;&nbsp;',CUSTOM_MENU_ICON_SIZE,self.openSettings)
		self.settingsMenu.addAction(entry)

		self.settingsMenu.addSeparator()

		if config.ALWAYS_ON_TOP:
			entry = QAction(QIcon(self.checked_icon),"Always on top", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Always on top", self)
		entry.triggered.connect(self.settingsTop)
		self.settingsMenu.addAction(entry)

		if self.ontop:
			entry.setIcon(QIcon(self.checked_icon))
			entry.setEnabled(False)

		if config.SHOW_FULL_SCREEN:
			entry = QAction(QIcon(self.checked_icon),"Full screen", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Full screen", self)
		entry.triggered.connect(self.settingsFull)
		self.settingsMenu.addAction(entry)

		if self.fullscreen:
			entry.setIcon(QIcon(self.checked_icon))
			entry.setEnabled(False)

		if config.SHOW_SYSTRAY_ICON:
			if config.MINIMIZE_TO_SYSTRAY:
				entry = QAction(QIcon(self.checked_icon),"Minimize to system tray", self)
			else:
				entry = QAction(QIcon(self.unchecked_icon),"Minimize to system tray", self)
			entry.triggered.connect(self.settingsMinimToTray)
			self.settingsMenu.addAction(entry)

		if config.SOUND_NOTIFICATIONS:
			entry = QAction(QIcon(self.checked_icon),"Audio notifications", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Audio notifications", self)
		entry.triggered.connect(self.settingsAudio)
		self.settingsMenu.addAction(entry)

		away_time = f"{config.AUTOAWAY_TIME} seconds"

		if config.AUTOAWAY_TIME==300:
			away_time = "5 minutes"
		if config.AUTOAWAY_TIME==900:
			away_time = "15 minutes"
		if config.AUTOAWAY_TIME==1800:
			away_time = "30 minutes"
		if config.AUTOAWAY_TIME==3600:
			away_time = "1 hour"
		if config.AUTOAWAY_TIME==7200:
			away_time = "2 hours"
		if config.AUTOAWAY_TIME==10800:
			away_time = "3 hours"

		if config.USE_AUTOAWAY:
			entry = QAction(QIcon(self.checked_icon),f"Auto-away after {away_time}", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),f"Auto-away after {away_time}", self)
		entry.triggered.connect(self.settingsAway)
		self.settingsMenu.addAction(entry)

		if config.SIMPLIFIED_DIALOGS:
			entry = QAction(QIcon(self.checked_icon),"Hide dialog descriptive text", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Hide dialog descriptive text", self)
		entry.triggered.connect(self.settingsSimplified)
		self.settingsMenu.addAction(entry)

		if config.DARK_MODE:
			entry = QAction(QIcon(self.checked_icon),"Dark mode", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Dark mode", self)
		entry.triggered.connect(self.settingsDarkMode)
		self.settingsMenu.addAction(entry)

		sm = self.settingsMenu.addMenu(QIcon(CURSOR_ICON),"Input")

		if config.ENABLE_MARKDOWN_MARKUP:
			entry = QAction(QIcon(self.checked_icon),"Use markdown input", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Use markdown input", self)
		entry.triggered.connect(self.settingsMarkdown)
		sm.addAction(entry)

		if config.ENABLE_IRC_COLOR_MARKUP:
			entry = QAction(QIcon(self.checked_icon),"Use IRC color input", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Use IRC color input", self)
		entry.triggered.connect(self.settingsInputColor)
		sm.addAction(entry)

		if config.ENABLE_EMOJI_SHORTCODES:
			entry = QAction(QIcon(self.checked_icon),"Use emoji shortcodes", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Use emoji shortcodes", self)
		entry.triggered.connect(self.settingsUseEmojis)
		sm.addAction(entry)

		if config.ENABLE_ASCIIMOJI_SHORTCODES:
			entry = QAction(QIcon(self.checked_icon),"Use ASCIImoji shortcodes", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Use ASCIImoji shortcodes", self)
		entry.triggered.connect(self.settingsUseAsciimoji)
		sm.addAction(entry)

		if config.ALLOW_MENUS_TO_CHANGE_SPELLCHECK_SETTINGS:

			sm = self.settingsMenu.addMenu(QIcon(SPELLCHECK_ICON),"Spellcheck")

			if config.ENABLE_SPELLCHECK:
				entry = QAction(QIcon(self.checked_icon),"Enable spellcheck", self)
			else:
				entry = QAction(QIcon(self.unchecked_icon),"Enable spellcheck", self)
			entry.triggered.connect(self.settingsSpell)
			sm.addAction(entry)

			sm.addSeparator()

			if config.DEFAULT_SPELLCHECK_LANGUAGE=="en":
				entry = QAction(QIcon(self.round_checked_icon),"English", self)
			else:	
				entry = QAction(QIcon(self.round_unchecked_icon),"English", self)
				entry.triggered.connect(lambda state,u="en": self.menuSetLanguage(u))
			sm.addAction(entry)

			if config.DEFAULT_SPELLCHECK_LANGUAGE=="fr":
				entry = QAction(QIcon(self.round_checked_icon),"Française", self)
			else:	
				entry = QAction(QIcon(self.round_unchecked_icon),"Française", self)
				entry.triggered.connect(lambda state,u="fr": self.menuSetLanguage(u))
			sm.addAction(entry)

			if config.DEFAULT_SPELLCHECK_LANGUAGE=="es":
				entry = QAction(QIcon(self.round_checked_icon),"Español", self)
			else:	
				entry = QAction(QIcon(self.round_unchecked_icon),"Español", self)
				entry.triggered.connect(lambda state,u="es": self.menuSetLanguage(u))
			sm.addAction(entry)

			if config.DEFAULT_SPELLCHECK_LANGUAGE=="de":
				entry = QAction(QIcon(self.round_checked_icon),"Deutsche", self)
			else:	
				entry = QAction(QIcon(self.round_unchecked_icon),"Deutsche", self)
				entry.triggered.connect(lambda state,u="de": self.menuSetLanguage(u))
			sm.addAction(entry)

			if config.DEFAULT_SPELLCHECK_LANGUAGE=="pt":
				entry = QAction(QIcon(self.round_checked_icon),"Português", self)
			else:	
				entry = QAction(QIcon(self.round_unchecked_icon),"Português", self)
				entry.triggered.connect(lambda state,u="pt": self.menuSetLanguage(u))
			sm.addAction(entry)

			if config.DEFAULT_SPELLCHECK_LANGUAGE=="it":
				entry = QAction(QIcon(self.round_checked_icon),"Italiano", self)
			else:	
				entry = QAction(QIcon(self.round_unchecked_icon),"Italiano", self)
				entry.triggered.connect(lambda state,u="it": self.menuSetLanguage(u))
			sm.addAction(entry)

			if config.DEFAULT_SPELLCHECK_LANGUAGE=="nl":
				entry = QAction(QIcon(self.round_checked_icon),"Nederlands", self)
			else:	
				entry = QAction(QIcon(self.round_unchecked_icon),"Nederlands", self)
				entry.triggered.connect(lambda state,u="nl": self.menuSetLanguage(u))
			sm.addAction(entry)

			if config.DEFAULT_SPELLCHECK_LANGUAGE=="ru":
				entry = QAction(QIcon(self.round_checked_icon),"Русский", self)
			else:	
				entry = QAction(QIcon(self.round_unchecked_icon),"Русский", self)
				entry.triggered.connect(lambda state,u="ru": self.menuSetLanguage(u))
			sm.addAction(entry)

		sm = self.settingsMenu.addMenu(QIcon(STYLE_MENU_ICON),"Display")

		if config.DISPLAY_IRC_COLORS:
			entry = QAction(QIcon(self.checked_icon),"Show IRC colors", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Show IRC colors", self)
		entry.triggered.connect(self.settingsColor)
		sm.addAction(entry)

		if config.DISPLAY_TIMESTAMP:
			entry = QAction(QIcon(self.checked_icon),"Show timestamps", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Show timestamps", self)
		entry.triggered.connect(self.settingsTimestamps)
		sm.addAction(entry)

		if config.CONVERT_URLS_TO_LINKS:
			entry = QAction(QIcon(self.checked_icon),"Convert URLs to hyperlinks", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Convert URLs to hyperlinks", self)
		entry.triggered.connect(self.settingsLinks)
		sm.addAction(entry)

		if config.HIGHLIGHT_NICKS_IN_CHAT:
			entry = QAction(QIcon(self.checked_icon),"Highlight nicks in channels", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Highlight nicks in channels", self)
		entry.triggered.connect(self.settingsNicks)
		sm.addAction(entry)

		if config.HIGHLIGHT_WORDS_IN_CHAT:
			entry = QAction(QIcon(self.checked_icon),"Highlight words in chat displays", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Highlight words in chat displays", self)
		entry.triggered.connect(self.settingsWHighlight)
		sm.addAction(entry)

		sm = self.settingsMenu.addMenu(QIcon(TOOLS_ICON),"Tools")

		if config.APPLICATION_SHORTCUTS:
			entry = QAction(QIcon(self.checked_icon),"Enable shortcuts", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Enable shortcuts", self)
		entry.triggered.connect(self.settingsShortcuts)
		sm.addAction(entry)

		if config.ENABLE_SCRIPTING_ENGINE:
			entry = QAction(QIcon(self.checked_icon),"Enable scripting", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Enable scripting", self)
		entry.triggered.connect(self.settingsScripting)
		sm.addAction(entry)

		if config.ENABLE_STYLE_EDITOR:
			entry = QAction(QIcon(self.checked_icon),"Enable style editor", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Enable style editor", self)
		entry.triggered.connect(self.settingsStyle)
		sm.addAction(entry)

		if config.ENABLE_HOTKEYS:
			entry = QAction(QIcon(self.checked_icon),"Enable hotkeys", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Enable hotkeys", self)
		entry.triggered.connect(self.settingsHotkeys)
		sm.addAction(entry)

		if config.ENABLE_IGNORE:
			entry = QAction(QIcon(self.checked_icon),"Enable ignores", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Enable ignores", self)
		entry.triggered.connect(self.settingsIgnores)
		sm.addAction(entry)

		if config.ENABLE_PLUGINS:
			entry = QAction(QIcon(self.checked_icon),"Enable plugins", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Enable plugins", self)
		entry.triggered.connect(self.settingsPlugins)
		sm.addAction(entry)

		sm = self.settingsMenu.addMenu(QIcon(SERVER_ICON),"Connections")

		if config.ASK_BEFORE_DISCONNECT:
			entry = QAction(QIcon(self.checked_icon),"Ask before disconnecting", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Ask before disconnecting", self)
		entry.triggered.connect(self.settingsAskDisco)
		sm.addAction(entry)

		if config.ASK_BEFORE_RECONNECT:
			entry = QAction(QIcon(self.checked_icon),"Ask before reconnecting", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Ask before reconnecting", self)
		entry.triggered.connect(self.settingsAskRecon)
		sm.addAction(entry)

		if config.NOTIFY_ON_LOST_OR_FAILED_CONNECTION:
			entry = QAction(QIcon(self.checked_icon),"Notify on lost/failed connection", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Notify on lost/failed connection", self)
		entry.triggered.connect(self.settingsNotifyLost)
		sm.addAction(entry)

		sm = self.settingsMenu.addMenu(QIcon(LOG_MENU_ICON),"Logs")

		if config.SAVE_CHANNEL_LOGS:
			entry = QAction(QIcon(self.checked_icon),"Save channel logs", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Save channel logs", self)
		entry.triggered.connect(self.settingsSaveChan)
		sm.addAction(entry)

		if config.LOAD_CHANNEL_LOGS:
			entry = QAction(QIcon(self.checked_icon),"Load channel logs", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Load channel logs", self)
		entry.triggered.connect(self.settingsLoadChan)
		sm.addAction(entry)

		if config.SAVE_PRIVATE_LOGS:
			entry = QAction(QIcon(self.checked_icon),"Save private chat logs", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Save private chat logs", self)
		entry.triggered.connect(self.settingsSavePriv)
		sm.addAction(entry)

		if config.LOAD_PRIVATE_LOGS:
			entry = QAction(QIcon(self.checked_icon),"Load private chat logs", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Load private chat logs", self)
		entry.triggered.connect(self.settingsLoadPriv)
		sm.addAction(entry)

		sm.addSeparator()

		interval = f"{config.LOG_SAVE_INTERVAL} ms"
		if config.DO_INTERMITTENT_LOG_SAVES:
			if config.LOG_SAVE_INTERVAL==900000: interval = "15 minutes"
			if config.LOG_SAVE_INTERVAL==1800000: interval = "30 minutes"
			if config.LOG_SAVE_INTERVAL==3600000: interval = "1 hour"
			if config.LOG_SAVE_INTERVAL==7200000: interval = "2 hours"
			if config.LOG_SAVE_INTERVAL==10800000: interval = "3 hours"
			if config.LOG_SAVE_INTERVAL==14400000: interval = "4 hours"
			if config.LOG_SAVE_INTERVAL==21600000: interval = "6 hours"
			if config.LOG_SAVE_INTERVAL==28800000: interval = "8 hours"
			if config.LOG_SAVE_INTERVAL==86400000: interval = "24 hours"
			entry = QAction(QIcon(self.checked_icon),f"Save logs every {interval}", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),f"Save logs every {interval}", self)
		entry.triggered.connect(self.settingsIntermittent)
		sm.addAction(entry)

		sm = self.settingsMenu.addMenu(QIcon(SUBWINDOW_ICON),"Subwindows")

		if config.SUBWINDOW_SNAPPING:
			entry = QAction(QIcon(self.checked_icon),"Snap subwindows", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Snap subwindows", self)
		entry.triggered.connect(self.settingsSnap)
		sm.addAction(entry)

		if config.RUBBER_BAND_RESIZE:
			entry = QAction(QIcon(self.checked_icon),"Rubberband resize", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Rubberband resize", self)
		entry.triggered.connect(self.settingsResize)
		sm.addAction(entry)

		if config.RUBBER_BAND_MOVE:
			entry = QAction(QIcon(self.checked_icon),"Rubberband move", self)
		else:
			entry = QAction(QIcon(self.unchecked_icon),"Rubberband move", self)
		entry.triggered.connect(self.settingsMove)
		sm.addAction(entry)

		e = textSeparator(self,"Subwindow order")
		sm.addAction(e)

		if config.SET_SUBWINDOW_ORDER=="creation":
			entry = QAction(QIcon(self.round_checked_icon),"Creation", self)
		else:	
			entry = QAction(QIcon(self.round_unchecked_icon),"Creation", self)
			entry.triggered.connect(lambda state,u="creation": self.menuSetOrder(u))
		sm.addAction(entry)

		if config.SET_SUBWINDOW_ORDER=="stacking":
			entry = QAction(QIcon(self.round_checked_icon),"Stacking", self)
		else:	
			entry = QAction(QIcon(self.round_unchecked_icon),"Stacking", self)
			entry.triggered.connect(lambda state,u="stacking": self.menuSetOrder(u))
		sm.addAction(entry)

		if config.SET_SUBWINDOW_ORDER=="activation":
			entry = QAction(QIcon(self.round_checked_icon),"Activation", self)
		else:	
			entry = QAction(QIcon(self.round_unchecked_icon),"Activation", self)
			entry.triggered.connect(lambda state,u="activation": self.menuSetOrder(u))
		sm.addAction(entry)

		sm = self.settingsMenu.addMenu(QIcon(WINDOW_ICON),"Widget style")

		for s in QT_STYLES:
			if s==config.QT_WINDOW_STYLE:
				entry = QAction(QIcon(self.round_checked_icon),s, self)
			else:
				entry = QAction(QIcon(self.round_unchecked_icon),s, self)
			entry.triggered.connect(lambda state,u=f"{s}": self.menuSetWidget(u))
			sm.addAction(entry)

		if config.SHOW_RESTART_IN_SETTINGS_MENU:
			self.settingsMenu.addSeparator()

			entry = QAction(QIcon(APPLICATION_ICON),f"Restart {APPLICATION_NAME}", self)
			entry.triggered.connect(self.settingsRestart)
			f = entry.font()
			f.setBold(True)
			entry.setFont(f)
			self.settingsMenu.addAction(entry)

		self.buildSystrayMenu()

	def openFile(self,filename):
		QDesktopServices.openUrl(QUrl.fromLocalFile(filename))
		self.toolsMenu.close()

	def buildToolsMenu(self):

		self.toolsMenu.clear()

		if config.ENABLE_STYLE_EDITOR:
			if not config.APPLICATION_SHORTCUTS:
				entry = ExtendedMenuItem(self,STYLE_MENU_ICON,'Style Editor','Edit text styles&nbsp;&nbsp;',CUSTOM_MENU_ICON_SIZE,self.menuEditStyle)
			else:
				entry = ExtendedMenuItemShortcut(self,STYLE_MENU_ICON,'Style Editor','Edit text styles&nbsp;&nbsp;','Ctrl+E',CUSTOM_MENU_ICON_SIZE,self.menuEditStyle)
			self.toolsMenu.addAction(entry)

		if config.ENABLE_HOTKEYS:
			if not config.APPLICATION_SHORTCUTS:
				entry = ExtendedMenuItem(self,HOTKEY_MENU_ICON,'Hotkeys','Create, edit, and save&nbsp;&nbsp;',CUSTOM_MENU_ICON_SIZE,self.openHotkeys)
			else:
				entry = ExtendedMenuItemShortcut(self,HOTKEY_MENU_ICON,'Hotkeys','Create, edit, and save&nbsp;&nbsp;','Ctrl+H',CUSTOM_MENU_ICON_SIZE,self.openHotkeys)
			self.toolsMenu.addAction(entry)

		if config.ENABLE_IGNORE:
			if not config.APPLICATION_SHORTCUTS:
				entry = ExtendedMenuItem(self,HIDE_MENU_ICON,'Ignores','Manage ignored users&nbsp;&nbsp;',CUSTOM_MENU_ICON_SIZE,self.openIgnore)
			else:
				entry = ExtendedMenuItemShortcut(self,HIDE_MENU_ICON,'Ignores','Manage ignored users&nbsp;&nbsp;','Ctrl+I',CUSTOM_MENU_ICON_SIZE,self.openIgnore)
			self.toolsMenu.addAction(entry)

		if(len(os.listdir(logs.LOG_DIRECTORY))!=0):
			if not config.APPLICATION_SHORTCUTS:
				entry = ExtendedMenuItem(self,LOG_MENU_ICON,'Logs','View, manage, or export&nbsp;&nbsp;',CUSTOM_MENU_ICON_SIZE,self.menuExportLog)
			else:
				entry = ExtendedMenuItemShortcut(self,LOG_MENU_ICON,'Logs','View, manage, or export&nbsp;&nbsp;','Ctrl+L',CUSTOM_MENU_ICON_SIZE,self.menuExportLog)
			self.toolsMenu.addAction(entry)

		if config.ENABLE_SCRIPTING_ENGINE:
			entry = ExtendedMenuItem(self,SCRIPT_MENU_ICON,'Script Editor','Edit '+APPLICATION_NAME+' scripts&nbsp;&nbsp;',CUSTOM_MENU_ICON_SIZE,self.newEditorWindow)
			self.toolsMenu.addAction(entry)

		if config.ENABLE_PLUGINS:

			entry = ExtendedMenuItem(self,PLUGIN_MENU_ICON,'Plugins','Create, edit, and install&nbsp;&nbsp;',CUSTOM_MENU_ICON_SIZE,self.openPlugin)
			self.toolsMenu.addAction(entry)

		self.toolsMenu.addSeparator()

		if config.SHOW_FILE_EDITING_IN_TOOLS:

			if config.ENABLE_SCRIPTING_ENGINE:
				file_paths = []
				for root, _, files in os.walk(commands.SCRIPTS_DIRECTORY):
					for file in files:
						file_paths.append(os.path.join(root, file))
				file_paths = list(set(file_paths))
				file_paths.sort(key=lambda p: os.path.basename(p).casefold())
				if len(file_paths)>0:
					sm = self.toolsMenu.addMenu(QIcon(SCRIPT_MENU_ICON),"Edit installed scripts")

					for f in file_paths:
						entry = QAction(QIcon(SCRIPT_MENU_ICON),f"{os.path.basename(f)}",self)
						entry.triggered.connect(lambda state,h=f: self.openEditor(h))
						sm.addAction(entry)

				if len(user.COMMANDS)>0:
					sm = self.toolsMenu.addMenu(QIcon(SERVER_ICON),"Edit connection scripts")

					for f in sorted(user.COMMANDS, key=lambda row: row[0]):
						entry = QAction(QIcon(SERVER_ICON),f"{f}",self)
						entry.triggered.connect(lambda state,h=f: self.openEditorConnect(h))
						sm.addAction(entry)

			if config.ENABLE_PLUGINS:
				if len(plugins.PLUGINS)>0:
					sm = self.toolsMenu.addMenu(QIcon(PLUGIN_ICON),"Edit installed plugins")
					actions = []
					for obj in plugins.PLUGINS:
						filename = obj._filename
						basename = obj._basename
						events = obj._events
						classname = obj._class
						NAME = obj.NAME
						VERSION = obj.VERSION
						icon = obj._icon

						if icon==None: icon = PYTHON_ICON

						if plugins.paused(obj):
							entry = QAction(QIcon(icon),f"{NAME} {VERSION} (Paused)",self)
						else:
							entry = QAction(QIcon(icon),f"{NAME} {VERSION}",self)
						if config.ENABLE_PLUGIN_EDITOR:
							entry.triggered.connect(lambda state,h=filename: self.openPythonEditor(h))
						else:
							entry.triggered.connect(lambda state: self.openFile(filename))
						actions.append(entry)
					for a in sorted(actions, key=lambda action: action.text().casefold()):
						sm.addAction(a)

		sm = self.toolsMenu.addMenu(QIcon(FOLDER_ICON),"Directories")

		if not is_running_from_pyinstaller():
			entry = QAction(QIcon(APPLICATION_ICON),APPLICATION_NAME+" installation",self)
			entry.triggered.connect((lambda : self.open_folder(INSTALL_DIRECTORY)))
			sm.addAction(entry)
		else:
			entry = QAction(QIcon(APPLICATION_ICON),APPLICATION_NAME+" installation",self)
			entry.triggered.connect((lambda : self.open_folder(os.path.dirname(sys.executable))))
			sm.addAction(entry)

		entry = QAction(QIcon(SETTINGS_MENU_ICON),"Settings directory",self)
		entry.triggered.connect((lambda : self.open_folder(config.CONFIG_DIRECTORY)))
		sm.addAction(entry)

		entry = QAction(QIcon(STYLE_MENU_ICON),"Styles directory",self)
		entry.triggered.connect((lambda : self.open_folder(styles.STYLE_DIRECTORY)))
		sm.addAction(entry)

		entry = QAction(QIcon(LOG_MENU_ICON),"Logs directory",self)
		entry.triggered.connect((lambda : self.open_folder(logs.LOG_DIRECTORY)))
		sm.addAction(entry)

		entry = QAction(QIcon(PLUGIN_ICON),"Plugins directory",self)
		entry.triggered.connect((lambda : self.open_folder(plugins.PLUGIN_DIRECTORY)))
		sm.addAction(entry)

		entry = QAction(QIcon(SCRIPT_MENU_ICON),"Scripts directory",self)
		entry.triggered.connect((lambda : self.open_folder(commands.SCRIPTS_DIRECTORY)))
		sm.addAction(entry)

	def buildHelpMenu(self):

		self.helpMenu.clear()

		entry = ExtendedMenuItem(self,APPLICATION_MENU_ICON,f'About {APPLICATION_NAME}',f"Version {APPLICATION_VERSION}",CUSTOM_MENU_ICON_SIZE,self.showAbout)
		self.helpMenu.addAction(entry)

		entry = ExtendedMenuItem(self,PDF_MENU_ICON,f"{APPLICATION_NAME} User Guide",f"A manual for using {APPLICATION_NAME}",CUSTOM_MENU_ICON_SIZE,self.openScripting)
		self.helpMenu.addAction(entry)

		entry = ExtendedMenuItem(self,README_MENU_ICON,"README",f"Information about {APPLICATION_NAME}",CUSTOM_MENU_ICON_SIZE,self.menuReadMe)
		self.helpMenu.addAction(entry)

		entry = ExtendedMenuItem(self,LINK_MENU_ICON,"Emoji list","Supported shortcodes",CUSTOM_MENU_ICON_SIZE,self.openShortcodes)
		self.helpMenu.addAction(entry)

		entry = ExtendedMenuItem(self,LINK_MENU_ICON,"ASCIImoji list","Supported shortcodes",CUSTOM_MENU_ICON_SIZE,self.openASCIImoji)
		self.helpMenu.addAction(entry)
		
		entry = ExtendedMenuItem(self,PDF_MENU_ICON,"RFC 1459","IRC documentation",CUSTOM_MENU_ICON_SIZE,self.open1459)
		self.helpMenu.addAction(entry)

		entry = ExtendedMenuItem(self,PDF_MENU_ICON,"RFC 2812","IRC documentation",CUSTOM_MENU_ICON_SIZE,self.open2812)
		self.helpMenu.addAction(entry)

		self.helpMenu.addSeparator()

		entry = QAction(QIcon(LINK_MENU_ICON),f"{APPLICATION_NAME} source code repository",self)
		entry.triggered.connect(lambda state,u=APPLICATION_SOURCE: self.openLinkInBrowser(u))
		self.helpMenu.addAction(entry)

		entry = QAction(QIcon(LINK_MENU_ICON),"GPLv3 License",self)
		entry.triggered.connect(lambda state,u="https://www.gnu.org/licenses/gpl-3.0.en.html": self.openLinkInBrowser(u))
		self.helpMenu.addAction(entry)

		sm = self.helpMenu.addMenu(QIcon(LINK_MENU_ICON),"Technologies")

		entry = QAction(QIcon(PYTHON_ICON),f"Python {platform.python_version().strip()}",self)
		entry.triggered.connect(lambda state,u="https://www.python.org/": self.openLinkInBrowser(u))
		sm.addAction(entry)

		entry = QAction(QIcon(QT_ICON),f"Qt {QT_VERSION_STR}",self)
		entry.triggered.connect(lambda state,u="https://www.qt.io/": self.openLinkInBrowser(u))
		sm.addAction(entry)

		entry = QAction(QIcon(PYQT_ICON),f"PyQt {PYQT_VERSION_STR}",self)
		entry.triggered.connect(lambda state,u="https://www.riverbankcomputing.com/software/pyqt/": self.openLinkInBrowser(u))
		sm.addAction(entry)

		tv = f"{twisted.version}"
		tv = tv.replace('[','',1)
		tv = tv.replace(']','',1)
		tv = tv.strip()
		tv = tv.split(',')[1].strip()
		tv = tv.replace('version ','',1)
		entry = QAction(QIcon(TWISTED_BUTTON_ICON),f"Twisted {tv}",self)
		entry.triggered.connect(lambda state,u="https://twisted.org/": self.openLinkInBrowser(u))
		sm.addAction(entry)

		entry = QAction(QIcon(LINK_MENU_ICON),"pyspellchecker 0.8.3",self)
		entry.triggered.connect(lambda state,u="https://github.com/barrust/pyspellchecker": self.openLinkInBrowser(u))
		sm.addAction(entry)

		entry = QAction(QIcon(LINK_MENU_ICON),"emoji 2.15.0",self)
		entry.triggered.connect(lambda state,u="https://github.com/carpedm20/emoji": self.openLinkInBrowser(u))
		sm.addAction(entry)

		entry = QAction(QIcon(LINK_MENU_ICON),"qt5reactor 0.6.3",self)
		entry.triggered.connect(lambda state,u="https://github.com/twisted/qt5reactor": self.openLinkInBrowser(u))
		sm.addAction(entry)

		entry = QAction(QIcon(LINK_MENU_ICON),"pike 0.2.0",self)
		entry.triggered.connect(lambda state,u="https://github.com/pyarmory/pike": self.openLinkInBrowser(u))
		sm.addAction(entry)

		entry = QAction(QIcon(LINK_MENU_ICON),"ASCIImoji",self)
		entry.triggered.connect(lambda state,u="https://asciimoji.com/": self.openLinkInBrowser(u))
		sm.addAction(entry)

		if is_running_from_pyinstaller():

			if not "Linux" in platform.system():
				entry = QAction(QIcon(EXE_ICON),"UPX 5.0.2",self)
				entry.triggered.connect(lambda state,u="https://upx.github.io/": self.openLinkInBrowser(u))
				sm.addAction(entry)

			piv = get_pyinstaller_version()
			if piv:
				entry = QAction(QIcon(PYINSTALLER_ICON),f"PyInstaller {piv}",self)
			else:
				entry = QAction(QIcon(PYINSTALLER_ICON),"PyInstaller",self)
			entry.triggered.connect(lambda state,u="https://pyinstaller.org/": self.openLinkInBrowser(u))
			sm.addAction(entry)

	def menuChannelList(self,sw):
		c = sw.widget()
		w = self.getServerWindow(c.client)
		w.showChannelList()

	def menuReadMe(self):
		if self.readme_window==None:
			self.newReadmeWindow()
		else:
			self.showSubWindow(self.readme_window)
		self.helpMenu.close()

	def menuReadMeCmd(self):
		if self.readme_window==None:
			self.newReadmeWindow()
		else:
			self.showSubWindow(self.readme_window)

	def openScripting(self):
		filename = resource_path("./merk/resources/MERK_User_Guide.pdf")
		url = QUrl.fromLocalFile(filename)
		QDesktopServices.openUrl(url)
		self.helpMenu.close()

	def openShortcodes(self):
		self.openLinkInBrowser("https://carpedm20.github.io/emoji/all.html?enableList=enable_list_alias")
		self.helpMenu.close()

	def openASCIImoji(self):
		self.openLinkInBrowser("https://asciimoji.com/")
		self.helpMenu.close()

	def open1459(self):
		filename = resource_path("./merk/resources/rfc1459.pdf")
		url = QUrl.fromLocalFile(filename)
		QDesktopServices.openUrl(url)
		self.helpMenu.close()

	def open2812(self):
		filename = resource_path("./merk/resources/rfc2812.pdf")
		url = QUrl.fromLocalFile(filename)
		QDesktopServices.openUrl(url)
		self.helpMenu.close()

	def menuRefreshList(self,sw):
		c = sw.widget()
		c.client.sendLine("LIST")

	def buildWindowsMenu(self):

		# Rebuild systray menu
		self.buildSystrayMenu()

		# Rebuild windowbar
		self.buildWindowbar()

		self.windowsMenu.clear()

		self.multiple_servers = False

		irc_windows = {}

		# List all server connections
		listOfConnections = {}
		for i in irc.CONNECTIONS:
			add_to_list = True
			for j in self.hiding:
				if self.hiding[j] is irc.CONNECTIONS[i]: add_to_list = False
			for j in self.quitting:
				if irc.CONNECTIONS[i].client_id == j: add_to_list = False
			if add_to_list: listOfConnections[i] = irc.CONNECTIONS[i]

		if len(listOfConnections)==0:
			self.connected_to_something = False
			if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
				self.setWindowTitle(' ')
			else:
				self.setWindowTitle(self.application_title_name)

		if len(listOfConnections)>1: self.multiple_servers = True

		# Show server subwindows first
		counter = 0
		for window in self.MDI.subWindowList():
			if hasattr(window,"widget"):
				c = window.widget()
				icon = None
				if c.window_type==SERVER_WINDOW:
					counter = counter + 1
					target = f"{c.name}"
					entry = QAction(QIcon(CONSOLE_WINDOW_ICON),target,self)
					entry.triggered.connect(lambda state,u=window: self.showSubWindow(u))
					if config.WINDOWS_MENU_WINDOW_SHORTCUTS: entry.setShortcut(QKeySequence(f"Alt+{counter}"))
					
					# Mark hidden windows
					if not window.isVisible():
						f = entry.font()
						f.setItalic(True)
						entry.setFont(f)

					# Mark active window
					if window==self.MDI.activeSubWindow():
						f = entry.font()
						f.setBold(True)
						entry.setFont(f)

					irc_windows[window] = entry
					self.windowsMenu.addAction(entry)

		# Step through IRC subwindows
		for window in self.MDI.subWindowList():
			if hasattr(window,"widget"):
				c = window.widget()
				# Channel and private chat subwindows
				icon = None
				if c.window_type==CHANNEL_WINDOW:
					icon = CHANNEL_MENU_ICON
				elif c.window_type==PRIVATE_WINDOW:
					icon = PRIVATE_WINDOW_ICON
				if icon!=None:
					counter = counter + 1
					if self.multiple_servers:
						if c.client.network.casefold()==config.UNKNOWN_NETWORK_NAME.casefold():
							if c.client.hostname:
								target = c.client.hostname
							else:
								target = f"{c.client.server}:{c.client.port}"
						else:
							target = c.client.network
						entry = QAction(QIcon(icon),f"{c.name} ({target})",self)
					else:
						entry = QAction(QIcon(icon),f"{c.name}",self)
					entry.triggered.connect(lambda state,u=window: self.showSubWindow(u))
					if config.WINDOWS_MENU_WINDOW_SHORTCUTS: entry.setShortcut(QKeySequence(f"Alt+{counter}"))
					
					# Mark hidden windows
					if not window.isVisible():
						f = entry.font()
						f.setItalic(True)
						entry.setFont(f)

					# Mark active window
					if window==self.MDI.activeSubWindow():
						f = entry.font()
						f.setBold(True)
						entry.setFont(f)

					irc_windows[window] = entry
					self.windowsMenu.addAction(entry)

		# Step through channel list windows
		counter = 0
		for window in self.MDI.subWindowList():
			if hasattr(window,"widget"):
				c = window.widget()
				# Channel list subwindows
				if c.window_type==LIST_WINDOW:
					counter = counter + 1
					if c.client.network.casefold()==config.UNKNOWN_NETWORK_NAME.casefold():
						if c.client.hostname:
							target = c.client.hostname
						else:
							target = f"{c.client.server}:{c.client.port}"
					else:
						target = c.client.network
					title = f"Channel list for {target}"
					entry = QAction(QIcon(SEARCH_ICON),title,self)
					entry.triggered.connect(lambda state,u=window: self.showSubWindow(u))
					if config.WINDOWS_MENU_WINDOW_SHORTCUTS: entry.setShortcut(QKeySequence(f"Ctrl+Alt+{counter}"))
					
					# Mark hidden windows
					if not window.isVisible():
						f = entry.font()
						f.setItalic(True)
						entry.setFont(f)

					# Mark active window
					if window==self.MDI.activeSubWindow():
						f = entry.font()
						f.setBold(True)
						entry.setFont(f)

					irc_windows[window] = entry
					self.windowsMenu.addAction(entry)

		# List all editor subwindows
		counter = 0
		edwins = self.getAllEditorWindows()
		if len(edwins)>0:
			for win in edwins:
				counter = counter + 1
				c = win.widget()
				icon = SCRIPT_MENU_ICON
				if hasattr(c,"python"):
					if c.python:
						icon = PYTHON_ICON
				entry = QAction(QIcon(icon),c.name,self)
				entry.triggered.connect(lambda state,u=win: self.showSubWindow(u))
				if config.WINDOWS_MENU_WINDOW_SHORTCUTS: entry.setShortcut(QKeySequence(f"Shift+Alt+{counter}"))

				# Mark hidden windows
				if not win.isVisible():
					f = entry.font()
					f.setItalic(True)
					entry.setFont(f)

				# Mark active window
				if win==self.MDI.activeSubWindow():
					f = entry.font()
					f.setBold(True)
					entry.setFont(f)

				self.windowsMenu.addAction(entry)

		# The log manager, if it's open
		if self.log_manager!=None:
			if self.log_manager.isVisible():
				c = self.log_manager.widget()
				if c.target!=None:
					entry = QAction(QIcon(LOG_MENU_ICON),f"Logs ({c.target})",self)
				else:
					entry = QAction(QIcon(LOG_MENU_ICON),"Logs",self)
				entry.triggered.connect(lambda state,u=self.log_manager: self.showSubWindow(u))
				if config.WINDOWS_MENU_WINDOW_SHORTCUTS: entry.setShortcut(QKeySequence(f"Alt+L"))

				# Mark hidden windows
				if not self.log_manager.isVisible():
					f = entry.font()
					f.setItalic(True)
					entry.setFont(f)

				# Mark active window
				if self.log_manager==self.MDI.activeSubWindow():
					f = entry.font()
					f.setBold(True)
					entry.setFont(f)

				self.windowsMenu.addAction(entry)

		# The README subwindow, if it's open
		if self.readme_window!=None:
			if self.readme_window.isVisible():
				c = self.readme_window.widget()
				entry = QAction(QIcon(README_MENU_ICON),c.name,self)
				entry.triggered.connect(lambda state,u=self.readme_window: self.showSubWindow(u))
				if config.WINDOWS_MENU_WINDOW_SHORTCUTS: entry.setShortcut(QKeySequence(f"Alt+R"))

				# Mark hidden windows
				if not self.readme_window.isVisible():
					f = entry.font()
					f.setItalic(True)
					entry.setFont(f)

				# Mark active window
				if self.readme_window==self.MDI.activeSubWindow():
					f = entry.font()
					f.setBold(True)
					entry.setFont(f)

				self.windowsMenu.addAction(entry)

		if len(listOfConnections)>0:

			add_menus = False
			registered_connections = len(listOfConnections)
			for i in listOfConnections:
				if listOfConnections[i].registered:
					add_menus = True
				else:
					registered_connections = registered_connections - 1

			# Don't add any server submenus (even if they're disabled)
			# until at least ONE of the connections has registered
			# with the server; unregistered connections will still
			# have their submenu disabled
			if add_menus:
				e = textSeparator(self,f"connection{'s' if registered_connections>1 else ''}")
				self.windowsMenu.addAction(e)

				for i in listOfConnections:
					sentry = listOfConnections[i]
					if sentry.hostname:
						name = sentry.hostname
					else:
						name = f"{sentry.server}:{sentry.port}"

					sw = self.getServerSubWindow(sentry)
					wl = self.getAllSubChatWindows(sentry)
					total = self.getAllSubWindows(sentry)

					if len(total)>0:
						if hasattr(sw,"widget"):

							c = sw.widget()

							# Only add server menus for connections that
							# are fully connected and registered
							if c.client.registered:

								if hasattr(c.client,"network"):
									connection_network = c.client.network
								else:
									connection_network = config.UNKNOWN_NETWORK_NAME

								connection_name = f"{sentry.server}:{sentry.port}&nbsp;&nbsp;"

								no_network = False
								if connection_network.casefold()==config.UNKNOWN_NETWORK_NAME.casefold():
									icon = CONNECT_MENU_ICON
									no_network = True
									icon_size = CUSTOM_MENU_ICON_SIZE
								else:
									icon = NETWORK_MENU_ICON
									icon_size = NETWORK_MENU_ICON_SIZE

								sm = self.windowsMenu.addMenu(QIcon(SERVER_ICON),f"{name}")

								if c.client.kwargs["ssl"]:
									connection_type = f"<small>Connected via SSL/TLS on port {sentry.port}&nbsp;&nbsp;</small>"
								else:
									connection_type = f"<small>Connected via TCP/IP on port {sentry.port}&nbsp;&nbsp;</small>"

								network_display = f"</i></small><b>{connection_network} IRC network&nbsp;&nbsp;</b><i><small>"

								if config.SHOW_LINKS_TO_NETWORK_WEBPAGES:
									netlink = get_network_link(connection_network)
									if netlink!=None:
										wentry = ExtendedMenuItemShortcut(self,icon,f"{sentry.server}&nbsp;&nbsp;",connection_type,network_display,icon_size,lambda x=netlink: self.openNetworkInBrowser(x))
									else:
										if no_network:
											wentry = ExtendedMenuItemNoAction(self,icon,f"{sentry.server}&nbsp;&nbsp;",connection_type,icon_size)
										else:
											wentry = ExtendedMenuItemShortcutNoAction(self,icon,f"{sentry.server}&nbsp;&nbsp;",connection_type,network_display,icon_size)
								else:
									if no_network:
										wentry = ExtendedMenuItemNoAction(self,icon,f"{sentry.server}&nbsp;&nbsp;",connection_type,icon_size)
									else:
										wentry = ExtendedMenuItemShortcutNoAction(self,icon,f"{sentry.server}&nbsp;&nbsp;",connection_type,network_display,icon_size)
								sm.addAction(wentry)

								disconnect_entry = QAction(QIcon(DISCONNECT_WINDOW_ICON),"Disconnect from server",self)
								disconnect_entry.triggered.connect(c.disconnect)
								f = disconnect_entry.font()
								f.setBold(True)
								disconnect_entry.setFont(f)

								show_sep = False
								separator = sm.addSeparator()
								separator.setVisible(False)

								if config.SHOW_JOIN_AND_NICK_IN_WINDOWS_MENU:
									wentry = QAction(QIcon(CHANNEL_MENU_ICON),"Join channel",self)
									wentry.triggered.connect(c.joinChannel)
									sm.addAction(wentry)

									show_sep = True

								if config.SHOW_CHANNEL_LIST_IN_WINDOWS_MENU:
									wentry = QAction(QIcon(SEARCH_ICON),"Search channel list",self)
									wentry.triggered.connect(lambda state,u=sw: self.menuChannelList(u))
									sm.addAction(wentry)

									show_sep = True

								if config.SHOW_JOIN_AND_NICK_IN_WINDOWS_MENU:
									wentry = QAction(QIcon(USER_MENU_ICON),"Change nickname",self)
									wentry.triggered.connect(c.changeNick)
									sm.addAction(wentry)

									show_sep = True

								if config.SHOW_AWAY_IN_WINDOWS_MENU:
									if c.client.is_away:
										wentry = QAction(QIcon(GO_BACK_ICON),"Set status to \"back\"",self)
									else:
										wentry = QAction(QIcon(GO_AWAY_ICON),"Set status to \"away\"",self)
									wentry.triggered.connect(c.changeAway)
									sm.addAction(wentry)

									show_sep = True

								if config.SHOW_LOGS_IN_WINDOWS_MENU and (len(os.listdir(logs.LOG_DIRECTORY))>0):
									if len(logs.find_network_logs(f"{connection_network}"))>0:
										wentry = QAction(QIcon(LOG_MENU_ICON),f"View logs for {connection_network}",self)
										wentry.triggered.connect(lambda state,u=connection_network: self.menuExportLogTarget(u))
										sm.addAction(wentry)

										show_sep = True

								if config.SHOW_SCRIPTING_IN_WINDOWS_MENU and config.ENABLE_SCRIPTING_ENGINE:
									wentry = QAction(QIcon(SCRIPT_MENU_ICON),"Run script on server window",self)
									wentry.triggered.connect(c.scriptDialog)
									sm.addAction(wentry)

									hostid = f"{c.client.server}:{c.client.port}"
									if hostid in user.COMMANDS:
										ms = "Edit connection script"
									else:
										ms = "Create connection script"
									wentry = QAction(QIcon(EDIT_ICON),ms,self)
									wentry.triggered.connect(lambda state,h=hostid: self.openEditorConnect(h))
									sm.addAction(wentry)

									show_sep = True

								if config.SHOW_SERVER_INFO_IN_WINDOWS_MENU:
									ssetting = sm.addMenu(c.server_info_menu)
									ssetting.setIcon(QIcon(INFO_MENU_ICON))

									show_sep = True

								if show_sep: separator.setVisible(True)

								# Count the total number of subwindows for this server
								win_total = 1
								for w in wl:
									for chat in irc_windows:
										if chat==w: win_total = win_total +1
								for c in irc_windows:
									if c.widget().window_type==LIST_WINDOW and c.widget().client==sw.widget().client:
										win_total = win_total + 1

								if not show_sep:
									separator.setVisible(True)
								else:
									if registered_connections>1:
										e = textSeparator(self,f"subwindow{'s' if win_total>1 else ''}")
										sm.addAction(e)

								if registered_connections>1:
									# Server subwindow
									for w in irc_windows:
										if w==sw:
											sm.addAction(irc_windows[w])

									# Channel and private chat subwindows
									for w in wl:
										for chat in irc_windows:
											if chat==w:
												sm.addAction(irc_windows[chat])

									# Channel list window for the server
									for c in irc_windows:
										if c.widget().window_type==LIST_WINDOW and c.widget().client==sw.widget().client:
											sm.addAction(irc_windows[c])

								sm.addSeparator()

								sm.addAction(disconnect_entry)

		self.windowsMenu.addSeparator()

		entry3 = QAction(QIcon(NEXT_ICON),"Next subwindow",self)
		entry3.triggered.connect(self.MDI.activateNextSubWindow)
		if config.WINDOWS_MENU_MANAGEMENT_SHORTCUTS: entry3.setShortcut(QKeySequence(f"Alt+]"))
		self.windowsMenu.addAction(entry3)

		entry4 = QAction(QIcon(PREVIOUS_ICON),"Previous subwindow",self)
		entry4.triggered.connect(self.MDI.activatePreviousSubWindow)
		if config.WINDOWS_MENU_MANAGEMENT_SHORTCUTS: entry4.setShortcut(QKeySequence(f"Alt+["))
		self.windowsMenu.addAction(entry4)

		entry1 = QAction(QIcon(CASCADE_ICON),"Cascade subwindows",self)
		entry1.triggered.connect(self.MDI.cascadeSubWindows)
		if config.WINDOWS_MENU_MANAGEMENT_SHORTCUTS: entry1.setShortcut(QKeySequence(f"Alt+C"))
		self.windowsMenu.addAction(entry1)

		entry2 = QAction(QIcon(TILE_ICON),"Tile subwindows",self)
		entry2.triggered.connect(self.MDI.tileSubWindows)
		if config.WINDOWS_MENU_MANAGEMENT_SHORTCUTS: entry2.setShortcut(QKeySequence(f"Alt+T"))
		self.windowsMenu.addAction(entry2)

		if len(self.MDI.subWindowList())==0:
			entry1.setEnabled(False)
			entry2.setEnabled(False)
			entry3.setEnabled(False)
			entry4.setEnabled(False)

	def buildMainMenu(self):

		# Rebuild systray menu
		self.buildSystrayMenu()

		self.mainMenu.clear()

		if not config.APPLICATION_SHORTCUTS:
			entry = ExtendedMenuItem(self,CONNECT_MENU_ICON,'Connect','Connect to an IRC server  ',CUSTOM_MENU_ICON_SIZE,self.connectMainMenu)
		else:
			entry = ExtendedMenuItemShortcut(self,CONNECT_MENU_ICON,'Connect','Connect to an IRC server  ','Ctrl+N',CUSTOM_MENU_ICON_SIZE,self.connectMainMenu)
		self.mainMenu.addAction(entry)

		windows = self.getAllServerWindows()

		# Make sure that clients that are still connected
		# but in the process of disconnecting don't cause
		# the "disconnect" menu entry to appear
		clean = []
		for w in windows:
			c = w.widget()
			if c.client.client_id in self.quitting: continue
			clean.append(w)
		windows = clean

		if len(windows)>0:
			if len(windows)==1:

				self.mainMenu.addSeparator()

				c = windows[0].widget()
				if c.client.hostname:
					sname = f"{c.client.hostname}"
				else:
					sname = f"{c.client.server}:{c.client.port}"
				title = 'Disconnect from ' + sname
				entry = QAction(QIcon(DISCONNECT_WINDOW_ICON),title,self)
				entry.triggered.connect(self.disconnectAll)
				self.mainMenu.addAction(entry)
			else:
				title = "Disconnect from all servers"
				entry = ExtendedMenuItem(self,DISCONNECT_MENU_ICON,"Disconnect",title,CUSTOM_MENU_ICON_SIZE,self.disconnectAllMainMenu)
				self.mainMenu.addAction(entry)

				self.mainMenu.addSeparator()

			if len(windows)>1:
				for w in windows:
					c = w.widget()
					if c.client.hostname:
						sname = f"{c.client.hostname}"
					else:
						sname = f"{c.client.server}:{c.client.port}"
					entry = QAction(QIcon(DISCONNECT_WINDOW_ICON),f"Disconnect from {sname}",self)
					entry.triggered.connect(lambda state,u=c: u.disconnect())
					self.mainMenu.addAction(entry)

		self.mainMenu.addSeparator()

		entry = QAction(QIcon(QUIT_ICON),f"Exit {APPLICATION_NAME}",self)
		entry.triggered.connect(self.close)
		f = entry.font()
		f.setBold(True)
		entry.setFont(f)
		self.mainMenu.addAction(entry)

	def menuDocked(self,is_floating):
		if not is_floating:
			p = self.toolBarArea(self.menuTool)
			if p == Qt.TopToolBarArea:
				# it's at the top
				config.MENUBAR_DOCKED_AT_TOP = True
				self.save_config()
			else:
				# it's at the bottom
				config.MENUBAR_DOCKED_AT_TOP = False
				self.save_config()

	def buildMenu(self):

		if hasattr(self,"menuTool"):
			self.removeToolBar(self.menuTool)
			self.addToolBarBreak()

		if not config.USE_MENUBAR:
			if hasattr(self,"menubar"):
				self.menubar.clear()
				self.menubar.show()
			else:
				self.menubar = self.menuBar()
			self.mainMenu = self.menubar.addMenu(config.MAIN_MENU_IRC_NAME)
			self.settingsMenu = self.menubar.addMenu(config.MAIN_MENU_SETTINGS_NAME)
			self.toolsMenu = self.menubar.addMenu(config.MAIN_MENU_TOOLS_NAME)
			self.windowsMenu = self.menubar.addMenu(config.MAIN_MENU_WINDOWS_NAME)
			self.helpMenu = self.menubar.addMenu(config.MAIN_MENU_HELP_NAME)
		else:
			if hasattr(self,"menubar"):
				self.menubar.clear()
				self.menubar.hide()
			self.mainMenu = QMenu()
			self.settingsMenu = QMenu()
			self.toolsMenu = QMenu()
			self.windowsMenu = QMenu()
			self.helpMenu = QMenu()

			self.menuTool = widgets.menubar.generate_menubar(self)
			if config.MENUBAR_DOCKED_AT_TOP:
				self.addToolBar(Qt.TopToolBarArea,self.menuTool)
			else:
				self.addToolBar(Qt.BottomToolBarArea,self.menuTool)
			self.menuTool.setAllowedAreas(Qt.TopToolBarArea | Qt.BottomToolBarArea)
			self.menuTool.topLevelChanged.connect(self.menuDocked)
			self.menuTool.setMovable(config.MENUBAR_CAN_FLOAT)

			if config.MENUBAR_JUSTIFY.casefold()=='center' or config.MENUBAR_JUSTIFY.casefold()=='right':
				widgets.menubar.add_toolbar_stretch(self.menuTool)

			# Set menubar height
			f = self.font()
			fm = QFontMetrics(f)
			fheight = fm.height()
			self.menuTool.setFixedHeight(fheight+MENUBAR_ADDON_HEIGHT)
			self.menuTool.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

			widgets.menubar.add_toolbar_menu(self.menuTool,config.MAIN_MENU_IRC_NAME,self.mainMenu)
			widgets.menubar.add_toolbar_menu(self.menuTool,config.MAIN_MENU_SETTINGS_NAME,self.settingsMenu)
			widgets.menubar.add_toolbar_menu(self.menuTool,config.MAIN_MENU_TOOLS_NAME,self.toolsMenu)
			widgets.menubar.add_toolbar_menu(self.menuTool,config.MAIN_MENU_WINDOWS_NAME,self.windowsMenu)
			widgets.menubar.add_toolbar_menu(self.menuTool,config.MAIN_MENU_HELP_NAME,self.helpMenu)

			if config.MENUBAR_JUSTIFY.casefold()=='center':
				widgets.menubar.add_toolbar_stretch(self.menuTool)

		self.buildSettingsMenu()
		self.buildWindowsMenu()
		self.buildHelpMenu()

		# Re-build some menus every time they are opened
		self.toolsMenu.aboutToShow.connect(self.buildToolsMenu)
		self.mainMenu.aboutToShow.connect(self.buildMainMenu)

	def menuEditStyle(self):
		if config.SIMPLIFIED_DIALOGS:
			x = SimpleStylerDefaultDialog(self)
		else:
			x = StylerDefaultDialog(self)

	def disconnectAll(self,disco_msg=None,force_discon=False):

		if not isinstance(disco_msg,str): disco_msg = None

		windows = self.getAllServerWindows()
		if len(windows)>0:

			dc = []
			for w in windows:
				c = w.widget()
				dc.append(c.client)

		if force_discon==False:
			if self.askDisconnectMulti(dc):

				QApplication.setOverrideCursor(Qt.WaitCursor)

				# Hide all windows
				for window in self.MDI.subWindowList():
					if hasattr(window,"widget"):
						c = window.widget()
						if hasattr(c,"window_type"):
							if c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW or c.window_type==CHANNEL_WINDOW or c.window_type==LIST_WINDOW:
								window.hide()

				# Now disconnect from all servers
				for window in self.MDI.subWindowList():
					if hasattr(window,"widget"):
						c = window.widget()
						if hasattr(c,"window_type"):
							if c.window_type==SERVER_WINDOW:
								c.disconnect(disco_msg,True)

					self.buildWindowbar()

				QApplication.restoreOverrideCursor()
		else:
			
			QApplication.setOverrideCursor(Qt.WaitCursor)

			# Hide all windows
			for window in self.MDI.subWindowList():
				if hasattr(window,"widget"):
					c = window.widget()
					if hasattr(c,"window_type"):
						if c.window_type==SERVER_WINDOW or c.window_type==PRIVATE_WINDOW or c.window_type==CHANNEL_WINDOW or c.window_type==LIST_WINDOW:
							window.hide()

			# Now disconnect from all servers
			for window in self.MDI.subWindowList():
				if hasattr(window,"widget"):
					c = window.widget()
					if hasattr(c,"window_type"):
						if c.window_type==SERVER_WINDOW:
							c.disconnect(disco_msg,True)

				self.buildWindowbar()

			QApplication.restoreOverrideCursor()

		self.mainMenu.close()

	def connectMainMenu(self):
		self.connectToIrc()
		self.mainMenu.close()

	def disconnectAllMainMenu(self):
		self.disconnectAll()
		self.mainMenu.close()

	def askDisconnect(self,client):

		if not config.ASK_BEFORE_DISCONNECT: return True

		no_hostname = False
		if not hasattr(client,"hostname"): no_hostname = True
		if not client.hostname: no_hostname = True

		do_disconnect = True

		msgBox = QMessageBox()
		msgBox.setIconPixmap(QPixmap(APPLICATION_ICON))
		msgBox.setWindowIcon(QIcon(APPLICATION_ICON))
		if no_hostname:
			msgBox.setText(f"""
				Are you sure you want to disconnect from <b>{client.server}:{client.port}</b>?<br><br>

				This will leave all channels and close any open private chat sessions.
				""")
		else:
			msgBox.setText(f"""
				Are you sure you want to disconnect from <b>{client.hostname}</b>?<br><br>

				This will leave all channels and close any open private chat sessions.
				""")
		msgBox.setWindowTitle("Disconnect")

		default_button = msgBox.addButton(" Disconnect from server ", QMessageBox.AcceptRole)
		msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
		msgBox.setDefaultButton(default_button)

		f = default_button.font()
		f.setBold(True)
		default_button.setFont(f)

		label = msgBox.findChild(QLabel)
		if label:
			label.setWordWrap(True)

		rval = msgBox.exec()
		if rval == QMessageBox.RejectRole:
			do_disconnect = False

		return do_disconnect

	def askDisconnectMulti(self,list_of_client):

		if not config.ASK_BEFORE_DISCONNECT: return True

		if len(list_of_client)>1:
			conns = []
			for client in list_of_client:
				no_hostname = False
				if not hasattr(client,"hostname"): no_hostname = True
				if not client.hostname: no_hostname = True

				if no_hostname:
					conns.append(f"<b>{client.server}:{client.port}</b>")
				else:
					conns.append(f"<b>{client.hostname}</b>")

			cstr = join_with_and(conns)
		else:
			c = list_of_client.pop(0)
			no_hostname = False
			if not hasattr(c,"hostname"): no_hostname = True
			if not c.hostname: no_hostname = True

			if no_hostname:
				cstr = f"<b>{c.server}:{c.port}</b>"
			else:
				cstr = f"<b>{c.hostname}</b>"

		do_disconnect = True

		msgBox = QMessageBox()
		msgBox.setIconPixmap(QPixmap(APPLICATION_ICON))
		msgBox.setWindowIcon(QIcon(APPLICATION_ICON))
		msgBox.setText(f"""
			Are you sure you want to disconnect from {cstr}?<br><br>

			This will leave all channels and close any open private chat sessions.
		""")
		msgBox.setWindowTitle("Disconnect")

		if len(list_of_client)>1:
			default_button = msgBox.addButton(" Disconnect from all servers ", QMessageBox.AcceptRole)
		else:
			default_button = msgBox.addButton(" Disconnect from server ", QMessageBox.AcceptRole)
		msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
		msgBox.setDefaultButton(default_button)

		f = default_button.font()
		f.setBold(True)
		default_button.setFont(f)

		label = msgBox.findChild(QLabel)
		if label:
			label.setWordWrap(True)

		rval = msgBox.exec()
		if rval == QMessageBox.RejectRole:
			do_disconnect = False

		return do_disconnect

	def openSettings(self):
		SettingsDialog(self.app,self)

	def openTips(self):
		if self.tips==None:
			self.tips = widgets.TipsWindow(self)
			self.tips.show()
		else:
			self.tips.show()

	def openHotkeys(self):
		if self.hotkey_manager==None:
			self.hotkey_manager = widgets.HotkeyManager(self)
			self.hotkey_manager.show()
		else:
			self.hotkey_manager.show()
		self.toolsMenu.close()

	def openIgnore(self):
		if self.ignore_manager==None:
			self.ignore_manager = widgets.IgnoreManager(self)
			self.ignore_manager.show()
		else:
			self.ignore_manager.show()
		self.toolsMenu.close()

	def openPlugin(self):
		if self.plugin_manager==None:
			self.plugin_manager = widgets.PluginManager(self)
			self.plugin_manager.show()
		else:
			self.plugin_manager.show()
		self.toolsMenu.close()

	def showAbout(self):
		self.__about_dialog = AboutDialog()
		self.__about_dialog.show()

	def menuExportLog(self):
		if self.log_manager==None:
			self.newLogManager()
			self.MDI.setActiveSubWindow(self.log_manager)
		else:
			if self.log_manager.widget().target!=None: self.log_manager.widget().setNewTarget(None)
			self.showSubWindow(self.log_manager)
			self.MDI.setActiveSubWindow(self.log_manager)
		self.toolsMenu.close()
		self.buildWindowsMenu()

	def menuExportLogMax(self):
		if self.log_manager==None:
			self.newLogManagerMax()
			self.MDI.setActiveSubWindow(self.log_manager)
		else:
			if self.log_manager.widget().target!=None: self.log_manager.widget().setNewTarget(None)
			self.showSubWindowMaximized(self.log_manager)
			self.MDI.setActiveSubWindow(self.log_manager)
		self.toolsMenu.close()
		self.buildWindowsMenu()

	def menuExportLogBar(self):
		if self.log_manager==None:
			self.newLogManager()
			self.MDI.setActiveSubWindow(self.log_manager)
		else:
			self.showSubWindow(self.log_manager)
			self.MDI.setActiveSubWindow(self.log_manager)
		self.buildWindowsMenu()

	def menuExportLogMaxBar(self):
		if self.log_manager==None:
			self.newLogManagerMax()
			self.MDI.setActiveSubWindow(self.log_manager)
		else:
			self.showSubWindowMaximized(self.log_manager)
			self.MDI.setActiveSubWindow(self.log_manager)
		self.buildWindowsMenu()

	def menuExportLogTarget(self,target):
		if self.log_manager==None:
			self.newLogManagerTarget(target)
			self.MDI.setActiveSubWindow(self.log_manager)
		else:
			self.log_manager.widget().setNewTarget(target)
			self.showSubWindow(self.log_manager)
			self.MDI.setActiveSubWindow(self.log_manager)
		self.buildWindowsMenu()

	def menuExportLogMaxTarget(self,target):
		if self.log_manager==None:
			self.newLogManagerMaxTarget(target)
			self.MDI.setActiveSubWindow(self.log_manager)
		else:
			self.log_manager.widget().setNewTarget(target)
			self.showSubWindowMaximized(self.log_manager)
			self.MDI.setActiveSubWindow(self.log_manager)
		self.buildWindowsMenu()

	def getAllEditorWindows(self):
		retval = []
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==EDITOR_WINDOW:
					retval.append(window)
		return retval

	def getEditorWindow(self,subwindow_id):
		for window in self.MDI.subWindowList():
			c = window.widget()
			if hasattr(c,"window_type"):
				if c.window_type==EDITOR_WINDOW:
					if c.subwindow_id==subwindow_id:
						return window
		return None

			
	# |---------------|
	# | EVENT METHODS |
	# |---------------|

	# closeEvent()
	# Triggered when the client window is closed, via
	# any method 
	def closeEvent(self, event):

		do_close = True

		# This will be true if the window is closed
		# with the window bar "X" button or if Alt-F4
		# is pressed
		if event.spontaneous():
			if config.SHOW_SYSTRAY_ICON:
				if config.MINIMIZE_TO_SYSTRAY:
					if config.CLOSING_WINDOW_MINIMIZES_TO_TRAY:
						self.toggleHide()
						event.ignore()
						return

		do_ask = False
		if config.ASK_BEFORE_CLOSE: do_ask = True

		if do_ask:
			msgBox = QMessageBox()
			msgBox.setIconPixmap(QPixmap(APPLICATION_ICON))
			msgBox.setWindowIcon(QIcon(APPLICATION_ICON))
			msgBox.setText("Are you sure you want to exit?")
			msgBox.setWindowTitle("Exit")
			default_button = msgBox.addButton(f" Exit {APPLICATION_NAME} ", QMessageBox.AcceptRole)
			msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
			msgBox.setDefaultButton(default_button)

			f = default_button.font()
			f.setBold(True)
			default_button.setFont(f)

			rval = msgBox.exec()
			if rval == QMessageBox.RejectRole:
				do_close = False

		if not do_close:
			event.ignore()
			return

		plugins.call(self,"unload")

		if config.SAVE_MAIN_WINDOW_LOCATION:
			position = self.pos()
			config.MAIN_WINDOW_LOCATION = [position.x(),position.y()]
			self.save_config()
		else:
			if config.MAIN_WINDOW_LOCATION[0]!=None and config.MAIN_WINDOW_LOCATION[1]!=None:
				config.MAIN_WINDOW_LOCATION = [None,None]
				self.save_config()

		if self.hotkey_manager!=None: self.hotkey_manager.close()
		if self.ignore_manager!=None: self.ignore_manager.close()
		if self.plugin_manager!=None: self.plugin_manager.close()
		self.app_exiting = True
		self.closeAndRemoveAllWindows()
		event.accept()

		if self.connected_to_something==False:
			self.app.quit()

	def add_unread_mention(self,client,target):

		c = self.current_window
		if hasattr(c,"name"):
			if hasattr(c,"client"):
				if c.name==target and c.client==client: return

		for e in self.unread_mentions:
			if e[0]==client and e[1]==target:
				return

		e = [client,target]
		self.unread_mentions.append(e)
		self.buildWindowbar()

	def remove_unread_mention(self,client,target):
		copy = []
		for e in self.unread_mentions:
			if e[0]==client and e[1]==target:
				pass
			else:
				copy.append(e)

		self.unread_mentions = list(copy)

		w = self.MDI.activeSubWindow()
		self.buildWindowbar()
		self.MDI.setActiveSubWindow(w)

	def has_unread_mentions(self,client,target):
		for e in self.unread_mentions:
			if e[0]==client and e[1]==target:
				return True
		return False

	def add_unread_message(self,client,target):

		c = self.current_window
		if hasattr(c,"name"):
			if hasattr(c,"client"):
				if c.name==target and c.client==client: return

		for e in self.unread_messages:
			if e[0]==client and e[1]==target:
				return

		e = [client,target]
		self.unread_messages.append(e)
		self.buildWindowbar()

	def remove_unread_message(self,client,target):
		copy = []
		for e in self.unread_messages:
			if e[0]==client and e[1]==target:
				pass
			else:
				copy.append(e)

		self.unread_messages = list(copy)

		w = self.MDI.activeSubWindow()
		self.buildWindowbar()
		self.MDI.setActiveSubWindow(w)

	def has_unread_messages(self,client,target):
		for e in self.unread_messages:
			if e[0]==client and e[1]==target:
				return True
		return False
	
	def is_move_valid_on_screen(self, window, x, y):
		app = QApplication.instance()
		window_size = window.size()
		proposed_rect = QRect(x, y, window_size.width(), window_size.height())
		global_top_left = window.mapToGlobal(proposed_rect.topLeft())
		proposed_global_rect = QRect(global_top_left, window_size)
		for screen in app.screens():
			if screen.geometry().intersects(proposed_global_rect):
				return True
		return False

	def is_valid_position(self, sub_window, new_x, new_y):
		sub_window_size = sub_window.size()
		top_left_local = QPoint(new_x, new_y)
		bottom_right_local = QPoint(new_x + sub_window_size.width(), new_y + sub_window_size.height())
		top_left_global = self.MDI.mapToGlobal(top_left_local)
		bottom_right_global = self.MDI.mapToGlobal(bottom_right_local)
		proposed_global_rect = QRect(top_left_global, bottom_right_global)
		for screen in QApplication.screens():
			if screen.geometry().intersects(proposed_global_rect):
				return True
		return False

	# merk_subWindowActivated()
	# Triggered whenever a subwindow is activated
	def merk_subWindowActivated(self,subwindow):

		if subwindow==None: return

		self.buildWindowsMenu()

		w = subwindow.widget()

		# If the window belongs to a client that
		# is quitting, don't do anything
		if hasattr(w,"client"):
			if w.client.client_id in self.quitting:
				return

		if hasattr(w,"window_type"):
			if w.window_type==SERVER_WINDOW or w.window_type==CHANNEL_WINDOW or w.window_type==PRIVATE_WINDOW:
				plugins.call(self,"activate",window=w)

		self.current_window = w

		# If the window is a channel list search window,
		# then give the search terms widget focus
		if hasattr(w,"search_terms"):
			w.search_terms.setFocus()

		# If the window is a script editor window,
		# then give the editor widget focus
		if hasattr(w,"editor"):
			w.editor.setFocus()

		# If there's unread messages in the window,
		# remove them now that the window is active
		if hasattr(w,"name"):
			if hasattr(w,"client"):
				if self.has_unread_messages(w.client,w.name):
					self.remove_unread_message(w.client,w.name)
				if self.has_unread_mentions(w.client,w.name):
					self.remove_unread_mention(w.client,w.name)

		self.buildWindowbar()

		if w.window_type==PLUGIN_CONSOLE: return

		# Reset the window title
		if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
			self.setWindowTitle(' ')
		else:
			self.setWindowTitle(self.application_title_name)

		if config.DISPLAY_ACTIVE_SUBWINDOW_IN_TITLE:
			if w.window_type==EDITOR_WINDOW:
				if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
					self.setWindowTitle(f"Editing \"{w.name}\"")
				else:
					self.setWindowTitle(f"{self.application_title_name} - Editing \"{w.name}\"")
				return

		if hasattr(w,"name"):
			# It's a named subwindow
			if config.DISPLAY_ACTIVE_SUBWINDOW_IN_TITLE:
				if hasattr(w,"client"):
					if w.client.hostname:
						server = w.client.hostname
					else:
						server = f"{w.client.server}:{w.client.port}"

					# If the current window is not visible, or the
					# client associated with that window is in the
					# process of disconnecting, make sure that we
					# show the "default" window title
					is_quitting = False
					for j in self.quitting:
						if w.client.client_id==j: is_quitting = True

					if not subwindow.isVisible(): is_quitting = True

					if is_quitting:
						if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
							self.setWindowTitle(" ")
						else:
							self.setWindowTitle(self.application_title_name)
					else:
						if w.window_type==SERVER_WINDOW:
							if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
								self.setWindowTitle(server)
							else:
								self.setWindowTitle(f"{self.application_title_name} - {server}")
						elif w.window_type==LIST_WINDOW:
							if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
								self.setWindowTitle("Channels on "+server)
							else:
								self.setWindowTitle(f"{self.application_title_name} - Channels on {server}")
						elif w.window_type==PRIVATE_WINDOW:
							if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
								if config.DO_NOT_SHOW_SERVER_IN_TITLE:
									self.setWindowTitle(f"Private chat with {w.name}")
								else:
									self.setWindowTitle(f"Private chat with {w.name} ({server})")
							else:
								if config.DO_NOT_SHOW_SERVER_IN_TITLE:
									self.setWindowTitle(f"{self.application_title_name} - Private chat with {w.name}")
								else:
									self.setWindowTitle(f"{self.application_title_name} - Private chat with {w.name} ({server})")
						else:
							if config.SHOW_CHANNEL_TOPIC_IN_APPLICATION_TITLE:
								if hasattr(w,'topic'):
									if hasattr(w.topic,"text"):
										if w.topic.text().strip()!='':
											channel_topic = strip_color(w.topic.text().strip())
											if config.DO_NOT_SHOW_SERVER_IN_TITLE:
												if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
													self.setWindowTitle(f"{w.name} - {channel_topic}")
												else:
													self.setWindowTitle(f"{self.application_title_name} - {w.name} - {channel_topic}")
											else:
												if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
													self.setWindowTitle(f"{w.name} ({server}) - {channel_topic}")
												else:
													self.setWindowTitle(f"{self.application_title_name} - {w.name} ({server}) - {channel_topic}")
										else:
											if config.DO_NOT_SHOW_SERVER_IN_TITLE:
												if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
													self.setWindowTitle(w.name)
												else:
													self.setWindowTitle(f"{self.application_title_name} - {w.name}")
											else:
												if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
													self.setWindowTitle(f"{w.name} ({server})")
												else:
													self.setWindowTitle(f"{self.application_title_name} - {w.name} ({server})")
							else:
								if config.DO_NOT_SHOW_SERVER_IN_TITLE:
									if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
										self.setWindowTitle(w.name)
									else:
										self.setWindowTitle(f"{self.application_title_name} - {w.name}")
								else:
									if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
										self.setWindowTitle(f"{w.name} ({server})")
									else:
										self.setWindowTitle(f"{self.application_title_name} - {w.name} ({server})")
				else:
					if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
						self.setWindowTitle(w.name)
					else:
						self.setWindowTitle(f"{self.application_title_name} - {w.name}")
			elif config.SHOW_CHANNEL_TOPIC_IN_APPLICATION_TITLE:
				if hasattr(w,'topic'):
					if hasattr(w.topic,"text"):
						if w.topic.text().strip()!='':
							channel_topic = strip_color(w.topic.text().strip())
							if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
								self.setWindowTitle(channel_topic)
							else:
								self.setWindowTitle(f"{self.application_title_name} - {channel_topic}")
						else:
							if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
								self.setWindowTitle(' ')
							else:
								self.setWindowTitle(self.application_title_name)

class MerkSubwindow(QMdiSubWindow):
	def __init__(self, parent=None):
		super().__init__(parent)
		self._drag_start_pos = None
		self._drag_start_win_pos = None
		self._is_dragging = False
		self._background = ""

	def setBackground(self,image):
		if image=="":
			self._background = ""
		else:
			self._background = QPixmap(image)
		self.update()

	def paintEvent(self, event):
		if self._background!="":
			painter = QPainter(self)
			x = 0
			while x < self.width():
				y = 0
				while y < self.height():
					painter.drawPixmap(x, y, self._background)
					y += self._background.height()
				x += self._background.width()
		super().paintEvent(event)

	def _is_near_edge(self, pos):
		x, y = pos.x(), pos.y()
		w, h = self.width(), self.height()
		
		near_left = x < config.SUBWINDOW_RESIZE_EDGE_MARGIN
		near_right = x > w - config.SUBWINDOW_RESIZE_EDGE_MARGIN
		near_top = y < config.SUBWINDOW_RESIZE_EDGE_MARGIN
		near_bottom = y > h - config.SUBWINDOW_RESIZE_EDGE_MARGIN
		
		return near_left or near_right or near_top or near_bottom

	def mousePressEvent(self, event):
		if event.button() == Qt.LeftButton and not self._is_near_edge(event.pos()):
			self._drag_start_pos = event.globalPos()
			self._drag_start_win_pos = self.pos()
			self._is_dragging = False
		super().mousePressEvent(event)

	def mouseMoveEvent(self, event):
		if self._is_near_edge(event.pos()):
			super().mouseMoveEvent(event)
			return
		
		if event.buttons() & Qt.LeftButton and self._drag_start_pos is not None:
			delta = event.globalPos() - self._drag_start_pos

			if not self._is_dragging:
				if delta.manhattanLength() < config.SUBWINDOW_SNAP_DRAG_TRIGGER:
					super().mouseMoveEvent(event)
					return
				self._is_dragging = True

			raw_pos = self._drag_start_win_pos + delta
			snapped_pos = self._snap(raw_pos)
			self.move(snapped_pos)
			return

		super().mouseMoveEvent(event)

	def mouseReleaseEvent(self, event):
		if event.button() == Qt.LeftButton:
			self._drag_start_pos = None
			self._drag_start_win_pos = None
			self._is_dragging = False
		super().mouseReleaseEvent(event)

	def _snap(self, pos):
		mdi = self.mdiArea()
		if mdi is None: return pos
		if not config.SUBWINDOW_SNAPPING: return pos

		x, y = pos.x(), pos.y()
		w, h = self.width(), self.height()

		# Snap to other windows
		for other in mdi.subWindowList():
			if other is self:
				continue
			ox, oy = other.x(), other.y()
			ow, oh = other.width(), other.height()

			x = self._snap_1d(x, ox,          config.SUBWINDOW_SNAP_DISTANCE)
			x = self._snap_1d(x, ox + ow,     config.SUBWINDOW_SNAP_DISTANCE)
			x = self._snap_1d(x, ox - w,      config.SUBWINDOW_SNAP_DISTANCE)
			x = self._snap_1d(x, ox + ow - w, config.SUBWINDOW_SNAP_DISTANCE)

			y = self._snap_1d(y, oy,          config.SUBWINDOW_SNAP_DISTANCE)
			y = self._snap_1d(y, oy + oh,     config.SUBWINDOW_SNAP_DISTANCE)
			y = self._snap_1d(y, oy - h,      config.SUBWINDOW_SNAP_DISTANCE)
			y = self._snap_1d(y, oy + oh - h, config.SUBWINDOW_SNAP_DISTANCE)

		mdi_rect = mdi.rect()
		min_x = 0
		min_y = 0  # Adjust for toolbars?
		max_x = mdi_rect.width() - w
		max_y = mdi_rect.height() - h

		x = max(min_x, min(x, max_x))
		y = max(min_y, min(y, max_y))

		return QPoint(x, y)

	@staticmethod
	def _snap_1d(value, target, threshold):
		return target if abs(value - target) <= threshold else value	

class GlobalActivityFilter(QObject):
	def eventFilter(self, watched, event):
		interacted = False

		if isinstance(watched, QMdiSubWindow):
			if event.type() == QEvent.MouseButtonPress:
				interacted = True
			elif event.type() == QEvent.KeyPress:
				interacted = True
			elif event.type() == QEvent.Resize:
				interacted = True
			elif event.type() == QEvent.Move:
				interacted = True
			elif event.type() == QEvent.Close:
				interacted = True

			if interacted:
				if hasattr(watched,"widget"):
					c = watched.widget()
					if hasattr(c,"window_interacted_with"):
						c.window_interacted_with()

		interacted = False
		if isinstance(watched, Merk):
			if event.type() == QEvent.MouseButtonPress:
				interacted = True
			elif event.type() == QEvent.KeyPress:
				interacted = True
			elif event.type() == QEvent.WindowActivate:
				interacted = True
			elif event.type() == QEvent.MouseMove:
				interacted = True

			if interacted:
				if hasattr(watched,"window_interacted_with"):
					watched.window_interacted_with()

		return False

class MdiArea(QMdiArea):

	openPython = pyqtSignal(object)
	openScript = pyqtSignal(object)

	def __init__(self, parent=None):
		super().__init__(parent)
		self.parent = parent
		self.setAcceptDrops(True)
		self.pixmap = None

	def paintEvent(self, event):
		super().paintEvent(event)
		if config.CUSTOM_MDI_BACKGROUND=="" and self.pixmap==None:
			return
		self.pixmap = QPixmap(config.CUSTOM_MDI_BACKGROUND)
		painter = QPainter(self.viewport())
		painter.setRenderHint(QPainter.SmoothPixmapTransform)

		if config.MDI_BACKGROUND_IMAGE_STYLE=="scale":
			scaled = self.pixmap.scaled(
				self.viewport().size(),
				Qt.IgnoreAspectRatio,
				Qt.SmoothTransformation
			)
			x = (self.viewport().width() - scaled.width()) // 2
			y = (self.viewport().height() - scaled.height()) // 2
			painter.drawPixmap(x, y, scaled)
		elif config.MDI_BACKGROUND_IMAGE_STYLE=="center":
			x = (self.viewport().width() - self.pixmap.width()) // 2
			y = (self.viewport().height() - self.pixmap.height()) // 2
			painter.drawPixmap(x, y, self.pixmap)
		elif config.MDI_BACKGROUND_IMAGE_STYLE=="tile":
			painter.drawTiledPixmap(self.viewport().rect(), self.pixmap)
		else:
			# scaled is the default
			scaled = self.pixmap.scaled(
				self.viewport().size(),
				Qt.IgnoreAspectRatio,
				Qt.SmoothTransformation
			)
			x = (self.viewport().width() - scaled.width()) // 2
			y = (self.viewport().height() - scaled.height()) // 2
			painter.drawPixmap(x, y, scaled)

	def dragEnterEvent(self, event):
		if not config.DRAG_AND_DROP_MAIN_APPLICATION:
			event.ignore()
			return
		if event.mimeData().hasUrls():
			event.accept()
		else:
			event.ignore()

	def dragMoveEvent(self, event):
		if not config.DRAG_AND_DROP_MAIN_APPLICATION:
			event.ignore()
			return
		if event.mimeData().hasUrls():
			event.accept()
		else:
			event.ignore()

	def dropEvent(self, event):
		if not config.DRAG_AND_DROP_MAIN_APPLICATION: return
		files = [u.toLocalFile() for u in event.mimeData().urls()]
		installed = []
		for file_path in files:
			name_without_extension, extension = os.path.splitext(file_path)

			if extension=="."+SCRIPT_FILE_EXTENSION:
				if not config.ENABLE_SCRIPTING_ENGINE:
					event.ignore()
					return
				self.openScript.emit(file_path)
			elif extension==".py":
				if not config.ENABLE_PLUGINS:
					event.ignore()
					return
				if not config.ENABLE_PLUGIN_EDITOR:
					event.ignore()
					return
				self.openPython.emit(file_path)
			elif extension==".zip":
				if not config.ENABLE_PLUGINS: 
					event.ignore()
					return
				if not config.OVERWRITE_PLUGINS_ON_IMPORT:
					overwrite = False
					ofiles = []
					try:
						with zipfile.ZipFile(file_path, 'r') as zf:
							for member in zf.infolist():
								efile_path = os.path.join(plugins.PLUGIN_DIRECTORY, member.filename)

								extract_file = False
								name_without_extension, extension = os.path.splitext(efile_path)
								if extension.casefold()=='.py' or extension.casefold()=='.png': extract_file = True

								if config.IMPORT_SCRIPTS_IN_PLUGINS:
									sfile_path = os.path.join(commands.SCRIPTS_DIRECTORY, member.filename)
									name_without_extension, extension = os.path.splitext(sfile_path)
									if extension.casefold()=='.'+SCRIPT_FILE_EXTENSION.casefold(): extract_file = True
								if extract_file:
									if os.path.exists(efile_path):
										overwrite = True
										ofiles.append(efile_path)
									if os.path.exists(sfile_path):
										overwrite = True
										ofiles.append(sfile_path)
					except zipfile.BadZipFile:
						QMessageBox.critical(self, 'Error', f"\"{file_path}\" is not a valid zip file")
						return
					except FileNotFoundError:
						QMessageBox.critical(self, 'Error', f"Plugin archive \"{file_path}\" not found.")
						return
					except Exception as e:
						QMessageBox.critical(self, 'Error', f'Error importing file: {e}')
						return
				else:
					overwrite = False
					ofiles = []

				if not config.OVERWRITE_PLUGINS_ON_IMPORT and overwrite==True:
					msgBox = QMessageBox()
					msgBox.setIconPixmap(QPixmap(PLUGIN_ICON))
					msgBox.setWindowIcon(QIcon(APPLICATION_ICON))
					msgBox.setText("The following files already exist. Overwrite?")
					msgBox.setInformativeText("\n".join(ofiles))
					msgBox.setWindowTitle("Overwrite")

					default_button = msgBox.addButton(" Overwrite files ", QMessageBox.AcceptRole)
					cancel_button = msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
					msgBox.setDefaultButton(cancel_button)

					f = cancel_button.font()
					f.setBold(True)
					default_button.setFont(f)

					rval = msgBox.exec()
					if rval == QMessageBox.RejectRole:
						pass
					else:
						overwrite = False

				if not overwrite:
					try:
						with zipfile.ZipFile(file_path, 'r') as zf:
							for member in zf.infolist():
								efile_path = os.path.join(plugins.PLUGIN_DIRECTORY, member.filename)

								extract_file = False
								name_without_extension, extension = os.path.splitext(efile_path)
								if extension.casefold()=='.py' or extension.casefold()=='.png': extract_file = True

								if extract_file: zf.extract(member, plugins.PLUGIN_DIRECTORY)

								if config.IMPORT_SCRIPTS_IN_PLUGINS:
									efile_path = os.path.join(commands.SCRIPTS_DIRECTORY, member.filename)

									extract_file = False
									name_without_extension, extension = os.path.splitext(efile_path)
									if extension.casefold()=='.'+SCRIPT_FILE_EXTENSION.casefold(): extract_file = True

									if extract_file: zf.extract(member, commands.SCRIPTS_DIRECTORY)

					except zipfile.BadZipFile:
						QMessageBox.critical(self, 'Error', f"\"{file_path}\" is not a valid zip file")
					except FileNotFoundError:
						QMessageBox.critical(self, 'Error', f"Plugin archive \"{file_path}\" not found.")
					except Exception as e:
						QMessageBox.critical(self, 'Error', f'Error importing file: {e}')

					plugins.call(self.parent,"unload")
					errors = plugins.load_plugins(self.parent)
					if len(errors)>0:
						msgBox = QMessageBox()
						msgBox.setIconPixmap(QPixmap(PLUGIN_ICON))
						msgBox.setWindowIcon(QIcon(APPLICATION_ICON))
						if len(errors)>1:
							msgBox.setText("There were errors loading plugins!")
						else:
							msgBox.setText("There was an error loading plugins!")
						msgBox.setInformativeText("\n".join(errors))
						msgBox.setWindowTitle("Plugin load error")
						msgBox.setStandardButtons(QMessageBox.Ok)
						msgBox.exec()
					else:
						installed.append(os.path.basename(file_path))

		if len(installed)>0:
			msgBox = QMessageBox()
			msgBox.setIconPixmap(QPixmap(PLUGIN_ICON))
			msgBox.setWindowIcon(QIcon(APPLICATION_ICON))
			msgBox.setText("The following plugin files were installed:")
			msgBox.setInformativeText("\n".join(installed))
			msgBox.setWindowTitle("Plugin Installation")
			msgBox.setStandardButtons(QMessageBox.Ok)
			msgBox.exec()