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
from PyQt5.QtMultimedia import QSound

from ..resources import *
from .. import config
from .. import dialog
from .. import user
from .. import irc
from .. import commands
from .. import plugins

import emoji

import os,sys,subprocess
import fnmatch
from pathlib import Path

class EmojiQuitAutocomplete(QPlainTextEdit):

	enter=pyqtSignal()

	def __init__(self, *args):
		QPlainTextEdit.__init__(self, *args)

		self.parent = args[0]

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

	def keyPressEvent(self,event):

		if event.key() == Qt.Key_Tab:

			if not self.parent.autocompleteEmojisInQuit:
				self.parent.autoEmojiQuit.setFocus()

			elif not config.ENABLE_EMOJI_SHORTCODES and not config.ENABLE_ASCIIMOJI_SHORTCODES:
				self.parent.autoEmojiQuit.setFocus()

			elif not self.parent.enableEmojis.isChecked():
				self.parent.autoEmojiQuit.setFocus()
			else:

				cursor = self.textCursor()

				if self.toPlainText().strip()=='': return

				# Auto-complete built-in aliases
				if config.ENABLE_ALIASES or self.parent.enableAlias.isChecked():
					if config.INTERPOLATE_ALIASES_INTO_QUIT_MESSAGE or self.parent.autoAliasQuit.isChecked():
						cursor.select(QTextCursor.WordUnderCursor)
						oldpos = cursor.position()
						cursor.select(QTextCursor.WordUnderCursor)
						newpos = cursor.selectionStart() - len(config.ALIAS_INTERPOLATION_SYMBOL)
						cursor.setPosition(newpos,QTextCursor.MoveAnchor)
						cursor.setPosition(oldpos,QTextCursor.KeepAnchor)
						self.setTextCursor(cursor)
						if self.textCursor().hasSelection():
							text = self.textCursor().selectedText()
							for a in commands.BUILT_IN_ALIAS_LIST:
								if fnmatch.fnmatch(config.ALIAS_INTERPOLATION_SYMBOL+a.casefold(),f"{text.casefold()}*"):
									cursor.beginEditBlock()
									cursor.insertText(f"{config.ALIAS_INTERPOLATION_SYMBOL+a}")
									cursor.endEditBlock()
									self.ensureCursorVisible()
									return

				# Autocomplete emojis
				if config.ENABLE_EMOJI_SHORTCODES or self.parent.enableEmojis.isChecked():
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

				# Autocomplete ASCIImojis
				if config.ENABLE_ASCIIMOJI_SHORTCODES or self.parent.enableAscii.isChecked():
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

				cursor.movePosition(QTextCursor.End)
				self.setTextCursor(cursor)

		elif event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
			self.enter.emit()
		else:
			return super().keyPressEvent(event)

	def text(self):
		return self.toPlainText()

	def setText(self,text):
		self.setPlainText(text)

class EmojiAwayAutocomplete(QPlainTextEdit):

	enter=pyqtSignal()

	def __init__(self, *args):
		QPlainTextEdit.__init__(self, *args)

		self.parent = args[0]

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

	def keyPressEvent(self,event):

		if event.key() == Qt.Key_Tab:

			if not self.parent.autocompleteEmojisInAway:
				self.parent.autoEmojiAway.setFocus()

			elif not config.ENABLE_EMOJI_SHORTCODES and not config.ENABLE_ASCIIMOJI_SHORTCODES:
				self.parent.autoEmojiAway.setFocus()

			elif not self.parent.enableEmojis.isChecked():
				self.parent.autoEmojiAway.setFocus()

			else:

				cursor = self.textCursor()

				if self.toPlainText().strip()=='': return

				# Auto-complete built-in aliases
				if config.ENABLE_ALIASES or self.parent.enableAlias.isChecked():
					if config.INTERPOLATE_ALIASES_INTO_AWAY_MESSAGE or self.parent.autoAliasAway.isChecked():
						cursor.select(QTextCursor.WordUnderCursor)
						oldpos = cursor.position()
						cursor.select(QTextCursor.WordUnderCursor)
						newpos = cursor.selectionStart() - len(config.ALIAS_INTERPOLATION_SYMBOL)
						cursor.setPosition(newpos,QTextCursor.MoveAnchor)
						cursor.setPosition(oldpos,QTextCursor.KeepAnchor)
						self.setTextCursor(cursor)
						if self.textCursor().hasSelection():
							text = self.textCursor().selectedText()
							for a in commands.BUILT_IN_ALIAS_LIST:
								if fnmatch.fnmatch(config.ALIAS_INTERPOLATION_SYMBOL+a.casefold(),f"{text.casefold()}*"):
									cursor.beginEditBlock()
									cursor.insertText(f"{config.ALIAS_INTERPOLATION_SYMBOL+a}")
									cursor.endEditBlock()
									self.ensureCursorVisible()
									return

				# Autocomplete emojis
				if config.ENABLE_EMOJI_SHORTCODES or self.parent.enableEmojis.isChecked():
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

				# Autocomplete ASCIImojis
				if config.ENABLE_ASCIIMOJI_SHORTCODES or self.parent.enableAscii.isChecked():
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

				cursor.movePosition(QTextCursor.End)
				self.setTextCursor(cursor)

		elif event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
			self.enter.emit()
		else:
			return super().keyPressEvent(event)

	def text(self):
		return self.toPlainText()

	def setText(self,text):
		self.setPlainText(text)

class Dialog(QDialog):

	def boldApply(self):
		font = QFont()
		font.setBold(True)
		if hasattr(self,"saveButton"):
			self.saveButton.setFont(font)

	def selectorClick(self,item):
		self.stack.setCurrentWidget(item.widget)

	def backgroundDefault(self):
		self.CUSTOM_MDI_BACKGROUND = ""
		self.backgroundLabel.setText("&nbsp;<b>Default image</b>")
		self.rerender_mdi = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

		self.scaleMDI.setEnabled(False)
		self.centerMDI.setEnabled(False)
		self.tileMDI.setEnabled(False)

	def changedSettingHeartbeat(self):
		if self.useHeartbeat.isChecked():
			self.heartbeatLength.setEnabled(True)
		else:
			self.heartbeatLength.setEnabled(False)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingListTime(self):
		if self.automaticList.isChecked():
			self.listInterval.setEnabled(True)
		else:
			self.listInterval.setEnabled(False)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingSnapWindow(self):
		if self.snapWindows.isChecked():
			self.snapDistance.setEnabled(True)
		else:
			self.snapDistance.setEnabled(False)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingSaveLog(self):
		if self.intermittentLog.isChecked():
			self.logInterval.setEnabled(True)
		else:
			self.logInterval.setEnabled(False)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingViewSize(self):
		if self.logViewSize.isChecked():
			self.logViewLimit.setEnabled(True)
		else:
			self.logViewLimit.setEnabled(False)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingRegisDisco(self):
		if self.doConnectionTimeout.isChecked():
			self.timeoutLength.setEnabled(True)
		else:
			self.timeoutLength.setEnabled(False)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingDelay(self):
		if self.delayReconnect.isChecked():
			self.delayTime.setEnabled(True)
		else:
			self.delayTime.setEnabled(False)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingCTCP(self):

		if self.noCTCP.isChecked():
			self.noSource.setEnabled(False)
			self.noVersion.setEnabled(False)
			self.noEnviron.setEnabled(False)
			self.uinfoLabel.setEnabled(False)
			self.userinfo.setEnabled(False)
			self.finLabel.setEnabled(False)
			self.finger.setEnabled(False)
		else:
			self.noSource.setEnabled(True)
			self.noVersion.setEnabled(True)
			self.noEnviron.setEnabled(True)
			self.uinfoLabel.setEnabled(True)
			self.userinfo.setEnabled(True)
			self.finLabel.setEnabled(True)
			self.finger.setEnabled(True)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingMDI(self):
		self.rerender_mdi = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingServToolbar(self):
		self.do_serv_toolbar = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingRefreshList(self):
		self.do_list_refresh = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingStatusBar(self):

		self.statusInfo.setEnabled(True)
		self.slStatusInfo.setEnabled(True)
		if not self.showStatusServer.isChecked():
			if not self.showStatusChat.isChecked():
				self.statusInfo.setEnabled(False)
				self.slStatusInfo.setEnabled(False)

		self.do_status_bars = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingRubberband(self):
		self.do_rubberband = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def getBackground(self):

		supported_formats = QImageReader.supportedImageFormats()
		filters = []
		popular = [f"All Files (*.*)"]
		all_filetypes = []
		for fmt in supported_formats:
			ext = fmt.data().decode()
			if ext.upper()=='PNG':
				popular.append(f"{ext.upper()} Files (*.{ext})")
			elif ext.upper()=='JPEG' and 'jpg' in supported_formats:
				popular.append(f"{ext.upper()} Files (*.{ext} *.jpg)")
			elif ext.upper()=='JPEG' and not 'jpg' in supported_formats:
				popular.append(f"{ext.upper()} Files (*.{ext})")
			elif ext.upper()=='JPG' and 'jpeg' in supported_formats: continue
			elif ext.upper()=='JPG' and not 'jpeg' in supported_formats:
				popular.append(f"{ext.upper()} Files (*.{ext})")
			elif ext.upper()=='GIF':
				popular.append(f"{ext.upper()} Files (*.{ext})")
			elif ext.upper()=='BMP':
				popular.append(f"{ext.upper()} Files (*.{ext})")
			elif ext.upper()=='CUR': continue
			elif ext.upper()=='ICO': continue
			else:
				filters.append(f"{ext.upper()} Files (*.{ext})")
		filter_str = ";;".join(popular + filters)

		options = QFileDialog.Options()
		options |= QFileDialog.DontUseNativeDialog
		fileName, _ = QFileDialog.getOpenFileName(self,"Open Image", QDir.homePath(), filter_str, options=options)
		if fileName:

			# Make sure the image is a loadable file, and
			# display an error if it isn't
			valid_file = True
			if not os.path.isfile(fileName): valid_file = False
			pixmap = QPixmap()
			if not pixmap.load(fileName): valid_file = False
			if pixmap.isNull(): valid_file = False
			if not valid_file:

				all_filetypes = []
				for fmt in supported_formats:
					ext = fmt.data().decode()
					if ext.upper()=='CUR': continue
					if ext.upper()=='ICO': continue
					all_filetypes.append(f"{ext.upper()}")

				msg = QMessageBox()
				msg.setIcon(QMessageBox.Critical)
				msg.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
				msg.setText("<big><b>Invalid file type</b></big>")
				msg.setInformativeText(f"\"{os.path.basename(fileName)}\" is not a valid image file, and can't be used as a background image. Valid file types are {join_with_and(all_filetypes)}.")
				msg.setWindowTitle("Error")
				msg.setStandardButtons(QMessageBox.Ok)
				msg.exec_()
				self.selector.setFocus()
				return

			self.CUSTOM_MDI_BACKGROUND = fileName
			lt = elide_text(os.path.basename(fileName),20)
			self.backgroundLabel.setText(f"&nbsp;<b>{lt}</b>")
			self.rerender_mdi = True
			self.changed.show()
			self.boldApply()
			self.scaleMDI.setEnabled(True)
			self.centerMDI.setEnabled(True)
			self.tileMDI.setEnabled(True)
		self.selector.setFocus()

	def deleteHistory(self):
		self.do_history_delete = True
		self.save_user = True
		self.changed.show()
		self.boldApply()
		self.restart.show()
		self.selector.setFocus()

	def deleteSasl(self):
		self.do_sasl_delete = True
		self.save_user = True
		self.changed.show()
		self.boldApply()
		self.restart.show()
		self.selector.setFocus()

	def deleteConnection(self):
		self.do_script_delete = True
		self.save_user = True
		self.changed.show()
		self.boldApply()
		self.restart.show()
		self.selector.setFocus()

	def deleteLast(self):
		self.do_last_delete = True
		self.save_user = True
		self.changed.show()
		self.boldApply()
		self.restart.show()
		self.selector.setFocus()

	def deleteProfile(self):
		self.do_profile_delete = True
		self.save_user = True
		self.changed.show()
		self.boldApply()
		self.restart.show()
		self.selector.setFocus()

	def deleteColors(self):
		self.do_color_delete = True
		self.rerenderUsers = True
		self.rerender = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def deleteFilters(self):
		self.do_filter_delete = True
		self.rerender = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def deleteWidths(self):
		self.do_width_delete = True
		self.restart.show()
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def setFontDefault(self):
		fid = QFontDatabase.addApplicationFont(BUNDLED_FONT)
		for f in OTHER_BUNDLED_FONTS:
			QFontDatabase.addApplicationFont(f)
		_fontstr = QFontDatabase.applicationFontFamilies(fid)[0]
		font = QFont(_fontstr,BUNDLED_FONT_SIZE)

		f = font.toString()
		pfs = f.split(',')
		font_name = pfs[0]
		font_size = pfs[1]

		self.newfont = None
		self.default_font = True
		self.fontLabel.setText(f"&nbsp;<b>{font_name}, {font_size} pt</b>")
		self.changed.show()
		self.boldApply()
		self.restart.show()
		self.selector.setFocus()
		self.do_force_restart()

	def menuFont(self):
		font, ok = QFontDialog.getFont()
		if ok:

			self.newfont = font

			# Enforce minimum font point size
			f = self.newfont.pointSize()
			if f<config.MINIMUM_FONT_SIZE:
				self.newfont.setPointSize(config.MINIMUM_FONT_SIZE)

			f = font.toString()
			pfs = f.split(',')
			font_name = pfs[0]
			font_size = pfs[1]

			self.fontLabel.setText(f"&nbsp;<b>{font_name}, {font_size} pt</b>")
			self.changed.show()
			self.boldApply()
			self.restart.show()
		self.selector.setFocus()
		self.do_force_restart()

	def do_force_restart(self):
		enable_button = True

		if self.darkMode.isChecked(): enable_button = False
		if self.newfont!=None: enable_button = False
		if self.FONT_KERNING!=config.FONT_KERNING: enable_button = False
		if self.default_font: enable_button = False
		if self.ONLY_SET_KERNING_TO_CHAT!=config.ONLY_SET_KERNING_TO_CHAT: enable_button = False

		if enable_button:
			self.saveButton.setEnabled(True)
		else:
			self.saveButton.setEnabled(False)

	def changedSettingChatKern(self,state):

		if self.kernChat.isChecked():
			self.ONLY_SET_KERNING_TO_CHAT = True
		else:
			self.ONLY_SET_KERNING_TO_CHAT = False

		self.changed.show()
		self.boldApply()
		self.restart.show()
		self.selector.setFocus()
		self.do_force_restart()

	def setWinsize(self):
		
		x = dialog.SizeDialog(self)
		if x:
			self.subWidth = x[0]
			self.subHeight = x[1]
			self.sizeLabel.setText(f"&nbsp;Initial subwindow size: <b>{self.subWidth}x{self.subHeight}</b>")
			self.changed.show()
			self.boldApply()
		self.selector.setFocus()

	def setLogSize(self):
		self.logsize = self.logSizeBox.value()
		self.changed.show()
		self.boldApply()

	def setHistorySize(self):
		self.historysize = self.historySizeBox.value()
		self.changed.show()
		self.boldApply()

	def setUlistWidth(self):
		self.USERLIST_WIDTH_IN_CHARACTERS = self.ulistWidthBox.value()
		self.rerenderUsers = True
		self.changed.show()
		self.boldApply()

	def selEnglish(self):
		self.spellLang = "en"
		self.do_spellcheck = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def selFrench(self):
		self.spellLang = "fr"
		self.do_spellcheck = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def selRussian(self):
		self.spellLang = "ru"
		self.do_spellcheck = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def selDutch(self):
		self.spellLang = "nl"
		self.do_spellcheck = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def selItalian(self):
		self.spellLang = "it"
		self.do_spellcheck = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def selPortuguese(self):
		self.spellLang = "pt"
		self.do_spellcheck = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def selGerman(self):
		self.spellLang = "de"
		self.do_spellcheck = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def selSpanish(self):
		self.spellLang = "es"
		self.do_spellcheck = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def selCreation(self):
		self.SET_SUBWINDOW_ORDER = "creation"
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def selStacking(self):
		self.SET_SUBWINDOW_ORDER = "stacking"
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def selActivation(self):
		self.SET_SUBWINDOW_ORDER = "activation"
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedLoadLogs(self,state):
		if self.loadChanLogs.isChecked() or self.loadPrivLogs.isChecked():
			self.markLog.setEnabled(True)
			self.logSizeBox.setEnabled(True)
			self.logSizeLabel.setEnabled(True)
			self.ldsTitle.setEnabled(True)
			self.logDescription.setEnabled(True)
		else:
			self.markLog.setEnabled(False)
			self.logSizeBox.setEnabled(False)
			self.logSizeLabel.setEnabled(False)
			self.ldsTitle.setEnabled(False)
			self.logDescription.setEnabled(False)

		if not self.saveChanLogs.isChecked() and not self.loadChanLogs.isChecked() and not self.savePrivLogs.isChecked() and not self.loadPrivLogs.isChecked():
			self.alassTitle.setEnabled(False)
		else:
			self.alassTitle.setEnabled(True)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedPrivLogs(self,state):
		if self.savePrivLogs.isChecked() or self.saveChanLogs.isChecked():
			self.intermittentLog.setEnabled(True)
			self.logInterval.setEnabled(True)
		else:
			self.intermittentLog.setEnabled(False)
			self.logInterval.setEnabled(False)

		if not self.saveChanLogs.isChecked() and not self.loadChanLogs.isChecked() and not self.savePrivLogs.isChecked() and not self.loadPrivLogs.isChecked():
			self.alassTitle.setEnabled(False)
		else:
			self.alassTitle.setEnabled(True)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedChanLogs(self,state):
		if self.saveChanLogs.isChecked():
			self.topicLog.setEnabled(True)
			self.joinLog.setEnabled(True)
			self.partLog.setEnabled(True)
			self.quitLog.setEnabled(True)
			self.nickLog.setEnabled(True)
			self.noticeLog.setEnabled(True)
			self.ignoreLog.setEnabled(True)
			self.logChanDescription.setEnabled(True)
			self.cliTitle.setEnabled(True)
		else:
			self.topicLog.setEnabled(False)
			self.joinLog.setEnabled(False)
			self.partLog.setEnabled(False)
			self.quitLog.setEnabled(False)
			self.nickLog.setEnabled(False)
			self.noticeLog.setEnabled(False)
			self.ignoreLog.setEnabled(False)
			self.logChanDescription.setEnabled(False)
			self.cliTitle.setEnabled(False)

		if self.savePrivLogs.isChecked() or self.saveChanLogs.isChecked():
			self.intermittentLog.setEnabled(True)
			self.logInterval.setEnabled(True)
		else:
			self.intermittentLog.setEnabled(False)
			self.logInterval.setEnabled(False)

		if not self.saveChanLogs.isChecked() and not self.loadChanLogs.isChecked() and not self.savePrivLogs.isChecked() and not self.loadPrivLogs.isChecked():
			self.alassTitle.setEnabled(False)
		else:
			self.alassTitle.setEnabled(True)

		if not config.ENABLE_IGNORE: self.ignoreLog.setEnabled(False)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingContext(self,state):
		if self.showUserlists.isChecked():
			if self.ulistContext.isChecked():
				self.elideAway.setEnabled(True)
				self.elideHostmask.setEnabled(True)
				self.statusMenus.setEnabled(True)
			else:
				self.elideAway.setEnabled(False)
				self.elideHostmask.setEnabled(False)
				self.statusMenus.setEnabled(False)
		else:
			self.elideAway.setEnabled(False)
			self.elideHostmask.setEnabled(False)
			self.statusMenus.setEnabled(False)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSetting(self,state):
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingList(self,state):
		if self.requestList.isChecked():
			self.showList.setEnabled(True)
		else:
			self.showList.setEnabled(False)
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedClear(self,state):

		if self.pluginClear.isChecked():
			self.reloadInit.setEnabled(True)
		else:
			self.reloadInit.setEnabled(False)

		if not self.plugInit.isChecked():
			self.reloadInit.setEnabled(False)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingPlugin(self,state):
		if self.enablePlugins.isChecked():
			self.plugInit.setEnabled(True)
			self.plugMessage.setEnabled(True)
			self.plugNotice.setEnabled(True)
			self.plugAction.setEnabled(True)
			self.plugLeft.setEnabled(True)
			self.plugJoined.setEnabled(True)
			self.plugPart.setEnabled(True)
			self.plugJoin.setEnabled(True)
			self.plugKick.setEnabled(True)
			self.plugKicked.setEnabled(True)
			self.plugMode.setEnabled(True)
			self.plugUnmode.setEnabled(True)
			self.plugTick.setEnabled(True)
			self.plugQuit.setEnabled(True)
			self.plugIn.setEnabled(True)
			self.plugOut.setEnabled(True)
			self.plugAway.setEnabled(True)
			self.plugBack.setEnabled(True)
			self.plugActivate.setEnabled(True)
			self.plugInvite.setEnabled(True)
			self.plugRename.setEnabled(True)
			self.plugTopic.setEnabled(True)
			self.plugConnected.setEnabled(True)
			self.plugConnecting.setEnabled(True)
			self.plugLost.setEnabled(True)
			self.plugCtick.setEnabled(True)
			self.plugNick.setEnabled(True)
			self.plugDisconnect.setEnabled(True)
			self.plugMotd.setEnabled(True)
			self.plugEditor.setEnabled(True)
			self.plugServer.setEnabled(True)
			self.plugSubwindow.setEnabled(True)
			self.plugClose.setEnabled(True)
			self.plugMe.setEnabled(True)
			self.plugError.setEnabled(True)
			self.pluginOverwrite.setEnabled(True)
			self.pluginCall.setEnabled(True)
			self.pluginOverwrite.setEnabled(True)
			self.pluginScripts.setEnabled(True)
			self.plugSupport.setEnabled(True)
			self.pluginIson.setEnabled(True)
			self.pluginMsg.setEnabled(True)
			self.reloadInit.setEnabled(True)
			self.pluginClear.setEnabled(True)
			self.uninstallReload.setEnabled(True)
			self.pluginUninstall.setEnabled(True)
			self.plugUnload.setEnabled(True)
			self.showConsole.setEnabled(True)
			self.plugUptime.setEnabled(True)
			self.plugPause.setEnabled(True)
			self.plugUnpause.setEnabled(True)
			self.plugNak.setEnabled(True)
			self.plugAck.setEnabled(True)
			self.plugCtcp.setEnabled(True)
			self.plugInput.setEnabled(True)
			self.eventDescription.setEnabled(True)
			self.pleTitle.setEnabled(True)
			self.sortPlugins.setEnabled(True)
			if self.enableAutocomplete.isChecked():
				self.autocompleteMethods.setEnabled(True)
			else:
				self.autocompleteMethods.setEnabled(False)
			if not self.pluginClear.isChecked():
				self.reloadInit.setEnabled(False)
			if not self.plugInit.isChecked():
				self.reloadInit.setEnabled(False)
		else:
			self.plugInit.setEnabled(False)
			self.plugMessage.setEnabled(False)
			self.plugNotice.setEnabled(False)
			self.plugAction.setEnabled(False)
			self.plugLeft.setEnabled(False)
			self.plugJoined.setEnabled(False)
			self.plugPart.setEnabled(False)
			self.plugJoin.setEnabled(False)
			self.plugKick.setEnabled(False)
			self.plugKicked.setEnabled(False)
			self.plugMode.setEnabled(False)
			self.plugUnmode.setEnabled(False)
			self.plugTick.setEnabled(False)
			self.plugQuit.setEnabled(False)
			self.plugIn.setEnabled(False)
			self.plugOut.setEnabled(False)
			self.plugAway.setEnabled(False)
			self.plugBack.setEnabled(False)
			self.plugActivate.setEnabled(False)
			self.plugInvite.setEnabled(False)
			self.plugRename.setEnabled(False)
			self.plugTopic.setEnabled(False)
			self.plugConnected.setEnabled(False)
			self.plugConnecting.setEnabled(False)
			self.plugLost.setEnabled(False)
			self.plugCtick.setEnabled(False)
			self.plugNick.setEnabled(False)
			self.plugDisconnect.setEnabled(False)
			self.plugMotd.setEnabled(False)
			self.plugEditor.setEnabled(False)
			self.plugServer.setEnabled(False)
			self.plugSubwindow.setEnabled(False)
			self.plugClose.setEnabled(False)
			self.plugMe.setEnabled(False)
			self.plugError.setEnabled(False)
			self.pluginOverwrite.setEnabled(False)
			self.autocompleteMethods.setEnabled(False)
			self.pluginCall.setEnabled(False)
			self.pluginOverwrite.setEnabled(False)
			self.pluginScripts.setEnabled(False)
			self.plugSupport.setEnabled(False)
			self.pluginIson.setEnabled(False)
			self.pluginMsg.setEnabled(False)
			self.reloadInit.setEnabled(False)
			self.pluginClear.setEnabled(False)
			self.uninstallReload.setEnabled(False)
			self.pluginUninstall.setEnabled(False)
			self.plugUnload.setEnabled(False)
			self.showConsole.setEnabled(False)
			self.plugUptime.setEnabled(False)
			self.plugPause.setEnabled(False)
			self.plugUnpause.setEnabled(False)
			self.plugNak.setEnabled(False)
			self.plugAck.setEnabled(False)
			self.plugCtcp.setEnabled(False)
			self.plugInput.setEnabled(False)
			self.eventDescription.setEnabled(False)
			self.pleTitle.setEnabled(False)
			self.sortPlugins.setEnabled(False)

		self.managerTop.setEnabled(True)
		self.managerTop2.setEnabled(True)
		if not self.enableHotkeys.isChecked():
			if not self.enableIgnore.isChecked():
				if not self.enablePlugins.isChecked():
					self.managerTop.setEnabled(False)
					self.managerTop2.setEnabled(False)

		self.changed.show()
		if self.enablePlugins.isChecked() != config.ENABLE_PLUGINS: self.restart.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingEditor(self,state):
		self.managerTop.setEnabled(True)
		self.managerTop2.setEnabled(True)
		if not self.enableHotkeys.isChecked():
			if not self.enableIgnore.isChecked():
				if not self.enablePlugins.isChecked():
					self.managerTop.setEnabled(False)
					self.managerTop2.setEnabled(False)

		self.syntax_did_change = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingEditorRerender(self,state):
		if self.highlightWords.isChecked():
			self.highlightBold.setEnabled(True)
			self.highStyle.setEnabled(True)
			self.highlightItalic.setEnabled(True)
			self.highlightUnderline.setEnabled(True)
		else:
			self.highlightBold.setEnabled(False)
			self.highStyle.setEnabled(False)
			self.highlightItalic.setEnabled(False)
			self.highlightUnderline.setEnabled(False)
		self.syntax_did_change = True
		self.rerender = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingEditorIf(self,state):
		if self.enableIf.isChecked():
			self.syntaxop.setEnabled(True)
		else:
			self.syntaxop.setEnabled(False)

		self.syntax_did_change = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingEditorConfig(self,state):
		if self.enableConfig.isChecked():
			self.autocompleteSettings.setEnabled(True)
		else:
			self.autocompleteSettings.setEnabled(False)
		if self.enableUser.isChecked():
			self.autocompleteUser.setEnabled(True)
		else:
			self.autocompleteUser.setEnabled(False)

		self.syntax_did_change = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingOutgoing(self):
		if self.createWindowOut.isChecked():
			self.writeMessageOut.setEnabled(False)
		else:
			self.writeMessageOut.setEnabled(True)
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingFlood(self):
		if self.floodProtection.isChecked():
			self.maxChatLabel.setEnabled(True)
			self.maxChat.setEnabled(True)
			self.maxChatLabelSpec.setEnabled(True)
		else:
			self.maxChatLabel.setEnabled(False)
			self.maxChat.setEnabled(False)
			self.maxChatLabelSpec.setEnabled(False)
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedAutoAway(self,state):
		if self.autoAway.isChecked():
			self.autoawayInterval.setEnabled(True)
			self.typeCancelInput.setEnabled(True)
			self.windowCancelAway.setEnabled(True)
			self.appCancelAway.setEnabled(True)
			self.autoawayInterval.setEnabled(True)
		else:
			self.autoawayInterval.setEnabled(False)
			self.typeCancelInput.setEnabled(False)
			self.windowCancelAway.setEnabled(False)
			self.appCancelAway.setEnabled(False)
			self.autoawayInterval.setEnabled(False)
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedAutocomplete(self,state):
		if self.enableAutocomplete.isChecked():
			self.autocompleteCommands.setEnabled(True)
			self.autocompleteNicks.setEnabled(True)
			self.autocompleteChans.setEnabled(True)
			self.autocompleteServers.setEnabled(True)
			self.autocompleteAllVis.setEnabled(True)
			self.autocompleteMe.setEnabled(True)
			self.visibleDescription.setEnabled(True)
			self.acnTitle.setEnabled(True)
			self.acefTitle.setEnabled(True)
			if self.enableEmojis.isChecked() or self.enableAscii.isChecked():
				self.autocompleteEmojis.setEnabled(True)
			else:
				self.autocompleteEmojis.setEnabled(False)
			if self.enableAlias.isChecked():
				self.autocompleteAlias.setEnabled(True)
			else:
				self.autocompleteAlias.setEnabled(False)
			self.autocompleteScripts.setEnabled(True)
			self.autocompleteSettings.setEnabled(True)
			self.autocompleteUser.setEnabled(True)
			self.autocompleteMacro.setEnabled(True)
			if self.enablePlugins.isChecked():
				self.autocompleteMethods.setEnabled(True)
			else:
				self.autocompleteMethods.setEnabled(False)
		else:
			self.autocompleteCommands.setEnabled(False)
			self.autocompleteNicks.setEnabled(False)
			self.autocompleteChans.setEnabled(False)
			self.autocompleteEmojis.setEnabled(False)
			self.autocompleteAlias.setEnabled(False)
			self.autocompleteScripts.setEnabled(False)
			self.autocompleteSettings.setEnabled(False)
			self.autocompleteUser.setEnabled(False)
			self.autocompleteMacro.setEnabled(False)
			self.autocompleteMethods.setEnabled(False)
			self.autocompleteServers.setEnabled(False)
			self.autocompleteAllVis.setEnabled(False)
			self.autocompleteMe.setEnabled(False)
			self.visibleDescription.setEnabled(False)
			self.acnTitle.setEnabled(False)
			self.acefTitle.setEnabled(False)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedHistory(self,state):
		if self.enableHistory.isChecked():
			self.historySizeBox.setEnabled(True)
			self.historySizeLabel.setEnabled(True)
		else:
			self.historySizeBox.setEnabled(False)
			self.historySizeLabel.setEnabled(False)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingAdvancedSymbol(self,state):
		self.changed_advanced_setting = True
		self.syntax_did_change = True
		self.changed.show()
		self.restart.show()
		self.boldApply()

	def changedSettingAdvanced(self,state):
		self.changed_advanced_setting = True
		self.changed.show()
		self.restart.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingAdvancedRerender(self,state):
		self.changed_advanced_setting = True
		self.rerender = True
		self.changed.show()
		self.restart.show()
		self.boldApply()
		self.selector.setFocus()

	def changedAlias(self,state):
		if self.enableAlias.isChecked():
			self.autocompleteAlias.setEnabled(True)
			self.interpolateAlias.setEnabled(True)
			self.syntaxalias.setEnabled(True)
			self.autoAliasAway.setEnabled(True)
			self.autoAliasQuit.setEnabled(True)
			self.enableBuiltin.setEnabled(True)
			if self.enableScripts.isChecked():
				self.enableReadWrite.setEnabled(True)
			else:
				self.enableReadWrite.setEnabled(False)
		else:
			self.autocompleteAlias.setEnabled(False)
			self.interpolateAlias.setEnabled(False)
			self.syntaxalias.setEnabled(False)
			self.autoAliasAway.setEnabled(False)
			self.autoAliasQuit.setEnabled(False)
			self.enableBuiltin.setEnabled(False)
			self.enableReadWrite.setEnabled(False)
		self.changed.show()
		self.syntax_did_change = True
		self.boldApply()
		self.selector.setFocus()

	def changedScripting(self,state):
		if self.enableScripts.isChecked():
			self.showErrors.setEnabled(True)
			self.restrictError.setEnabled(True)
			self.haltError.setEnabled(True)
			self.enableInsert.setEnabled(True)
			self.requireArgs.setEnabled(True)
			self.promptScript.setEnabled(True)
			self.enableGoto.setEnabled(True)
			self.enableIf.setEnabled(True)
			self.syntaxop.setEnabled(True)
			self.syntaxscript.setEnabled(True)
			self.enableWait.setEnabled(True)
			self.executeGlobal.setEnabled(True)
			self.exeChannel.setEnabled(True)
			if self.enableAlias.isChecked():
				self.enableReadWrite.setEnabled(True)
			else:
				self.enableReadWrite.setEnabled(False)
		else:
			self.showErrors.setEnabled(False)
			self.restrictError.setEnabled(False)
			self.haltError.setEnabled(False)
			self.enableInsert.setEnabled(False)
			self.requireArgs.setEnabled(False)
			self.promptScript.setEnabled(False)
			self.enableGoto.setEnabled(False)
			self.enableIf.setEnabled(False)
			self.syntaxop.setEnabled(False)
			self.syntaxscript.setEnabled(False)
			self.enableWait.setEnabled(False)
			self.enableReadWrite.setEnabled(False)
			self.executeGlobal.setEnabled(False)
			self.exeChannel.setEnabled(False)
		self.changed.show()
		self.do_scripting = True
		self.boldApply()
		self.selector.setFocus()

	def changedInterpolate(self,state):
		if self.interpolateAlias.isChecked():
			self.autocompleteAlias.setEnabled(True)
			self.autoAliasAway.setEnabled(True)
			self.autoAliasQuit.setEnabled(True)
		else:
			self.autocompleteAlias.setEnabled(False)
			self.autoAliasAway.setEnabled(False)
			self.autoAliasQuit.setEnabled(False)
		self.syntax_did_change = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def settingForceRestart(self,state):
		self.restart.show()
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()
		self.do_force_restart()

	def swapUserlistSetting(self,state):
		self.changed.show()
		self.boldApply()
		self.swapUserlists = True
		self.selector.setFocus()

	def changedSettingIgnore(self,state):

		self.managerTop.setEnabled(True)
		self.managerTop2.setEnabled(True)
		if not self.enableHotkeys.isChecked():
			if not self.enableIgnore.isChecked():
				if not self.enablePlugins.isChecked():
					self.managerTop.setEnabled(False)
					self.managerTop2.setEnabled(False)

		if self.enableIgnore.isChecked():
			self.ignoreUserlist.setEnabled(True)
			self.ignoreCreateWindow.setEnabled(True)
			self.ignoreLog.setEnabled(True)
		else:
			self.ignoreUserlist.setEnabled(False)
			self.ignoreCreateWindow.setEnabled(False)
			self.ignoreLog.setEnabled(False)

		self.changed.show()
		self.boldApply()
		self.rerender = True
		self.rerenderUsers = True
		self.syntax_did_change = True
		self.selector.setFocus()

	def changedSettingRerender(self,state):
		self.changed.show()
		self.boldApply()
		self.rerender = True
		self.selector.setFocus()

	def changedSettingRerenderTimestamp(self,state):
		self.changed.show()
		self.boldApply()
		self.rerender = True
		self.do_timestamp = True
		self.selector.setFocus()

	def changedSettingRerenderHighlight(self,state):
		if self.highlightNick.isChecked():
			self.autoRerender.setEnabled(True)
			self.nickLengthHighlight.setEnabled(True)
		else:
			self.autoRerender.setEnabled(False)
			self.nickLengthHighlight.setEnabled(False)
		self.changed.show()
		self.boldApply()
		self.rerender = True
		self.syntax_did_change = True
		self.selector.setFocus()

	def changedSettingRerenderUserlists(self,state):
		self.changed.show()
		self.boldApply()
		self.rerenderUsers = True
		self.selector.setFocus()

	def changedSettingRerenderUserlistsColor(self,state):
		self.changed.show()
		self.boldApply()
		self.rerenderUsers = True
		self.syntax_did_change = True
		self.selector.setFocus()

	def changedSettingRerenderUserlistsPlain(self,state):

		if self.plainUserLists.isChecked():
			self.styleBots.setEnabled(False)
			self.showPlaintextColors.setEnabled(True)

		else:
			self.styleBots.setEnabled(True)
			self.showPlaintextColors.setEnabled(False)

		self.changed.show()
		self.boldApply()
		self.rerenderUsers = True
		self.selector.setFocus()

	def changedSettingRerenderNick(self,state):
		self.changed.show()
		self.boldApply()
		self.rerenderNick = True
		self.selector.setFocus()

	def changedSettingRerenderNickAway(self,state):
		if self.showAwayNick.isChecked() and (self.showInfo.isChecked() or self.displayServNicks.isChecked()):
			self.showNickItalics.setEnabled(True)
			self.showAwayTooltip.setEnabled(True)
		else:
			self.showNickItalics.setEnabled(False)
			self.showAwayTooltip.setEnabled(False)
		self.changed.show()
		self.boldApply()
		self.rerenderNick = True
		self.selector.setFocus()

	def changedSettingRerenderNickShow(self,state):
		if self.showInfo.isChecked() or self.displayServNicks.isChecked():
			self.showAwayNick.setEnabled(True)
			self.enableNickClick.setEnabled(True)
			self.showUsermodes.setEnabled(True)
			if self.showAwayNick.isChecked():
				self.showNickItalics.setEnabled(True)
				self.showAwayTooltip.setEnabled(True)
			else:
				self.showNickItalics.setEnabled(False)
				self.showAwayTooltip.setEnabled(False)
			self.nnDisplayDesc.hide()
		else:
			self.showUsermodes.setEnabled(False)
			self.enableNickClick.setEnabled(False)
			self.showAwayNick.setEnabled(False)
			self.showNickItalics.setEnabled(False)
			self.showAwayTooltip.setEnabled(False)
			self.nnDisplayDesc.show()
		self.changed.show()
		self.boldApply()
		self.rerenderNick = True
		self.selector.setFocus()

	def changedSettingRerenderPad(self,state):
		self.changed.show()
		self.boldApply()
		self.rerender = True
		self.selector.setFocus()

	def changedSettingScrollbar(self,state):
		self.changed.show()
		self.boldApply()
		self.do_scrollbar = True
		self.selector.setFocus()

	def changedSettingInputMenu(self,state):
		self.changed.show()
		self.boldApply()
		self.do_input_menu = True
		self.selector.setFocus()

	def updatePadLength(self,state):
		self.nicknamePadLength = self.padLength.value()
		self.changed.show()
		self.boldApply()
		self.rerender = True

	def changedSettingHostmask(self,state):
		if self.autoHostmasks.isChecked() or self.autoBots.isChecked():
			self.fetchFreqLabel.setEnabled(True)
			self.fetchFreq.setEnabled(True)
			self.fetchFreqLabelSpec.setEnabled(True)
			self.accelFetch.setEnabled(True)
			self.fetchAccel.setEnabled(True)
			self.fetchAccelLabelSpec.setEnabled(True)
		else:
			self.fetchFreqLabel.setEnabled(False)
			self.fetchFreq.setEnabled(False)
			self.fetchFreqLabelSpec.setEnabled(False)
			self.accelFetch.setEnabled(False)
			self.fetchAccel.setEnabled(False)
			self.fetchAccelLabelSpec.setEnabled(False)
		self.changed.show()
		self.boldApply()
		self.rerender = True
		self.selector.setFocus()

	def updateFreq(self,state):
		self.USER_DATA_FETCH_FREQUENCY = self.fetchFreq.value()
		self.changed.show()
		self.boldApply()
		self.rerender = True

	def updateAccel(self,state):
		self.ACCELERATE_SERVER_FETCH_TRIGGER = self.fetchAccel.value()
		self.changed.show()
		self.boldApply()
		self.rerender = True

	def updateDelay(self,state):
		self.RECONNECTION_DELAY = self.delayTime.value()
		self.changed.show()
		self.boldApply()
		self.rerender = True

	def updateLogLimit(self,state):
		self.MAX_LOG_DISPLAY_SIZE = self.logViewLimit.value()
		self.changed.show()
		self.boldApply()

	def updateDistance(self,state):
		self.SUBWINDOW_SNAP_DISTANCE = self.snapDistance.value()
		self.changed.show()
		self.boldApply()

	def updateNickHighlightLength(self,state):
		self.MINIMUM_NICK_LENGTH_FOR_HIGHLIGHTING = self.nickLengthHighlight.value()
		self.changed.show()
		self.boldApply()

	def updateConnectionTimeout(self,state):
		self.CONNECTION_TIMEOUT = self.timeoutLength.value()
		self.changed.show()
		self.boldApply()

	def updateBlinkRate(self,state):
		self.CURSOR_BLINK_RATE = self.blinkRate.value()
		self.changed.show()
		self.boldApply()

	def updateinputCursor(self,state):
		self.INPUT_CURSOR_WIDTH = self.inputCursor.value()
		self.changed.show()
		self.boldApply()
		self.rerender = True

	def updateMaxChat(self,state):
		self.changed_advanced_setting = True
		self.IRC_MAX_PAYLOAD_LENGTH = self.maxChat.value()
		self.changed.show()
		self.boldApply()
		self.rerender = True

	def updateHeartbeat(self,state):
		self.heartbeat = self.heartbeatLength.value()
		self.changed.show()
		self.boldApply()

	def changeTimestamp(self,state):
		if self.showTimestamps.isChecked():
			self.timestamp24hour.setEnabled(True)
			self.timestampSeconds.setEnabled(True)
		else:
			self.timestamp24hour.setEnabled(False)
			self.timestampSeconds.setEnabled(False)

		self.changed.show()
		self.boldApply()
		self.rerenderNick = True
		self.do_timestamp = True
		self.selector.setFocus()
		
	def changeEmojiAuto(self,state):
		if self.autoEmojiAway.isChecked():
			self.autocompleteEmojisInAway = True
		else:
			self.autocompleteEmojisInAway = False

		self.changed.show()
		self.boldApply()
		self.awayMsg.setFocus()

	def changeEmojiQuit(self,state):
		if self.autoEmojiQuit.isChecked():
			self.autocompleteEmojisInQuit = True
		else:
			self.autocompleteEmojisInQuit = False

		self.changed.show()
		self.boldApply()
		self.awayMsg.setFocus()

	def changedMenuOption(self,state):
		self.changed.show()
		self.boldApply()
		self.windowbar_change = True
		self.selector.setFocus()

	def changeUser(self,state):
		self.user_changed = True
		self.save_user = True
		self.changed.show()
		self.boldApply()

	def changeUserInfor(self,state):
		self.user_changed = True
		self.save_user = True
		self.userinfo_changed = True
		self.changed.show()
		self.boldApply()

	def setAwayMsg(self):

		self.default_away = self.awayMsg.text()

		self.changed.show()
		self.boldApply()

	def setQuitMsg(self):
		
		self.default_quit_part = self.partMsg.text()

		self.changed.show()
		self.boldApply()

	def underlineChanged(self,data):
		name = data[0]
		if name=="underline":
			color = data[1]
			self.SPELLCHECK_UNDERLINE_COLOR = color
			self.changed.show()
			self.boldApply()
			self.selector.setFocus()

	def syntaxChanged(self,data):
		name = data[0]
		
		if name=="comment":
			color = data[1][0]
			style = data[1][1]
			self.SYNTAX_COMMENT_COLOR = color
			self.SYNTAX_COMMENT_STYLE = style
			self.changed.show()
			self.boldApply()
		elif name=="command":
			color = data[1][0]
			style = data[1][1]
			self.SYNTAX_COMMAND_COLOR = color
			self.SYNTAX_COMMAND_STYLE = style
			self.changed.show()
			self.boldApply()
		elif name=="channel":
			color = data[1][0]
			style = data[1][1]
			self.SYNTAX_CHANNEL_COLOR = color
			self.SYNTAX_CHANNEL_STYLE = style
			self.changed.show()
			self.boldApply()
		elif name=="alias":
			color = data[1][0]
			style = data[1][1]
			self.SYNTAX_ALIAS_COLOR = color
			self.SYNTAX_ALIAS_STYLE = style
			self.changed.show()
			self.boldApply()
		elif name=="fore":
			color = data[1]
			self.SYNTAX_FOREGROUND = color
			self.changed.show()
			self.boldApply()
		elif name=="back":
			color = data[1]
			self.SYNTAX_BACKGROUND = color
			self.changed.show()
			self.boldApply()
		elif name=="nick":
			color = data[1][0]
			style = data[1][1]
			self.SYNTAX_NICKNAME_COLOR = color
			self.SYNTAX_NICKNAME_STYLE = style
			self.changed.show()
			self.boldApply()
		elif name=="emoji":
			color = data[1][0]
			style = data[1][1]
			self.SYNTAX_EMOJI_COLOR = color
			self.SYNTAX_EMOJI_STYLE = style
			self.changed.show()
			self.boldApply()
		elif name=="script":
			color = data[1][0]
			style = data[1][1]
			self.SYNTAX_SCRIPT_COLOR = color
			self.SYNTAX_SCRIPT_STYLE = style
			self.changed.show()
			self.boldApply()
		elif name=="operator":
			color = data[1][0]
			style = data[1][1]
			self.SYNTAX_OPERATOR_COLOR = color
			self.SYNTAX_OPERATOR_STYLE = style
			self.changed.show()
			self.boldApply()
		
		self.syntax_did_change = True
		self.selector.setFocus()

	def changedNotifications(self,state):
		if not self.audioNotifications.isChecked():
			self.notifyDisco.setEnabled(False)
			self.notifyNickname.setEnabled(False)
			self.notifyPrivate.setEnabled(False)
			self.notifyNotice.setEnabled(False)
			self.notifyKick.setEnabled(False)
			self.notifyInvite.setEnabled(False)
			self.notifyMode.setEnabled(False)
			self.soundLabel.setEnabled(False)
			self.soundButton.setEnabled(False)
			self.playButton.setEnabled(False)
			self.soundDefaultButton.setEnabled(False)
			self.notifDescription.setEnabled(False)
			self.anneTitle.setEnabled(False)
		else:
			self.notifyDisco.setEnabled(True)
			self.notifyNickname.setEnabled(True)
			self.notifyPrivate.setEnabled(True)
			self.notifyNotice.setEnabled(True)
			self.notifyKick.setEnabled(True)
			self.notifyInvite.setEnabled(True)
			self.notifyMode.setEnabled(True)
			self.soundLabel.setEnabled(True)
			self.soundButton.setEnabled(True)
			self.playButton.setEnabled(True)
			self.soundDefaultButton.setEnabled(True)
			self.notifDescription.setEnabled(True)
			self.anneTitle.setEnabled(True)
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSystrayMin(self,state):
		if self.showSystray.isChecked():
			self.showSystrayMenu.setEnabled(True)
			if self.showSystrayMenu.isChecked():
				self.stmConnections.setEnabled(True)
				self.stmNick.setEnabled(True)
				self.stmJoin.setEnabled(True)
				self.stmAway.setEnabled(True)
				self.stmiTitle.setEnabled(True)
				if not self.stmConnections.isChecked():
					self.stmNick.setEnabled(False)
					self.stmJoin.setEnabled(False)
					self.stmAway.setEnabled(False)
				else:
					self.stmNick.setEnabled(True)
					self.stmJoin.setEnabled(True)
					self.stmAway.setEnabled(True)
			else:
				self.stmConnections.setEnabled(False)
				self.stmNick.setEnabled(False)
				self.stmJoin.setEnabled(False)
				self.stmAway.setEnabled(False)
				self.stmiTitle.setEnabled(False)
			self.minSystray.setEnabled(True)
			if self.minSystray.isChecked():
				self.systrayNotify.setEnabled(True)
				self.systrayNotify2.setEnabled(True)
				self.listSystray.setEnabled(True)
				self.systrayDisconnect.setEnabled(True)
				self.systrayNickname.setEnabled(True)
				self.systrayPrivate.setEnabled(True)
				self.systrayKick.setEnabled(True)
				self.systrayInvite.setEnabled(True)
				self.systrayNotice.setEnabled(True)
				self.systrayMode.setEnabled(True)
				self.systrayMinOnClose.setEnabled(True)
				self.systrayMinOnClose2.setEnabled(True)
				self.setFlashInterval.setEnabled(True)
				self.flashInterval.setEnabled(True)
				self.doubleclickRestore.setEnabled(True)
				self.systrayChannel.setEnabled(True)
				self.sysNotificationDescription.setEnabled(True)
				self.stneTitle.setEnabled(True)
				self.stnsTitle.setEnabled(True)
			else:
				self.systrayNotify.setEnabled(False)
				self.systrayNotify2.setEnabled(False)
				self.listSystray.setEnabled(False)
				self.systrayDisconnect.setEnabled(False)
				self.systrayNickname.setEnabled(False)
				self.systrayPrivate.setEnabled(False)
				self.systrayKick.setEnabled(False)
				self.systrayInvite.setEnabled(False)
				self.systrayNotice.setEnabled(False)
				self.systrayMode.setEnabled(False)
				self.systrayMinOnClose.setEnabled(False)
				self.systrayMinOnClose2.setEnabled(False)
				self.setFlashInterval.setEnabled(False)
				self.flashInterval.setEnabled(False)
				self.doubleclickRestore.setEnabled(False)
				self.systrayChannel.setEnabled(False)
				self.sysNotificationDescription.setEnabled(False)
				self.stneTitle.setEnabled(False)
				self.stnsTitle.setEnabled(False)
		else:
			self.showSystrayMenu.setEnabled(False)
			self.minSystray.setEnabled(False)
			self.systrayNotify.setEnabled(False)
			self.systrayNotify2.setEnabled(False)
			self.listSystray.setEnabled(False)
			self.systrayDisconnect.setEnabled(False)
			self.systrayNickname.setEnabled(False)
			self.systrayPrivate.setEnabled(False)
			self.systrayKick.setEnabled(False)
			self.systrayInvite.setEnabled(False)
			self.systrayNotice.setEnabled(False)
			self.systrayMode.setEnabled(False)
			self.systrayMinOnClose.setEnabled(False)
			self.systrayMinOnClose2.setEnabled(False)
			self.setFlashInterval.setEnabled(False)
			self.flashInterval.setEnabled(False)
			self.doubleclickRestore.setEnabled(False)
			self.stmConnections.setEnabled(False)
			self.stmNick.setEnabled(False)
			self.stmJoin.setEnabled(False)
			self.stmAway.setEnabled(False)
			self.systrayChannel.setEnabled(False)
			self.sysNotificationDescription.setEnabled(False)
			self.stneTitle.setEnabled(False)
			self.stnsTitle.setEnabled(False)
			self.stmiTitle.setEnabled(False)
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()
		self.do_systray = True

	def changedSettingConnections(self,state):
		if not self.stmConnections.isChecked():
			self.stmNick.setEnabled(False)
			self.stmJoin.setEnabled(False)
			self.stmAway.setEnabled(False)
		else:
			self.stmNick.setEnabled(True)
			self.stmJoin.setEnabled(True)
			self.stmAway.setEnabled(True)
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def changedSettingServNicks(self,state):
		self.do_server_nicks = True
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def changedSystrayNotification(self,state):
		if self.systrayNotify.isChecked():
			self.listSystray.setEnabled(True)
			self.systrayDisconnect.setEnabled(True)
			self.systrayNickname.setEnabled(True)
			self.systrayPrivate.setEnabled(True)
			self.systrayKick.setEnabled(True)
			self.systrayInvite.setEnabled(True)
			self.systrayNotice.setEnabled(True)
			self.systrayMode.setEnabled(True)
			self.setFlashInterval.setEnabled(True)
			self.flashInterval.setEnabled(True)
			self.systrayChannel.setEnabled(True)
			self.sysNotificationDescription.setEnabled(True)
			self.stneTitle.setEnabled(True)
			self.stnsTitle.setEnabled(True)
		else:
			self.listSystray.setEnabled(False)
			self.systrayDisconnect.setEnabled(False)
			self.systrayNickname.setEnabled(False)
			self.systrayPrivate.setEnabled(False)
			self.systrayKick.setEnabled(False)
			self.systrayInvite.setEnabled(False)
			self.systrayNotice.setEnabled(False)
			self.systrayMode.setEnabled(False)
			self.setFlashInterval.setEnabled(False)
			self.flashInterval.setEnabled(False)
			self.systrayChannel.setEnabled(False)
			self.sysNotificationDescription.setEnabled(False)
			self.stneTitle.setEnabled(False)
			self.stnsTitle.setEnabled(False)
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()
		self.do_systray = True

	def changedMenubarSetting(self,state):
		if self.menubar.isChecked():
			self.menubarFloat.setEnabled(True)
			self.menubarJustify.setEnabled(True)
			self.menubarMenu.setEnabled(True)
			self.alignLabel.setEnabled(True)
			self.menubarTop.setEnabled(True)
			self.menubarBold.setEnabled(True)
		else:
			self.menubarFloat.setEnabled(False)
			self.menubarJustify.setEnabled(False)
			self.menubarMenu.setEnabled(False)
			self.alignLabel.setEnabled(False)
			self.menubarTop.setEnabled(False)
			self.menubarBold.setEnabled(False)
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def changedEmoji(self,state):
		if self.enableEmojis.isChecked() or self.enableAscii.isChecked():
			self.autocompleteEmojis.setEnabled(True)
			self.syntaxemoji.setEnabled(True)
			self.autoEmojiAway.setEnabled(True)
			self.autoEmojiQuit.setEnabled(True)
		else:
			self.autocompleteEmojis.setEnabled(False)
			self.syntaxemoji.setEnabled(False)
			self.autoEmojiAway.setEnabled(False)
			self.autoEmojiQuit.setEnabled(False)

		self.do_input_menu = True
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def clickedAdvanced(self,state):
		if self.advancedEnable.isChecked():
			self.logEverything.setEnabled(True)
			self.writeConsole.setEnabled(True)
			self.writeFile.setEnabled(True)
			self.writeFile2.setEnabled(True)
			self.errorConsole.setEnabled(True)
			self.prevIllegal.setEnabled(True)
			self.prevChannel.setEnabled(True)
			self.presSpaces.setEnabled(True)
			self.decodingTypeLabel.setEnabled(True)
			self.decType.setEnabled(True)
			self.fallbackTypeLabel.setEnabled(True)
			self.fallType.setEnabled(True)
			self.codecDescription.setEnabled(True)
			self.ioDescription.setEnabled(True)
		else:
			self.logEverything.setEnabled(False)
			self.writeConsole.setEnabled(False)
			self.writeFile.setEnabled(False)
			self.writeFile2.setEnabled(False)
			self.errorConsole.setEnabled(False)
			self.prevIllegal.setEnabled(False)
			self.prevChannel.setEnabled(False)
			self.presSpaces.setEnabled(False)
			self.decodingTypeLabel.setEnabled(False)
			self.decType.setEnabled(False)
			self.fallbackTypeLabel.setEnabled(False)
			self.fallType.setEnabled(False)
			self.codecDescription.setEnabled(False)
			self.ioDescription.setEnabled(False)

			index = self.decType.findText(config.DECODING_TYPE)
			if index != -1:
				self.decType.setCurrentIndex(index)

			index = self.fallType.findText(config.FALLBACK_DECODING_TYPE)
			if index != -1:
				self.fallType.setCurrentIndex(index)

			if config.PRESERVE_SPACING_FOR_DISPLAY:
				self.presSpaces.setChecked(True)
			else:
				self.presSpaces.setChecked(False)

			if config.PREVENT_ILLEGAL_CHANNELS:
				self.prevChannel.setChecked(True)
			else:
				self.prevChannel.setChecked(False)

			if config.PREVENT_ILLEGAL_NICKNAMES:
				self.prevIllegal.setChecked(True)
			else:
				self.prevIllegal.setChecked(False)

			if config.PRINT_SCRIPT_ERRORS_TO_STDOUT:
				self.errorConsole.setChecked(True)
			else:
				self.errorConsole.setChecked(False)

			if config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE: 
				self.logEverything.setChecked(True)
			else:
				self.logEverything.setChecked(False)

			if config.WRITE_INPUT_AND_OUTPUT_TO_CONSOLE:
				self.writeConsole.setChecked(True)
			else:
				self.writeConsole.setChecked(False)

			if config.WRITE_INPUT_AND_OUTPUT_TO_FILE:
				self.writeFile.setChecked(True)
			else:
				self.writeFile.setChecked(False)

		self.selector.setFocus()

	def prependChange(self,i):
		self.system_prepend = self.sysPrepend.itemText(i)

		if self.system_prepend.casefold()=='nothing':
			self.setSystemPrepend.setText(f"Do not display prefix ")
		else:
			self.setSystemPrepend.setText(f"Currently selected: <big>{self.system_prepend}</big> ")

		if self.system_prepend=="Nothing": self.system_prepend = ''

		self.rerender = True

		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def styleChange(self, i):
		self.qt_style = self.qtStyle.itemText(i)
		self.do_style = True
		self.selector.setFocus()
		self.changed.show()
		self.restart.show()
		self.boldApply()

	def flashChange(self,i):
		newInterval = self.flashInterval.itemText(i)
		if newInterval=="250 ms": self.flash = 250
		if newInterval=="500 ms": self.flash = 500
		if newInterval=="750 ms": self.flash = 750
		if newInterval=="1 second": self.flash = 1000

		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def intervalChange(self,i):
		newInterval = self.logInterval.itemText(i)
		if newInterval=="30 minutes": self.interval = 1800000
		if newInterval=="1 hour": self.interval = 3600000
		if newInterval=="15 minutes": self.interval = 900000
		if newInterval=="2 hours": self.interval = 7200000
		if newInterval=="3 hours": self.interval = 10800000
		if newInterval=="4 hours": self.interval = 14400000
		if newInterval=="6 hours": self.interval = 21600000
		if newInterval=="8 hours": self.interval = 28800000
		if newInterval=="24 hours": self.interval = 86400000
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def topicChange(self, i):
		self.refreshTopics = True
		self.do_topic = True

		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def titleChange(self, i):
		self.refreshTitles = True
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def topicChangeNameModes(self,i):
		if self.channelName.isChecked():
			self.chanMode.setEnabled(True)
			self.channelModes.setEnabled(True)
			self.changeChanMode.setEnabled(True)
		else:
			self.chanMode.setEnabled(False)
			self.channelModes.setEnabled(False)
			self.changeChanMode.setEnabled(False)
		self.do_topic = True

	def changeChannelModeMenu(self,i):
		if self.chanMode.isChecked():
			self.changeChanMode.setEnabled(True)
		else:
			self.changeChanMode.setEnabled(False)
		self.do_topic = True
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def mainTopicChange(self, i):
		if self.topicDisplay.isChecked():
			self.refreshTopics = True
			self.channelName.setEnabled(True)
			self.channelCount.setEnabled(True)
			self.channelTooltip.setEnabled(True)
			self.channelColors.setEnabled(True)
			self.topicEditor.setEnabled(True)
			if self.channelName.isChecked():
				self.chanMode.setEnabled(True)
				self.channelModes.setEnabled(True)
				self.changeChanMode.setEnabled(True)
			else:
				self.chanMode.setEnabled(False)
				self.channelModes.setEnabled(False)
				self.changeChanMode.setEnabled(False)
		else:
			self.refreshTopics = False
			self.channelName.setEnabled(False)
			self.channelCount.setEnabled(False)
			self.channelTooltip.setEnabled(False)
			self.channelColors.setEnabled(False)
			self.topicEditor.setEnabled(False)
			self.chanMode.setEnabled(False)
			self.changeChanMode.setEnabled(False)
			self.channelModes.setEnabled(False)

		if not self.chanMode.isChecked():
			self.changeChanMode.setEnabled(False)

		self.do_topic = True
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def changedUserlistVisibility(self,i):
		self.toggleUserlist = True

		if self.showUserlists.isChecked():
			self.plainUserLists.setEnabled(True)
			self.showUserlistLeft.setEnabled(True)
			self.hideScroll.setEnabled(True)
			self.noSelectUserlists.setEnabled(True)
			self.ignoreUserlist.setEnabled(True)
			self.showAwayStatus.setEnabled(True)
			self.dcPrivate.setEnabled(True)
			self.ulistContext.setEnabled(True)
			self.ulistWidthLabel.setEnabled(True)
			self.ulistWidthBox.setEnabled(True)
			self.ulistWidthLabel2.setEnabled(True)
			self.colorUserlists.setEnabled(True)
			self.underlineSelf.setEnabled(True)
			self.styleSelf.setEnabled(True)
			self.saveWidth.setEnabled(True)
			self.statusMenus.setEnabled(True)
			self.showAwayUserlistTooltip.setEnabled(True)
			self.operatorButton.setEnabled(True)
			self.voicedButton.setEnabled(True)
			self.ownerButton.setEnabled(True)
			self.adminButton.setEnabled(True)
			self.halfopButton.setEnabled(True)
			self.protectedButton.setEnabled(True)
			self.statusDefault.setEnabled(True)
			self.showPlaintextColors.setEnabled(True)
			self.alignUnprivileged.setEnabled(True)
			self.ulMenuDescription.setEnabled(True)
			self.scDescription.setEnabled(True)
			self.ulrcmTitle.setEnabled(True)
			self.cscTitle.setEnabled(True)

			if self.ulistContext.isChecked():
				self.elideAway.setEnabled(True)
				self.elideHostmask.setEnabled(True)
				self.statusMenus.setEnabled(True)
			else:
				self.elideAway.setEnabled(False)
				self.elideHostmask.setEnabled(False)
				self.statusMenus.setEnabled(False)

			if self.plainUserLists.isChecked():
				self.styleBots.setEnabled(False)
				self.showPlaintextColors.setEnabled(True)
			else:
				self.styleBots.setEnabled(True)
				self.showPlaintextColors.setEnabled(False)

		else:
			self.plainUserLists.setEnabled(False)
			self.showUserlistLeft.setEnabled(False)
			self.hideScroll.setEnabled(False)
			self.noSelectUserlists.setEnabled(False)
			self.ignoreUserlist.setEnabled(False)
			self.showAwayStatus.setEnabled(False)
			self.dcPrivate.setEnabled(False)
			self.elideAway.setEnabled(False)
			self.elideHostmask.setEnabled(False)
			self.ulistContext.setEnabled(False)
			self.ulistWidthLabel.setEnabled(False)
			self.ulistWidthBox.setEnabled(False)
			self.ulistWidthLabel2.setEnabled(False)
			self.colorUserlists.setEnabled(False)
			self.underlineSelf.setEnabled(False)
			self.styleSelf.setEnabled(False)
			self.saveWidth.setEnabled(False)
			self.styleBots.setEnabled(False)
			self.statusMenus.setEnabled(False)
			self.showAwayUserlistTooltip.setEnabled(False)
			self.operatorButton.setEnabled(False)
			self.voicedButton.setEnabled(False)
			self.ownerButton.setEnabled(False)
			self.adminButton.setEnabled(False)
			self.halfopButton.setEnabled(False)
			self.protectedButton.setEnabled(False)
			self.statusDefault.setEnabled(False)
			self.showPlaintextColors.setEnabled(False)
			self.alignUnprivileged.setEnabled(False)
			self.ulMenuDescription.setEnabled(False)
			self.scDescription.setEnabled(False)
			self.ulrcmTitle.setEnabled(False)
			self.cscTitle.setEnabled(False)

		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def changedSpellcheck(self,i):
		if self.enableSpellcheck.isChecked():
			self.englishSC.setEnabled(True)
			self.frenchSC.setEnabled(True)
			self.spanishSC.setEnabled(True)
			self.germanSC.setEnabled(True)
			self.portugueseSC.setEnabled(True)
			self.italianSC.setEnabled(True)
			self.dutchSC.setEnabled(True)
			self.russianSC.setEnabled(True)
			self.spellcheckDistance.setEnabled(True)
			self.distanceLabel.setEnabled(True)
			self.allowSpellcheck.setEnabled(True)
			self.spellcheckColor.setEnabled(True)
			self.spellcheckBold.setEnabled(True)
			self.spellcheckItalics.setEnabled(True)
			self.spellcheckStrikout.setEnabled(True)
			self.spellcheckMissColor.setEnabled(True)
			self.scLangDescription.setEnabled(True)
			self.dslTitle.setEnabled(True)
			self.mswaTitle.setEnabled(True)
		else:
			self.englishSC.setEnabled(False)
			self.frenchSC.setEnabled(False)
			self.spanishSC.setEnabled(False)
			self.germanSC.setEnabled(False)
			self.portugueseSC.setEnabled(False)
			self.italianSC.setEnabled(False)
			self.dutchSC.setEnabled(False)
			self.russianSC.setEnabled(False)
			self.spellcheckDistance.setEnabled(False)
			self.distanceLabel.setEnabled(False)
			self.allowSpellcheck.setEnabled(False)
			self.spellcheckColor.setEnabled(False)
			self.spellcheckBold.setEnabled(False)
			self.spellcheckItalics.setEnabled(False)
			self.spellcheckStrikout.setEnabled(False)
			self.spellcheckMissColor.setEnabled(False)
			self.scLangDescription.setEnabled(False)
			self.dslTitle.setEnabled(False)
			self.mswaTitle.setEnabled(False)

		self.selector.setFocus()
		self.changed.show()
		self.boldApply()
		self.do_spellcheck = True

	def changedWindowbarSetting(self,i):
		if self.windowBar.isChecked():
			self.windowBarFloat.setEnabled(True)
			self.windowBarTop.setEnabled(True)
			self.windowBarServers.setEnabled(True)
			self.windowbarJustify.setEnabled(True)
			self.windowBarIcons.setEnabled(True)
			self.windowbarClick.setEnabled(True)
			self.windowBarEditor.setEnabled(True)
			self.windowBarFirst.setEnabled(True)
			self.windowbarMenu.setEnabled(True)
			self.windowbarPrivate.setEnabled(True)
			self.windowbarChannels.setEnabled(True)
			self.windowbarLists.setEnabled(True)
			self.windowBarUnderline.setEnabled(True)
			self.windowBarHover.setEnabled(True)
			self.windowbarLabel.setEnabled(True)
			self.windowbarManager.setEnabled(True)
			self.windowbarUnread.setEnabled(True)
			self.windowbarEntryMenu.setEnabled(True)
			self.serverHidden.setEnabled(True)
			self.channelHidden.setEnabled(True)
			self.privateHidden.setEnabled(True)
			self.autoHide.setEnabled(True)
			self.windowbarReadme.setEnabled(True)
			self.windowBarBold.setEnabled(True)
			self.windowbarMention.setEnabled(True)
			self.windowbarChannelTopic.setEnabled(True)
			self.windowbarSortLabel.setEnabled(True)
			self.windowbarSort.setEnabled(True)
			self.windowBarItalix.setEnabled(True)
			self.wbiTitle.setEnabled(True)
			self.wbshswTitle.setEnabled(True)
			self.wbsaswiTitle.setEnabled(True)
		else:
			self.windowBarFloat.setEnabled(False)
			self.windowBarTop.setEnabled(False)
			self.windowBarServers.setEnabled(False)
			self.windowbarJustify.setEnabled(False)
			self.windowBarIcons.setEnabled(False)
			self.windowbarClick.setEnabled(False)
			self.windowBarEditor.setEnabled(False)
			self.windowBarFirst.setEnabled(False)
			self.windowbarMenu.setEnabled(False)
			self.windowbarPrivate.setEnabled(False)
			self.windowbarChannels.setEnabled(False)
			self.windowbarLists.setEnabled(False)
			self.windowBarUnderline.setEnabled(False)
			self.windowBarHover.setEnabled(False)
			self.windowbarLabel.setEnabled(False)
			self.windowbarManager.setEnabled(False)
			self.windowbarUnread.setEnabled(False)
			self.windowbarEntryMenu.setEnabled(False)
			self.serverHidden.setEnabled(False)
			self.channelHidden.setEnabled(False)
			self.privateHidden.setEnabled(False)
			self.autoHide.setEnabled(False)
			self.windowbarReadme.setEnabled(False)
			self.windowBarBold.setEnabled(False)
			self.windowbarMention.setEnabled(False)
			self.windowbarChannelTopic.setEnabled(False)
			self.windowbarSortLabel.setEnabled(False)
			self.windowbarSort.setEnabled(False)
			self.windowBarItalix.setEnabled(False)
			self.wbiTitle.setEnabled(False)
			self.wbshswTitle.setEnabled(False)
			self.wbsaswiTitle.setEnabled(False)

		self.windowbar_change = True
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def distanceChange(self,i):
		self.spellcheck_distance = int(self.spellcheckDistance.itemText(i))

		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def justifyChange(self, i):
		self.windowbar_justify = self.windowbarJustify.itemText(i)

		self.windowbar_change = True
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def sortChange(self, i):
		if self.windowbarSort.itemText(i)=="creation": self.WINDOWBAR_SORT = "creation"
		if self.windowbarSort.itemText(i)=="reverse creation": self.WINDOWBAR_SORT = "reverse"
		if self.windowbarSort.itemText(i)=="alphabetically": self.WINDOWBAR_SORT = "alpha"
		if self.windowbarSort.itemText(i)=="reverse alphabetically": self.WINDOWBAR_SORT = "ralpha"
		self.windowbar_change = True
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def menuJustifyChange(self,i):

		self.menubar_justify = self.menubarJustify.itemText(i)

		self.windowbar_change = True
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def menuChange(self,i):

		self.windowbar_change = True
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def changedSettingVersion(self):
		if self.noVersion.isChecked():
			self.noEnviron.setEnabled(False)
		else:
			self.noEnviron.setEnabled(True)
		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def setMainMenu(self):
		info = dialog.SetMenuNameDialog(self.default_main_menu,self,"IRC")

		if not info: return None

		self.default_main_menu = info
		self.mainName.setText(f"&nbsp;<b>{info}</b>")

		self.windowbar_change = True

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def setSettingsMenu(self):
		info = dialog.SetMenuNameDialog(self.default_settings_menu,self,"Settings")

		if not info: return None

		self.default_settings_menu = info
		self.settingsName.setText(f"&nbsp;<b>{info}</b>")

		self.windowbar_change = True

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def setToolsMenu(self):
		info = dialog.SetMenuNameDialog(self.default_tools_menu,self,"Tools")

		if not info: return None

		self.default_tools_menu = info
		self.toolsName.setText(f"&nbsp;<b>{info}</b>")

		self.windowbar_change = True

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def setWindowsMenu(self):
		info = dialog.SetMenuNameDialog(self.default_windows_menu,self,"Windows")

		if not info: return None

		self.default_windows_menu = info
		self.windowsName.setText(f"&nbsp;<b>{info}</b>")

		self.windowbar_change = True

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def changeSettingStyle(self,state):
		self.rerenderStyle = True

		if self.forceDefault.isChecked():
			self.notInputWidget.setEnabled(False)
			self.notUserlist.setEnabled(False)
		else:
			self.notInputWidget.setEnabled(True)
			self.notUserlist.setEnabled(True)

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def setHelpMenu(self):
		info = dialog.SetMenuNameDialog(self.default_help_menu,self,"Help")

		if not info: return None

		self.default_help_menu = info
		self.helpName.setText(f"&nbsp;<b>{info}</b>")

		self.windowbar_change = True

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def do_restart(self, link):
		do_reconnect = False
		msgBox = QMessageBox()
		msgBox.setIconPixmap(QPixmap(APPLICATION_ICON))
		msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
		if self.parent.connected_to_something:
			msgBox.setText(f"<b>Save settings and restart {APPLICATION_NAME} now?</b><br><br>This will disconnect {APPLICATION_NAME} from all servers.<br>")
			reconnect = QCheckBox("Reconnect to all servers")
			msgBox.setCheckBox(reconnect)

		else:
			msgBox.setText(f"<b>Save settings and restart {APPLICATION_NAME} now?</b>")

		msgBox.setWindowTitle("Restart")
		default_button = msgBox.addButton(f" Restart {APPLICATION_NAME} ", QMessageBox.AcceptRole)
		msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
		msgBox.setDefaultButton(default_button)

		f = default_button.font()
		f.setBold(True)
		default_button.setFont(f)
		
		rval = msgBox.exec()
		if self.parent.connected_to_something: do_reconnect = reconnect.isChecked()
		if rval != QMessageBox.RejectRole:
			self.save(True)

			if do_reconnect:

				listOfConnections = {}
				for i in irc.CONNECTIONS:
					add_to_list = True
					for j in self.parent.hiding:
						if self.parent.hiding[j] is irc.CONNECTIONS[i]: add_to_list = False
					for j in self.parent.quitting:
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

				if is_running_from_pyinstaller():
					subprocess.Popen([sys.executable] + args)
					self.parent.close()
					self.parent.app.exit()
				else:
					os.execl(sys.executable, sys.executable,*args)

			else:

				if is_running_from_pyinstaller():
					subprocess.Popen([sys.executable] + ["-R"])
					self.parent.close()
					self.parent.app.exit()
				else:
					os.execl(sys.executable, sys.executable,sys.argv[0],"-R")
		return

	def playSound(self):
		QSound.play(self.sound)
		self.selector.setFocus()
	
	def soundDefault(self):
		self.sound = BELL_NOTIFICATION

		bname = os.path.basename(self.sound)
		self.soundLabel.setText("&nbsp;<b>"+bname+"</b>")

		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def show_error_message(self,title, message):
		msg_box = QMessageBox()
		msg_box.setIcon(QMessageBox.Critical)
		msg_box.setWindowTitle(title)
		msg_box.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
		msg_box.setText(message)
		msg_box.setStandardButtons(QMessageBox.Ok)
		msg_box.exec_()

	def setSound(self):
		desktop =  os.path.join(os.path.expanduser("~"), "Desktop")
		if not os.path.isdir(desktop): desktop = os.path.expanduser("~")
		options = QFileDialog.Options()
		options |= QFileDialog.DontUseNativeDialog
		fileName, _ = QFileDialog.getOpenFileName(self,"Open WAV", desktop, f"WAV file (*.wav)", options=options)
		if fileName:
			if is_wav_file(fileName):
				self.sound = fileName
				bname = os.path.basename(self.sound)
				self.soundLabel.setText("&nbsp;<b>"+bname+"</b>")

				self.changed.show()
				self.boldApply()
			else:
				self.show_error_message("Wrong file type","File is not a WAV file!\nOnly WAV files can be used as a notification.\nPlease select a valid file.")
		self.selector.setFocus()

	def autoawayChange(self,i):
		newInterval = self.autoawayInterval.itemText(i)
		if newInterval=="5 minutes": self.awayInterval = 300
		if newInterval=="30 minutes": self.awayInterval = 1800
		if newInterval=="1 hour": self.awayInterval = 3600
		if newInterval=="15 minutes": self.awayInterval = 900
		if newInterval=="2 hours": self.awayInterval = 7200
		if newInterval=="3 hours": self.awayInterval = 10800
		if newInterval=="4 hours": self.awayInterval = 14400

		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def selScale(self):
		self.MDI_BACKGROUND_IMAGE_STYLE = "scale"
		self.rerender_mdi = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def selCenter(self):
		self.MDI_BACKGROUND_IMAGE_STYLE = "center"
		self.rerender_mdi = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def selTile(self):
		self.MDI_BACKGROUND_IMAGE_STYLE = "tile"
		self.rerender_mdi = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()

	def intervalList(self,i):
		newInterval = self.listInterval.itemText(i)
		if newInterval=="4 hours": self.REFRESH_CHANNEL_LIST = 240
		if newInterval=="3 hours": self.REFRESH_CHANNEL_LIST = 180
		if newInterval=="2 hours": self.REFRESH_CHANNEL_LIST = 120
		if newInterval=="1 hour": self.REFRESH_CHANNEL_LIST = 60
		if newInterval=="8 hours": self.REFRESH_CHANNEL_LIST = 480

		self.selector.setFocus()
		self.changed.show()
		self.boldApply()

	def changedErr(self,state):
		self.BAD_NICKNAME_FALLBACK = self.errNick.text()
		self.changed.show()
		self.boldApply()

	def subwbackgroundDefault(self):
		self.SUBWINDOW_BACKGROUND = ""
		self.subwBackgroundLabel.setText("<b>No background image</b>")
		self.rerender_subwindows = True
		self.changed.show()
		self.boldApply()
		self.selector.setFocus()
		
	def getsubwBackground(self):

		supported_formats = QImageReader.supportedImageFormats()
		filters = []
		popular = [f"All Files (*.*)"]
		all_filetypes = []
		for fmt in supported_formats:
			ext = fmt.data().decode()
			if ext.upper()=='PNG':
				popular.append(f"{ext.upper()} Files (*.{ext})")
			elif ext.upper()=='JPEG' and 'jpg' in supported_formats:
				popular.append(f"{ext.upper()} Files (*.{ext} *.jpg)")
			elif ext.upper()=='JPEG' and not 'jpg' in supported_formats:
				popular.append(f"{ext.upper()} Files (*.{ext})")
			elif ext.upper()=='JPG' and 'jpeg' in supported_formats: continue
			elif ext.upper()=='JPG' and not 'jpeg' in supported_formats:
				popular.append(f"{ext.upper()} Files (*.{ext})")
			elif ext.upper()=='GIF':
				popular.append(f"{ext.upper()} Files (*.{ext})")
			elif ext.upper()=='BMP':
				popular.append(f"{ext.upper()} Files (*.{ext})")
			elif ext.upper()=='CUR': continue
			elif ext.upper()=='ICO': continue
			else:
				filters.append(f"{ext.upper()} Files (*.{ext})")
		filter_str = ";;".join(popular + filters)

		options = QFileDialog.Options()
		options |= QFileDialog.DontUseNativeDialog
		fileName, _ = QFileDialog.getOpenFileName(self,"Open Image", QDir.homePath(), filter_str, options=options)
		if fileName:

			# Make sure the image is a loadable file, and
			# display an error if it isn't
			valid_file = True
			if not os.path.isfile(fileName): valid_file = False
			pixmap = QPixmap()
			if not pixmap.load(fileName): valid_file = False
			if pixmap.isNull(): valid_file = False
			if not valid_file:

				all_filetypes = []
				for fmt in supported_formats:
					ext = fmt.data().decode()
					if ext.upper()=='CUR': continue
					if ext.upper()=='ICO': continue
					all_filetypes.append(f"{ext.upper()}")

				msg = QMessageBox()
				msg.setIcon(QMessageBox.Critical)
				msg.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
				msg.setText("<big><b>Invalid file type</b></big>")
				msg.setInformativeText(f"\"{os.path.basename(fileName)}\" is not a valid image file, and can't be used as a background image. Valid file types are {join_with_and(all_filetypes)}.")
				msg.setWindowTitle("Error")
				msg.setStandardButtons(QMessageBox.Ok)
				msg.exec_()
				self.selector.setFocus()
				return

			self.SUBWINDOW_BACKGROUND = fileName
			lt = elide_text(os.path.basename(fileName),20)
			self.subwBackgroundLabel.setText(f"<b>{lt}</b>")
			self.rerender_subwindows = True
			self.changed.show()
			self.boldApply()
		self.selector.setFocus()

	def encodeChanged(self, i):
		self.changed_advanced_setting = True
		self.encoding_changed = True
		self.DECODING_TYPE = self.decType.itemText(i)
		self.changed.show()
		self.restart.show()
		self.boldApply()
		self.selector.setFocus()

	def fallbackChanged(self, i):
		self.changed_advanced_setting = True
		self.encoding_changed = True
		self.FALLBACK_DECODING_TYPE = self.fallType.itemText(i)
		self.changed.show()
		self.restart.show()
		self.boldApply()
		self.selector.setFocus()

	def changedSettingRestart(self, i):
		self.changed.show()
		self.restart.show()
		self.boldApply()
		self.selector.setFocus()
		self.do_force_restart()

	def updateKern(self,state):
		self.FONT_KERNING = self.fontKern.value()
		self.changed.show()
		self.restart.show()
		self.boldApply()
		self.do_force_restart()

	def setKernDefault(self):
		self.FONT_KERNING = DEFAULT_FONT_KERNING
		self.fontKern.setValue(DEFAULT_FONT_KERNING)
		if self.FONT_KERNING != config.FONT_KERNING:
			self.changed.show()
			self.restart.show()
			self.boldApply()

	def eventFilter(self, source, event):
		if source == self.selector.viewport() and event.type() == QEvent.Wheel:
			return True
		return super().eventFilter(source, event)

	def change_status_color(self,stype):

		if stype=="op":
			newcolor = QColorDialog.getColor(QColor(self.ULIST_OP_COLOR))
			if not newcolor.isValid(): return
			self.ULIST_OP_COLOR = newcolor.name()
			self.operatorButton.setIcon(colorIcon(self.ULIST_OP_COLOR))
		elif stype=="voice":
			newcolor = QColorDialog.getColor(QColor(self.ULIST_VOICE_COLOR))
			if not newcolor.isValid(): return
			self.ULIST_VOICE_COLOR = newcolor.name()
			self.voicedButton.setIcon(colorIcon(self.ULIST_VOICE_COLOR))
		elif stype=="own":
			newcolor = QColorDialog.getColor(QColor(self.ULIST_OWNER_COLOR))
			if not newcolor.isValid(): return
			self.ULIST_OWNER_COLOR = newcolor.name()
			self.ownerButton.setIcon(colorIcon(self.ULIST_OWNER_COLOR))
		elif stype=="admin":
			newcolor = QColorDialog.getColor(QColor(self.ULIST_ADMIN_COLOR))
			if not newcolor.isValid(): return
			self.ULIST_ADMIN_COLOR = newcolor.name()
			self.adminButton.setIcon(colorIcon(self.ULIST_ADMIN_COLOR))
		elif stype=="halfop":
			newcolor = QColorDialog.getColor(QColor(self.ULIST_HALFOP_COLOR))
			if not newcolor.isValid(): return
			self.ULIST_HALFOP_COLOR = newcolor.name()
			self.halfopButton.setIcon(colorIcon(self.ULIST_HALFOP_COLOR))
		elif stype=="protect":
			newcolor = QColorDialog.getColor(QColor(self.ULIST_PROTECTED_COLOR))
			if not newcolor.isValid(): return
			self.ULIST_PROTECTED_COLOR = newcolor.name()
			self.protectedButton.setIcon(colorIcon(self.ULIST_PROTECTED_COLOR))
		elif stype=="default":
			self.ULIST_OP_COLOR = DEFAULT_OPERATOR_COLOR
			self.operatorButton.setIcon(colorIcon(self.ULIST_OP_COLOR))
			self.ULIST_VOICE_COLOR = DEFAULT_VOICED_COLOR
			self.voicedButton.setIcon(colorIcon(self.ULIST_VOICE_COLOR))
			self.ULIST_OWNER_COLOR = DEFAULT_OWNER_COLOR
			self.ownerButton.setIcon(colorIcon(self.ULIST_OWNER_COLOR))
			self.ULIST_ADMIN_COLOR = DEFAULT_ADMIN_COLOR
			self.adminButton.setIcon(colorIcon(self.ULIST_ADMIN_COLOR))
			self.ULIST_HALFOP_COLOR = DEFAULT_HALFOP_COLOR
			self.halfopButton.setIcon(colorIcon(self.ULIST_HALFOP_COLOR))
			self.ULIST_PROTECTED_COLOR = DEFAULT_PROTECTED_COLOR
			self.protectedButton.setIcon(colorIcon(self.ULIST_PROTECTED_COLOR))

		self.changed.show()
		self.boldApply()
		self.rerenderUsers = True
		self.selector.setFocus()

	def __init__(self,app=None,parent=None):
		super(Dialog,self).__init__(parent)

		self.app = app
		self.parent = parent

		# Load in user settings
		user.load_user(user.USER_FILE)

		# Load in config settings
		config.load_settings(config.CONFIG_FILE)

		self.newfont = None
		self.default_font = False
		self.subWidth = config.DEFAULT_SUBWINDOW_WIDTH
		self.subHeight = config.DEFAULT_SUBWINDOW_HEIGHT
		self.logsize = config.MAXIMUM_LOADED_LOG_SIZE
		self.historysize = config.COMMAND_HISTORY_LENGTH
		self.spellLang = config.DEFAULT_SPELLCHECK_LANGUAGE
		self.rerender = False
		self.default_quit_part = config.DEFAULT_QUIT_MESSAGE
		self.rerenderUsers = False
		self.rerenderNick = False
		self.default_away = config.DEFAULT_AWAY_MESSAGE
		self.SYNTAX_COMMENT_COLOR = config.SYNTAX_COMMENT_COLOR
		self.SYNTAX_COMMENT_STYLE = config.SYNTAX_COMMENT_STYLE
		self.SYNTAX_COMMAND_COLOR = config.SYNTAX_COMMAND_COLOR
		self.SYNTAX_COMMAND_STYLE = config.SYNTAX_COMMAND_STYLE
		self.SYNTAX_CHANNEL_COLOR = config.SYNTAX_CHANNEL_COLOR
		self.SYNTAX_CHANNEL_STYLE = config.SYNTAX_CHANNEL_STYLE
		self.SYNTAX_BACKGROUND = config.SYNTAX_BACKGROUND
		self.SYNTAX_FOREGROUND = config.SYNTAX_FOREGROUND
		self.SYNTAX_ALIAS_COLOR = config.SYNTAX_ALIAS_COLOR
		self.SYNTAX_ALIAS_STYLE = config.SYNTAX_ALIAS_STYLE
		self.SYNTAX_NICKNAME_COLOR = config.SYNTAX_NICKNAME_COLOR
		self.SYNTAX_NICKNAME_STYLE = config.SYNTAX_NICKNAME_STYLE
		self.SYNTAX_EMOJI_COLOR = config.SYNTAX_EMOJI_COLOR
		self.SYNTAX_EMOJI_STYLE = config.SYNTAX_EMOJI_STYLE
		self.SYNTAX_SCRIPT_COLOR = config.SYNTAX_SCRIPT_COLOR
		self.SYNTAX_SCRIPT_STYLE = config.SYNTAX_SCRIPT_STYLE
		self.SYNTAX_OPERATOR_COLOR = config.SYNTAX_OPERATOR_COLOR
		self.SYNTAX_OPERATOR_STYLE = config.SYNTAX_OPERATOR_STYLE
		self.SPELLCHECK_UNDERLINE_COLOR = config.SPELLCHECK_UNDERLINE_COLOR
		self.qt_style = config.QT_WINDOW_STYLE
		self.windowbar_justify = config.WINDOWBAR_JUSTIFY
		self.menubar_justify = config.MENUBAR_JUSTIFY
		self.system_prepend = config.SYSTEM_MESSAGE_PREFIX
		self.autocompleteEmojisInAway = config.AUTOCOMPLETE_SHORTCODES_IN_AWAY_MESSAGE_WIDGET
		self.autocompleteEmojisInQuit = config.AUTOCOMPLETE_SHORTCODES_IN_QUIT_MESSAGE_WIDGET
		self.user_changed = False
		self.refreshTopics = False
		self.refreshTitles = False
		self.swapUserlists = False
		self.toggleUserlist = False
		self.rerenderStyle = False
		self.windowbar_change = False
		self.default_main_menu = config.MAIN_MENU_IRC_NAME
		self.default_tools_menu = config.MAIN_MENU_TOOLS_NAME
		self.default_windows_menu = config.MAIN_MENU_WINDOWS_NAME
		self.default_help_menu = config.MAIN_MENU_HELP_NAME
		self.default_settings_menu = config.MAIN_MENU_SETTINGS_NAME
		self.interval = config.LOG_SAVE_INTERVAL
		self.awayInterval = config.AUTOAWAY_TIME
		self.flash = config.FLASH_SYSTRAY_SPEED
		self.sound = config.SOUND_NOTIFICATION_FILE
		self.syntax_did_change = False
		self.spellcheck_distance = config.SPELLCHECKER_DISTANCE
		self.nicknamePadLength = config.NICKNAME_PAD_LENGTH
		self.heartbeat = config.TWISTED_CLIENT_HEARTBEAT
		self.SET_SUBWINDOW_ORDER = config.SET_SUBWINDOW_ORDER
		self.INPUT_CURSOR_WIDTH = config.INPUT_CURSOR_WIDTH
		self.USER_DATA_FETCH_FREQUENCY = config.USER_DATA_FETCH_FREQUENCY
		self.RECONNECTION_DELAY = config.RECONNECTION_DELAY
		self.IRC_MAX_PAYLOAD_LENGTH = config.IRC_MAX_PAYLOAD_LENGTH
		self.CURSOR_BLINK_RATE = config.CURSOR_BLINK_RATE
		self.plugin_changed = False
		self.USERLIST_WIDTH_IN_CHARACTERS = config.USERLIST_WIDTH_IN_CHARACTERS
		self.CUSTOM_MDI_BACKGROUND = config.CUSTOM_MDI_BACKGROUND
		self.rerender_mdi = False
		self.MDI_BACKGROUND_IMAGE_STYLE = config.MDI_BACKGROUND_IMAGE_STYLE
		self.REFRESH_CHANNEL_LIST = config.REFRESH_CHANNEL_LIST
		self.BAD_NICKNAME_FALLBACK = config.BAD_NICKNAME_FALLBACK
		self.SUBWINDOW_SNAP_DISTANCE = config.SUBWINDOW_SNAP_DISTANCE
		self.SUBWINDOW_BACKGROUND = config.SUBWINDOW_BACKGROUND
		self.rerender_subwindows = False
		self.WINDOWBAR_SORT = config.WINDOWBAR_SORT
		self.MINIMUM_NICK_LENGTH_FOR_HIGHLIGHTING = config.MINIMUM_NICK_LENGTH_FOR_HIGHLIGHTING
		self.do_history_delete = False
		self.save_user = False
		self.do_sasl_delete = False
		self.do_script_delete = False
		self.do_last_delete = False
		self.do_color_delete = False
		self.do_filter_delete = False
		self.do_profile_delete = False
		self.do_width_delete = False
		self.do_rubberband = False
		self.do_scrollbar = False
		self.do_input_menu = False
		self.do_spellcheck = False
		self.userinfo_changed = False
		self.do_server_nicks = False
		self.do_status_bars = False
		self.do_list_refresh = False
		self.do_serv_toolbar = False
		self.do_timestamp = False
		self.do_style = False
		self.do_topic = False
		self.do_scripting = False
		self.do_systray = False
		self.CONNECTION_TIMEOUT = config.CONNECTION_TIMEOUT
		self.DECODING_TYPE = config.DECODING_TYPE
		self.FALLBACK_DECODING_TYPE = config.FALLBACK_DECODING_TYPE
		self.MAX_LOG_DISPLAY_SIZE = config.MAX_LOG_DISPLAY_SIZE
		self.changed_advanced_setting = False
		self.encoding_changed = False
		self.FONT_KERNING = config.FONT_KERNING
		self.ULIST_OP_COLOR = config.ULIST_OP_COLOR
		self.ULIST_VOICE_COLOR = config.ULIST_VOICE_COLOR
		self.ULIST_OWNER_COLOR = config.ULIST_OWNER_COLOR
		self.ULIST_ADMIN_COLOR = config.ULIST_ADMIN_COLOR
		self.ULIST_HALFOP_COLOR = config.ULIST_HALFOP_COLOR
		self.ULIST_PROTECTED_COLOR = config.ULIST_PROTECTED_COLOR
		self.ONLY_SET_KERNING_TO_CHAT = config.ONLY_SET_KERNING_TO_CHAT
		self.ACCELERATE_SERVER_FETCH_TRIGGER = config.ACCELERATE_SERVER_FETCH_TRIGGER

		LINK_TO_GUIDE = bytearray(QUrl.fromLocalFile(resource_path("./merk/resources/MERK_User_Guide.pdf")).toEncoded()).decode()

		self.setWindowTitle(f"Settings")
		self.setWindowIcon(QIcon(SETTINGS_MENU_ICON))

		self.selector = NoScrollListWidget(self)
		self.stack = QStackedWidget(self)

		# Prevent users from scrolling the selector with the
		# mouse wheel, or anything else
		self.selector.viewport().installEventFilter(self)
		self.selector.setFrameShape(QFrame.NoFrame)

		f = self.selector.font()
		f.setBold(True)
		self.selector.setFont(f)

		self.changed = QLabel("<b>Settings changed.</b>&nbsp;&nbsp;")

		add_factor = 9

		font_height = self.selector.fontMetrics().height()
		new_icon_size = QSize(font_height + add_factor, font_height + add_factor)
		self.selector.setIconSize(new_icon_size)

		class CompactDelegate(QStyledItemDelegate):
			def sizeHint(self, option, index):
				size = super().sizeHint(option, index)
				icon_size = self.parent().iconSize()
				height = max(icon_size.height(), option.fontMetrics.height() + add_factor) + 2
				return QSize(size.width(), height)

		self.selector.setItemDelegate(CompactDelegate(self.selector))

		self.selector.itemClicked.connect(self.selectorClick)

		self.selector.setStyleSheet("background-color: transparent; border-width: 0px; border-color: transparent;")

		# BEGIN PAGES

		# Application page

		self.applicationPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Application")
		entry.widget = self.applicationPage
		entry.setIcon(QIcon(APPLICATION_MENU_ICON))
		self.selector.addItem(entry)
		self.selector.setCurrentItem(entry)

		self.stack.addWidget(self.applicationPage)
		self.stack.setCurrentWidget(self.applicationPage)

		self.simpleConnect = HTMLCheckBox(self)
		self.simpleConnect.setHtml(f"Do not show <b>descriptive text</b> on dialogs")
		if config.SIMPLIFIED_DIALOGS: self.simpleConnect.setChecked(True)
		self.simpleConnect.stateChanged.connect(self.changedSetting)
		
		self.maxOnStart = HTMLCheckBox(self)
		self.maxOnStart.setHtml(f"<b>Maximize</b> application window on startup")
		if config.MAXIMIZE_ON_STARTUP: self.maxOnStart.setChecked(True)
		self.maxOnStart.stateChanged.connect(self.changedSetting)

		self.alwaysOnTop = HTMLCheckBox(self)
		self.alwaysOnTop.setHtml(f"Show application <b>always on top</b>")
		if config.ALWAYS_ON_TOP: self.alwaysOnTop.setChecked(True)
		self.alwaysOnTop.stateChanged.connect(self.changedSetting)

		if self.parent.ontop: self.alwaysOnTop.setEnabled(False)

		self.askBeforeExit = HTMLCheckBox(self)
		self.askBeforeExit.setHtml(f"Ask before <b>closing application</b>")
		if config.ASK_BEFORE_CLOSE: self.askBeforeExit.setChecked(True)
		self.askBeforeExit.stateChanged.connect(self.changedSetting)

		self.noAppNameTitle = HTMLCheckBox(self)
		self.noAppNameTitle.setHtml(f"Do not show <b>application name</b> in <b>window title</b>")
		if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE: self.noAppNameTitle.setChecked(True)
		self.noAppNameTitle.stateChanged.connect(self.changedSetting)
		
		self.showConnect = HTMLCheckBox(self)
		self.showConnect.setHtml(f"Ask to <b>connect to a server</b> on startup")
		if config.ASK_FOR_SERVER_ON_STARTUP: self.showConnect.setChecked(True)
		self.showConnect.stateChanged.connect(self.changedSetting)

		self.fullScreen = HTMLCheckBox(self)
		self.fullScreen.setHtml(f"Show application <b>full screen</b>")
		if config.SHOW_FULL_SCREEN: self.fullScreen.setChecked(True)
		self.fullScreen.stateChanged.connect(self.changedSetting)

		if self.parent.fullscreen: self.fullScreen.setEnabled(False)

		self.showTopicInTitle = HTMLCheckBox(self)
		self.showTopicInTitle.setHtml(f"Show <b>current channel topic</b> in <b>window title</b>")
		if config.SHOW_CHANNEL_TOPIC_IN_APPLICATION_TITLE: self.showTopicInTitle.setChecked(True)
		self.showTopicInTitle.stateChanged.connect(self.changedSetting)
		
		self.noShowServerTitle = HTMLCheckBox(self)
		self.noShowServerTitle.setHtml(f"Do not show <b>current server</b> in <b>window title</b>")
		if config.DO_NOT_SHOW_SERVER_IN_TITLE: self.noShowServerTitle.setChecked(True)
		self.noShowServerTitle.stateChanged.connect(self.changedSetting)
		
		self.showChatInTitle = HTMLCheckBox(self)
		self.showChatInTitle.setHtml(f"Show <b>active subwindow</b> in <b>window title</b>")
		if config.DISPLAY_ACTIVE_SUBWINDOW_IN_TITLE: self.showChatInTitle.setChecked(True)
		self.showChatInTitle.stateChanged.connect(self.changedSetting)
		
		self.enableDnD = HTMLCheckBox(self)
		self.enableDnD.setHtml(f"Enable <b>drag-and-drop</b> for plugins and scripts")
		if config.DRAG_AND_DROP_MAIN_APPLICATION: self.enableDnD.setChecked(True)
		self.enableDnD.stateChanged.connect(self.changedSetting)
		
		self.managerTop = HTMLCheckBox(self)
		self.managerTop.setHtml(f"<b>Hotkey</b>, <b>ignore</b>, and <b>plugin manager</b> windows")
		if config.MANAGERS_ALWAYS_ON_TOP: self.managerTop.setChecked(True)
		self.managerTop.stateChanged.connect(self.changedSetting)

		pspacer = QLabel()
		pspacer.setFixedWidth(self.managerTop.style().pixelMetric(QStyle.PM_IndicatorWidth) * 2)

		self.managerTop2 = QLabel("always on top of application",self)

		manSecLine = QHBoxLayout()
		manSecLine.addWidget(pspacer)
		manSecLine.addWidget(self.managerTop2)

		managerTopLayout = QVBoxLayout()
		managerTopLayout.setSpacing(0)
		managerTopLayout.addWidget(self.managerTop)
		managerTopLayout.addLayout(manSecLine)

		self.showTips = HTMLCheckBox(self)
		self.showTips.setHtml(f"Show <b>tip of the day</b> at startup")
		if config.SHOW_TIPS_AT_START: self.showTips.setChecked(True)
		self.showTips.stateChanged.connect(self.changedSetting)

		self.saveLocation = HTMLCheckBox(self)
		self.saveLocation.setHtml(f"Save and restore <b>window location</b>")
		if config.SAVE_MAIN_WINDOW_LOCATION: self.saveLocation.setChecked(True)
		self.saveLocation.stateChanged.connect(self.changedSetting)

		self.appShortcuts = HTMLCheckBox(self)
		self.appShortcuts.setHtml(f"Enable <b>tool dialog shortcuts</b>")
		if config.APPLICATION_SHORTCUTS: self.appShortcuts.setChecked(True)
		self.appShortcuts.stateChanged.connect(self.changedSetting)

		self.scanLogs = HTMLCheckBox(self)
		self.scanLogs.setHtml(f"Offer to <b>backup</b> saved <b>logs</b> larger than <b>{config.LOG_WARNING_SIZE} MB</b>")
		if config.SCAN_FOR_LARGE_LOGS: self.scanLogs.setChecked(True)
		self.scanLogs.stateChanged.connect(self.changedSettingAdvanced)

		self.enableHotkeys = HTMLCheckBox(self)
		self.enableHotkeys.setHtml(f"Enable <b>subwindow hotkeys</b>")
		if config.ENABLE_HOTKEYS: self.enableHotkeys.setChecked(True)
		self.enableHotkeys.stateChanged.connect(self.changedSettingEditor)

		self.enableIgnore = HTMLCheckBox(self)
		self.enableIgnore.setHtml(f"Enable <b>ignoring users</b>")
		if config.ENABLE_IGNORE: self.enableIgnore.setChecked(True)
		self.enableIgnore.stateChanged.connect(self.changedSettingIgnore)

		if not config.ENABLE_HOTKEYS:
			if not config.ENABLE_IGNORE:
				if not config.ENABLE_PLUGINS:
					self.managerTop.setEnabled(False)
					self.managerTop2.setEnabled(False)

		misLayout = QVBoxLayout()
		misLayout.setSpacing(1)
		misLayout.addWidget(self.simpleConnect)
		misLayout.addWidget(self.showTips)
		misLayout.addWidget(self.showConnect)
		misLayout.addWidget(self.askBeforeExit)
		misLayout.addWidget(self.enableDnD)
		misLayout.addWidget(self.scanLogs)
		misLayout.addWidget(self.appShortcuts)
		misLayout.addWidget(self.enableIgnore)
		misLayout.addWidget(self.enableHotkeys)
		misLayout.addLayout(managerTopLayout)
		
		titleLayout = QVBoxLayout()
		titleLayout.setSpacing(1)
		titleLayout.addWidget(self.noAppNameTitle)
		titleLayout.addWidget(self.noShowServerTitle)
		titleLayout.addWidget(self.showTopicInTitle)
		titleLayout.addWidget(self.showChatInTitle)

		mwsLayout = QVBoxLayout()
		mwsLayout.setSpacing(1)
		mwsLayout.addWidget(self.fullScreen)
		mwsLayout.addWidget(self.alwaysOnTop)
		mwsLayout.addWidget(self.maxOnStart)
		mwsLayout.addWidget(self.saveLocation)
		
		logo = QLabel()
		pixmap = QPixmap(SPLASH_LOGO)
		pixmap = pixmap.scaled(194, 50, Qt.KeepAspectRatio, Qt.SmoothTransformation)
		logo.setPixmap(pixmap)
		logo.setAlignment(Qt.AlignCenter)

		verLayout = QVBoxLayout()
		verLayout.addStretch()
		verLayout.addWidget(QLabel(f"<center><b><big>Version {APPLICATION_VERSION}</big></b></center>"))
		verLayout.addStretch()

		logLayout = QHBoxLayout()
		logLayout.addStretch()
		logLayout.addWidget(logo)
		logLayout.addStretch()
		logLayout.addLayout(verLayout)
		logLayout.addStretch()

		self.appDescription = QLabel(f"""
			<small>
			<a href=\"{APPLICATION_WEB}\"><b>{APPLICATION_NAME}</b></a> is a free, open source <b>IRC client</b> for <b>Windows</b>, <b>Linux</b>, and <b>macOS</b>.
			Here, you can change <b>settings</b> that control almost all aspects of the application, including
			how it <b>looks</b>, <b>behaves</b>, and <b>connects and communicates with servers</b>.
			Select a <b>topic</b> in the <b>left panel</b> to view settings for that <b>topic</b>.
			For more information, please see the <b><a href="{LINK_TO_GUIDE}">{APPLICATION_NAME} User Guide</a></b>,
			included in your installation. To open the <b><a href="{LINK_TO_GUIDE}">User Guide</a></b>, click the link
			or open it from the <b>{config.MAIN_MENU_HELP_NAME}</b> menu.
			Settings are not <b>saved</b> or <b>applied</b> until the <b>Apply</b> or <b>Apply & Restart</b> button is clicked.
			</small>
			
			""")
		self.appDescription.setWordWrap(True)
		self.appDescription.setAlignment(Qt.AlignJustify)
		self.appDescription.setOpenExternalLinks(True)

		applicationLayout = QVBoxLayout()
		applicationLayout.setSpacing(0)
		applicationLayout.addLayout(logLayout)
		applicationLayout.addWidget(QLabel(' '))
		applicationLayout.addWidget(self.appDescription)
		applicationLayout.addStretch()
		applicationLayout.addWidget(textSeparatorLabel(self,"<b>main window settings</b>"))
		applicationLayout.addLayout(mwsLayout)
		applicationLayout.addLayout(titleLayout)
		applicationLayout.addStretch()
		applicationLayout.addWidget(textSeparatorLabel(self,"<b>application settings</b>"))
		applicationLayout.addLayout(misLayout)
		applicationLayout.addStretch()

		self.applicationPage.setLayout(applicationLayout)

		# Appearance page

		self.appearancePage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Appearance")
		entry.widget = self.appearancePage
		entry.setIcon(QIcon(STYLE_MENU_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.appearancePage)

		f = self.parent.app.font()
		fs = f.toString()
		pfs = fs.split(',')
		font_name = pfs[0]
		font_size = pfs[1]

		self.fontLabel = QLabel(f"&nbsp;<b>{font_name}, {font_size} pt</b>",self)

		fontButton = QPushButton("")
		fontButton.clicked.connect(self.menuFont)
		fontButton.setAutoDefault(False)

		fontDefault = QPushButton(" Default font ")
		fontDefault.clicked.connect(self.setFontDefault)
		fm = QFontMetrics(self.font())
		fheight = fm.height()
		fontDefault.setFixedHeight(fheight + SETTINGS_BUTTON_ADDON_SIZE)
		fontDefault.setAutoDefault(False)
		fontDefault.setToolTip("Reset to default")

		fm = QFontMetrics(self.font())
		fheight = fm.height()
		fontButton.setFixedSize(fheight + SETTINGS_BUTTON_ADDON_SIZE,fheight + SETTINGS_BUTTON_ADDON_SIZE)
		fontButton.setIcon(QIcon(FONT_ICON))
		fontButton.setToolTip("Change font")

		fontLayout = QHBoxLayout()
		fontLayout.addWidget(fontButton)
		fontLayout.addWidget(self.fontLabel)
		fontLayout.addStretch()
		fontLayout.addWidget(fontDefault)

		self.qtStyle = QComboBox(self)
		self.qtStyle.addItem(config.QT_WINDOW_STYLE)
		for s in QT_STYLES:
			if s==config.QT_WINDOW_STYLE: continue
			self.qtStyle.addItem(s)
		self.qtStyle.currentIndexChanged.connect(self.styleChange)

		styleLayout = QHBoxLayout()
		styleLayout.addWidget(QLabel("Widget Style: "))
		styleLayout.addWidget(self.qtStyle)
		styleLayout.addStretch()

		self.darkDescription = QLabel("""
			<small><center>
			Enabling <b>dark mode</b> requires a <b>restart</b> of the application.
			</center></small>
			""")
		self.darkDescription.setWordWrap(True)
		self.darkDescription.setAlignment(Qt.AlignJustify)

		self.darkMode = HTMLCheckBox(self)
		self.darkMode.setHtml(f"Enable dark mode")
		if config.DARK_MODE: self.darkMode.setChecked(True)
		self.darkMode.stateChanged.connect(self.settingForceRestart)

		self.forceDefault = HTMLCheckBox(self)
		self.forceDefault.setHtml(f"Chat displays")
		if config.FORCE_DEFAULT_STYLE: self.forceDefault.setChecked(True)
		self.forceDefault.stateChanged.connect(self.changeSettingStyle)

		self.notInputWidget = HTMLCheckBox(self)
		self.notInputWidget.setHtml(f"Text input widgets")
		if config.DO_NOT_APPLY_STYLE_TO_INPUT_WIDGET: self.notInputWidget.setChecked(True)
		self.notInputWidget.stateChanged.connect(self.changeSettingStyle)

		self.notUserlist = HTMLCheckBox(self)
		self.notUserlist.setHtml(f"Userlists")
		if config.DO_NOT_APPLY_STYLE_TO_USERLIST: self.notUserlist.setChecked(True)
		self.notUserlist.stateChanged.connect(self.changeSettingStyle)

		if config.FORCE_DEFAULT_STYLE:
			self.notInputWidget.setEnabled(False)
			self.notUserlist.setEnabled(False)

		self.noStyles = HTMLCheckBox(self)
		self.noStyles.setHtml(f"Do not use text styles in chat displays")
		if config.DO_NOT_APPLY_STYLES_TO_TEXT: self.noStyles.setChecked(True)
		self.noStyles.stateChanged.connect(self.changedSettingRerender)
	
		app1Layout = QHBoxLayout()
		app1Layout.addStretch()
		app1Layout.addLayout(styleLayout)
		app1Layout.addStretch()

		app2Layout = QHBoxLayout()
		app2Layout.addStretch()
		app2Layout.addWidget(self.darkMode)
		app2Layout.addStretch()

		forceLayout = QHBoxLayout()
		forceLayout.setSpacing(0)
		forceLayout.addStretch()
		forceLayout.addWidget(self.forceDefault)
		forceLayout.addStretch()
		forceLayout.addWidget(self.notInputWidget)
		forceLayout.addStretch()
		forceLayout.addWidget(self.notUserlist)
		forceLayout.addStretch()

		self.forceMono = HTMLCheckBox(self)
		self.forceMono.setHtml(f"Force monospace rendering of all message text")
		if config.FORCE_MONOSPACE_RENDERING: self.forceMono.setChecked(True)
		self.forceMono.stateChanged.connect(self.changedSettingRerender)
		
		self.enableStyle = HTMLCheckBox(self)
		self.enableStyle.setHtml(f"Enable text style editor")
		if config.ENABLE_STYLE_EDITOR: self.enableStyle.setChecked(True)
		self.enableStyle.stateChanged.connect(self.changedSetting)

		self.padLengthLabel = QLabel("Nickname padding in chat displays: ")
		self.padLengthLabelSpec = QLabel(" characters")
		self.padLength = QSpinBox()
		self.padLength.setRange(MINIMUM_NICK_PADDING,MAXIMUM_NICK_PADDING)
		self.padLength.setValue(self.nicknamePadLength)
		self.padLength.valueChanged.connect(self.updatePadLength)

		padLayout = QHBoxLayout()
		padLayout.addWidget(self.padLengthLabel)
		padLayout.addWidget(self.padLength)
		padLayout.addWidget(self.padLengthLabelSpec)
		padLayout.addStretch()

		self.elideNick = HTMLCheckBox(self)
		self.elideNick.setHtml(f"Elide long nicknames")
		if config.ELIDE_LONG_NICKNAMES_IN_CHAT_DISPLAY: self.elideNick.setChecked(True)
		self.elideNick.stateChanged.connect(self.changedSettingRerender)

		self.noPadding = HTMLCheckBox(self)
		self.noPadding.setHtml(f"Do not pad nicknames")
		if config.STRIP_NICKNAME_PADDING_FROM_DISPLAY: self.noPadding.setChecked(True)
		self.noPadding.stateChanged.connect(self.changedSettingRerenderPad)

		mLayout = QVBoxLayout()
		mLayout.setSpacing(0)
		mLayout.addWidget(self.enableStyle)
		mLayout.addWidget(self.noStyles)
		mLayout.addWidget(self.forceMono)

		nLayout1 = QHBoxLayout()
		nLayout1.addWidget(self.elideNick)
		nLayout1.addStretch()
		nLayout1.addWidget(self.noPadding)
		nLayout1.addStretch()

		nLayout = QVBoxLayout()
		nLayout.setSpacing(0)
		nLayout.addLayout(nLayout1)
		nLayout.addLayout(padLayout)

		self.inputCursorLabel = QLabel("Input widget cursor width: ")
		self.inputCursorLabelSpec = QLabel(" pixels")
		self.inputCursor = QSpinBox()
		self.inputCursor.setRange(MINIMUM_CURSOR_WIDTH,MAXIMUM_CURSOR_WIDTH)
		self.inputCursor.setValue(self.INPUT_CURSOR_WIDTH)
		self.inputCursor.valueChanged.connect(self.updateinputCursor)

		cursorLayout = QHBoxLayout()
		cursorLayout.addWidget(self.inputCursorLabel)
		cursorLayout.addWidget(self.inputCursor)
		cursorLayout.addWidget(self.inputCursorLabelSpec)
		cursorLayout.addStretch()

		self.cursorBlink = QCheckBox("Cursors blink every",self)
		if config.CURSOR_BLINK: self.cursorBlink.setChecked(True)
		self.cursorBlink.stateChanged.connect(self.changedSetting)

		self.blinkRateSpec = QLabel(" milliseconds")
		self.blinkRate = QSpinBox()
		self.blinkRate.setRange(1,9999)
		self.blinkRate.setValue(self.CURSOR_BLINK_RATE)
		self.blinkRate.valueChanged.connect(self.updateBlinkRate)

		blinkLayout = QHBoxLayout()
		blinkLayout.addWidget(self.cursorBlink)
		blinkLayout.addWidget(self.blinkRate)
		blinkLayout.addWidget(self.blinkRateSpec)

		cursLayout = QVBoxLayout()
		cursLayout.setSpacing(0)
		cursLayout.addLayout(blinkLayout)
		cursLayout.addLayout(cursorLayout)

		self.backgroundLabel = QLabel(f" ",self)

		if config.CUSTOM_MDI_BACKGROUND=="":
			self.backgroundLabel.setText("&nbsp;<b>Default image</b>")
		else:
			lt = elide_text(os.path.basename(config.CUSTOM_MDI_BACKGROUND),20)
			self.backgroundLabel.setText(f"&nbsp;<b>{lt}</b>")

		backgroundButton = QPushButton("")
		backgroundButton.clicked.connect(self.getBackground)
		backgroundButton.setAutoDefault(False)

		backgroundDefault = QPushButton(" Default image ")
		backgroundDefault.clicked.connect(self.backgroundDefault)
		fm = QFontMetrics(self.font())
		fheight = fm.height()
		backgroundDefault.setFixedHeight(fheight + SETTINGS_BUTTON_ADDON_SIZE)
		backgroundDefault.setAutoDefault(False)
		backgroundDefault.setToolTip("Reset to default")

		fm = QFontMetrics(self.font())
		fheight = fm.height()
		backgroundButton.setFixedSize(fheight + SETTINGS_BUTTON_ADDON_SIZE,fheight + SETTINGS_BUTTON_ADDON_SIZE)
		backgroundButton.setIcon(QIcon(IMAGE_ICON))
		backgroundButton.setToolTip("Change background")

		backgroundLayout = QHBoxLayout()
		backgroundLayout.addWidget(backgroundButton)
		backgroundLayout.addWidget(self.backgroundLabel)
		backgroundLayout.addStretch()
		backgroundLayout.addWidget(backgroundDefault)

		self.scaleMDI = QRadioButton("Scaled")
		self.scaleMDI.toggled.connect(self.selScale)

		self.centerMDI = QRadioButton("Centered")
		self.centerMDI.toggled.connect(self.selCenter)

		self.tileMDI = QRadioButton("Tiled")
		self.tileMDI.toggled.connect(self.selTile)

		if config.MDI_BACKGROUND_IMAGE_STYLE=="scale": self.scaleMDI.setChecked(True)
		if config.MDI_BACKGROUND_IMAGE_STYLE=="center": self.centerMDI.setChecked(True)
		if config.MDI_BACKGROUND_IMAGE_STYLE=="tile": self.tileMDI.setChecked(True)

		if config.CUSTOM_MDI_BACKGROUND=='':
			self.scaleMDI.setEnabled(False)
			self.centerMDI.setEnabled(False)
			self.tileMDI.setEnabled(False)

		self.fontKernLabel = QLabel("<a href=\"https://en.wikipedia.org/wiki/Kerning\"><b>Font kerning</b></a> at ")
		self.fontKernLabelSpec = QLabel("% of normal")
		self.fontKern = QSpinBox()
		self.fontKern.setRange(MINIMUM_FONT_KERNING,MAXIMUM_FONT_KERNING)
		self.fontKern.setValue(self.FONT_KERNING)
		self.fontKern.valueChanged.connect(self.updateKern)

		kernDefault = QPushButton(" Default kerning ")
		kernDefault.clicked.connect(self.setKernDefault)
		fm = QFontMetrics(self.font())
		fheight = fm.height()
		kernDefault.setFixedHeight(fheight + SETTINGS_BUTTON_ADDON_SIZE)
		kernDefault.setAutoDefault(False)
		kernDefault.setToolTip("Reset to default")

		kernLayout = QHBoxLayout()
		kernLayout.addWidget(self.fontKernLabel)
		kernLayout.addWidget(self.fontKern)
		kernLayout.addWidget(self.fontKernLabelSpec)
		kernLayout.addStretch()
		kernLayout.addWidget(kernDefault)

		self.kernChat = HTMLCheckBox(self)
		self.kernChat.setHtml(f"Set font kerning only for chat displays")
		if config.ONLY_SET_KERNING_TO_CHAT: self.kernChat.setChecked(True)
		self.kernChat.stateChanged.connect(self.changedSettingChatKern)

		kcLayout = QHBoxLayout()
		kcLayout.addStretch()
		kcLayout.addWidget(self.kernChat)
		kcLayout.addStretch()

		mdiOpts = QHBoxLayout()
		mdiOpts.addStretch()
		mdiOpts.addWidget(self.scaleMDI)
		mdiOpts.addWidget(self.centerMDI)
		mdiOpts.addWidget(self.tileMDI)
		mdiOpts.addStretch()
		
		appearanceLayout = QVBoxLayout()
		appearanceLayout.setSpacing(0)
		appearanceLayout.addWidget(textSeparatorLabel(self,"<b>font settings</b>"))
		appearanceLayout.addLayout(fontLayout)
		appearanceLayout.addStretch()
		appearanceLayout.addLayout(kernLayout)
		appearanceLayout.addStretch()
		appearanceLayout.addLayout(kcLayout)
		appearanceLayout.addStretch()
		appearanceLayout.addWidget(textSeparatorLabel(self,"<b>dark mode</b>"))
		appearanceLayout.addWidget(self.darkDescription)
		appearanceLayout.addStretch()
		appearanceLayout.addLayout(app2Layout)
		appearanceLayout.addStretch()
		appearanceLayout.addWidget(textSeparatorLabel(self,"<b>widget style</b>"))
		appearanceLayout.addLayout(app1Layout)
		appearanceLayout.addStretch()
		appearanceLayout.addWidget(textSeparatorLabel(self,"<b>workspace background image</b>"))
		appearanceLayout.addLayout(backgroundLayout)
		appearanceLayout.addStretch()
		appearanceLayout.addLayout(mdiOpts)
		appearanceLayout.addStretch()
		appearanceLayout.addWidget(textSeparatorLabel(self,"<b>force default text style on...</b>"))
		appearanceLayout.addLayout(forceLayout)
		appearanceLayout.addStretch()
		appearanceLayout.addWidget(textSeparatorLabel(self,"<b>nickname display settings</b>"))
		appearanceLayout.addLayout(nLayout)
		appearanceLayout.addStretch()
		appearanceLayout.addWidget(textSeparatorLabel(self,"<b>cursor settings</b>"))
		appearanceLayout.addLayout(cursLayout)
		appearanceLayout.addStretch()
		appearanceLayout.addWidget(textSeparatorLabel(self,"<b>miscellaneous settings</b>"))
		appearanceLayout.addLayout(mLayout)
		appearanceLayout.addStretch()

		self.appearancePage.setLayout(appearanceLayout)

		# User page

		self.userPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("User")
		entry.widget = self.userPage
		entry.setIcon(QIcon(USER_MENU_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.userPage)

		if config.PREVENT_ILLEGAL_NICKNAMES:
			self.nick = QNickEdit(user.NICKNAME)
			self.alternative = QNickEdit(user.ALTERNATE)
		else:
			self.nick = QNoSpaceLineEdit(user.NICKNAME)
			self.alternative = QNoSpaceLineEdit(user.ALTERNATE)
		self.username = QNoSpaceLineEdit(user.USERNAME)
		self.realname = QRealnameEdit(user.REALNAME)
		self.userinfo = QLineEdit(user.USERINFO)
		self.finger = QLineEdit(user.FINGER)

		self.nick.textChanged.connect(self.changeUser)
		self.alternative.textChanged.connect(self.changeUser)
		self.username.textChanged.connect(self.changeUser)
		self.realname.textChanged.connect(self.changeUser)
		self.userinfo.textChanged.connect(self.changeUserInfor)
		self.finger.textChanged.connect(self.changeUserInfor)

		font = self.font()
		font.setBold(True)

		self.nickLabel = QLabel("Nickname ")
		self.nickLabel.setFont(font)
		self.alternateLabel = QLabel("Alternate ")
		self.alternateLabel.setFont(font)
		self.usernameLabel = QLabel("Username ")
		self.usernameLabel.setFont(font)
		self.realnameLabel = QLabel("Realname ")
		self.realnameLabel.setFont(font)

		udataLayout = QFormLayout()
		udataLayout.addRow(self.nickLabel,self.nick)
		udataLayout.addRow(self.alternateLabel,self.alternative)
		udataLayout.addRow(self.usernameLabel,self.username)
		udataLayout.addRow(self.realnameLabel,self.realname)

		self.uinfoLabel = QLabel("<b><code>USERINFO</code></b>&nbsp;")
		self.finLabel = QLabel("<b><code>FINGER</code></b>&nbsp;")

		ctcpLayout = QFormLayout()
		ctcpLayout.addRow(self.uinfoLabel,self.userinfo)
		ctcpLayout.addRow(self.finLabel,self.finger)

		self.userDescription = QLabel(f"""
			<small>
			These settings will be used as the defaults in the <b>connection dialog</b>.
			Changes to <b>Nickname</b>, <b>Username</b>, and <b>Realname</b> will not be reflected in any
			current connections. <b>Alternate</b> is completely optional.
			</small>
			""")
		self.userDescription.setWordWrap(True)
		self.userDescription.setAlignment(Qt.AlignJustify)

		self.ctcpDescription = QLabel(f"""
			<small>
			Control how <b>{APPLICATION_NAME}</b> responds to and displays <b><code>CTCP</code></b> queries here.
			Changes to <b><code>USERINFO</code></b> and <b><code>FINGER</code></b> replies will be used immediately.
			Both of these values are optional; if not set to a value, <b>{APPLICATION_NAME}</b>
			will not reply to the <b><code>CTCP</code></b> query.
			</small>
			""")
		self.ctcpDescription.setWordWrap(True)
		self.ctcpDescription.setAlignment(Qt.AlignJustify)

		self.noEnviron = HTMLCheckBox(self)
		self.noEnviron.setHtml(f"Do not show environment in <b><code>CTCP VERSION</code></b>")
		if config.NO_ENVIRONMENT_IN_CTCP_REPLIES: self.noEnviron.setChecked(True)
		self.noEnviron.stateChanged.connect(self.changedSetting)
		
		self.noVersion = HTMLCheckBox(self)
		self.noVersion.setHtml(f"Do not reply to <b><code>CTCP VERSION</code></b> queries")
		if config.DO_NOT_REPLY_TO_CTCP_VERSION: self.noVersion.setChecked(True)
		self.noVersion.stateChanged.connect(self.changedSettingVersion)

		if config.DO_NOT_REPLY_TO_CTCP_VERSION:
			self.noEnviron.setEnabled(False)

		self.noSource = HTMLCheckBox(self)
		self.noSource.setHtml(f"Do not reply to <b><code>CTCP SOURCE</code></b> queries")
		if config.DO_NOT_REPLY_TO_CTCP_SOURCE: self.noSource.setChecked(True)
		self.noSource.stateChanged.connect(self.changedSetting)

		self.resetHistory = SmallButton("Connection history")
		self.resetHistory.clicked.connect(self.deleteHistory)
		self.resetHistory.setAutoDefault(False)

		self.resetSasl = SmallButton("SASL accounts")
		self.resetSasl.clicked.connect(self.deleteSasl)
		self.resetSasl.setAutoDefault(False)

		self.resetConnection = SmallButton("Connection scripts")
		self.resetConnection.clicked.connect(self.deleteConnection)
		self.resetConnection.setAutoDefault(False)

		self.resetLast = SmallButton("Last server connection")
		self.resetLast.clicked.connect(self.deleteLast)
		self.resetLast.setAutoDefault(False)

		self.resetProfiles = SmallButton("Server profiles")
		self.resetProfiles.clicked.connect(self.deleteProfile)
		self.resetProfiles.setAutoDefault(False)

		bdLayout1 = QHBoxLayout()
		bdLayout1.setSpacing(0)
		bdLayout1.addWidget(self.resetLast)
		bdLayout1.addWidget(self.resetHistory)

		bdLayout2 = QHBoxLayout()
		bdLayout2.setSpacing(0)
		bdLayout2.addWidget(self.resetSasl)
		bdLayout2.addWidget(self.resetConnection)

		bdLayout = QVBoxLayout()
		bdLayout.setSpacing(0)
		bdLayout.addLayout(bdLayout1)
		bdLayout.addLayout(bdLayout2)
		bdLayout.addWidget(self.resetProfiles)

		self.useProfiles = HTMLCheckBox(self)
		self.useProfiles.setHtml(f"Always use server profiles for connections")
		if config.ALWAYS_USE_SERVER_PROFILES: self.useProfiles.setChecked(True)
		self.useProfiles.stateChanged.connect(self.changedSetting)

		profLayout = QHBoxLayout()
		profLayout.addStretch()
		profLayout.addWidget(self.useProfiles)
		profLayout.addStretch()

		self.notifyCTCP = HTMLCheckBox(self)
		self.notifyCTCP.setHtml(f"Notify when a <b><code>CTCP</code></b> query is received")
		if config.NOTIFY_ON_CTCP_REQUESTS: self.notifyCTCP.setChecked(True)
		self.notifyCTCP.stateChanged.connect(self.changedSetting)

		self.noCTCP = HTMLCheckBox(self)
		self.noCTCP.setHtml(f"Do not reply to <b><code>CTCP</code></b> queries")
		if config.DO_NOT_RESPOND_TO_CTCP: self.noCTCP.setChecked(True)
		self.noCTCP.stateChanged.connect(self.changedSettingCTCP)

		self.showFullUser = HTMLCheckBox(self)
		self.showFullUser.setHtml(f"Show full user data in <b><code>CTCP</code></b> replies")
		if config.SHOW_FULL_USER_IN_CTCP_REPLY: self.showFullUser.setChecked(True)
		self.showFullUser.stateChanged.connect(self.changedSetting)

		if config.DO_NOT_RESPOND_TO_CTCP:
			self.noSource.setEnabled(False)
			self.noVersion.setEnabled(False)
			self.noEnviron.setEnabled(False)
			self.uinfoLabel.setEnabled(False)
			self.userinfo.setEnabled(False)
			self.finLabel.setEnabled(False)
			self.finger.setEnabled(False)

		userLayout = QVBoxLayout()
		userLayout.setSpacing(0)
		userLayout.addWidget(textSeparatorLabel(self,"<b>user settings</b>"))
		userLayout.addWidget(self.userDescription)
		userLayout.addWidget(QLabel(' '))
		userLayout.addLayout(udataLayout)
		userLayout.addStretch()
		userLayout.addWidget(textSeparatorLabel(self,"<b>server profiles</b>"))
		userLayout.addLayout(profLayout)
		userLayout.addStretch()
		userLayout.addWidget(textSeparatorLabel(self,"<b><code>CTCP</code> settings</b>"))
		userLayout.addWidget(self.ctcpDescription)
		userLayout.addWidget(QLabel(' '))
		userLayout.addLayout(ctcpLayout)
		userLayout.addStretch()
		userLayout.addWidget(self.notifyCTCP)
		userLayout.addWidget(self.showFullUser)
		userLayout.addWidget(self.noCTCP)
		userLayout.addWidget(self.noSource)
		userLayout.addWidget(self.noVersion)
		userLayout.addWidget(self.noEnviron)
		userLayout.addStretch()
		userLayout.addWidget(textSeparatorLabel(self,"<b>delete stored user settings</b>"))
		userLayout.addLayout(bdLayout)
		userLayout.addStretch()

		self.userPage.setLayout(userLayout)

		# Connection page

		self.connectionsPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Connections")
		entry.widget = self.connectionsPage
		entry.setIcon(QIcon(SERVER_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.connectionsPage)

		self.askBeforeDisconnect = HTMLCheckBox(self)
		self.askBeforeDisconnect.setHtml(f"Ask before disconnecting")
		if config.ASK_BEFORE_DISCONNECT: self.askBeforeDisconnect.setChecked(True)
		self.askBeforeDisconnect.stateChanged.connect(self.changedSetting)

		self.askBeforeReconnect = HTMLCheckBox(self)
		self.askBeforeReconnect.setHtml(f"Ask before reconnecting")
		if config.ASK_BEFORE_RECONNECT: self.askBeforeReconnect.setChecked(True)
		self.askBeforeReconnect.stateChanged.connect(self.changedSetting)

		self.notifyOnLostConnection = HTMLCheckBox(self)
		self.notifyOnLostConnection.setHtml(f"Notify on lost/failed connection")
		if config.NOTIFY_ON_LOST_OR_FAILED_CONNECTION: self.notifyOnLostConnection.setChecked(True)
		self.notifyOnLostConnection.stateChanged.connect(self.changedSetting)

		self.promptFail = HTMLCheckBox(self)
		self.promptFail.setHtml(f"Prompt for new server on connection failure")
		if config.PROMPT_ON_FAILED_CONNECTION: self.promptFail.setChecked(True)
		self.promptFail.stateChanged.connect(self.changedSetting)
		
		self.showList = HTMLCheckBox(self)
		self.showList.setHtml(f"Show channel list dialog on connection")
		if config.SHOW_CHANNEL_LIST_ON_CONNECT: self.showList.setChecked(True)
		self.showList.stateChanged.connect(self.changedSetting)

		if not config.REQUEST_CHANNEL_LIST_ON_CONNECTION: self.showList.setEnabled(False)

		self.requestList = HTMLCheckBox(self)
		self.requestList.setHtml(f"Fetch channel list from server on connection")
		if config.REQUEST_CHANNEL_LIST_ON_CONNECTION: self.requestList.setChecked(True)
		self.requestList.stateChanged.connect(self.changedSettingList)
		
		self.autoHostmasks = HTMLCheckBox(self)
		self.autoHostmasks.setHtml(f"Automatically fetch hostmask data from server")
		if config.GET_HOSTMASKS_ON_CHANNEL_JOIN: self.autoHostmasks.setChecked(True)
		self.autoHostmasks.stateChanged.connect(self.changedSettingHostmask)

		self.autoBots = HTMLCheckBox(self)
		self.autoBots.setHtml(f"Automatically fetch user bot status from server")
		if config.GET_BOTS_ON_CHANNEL_JOIN: self.autoBots.setChecked(True)
		self.autoBots.stateChanged.connect(self.changedSettingHostmask)

		self.showNetLinks = HTMLCheckBox(self)
		self.showNetLinks.setHtml(f"Show known links to network homepages")
		if config.SHOW_LINKS_TO_NETWORK_WEBPAGES: self.showNetLinks.setChecked(True)
		self.showNetLinks.stateChanged.connect(self.changedSettingStatusBar)

		self.accelFetch = HTMLCheckBox(self)
		self.accelFetch.setHtml(f"Accelerate fetching if list has ")
		if config.ACCELERATE_SERVER_FETCH: self.accelFetch.setChecked(True)
		self.fetchAccelLabelSpec = QLabel("<big><b>+</b></big> users")
		self.fetchAccel = QSpinBox()
		self.fetchAccel.setRange(25,200)
		self.fetchAccel.setValue(self.ACCELERATE_SERVER_FETCH_TRIGGER)
		self.fetchAccel.valueChanged.connect(self.updateAccel)

		accelLayout = QHBoxLayout()
		accelLayout.addWidget(self.accelFetch)
		accelLayout.addWidget(self.fetchAccel)
		accelLayout.addWidget(self.fetchAccelLabelSpec)
		accelLayout.addStretch()
		
		self.fetchFreqLabel = QLabel("Fetch user data every ")
		self.fetchFreqLabelSpec = QLabel(" seconds")
		self.fetchFreq = QSpinBox()
		self.fetchFreq.setRange(1,9999)
		self.fetchFreq.setValue(self.USER_DATA_FETCH_FREQUENCY)
		self.fetchFreq.valueChanged.connect(self.updateFreq)

		freqLayout = QHBoxLayout()
		freqLayout.addWidget(self.fetchFreqLabel)
		freqLayout.addWidget(self.fetchFreq)
		freqLayout.addWidget(self.fetchFreqLabelSpec)
		freqLayout.addStretch()

		if not config.GET_HOSTMASKS_ON_CHANNEL_JOIN and not config.GET_BOTS_ON_CHANNEL_JOIN:
			self.fetchFreqLabel.setEnabled(False)
			self.fetchFreq.setEnabled(False)
			self.fetchFreqLabelSpec.setEnabled(False)
			self.accelFetch.setEnabled(False)
			self.fetchAccel.setEnabled(False)
			self.fetchAccelLabelSpec.setEnabled(False)

		self.delayReconnect = QCheckBox("Delay automatic reconnection by",self)
		if config.DELAY_AUTO_RECONNECTION: self.delayReconnect.setChecked(True)
		self.delayReconnect.stateChanged.connect(self.changedSettingDelay)

		self.delayTimeLabelSpec = QLabel(" seconds")
		self.delayTime = QSpinBox()
		self.delayTime.setRange(1,9999)
		self.delayTime.setValue(self.RECONNECTION_DELAY)
		self.delayTime.valueChanged.connect(self.updateDelay)

		delayLayout = QHBoxLayout()
		delayLayout.addWidget(self.delayReconnect)
		delayLayout.addWidget(self.delayTime)
		delayLayout.addWidget(self.delayTimeLabelSpec)
		delayLayout.addStretch()

		if not config.DELAY_AUTO_RECONNECTION:
			self.delayTime.setEnabled(False)

		self.saveHistory = HTMLCheckBox(self)
		self.saveHistory.setHtml(f"Save connection history")
		if config.SAVE_CONNECTION_HISTORY: self.saveHistory.setChecked(True)
		self.saveHistory.stateChanged.connect(self.changedSetting)

		self.notifyRepeated = HTMLCheckBox(self)
		self.notifyRepeated.setHtml(f"Notify on repeated failed reconnections")
		if config.NOTIFY_ON_REPEATED_FAILED_RECONNECTIONS: self.notifyRepeated.setChecked(True)
		self.notifyRepeated.stateChanged.connect(self.changedSetting)

		self.automaticList = QCheckBox("Refresh channel list every",self)
		if config.AUTOMATICALLY_REFRESH_CHANNEL_LIST: self.automaticList.setChecked(True)
		self.automaticList.stateChanged.connect(self.changedSettingListTime)

		self.listInterval = QComboBox(self)
		added = False
		if config.REFRESH_CHANNEL_LIST==60:
			self.listInterval.addItem("hour")
			added = True
		if config.REFRESH_CHANNEL_LIST==120:
			self.listInterval.addItem("2 hours")
			added = True
		if config.REFRESH_CHANNEL_LIST==180:
			self.listInterval.addItem("3 hours")
			added = True
		if config.REFRESH_CHANNEL_LIST==240:
			self.listInterval.addItem("4 hours")
			added = True
		if config.REFRESH_CHANNEL_LIST==480:
			self.listInterval.addItem("8 hours")
			added = True
		if added==False: self.listInterval.addItem(f"{config.REFRESH_CHANNEL_LIST} minutes")
		if config.REFRESH_CHANNEL_LIST!=60: self.listInterval.addItem("1 hour")
		if config.REFRESH_CHANNEL_LIST!=120: self.listInterval.addItem("2 hours")
		if config.REFRESH_CHANNEL_LIST!=180: self.listInterval.addItem("3 hours")
		if config.REFRESH_CHANNEL_LIST!=240: self.listInterval.addItem("4 hours")
		if config.REFRESH_CHANNEL_LIST!=480: self.listInterval.addItem("8 hours")
		self.listInterval.currentIndexChanged.connect(self.intervalList)

		refreshLayout = QHBoxLayout()
		refreshLayout.addWidget(self.automaticList)
		refreshLayout.addWidget(self.listInterval)
		refreshLayout.addStretch()

		if not config.AUTOMATICALLY_REFRESH_CHANNEL_LIST:
			self.listInterval.setEnabled(False)

		self.failSasl = HTMLCheckBox(self)
		self.failSasl.setHtml(f"Disconnect on <b><code>SASL</code></b> authentication failure")
		if config.DISCONNECT_ON_SASL_FAIL: self.failSasl.setChecked(True)
		self.failSasl.stateChanged.connect(self.changedSetting)

		self.doConnectionTimeout = QCheckBox("Disconnect if registration takes more than",self)
		if config.TIMEOUT_CONNECTIONS: self.doConnectionTimeout.setChecked(True)
		self.doConnectionTimeout.stateChanged.connect(self.changedSettingRegisDisco)

		self.timeoutLengthSpec = QLabel(" seconds to complete")
		self.timeoutLength = QSpinBox()
		self.timeoutLength.setRange(1,9999)
		self.timeoutLength.setValue(self.CONNECTION_TIMEOUT)
		self.timeoutLength.valueChanged.connect(self.updateConnectionTimeout)

		if not config.TIMEOUT_CONNECTIONS:
			self.timeoutLength.setEnabled(False)

		self.useSasl = HTMLCheckBox(self)
		self.useSasl.setHtml(f"Always use <b><code>SASL</code></b> logins")
		if config.ALWAYS_USE_SASL_LOGINS: self.useSasl.setChecked(True)
		self.useSasl.stateChanged.connect(self.changedSetting)

		self.connectMultiple = HTMLCheckBox(self)
		self.connectMultiple.setHtml(f"Ask before connecting to a server more than once")
		if config.ASK_BEFORE_MULTIPLE_CONNECTIONS: self.connectMultiple.setChecked(True)
		self.connectMultiple.stateChanged.connect(self.changedSetting)

		self.useHeartbeat = QCheckBox("Ping server every",self)
		if config.USE_KEEPALIVE_HEARTBEAT: self.useHeartbeat.setChecked(True)
		self.useHeartbeat.stateChanged.connect(self.changedSettingHeartbeat)

		self.heartbeatLabelSpec = QLabel(" seconds")
		self.heartbeatLength = QSpinBox()
		self.heartbeatLength.setRange(MINIMUM_HEARTBEAT,MAXIMUM_HEARTBEAT)
		self.heartbeatLength.setValue(self.heartbeat)
		self.heartbeatLength.valueChanged.connect(self.updateHeartbeat)

		if not config.USE_KEEPALIVE_HEARTBEAT:
			self.heartbeatLength.setEnabled(False)

		self.maxChatLabel = QLabel("Maximum message length: ")
		self.maxChatLabelSpec = QLabel(" characters")
		self.maxChat = QSpinBox()
		self.maxChat.setRange(MINIMUM_CHAT_LENGTH_TRIGGER,MAXIMUM_CHAT_LENGTH_TRIGGER)
		self.maxChat.setValue(self.IRC_MAX_PAYLOAD_LENGTH)
		self.maxChat.valueChanged.connect(self.updateMaxChat)

		maxLayout = QHBoxLayout()
		maxLayout.addWidget(self.maxChatLabel)
		maxLayout.addWidget(self.maxChat)
		maxLayout.addWidget(self.maxChatLabelSpec)
		maxLayout.addStretch()

		self.floodProtection = HTMLCheckBox(self)
		self.floodProtection.setHtml(f"Split up very long messages")
		if config.FLOOD_PROTECTION_FOR_LONG_MESSAGES: self.floodProtection.setChecked(True)
		self.floodProtection.stateChanged.connect(self.changedSettingFlood)

		if not config.FLOOD_PROTECTION_FOR_LONG_MESSAGES:
			self.maxChatLabel.setEnabled(False)
			self.maxChat.setEnabled(False)
			self.maxChatLabelSpec.setEnabled(False)

		hbLayout = QHBoxLayout()
		hbLayout.addWidget(self.useHeartbeat)
		hbLayout.addWidget(self.heartbeatLength)
		hbLayout.addWidget(self.heartbeatLabelSpec)
		hbLayout.addStretch()

		lspacer = QLabel()
		lspacer.setFixedWidth(self.doConnectionTimeout.style().pixelMetric(QStyle.PM_IndicatorWidth) * 2)

		connTimeoutLayout1 = QHBoxLayout()
		connTimeoutLayout1.addWidget(lspacer)
		connTimeoutLayout1.addWidget(self.timeoutLength)
		connTimeoutLayout1.addWidget(self.timeoutLengthSpec)
		connTimeoutLayout1.addStretch()

		connTimeoutLayout = QVBoxLayout()
		connTimeoutLayout.setSpacing(0)
		connTimeoutLayout.addWidget(self.doConnectionTimeout)
		connTimeoutLayout.addLayout(connTimeoutLayout1)
		connTimeoutLayout.addStretch()

		csLayout = QVBoxLayout()
		csLayout.setSpacing(0)
		csLayout.addWidget(self.saveHistory)
		csLayout.addWidget(self.askBeforeDisconnect)
		csLayout.addWidget(self.notifyOnLostConnection)
		csLayout.addWidget(self.promptFail)
		csLayout.addWidget(self.askBeforeReconnect)
		csLayout.addWidget(self.notifyRepeated)
		csLayout.addWidget(self.useSasl)
		csLayout.addWidget(self.failSasl)
		csLayout.addWidget(self.showNetLinks)
		csLayout.addWidget(self.connectMultiple)
		csLayout.addLayout(connTimeoutLayout)
		csLayout.addLayout(delayLayout)
		csLayout.addLayout(hbLayout)
		csLayout.addWidget(self.floodProtection)
		csLayout.addLayout(maxLayout)

		listLayout = QVBoxLayout()
		listLayout.setSpacing(1)
		listLayout.addWidget(self.requestList)
		listLayout.addWidget(self.showList)
		listLayout.addLayout(refreshLayout)

		autoFetch = QVBoxLayout()
		autoFetch.setSpacing(0)
		autoFetch.addWidget(self.autoHostmasks)
		autoFetch.addWidget(self.autoBots)
		autoFetch.addLayout(accelLayout)
		autoFetch.addLayout(freqLayout)

		self.erroneousDescription = QLabel(f"""
			<small>
			If your <b>nickname</b> "breaks" the rules of a given <b>server</b>, this is the <b>nickname</b> that will
			be used, limited to 8 characters.
			</small>
			""")
		self.erroneousDescription.setWordWrap(True)
		self.erroneousDescription.setAlignment(Qt.AlignJustify)

		self.errNick = QErrNickEdit(config.BAD_NICKNAME_FALLBACK)

		self.errNick.textChanged.connect(self.changedErr)

		font = self.font()
		font.setBold(True)

		self.errNickLabel = QLabel("Erroneous Nickname: ")
		self.errNickLabel.setFont(font)

		eLayout = QFormLayout()
		eLayout.addRow(self.errNickLabel,self.errNick)

		errLayout = QVBoxLayout()
		errLayout.setSpacing(2)
		errLayout.addWidget(self.erroneousDescription)
		errLayout.addLayout(eLayout)

		connectionsLayout = QVBoxLayout()
		connectionsLayout.setSpacing(0)
		connectionsLayout.addWidget(textSeparatorLabel(self,"<b>connection settings</b>"))
		connectionsLayout.addLayout(csLayout)
		connectionsLayout.addStretch()
		connectionsLayout.addWidget(textSeparatorLabel(self,"<b>fetch user data from server</b>"))
		connectionsLayout.addLayout(autoFetch)
		connectionsLayout.addStretch()
		connectionsLayout.addWidget(textSeparatorLabel(self,"<b>server channel list</b>"))
		connectionsLayout.addLayout(listLayout)
		connectionsLayout.addStretch()
		connectionsLayout.addWidget(textSeparatorLabel(self,"<b>erroneous nickname fallback</b>"))
		connectionsLayout.addLayout(errLayout)
		connectionsLayout.addStretch()

		self.connectionsPage.setLayout(connectionsLayout)

		# Channels

		self.channelInfoPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Channels")
		entry.widget = self.channelInfoPage
		entry.setIcon(QIcon(CHANNEL_MENU_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.channelInfoPage)

		self.topicDisplay = HTMLCheckBox(self)
		self.topicDisplay.setHtml(f"<b>Enable channel information display</b>")
		if config.SHOW_CHANNEL_TOPIC: self.topicDisplay.setChecked(True)
		self.topicDisplay.stateChanged.connect(self.mainTopicChange)

		self.channelName = HTMLCheckBox(self)
		self.channelName.setHtml(f"Channel name")
		if config.SHOW_CHANNEL_NAME: self.channelName.setChecked(True)
		self.channelName.stateChanged.connect(self.topicChangeNameModes)

		self.channelModes = HTMLCheckBox(self)
		self.channelModes.setHtml(f"Channel modes")
		if config.SHOW_CHANNEL_MODES: self.channelModes.setChecked(True)
		self.channelModes.stateChanged.connect(self.topicChangeNameModes)

		self.channelCount = HTMLCheckBox(self)
		self.channelCount.setHtml(f"User count")
		if config.SHOW_USER_COUNT_DISPLAY: self.channelCount.setChecked(True)
		self.channelCount.stateChanged.connect(self.topicChange)

		self.channelTooltip = HTMLCheckBox(self)
		self.channelTooltip.setHtml(f"Topic in tooltip")
		if config.SHOW_TOPIC_IN_EDITOR_TOOLTIP: self.channelTooltip.setChecked(True)
		self.channelTooltip.stateChanged.connect(self.topicChange)

		self.channelColors = HTMLCheckBox(self)
		self.channelColors.setHtml(f"IRC colors in topics")
		if config.IRC_COLOR_IN_TOPICS: self.channelColors.setChecked(True)
		self.channelColors.stateChanged.connect(self.topicChange)

		self.topicEditor = HTMLCheckBox(self)
		self.topicEditor.setHtml(f"Enable topic editor")
		if config.ALLOW_TOPIC_EDIT: self.topicEditor.setChecked(True)
		self.topicEditor.stateChanged.connect(self.changedSetting)

		self.chanMode = HTMLCheckBox(self)
		self.chanMode.setHtml(f"Channel mode menu")
		if config.CHANNEL_MODE_CONTEXT_MENU: self.chanMode.setChecked(True)
		self.chanMode.stateChanged.connect(self.changeChannelModeMenu)

		self.changeChanMode = HTMLCheckBox(self)
		self.changeChanMode.setHtml(f"Set modes in menu")
		if config.CHANGE_CHANNEL_MODE_FROM_MODE_MENU: self.changeChanMode.setChecked(True)
		self.changeChanMode.stateChanged.connect(self.changedSetting)

		if not config.CHANNEL_MODE_CONTEXT_MENU: self.changeChanMode.setEnabled(False)

		if not config.SHOW_CHANNEL_TOPIC:
			self.channelName.setEnabled(False)
			self.channelCount.setEnabled(False)
			self.channelTooltip.setEnabled(False)
			self.channelColors.setEnabled(False)
			self.topicEditor.setEnabled(False)
			self.chanMode.setEnabled(False)
			self.changeChanMode.setEnabled(False)

		if not config.SHOW_CHANNEL_NAME:
			self.chanMode.setEnabled(False)
			self.channelModes.setEnabled(False)
			self.changeChanMode.setEnabled(False)

		self.channelDescription = QLabel("""
			<small>
			The <b>channel information display</b> is a bar shown at the top of
			every channel subwindow that displays the channel <b>name</b>, any <b>modes</b> set,
			the channel <b>topic</b>, and the <b>user count</b>.
			</small>
			""")
		self.channelDescription.setWordWrap(True)
		self.channelDescription.setAlignment(Qt.AlignJustify)

		cbL1 = QHBoxLayout()
		cbL1.addWidget(self.channelName)
		cbL1.addWidget(self.channelModes)
		
		cbL2 = QHBoxLayout()
		cbL2.addWidget(self.channelCount)
		cbL2.addWidget(self.channelColors)

		cbL3 = QHBoxLayout()
		cbL3.addWidget(self.channelTooltip)
		cbL3.addWidget(self.topicEditor)

		cbL4 = QHBoxLayout()
		cbL4.addWidget(self.chanMode)
		cbL4.addWidget(self.changeChanMode)

		chanButtonLayout = QVBoxLayout()
		chanButtonLayout.setSpacing(0)
		chanButtonLayout.addLayout(cbL1)
		chanButtonLayout.addLayout(cbL4)
		chanButtonLayout.addLayout(cbL2)
		chanButtonLayout.addLayout(cbL3)

		infoExist = QHBoxLayout()
		infoExist.addStretch()
		infoExist.addWidget(self.topicDisplay)
		infoExist.addStretch()

		self.nameTitleDisplay = HTMLCheckBox(self)
		self.nameTitleDisplay.setHtml(f"Channel name")
		if config.SHOW_CHANNEL_NAME_IN_SUBWINDOW_TITLE: self.nameTitleDisplay.setChecked(True)
		self.nameTitleDisplay.stateChanged.connect(self.titleChange)

		self.topicTitleDisplay = HTMLCheckBox(self)
		self.topicTitleDisplay.setHtml(f"Channel topic")
		if config.SHOW_CHANNEL_TOPIC_IN_WINDOW_TITLE: self.topicTitleDisplay.setChecked(True)
		self.topicTitleDisplay.stateChanged.connect(self.titleChange)

		self.showJoin = HTMLCheckBox(self)
		self.showJoin.setHtml(f"<b><code>JOIN</code></b>")
		if config.SHOW_CHANNEL_JOIN_MESSAGES: self.showJoin.setChecked(True)
		self.showJoin.stateChanged.connect(self.changedSettingRerender)

		self.showPart = HTMLCheckBox(self)
		self.showPart.setHtml(f"<b><code>PART</code></b>")
		if config.SHOW_CHANNEL_PART_MESSAGES: self.showPart.setChecked(True)
		self.showPart.stateChanged.connect(self.changedSettingRerender)

		self.showQuit = HTMLCheckBox(self)
		self.showQuit.setHtml(f"<b><code>QUIT</code></b>")
		if config.SHOW_CHANNEL_QUIT_MESSAGES: self.showQuit.setChecked(True)
		self.showQuit.stateChanged.connect(self.changedSettingRerender)

		self.showModes = HTMLCheckBox(self)
		self.showModes.setHtml(f"<b><code>MODE</code></b>")
		if config.SHOW_CHANNEL_MODE_CHANGE_MESSAGES: self.showModes.setChecked(True)
		self.showModes.stateChanged.connect(self.changedSettingRerender)

		self.showNicks = HTMLCheckBox(self)
		self.showNicks.setHtml(f"<b><code>NICK</code></b>")
		if config.SHOW_CHANNEL_NICK_MESSAGES: self.showNicks.setChecked(True)
		self.showNicks.stateChanged.connect(self.changedSettingRerender)

		self.showTopic = HTMLCheckBox(self)
		self.showTopic.setHtml(f"<b><code>TOPIC</code></b>")
		if config.SHOW_CHANNEL_TOPIC_MESSAGES: self.showTopic.setChecked(True)
		self.showTopic.stateChanged.connect(self.changedSettingRerender)

		cfLayout = QHBoxLayout()
		cfLayout.setSpacing(0)
		cfLayout.addWidget(self.showJoin)
		cfLayout.addWidget(self.showPart)
		cfLayout.addWidget(self.showQuit)
		cfLayout.addWidget(self.showModes)
		cfLayout.addWidget(self.showNicks)
		cfLayout.addWidget(self.showTopic)

		showCM3 = QHBoxLayout()
		showCM3.setSpacing(0)
		showCM3.addStretch()
		showCM3.addWidget(self.nameTitleDisplay)
		showCM3.addStretch()
		showCM3.addWidget(self.topicTitleDisplay)
		showCM3.addStretch()

		showCM = QVBoxLayout()
		showCM.setSpacing(0)
		showCM.addLayout(showCM3)

		self.chanShowDescription = QLabel("""
			<small>
			Deselecting one of these <b>message types</b> hides that <b>type</b> from channel chat displays. When these <b>message types</b> are received,
			they will be not be displayed, but will still be saved to logs.
			</small>
			""")
		self.chanShowDescription.setWordWrap(True)
		self.chanShowDescription.setAlignment(Qt.AlignJustify)

		self.chanTitleDescription = QLabel("""
			<small>
			What is displayed in the <b>titlebar</b> of channel subwindows can be set here. If all settings are disabled,
			no text will be displayed in the <b>titlebar</b>.
			</small>
			""")
		self.chanTitleDescription.setWordWrap(True)
		self.chanTitleDescription.setAlignment(Qt.AlignJustify)

		menuLayout = QVBoxLayout()
		menuLayout.setSpacing(0)
		menuLayout.addWidget(textSeparatorLabel(self,"<b>channel information display</b>"))
		menuLayout.addWidget(self.channelDescription)
		menuLayout.addWidget(QLabel(' '))
		menuLayout.addLayout(infoExist)
		menuLayout.addWidget(QLabel(' '))
		menuLayout.addLayout(chanButtonLayout)
		menuLayout.addWidget(QLabel(' '))
		menuLayout.addWidget(textSeparatorLabel(self,"<b>show message types in all channels</b>"))
		menuLayout.addWidget(self.chanShowDescription)
		menuLayout.addWidget(QLabel(' '))
		menuLayout.addLayout(cfLayout)
		menuLayout.addWidget(QLabel(' '))
		menuLayout.addWidget(textSeparatorLabel(self,"<b>channel subwindow titlebar</b>"))
		menuLayout.addWidget(self.chanTitleDescription)
		menuLayout.addWidget(QLabel(' '))
		menuLayout.addLayout(showCM)
		menuLayout.addStretch()

		self.channelInfoPage.setLayout(menuLayout)

		# Userlists

		self.userlistsPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Userlists")
		entry.widget = self.userlistsPage
		entry.setIcon(QIcon(USERLIST_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.userlistsPage)

		self.showUserlistLeft = HTMLCheckBox(self)
		self.showUserlistLeft.setHtml(f"Display userlist on left")
		if config.SHOW_USERLIST_ON_LEFT: self.showUserlistLeft.setChecked(True)
		self.showUserlistLeft.stateChanged.connect(self.swapUserlistSetting)

		self.plainUserLists = HTMLCheckBox(self)
		self.plainUserLists.setHtml(f"Plain text userlists, no status icons")
		if config.PLAIN_USER_LISTS: self.plainUserLists.setChecked(True)
		self.plainUserLists.stateChanged.connect(self.changedSettingRerenderUserlistsPlain)

		self.showUserlists = HTMLCheckBox(self)
		self.showUserlists.setHtml(f"<b>Enable channel userlists</b>")
		if config.SHOW_USERLIST: self.showUserlists.setChecked(True)
		self.showUserlists.stateChanged.connect(self.changedUserlistVisibility)

		self.hideScroll = HTMLCheckBox(self)
		self.hideScroll.setHtml(f"Elide long nicknames in the userlist")
		if config.HIDE_USERLIST_HORIZONTAL_SCROLLBAR: self.hideScroll.setChecked(True)
		self.hideScroll.stateChanged.connect(self.changedSettingScrollbar)

		self.noSelectUserlists = HTMLCheckBox(self)
		self.noSelectUserlists.setHtml(f"Forbid item selection")
		if config.USERLIST_ITEMS_NON_SELECTABLE: self.noSelectUserlists.setChecked(True)
		self.noSelectUserlists.stateChanged.connect(self.changedSettingRerenderUserlists)

		self.ignoreUserlist = HTMLCheckBox(self)
		self.ignoreUserlist.setHtml(f"Mark ignored users in userlists")
		if config.SHOW_IGNORE_STATUS_IN_USERLISTS: self.ignoreUserlist.setChecked(True)
		self.ignoreUserlist.stateChanged.connect(self.changedSettingRerenderUserlists)

		if not config.ENABLE_IGNORE: self.ignoreUserlist.setEnabled(False)

		self.showAwayStatus = HTMLCheckBox(self)
		self.showAwayStatus.setHtml(f"Mark away users in userlists")
		if config.SHOW_AWAY_STATUS_IN_USERLISTS: self.showAwayStatus.setChecked(True)
		self.showAwayStatus.stateChanged.connect(self.changedSettingRerenderUserlists)

		self.dcPrivate = HTMLCheckBox(self)
		self.dcPrivate.setHtml(f"Double-click user for private chat")
		if config.DOUBLECLICK_TO_OPEN_PRIVATE_CHAT: self.dcPrivate.setChecked(True)
		self.dcPrivate.stateChanged.connect(self.changedSetting)

		self.elideAway = HTMLCheckBox(self)
		self.elideAway.setHtml(f"Elide away message")
		if config.ELIDE_AWAY_MSG_IN_USERLIST_CONTEXT: self.elideAway.setChecked(True)
		self.elideAway.stateChanged.connect(self.changedSetting)

		self.elideHostmask = HTMLCheckBox(self)
		self.elideHostmask.setHtml(f"Elide hostmask")
		if config.ELIDE_HOSTMASK_IN_USERLIST_CONTEXT: self.elideHostmask.setChecked(True)
		self.elideHostmask.stateChanged.connect(self.changedSetting)

		self.ulistContext = HTMLCheckBox(self)
		self.ulistContext.setHtml(f"Enable userlist right-click menu")
		if config.USERLIST_CONTEXT_MENU: self.ulistContext.setChecked(True)
		self.ulistContext.stateChanged.connect(self.changedSettingContext)

		self.ulistWidthLabel = QLabel("Base userlist width: ")
		self.ulistWidthBox = QSpinBox()
		self.ulistWidthBox.setRange(MINIMUM_USERLIST_WIDTH,MAXIMUM_USERLIST_WIDTH)
		self.ulistWidthBox.setValue(self.USERLIST_WIDTH_IN_CHARACTERS)
		self.ulistWidthBox.valueChanged.connect(self.setUlistWidth)
		self.ulistWidthLabel2 = QLabel(" characters")

		ulistWidthLayout = QHBoxLayout()
		ulistWidthLayout.addWidget(self.ulistWidthLabel)
		ulistWidthLayout.addWidget(self.ulistWidthBox)
		ulistWidthLayout.addWidget(self.ulistWidthLabel2)
		ulistWidthLayout.addStretch()

		self.colorUserlists = HTMLCheckBox(self)
		self.colorUserlists.setHtml(f"Use custom nickname colors in userlists")
		if config.SHOW_COLORS_IN_USERLISTS: self.colorUserlists.setChecked(True)
		self.colorUserlists.stateChanged.connect(self.changedSettingRerenderUserlistsColor)

		self.underlineSelf = HTMLCheckBox(self)
		self.underlineSelf.setHtml(f"<u>Underline</u> your nickname")
		if config.UNDERLINE_SELF_IN_USERLISTS: self.underlineSelf.setChecked(True)
		self.underlineSelf.stateChanged.connect(self.changedSettingRerenderUserlists)

		self.styleSelf = HTMLCheckBox(self)
		self.styleSelf.setHtml(f"Use text style color for the your nickname")
		if config.USE_STYLE_COLOR_FOR_SELF_IN_USERLISTS: self.styleSelf.setChecked(True)
		self.styleSelf.stateChanged.connect(self.changedSettingRerenderUserlists)

		self.saveWidth = HTMLCheckBox(self)
		self.saveWidth.setHtml(f"Load and save channel userlist width")
		if config.LOAD_AND_SAVE_USERLIST_WIDTH: self.saveWidth.setChecked(True)
		self.saveWidth.stateChanged.connect(self.changedSetting)

		self.styleBots = HTMLCheckBox(self)
		self.styleBots.setHtml(f"Mark bots in userlists")
		if config.SHOW_BOTS_IN_USERLISTS: self.styleBots.setChecked(True)
		self.styleBots.stateChanged.connect(self.changedSettingRerenderUserlists)

		self.statusMenus = HTMLCheckBox(self)
		self.statusMenus.setHtml(f"Show all user's channel statuses")
		if config.SHOW_STATUS_IN_USERLIST_MENU: self.statusMenus.setChecked(True)
		self.statusMenus.stateChanged.connect(self.changedSetting)

		self.showAwayUserlistTooltip = HTMLCheckBox(self)
		self.showAwayUserlistTooltip.setHtml(f"Show away message in user tooltips")
		if config.SHOW_AWAY_MESSAGE_IN_NICK_TOOLTIP: self.showAwayUserlistTooltip.setChecked(True)
		self.showAwayUserlistTooltip.stateChanged.connect(self.changedSettingRerenderUserlists)

		self.showPlaintextColors = HTMLCheckBox(self)
		self.showPlaintextColors.setHtml(f"Use status colors in plain text userlists")
		if config.PLAINTEXT_COLOR_STATUS_SYMBOL: self.showPlaintextColors.setChecked(True)
		self.showPlaintextColors.stateChanged.connect(self.changedSettingRerenderUserlists)

		self.alignUnprivileged = HTMLCheckBox(self)
		self.alignUnprivileged.setHtml(f"Align all nicknames in list with status icons")
		if config.SPACE_USERLIST_NICKS: self.alignUnprivileged.setChecked(True)
		self.alignUnprivileged.stateChanged.connect(self.changedSettingRerenderUserlists)

		fm = QFontMetrics(self.font())
		fheight = fm.height()

		self.operatorButton = QPushButton("")
		self.operatorButton.setIcon(colorIcon(config.ULIST_OP_COLOR))
		self.operatorButton.clicked.connect(lambda: self.change_status_color("op"))
		self.operatorButton.setAutoDefault(False)
		self.operatorButton.setFixedHeight(fheight + SETTINGS_BUTTON_ADDON_SIZE)
		self.operatorButton.setAutoDefault(False)
		self.operatorButton.setToolTip(CHANNEL_OP_TITLE)

		self.voicedButton = QPushButton("")
		self.voicedButton.setIcon(colorIcon(config.ULIST_VOICE_COLOR))
		self.voicedButton.clicked.connect(lambda: self.change_status_color("voice"))
		self.voicedButton.setAutoDefault(False)
		self.voicedButton.setFixedHeight(fheight + SETTINGS_BUTTON_ADDON_SIZE)
		self.voicedButton.setAutoDefault(False)
		self.voicedButton.setToolTip(CHANNEL_VOICE_TITLE)

		self.ownerButton = QPushButton("")
		self.ownerButton.setIcon(colorIcon(config.ULIST_OWNER_COLOR))
		self.ownerButton.clicked.connect(lambda: self.change_status_color("own"))
		self.ownerButton.setAutoDefault(False)
		self.ownerButton.setFixedHeight(fheight + SETTINGS_BUTTON_ADDON_SIZE)
		self.ownerButton.setAutoDefault(False)
		self.ownerButton.setToolTip(CHANNEL_OWNER_TITLE)

		self.adminButton = QPushButton("")
		self.adminButton.setIcon(colorIcon(config.ULIST_ADMIN_COLOR))
		self.adminButton.clicked.connect(lambda: self.change_status_color("admin"))
		self.adminButton.setAutoDefault(False)
		self.adminButton.setFixedHeight(fheight + SETTINGS_BUTTON_ADDON_SIZE)
		self.adminButton.setAutoDefault(False)
		self.adminButton.setToolTip(CHANNEL_ADMIN_TITLE)

		self.halfopButton = QPushButton("")
		self.halfopButton.setIcon(colorIcon(config.ULIST_HALFOP_COLOR))
		self.halfopButton.clicked.connect(lambda: self.change_status_color("halfop"))
		self.halfopButton.setAutoDefault(False)
		self.halfopButton.setFixedHeight(fheight + SETTINGS_BUTTON_ADDON_SIZE)
		self.halfopButton.setAutoDefault(False)
		self.halfopButton.setToolTip(CHANNEL_HALFOP_TITLE)

		self.protectedButton = QPushButton("")
		self.protectedButton.setIcon(colorIcon(config.ULIST_PROTECTED_COLOR))
		self.protectedButton.clicked.connect(lambda: self.change_status_color("protect"))
		self.protectedButton.setAutoDefault(False)
		self.protectedButton.setFixedHeight(fheight + SETTINGS_BUTTON_ADDON_SIZE)
		self.protectedButton.setAutoDefault(False)
		self.protectedButton.setToolTip(CHANNEL_PROTECTED_TITLE)

		self.statusDefault = QPushButton(" Reset to default ")
		self.statusDefault.clicked.connect(lambda: self.change_status_color("default"))
		self.statusDefault.setAutoDefault(False)
		self.statusDefault.setFixedHeight(fheight + SETTINGS_BUTTON_ADDON_SIZE)
		self.statusDefault.setAutoDefault(False)
		self.statusDefault.setToolTip("Reset all status colors to the default")

		statButtonLayout = QHBoxLayout()
		statButtonLayout.addStretch()
		statButtonLayout.addWidget(self.operatorButton)
		statButtonLayout.addStretch()
		statButtonLayout.addWidget(self.voicedButton)
		statButtonLayout.addStretch()
		statButtonLayout.addWidget(self.ownerButton)
		statButtonLayout.addStretch()
		statButtonLayout.addWidget(self.adminButton)
		statButtonLayout.addStretch()
		statButtonLayout.addWidget(self.halfopButton)
		statButtonLayout.addStretch()
		statButtonLayout.addWidget(self.protectedButton)
		statButtonLayout.addStretch()
		statButtonLayout.addWidget(self.statusDefault)
		statButtonLayout.addStretch()

		self.ulMenuDescription = QLabel("""
			<small>
			<b>Right-clicking</b> on a nickname in the <b>userlist</b> brings up a <b>menu</b>
			that displays information about the user, set the nickname's color, ignore the user,
			and more.
			</small>
			""")
		self.ulMenuDescription.setWordWrap(True)
		self.ulMenuDescription.setAlignment(Qt.AlignJustify)

		self.scDescription = QLabel("""
			<small>
			These are the <b>colors</b> used for <b>channel status icons</b> (and <b>symbols</b> in \"plain text\" <b>userlists</b>).
			Hover the mouse over a <b>button</b> to see what status the <b>color</b> is for. Click <b>Reset to default</b> to reset
			all <b>colors</b> to the default.
			</small>
			""")
		self.scDescription.setWordWrap(True)
		self.scDescription.setAlignment(Qt.AlignJustify)

		self.ulrcmTitle = textSeparatorLabel(self,"<b>userlist right-click menu</b>")
		self.cscTitle = textSeparatorLabel(self,"<b>channel status colors</b>")

		if not config.SHOW_USERLIST:
			self.ulistWidthLabel.setEnabled(False)
			self.ulistWidthBox.setEnabled(False)
			self.ulistWidthLabel2.setEnabled(False)
			self.plainUserLists.setEnabled(False)
			self.showUserlistLeft.setEnabled(False)
			self.hideScroll.setEnabled(False)
			self.noSelectUserlists.setEnabled(False)
			self.ignoreUserlist.setEnabled(False)
			self.showAwayStatus.setEnabled(False)
			self.dcPrivate.setEnabled(False)
			self.elideAway.setEnabled(False)
			self.elideHostmask.setEnabled(False)
			self.ulistContext.setEnabled(False)
			self.colorUserlists.setEnabled(False)
			self.underlineSelf.setEnabled(False)
			self.styleSelf.setEnabled(False)
			self.saveWidth.setEnabled(False)
			self.styleBots.setEnabled(False)
			self.statusMenus.setEnabled(False)
			self.showAwayUserlistTooltip.setEnabled(False)
			self.operatorButton.setEnabled(False)
			self.voicedButton.setEnabled(False)
			self.ownerButton.setEnabled(False)
			self.adminButton.setEnabled(False)
			self.halfopButton.setEnabled(False)
			self.protectedButton.setEnabled(False)
			self.statusDefault.setEnabled(False)
			self.showPlaintextColors.setEnabled(False)
			self.alignUnprivileged.setEnabled(False)
			self.ulMenuDescription.setEnabled(False)
			self.scDescription.setEnabled(False)
			self.ulrcmTitle.setEnabled(False)
			self.cscTitle.setEnabled(False)

		if not config.USERLIST_CONTEXT_MENU:
			if config.SHOW_USERLIST:
				self.elideAway.setEnabled(False)
				self.elideHostmask.setEnabled(False)
				self.statusMenus.setEnabled(False)

		if config.PLAIN_USER_LISTS:
			self.styleBots.setEnabled(False)
			if config.SHOW_USERLIST:
				self.showPlaintextColors.setEnabled(True)
		else:
			self.showPlaintextColors.setEnabled(False)


		ulistDisplay1 = QVBoxLayout()
		ulistDisplay1.setSpacing(1)
		ulistDisplay1.addWidget(self.saveWidth)
		ulistDisplay1.addLayout(ulistWidthLayout)

		ulTitle = QHBoxLayout()
		ulTitle.addStretch()
		ulTitle.addWidget(self.showUserlists)
		ulTitle.addStretch()

		ulistDisplay = QVBoxLayout()
		ulistDisplay.setSpacing(0)
		ulistDisplay.addLayout(ulTitle)
		ulistDisplay.addWidget(self.showUserlistLeft)
		ulistDisplay.addWidget(self.plainUserLists)
		ulistDisplay.addWidget(self.showPlaintextColors)
		ulistDisplay.addWidget(self.hideScroll)
		ulistDisplay.addWidget(self.alignUnprivileged)
		ulistDisplay.addWidget(self.underlineSelf)
		ulistDisplay.addWidget(self.styleSelf)
		ulistDisplay.addWidget(self.styleBots)
		ulistDisplay.addWidget(self.ignoreUserlist)
		ulistDisplay.addWidget(self.showAwayStatus)
		ulistDisplay.addWidget(self.colorUserlists)
		ulistDisplay.addWidget(self.dcPrivate)
		ulistDisplay.addWidget(self.showAwayUserlistTooltip)
		ulistDisplay.addWidget(self.noSelectUserlists)
		
		ulistDisplay.addLayout(ulistDisplay1)

		ulm1layout = QHBoxLayout()
		ulm1layout.addStretch()
		ulm1layout.addWidget(self.ulistContext)
		ulm1layout.addStretch()

		ulm2layout = QHBoxLayout()
		ulm2layout.addStretch()
		ulm2layout.addWidget(self.elideHostmask)
		ulm2layout.addStretch()
		ulm2layout.addWidget(self.elideAway)
		ulm2layout.addStretch()

		ulm3layout = QHBoxLayout()
		ulm3layout.addStretch()
		ulm3layout.addWidget(self.statusMenus)
		ulm3layout.addStretch()

		ulistMenu = QVBoxLayout()
		ulistMenu.setSpacing(2)
		ulistMenu.addLayout(ulm1layout)
		ulistMenu.addLayout(ulm2layout)
		ulistMenu.addLayout(ulm3layout)

		menuLayout = QVBoxLayout()
		menuLayout.setSpacing(0)
		menuLayout.addWidget(textSeparatorLabel(self,"<b>channel userlist settings</b>"))
		menuLayout.addLayout(ulistDisplay)
		menuLayout.addStretch()
		menuLayout.addWidget(self.ulrcmTitle)
		menuLayout.addWidget(self.ulMenuDescription)
		menuLayout.addStretch()
		menuLayout.addLayout(ulistMenu)
		menuLayout.addStretch()
		menuLayout.addWidget(self.cscTitle)
		menuLayout.addWidget(self.scDescription)
		menuLayout.addStretch()
		menuLayout.addLayout(statButtonLayout)
		menuLayout.addStretch()

		self.userlistsPage.setLayout(menuLayout)

		# Messages

		self.messagePage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Messages")
		entry.widget = self.messagePage
		entry.setIcon(QIcon(MESSAGE_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.messagePage)

		self.showColors = HTMLCheckBox(self)
		self.showColors.setHtml(f"Show IRC colors and formatting")
		if config.DISPLAY_IRC_COLORS: self.showColors.setChecked(True)
		self.showColors.stateChanged.connect(self.changedSettingRerender)

		self.showLinks = HTMLCheckBox(self)
		self.showLinks.setHtml(f"Convert URLs to hyperlinks in chat displays")
		if config.CONVERT_URLS_TO_LINKS: self.showLinks.setChecked(True)
		self.showLinks.stateChanged.connect(self.changedSettingRerender)

		self.createWindow = HTMLCheckBox(self)
		self.createWindow.setHtml(f"Create subwindows for incoming messages")
		if config.CREATE_WINDOW_FOR_INCOMING_PRIVATE_MESSAGES: self.createWindow.setChecked(True)
		self.createWindow.stateChanged.connect(self.changedSetting)
		
		self.createWindowOut = HTMLCheckBox(self)
		self.createWindowOut.setHtml(f"Create subwindows for outgoing messages")
		if config.CREATE_WINDOW_FOR_OUTGOING_PRIVATE_MESSAGES: self.createWindowOut.setChecked(True)
		self.createWindowOut.stateChanged.connect(self.changedSettingOutgoing)
		
		self.writePrivate = HTMLCheckBox(self)
		self.writePrivate.setHtml(f"Write messages to server subwindow")
		if config.WRITE_PRIVATE_MESSAGES_TO_SERVER_WINDOW: self.writePrivate.setChecked(True)
		self.writePrivate.stateChanged.connect(self.changedSetting)
		
		self.writeScroll = HTMLCheckBox(self)
		self.writeScroll.setHtml(f"Always scroll to bottom when displaying text")
		if config.ALWAYS_SCROLL_TO_BOTTOM: self.writeScroll.setChecked(True)
		self.writeScroll.stateChanged.connect(self.changedSetting)
		
		self.sysPrepend = QComboBox(self)
		if config.SYSTEM_MESSAGE_PREFIX=='':
			current = "Nothing"
		else:
			current = config.SYSTEM_MESSAGE_PREFIX
		self.sysPrepend.addItem(current)
		for s in SYSTEM_PREPEND_OPTIONS:
			if s==current: continue
			self.sysPrepend.addItem(s)
		self.sysPrepend.currentIndexChanged.connect(self.prependChange)

		self.setSystemPrepend = QLabel(f"Currently selected: <big>{current}</big> ")

		prepLayout = QHBoxLayout()
		prepLayout.addWidget(self.setSystemPrepend)
		prepLayout.addWidget(self.sysPrepend)
		prepLayout.addStretch()
	
		self.ignoreCreateWindow = HTMLCheckBox(self)
		self.ignoreCreateWindow.setHtml(f"Do not create subwindows for ignored users")
		if config.DO_NOT_CREATE_PRIVATE_CHAT_WINDOWS_FOR_IGNORED_USERS: self.ignoreCreateWindow.setChecked(True)
		self.ignoreCreateWindow.stateChanged.connect(self.changedSetting)

		if not config.ENABLE_IGNORE: self.ignoreCreateWindow.setEnabled(False)
		
		self.createNotice = HTMLCheckBox(self)
		self.createNotice.setHtml(f"Create subwindows for incoming notices")
		if config.CREATE_WINDOW_FOR_INCOMING_PRIVATE_NOTICES: self.createNotice.setChecked(True)
		self.createNotice.stateChanged.connect(self.changedSetting)

		self.writeMessageOut = HTMLCheckBox(self)
		self.writeMessageOut.setHtml(f"Write outgoing messages to the current subwindow")
		if config.WRITE_OUTGOING_PRIVATE_MESSAGES_TO_CURRENT_WINDOW: self.writeMessageOut.setChecked(True)
		self.writeMessageOut.stateChanged.connect(self.changedSetting)

		if config.CREATE_WINDOW_FOR_OUTGOING_PRIVATE_MESSAGES:
			self.writeMessageOut.setEnabled(False)

		self.showFullMode = HTMLCheckBox(self)
		self.showFullMode.setHtml(f"Show full hostmask in mode messages")
		if config.DISPLAY_FULL_USER_INFO_IN_MODE_MESSAGES: self.showFullMode.setChecked(True)
		self.showFullMode.stateChanged.connect(self.changedSettingRerender)

		self.ignoreChannelNotice = HTMLCheckBox(self)
		self.ignoreChannelNotice.setHtml(f"Reject all channel notices")
		if config.REJECT_ALL_CHANNEL_NOTICES: self.ignoreChannelNotice.setChecked(True)
		self.ignoreChannelNotice.stateChanged.connect(self.changedSetting)

		self.autoJoin = HTMLCheckBox(self)
		self.autoJoin.setHtml(f"Automatically join channel on invite")
		if config.JOIN_ON_INVITE: self.autoJoin.setChecked(True)
		self.autoJoin.stateChanged.connect(self.changedSetting)

		self.dblNick = HTMLCheckBox(self)
		self.dblNick.setHtml(f"Double-click nicks in chat to private message")
		if config.CLICK_NICK_IN_CHAT_FOR_PRIVATE: self.dblNick.setChecked(True)
		self.dblNick.stateChanged.connect(self.changedSetting)

		self.undMention = HTMLCheckBox(self)
		self.undMention.setHtml(f"Underline users that mention nick")
		if config.UNDERLINE_MENTION: self.undMention.setChecked(True)
		self.undMention.stateChanged.connect(self.changedSettingRerender)

		self.ircErrors = HTMLCheckBox(self)
		self.ircErrors.setHtml(f"Display server errors in the current subwindow")
		if config.DISPLAY_IRC_ERRORS_IN_CURRENT_WINDOW: self.ircErrors.setChecked(True)
		self.ircErrors.stateChanged.connect(self.changedSetting)

		self.ircAllErrors = HTMLCheckBox(self)
		self.ircAllErrors.setHtml(f"Display all server errors")
		if config.SHOW_ALL_SERVER_ERRORS: self.ircAllErrors.setChecked(True)
		self.ircAllErrors.stateChanged.connect(self.changedSetting)

		msLayout = QVBoxLayout()
		msLayout.setSpacing(2)
		msLayout.addWidget(self.showColors)
		msLayout.addWidget(self.showLinks)
		msLayout.addWidget(self.undMention)
		msLayout.addWidget(self.dblNick)
		msLayout.addWidget(self.writeScroll)
		msLayout.addWidget(self.showFullMode)
		msLayout.addWidget(self.ignoreChannelNotice)
		msLayout.addWidget(self.autoJoin)
		msLayout.addWidget(self.ircErrors)
		msLayout.addWidget(self.ircAllErrors)

		pmLayout = QVBoxLayout()
		pmLayout.setSpacing(2)
		pmLayout.addWidget(self.createWindow)
		pmLayout.addWidget(self.createNotice)
		pmLayout.addWidget(self.createWindowOut)
		pmLayout.addWidget(self.writeMessageOut)
		pmLayout.addWidget(self.writePrivate)
		pmLayout.addWidget(self.ignoreCreateWindow)

		self.partMsg = EmojiQuitAutocomplete(self)
		self.partMsg.setText(self.default_quit_part)
		self.partMsg.enter.connect(self.setQuitMsg)

		fm = self.partMsg.fontMetrics()
		self.partMsg.setFixedHeight(fm.height()+10)
		self.partMsg.setWordWrapMode(QTextOption.NoWrap)
		self.partMsg.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
		self.partMsg.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

		self.partMsg.textChanged.connect(self.setQuitMsg)

		self.autoEmojiQuit = HTMLCheckBox(self)
		self.autoEmojiQuit.setHtml(f"<i><small>Autocomplete</small></i>")
		if config.AUTOCOMPLETE_SHORTCODES_IN_QUIT_MESSAGE_WIDGET: self.autoEmojiQuit.setChecked(True)
		self.autoEmojiQuit.stateChanged.connect(self.changeEmojiQuit)

		if not config.ENABLE_EMOJI_SHORTCODES:
			self.autoEmojiQuit.setEnabled(False)

		self.autoAliasQuit = HTMLCheckBox(self)
		self.autoAliasQuit.setHtml(f"<i><small>Interpolate aliases</small></i>")
		if config.INTERPOLATE_ALIASES_INTO_QUIT_MESSAGE: self.autoAliasQuit.setChecked(True)
		self.autoAliasQuit.stateChanged.connect(self.changedSetting)

		if not config.ENABLE_ALIASES:
			self.autoAliasQuit.setEnabled(False)

		pmoLayout = QHBoxLayout()
		pmoLayout.addStretch()
		pmoLayout.addWidget(self.autoEmojiQuit)
		pmoLayout.addStretch()
		pmoLayout.addWidget(self.autoAliasQuit)
		pmoLayout.addStretch()

		qmLayout = QVBoxLayout()
		qmLayout.setSpacing(2)
		qmLayout.addWidget(self.partMsg)
		qmLayout.addLayout(pmoLayout)

		self.quitMsgDescription = QLabel(f"""
			<small>
			This is the default <b>quit message</b> that will be used if one is not provided, or when <b>{APPLICATION_NAME}</b> exits.
			</small>
			""")
		self.quitMsgDescription.setWordWrap(True)
		self.quitMsgDescription.setAlignment(Qt.AlignJustify)

		messageLayout = QVBoxLayout()
		messageLayout.setSpacing(0)
		messageLayout.addWidget(textSeparatorLabel(self,"<b>default quit message</b>"))
		messageLayout.addWidget(self.quitMsgDescription)
		messageLayout.addStretch()
		messageLayout.addLayout(qmLayout)
		messageLayout.addStretch()
		messageLayout.addWidget(textSeparatorLabel(self,"<b>message settings</b>"))
		messageLayout.addLayout(msLayout)
		messageLayout.addStretch()
		messageLayout.addWidget(textSeparatorLabel(self,"<b>private message settings</b>"))
		messageLayout.addLayout(pmLayout)
		messageLayout.addStretch()
		messageLayout.addWidget(textSeparatorLabel(self,"<b>system message prefix</b>"))
		messageLayout.addLayout(prepLayout)
		messageLayout.addStretch()

		self.messagePage.setLayout(messageLayout)

		# Time

		self.timestampPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Time")
		entry.widget = self.timestampPage
		entry.setIcon(QIcon(TIMESTAMP_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.timestampPage)

		self.showTimestamps = HTMLCheckBox(self)
		self.showTimestamps.setHtml(f"<b>Enable timestamp display</b>")
		if config.DISPLAY_TIMESTAMP: self.showTimestamps.setChecked(True)
		self.showTimestamps.stateChanged.connect(self.changeTimestamp)

		self.timestamp24hour = HTMLCheckBox(self)
		self.timestamp24hour.setHtml(f"Use 24-hour time for timestamps")
		if config.TIMESTAMP_24_HOUR: self.timestamp24hour.setChecked(True)
		self.timestamp24hour.stateChanged.connect(self.changedSettingRerenderTimestamp)

		self.timestampSeconds = HTMLCheckBox(self)
		self.timestampSeconds.setHtml(f"Show seconds in timestamps")
		if config.TIMESTAMP_SHOW_SECONDS: self.timestampSeconds.setChecked(True)
		self.timestampSeconds.stateChanged.connect(self.changedSettingRerenderTimestamp)

		self.timestampUTC = HTMLCheckBox(self)
		self.timestampUTC.setHtml(f"Show timestamps in chat and logs in <i>Coordinated</i>")
		if config.SHOW_TIMESTAMPS_IN_UTC: self.timestampUTC.setChecked(True)
		self.timestampUTC.stateChanged.connect(self.changedSettingRerenderTimestamp)

		yspacer = QLabel()
		yspacer.setFixedWidth(self.timestampUTC.style().pixelMetric(QStyle.PM_IndicatorWidth) * 2)

		self.timestampUTC2 = QLabel("<i>Universal Time (UTC)</i>",self)

		refLine = QHBoxLayout()
		refLine.addWidget(yspacer)
		refLine.addWidget(self.timestampUTC2)

		timestampUTCLayout = QVBoxLayout()
		timestampUTCLayout.setSpacing(0)
		timestampUTCLayout.addWidget(self.timestampUTC)
		timestampUTCLayout.addLayout(refLine)

		if not config.DISPLAY_TIMESTAMP:
			self.timestamp24hour.setEnabled(False)
			self.timestampSeconds.setEnabled(False)

		self.showUptime = HTMLCheckBox(self)
		self.showUptime.setHtml(f"Show connection uptime")
		if config.SHOW_CONNECTION_UPTIME: self.showUptime.setChecked(True)
		self.showUptime.stateChanged.connect(self.changedSetting)

		self.showChanUptime = HTMLCheckBox(self)
		self.showChanUptime.setHtml(f"Show channel uptime")
		if config.SHOW_CHANNEL_UPTIME: self.showChanUptime.setChecked(True)
		self.showChanUptime.stateChanged.connect(self.changedSetting)

		self.timestampDescription = QLabel("""
			<small>
			<b>Timestamps</b>, if turned on, are shown as the beginning of all displayed
			messages in the chat display. They are saved to the log in <b><a href="https://en.wikipedia.org/wiki/Unix_time">UNIX
			epoch time</a></b> regardless of whether they are visible or not. <b>Timestamps</b> and other
			date and time displays in chat and the <b>Log Manager</b> can be displayed in <a href="https://en.wikipedia.org/wiki/Coordinated_Universal_Time">
			<b>Coordinated Universal Time</b></a> (UTC) rather than in local time.
			</small>
			""")
		self.timestampDescription.setWordWrap(True)
		self.timestampDescription.setAlignment(Qt.AlignJustify)
		self.timestampDescription.setOpenExternalLinks(True)

		self.uptimeDescription = QLabel("""
			<small>
			<b>Uptimes</b> (that is, the length of time you have been connected to a
			<b>server</b> or been in a <b>channel</b>) are generally displayed in the subwindow's
			<b>status bar</b>. For <b>server</b> subwindows, if the <b>status bar</b>
			is turned off, the connection <b>uptime</b> is displayed in the toolbar.
			Uptimes are displayed in the format <b>HOURS:MINUTES:SECONDS</b>; if the uptime
			is longer than a day, the format will be <b>DAYS:HOURS:MINUTES:SECONDS</b>.
			</small>
			""")
		self.uptimeDescription.setWordWrap(True)
		self.uptimeDescription.setAlignment(Qt.AlignJustify)

		self.showDates = HTMLCheckBox(self)
		self.showDates.setHtml(f"Show dates in chat displays")
		if config.SHOW_DATES_IN_LOGS: self.showDates.setChecked(True)
		self.showDates.stateChanged.connect(self.changedSettingRerender)

		custom_format = True
		if config.TIMESTAMP_FORMAT=="%H:%M": custom_format = False
		if config.TIMESTAMP_FORMAT=="%I:%M": custom_format = False
		if config.TIMESTAMP_FORMAT=="%H:%M:%S": custom_format = False
		if config.TIMESTAMP_FORMAT=="%I:%M:%S": custom_format = False

		if custom_format:
			self.timestamp24hour.setEnabled(False)
			self.timestampSeconds.setEnabled(False)

			self.customFormat = QLabel(f"""
				<center><b>{APPLICATION_NAME}</b> is using a custom timestamp display format.</center>
				""")
			self.customFormat.setWordWrap(True)
			self.customFormat.setAlignment(Qt.AlignJustify)

			self.resetTime = HTMLCheckBox(self)
			self.resetTime.setHtml(f"<b>Reset timestamp format to the default</b>")
			self.resetTime.stateChanged.connect(self.changedSetting)

			resetLayout = QHBoxLayout()
			resetLayout.addStretch()
			resetLayout.addWidget(self.resetTime)
			resetLayout.addStretch()

		stsLayout = QHBoxLayout()
		stsLayout.addStretch()
		stsLayout.addWidget(self.showTimestamps)
		stsLayout.addStretch()

		tsLayout = QVBoxLayout()
		tsLayout.setSpacing(0)
		tsLayout.addWidget(self.timestampDescription)
		tsLayout.addWidget(QLabel(' '))
		tsLayout.addLayout(stsLayout)
		
		upLayout = QVBoxLayout()
		upLayout.setSpacing(2)
		upLayout.addWidget(self.uptimeDescription)
		upLayout.addWidget(QLabel(' '))
		upLayout.addWidget(self.showUptime)
		upLayout.addWidget(self.showChanUptime)

		tmLayout = QVBoxLayout()
		tmLayout.setSpacing(2)
		if custom_format:
			tmLayout.addWidget(self.customFormat)
			# tmLayout.addWidget(QLabel(' '))
			tmLayout.addLayout(resetLayout)
			tmLayout.addWidget(QLabel(' '))
		tmLayout.addWidget(self.timestamp24hour)
		tmLayout.addWidget(self.timestampSeconds)
		tmLayout.addWidget(self.showDates)
		tmLayout.addLayout(timestampUTCLayout)

		timestampLayout = QVBoxLayout()
		timestampLayout.setSpacing(0)
		timestampLayout.addWidget(textSeparatorLabel(self,"<b>timestamp settings</b>"))
		timestampLayout.addLayout(tsLayout)
		timestampLayout.addWidget(QLabel(' '))
		timestampLayout.addLayout(tmLayout)
		timestampLayout.addWidget(QLabel(' '))
		timestampLayout.addWidget(textSeparatorLabel(self,"<b>uptime display settings</b>"))
		timestampLayout.addLayout(upLayout)
		timestampLayout.addStretch()

		self.timestampPage.setLayout(timestampLayout)

		# Away

		self.awayPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Away")
		entry.widget = self.awayPage
		entry.setIcon(QIcon(GO_AWAY_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.awayPage)

		self.promptAway = HTMLCheckBox(self)
		self.promptAway.setHtml(f"Prompt for away message if one is not provided")
		if config.PROMPT_FOR_AWAY_MESSAGE: self.promptAway.setChecked(True)
		self.promptAway.stateChanged.connect(self.changedSetting)

		nspacer = QLabel()
		nspacer.setFixedWidth(self.promptAway.style().pixelMetric(QStyle.PM_IndicatorWidth) * 2)
		self.promptAway2 = QLabel(f"with the <b><code>{config.ISSUE_COMMAND_SYMBOL}away</code></b> command or toolbar button")

		pawayLayout = QHBoxLayout()
		pawayLayout.addWidget(nspacer)
		pawayLayout.addWidget(self.promptAway2)

		promptAwayLayout = QVBoxLayout()
		promptAwayLayout.setSpacing(0)
		promptAwayLayout.addWidget(self.promptAway)
		promptAwayLayout.addLayout(pawayLayout)

		self.autoAway = QCheckBox("Auto-away after",self)
		if config.USE_AUTOAWAY: self.autoAway.setChecked(True)
		self.autoAway.stateChanged.connect(self.changedAutoAway)

		self.autoawayInterval = QComboBox(self)
		added = False
		if config.AUTOAWAY_TIME==300:
			self.autoawayInterval.addItem("5 minutes")
			added = True
		if config.AUTOAWAY_TIME==900:
			self.autoawayInterval.addItem("15 minutes")
			added = True
		if config.AUTOAWAY_TIME==1800:
			self.autoawayInterval.addItem("30 minutes")
			added = True
		if config.AUTOAWAY_TIME==3600:
			self.autoawayInterval.addItem("1 hour")
			added = True
		if config.AUTOAWAY_TIME==7200:
			self.autoawayInterval.addItem("2 hours")
			added = True
		if config.AUTOAWAY_TIME==10800:
			self.autoawayInterval.addItem("3 hours")
			added = True
		if config.AUTOAWAY_TIME==14400:
			self.autoawayInterval.addItem("4 hours")
			added = True
		if added==False: self.autoawayInterval.addItem(f"{config.AUTOAWAY_TIME} seconds")
		if config.AUTOAWAY_TIME!=300: self.autoawayInterval.addItem("5 minutes")
		if config.AUTOAWAY_TIME!=900: self.autoawayInterval.addItem("15 minutes")
		if config.AUTOAWAY_TIME!=1800: self.autoawayInterval.addItem("30 minutes")
		if config.AUTOAWAY_TIME!=3600: self.autoawayInterval.addItem("1 hour")
		if config.AUTOAWAY_TIME!=7200: self.autoawayInterval.addItem("2 hours")
		if config.AUTOAWAY_TIME!=10800: self.autoawayInterval.addItem("3 hours")
		if config.AUTOAWAY_TIME!=14400: self.autoawayInterval.addItem("4 hours")
		self.autoawayInterval.currentIndexChanged.connect(self.autoawayChange)

		intervalBox = QHBoxLayout()
		intervalBox.addWidget(self.autoAway)
		intervalBox.addWidget(self.autoawayInterval)
		intervalBox.addStretch()

		self.showAwayBack = HTMLCheckBox(self)
		self.showAwayBack.setHtml(f"Show user away and back notification messages")
		if config.SHOW_AWAY_AND_BACK_MESSAGES: self.showAwayBack.setChecked(True)
		self.showAwayBack.stateChanged.connect(self.changedSettingRerender)
		
		self.showAwayNick = HTMLCheckBox(self)
		self.showAwayNick.setHtml(f"Show away status in nickname display")
		if config.SHOW_AWAY_STATUS_IN_NICK_DISPLAY: self.showAwayNick.setChecked(True)
		self.showAwayNick.stateChanged.connect(self.changedSettingRerenderNickAway)

		self.showNickItalics = HTMLCheckBox(self)
		self.showNickItalics.setHtml(f"Show nickname display in italics if away")
		if config.SHOW_AWAY_NICKNAME_IN_ITALICS: self.showNickItalics.setChecked(True)
		self.showNickItalics.stateChanged.connect(self.changedSettingRerenderNick)

		self.showAwayTooltip = HTMLCheckBox(self)
		self.showAwayTooltip.setHtml(f"Show away message in nickname display tooltip")
		if config.SHOW_AWAY_MESSAGE_IN_NICK_DISPLAY_TOOLTIP: self.showAwayTooltip.setChecked(True)
		self.showAwayTooltip.stateChanged.connect(self.changedSettingRerenderNick)

		self.nnDisplayDesc = QLabel(f"""
			<small>
			The nickname display on chat windows has been disabled. It can be enabled in the <b>Subwindows</b> section.<br>
			</small>
			""")
		self.nnDisplayDesc.setWordWrap(True)
		self.nnDisplayDesc.setAlignment(Qt.AlignJustify)

		if not config.SHOW_USER_INFO_ON_CHAT_WINDOWS and not config.DISPLAY_NICK_ON_SERVER_WINDOWS:
			self.showAwayNick.setEnabled(False)
			self.showNickItalics.setEnabled(False)
			self.showAwayTooltip.setEnabled(False)
			self.nnDisplayDesc.show()
		else:
			self.nnDisplayDesc.hide()

		if not config.SHOW_AWAY_STATUS_IN_NICK_DISPLAY:
			self.showNickItalics.setEnabled(False)
			self.showAwayTooltip.setEnabled(False)
		
		self.typeCancelInput = HTMLCheckBox(self)
		self.typeCancelInput.setHtml(f"Entering text cancels autoaway")
		if config.TYPING_INPUT_CANCELS_AUTOAWAY: self.typeCancelInput.setChecked(True)
		self.typeCancelInput.stateChanged.connect(self.changedSetting)
	
		self.windowCancelAway = HTMLCheckBox(self)
		self.windowCancelAway.setHtml(f"Interacting with subwindows cancels autoaway")
		if config.WINDOW_INTERACTION_CANCELS_AUTOAWAY: self.windowCancelAway.setChecked(True)
		self.windowCancelAway.stateChanged.connect(self.changedSetting)
		
		self.appCancelAway = HTMLCheckBox(self)
		self.appCancelAway.setHtml(f"Interacting with application cancels autoaway")
		if config.APP_INTERACTION_CANCELS_AUTOAWAY: self.appCancelAway.setChecked(True)
		self.appCancelAway.stateChanged.connect(self.changedSetting)
		
		if not config.USE_AUTOAWAY:
			self.autoawayInterval.setEnabled(False)
			self.typeCancelInput.setEnabled(False)
			self.windowCancelAway.setEnabled(False)
			self.appCancelAway.setEnabled(False)
			self.autoawayInterval.setEnabled(False)

		self.awayMsg = EmojiAwayAutocomplete(self)
		self.awayMsg.setText(self.default_away)
		self.awayMsg.enter.connect(self.setAwayMsg)

		fm = self.awayMsg.fontMetrics()
		self.awayMsg.setFixedHeight(fm.height()+10)
		self.awayMsg.setWordWrapMode(QTextOption.NoWrap)
		self.awayMsg.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
		self.awayMsg.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

		self.awayMsg.textChanged.connect(self.setAwayMsg)

		self.autoEmojiAway = HTMLCheckBox(self)
		self.autoEmojiAway.setHtml(f"<i><small>Autocomplete</small></i>")
		if config.AUTOCOMPLETE_SHORTCODES_IN_AWAY_MESSAGE_WIDGET: self.autoEmojiAway.setChecked(True)
		self.autoEmojiAway.stateChanged.connect(self.changeEmojiAuto)

		if not config.ENABLE_EMOJI_SHORTCODES:
			self.autoEmojiAway.setEnabled(False)

		self.autoAliasAway = HTMLCheckBox(self)
		self.autoAliasAway.setHtml(f"<i><small>Interpolate aliases</small></i>")
		if config.INTERPOLATE_ALIASES_INTO_AWAY_MESSAGE: self.autoAliasAway.setChecked(True)
		self.autoAliasAway.stateChanged.connect(self.changedSetting)

		if not config.ENABLE_ALIASES:
			self.autoAliasAway.setEnabled(False)

		awaymsgLayout = QHBoxLayout()
		awaymsgLayout.addStretch()
		awaymsgLayout.addWidget(self.autoEmojiAway)
		awaymsgLayout.addStretch()
		awaymsgLayout.addWidget(self.autoAliasAway)
		awaymsgLayout.addStretch()

		amLayout = QVBoxLayout()
		amLayout.setSpacing(2)
		amLayout.addWidget(self.awayMsg)
		amLayout.addLayout(awaymsgLayout)

		asLayout = QVBoxLayout()
		asLayout.setSpacing(2)
		asLayout.addLayout(promptAwayLayout)
		asLayout.addWidget(self.showAwayBack)

		anLayout = QVBoxLayout()
		anLayout.setSpacing(2)
		anLayout.addWidget(self.showAwayNick)
		anLayout.addWidget(self.showNickItalics)
		anLayout.addWidget(self.showAwayTooltip)

		aasLayout = QVBoxLayout()
		aasLayout.setSpacing(2)
		aasLayout.addLayout(intervalBox)
		aasLayout.addWidget(self.typeCancelInput)
		aasLayout.addWidget(self.windowCancelAway)
		aasLayout.addWidget(self.appCancelAway)

		self.awayDescription = QLabel(f"""
			<small>
			<b>{APPLICATION_NAME}</b> can be set to automatically go <b>away</b> after a period
			of inactivity. The default <b>away message</b> will be used.
			</small>
			""")
		self.awayDescription.setWordWrap(True)
		self.awayDescription.setAlignment(Qt.AlignJustify)

		self.awayMessageDescription = QLabel(f"""
			<small>
			This is the <b>away message</b> that will be used if <b>{config.ISSUE_COMMAND_SYMBOL}away</b>
			is called without any arguments, or if <b>autoaway</b> is triggered.
			</small>
			""")
		self.awayMessageDescription.setWordWrap(True)
		self.awayMessageDescription.setAlignment(Qt.AlignJustify)

		awayLayout = QVBoxLayout()
		awayLayout.setSpacing(0)
		awayLayout.addWidget(textSeparatorLabel(self,"<b>default away message</b>"))
		awayLayout.addWidget(self.awayMessageDescription)
		awayLayout.addWidget(QLabel(' '))
		awayLayout.addLayout(amLayout)
		awayLayout.addWidget(QLabel(' '))
		awayLayout.addWidget(textSeparatorLabel(self,"<b>away settings</b>"))
		awayLayout.addLayout(asLayout)
		awayLayout.addWidget(QLabel(' '))
		awayLayout.addWidget(textSeparatorLabel(self,"<b>\"away\" nickname display settiings</b>"))
		awayLayout.addWidget(self.nnDisplayDesc)
		awayLayout.addLayout(anLayout)
		awayLayout.addWidget(QLabel(' '))
		awayLayout.addWidget(textSeparatorLabel(self,"<b>autoaway settiings</b>"))
		awayLayout.addWidget(self.awayDescription)
		awayLayout.addWidget(QLabel(' '))
		awayLayout.addLayout(aasLayout)
		awayLayout.addStretch()

		self.awayPage.setLayout(awayLayout)

		# Log page

		self.logPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Logs")
		entry.widget = self.logPage
		entry.setIcon(QIcon(LOG_MENU_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.logPage)

		self.saveChanLogs = HTMLCheckBox(self)
		self.saveChanLogs.setHtml(f"Save <b>channel</b> logs")
		if config.SAVE_CHANNEL_LOGS: self.saveChanLogs.setChecked(True)
		self.saveChanLogs.stateChanged.connect(self.changedChanLogs)

		self.loadChanLogs = HTMLCheckBox(self)
		self.loadChanLogs.setHtml(f"Load <b>channel</b> logs")
		if config.LOAD_CHANNEL_LOGS: self.loadChanLogs.setChecked(True)
		self.loadChanLogs.stateChanged.connect(self.changedLoadLogs)

		self.savePrivLogs = HTMLCheckBox(self)
		self.savePrivLogs.setHtml(f"Save <b>private chat</b> logs")
		if config.SAVE_PRIVATE_LOGS: self.savePrivLogs.setChecked(True)
		self.savePrivLogs.stateChanged.connect(self.changedPrivLogs)

		self.loadPrivLogs = HTMLCheckBox(self)
		self.loadPrivLogs.setHtml(f"Load <b>private chat</b> logs")
		if config.LOAD_PRIVATE_LOGS: self.loadPrivLogs.setChecked(True)
		self.loadPrivLogs.stateChanged.connect(self.changedLoadLogs)

		self.markLog = HTMLCheckBox(self)
		self.markLog.setHtml(f"Mark end of loaded log (requires restart)")
		if config.MARK_END_OF_LOADED_LOG: self.markLog.setChecked(True)
		self.markLog.stateChanged.connect(self.changedSettingRestart)

		self.intermittentLog = QCheckBox("Save logs every",self)
		if config.DO_INTERMITTENT_LOG_SAVES: self.intermittentLog.setChecked(True)
		self.intermittentLog.stateChanged.connect(self.changedSettingSaveLog)

		self.logInterval = QComboBox(self)
		added = False
		if config.LOG_SAVE_INTERVAL==900000:
			self.logInterval.addItem("15 minutes")
			added = True
		if config.LOG_SAVE_INTERVAL==1800000:
			self.logInterval.addItem("30 minutes")
			added = True
		if config.LOG_SAVE_INTERVAL==3600000:
			self.logInterval.addItem("1 hour")
			added = True
		if config.LOG_SAVE_INTERVAL==7200000:
			self.logInterval.addItem("2 hours")
			added = True
		if config.LOG_SAVE_INTERVAL==10800000:
			self.logInterval.addItem("3 hours")
			added = True
		if config.LOG_SAVE_INTERVAL==14400000:
			self.logInterval.addItem("4 hours")
			added = True
		if config.LOG_SAVE_INTERVAL==21600000:
			self.logInterval.addItem("6 hours")
			added = True
		if config.LOG_SAVE_INTERVAL==28800000:
			self.logInterval.addItem("8 hours")
			added = True
		if added==False: self.logInterval.addItem(f"{config.LOG_SAVE_INTERVAL} ms")
		if config.LOG_SAVE_INTERVAL!=900000: self.logInterval.addItem("15 minutes")
		if config.LOG_SAVE_INTERVAL!=1800000: self.logInterval.addItem("30 minutes")
		if config.LOG_SAVE_INTERVAL!=3600000: self.logInterval.addItem("1 hour")
		if config.LOG_SAVE_INTERVAL!=7200000: self.logInterval.addItem("2 hours")
		if config.LOG_SAVE_INTERVAL!=10800000: self.logInterval.addItem("3 hours")
		if config.LOG_SAVE_INTERVAL!=14400000: self.logInterval.addItem("4 hours")
		if config.LOG_SAVE_INTERVAL!=21600000: self.logInterval.addItem("6 hours")
		if config.LOG_SAVE_INTERVAL!=28800000: self.logInterval.addItem("8 hours")
		if config.LOG_SAVE_INTERVAL!=86400000: self.logInterval.addItem("24 hours")
		self.logInterval.currentIndexChanged.connect(self.intervalChange)

		if not config.DO_INTERMITTENT_LOG_SAVES:
			self.logInterval.setEnabled(False)

		intervalBox = QHBoxLayout()
		intervalBox.addWidget(self.intermittentLog)
		intervalBox.addWidget(self.logInterval)
		intervalBox.addStretch()

		if config.SAVE_PRIVATE_LOGS or config.SAVE_CHANNEL_LOGS:
			self.intermittentLog.setEnabled(True)
			self.logInterval.setEnabled(True)
		else:
			self.intermittentLog.setEnabled(False)
			self.logInterval.setEnabled(False)

		self.logDescription = QLabel(f"""
			<small>
			Full <b>logs</b> are not loaded for display. The below setting
			controls how much of the <b>log</b> is loaded for display.
			</small>
			""")
		self.logDescription.setWordWrap(True)
		self.logDescription.setAlignment(Qt.AlignJustify)

		self.logSizeLabel = QLabel(" lines")
		self.logSizeBox = QSpinBox()
		self.logSizeBox.setRange(MINIMUM_LOG_LOAD_LINES,MAXIMUM_LOG_LOAD_LINES)
		self.logSizeBox.setValue(self.logsize)
		self.logSizeBox.valueChanged.connect(self.setLogSize)

		logsizeLayout = QHBoxLayout()
		logsizeLayout.addStretch()
		logsizeLayout.addWidget(self.logSizeBox)
		logsizeLayout.addWidget(self.logSizeLabel)
		logsizeLayout.addStretch()

		self.alassTitle = textSeparatorLabel(self,"<b>automatic load and save settings</b>")

		self.ldsTitle = textSeparatorLabel(self,"<b>log display size</b>")

		if config.LOAD_CHANNEL_LOGS or config.LOAD_PRIVATE_LOGS:
			self.markLog.setEnabled(True)
			self.logSizeBox.setEnabled(True)
			self.logSizeLabel.setEnabled(True)
			self.ldsTitle.setEnabled(True)
			self.logDescription.setEnabled(True)
		else:
			self.markLog.setEnabled(False)
			self.logSizeBox.setEnabled(False)
			self.logSizeLabel.setEnabled(False)
			self.ldsTitle.setEnabled(False)
			self.logDescription.setEnabled(False)

		if not config.LOAD_CHANNEL_LOGS and config.LOAD_PRIVATE_LOGS and config.SAVE_CHANNEL_LOGS and config.SAVE_PRIVATE_LOGS:
			self.alassTitle.setEnabled(False)

		self.logFullDescription = QLabel(f"""
			<small>
			<b>Logs</b> are saved in JavaScript Object Notation (<b><a href="https://en.wikipedia.org/wiki/JSON">JSON</a></b>), and use a format that can
			be read and displayed easily by <b>{APPLICATION_NAME}</b>. If you want to export your <b>logs</b> so
			that they can be used or parsed by other software, or just view them, use the <b>Log Manager</b>,
			located in the "<b>{self.default_tools_menu}</b>" menu.
			</small>
			""")
		self.logFullDescription.setWordWrap(True)
		self.logFullDescription.setAlignment(Qt.AlignJustify)
		self.logFullDescription.setOpenExternalLinks(True)

		self.topicLog = HTMLCheckBox(self)
		self.topicLog.setHtml(f"<b><code>TOPIC</code></b>")
		if config.LOG_CHANNEL_TOPICS: self.topicLog.setChecked(True)
		self.topicLog.stateChanged.connect(self.changedSetting)

		self.joinLog = HTMLCheckBox(self)
		self.joinLog.setHtml(f"<b><code>JOIN</code></b>")
		if config.LOG_CHANNEL_JOIN: self.joinLog.setChecked(True)
		self.joinLog.stateChanged.connect(self.changedSetting)

		self.partLog = HTMLCheckBox(self)
		self.partLog.setHtml(f"<b><code>PART</code></b>")
		if config.LOG_CHANNEL_PART: self.partLog.setChecked(True)
		self.partLog.stateChanged.connect(self.changedSetting)

		self.quitLog = HTMLCheckBox(self)
		self.quitLog.setHtml(f"<b><code>QUIT</code></b>")
		if config.LOG_CHANNEL_QUIT: self.quitLog.setChecked(True)
		self.quitLog.stateChanged.connect(self.changedSetting)

		self.nickLog = HTMLCheckBox(self)
		self.nickLog.setHtml(f"<b><code>NICK</code></b>")
		if config.LOG_CHANNEL_NICKNAME_CHANGE: self.nickLog.setChecked(True)
		self.nickLog.stateChanged.connect(self.changedSetting)

		self.noticeLog = HTMLCheckBox(self)
		self.noticeLog.setHtml(f"Channel <b><code>NOTICE</code></b>")
		if config.LOG_CHANNEL_NOTICE: self.noticeLog.setChecked(True)
		self.noticeLog.stateChanged.connect(self.changedSetting)

		self.ignoreLog = HTMLCheckBox(self)
		self.ignoreLog.setHtml(f"Ignored chat")
		if config.LOG_IGNORED_USERS: self.ignoreLog.setChecked(True)
		self.ignoreLog.stateChanged.connect(self.changedSetting)

		self.logChanDescription = QLabel(f"""
			<small>
			These message types will still be displayed in <b>channel chat displays</b>, but will only be saved to the <b>log</b> if enabled below.
			To prevent some of the <b>message types</b> from appearing at all, please see the <b>Channels</b> section of this dialog.
			</small>
			""")
		self.logChanDescription.setWordWrap(True)
		self.logChanDescription.setAlignment(Qt.AlignJustify)

		self.cliTitle = textSeparatorLabel(self,"<b>channel log includes...</b>")

		if config.SAVE_CHANNEL_LOGS:
			self.topicLog.setEnabled(True)
			self.joinLog.setEnabled(True)
			self.partLog.setEnabled(True)
			self.quitLog.setEnabled(True)
			self.nickLog.setEnabled(True)
			self.noticeLog.setEnabled(True)
			self.ignoreLog.setEnabled(True)
			self.logChanDescription.setEnabled(True)
			self.cliTitle.setEnabled(True)
		else:
			self.topicLog.setEnabled(False)
			self.joinLog.setEnabled(False)
			self.partLog.setEnabled(False)
			self.quitLog.setEnabled(False)
			self.nickLog.setEnabled(False)
			self.noticeLog.setEnabled(False)
			self.ignoreLog.setEnabled(False)
			self.logChanDescription.setEnabled(False)
			self.cliTitle.setEnabled(False)

		if not config.ENABLE_IGNORE: self.ignoreLog.setEnabled(False)

		self.logViewSize = QCheckBox("Log viewer only displays last",self)
		if config.LIMIT_LOG_VIEW: self.logViewSize.setChecked(True)
		self.logViewSize.stateChanged.connect(self.changedSettingViewSize)

		self.logViewLimitLabelSpec = QLabel(" lines")
		self.logViewLimit = QSpinBox()
		self.logViewLimit.setRange(1,MAXIMUM_LOG_VIEW_SIZE)
		self.logViewLimit.setValue(self.MAX_LOG_DISPLAY_SIZE)
		self.logViewLimit.valueChanged.connect(self.updateLogLimit)

		if not config.LIMIT_LOG_VIEW:
			self.logViewLimit.setEnabled(False)

		logViewLayout = QHBoxLayout()
		logViewLayout.addWidget(self.logViewSize)
		logViewLayout.addWidget(self.logViewLimit)
		logViewLayout.addWidget(self.logViewLimitLabelSpec)
		logViewLayout.addStretch()

		chanLayout = QHBoxLayout()
		chanLayout.addStretch()
		chanLayout.addWidget(self.saveChanLogs)
		chanLayout.addStretch()
		chanLayout.addWidget(self.savePrivLogs)
		chanLayout.addStretch()

		privLayout = QHBoxLayout()
		privLayout.addStretch()
		privLayout.addWidget(self.loadChanLogs)
		privLayout.addStretch()
		privLayout.addWidget(self.loadPrivLogs)
		privLayout.addStretch()

		savLoadLayout = QVBoxLayout()
		savLoadLayout.setSpacing(2)
		savLoadLayout.addLayout(chanLayout)
		savLoadLayout.addLayout(privLayout)

		contLayout = QHBoxLayout()
		contLayout.addStretch()
		contLayout.addWidget(self.topicLog)
		contLayout.addStretch()
		contLayout.addWidget(self.joinLog)
		contLayout.addStretch()
		contLayout.addWidget(self.partLog)
		contLayout.addStretch()
		contLayout.addWidget(self.quitLog)
		contLayout.addStretch()

		cont2Layout = QHBoxLayout()
		cont2Layout.addStretch()
		cont2Layout.addWidget(self.nickLog)
		cont2Layout.addStretch()
		cont2Layout.addWidget(self.noticeLog)
		cont2Layout.addStretch()
		cont2Layout.addWidget(self.ignoreLog)
		cont2Layout.addStretch()

		logLayout = QVBoxLayout()
		logLayout.setSpacing(0)
		logLayout.addWidget(textSeparatorLabel(self,"<b>log settings</b>"))
		logLayout.addWidget(self.logFullDescription)
		logLayout.addWidget(QLabel(' '))
		logLayout.addLayout(savLoadLayout)
		logLayout.addWidget(QLabel(' '))
		logLayout.addWidget(self.cliTitle)
		logLayout.addWidget(self.logChanDescription)
		logLayout.addWidget(QLabel(' '))
		logLayout.addLayout(contLayout)
		logLayout.addLayout(cont2Layout)
		logLayout.addWidget(QLabel(' '))
		logLayout.addWidget(self.ldsTitle)
		logLayout.addWidget(self.logDescription)
		logLayout.addWidget(QLabel(' '))
		logLayout.addLayout(logsizeLayout)
		logLayout.addWidget(QLabel(' '))
		logLayout.addWidget(self.alassTitle)
		logLayout.addWidget(self.markLog)
		logLayout.addLayout(intervalBox)
		logLayout.addWidget(QLabel(' '))
		logLayout.addWidget(textSeparatorLabel(self,"<b>log manager settings</b>"))
		logLayout.addLayout(logViewLayout)
		logLayout.addStretch()

		self.logPage.setLayout(logLayout)

		# Input page

		self.inputPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Input")
		entry.widget = self.inputPage
		entry.setIcon(QIcon(CURSOR_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.inputPage)

		self.historySizeLabel = QLabel("Number of lines to save in history: ")
		self.historySizeBox = QSpinBox()
		self.historySizeBox.setRange(MINIMUM_COMMAND_HISTORY,MAXIMUM_COMMAND_HISTORY)
		self.historySizeBox.setValue(self.historysize)
		self.historySizeBox.valueChanged.connect(self.setHistorySize)

		historyLayout = QHBoxLayout()
		historyLayout.addStretch()
		historyLayout.addWidget(self.historySizeLabel)
		historyLayout.addWidget(self.historySizeBox)
		historyLayout.addStretch()

		self.historyDescription = QLabel("""
			<small>
			If enabled, any text typed into the text input widget is saved to the <b>command history</b>.
			Use the <b>arrow keys</b> to move backwards (<b>&uarr;</b>) and forwards (<b>&darr;</b>) in the 
			<b>command history</b> to issue any previously issued commands.
			</small>
			""")
		self.historyDescription.setWordWrap(True)
		self.historyDescription.setAlignment(Qt.AlignJustify)

		self.autocompleteDescription = QLabel(f"""
			<small>
			To use autocomplete, type the first few characters of a <b>nickname</b>, <b>command</b>,
			<b>channel</b>, <b>ASCIImoji</b> or <b>emoji shortcode</b>, <b>filename</b>, <b>alias</b>,
			<b>plugin method</b>, <b>setting</b>, <b>server</b>,
			or <b>macro</b> and then hit <b>tab</b> to complete the entry.
			</small>
			""")
		self.autocompleteDescription.setWordWrap(True)
		self.autocompleteDescription.setAlignment(Qt.AlignJustify)

		self.autocompleteCommands = HTMLCheckBox(self)
		self.autocompleteCommands.setHtml(f"Commands")
		if config.AUTOCOMPLETE_COMMANDS: self.autocompleteCommands.setChecked(True)
		self.autocompleteCommands.stateChanged.connect(self.changedSetting)

		self.autocompleteNicks = HTMLCheckBox(self)
		self.autocompleteNicks.setHtml(f"Nicknames in current channel")
		if config.AUTOCOMPLETE_NICKS: self.autocompleteNicks.setChecked(True)
		self.autocompleteNicks.stateChanged.connect(self.changedSetting)

		self.autocompleteChans = HTMLCheckBox(self)
		self.autocompleteChans.setHtml(f"Channels")
		if config.AUTOCOMPLETE_CHANNELS: self.autocompleteChans.setChecked(True)
		self.autocompleteChans.stateChanged.connect(self.changedSetting)

		self.autocompleteEmojis = HTMLCheckBox(self)
		self.autocompleteEmojis.setHtml(f"Shortcodes")
		if config.AUTOCOMPLETE_SHORTCODES: self.autocompleteEmojis.setChecked(True)
		self.autocompleteEmojis.stateChanged.connect(self.changedSetting)

		if config.ENABLE_EMOJI_SHORTCODES or config.ENABLE_ASCIIMOJI_SHORTCODES:
			self.autocompleteEmojis.setEnabled(True)
		else:
			self.autocompleteEmojis.setEnabled(False)

		self.autocompleteAlias = HTMLCheckBox(self)
		self.autocompleteAlias.setHtml(f"Aliases")
		if config.AUTOCOMPLETE_ALIAS: self.autocompleteAlias.setChecked(True)
		self.autocompleteAlias.stateChanged.connect(self.changedSetting)

		self.enableHistory = HTMLCheckBox(self)
		self.enableHistory.setHtml(f"Enable command history")
		if config.ENABLE_COMMAND_INPUT_HISTORY: self.enableHistory.setChecked(True)
		self.enableHistory.stateChanged.connect(self.changedHistory)

		if not config.ENABLE_COMMAND_INPUT_HISTORY:
			self.historySizeBox.setEnabled(False)
			self.historySizeLabel.setEnabled(False)

		self.enableAutocomplete = HTMLCheckBox(self)
		self.enableAutocomplete.setHtml(f"<b>Enable autocomplete</b>")
		if config.ENABLE_AUTOCOMPLETE: self.enableAutocomplete.setChecked(True)
		self.enableAutocomplete.stateChanged.connect(self.changedAutocomplete)

		self.autocompleteScripts = HTMLCheckBox(self)
		self.autocompleteScripts.setHtml(f"Filenames")
		if config.AUTOCOMPLETE_FILENAMES: self.autocompleteScripts.setChecked(True)
		self.autocompleteScripts.stateChanged.connect(self.changedSetting)

		self.autocompleteSettings = HTMLCheckBox(self)
		self.autocompleteSettings.setHtml(f"Settings")
		if config.AUTOCOMPLETE_SETTINGS: self.autocompleteSettings.setChecked(True)
		self.autocompleteSettings.stateChanged.connect(self.changedSetting)

		self.autocompleteUser = HTMLCheckBox(self)
		self.autocompleteUser.setHtml(f"User settings")
		if config.AUTOCOMPLETE_USER: self.autocompleteUser.setChecked(True)
		self.autocompleteUser.stateChanged.connect(self.changedSetting)

		self.autocompleteMacro = HTMLCheckBox(self)
		self.autocompleteMacro.setHtml(f"Macros")
		if config.AUTOCOMPLETE_MACROS: self.autocompleteMacro.setChecked(True)
		self.autocompleteMacro.stateChanged.connect(self.changedSetting)

		self.autocompleteMethods = HTMLCheckBox(self)
		self.autocompleteMethods.setHtml(f"Plugin methods")
		if config.AUTOCOMPLETE_METHODS: self.autocompleteMethods.setChecked(True)
		self.autocompleteMethods.stateChanged.connect(self.changedSetting)

		self.autocompleteServers = HTMLCheckBox(self)
		self.autocompleteServers.setHtml(f"Servers")
		if config.AUTOCOMPLETE_SERVERS: self.autocompleteServers.setChecked(True)
		self.autocompleteServers.stateChanged.connect(self.changedSetting)

		self.autocompleteAllVis = HTMLCheckBox(self)
		self.autocompleteAllVis.setHtml(f"All visible nicknames on a server")
		if config.AUTOCOMPLETE_ALL_NICKNAMES: self.autocompleteAllVis.setChecked(True)
		self.autocompleteAllVis.stateChanged.connect(self.changedSetting)

		self.autocompleteMe = HTMLCheckBox(self)
		self.autocompleteMe.setHtml(f"Your nickname")
		if config.INCLUDE_SELF_IN_AUTOCOMPLETE: self.autocompleteMe.setChecked(True)
		self.autocompleteMe.stateChanged.connect(self.changedSetting)

		self.visibleDescription = QLabel(f"""
			<small>
			A <b>nickname</b> is considered <b>visible</b> if the <b>nickname</b> is any <b>channel</b> or <b>private chat</b> that the client is also in.
			</small>
			""")
		self.visibleDescription.setWordWrap(True)
		self.visibleDescription.setAlignment(Qt.AlignJustify)

		self.acnTitle = textSeparatorLabel(self,"<b>autocomplete nicknames</b>")
		self.acefTitle  = textSeparatorLabel(self,"<b>autocomplete enabled for...</b>")

		if not config.ENABLE_AUTOCOMPLETE:
			self.autocompleteCommands.setEnabled(False)
			self.autocompleteNicks.setEnabled(False)
			self.autocompleteChans.setEnabled(False)
			self.autocompleteEmojis.setEnabled(False)
			self.autocompleteAlias.setEnabled(False)
			self.autocompleteScripts.setEnabled(False)
			self.autocompleteSettings.setEnabled(False)
			self.autocompleteUser.setEnabled(False)
			self.autocompleteMacro.setEnabled(False)
			self.autocompleteMethods.setEnabled(False)
			self.autocompleteServers.setEnabled(False)
			self.autocompleteAllVis.setEnabled(False)
			self.autocompleteMe.setEnabled(False)
			self.visibleDescription.setEnabled(False)
			self.acnTitle.setEnabled(False)
			self.acefTitle.setEnabled(False)

		if not config.ENABLE_ALIASES:
			self.autocompleteAlias.setEnabled(False)

		if not config.ENABLE_USER_COMMAND:
			self.autocompleteUser.setEnabled(False)

		if not config.ENABLE_CONFIG_COMMAND:
			self.autocompleteSettings.setEnabled(False)

		if not config.ENABLE_PLUGINS:
			self.autocompleteMethods.setEnabled(False)

		autoMaster = QHBoxLayout()
		autoMaster.addStretch()
		autoMaster.addWidget(self.enableAutocomplete)
		autoMaster.addStretch()

		historyMaster = QHBoxLayout()
		historyMaster.addStretch()
		historyMaster.addWidget(self.enableHistory)
		historyMaster.addStretch()

		asL1 = QHBoxLayout()
		asL1.addWidget(self.autocompleteAlias)
		asL1.addWidget(self.autocompleteChans)
		asL1.addWidget(self.autocompleteCommands)

		asL2 = QHBoxLayout()
		asL2.addWidget(self.autocompleteScripts)
		asL2.addWidget(self.autocompleteMacro)
		asL2.addWidget(self.autocompleteSettings)

		asL3 = QHBoxLayout()
		asL3.addWidget(self.autocompleteMethods)
		asL3.addWidget(self.autocompleteServers)
		asL3.addWidget(self.autocompleteUser)

		asL4 = QHBoxLayout()
		asL4.addWidget(self.autocompleteEmojis)
		asL4.addStretch()

		asL6 = QHBoxLayout()
		asL6.addStretch()
		asL6.addWidget(self.autocompleteAllVis)
		asL6.addStretch()

		nickLayout1 = QHBoxLayout()
		nickLayout1.addStretch()
		nickLayout1.addWidget(self.autocompleteMe)
		nickLayout1.addStretch()
		nickLayout1.addWidget(self.autocompleteNicks)
		nickLayout1.addStretch()

		autoSetCenter = QVBoxLayout()
		autoSetCenter.addLayout(asL1)
		autoSetCenter.addLayout(asL2)
		autoSetCenter.addLayout(asL3)
		autoSetCenter.addLayout(asL4)

		self.badCommandDescription = QLabel(f"""
			<small>
			If this option is enabled,
			<b>input</b> that begins with \"<b>{config.ISSUE_COMMAND_SYMBOL}</b>\" that is not followed
			by a valid command will <i>not</i> be sent to server, and an error will be shown. To send a chat message that
			starts with \"<b>{config.ISSUE_COMMAND_SYMBOL}</b>\", start the message with \"<b>{config.ISSUE_COMMAND_SYMBOL*2}</b>\" instead.
			</small>
			""")
		self.badCommandDescription.setWordWrap(True)
		self.badCommandDescription.setAlignment(Qt.AlignJustify)

		self.badCommands = HTMLCheckBox(self)
		self.badCommands.setHtml(f"Prevent sending \"bad\" commands as chat")
		if config.COMMAND_ERROR_PROTECTION: self.badCommands.setChecked(True)
		self.badCommands.stateChanged.connect(self.changedSetting)

		bcLayout = QHBoxLayout()
		bcLayout.addStretch()
		bcLayout.addWidget(self.badCommands)
		bcLayout.addStretch()

		nickautoLayout = QVBoxLayout()
		nickautoLayout.setSpacing(2)
		nickautoLayout.addLayout(nickLayout1)
		nickautoLayout.addLayout(asL6)

		inputLayout = QVBoxLayout()
		inputLayout.setSpacing(0)
		inputLayout.addWidget(textSeparatorLabel(self,"<b>command history</b>"))
		inputLayout.addWidget(self.historyDescription)
		inputLayout.addWidget(QLabel(' '))
		inputLayout.addLayout(historyMaster)
		inputLayout.addLayout(historyLayout)
		inputLayout.addWidget(QLabel(' '))
		inputLayout.addWidget(textSeparatorLabel(self,"<b>\"bad\" input protection</b>"))
		inputLayout.addWidget(self.badCommandDescription)
		inputLayout.addWidget(QLabel(' '))
		inputLayout.addLayout(bcLayout)
		inputLayout.addWidget(QLabel(' '))
		inputLayout.addWidget(textSeparatorLabel(self,"<b>autocomplete</b>"))
		inputLayout.addWidget(self.autocompleteDescription)
		inputLayout.addWidget(QLabel(' '))
		inputLayout.addLayout(autoMaster)
		inputLayout.addWidget(QLabel(' '))
		inputLayout.addWidget(self.acefTitle)
		inputLayout.addLayout(autoSetCenter)
		inputLayout.addWidget(QLabel(' '))
		inputLayout.addWidget(self.acnTitle)
		inputLayout.addWidget(self.visibleDescription)
		inputLayout.addWidget(QLabel(' '))
		inputLayout.addLayout(nickautoLayout)
		inputLayout.addStretch()

		self.inputPage.setLayout(inputLayout)

		# Menubar page

		self.menuPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Menubar")
		entry.widget = self.menuPage
		entry.setIcon(QIcon(MENU_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.menuPage)

		self.menubarDescription = QLabel("""
			<small>
			The <b>menubar</b> is a toolbar widget that takes the place of the menus of a
			"normal" application. The <b>menubar</b> can be moved to either the <b>top</b>
			of the main window, the <b>bottom</b> of the main window, or can be optionally
			<b>movable</b>. If the <b>menubar</b> is disabled, "normal" application menus
			will be used instead.
			</small>
			""")
		self.menubarDescription.setWordWrap(True)
		self.menubarDescription.setAlignment(Qt.AlignJustify)

		self.menubar = HTMLCheckBox(self)
		self.menubar.setHtml(f"<b>Enable menubar</b>")
		if config.USE_MENUBAR: self.menubar.setChecked(True)
		self.menubar.stateChanged.connect(self.changedMenubarSetting)

		self.menubarFloat = QCheckBox("Movable",self)
		if config.MENUBAR_CAN_FLOAT: self.menubarFloat.setChecked(True)
		self.menubarFloat.stateChanged.connect(self.menuChange)

		self.menubarJustify = QComboBox(self)
		self.menubarJustify.addItem(config.MENUBAR_JUSTIFY)
		if config.MENUBAR_JUSTIFY!='center': self.menubarJustify.addItem('center')
		if config.MENUBAR_JUSTIFY!='left': self.menubarJustify.addItem('left')
		if config.MENUBAR_JUSTIFY!='right': self.menubarJustify.addItem('right')
		self.menubarJustify.currentIndexChanged.connect(self.menuJustifyChange)

		self.menubarMenu = QCheckBox("Right-click menu",self)
		if config.MENUBAR_MENU: self.menubarMenu.setChecked(True)
		self.menubarMenu.stateChanged.connect(self.menuChange)

		self.alignLabel = QLabel("Menubar alignment: ")

		if not config.USE_MENUBAR:
			self.menubarFloat.setEnabled(False)
			self.menubarJustify.setEnabled(False)
			self.menubarMenu.setEnabled(False)
			self.alignLabel.setEnabled(False)

		justifyLayout = QHBoxLayout()
		justifyLayout.addWidget(self.alignLabel)
		justifyLayout.addWidget(self.menubarJustify)
		justifyLayout.addStretch()

		self.mainName = QLabel("&nbsp;<b>"+self.default_main_menu+"</b>")

		self.setMainName = QPushButton("")
		self.setMainName.clicked.connect(self.setMainMenu)
		self.setMainName.setAutoDefault(False)

		fm = QFontMetrics(self.font())
		fheight = fm.height()
		self.setMainName.setFixedSize(fheight + SETTINGS_BUTTON_ADDON_SIZE,fheight + SETTINGS_BUTTON_ADDON_SIZE)
		self.setMainName.setIcon(QIcon(EDIT_ICON))
		self.setMainName.setToolTip("Set main menu name")

		setMainLayout = QHBoxLayout()
		
		setMainLayout.addWidget(self.setMainName)
		setMainLayout.addWidget(self.mainName)
		setMainLayout.addStretch()

		self.toolsName = QLabel("&nbsp;<b>"+self.default_tools_menu+"</b>")

		self.setToolsName = QPushButton("")
		self.setToolsName.clicked.connect(self.setToolsMenu)
		self.setToolsName.setAutoDefault(False)

		fm = QFontMetrics(self.font())
		fheight = fm.height()
		self.setToolsName.setFixedSize(fheight + SETTINGS_BUTTON_ADDON_SIZE,fheight + SETTINGS_BUTTON_ADDON_SIZE)
		self.setToolsName.setIcon(QIcon(EDIT_ICON))
		self.setToolsName.setToolTip("Set tools menu name")

		setToolsLayout = QHBoxLayout()
		
		setToolsLayout.addWidget(self.setToolsName)
		setToolsLayout.addWidget(self.toolsName)
		setToolsLayout.addStretch()

		self.windowsName = QLabel("&nbsp;<b>"+self.default_windows_menu+"</b>")

		self.setWindowsName = QPushButton("")
		self.setWindowsName.clicked.connect(self.setWindowsMenu)
		self.setWindowsName.setAutoDefault(False)

		fm = QFontMetrics(self.font())
		fheight = fm.height()
		self.setWindowsName.setFixedSize(fheight + SETTINGS_BUTTON_ADDON_SIZE,fheight + SETTINGS_BUTTON_ADDON_SIZE)
		self.setWindowsName.setIcon(QIcon(EDIT_ICON))
		self.setWindowsName.setToolTip("Set windows menu name")

		setWindowsLayout = QHBoxLayout()
		
		setWindowsLayout.addWidget(self.setWindowsName)
		setWindowsLayout.addWidget(self.windowsName)
		setWindowsLayout.addStretch()

		self.helpName = QLabel("&nbsp;<b>"+self.default_help_menu+"</b>")

		self.setHelpName = QPushButton("")
		self.setHelpName.clicked.connect(self.setHelpMenu)
		self.setHelpName.setAutoDefault(False)

		fm = QFontMetrics(self.font())
		fheight = fm.height()
		self.setHelpName.setFixedSize(fheight + SETTINGS_BUTTON_ADDON_SIZE,fheight + SETTINGS_BUTTON_ADDON_SIZE)
		self.setHelpName.setIcon(QIcon(EDIT_ICON))
		self.setHelpName.setToolTip("Set help menu name")

		setHelpLayout = QHBoxLayout()
		
		setHelpLayout.addWidget(self.setHelpName)
		setHelpLayout.addWidget(self.helpName)
		setHelpLayout.addStretch()

		mainMenuEntry = QVBoxLayout()
		mainMenuEntry.addWidget(QLabel("<b>Main menu</b>"))
		mainMenuEntry.addLayout(setMainLayout)
		
		toolsMenuEntry = QVBoxLayout()
		toolsMenuEntry.addWidget(QLabel("<b>Tools menu</b>"))
		toolsMenuEntry.addLayout(setToolsLayout)

		windowsMenuEntry = QVBoxLayout()
		windowsMenuEntry.addWidget(QLabel("<b>Windows menu</b>"))
		windowsMenuEntry.addLayout(setWindowsLayout)

		helpMenuEntry = QVBoxLayout()
		helpMenuEntry.addWidget(QLabel("<b>Help menu</b>"))
		helpMenuEntry.addLayout(setHelpLayout)

		self.settingsName = QLabel("&nbsp;<b>"+self.default_settings_menu+"</b>")

		self.setSettingsName = QPushButton("")
		self.setSettingsName.clicked.connect(self.setSettingsMenu)
		self.setSettingsName.setAutoDefault(False)

		fm = QFontMetrics(self.font())
		fheight = fm.height()
		self.setSettingsName.setFixedSize(fheight + SETTINGS_BUTTON_ADDON_SIZE,fheight + SETTINGS_BUTTON_ADDON_SIZE)
		self.setSettingsName.setIcon(QIcon(EDIT_ICON))
		self.setSettingsName.setToolTip("Set settings menu name")

		setMainLayout = QHBoxLayout()
		
		setMainLayout.addWidget(self.setSettingsName)
		setMainLayout.addWidget(self.settingsName)
		setMainLayout.addStretch()

		settingsMenuEntry = QVBoxLayout()
		settingsMenuEntry.addWidget(QLabel("<b>Settings menu</b>"))
		settingsMenuEntry.addLayout(setMainLayout)

		menuLineOne = QHBoxLayout()
		menuLineOne.addLayout(mainMenuEntry)
		menuLineOne.addLayout(settingsMenuEntry)

		menuLineTwo = QHBoxLayout()
		menuLineTwo.addLayout(toolsMenuEntry)
		menuLineTwo.addLayout(windowsMenuEntry)

		menuLineThree = QHBoxLayout()
		menuLineThree.addLayout(helpMenuEntry)

		nameMenuEntries = QFormLayout()
		nameMenuEntries.addRow(menuLineOne)
		nameMenuEntries.addRow(QLabel(' '))
		nameMenuEntries.addRow(menuLineTwo)
		nameMenuEntries.addRow(QLabel(' '))
		nameMenuEntries.addRow(menuLineThree)

		self.menuNameDescription = QLabel("""
			<small>
			Here, you can set the names used to display the main application
			<b>menus</b>. These are purely cosmetic, and don't change functionality at
			all. These names will be displayed even if the <b>menubar</b> is disabled,
			and normal <b>menus</b> are used.
			</small>
			""")
		self.menuNameDescription.setWordWrap(True)
		self.menuNameDescription.setAlignment(Qt.AlignJustify)

		self.menubarTop = HTMLCheckBox(self)
		self.menubarTop.setHtml(f"Display at top")
		if config.MENUBAR_DOCKED_AT_TOP: self.menubarTop.setChecked(True)
		self.menubarTop.stateChanged.connect(self.menuChange)

		self.menubarBold = HTMLCheckBox(self)
		self.menubarBold.setHtml(f"<b>Bold</b> on mouse hover")
		if config.MENUBAR_HOVER_EFFECT: self.menubarBold.setChecked(True)
		self.menubarBold.stateChanged.connect(self.menuChange)

		if not config.USE_MENUBAR:
			self.menubarFloat.setEnabled(False)
			self.menubarJustify.setEnabled(False)
			self.menubarMenu.setEnabled(False)
			self.alignLabel.setEnabled(False)
			self.menubarTop.setEnabled(False)
			self.menubarBold.setEnabled(False)

		self.showChannelList = HTMLCheckBox(self)
		self.showChannelList.setHtml(f"Channel list")
		if config.SHOW_CHANNEL_LIST_IN_WINDOWS_MENU: self.showChannelList.setChecked(True)
		self.showChannelList.stateChanged.connect(self.changedSetting)
		
		self.showLogsInWindows = HTMLCheckBox(self)
		self.showLogsInWindows.setHtml(f"Network logs")
		if config.SHOW_LOGS_IN_WINDOWS_MENU: self.showLogsInWindows.setChecked(True)
		self.showLogsInWindows.stateChanged.connect(self.changedSetting)

		self.showServerInfo = HTMLCheckBox(self)
		self.showServerInfo.setHtml(f"Server information")
		if config.SHOW_SERVER_INFO_IN_WINDOWS_MENU: self.showServerInfo.setChecked(True)
		self.showServerInfo.stateChanged.connect(self.changedSetting)

		self.showConnScript = HTMLCheckBox(self)
		self.showConnScript.setHtml(f"Scripting")
		if config.SHOW_SCRIPTING_IN_WINDOWS_MENU: self.showConnScript.setChecked(True)
		self.showConnScript.stateChanged.connect(self.changedSetting)

		self.showWinShortcuts = HTMLCheckBox(self)
		self.showWinShortcuts.setHtml(f"Subwindow shortcuts")
		if config.WINDOWS_MENU_WINDOW_SHORTCUTS: self.showWinShortcuts.setChecked(True)
		self.showWinShortcuts.stateChanged.connect(self.changedSetting)

		self.showWinManShort = HTMLCheckBox(self)
		self.showWinManShort.setHtml(f"Other shortcuts")
		if config.WINDOWS_MENU_MANAGEMENT_SHORTCUTS: self.showWinManShort.setChecked(True)
		self.showWinManShort.stateChanged.connect(self.changedSetting)

		menu3Layout = QHBoxLayout()
		menu3Layout.addWidget(self.showChannelList)
		menu3Layout.addWidget(self.showLogsInWindows)

		menu4Layout = QHBoxLayout()
		menu4Layout.addWidget(self.showConnScript)
		menu4Layout.addWidget(self.showServerInfo)

		menu5Layout = QHBoxLayout()
		menu5Layout.addWidget(self.showWinShortcuts)
		menu5Layout.addWidget(self.showWinManShort)

		self.showJoinNick = HTMLCheckBox(self)
		self.showJoinNick.setHtml(f"<b><code>JOIN</code></b> and <b><code>NICK</code></b>")
		if config.SHOW_JOIN_AND_NICK_IN_WINDOWS_MENU: self.showJoinNick.setChecked(True)
		self.showJoinNick.stateChanged.connect(self.changedSetting)

		self.showAwayControls = HTMLCheckBox(self)
		self.showAwayControls.setHtml(f"<b><code>AWAY</code></b> and <b><code>BACK</code></b>")
		if config.SHOW_AWAY_IN_WINDOWS_MENU: self.showAwayControls.setChecked(True)
		self.showAwayControls.stateChanged.connect(self.changedSetting)

		menu6Layout = QHBoxLayout()
		menu6Layout.addWidget(self.showJoinNick)
		menu6Layout.addWidget(self.showAwayControls)

		menu1Layout = QHBoxLayout()
		menu1Layout.addStretch()
		menu1Layout.addWidget(self.menubar)
		menu1Layout.addStretch()

		menu2Layout = QHBoxLayout()
		menu2Layout.addWidget(self.menubarFloat)
		menu2Layout.addStretch()
		menu2Layout.addWidget(self.menubarTop)
		menu2Layout.addStretch()
		menu2Layout.addWidget(self.menubarBold)

		self.showFileEdit = HTMLCheckBox(self)
		self.showFileEdit.setHtml(f"Edit files in <b>{config.MAIN_MENU_TOOLS_NAME}</b> menu")
		if config.SHOW_FILE_EDITING_IN_TOOLS: self.showFileEdit.setChecked(True)
		self.showFileEdit.stateChanged.connect(self.changedSetting)

		self.showRestart = HTMLCheckBox(self)
		self.showRestart.setHtml(f"Show restart in the <b>{config.MAIN_MENU_SETTINGS_NAME}</b> menu")
		if config.SHOW_RESTART_IN_SETTINGS_MENU: self.showRestart.setChecked(True)
		self.showRestart.stateChanged.connect(self.changedSetting)

		justRightLayout = QHBoxLayout()
		justRightLayout.addLayout(justifyLayout)
		justRightLayout.addWidget(self.menubarMenu)

		msLayout = QVBoxLayout()
		msLayout.setSpacing(2)
		msLayout.addWidget(self.menubarDescription)
		msLayout.addWidget(QLabel(' '))
		msLayout.addLayout(menu1Layout)
		msLayout.addWidget(QLabel(' '))
		msLayout.addLayout(menu2Layout)
		msLayout.addLayout(justRightLayout)
		msLayout.addWidget(self.showFileEdit)
		msLayout.addWidget(self.showRestart)

		incMenuLayout = QVBoxLayout()
		incMenuLayout.setSpacing(2)
		incMenuLayout.addLayout(menu6Layout)
		incMenuLayout.addLayout(menu3Layout)
		incMenuLayout.addLayout(menu4Layout)
		incMenuLayout.addLayout(menu5Layout)

		menuLayout = QVBoxLayout()
		menuLayout.setSpacing(0)
		menuLayout.addWidget(textSeparatorLabel(self,"<b>menubar settings</b>"))
		menuLayout.addLayout(msLayout)
		menuLayout.addWidget(QLabel(' '))
		menuLayout.addWidget(textSeparatorLabel(self,"<b>menu display names</b>"))
		menuLayout.addWidget(self.menuNameDescription)
		menuLayout.addWidget(QLabel(' '))
		menuLayout.addLayout(nameMenuEntries)
		menuLayout.addWidget(QLabel(' '))
		menuLayout.addWidget(textSeparatorLabel(self,f"<b>\"{config.MAIN_MENU_WINDOWS_NAME}\" menu includes...</b>"))
		menuLayout.addLayout(incMenuLayout)
		menuLayout.addStretch()

		self.menuPage.setLayout(menuLayout)

		# Windowbar page

		self.windowbarPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Windowbar")
		entry.widget = self.windowbarPage
		entry.setIcon(QIcon(WINDOW_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.windowbarPage)

		self.windowbarDescription = QLabel("""
			<small>
			The <b>windowbar</b> is a toolbar widget that lists all (or some) of the open
			subwindows and allows you to switch between them by clicking on
			the subwindow's name. Individual windows can be hidden, shown, or manipulated
			by right-clicking on their entries. <b>Auto-hide</b> hides the <b>windowbar</b>
			when there are no entries to display.
			</small>
			""")
		self.windowbarDescription.setWordWrap(True)
		self.windowbarDescription.setAlignment(Qt.AlignJustify)

		self.windowBar = HTMLCheckBox(self)
		self.windowBar.setHtml(f"<b>Enable windowbar</b>")
		if config.SHOW_WINDOWBAR: self.windowBar.setChecked(True)
		self.windowBar.stateChanged.connect(self.changedWindowbarSetting)

		self.windowBarTop = QCheckBox(f"Display at top",self)
		if config.WINDOWBAR_TOP_OF_SCREEN: self.windowBarTop.setChecked(True)
		self.windowBarTop.stateChanged.connect(self.menuChange)

		self.windowBarServers = HTMLCheckBox(self)
		self.windowBarServers.setHtml(f"Servers")
		if config.WINDOWBAR_INCLUDE_SERVERS: self.windowBarServers.setChecked(True)
		self.windowBarServers.stateChanged.connect(self.menuChange)

		self.windowBarFloat = QCheckBox(f"Movable",self)
		if config.WINDOWBAR_CAN_FLOAT: self.windowBarFloat.setChecked(True)
		self.windowBarFloat.stateChanged.connect(self.menuChange)

		self.windowbarJustify = QComboBox(self)
		self.windowbarJustify.addItem(config.WINDOWBAR_JUSTIFY)
		if config.WINDOWBAR_JUSTIFY!='center': self.windowbarJustify.addItem('center')
		if config.WINDOWBAR_JUSTIFY!='left': self.windowbarJustify.addItem('left')
		if config.WINDOWBAR_JUSTIFY!='right': self.windowbarJustify.addItem('right')
		self.windowbarJustify.currentIndexChanged.connect(self.justifyChange)

		self.windowbarLabel = QLabel("Windowbar alignment: ")

		justifyLayout = QHBoxLayout()
		justifyLayout.addWidget(self.windowbarLabel)
		justifyLayout.addWidget(self.windowbarJustify)
		justifyLayout.addStretch()

		self.windowbarClick = HTMLCheckBox(self)
		self.windowbarClick.setHtml(f"Double-click to maximize subwindow")
		if config.WINDOWBAR_DOUBLECLICK_TO_SHOW_MAXIMIZED: self.windowbarClick.setChecked(True)
		self.windowbarClick.stateChanged.connect(self.menuChange)

		self.windowBarEditor = HTMLCheckBox(self)
		self.windowBarEditor.setHtml(f"Editors")
		if config.WINDOWBAR_INCLUDE_EDITORS: self.windowBarEditor.setChecked(True)
		self.windowBarEditor.stateChanged.connect(self.menuChange)

		self.windowBarFirst = HTMLCheckBox(self)
		self.windowBarFirst.setHtml(f"Always show active subwindow first")
		if config.ALWAYS_SHOW_CURRENT_WINDOW_FIRST: self.windowBarFirst.setChecked(True)
		self.windowBarFirst.stateChanged.connect(self.menuChange)

		self.windowbarMenu = HTMLCheckBox(self)
		self.windowbarMenu.setHtml(f"Right-click menu")
		if config.WINDOWBAR_MENU: self.windowbarMenu.setChecked(True)
		self.windowbarMenu.stateChanged.connect(self.menuChange)

		self.windowbarChannels = HTMLCheckBox(self)
		self.windowbarChannels.setHtml(f"Channels")
		if config.WINDOWBAR_INCLUDE_CHANNELS: self.windowbarChannels.setChecked(True)
		self.windowbarChannels.stateChanged.connect(self.menuChange)

		self.windowbarPrivate = HTMLCheckBox(self)
		self.windowbarPrivate.setHtml(f"Private chats")
		if config.WINDOWBAR_INCLUDE_PRIVATE: self.windowbarPrivate.setChecked(True)
		self.windowbarPrivate.stateChanged.connect(self.menuChange)

		self.windowbarLists = HTMLCheckBox(self)
		self.windowbarLists.setHtml(f"Channel lists")
		if config.WINDOWBAR_INCLUDE_LIST: self.windowbarLists.setChecked(True)
		self.windowbarLists.stateChanged.connect(self.menuChange)

		self.windowBarUnderline = HTMLCheckBox(self)
		self.windowBarUnderline.setHtml(f"<u>Underlined text</u>")
		if config.WINDOWBAR_UNDERLINE_ACTIVE_WINDOW: self.windowBarUnderline.setChecked(True)
		self.windowBarUnderline.stateChanged.connect(self.menuChange)

		self.windowbarManager = HTMLCheckBox(self)
		self.windowbarManager.setHtml(f"Log manager")
		if config.WINDOWBAR_INCLUDE_MANAGER: self.windowbarManager.setChecked(True)
		self.windowbarManager.stateChanged.connect(self.menuChange)

		self.windowbarUnread = HTMLCheckBox(self)
		self.windowbarUnread.setHtml(f"Flash on unread chat messages")
		if config.WINDOWBAR_SHOW_UNREAD_MESSAGES: self.windowbarUnread.setChecked(True)
		self.windowbarUnread.stateChanged.connect(self.menuChange)

		self.windowbarEntryMenu = HTMLCheckBox(self)
		self.windowbarEntryMenu.setHtml(f"Entry right-click menu")
		if config.WINDOWBAR_ENTRY_MENU: self.windowbarEntryMenu.setChecked(True)
		self.windowbarEntryMenu.stateChanged.connect(self.menuChange)

		self.serverHidden = HTMLCheckBox(self)
		self.serverHidden.setHtml(f"Server")
		if config.SHOW_HIDDEN_SERVER_WINDOWS_IN_WINDOWBAR: self.serverHidden.setChecked(True)
		self.serverHidden.stateChanged.connect(self.menuChange)

		self.channelHidden = HTMLCheckBox(self)
		self.channelHidden.setHtml(f"Channel")
		if config.SHOW_HIDDEN_CHANNEL_WINDOWS_IN_WINDOWBAR: self.channelHidden.setChecked(True)
		self.channelHidden.stateChanged.connect(self.menuChange)

		self.privateHidden = HTMLCheckBox(self)
		self.privateHidden.setHtml(f"Private chats")
		if config.SHOW_HIDDEN_PRIVATE_WINDOWS_IN_WINDOWBAR: self.privateHidden.setChecked(True)
		self.privateHidden.stateChanged.connect(self.menuChange)

		self.autoHide = HTMLCheckBox(self)
		self.autoHide.setHtml(f"Auto-hide")
		if config.HIDE_WINDOWBAR_IF_EMPTY: self.autoHide.setChecked(True)
		self.autoHide.stateChanged.connect(self.menuChange)

		self.windowbarReadme = HTMLCheckBox(self)
		self.windowbarReadme.setHtml(f"README")
		if config.WINDOWBAR_INCLUDE_README: self.windowbarReadme.setChecked(True)
		self.windowbarReadme.stateChanged.connect(self.menuChange)

		self.windowBarBold = HTMLCheckBox(self)
		self.windowBarBold.setHtml(f"<b>Bold text</b>")
		if config.WINDOWBAR_BOLD_ACTIVE_WINDOW: self.windowBarBold.setChecked(True)
		self.windowBarBold.stateChanged.connect(self.menuChange)

		self.windowbarMention = HTMLCheckBox(self)
		self.windowbarMention.setHtml(f"Flash on unread nickname mentions")
		if config.WINDOWBAR_SHOW_UNREAD_MENTIONS: self.windowbarMention.setChecked(True)
		self.windowbarMention.stateChanged.connect(self.menuChange)

		self.windowbarChannelTopic = HTMLCheckBox(self)
		self.windowbarChannelTopic.setHtml(f"Channel topic in tooltip")
		if config.WINDOWBAR_TOPIC_IN_TOOLTIP: self.windowbarChannelTopic.setChecked(True)
		self.windowbarChannelTopic.stateChanged.connect(self.menuChange)

		self.windowBarHover = HTMLCheckBox(self)
		self.windowBarHover.setHtml(f"<b>Bold</b> on mouse hover")
		if config.WINDOWBAR_HOVER_EFFECT: self.windowBarHover.setChecked(True)
		self.windowBarHover.stateChanged.connect(self.menuChange)

		self.windowBarIcons = HTMLCheckBox(self)
		self.windowBarIcons.setHtml(f"Show subwindow icons")
		if config.WINDOWBAR_SHOW_ICONS: self.windowBarIcons.setChecked(True)
		self.windowBarIcons.stateChanged.connect(self.menuChange)

		self.windowbarSort = QComboBox(self)
		if config.WINDOWBAR_SORT.casefold()=="creation": self.windowbarSort.addItem("creation")
		if config.WINDOWBAR_SORT.casefold()=="reverse": self.windowbarSort.addItem("reverse creation")
		if config.WINDOWBAR_SORT.casefold()=="alpha": self.windowbarSort.addItem("alphabetically")
		if config.WINDOWBAR_SORT.casefold()=="ralpha": self.windowbarSort.addItem("reverse alphabetically")
		if config.WINDOWBAR_SORT!='creation': self.windowbarSort.addItem('creation')
		if config.WINDOWBAR_SORT!='reverse': self.windowbarSort.addItem('reverse creation')
		if config.WINDOWBAR_SORT!='alpha': self.windowbarSort.addItem('alphabetically')
		if config.WINDOWBAR_SORT!='falpha': self.windowbarSort.addItem('reverse alphabetically')
		self.windowbarSort.currentIndexChanged.connect(self.sortChange)

		self.windowbarSortLabel = QLabel("Sort entries by: ")

		sortLayout = QHBoxLayout()
		sortLayout.addWidget(self.windowbarSortLabel)
		sortLayout.addWidget(self.windowbarSort)
		sortLayout.addStretch()

		self.windowBarItalix = HTMLCheckBox(self)
		self.windowBarItalix.setHtml(f"<i>Italics</i>")
		if config.WINDOWBAR_ITALICS_ACTIVE_WINDOW: self.windowBarItalix.setChecked(True)
		self.windowBarItalix.stateChanged.connect(self.menuChange)

		self.wbiTitle = textSeparatorLabel(self,"<b>windowbar includes...</b>")
		self.wbshswTitle = textSeparatorLabel(self,"<b>show hidden subwindows</b>")
		self.wbsaswiTitle = textSeparatorLabel(self,"<b>show active subwindow in...</b>")

		if not config.SHOW_WINDOWBAR:
			self.windowBarFloat.setEnabled(False)
			self.windowBarTop.setEnabled(False)
			self.windowBarServers.setEnabled(False)
			self.windowbarJustify.setEnabled(False)
			self.windowBarIcons.setEnabled(False)
			self.windowbarClick.setEnabled(False)
			self.windowBarEditor.setEnabled(False)
			self.windowBarFirst.setEnabled(False)
			self.windowbarMenu.setEnabled(False)
			self.windowbarPrivate.setEnabled(False)
			self.windowbarChannels.setEnabled(False)
			self.windowbarLists.setEnabled(False)
			self.windowBarUnderline.setEnabled(False)
			self.windowBarHover.setEnabled(False)
			self.windowbarLabel.setEnabled(False)
			self.windowbarManager.setEnabled(False)
			self.windowbarUnread.setEnabled(False)
			self.windowbarEntryMenu.setEnabled(False)
			self.serverHidden.setEnabled(False)
			self.channelHidden.setEnabled(False)
			self.privateHidden.setEnabled(False)
			self.autoHide.setEnabled(False)
			self.windowbarReadme.setEnabled(False)
			self.windowBarBold.setEnabled(False)
			self.windowbarMention.setEnabled(False)
			self.windowbarChannelTopic.setEnabled(False)
			self.windowbarSortLabel.setEnabled(False)
			self.windowbarSort.setEnabled(False)
			self.windowBarItalix.setEnabled(False)
			self.wbiTitle.setEnabled(False)
			self.wbshswTitle.setEnabled(False)
			self.wbsaswiTitle.setEnabled(False)

		incLayout1 = QHBoxLayout()
		incLayout1.setSpacing(0)
		incLayout1.addWidget(self.windowbarChannels)
		incLayout1.addWidget(self.windowbarPrivate)
		incLayout1.addWidget(self.windowBarServers)

		incLayout2 = QHBoxLayout()
		incLayout2.setSpacing(0)
		incLayout2.addWidget(self.windowBarEditor)
		incLayout2.addWidget(self.windowbarLists)
		incLayout2.addWidget(self.windowbarManager)

		incLayout3 = QHBoxLayout()
		incLayout3.setSpacing(0)
		incLayout3.addWidget(self.windowbarReadme)
		incLayout3.addStretch()

		includesLayout = QVBoxLayout()
		includesLayout.setSpacing(2)
		includesLayout.addWidget(self.wbiTitle)
		includesLayout.addLayout(incLayout1)
		includesLayout.addLayout(incLayout2)
		includesLayout.addLayout(incLayout3)

		windowbar1Layout = QHBoxLayout()
		windowbar1Layout.addStretch()
		windowbar1Layout.addWidget(self.windowBar)
		windowbar1Layout.addStretch()

		windowbar2Layout = QHBoxLayout()
		windowbar2Layout.addWidget(self.windowBarFloat)
		windowbar2Layout.addStretch()
		windowbar2Layout.addWidget(self.windowBarTop)
		windowbar2Layout.addStretch()
		windowbar2Layout.addWidget(self.autoHide)
		windowbar2Layout.addStretch()

		hiddenLayout = QHBoxLayout()
		hiddenLayout.setSpacing(0)
		hiddenLayout.addStretch()
		hiddenLayout.addWidget(self.serverHidden)
		hiddenLayout.addStretch()
		hiddenLayout.addWidget(self.channelHidden)
		hiddenLayout.addStretch()
		hiddenLayout.addWidget(self.privateHidden)
		hiddenLayout.addStretch()

		hiddenMaster = QVBoxLayout()
		hiddenMaster.setSpacing(0)
		hiddenMaster.addWidget(self.wbshswTitle)
		hiddenMaster.addLayout(hiddenLayout)

		wbAppearLayout = QHBoxLayout()
		wbAppearLayout.setSpacing(0)
		wbAppearLayout.addStretch()
		wbAppearLayout.addWidget(self.windowBarBold)
		wbAppearLayout.addStretch()
		wbAppearLayout.addWidget(self.windowBarUnderline)
		wbAppearLayout.addStretch()
		wbAppearLayout.addWidget(self.windowBarItalix)
		wbAppearLayout.addStretch()

		wbAppearMaster = QVBoxLayout()
		wbAppearMaster.setSpacing(0)
		wbAppearMaster.addWidget(self.wbsaswiTitle)
		wbAppearMaster.addLayout(wbAppearLayout)

		wbstuffOpts1 = QHBoxLayout()
		wbstuffOpts1.addWidget(self.windowBarHover)
		wbstuffOpts1.addWidget(self.windowBarIcons)

		wbstuffOpts2 = QHBoxLayout()
		wbstuffOpts2.addWidget(self.windowbarMenu)
		wbstuffOpts2.addWidget(self.windowbarEntryMenu)

		wbstuffOpts = QVBoxLayout()
		wbstuffOpts.addLayout(wbstuffOpts1)
		wbstuffOpts.addLayout(wbstuffOpts2)

		wbOther = QVBoxLayout()
		wbOther.setSpacing(4)
		wbOther.addLayout(justifyLayout)
		wbOther.addLayout(sortLayout)

		wbOpts = QVBoxLayout()
		wbOpts.setSpacing(2)
		wbOpts.addWidget(self.windowbarDescription)
		wbOpts.addWidget(QLabel(' '))
		wbOpts.addLayout(windowbar1Layout)
		wbOpts.addWidget(QLabel(' '))
		wbOpts.addLayout(windowbar2Layout)
		wbOpts.addLayout(wbstuffOpts)
		wbOpts.addWidget(self.windowBarFirst)
		wbOpts.addWidget(self.windowbarClick)
		wbOpts.addWidget(self.windowbarUnread)
		wbOpts.addWidget(self.windowbarMention)
		wbOpts.addWidget(self.windowbarChannelTopic)
		wbOpts.addLayout(wbOther)

		bottomWb = QVBoxLayout()
		bottomWb.setSpacing(0)
		bottomWb.addWidget(QLabel(' '))
		bottomWb.addLayout(wbAppearMaster)
		bottomWb.addWidget(QLabel(' '))
		bottomWb.addLayout(includesLayout)
		bottomWb.addWidget(QLabel(' '))
		bottomWb.addLayout(hiddenMaster)

		windowbarLayout = QVBoxLayout()
		windowbarLayout.setSpacing(0)
		windowbarLayout.addWidget(textSeparatorLabel(self,"<b>windowbar settings</b>"))
		windowbarLayout.addLayout(wbOpts)
		windowbarLayout.addLayout(bottomWb)
		windowbarLayout.addStretch()

		self.windowbarPage.setLayout(windowbarLayout)

		# Subwindows

		self.subwindowPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Subwindows")
		entry.widget = self.subwindowPage
		entry.setIcon(QIcon(SUBWINDOW_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.subwindowPage)

		self.showInfo = HTMLCheckBox(self)
		self.showInfo.setHtml(f"Show nickname display on all chat subwindows")
		if config.SHOW_USER_INFO_ON_CHAT_WINDOWS: self.showInfo.setChecked(True)
		self.showInfo.stateChanged.connect(self.changedSettingRerenderNickShow)
		
		self.showInputMenu = HTMLCheckBox(self)
		self.showInputMenu.setHtml(f"Enable input options menu button")
		if config.SHOW_INPUT_MENU: self.showInputMenu.setChecked(True)
		self.showInputMenu.stateChanged.connect(self.changedSettingInputMenu)

		self.showContext = HTMLCheckBox(self)
		self.showContext.setHtml(f"Right-click menus on channel, private, and")
		if config.SHOW_CHAT_CONTEXT_MENUS: self.showContext.setChecked(True)
		self.showContext.stateChanged.connect(self.changedSetting)

		zspacer = QLabel()
		zspacer.setFixedWidth(self.showContext.style().pixelMetric(QStyle.PM_IndicatorWidth) * 2)

		self.showContext2 = QLabel("server chat displays",self)

		refLine = QHBoxLayout()
		refLine.addWidget(zspacer)
		refLine.addWidget(self.showContext2)

		showConLayout = QVBoxLayout()
		showConLayout.setSpacing(0)
		showConLayout.addWidget(self.showContext)
		showConLayout.addLayout(refLine)

		self.showStatusServer = QCheckBox("Servers",self)
		if config.SHOW_STATUS_BAR_ON_SERVER_WINDOWS: self.showStatusServer.setChecked(True)
		self.showStatusServer.stateChanged.connect(self.changedSettingStatusBar)

		self.showStatusChat = QCheckBox("Chats",self)
		if config.SHOW_STATUS_BAR_ON_CHAT_WINDOWS: self.showStatusChat.setChecked(True)
		self.showStatusChat.stateChanged.connect(self.changedSettingStatusBar)

		self.displayServNicks = HTMLCheckBox(self)
		self.displayServNicks.setHtml(f"Show nickname display on server subwindow")
		if config.DISPLAY_NICK_ON_SERVER_WINDOWS: self.displayServNicks.setChecked(True)
		self.displayServNicks.stateChanged.connect(self.changedSettingRerenderNickShow)
		
		self.showServToolbar = HTMLCheckBox(self)
		self.showServToolbar.setHtml(f"Show toolbar on server subwindows")
		if config.SHOW_SERVER_WINDOW_TOOLBAR: self.showServToolbar.setChecked(True)
		self.showServToolbar.stateChanged.connect(self.changedSettingServToolbar)

		self.showServRefresh = HTMLCheckBox(self)
		self.showServRefresh.setHtml(f"Show channel list refresh button on server")
		if config.SHOW_LIST_REFRESH_BUTTON_ON_SERVER_WINDOWS: self.showServRefresh.setChecked(True)
		self.showServRefresh.stateChanged.connect(self.changedSettingRefreshList)

		rspacer = QLabel()
		rspacer.setFixedWidth(self.showServRefresh.style().pixelMetric(QStyle.PM_IndicatorWidth) * 2)

		self.showServRefresh2 = QLabel("subwindow toolbars and menus",self)

		refLine = QHBoxLayout()
		refLine.addWidget(rspacer)
		refLine.addWidget(self.showServRefresh2)

		showServRefreshLayout = QVBoxLayout()
		showServRefreshLayout.setSpacing(0)
		showServRefreshLayout.addWidget(self.showServRefresh)
		showServRefreshLayout.addLayout(refLine)

		self.showServList = HTMLCheckBox(self)
		self.showServList.setHtml(f"Show channel list button on server")
		if config.SHOW_CHANNEL_LIST_BUTTON_ON_SERVER_WINDOWS: self.showServList.setChecked(True)
		self.showServList.stateChanged.connect(self.changedSettingRefreshList)

		qspacer = QLabel()
		qspacer.setFixedWidth(self.showServList.style().pixelMetric(QStyle.PM_IndicatorWidth) * 2)

		self.showServList2 = QLabel("subwindow toolbars and menus",self)

		servLine = QHBoxLayout()
		servLine.addWidget(qspacer)
		servLine.addWidget(self.showServList2)

		showServListLayout = QVBoxLayout()
		showServListLayout.setSpacing(0)
		showServListLayout.addWidget(self.showServList)
		showServListLayout.addLayout(servLine)

		self.showStatusList = QCheckBox("Channel lists",self)
		if config.SHOW_STATUS_BAR_ON_LIST_WINDOWS: self.showStatusList.setChecked(True)
		self.showStatusList.stateChanged.connect(self.changedSettingStatusBar)

		self.showStatusEditor = QCheckBox("Editors",self)
		if config.SHOW_STATUS_BAR_ON_EDITOR_WINDOWS: self.showStatusEditor.setChecked(True)
		self.showStatusEditor.stateChanged.connect(self.changedSettingStatusBar)

		self.showUsermodes = HTMLCheckBox(self)
		self.showUsermodes.setHtml(f"Show usermodes in nickname display")
		if config.SHOW_USERMODE_DISPLAY: self.showUsermodes.setChecked(True)
		self.showUsermodes.stateChanged.connect(self.changedSettingRerenderNickShow)

		if not config.SHOW_USER_INFO_ON_CHAT_WINDOWS and not config.DISPLAY_NICK_ON_SERVER_WINDOWS:
			self.showUsermodes.setEnabled(False)

		statusLayout = QHBoxLayout()
		statusLayout.addStretch()
		statusLayout.addWidget(self.showStatusServer)
		statusLayout.addStretch()
		statusLayout.addWidget(self.showStatusChat)
		statusLayout.addStretch()
		statusLayout.addWidget(self.showStatusList)
		statusLayout.addStretch()
		statusLayout.addWidget(self.showStatusEditor)
		statusLayout.addStretch()

		self.enableDisconnect = HTMLCheckBox(self)
		self.enableDisconnect.setHtml(f"Closing server subwindow disconnects")
		if config.CLOSING_SERVER_WINDOW_DISCONNECTS: self.enableDisconnect.setChecked(True)
		self.enableDisconnect.stateChanged.connect(self.changedSetting)
		
		self.hideServer = HTMLCheckBox(self)
		self.hideServer.setHtml(f"Hide server subwindows when registered")
		if config.HIDE_SERVER_WINDOWS_ON_SIGNON: self.hideServer.setChecked(True)
		self.hideServer.stateChanged.connect(self.changedSetting)

		self.autoMaxSubwindow = HTMLCheckBox(self)
		self.autoMaxSubwindow.setHtml(f"Maximize new subwindows")
		if config.MAXIMIZE_SUBWINDOWS_ON_CREATION: self.autoMaxSubwindow.setChecked(True)
		self.autoMaxSubwindow.stateChanged.connect(self.changedSetting)

		self.mdiCreation = QRadioButton("Creation")
		self.mdiCreation.toggled.connect(self.selCreation)

		self.mdiStacking = QRadioButton("Stack")
		self.mdiStacking.toggled.connect(self.selStacking)

		self.mdiActivation = QRadioButton("Activation")
		self.mdiActivation.toggled.connect(self.selActivation)

		if config.SET_SUBWINDOW_ORDER=="creation": self.mdiCreation.setChecked(True)
		if config.SET_SUBWINDOW_ORDER=="stacking": self.mdiStacking.setChecked(True)
		if config.SET_SUBWINDOW_ORDER=="activation": self.mdiActivation.setChecked(True)

		orderLayout = QHBoxLayout()
		orderLayout.addStretch()
		orderLayout.addWidget(self.mdiCreation)
		orderLayout.addStretch()
		orderLayout.addWidget(self.mdiStacking)
		orderLayout.addStretch()
		orderLayout.addWidget(self.mdiActivation)
		orderLayout.addStretch()

		self.windowRubberSize = HTMLCheckBox(self)
		self.windowRubberSize.setHtml(f"Rubber-band subwindow resize")
		if config.RUBBER_BAND_RESIZE: self.windowRubberSize.setChecked(True)
		self.windowRubberSize.stateChanged.connect(self.changedSettingRubberband)

		self.windowRubberMove = HTMLCheckBox(self)
		self.windowRubberMove.setHtml(f"Rubber-band subwindow move")
		if config.RUBBER_BAND_MOVE: self.windowRubberMove.setChecked(True)
		self.windowRubberMove.stateChanged.connect(self.changedSettingRubberband)

		self.snapWindows = QCheckBox("Snap subwindows together within",self)
		if config.SUBWINDOW_SNAPPING: self.snapWindows.setChecked(True)
		self.snapWindows.stateChanged.connect(self.changedSettingSnapWindow)

		self.snapDistanceSpec = QLabel(" pixels")
		self.snapDistance = QSpinBox()
		self.snapDistance.setRange(MINIMUM_WINDOW_SNAP,MAXIMUM_WINDOW_SNAP)
		self.snapDistance.setValue(self.SUBWINDOW_SNAP_DISTANCE)
		self.snapDistance.valueChanged.connect(self.updateDistance)

		if not config.SUBWINDOW_SNAPPING:
			self.snapDistance.setEnabled(False)

		distanceLayout = QHBoxLayout()
		distanceLayout.addWidget(self.snapWindows)
		distanceLayout.addWidget(self.snapDistance)
		distanceLayout.addWidget(self.snapDistanceSpec)
		distanceLayout.addStretch()

		self.showLongMessage = HTMLCheckBox(self)
		self.showLongMessage.setHtml(f"Enable long message indicator")
		if config.DISPLAY_LONG_MESSAGE_INDICATOR: self.showLongMessage.setChecked(True)
		self.showLongMessage.stateChanged.connect(self.changedSetting)

		self.enableNickClick = HTMLCheckBox(self)
		self.enableNickClick.setHtml(f"Double-click nickname display to change nickname")
		if config.DOUBLECLICK_NICK_DISPLAY: self.enableNickClick.setChecked(True)
		self.enableNickClick.stateChanged.connect(self.changedSetting)

		if not config.SHOW_USER_INFO_ON_CHAT_WINDOWS and not config.DISPLAY_NICK_ON_SERVER_WINDOWS:
			self.enableNickClick.setEnabled(False)

		self.sizeLabel = QLabel(f"&nbsp;Initial subwindow size: <b>{self.subWidth}x{self.subHeight}</b>",self)

		sizeButton = QPushButton("")
		sizeButton.clicked.connect(self.setWinsize)
		sizeButton.setAutoDefault(False)

		fm = QFontMetrics(self.font())
		fheight = fm.height()
		sizeButton.setFixedSize(fheight + SETTINGS_BUTTON_ADDON_SIZE,fheight + SETTINGS_BUTTON_ADDON_SIZE)
		sizeButton.setIcon(QIcon(EDIT_ICON))
		sizeButton.setToolTip("Change initial subwindow size")

		self.statusInfo = HTMLCheckBox(self)
		self.statusInfo.setHtml(f"Show chat and connection type in subwindow")
		if config.DISPLAY_WINDOW_INFORMATION_IN_STATUSBAR: self.statusInfo.setChecked(True)
		self.statusInfo.stateChanged.connect(self.changedSettingStatusBar)

		xyspacer = QLabel()
		xyspacer.setFixedWidth(self.statusInfo.style().pixelMetric(QStyle.PM_IndicatorWidth) * 2)

		self.slStatusInfo = QLabel("status bar",self)

		if not config.SHOW_STATUS_BAR_ON_SERVER_WINDOWS:
			if not config.SHOW_STATUS_BAR_ON_CHAT_WINDOWS:
				self.statusInfo.setEnabled(False)
				self.slStatusInfo.setEnabled(False)

		refLine = QHBoxLayout()
		refLine.addWidget(xyspacer)
		refLine.addWidget(self.slStatusInfo)

		sciStatusLayout = QVBoxLayout()
		sciStatusLayout.setSpacing(0)
		sciStatusLayout.addWidget(self.statusInfo)
		sciStatusLayout.addLayout(refLine)

		sizeLayout = QHBoxLayout()
		sizeLayout.addWidget(sizeButton)
		sizeLayout.addWidget(self.sizeLabel)
		
		swsSettings = QVBoxLayout()
		swsSettings.setSpacing(0)
		swsSettings.addWidget(self.autoMaxSubwindow)
		swsSettings.addLayout(distanceLayout)
		swsSettings.addLayout(showConLayout)
		swsSettings.addWidget(self.windowRubberSize)
		swsSettings.addWidget(self.windowRubberMove)
		swsSettings.addWidget(self.showInputMenu)
		swsSettings.addWidget(self.showLongMessage)
		swsSettings.addWidget(self.showInfo)
		swsSettings.addWidget(self.showUsermodes)
		swsSettings.addWidget(self.enableNickClick)
		swsSettings.addLayout(sciStatusLayout)

		ssLayout = QVBoxLayout()
		ssLayout.setSpacing(0)
		ssLayout.addWidget(self.showServToolbar)
		ssLayout.addLayout(showServListLayout)
		ssLayout.addLayout(showServRefreshLayout)
		ssLayout.addWidget(self.displayServNicks)
		ssLayout.addWidget(self.enableDisconnect)
		ssLayout.addWidget(self.hideServer)

		self.subwBackgroundLabel = QLabel(f" ",self)

		if config.SUBWINDOW_BACKGROUND=="":
			self.subwBackgroundLabel.setText("<b>No background image</b>")
		else:
			lt = elide_text(os.path.basename(config.SUBWINDOW_BACKGROUND),20)
			self.subwBackgroundLabel.setText(f"<b>{lt}</b>")

		subwbackgroundButton = QPushButton("")
		subwbackgroundButton.clicked.connect(self.getsubwBackground)
		subwbackgroundButton.setAutoDefault(False)

		swbackgroundDefault = QPushButton(" No image ")
		swbackgroundDefault.clicked.connect(self.subwbackgroundDefault)
		fm = QFontMetrics(self.font())
		fheight = fm.height()
		swbackgroundDefault.setFixedHeight(fheight + SETTINGS_BUTTON_ADDON_SIZE)
		swbackgroundDefault.setAutoDefault(False)
		swbackgroundDefault.setToolTip("Reset to default")

		fm = QFontMetrics(self.font())
		fheight = fm.height()
		subwbackgroundButton.setFixedSize(fheight + SETTINGS_BUTTON_ADDON_SIZE,fheight + SETTINGS_BUTTON_ADDON_SIZE)
		subwbackgroundButton.setIcon(QIcon(IMAGE_ICON))
		subwbackgroundButton.setToolTip("Change subwindow background")

		subwbackgroundLayout = QHBoxLayout()
		subwbackgroundLayout.addWidget(subwbackgroundButton)
		subwbackgroundLayout.addWidget(self.subwBackgroundLabel)
		subwbackgroundLayout.addStretch()
		subwbackgroundLayout.addWidget(swbackgroundDefault)

		sizeLayoutCenter = QHBoxLayout()
		sizeLayoutCenter.addStretch()
		sizeLayoutCenter.addLayout(sizeLayout)
		sizeLayoutCenter.addStretch()

		orderLayout2 = QVBoxLayout()
		orderLayout2.setSpacing(0)
		orderLayout2.addWidget(textSeparatorLabel(self,"<b>order subwindows on...</b>"))
		orderLayout2.addLayout(orderLayout)

		statusLayout2 = QVBoxLayout()
		statusLayout2.setSpacing(0)
		statusLayout2.addWidget(textSeparatorLabel(self,"<b>show status bars on these subwindow types</b>"))
		statusLayout2.addLayout(statusLayout)

		subwindowLayout = QVBoxLayout()
		subwindowLayout.addWidget(textSeparatorLabel(self,"<b>subwindow settings</b>"))
		subwindowLayout.addLayout(sizeLayoutCenter)
		subwindowLayout.addLayout(swsSettings)
		subwindowLayout.addWidget(textSeparatorLabel(self,"<b>server subwindow settings</b>"))
		subwindowLayout.addLayout(ssLayout)
		subwindowLayout.addWidget(textSeparatorLabel(self,"<b>subwindow background image</b>"))
		subwindowLayout.addLayout(subwbackgroundLayout)
		subwindowLayout.addLayout(orderLayout2)
		subwindowLayout.addLayout(statusLayout2)
		
		subwindowLayout.addStretch()

		self.subwindowPage.setLayout(subwindowLayout)

		# Systray page

		self.systrayPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("System Tray")
		entry.widget = self.systrayPage
		entry.setIcon(QIcon(SYSTRAY_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.systrayPage)

		self.showSystrayMenu = HTMLCheckBox(self)
		self.showSystrayMenu.setHtml(f"Show right-click menu")
		if config.SYSTRAY_MENU: self.showSystrayMenu.setChecked(True)
		self.showSystrayMenu.stateChanged.connect(self.changedSystrayMin)

		self.minSystray = HTMLCheckBox(self)
		self.minSystray.setHtml(f"Minimize application to system tray")
		if config.MINIMIZE_TO_SYSTRAY: self.minSystray.setChecked(True)
		self.minSystray.stateChanged.connect(self.changedSystrayMin)

		self.systrayNotify = HTMLCheckBox(self)
		self.systrayNotify.setHtml(f"Show system tray notifications when minimized")
		if config.FLASH_SYSTRAY_NOTIFICATION: self.systrayNotify.setChecked(True)
		self.systrayNotify.stateChanged.connect(self.changedSystrayNotification)

		wspacer = QLabel()
		wspacer.setFixedWidth(self.systrayNotify.style().pixelMetric(QStyle.PM_IndicatorWidth) * 2)

		self.systrayNotify2 = QLabel("to system tray",self)

		refLine = QHBoxLayout()
		refLine.addWidget(wspacer)
		refLine.addWidget(self.systrayNotify2)

		systrayNotifyLayout = QVBoxLayout()
		systrayNotifyLayout.setSpacing(0)
		systrayNotifyLayout.addWidget(self.systrayNotify)
		systrayNotifyLayout.addLayout(refLine)

		self.listSystray = HTMLCheckBox(self)
		self.listSystray.setHtml(f"List notifications in tooltip")
		if config.FLASH_SYSTRAY_LIST: self.listSystray.setChecked(True)
		self.listSystray.stateChanged.connect(self.changedSetting)

		self.systrayDisconnect = HTMLCheckBox(self)
		self.systrayDisconnect.setHtml(f"Server disconnect")
		if config.FLASH_SYSTRAY_DISCONNECT: self.systrayDisconnect.setChecked(True)
		self.systrayDisconnect.stateChanged.connect(self.changedSetting)

		self.systrayNickname = HTMLCheckBox(self)
		self.systrayNickname.setHtml(f"Nickname mentions")
		if config.FLASH_SYSTRAY_NICKNAME: self.systrayNickname.setChecked(True)
		self.systrayNickname.stateChanged.connect(self.changedSetting)
		
		self.systrayPrivate = HTMLCheckBox(self)
		self.systrayPrivate.setHtml(f"Private messages")
		if config.FLASH_SYSTRAY_PRIVATE: self.systrayPrivate.setChecked(True)
		self.systrayPrivate.stateChanged.connect(self.changedSetting)
		
		self.systrayKick = HTMLCheckBox(self)
		self.systrayKick.setHtml(f"Channel kick")
		if config.FLASH_SYSTRAY_KICK: self.systrayKick.setChecked(True)
		self.systrayKick.stateChanged.connect(self.changedSetting)

		self.systrayInvite = HTMLCheckBox(self)
		self.systrayInvite.setHtml(f"Channel invite")
		if config.FLASH_SYSTRAY_INVITE: self.systrayInvite.setChecked(True)
		self.systrayInvite.stateChanged.connect(self.changedSetting)
		
		self.systrayNotice = HTMLCheckBox(self)
		self.systrayNotice.setHtml(f"Notice")
		if config.FLASH_SYSTRAY_NOTICE: self.systrayNotice.setChecked(True)
		self.systrayNotice.stateChanged.connect(self.changedSetting)

		self.systrayMode = HTMLCheckBox(self)
		self.systrayMode.setHtml(f"Mode set on user")
		if config.FLASH_SYSTRAY_MODE: self.systrayMode.setChecked(True)
		self.systrayMode.stateChanged.connect(self.changedSetting)

		self.systrayChannel = HTMLCheckBox(self)
		self.systrayChannel.setHtml(f"Channel chat")
		if config.FLASH_SYSTRAY_CHANNEL: self.systrayChannel.setChecked(True)
		self.systrayChannel.stateChanged.connect(self.changedSetting)
		
		self.systrayMinOnClose = HTMLCheckBox(self)
		self.systrayMinOnClose.setHtml(f"Closing main window with window controls")
		if config.CLOSING_WINDOW_MINIMIZES_TO_TRAY: self.systrayMinOnClose.setChecked(True)
		self.systrayMinOnClose.stateChanged.connect(self.changedSetting)

		xspacer = QLabel()
		xspacer.setFixedWidth(self.systrayMinOnClose.style().pixelMetric(QStyle.PM_IndicatorWidth) * 2)

		self.systrayMinOnClose2 = QLabel("minimizes application to tray",self)

		refLine = QHBoxLayout()
		refLine.addWidget(xspacer)
		refLine.addWidget(self.systrayMinOnClose2)

		systrayCloseLayout = QVBoxLayout()
		systrayCloseLayout.setSpacing(0)
		systrayCloseLayout.addWidget(self.systrayMinOnClose)
		systrayCloseLayout.addLayout(refLine)

		self.showSystray = HTMLCheckBox(self)
		self.showSystray.setHtml(f"<b>Enable system tray icon</b>")
		if config.SHOW_SYSTRAY_ICON: self.showSystray.setChecked(True)
		self.showSystray.stateChanged.connect(self.changedSystrayMin)

		nickPriv = QHBoxLayout()
		nickPriv.addWidget(self.systrayNickname)
		nickPriv.addWidget(self.systrayPrivate)

		kickInvite = QHBoxLayout()
		kickInvite.addWidget(self.systrayKick)
		kickInvite.addWidget(self.systrayInvite)

		noticeMode = QHBoxLayout()
		noticeMode.addWidget(self.systrayNotice)
		noticeMode.addWidget(self.systrayMode)

		channelDisco = QHBoxLayout()
		channelDisco.addWidget(self.systrayDisconnect)
		channelDisco.addWidget(self.systrayChannel)

		notiLayout = QVBoxLayout()
		notiLayout.setSpacing(0)
		notiLayout.addLayout(nickPriv)
		notiLayout.addLayout(kickInvite)
		notiLayout.addLayout(noticeMode)
		notiLayout.addLayout(channelDisco)

		self.setFlashInterval = QLabel("Flash icon every ")

		self.flashInterval = QComboBox(self)
		added = False
		if config.FLASH_SYSTRAY_SPEED==250:
			self.flashInterval.addItem("250 ms")
			added = True
		if config.FLASH_SYSTRAY_SPEED==500:
			self.flashInterval.addItem("500 ms")
			added = True
		if config.FLASH_SYSTRAY_SPEED==750:
			self.flashInterval.addItem("750 ms")
			added = True
		if config.FLASH_SYSTRAY_SPEED==1000:
			self.flashInterval.addItem("1 second")
			added = True
		if added==False: self.flashInterval.addItem(f"{config.FLASH_SYSTRAY_SPEED} ms")
		if config.FLASH_SYSTRAY_SPEED!=250: self.flashInterval.addItem("250 ms")
		if config.FLASH_SYSTRAY_SPEED!=500: self.flashInterval.addItem("500 ms")
		if config.FLASH_SYSTRAY_SPEED!=750: self.flashInterval.addItem("750 ms")
		if config.FLASH_SYSTRAY_SPEED!=1000: self.flashInterval.addItem("1 second")
		self.flashInterval.currentIndexChanged.connect(self.flashChange)

		flashBox = QHBoxLayout()
		flashBox.addWidget(self.setFlashInterval)
		flashBox.addWidget(self.flashInterval)
		flashBox.addStretch()

		self.doubleclickRestore = HTMLCheckBox(self)
		self.doubleclickRestore.setHtml(f"Click systray icon to toggle window visibility")
		if config.CLICK_SYSTRAY_ICON_TO_TOGGLE_VISIBILITY: self.doubleclickRestore.setChecked(True)
		self.doubleclickRestore.stateChanged.connect(self.changedSetting)
		
		self.stmConnections = HTMLCheckBox(self)
		self.stmConnections.setHtml(f"Active connections")
		if config.SHOW_CONNECTIONS_IN_SYSTRAY_MENU: self.stmConnections.setChecked(True)
		self.stmConnections.stateChanged.connect(self.changedSettingConnections)

		self.stmNick = HTMLCheckBox(self)
		self.stmNick.setHtml(f"<b><code>NICK</code></b>")
		if config.SHOW_NICK_IN_SYSTRAY_MENU: self.stmNick.setChecked(True)
		self.stmNick.stateChanged.connect(self.changedSetting)

		self.stmJoin = HTMLCheckBox(self)
		self.stmJoin.setHtml(f"<b><code>JOIN</code></b>")
		if config.SHOW_JOIN_IN_SYSTRAY_MENU: self.stmJoin.setChecked(True)
		self.stmJoin.stateChanged.connect(self.changedSetting)

		self.stmAway = HTMLCheckBox(self)
		self.stmAway.setHtml(f"<b><code>AWAY</code></b> and <b><code>BACK</code></b>")
		if config.SHOW_AWAY_IN_SYSTRAY_MENU: self.stmAway.setChecked(True)
		self.stmAway.stateChanged.connect(self.changedSetting)

		menuRow1 = QHBoxLayout()
		menuRow1.addStretch()
		menuRow1.addWidget(self.stmConnections)
		menuRow1.addStretch()

		menuRow3 = QHBoxLayout()
		menuRow3.addStretch()
		menuRow3.addWidget(self.stmNick)
		menuRow3.addStretch()
		menuRow3.addWidget(self.stmJoin)
		menuRow3.addStretch()
		menuRow3.addWidget(self.stmAway)
		menuRow3.addStretch()

		menuBox = QVBoxLayout()
		menuBox.setSpacing(2)
		menuBox.addLayout(menuRow1)
		menuBox.addLayout(menuRow3)

		if not config.SYSTRAY_MENU:
			self.stmConnections.setEnabled(False)
			self.stmNick.setEnabled(False)
			self.stmJoin.setEnabled(False)
			self.stmAway.setEnabled(False)
			self.stmiTitle.setEnabled(False)

		if not config.SHOW_CONNECTIONS_IN_SYSTRAY_MENU:
			self.stmNick.setEnabled(False)
			self.stmJoin.setEnabled(False)
			self.stmAway.setEnabled(False)

		stEnableLayout = QHBoxLayout()
		stEnableLayout.addStretch()
		stEnableLayout.addWidget(self.showSystray)
		stEnableLayout.addStretch()

		stLayout = QVBoxLayout()
		stLayout.setSpacing(2)
		stLayout.addLayout(stEnableLayout)
		stLayout.addWidget(QLabel(' '))
		stLayout.addWidget(self.showSystrayMenu)
		stLayout.addWidget(self.minSystray)
		stLayout.addLayout(systrayCloseLayout)
		stLayout.addWidget(self.doubleclickRestore)

		nsLayout = QVBoxLayout()
		nsLayout.setSpacing(2)
		nsLayout.addLayout(systrayNotifyLayout)
		nsLayout.addWidget(self.listSystray)
		nsLayout.addLayout(flashBox)

		self.sysNotificationDescription = QLabel(f"""
			<small>
			The below <b>events</b> will cause the <b>system tray icon</b> to flash, with the triggering event appearing in the <b>icon's</b> tooltip.
			Uncheck an <b>event</b> to prevent this behavior.
			</small>
			
			""")
		self.sysNotificationDescription.setWordWrap(True)
		self.sysNotificationDescription.setAlignment(Qt.AlignJustify)

		self.stneTitle = textSeparatorLabel(self,"<b>notification events</b>")

		self.systrayDescription = QLabel(f"""
			<small>
			Here, you can toggle the appearance of <b>{APPLICATION_NAME}</b>'s <b>system tray icon</b>, and how it works. Most features
			of the <b>system tray icon</b> can be enabled or disabled, including the <b>system tray right-click menu</b>, and
			minimizing the application to the <b>system tray</b>.
			</small>
			
			""")
		self.systrayDescription.setWordWrap(True)
		self.systrayDescription.setAlignment(Qt.AlignJustify)

		self.stnsTitle = textSeparatorLabel(self,"<b>notification settings</b>")

		self.stmiTitle = textSeparatorLabel(self,"<b>system tray menu includes...</b>")

		systrayLayout = QVBoxLayout()
		systrayLayout.setSpacing(0)
		systrayLayout.addWidget(textSeparatorLabel(self,"<b>system tray settings</b>"))
		systrayLayout.addWidget(self.systrayDescription)
		systrayLayout.addWidget(QLabel(' '))
		systrayLayout.addLayout(stLayout)
		systrayLayout.addWidget(QLabel(' '))
		systrayLayout.addWidget(self.stmiTitle)
		systrayLayout.addLayout(menuBox)
		systrayLayout.addWidget(QLabel(' '))
		systrayLayout.addWidget(self.stnsTitle)
		systrayLayout.addLayout(nsLayout)
		systrayLayout.addWidget(QLabel(' '))
		systrayLayout.addWidget(self.stneTitle)
		systrayLayout.addWidget(self.sysNotificationDescription)
		systrayLayout.addWidget(QLabel(' '))
		systrayLayout.addLayout(notiLayout)
		systrayLayout.addStretch()

		self.systrayPage.setLayout(systrayLayout)

		if config.SHOW_SYSTRAY_ICON:
			self.showSystrayMenu.setEnabled(True)
			self.minSystray.setEnabled(True)
			if config.MINIMIZE_TO_SYSTRAY:
				self.systrayNotify.setEnabled(True)
				self.systrayNotify2.setEnabled(True)
				self.listSystray.setEnabled(True)
				self.systrayDisconnect.setEnabled(True)
				self.systrayNickname.setEnabled(True)
				self.systrayPrivate.setEnabled(True)
				self.systrayKick.setEnabled(True)
				self.systrayInvite.setEnabled(True)
				self.systrayNotice.setEnabled(True)
				self.systrayMode.setEnabled(True)
				self.systrayMinOnClose.setEnabled(True)
				self.systrayMinOnClose2.setEnabled(True)
				self.setFlashInterval.setEnabled(True)
				self.flashInterval.setEnabled(True)
				self.doubleclickRestore.setEnabled(True)
				self.systrayChannel.setEnabled(True)
				self.sysNotificationDescription.setEnabled(True)
				self.stneTitle.setEnabled(True)
				self.stnsTitle.setEnabled(True)
			else:
				self.systrayNotify.setEnabled(False)
				self.systrayNotify2.setEnabled(False)
				self.listSystray.setEnabled(False)
				self.systrayDisconnect.setEnabled(False)
				self.systrayNickname.setEnabled(False)
				self.systrayPrivate.setEnabled(False)
				self.systrayKick.setEnabled(False)
				self.systrayInvite.setEnabled(False)
				self.systrayNotice.setEnabled(False)
				self.systrayMode.setEnabled(False)
				self.systrayMinOnClose.setEnabled(False)
				self.systrayMinOnClose2.setEnabled(False)
				self.setFlashInterval.setEnabled(False)
				self.flashInterval.setEnabled(False)
				self.doubleclickRestore.setEnabled(False)
				self.systrayChannel.setEnabled(False)
				self.sysNotificationDescription.setEnabled(False)
				self.stneTitle.setEnabled(False)
				self.stnsTitle.setEnabled(False)
		else:
			self.showSystrayMenu.setEnabled(False)
			self.minSystray.setEnabled(False)
			self.systrayNotify.setEnabled(False)
			self.systrayNotify2.setEnabled(False)
			self.listSystray.setEnabled(False)
			self.systrayDisconnect.setEnabled(False)
			self.systrayNickname.setEnabled(False)
			self.systrayPrivate.setEnabled(False)
			self.systrayKick.setEnabled(False)
			self.systrayInvite.setEnabled(False)
			self.systrayNotice.setEnabled(False)
			self.systrayMode.setEnabled(False)
			self.systrayMinOnClose.setEnabled(False)
			self.systrayMinOnClose2.setEnabled(False)
			self.setFlashInterval.setEnabled(False)
			self.flashInterval.setEnabled(False)
			self.doubleclickRestore.setEnabled(False)
			self.stmConnections.setEnabled(False)
			self.stmNick.setEnabled(False)
			self.stmJoin.setEnabled(False)
			self.stmAway.setEnabled(False)
			self.systrayChannel.setEnabled(False)
			self.sysNotificationDescription.setEnabled(False)
			self.stneTitle.setEnabled(False)
			self.stnsTitle.setEnabled(False)
			self.stmiTitle.setEnabled(False)

		# Notifications

		self.notificationsPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Notifications")
		entry.widget = self.notificationsPage
		entry.setIcon(QIcon(NOTIFICATION_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.notificationsPage)

		self.audioNotifications = HTMLCheckBox(self)
		self.audioNotifications.setHtml(f"<b>Enable audio notifications</b>")
		if config.SOUND_NOTIFICATIONS: self.audioNotifications.setChecked(True)
		self.audioNotifications.stateChanged.connect(self.changedNotifications)

		self.notifyDisco = HTMLCheckBox(self)
		self.notifyDisco.setHtml(f"Disconnection from server")
		if config.SOUND_NOTIFICATION_DISCONNECT: self.notifyDisco.setChecked(True)
		self.notifyDisco.stateChanged.connect(self.changedSetting)

		self.notifyNickname = HTMLCheckBox(self)
		self.notifyNickname.setHtml(f"Nickname mention")
		if config.SOUND_NOTIFICATION_NICKNAME: self.notifyNickname.setChecked(True)
		self.notifyNickname.stateChanged.connect(self.changedSetting)
		
		self.notifyPrivate = HTMLCheckBox(self)
		self.notifyPrivate.setHtml(f"Private message")
		if config.SOUND_NOTIFICATION_PRIVATE: self.notifyPrivate.setChecked(True)
		self.notifyPrivate.stateChanged.connect(self.changedSetting)
		
		self.notifyNotice = HTMLCheckBox(self)
		self.notifyNotice.setHtml(f"Notice")
		if config.SOUND_NOTIFICATION_NOTICE: self.notifyNotice.setChecked(True)
		self.notifyNotice.stateChanged.connect(self.changedSetting)

		self.notifyKick = HTMLCheckBox(self)
		self.notifyKick.setHtml(f"Kick")
		if config.SOUND_NOTIFICATION_KICK: self.notifyKick.setChecked(True)
		self.notifyKick.stateChanged.connect(self.changedSetting)

		self.notifyInvite = HTMLCheckBox(self)
		self.notifyInvite.setHtml(f"Invite")
		if config.SOUND_NOTIFICATION_INVITE: self.notifyInvite.setChecked(True)
		self.notifyInvite.stateChanged.connect(self.changedSetting)

		self.notifyMode = HTMLCheckBox(self)
		self.notifyMode.setHtml(f"Channel mode change")
		if config.SOUND_NOTIFICATION_MODE: self.notifyMode.setChecked(True)
		self.notifyMode.stateChanged.connect(self.changedSetting)
		
		self.notifyDescription = QLabel("""
			<small>
			<b>Audio notifications</b>, when enabled, play a sound (by default, a bell) every time
			one of the listed <b>events</b> occur. Any file of any length can be used for the notification
			sound; the only limitation is that the file <b><i>must</i> be a WAV file</b>.
			</small>
			""")
		self.notifyDescription.setWordWrap(True)
		self.notifyDescription.setAlignment(Qt.AlignJustify)

		anickPriv = QHBoxLayout()
		anickPriv.addWidget(self.notifyNickname)
		anickPriv.addWidget(self.notifyPrivate)

		akickInvite = QHBoxLayout()
		akickInvite.addWidget(self.notifyKick)
		akickInvite.addWidget(self.notifyInvite)

		anoticeMode = QHBoxLayout()
		anoticeMode.addWidget(self.notifyNotice)
		anoticeMode.addWidget(self.notifyMode)

		eventsLayout = QVBoxLayout()
		eventsLayout.setSpacing(0)
		eventsLayout.addLayout(anickPriv)
		eventsLayout.addLayout(akickInvite)
		eventsLayout.addLayout(anoticeMode)
		eventsLayout.addWidget(self.notifyDisco)

		bname = os.path.basename(self.sound)
		self.soundLabel = QLabel("&nbsp;<b>"+bname+"</b>")

		self.soundButton = QPushButton("")
		self.soundButton.clicked.connect(self.setSound)
		self.soundButton.setAutoDefault(False)

		fm = QFontMetrics(self.font())
		fheight = fm.height()
		self.soundButton.setFixedSize(fheight + SETTINGS_BUTTON_ADDON_SIZE,fheight + SETTINGS_BUTTON_ADDON_SIZE)
		self.soundButton.setIcon(QIcon(EDIT_ICON))
		self.soundButton.setToolTip("Set notification sound file")

		self.playButton = QPushButton(" Play ")
		self.playButton.clicked.connect(self.playSound)
		self.playButton.setAutoDefault(False)
		self.playButton.setIcon(QIcon(PLAY_ICON))
		self.playButton.setToolTip("Play current sound")

		self.soundDefaultButton = QPushButton(" Reset to default ")
		self.soundDefaultButton.clicked.connect(self.soundDefault)
		self.soundDefaultButton.setAutoDefault(False)
		self.soundDefaultButton.setToolTip("Reset to default")

		self.notifDescription = QLabel(f"""
			<small>
			The <b>notification</b> sound will chime every time one of the below <b>events</b> occurs.
			Uncheck an <b>event</b> to prevent this behavior.
			</small>
			""")
		self.notifDescription.setWordWrap(True)
		self.notifDescription.setAlignment(Qt.AlignJustify)

		self.anneTitle = textSeparatorLabel(self,"<b>notification events</b>")

		if not config.SOUND_NOTIFICATIONS:
			self.notifyDisco.setEnabled(False)
			self.notifyNickname.setEnabled(False)
			self.notifyPrivate.setEnabled(False)
			self.notifyNotice.setEnabled(False)
			self.notifyKick.setEnabled(False)
			self.notifyInvite.setEnabled(False)
			self.notifyMode.setEnabled(False)
			self.soundLabel.setEnabled(False)
			self.soundButton.setEnabled(False)
			self.playButton.setEnabled(False)
			self.soundDefaultButton.setEnabled(False)
			self.notifDescription.setEnabled(False)
			self.anneTitle.setEnabled(False)

		sbLayout = QHBoxLayout()
		sbLayout.addStretch()
		sbLayout.addWidget(self.soundButton)
		sbLayout.addWidget(self.soundLabel)
		sbLayout.addStretch()

		sbLayout2 = QHBoxLayout()
		sbLayout2.addStretch()
		sbLayout2.addWidget(self.playButton)
		sbLayout2.addWidget(self.soundDefaultButton)
		sbLayout2.addStretch()

		audioMaster = QHBoxLayout()
		audioMaster.addStretch()
		audioMaster.addWidget(self.audioNotifications)
		audioMaster.addStretch()

		audioLayout = QVBoxLayout()
		audioLayout.setSpacing(0)
		audioLayout.addWidget(textSeparatorLabel(self,"<b>audio notifications</b>"))
		audioLayout.addWidget(self.notifyDescription)
		audioLayout.addWidget(QLabel(' '))
		audioLayout.addLayout(audioMaster)
		audioLayout.addWidget(QLabel(' '))
		audioLayout.addLayout(sbLayout)
		audioLayout.addLayout(sbLayout2)
		audioLayout.addWidget(QLabel(' '))
		audioLayout.addWidget(self.anneTitle)
		audioLayout.addWidget(self.notifDescription)
		audioLayout.addWidget(QLabel(' '))
		audioLayout.addLayout(eventsLayout)
		audioLayout.addStretch()

		self.notificationsPage.setLayout(audioLayout)

		# Spellcheck page

		self.spellcheckPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Spellcheck")
		entry.widget = self.spellcheckPage
		entry.setIcon(QIcon(SPELLCHECK_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.spellcheckPage)

		self.enableSpellcheck = HTMLCheckBox(self)
		self.enableSpellcheck.setHtml(f"<b>Enable spellcheck</b>")
		if config.ENABLE_SPELLCHECK: self.enableSpellcheck.setChecked(True)
		self.enableSpellcheck.stateChanged.connect(self.changedSpellcheck)

		self.englishSC = QRadioButton("English")
		self.englishSC.toggled.connect(self.selEnglish)

		self.frenchSC = QRadioButton("Française")
		self.frenchSC.toggled.connect(self.selFrench)

		self.spanishSC = QRadioButton("Español")
		self.spanishSC.toggled.connect(self.selSpanish)

		self.germanSC = QRadioButton("Deutsche")
		self.germanSC.toggled.connect(self.selGerman)

		self.portugueseSC = QRadioButton("Português")
		self.portugueseSC.toggled.connect(self.selPortuguese)

		self.italianSC = QRadioButton("Italiano")
		self.italianSC.toggled.connect(self.selItalian)

		self.dutchSC = QRadioButton("Nederlands")
		self.dutchSC.toggled.connect(self.selDutch)

		self.russianSC = QRadioButton("Русский")
		self.russianSC.toggled.connect(self.selRussian)

		if config.DEFAULT_SPELLCHECK_LANGUAGE=="en": self.englishSC.setChecked(True)
		if config.DEFAULT_SPELLCHECK_LANGUAGE=="fr": self.frenchSC.setChecked(True)
		if config.DEFAULT_SPELLCHECK_LANGUAGE=="es": self.spanishSC.setChecked(True)
		if config.DEFAULT_SPELLCHECK_LANGUAGE=="de": self.germanSC.setChecked(True)
		if config.DEFAULT_SPELLCHECK_LANGUAGE=="pt": self.portugueseSC.setChecked(True)
		if config.DEFAULT_SPELLCHECK_LANGUAGE=="it": self.italianSC.setChecked(True)
		if config.DEFAULT_SPELLCHECK_LANGUAGE=="nl": self.dutchSC.setChecked(True)
		if config.DEFAULT_SPELLCHECK_LANGUAGE=="ru": self.russianSC.setChecked(True)

		self.allowSpellcheck = HTMLCheckBox(self)
		self.allowSpellcheck.setHtml(f"Show spellcheck settings in menus")
		if config.ALLOW_MENUS_TO_CHANGE_SPELLCHECK_SETTINGS: self.allowSpellcheck.setChecked(True)
		self.allowSpellcheck.stateChanged.connect(self.changedSpellcheck)

		self.spellcheckDistance = QComboBox(self)
		self.spellcheckDistance.addItem(f"{config.SPELLCHECKER_DISTANCE}")
		if config.SPELLCHECKER_DISTANCE!=1: self.spellcheckDistance.addItem('1')
		if config.SPELLCHECKER_DISTANCE!=2: self.spellcheckDistance.addItem('2')
		if config.SPELLCHECKER_DISTANCE!=3: self.spellcheckDistance.addItem('3')
		self.spellcheckDistance.currentIndexChanged.connect(self.distanceChange)

		self.distanceLabel = QLabel("Levenshtein distance: ")

		self.spellcheckColor = SyntaxTextColor('underline', "<b>Underline Color</b>",self.SPELLCHECK_UNDERLINE_COLOR,self)
		self.spellcheckColor.syntaxChanged.connect(self.underlineChanged)

		distanceLayout = QHBoxLayout()
		distanceLayout.addWidget(self.distanceLabel)
		distanceLayout.addWidget(self.spellcheckDistance)
		distanceLayout.addStretch()

		b = self.font()
		b.setBold(True)

		i = self.font()
		i.setItalic(True)

		s = self.font()
		s.setStrikeOut(True)

		self.spellcheckBold = QCheckBox("Bold",self)
		if config.SHOW_MISSPELLED_WORDS_IN_BOLD: self.spellcheckBold.setChecked(True)
		self.spellcheckBold.stateChanged.connect(self.changedSpellcheck)
		self.spellcheckBold.setFont(b)

		self.spellcheckItalics = QCheckBox("Italics",self)
		if config.SHOW_MISSPELLED_WORDS_IN_ITALICS: self.spellcheckItalics.setChecked(True)
		self.spellcheckItalics.stateChanged.connect(self.changedSpellcheck)
		self.spellcheckItalics.setFont(i)

		self.spellcheckStrikout = QCheckBox("Strikeout",self)
		if config.SHOW_MISSPELLED_WORDS_IN_STRIKEOUT: self.spellcheckStrikout.setChecked(True)
		self.spellcheckStrikout.stateChanged.connect(self.changedSpellcheck)
		self.spellcheckStrikout.setFont(s)

		self.spellcheckMissColor = QCheckBox("Underline color",self)
		if config.SHOW_MISSPELLED_WORDS_IN_COLOR: self.spellcheckMissColor.setChecked(True)
		self.spellcheckMissColor.stateChanged.connect(self.changedSpellcheck)

		self.scLangDescription = QLabel(f"""
			<small>
			This sets the <b>default spellcheck language</b> for all subwindows. Individual server and chat subwindows can set their
			"own" <b>spellcheck language</b> from the <b>input options menu</b>; the <b>language</b> selected from this menu
			will be active for that subwindow only, until the subwindow closes. All server and chat subwindows, when created,
			will use the <b>default language</b> selected here until changed. If this setting is changed while <b>{APPLICATION_NAME}</b>
			is connected to one or more servers, all server and chat subwindows will have their <b>spellcheck language</b> set
			to the new selected <b>language</b>.
			</small>
			
			""")
		self.scLangDescription.setWordWrap(True)
		self.scLangDescription.setAlignment(Qt.AlignJustify)
		self.scLangDescription.setOpenExternalLinks(True)

		self.dslTitle = textSeparatorLabel(self,"<b>default spellcheck language</b>")
		self.mswaTitle = textSeparatorLabel(self,"<b>misspelled word appearance</b>")

		if not config.ENABLE_SPELLCHECK:
			self.englishSC.setEnabled(False)
			self.frenchSC.setEnabled(False)
			self.spanishSC.setEnabled(False)
			self.germanSC.setEnabled(False)
			self.portugueseSC.setEnabled(False)
			self.italianSC.setEnabled(False)
			self.dutchSC.setEnabled(False)
			self.russianSC.setEnabled(False)
			self.allowSpellcheck.setEnabled(False)
			self.distanceLabel.setEnabled(False)
			self.spellcheckDistance.setEnabled(False)
			self.spellcheckColor.setEnabled(False)
			self.spellcheckBold.setEnabled(False)
			self.spellcheckItalics.setEnabled(False)
			self.spellcheckStrikout.setEnabled(False)
			self.spellcheckMissColor.setEnabled(False)
			self.scLangDescription.setEnabled(False)
			self.dslTitle.setEnabled(False)
			self.mswaTitle.setEnabled(False)

		langLayout = QFormLayout()
		langLayout.setSpacing(0)
		langLayout.addRow(self.englishSC, self.frenchSC)
		langLayout.addRow(self.spanishSC, self.germanSC)
		langLayout.addRow(self.portugueseSC, self.italianSC)
		langLayout.addRow(self.dutchSC,self.russianSC)

		lanSubLayout = QHBoxLayout()
		lanSubLayout.setSpacing(10)
		lanSubLayout.addStretch()
		lanSubLayout.addLayout(langLayout)
		lanSubLayout.addStretch()

		spColorLayout = QHBoxLayout()
		spColorLayout.setSpacing(0)
		spColorLayout.addStretch()
		spColorLayout.addWidget(self.spellcheckColor)
		spColorLayout.addStretch()

		spFormatLayout = QHBoxLayout()
		spFormatLayout.addStretch()
		spFormatLayout.addWidget(self.spellcheckBold)
		spFormatLayout.addStretch()
		spFormatLayout.addWidget(self.spellcheckItalics)
		spFormatLayout.addStretch()
		spFormatLayout.addWidget(self.spellcheckStrikout)
		spFormatLayout.addStretch()
		spFormatLayout.addWidget(self.spellcheckMissColor)
		spFormatLayout.addStretch()

		self.spellcheckDescription = QLabel(f"""
			<small>
			Misspelled words in the input widget are marked with a <b><span style='text-decoration: underline; color: {self.SPELLCHECK_UNDERLINE_COLOR};'>
			colored underline</span></b>. <b>Right-click</b> on a <b>marked word</b> to get <b>suggestions to replace
			the word with</b> or to <b>add that word to the built-in dictionary</b>. The <b><a href=\"https://en.wikipedia.org/wiki/Levenshtein_distance\">
			Levenshtein distance</a></b> setting sets how the spellchecker finds suggestions to replace misspelled words; lower numbers are better for
			longer words. The default <b>Levenshtein distance</b> is <b>{DEFAULT_LEVENSHTEIN}</b>.
			</small>
			
			""")
		self.spellcheckDescription.setWordWrap(True)
		self.spellcheckDescription.setAlignment(Qt.AlignJustify)
		self.spellcheckDescription.setOpenExternalLinks(True)

		spellMaster = QHBoxLayout()
		spellMaster.addStretch()
		spellMaster.addWidget(self.enableSpellcheck)
		spellMaster.addStretch()

		spellSet = QVBoxLayout()
		spellSet.setSpacing(2)
		spellSet.addLayout(spellMaster)
		spellSet.addWidget(QLabel(' '))
		spellSet.addWidget(self.allowSpellcheck)
		spellSet.addLayout(distanceLayout)

		spellApp = QVBoxLayout()
		spellApp.setSpacing(0)
		spellApp.addLayout(spColorLayout)
		spellApp.addLayout(spFormatLayout)

		spellcheckLayout = QVBoxLayout()
		spellcheckLayout.setSpacing(0)
		spellcheckLayout.addWidget(textSeparatorLabel(self,"<b>spellcheck settings</b>"))
		spellcheckLayout.addWidget(self.spellcheckDescription)
		spellcheckLayout.addWidget(QLabel(' '))
		spellcheckLayout.addLayout(spellSet)
		spellcheckLayout.addWidget(QLabel(' '))
		spellcheckLayout.addWidget(self.dslTitle)
		spellcheckLayout.addWidget(self.scLangDescription)
		spellcheckLayout.addWidget(QLabel(' '))
		spellcheckLayout.addLayout(lanSubLayout)
		spellcheckLayout.addWidget(QLabel(' '))
		spellcheckLayout.addWidget(self.mswaTitle)
		spellcheckLayout.addLayout(spellApp)
		spellcheckLayout.addStretch()

		self.spellcheckPage.setLayout(spellcheckLayout)

		# Scripting

		self.scriptingPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Commands")
		entry.widget = self.scriptingPage
		entry.setIcon(QIcon(SCRIPT_MENU_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.scriptingPage)

		self.interpolateAlias = HTMLCheckBox(self)
		self.interpolateAlias.setHtml(f"Interpolate aliases into input")
		if config.INTERPOLATE_ALIASES_INTO_INPUT: self.interpolateAlias.setChecked(True)
		self.interpolateAlias.stateChanged.connect(self.changedInterpolate)
		if not config.INTERPOLATE_ALIASES_INTO_INPUT: self.autocompleteAlias.setEnabled(False)

		self.enableAlias = HTMLCheckBox(self)
		self.enableAlias.setHtml(f"Enable aliases")
		if config.ENABLE_ALIASES: self.enableAlias.setChecked(True)
		self.enableAlias.stateChanged.connect(self.changedAlias)

		self.enableScripts = HTMLCheckBox(self)
		self.enableScripts.setHtml(f"<b>Enable scripting</b>")
		if config.ENABLE_SCRIPTING_ENGINE: self.enableScripts.setChecked(True)
		self.enableScripts.stateChanged.connect(self.changedScripting)

		self.showErrors = HTMLCheckBox(self)
		self.showErrors.setHtml(f"Show error messages when executing scripts")
		if config.DISPLAY_SCRIPT_ERRORS: self.showErrors.setChecked(True)
		self.showErrors.stateChanged.connect(self.changedSetting)

		self.executeGlobal = HTMLCheckBox(self)
		self.executeGlobal.setHtml(f"Execute <b><code>{os.path.basename(config.GLOBAL_SCRIPT_FILE)}</code></b> on first connection")
		if config.EXECUTE_GLOBAL_SCRIPT: self.executeGlobal.setChecked(True)
		self.executeGlobal.stateChanged.connect(self.changedSetting)

		self.scriptingDescription = QLabel(f"""
			<small><b>Scripting</b> allows <b>{APPLICATION_NAME}</b> to automate commands upon connection, as well
			as for multiple commands to be executed in sequence. Turning off <b>scripting</b> will
			prevent scripts and connection scripts from being executed or edited in <b>{APPLICATION_NAME}</b>. For
			more information, see the <b><a href="{LINK_TO_GUIDE}">{APPLICATION_NAME} User Guide</a></b>.
			</small>
			
			""")
		self.scriptingDescription.setWordWrap(True)
		self.scriptingDescription.setAlignment(Qt.AlignJustify)
		self.scriptingDescription.setOpenExternalLinks(True)

		seLayout = QHBoxLayout()
		seLayout.addStretch()
		seLayout.addWidget(self.enableScripts)
		seLayout.addStretch()

		self.haltError = HTMLCheckBox(self)
		self.haltError.setHtml(f"Halt script execution on error")
		if config.HALT_SCRIPT_EXECUTION_ON_ERROR: self.haltError.setChecked(True)
		self.haltError.stateChanged.connect(self.changedSetting)

		self.requireArgs = HTMLCheckBox(self)
		self.requireArgs.setHtml(f"Exact argument count with <b><code>usage</code><b>")
		if config.REQUIRE_EXACT_ARGCOUNT_FOR_SCRIPTS: self.requireArgs.setChecked(True)
		self.requireArgs.stateChanged.connect(self.changedSetting)

		self.enableInsert = HTMLCheckBox(self)
		self.enableInsert.setHtml(f"<b><code>insert</code></b>")
		if config.ENABLE_INSERT_COMMAND: self.enableInsert.setChecked(True)
		self.enableInsert.stateChanged.connect(self.changedSettingEditor)

		self.promptScript = HTMLCheckBox(self)
		self.promptScript.setHtml(f"Prompt when calling <b><code>{config.ISSUE_COMMAND_SYMBOL}script</code></b> with no arguments")
		if config.PROMPT_FOR_SCRIPT_FILE: self.promptScript.setChecked(True)
		self.promptScript.stateChanged.connect(self.changedSetting)

		self.enableDelay = HTMLCheckBox(self)
		self.enableDelay.setHtml(f"<b><code>{config.ISSUE_COMMAND_SYMBOL}delay</code></b>")
		if config.ENABLE_DELAY_COMMAND: self.enableDelay.setChecked(True)
		self.enableDelay.stateChanged.connect(self.changedSettingEditor)

		self.enableConfig = HTMLCheckBox(self)
		self.enableConfig.setHtml(f"<b><code>{config.ISSUE_COMMAND_SYMBOL}config</code></b>")
		if config.ENABLE_CONFIG_COMMAND: self.enableConfig.setChecked(True)
		self.enableConfig.stateChanged.connect(self.changedSettingEditorConfig)

		self.restrictError = HTMLCheckBox(self)
		self.restrictError.setHtml(f"Errors for violations of <b><code>only</code></b> and <b><code>restrict</code></b>")
		if config.DISPLAY_ERROR_FOR_RESTRICT_AND_ONLY_VIOLATION: self.restrictError.setChecked(True)
		self.restrictError.stateChanged.connect(self.changedSetting)

		self.enableBuiltin = HTMLCheckBox(self)
		self.enableBuiltin.setHtml(f"Enable built-in aliases")
		if config.ENABLE_BUILT_IN_ALIASES: self.enableBuiltin.setChecked(True)
		self.enableBuiltin.stateChanged.connect(self.changedSettingEditor)

		self.enableGoto = HTMLCheckBox(self)
		self.enableGoto.setHtml(f"<b><code>goto</code></b>")
		if config.ENABLE_GOTO_COMMAND: self.enableGoto.setChecked(True)
		self.enableGoto.stateChanged.connect(self.changedSettingEditor)

		self.enableIf = HTMLCheckBox(self)
		self.enableIf.setHtml(f"<b><code>if</code></b>")
		if config.ENABLE_IF_COMMAND: self.enableIf.setChecked(True)
		self.enableIf.stateChanged.connect(self.changedSettingEditorIf)

		self.enableWait = HTMLCheckBox(self)
		self.enableWait.setHtml(f"<b><code>wait</code></b>")
		if config.ENABLE_WAIT_COMMAND: self.enableWait.setChecked(True)
		self.enableWait.stateChanged.connect(self.changedSettingEditor)

		self.enableUser = HTMLCheckBox(self)
		self.enableUser.setHtml(f"<b><code>{config.ISSUE_COMMAND_SYMBOL}user</code></b>")
		if config.ENABLE_USER_COMMAND: self.enableUser.setChecked(True)
		self.enableUser.stateChanged.connect(self.changedSettingEditorConfig)

		self.enableBrowser = HTMLCheckBox(self)
		self.enableBrowser.setHtml(f"<b><code>{config.ISSUE_COMMAND_SYMBOL}browser</code></b>")
		if config.ENABLE_BROWSER_COMMAND: self.enableBrowser.setChecked(True)
		self.enableBrowser.stateChanged.connect(self.changedSettingEditorConfig)

		self.enableReadWrite = HTMLCheckBox(self)
		self.enableReadWrite.setHtml(f"<b><code>read</code></b>/<b><code>write</code></b>/<b><code>append</code></b>")
		if config.ENABLE_READ_WRITE_AND_APPEND_COMMANDS: self.enableReadWrite.setChecked(True)
		self.enableReadWrite.stateChanged.connect(self.changedSettingEditor)

		self.queryCheck = HTMLCheckBox(self)
		self.queryCheck.setHtml(f"<b><code>{config.ISSUE_COMMAND_SYMBOL}query</code></b> checks for online status of the target")
		if config.QUERY_CHECKS_FOR_ONLINE_STATUS: self.queryCheck.setChecked(True)
		self.queryCheck.stateChanged.connect(self.changedSetting)

		self.query2 = QLabel("nickname with <b><code>ISON</code></b>")

		mspacer2 = QLabel()
		mspacer2.setFixedWidth(self.queryCheck.style().pixelMetric(QStyle.PM_IndicatorWidth) * 2)

		quLay = QHBoxLayout()
		quLay.addWidget(mspacer2)
		quLay.addWidget(self.query2)

		queryLayout = QVBoxLayout()
		queryLayout.setSpacing(2)
		queryLayout.addWidget(self.queryCheck)
		queryLayout.addLayout(quLay)

		if not config.ENABLE_ALIASES:
			self.interpolateAlias.setEnabled(False)
			self.enableBuiltin.setEnabled(False)
			self.enableReadWrite.setEnabled(False)

		if not config.ENABLE_SCRIPTING_ENGINE:
			self.restrictError.setEnabled(False)
			self.haltError.setEnabled(False)
			self.enableInsert.setEnabled(False)
			self.showErrors.setEnabled(False)
			self.requireArgs.setEnabled(False)
			self.promptScript.setEnabled(False)
			self.enableGoto.setEnabled(False)
			self.enableIf.setEnabled(False)
			self.enableWait.setEnabled(False)
			self.enableReadWrite.setEnabled(False)
			self.executeGlobal.setEnabled(False)
			self.exeChannel.setEnabled(False)

		cmdLayout = QHBoxLayout()
		cmdLayout.addStretch()
		cmdLayout.addWidget(self.enableBrowser)
		cmdLayout.addStretch()
		cmdLayout.addWidget(self.enableConfig)
		cmdLayout.addStretch()
		cmdLayout.addWidget(self.enableDelay)
		cmdLayout.addStretch()
		cmdLayout.addWidget(self.enableUser)
		cmdLayout.addStretch()

		cmdLayout2 = QHBoxLayout()
		cmdLayout2.addStretch()
		cmdLayout2.addWidget(self.enableInsert)
		cmdLayout2.addStretch()
		cmdLayout2.addWidget(self.enableGoto)
		cmdLayout2.addStretch()
		cmdLayout2.addWidget(self.enableIf)
		cmdLayout2.addStretch()
		cmdLayout2.addWidget(self.enableWait)
		cmdLayout2.addStretch()
		cmdLayout2.addWidget(self.enableReadWrite)
		cmdLayout2.addStretch()

		self.escapeHTML = HTMLCheckBox(self)
		self.escapeHTML.setHtml(f"Escape HTML in <b><code>{config.ISSUE_COMMAND_SYMBOL}print</code></b> and <b><code>{config.ISSUE_COMMAND_SYMBOL}prints</code></b>")
		if config.ESCAPE_HTML_FROM_RAW_SYSTEM_MESSAGE: self.escapeHTML.setChecked(True)
		self.escapeHTML.stateChanged.connect(self.changedSettingRerender)

		self.allowMultiple = HTMLCheckBox(self)
		self.allowMultiple.setHtml(f"Allow <b><code>{config.ISSUE_COMMAND_SYMBOL}print</code></b>, <b><code>{config.ISSUE_COMMAND_SYMBOL}prints</code></b>, <b><code>{config.ISSUE_COMMAND_SYMBOL}warn</code></b>, and <b><code>{config.ISSUE_COMMAND_SYMBOL}error</code></b>")
		if config.ALLOW_PRINT_TO_ALL_WINDOWS: self.allowMultiple.setChecked(True)
		self.allowMultiple.stateChanged.connect(self.changedSetting)

		mspacer = QLabel()
		mspacer.setFixedWidth(self.allowMultiple.style().pixelMetric(QStyle.PM_IndicatorWidth) * 2)
		self.allowMultiple2 = QLabel("to print to all subwindows")

		allowMultiple = QHBoxLayout()
		allowMultiple.addWidget(mspacer)
		allowMultiple.addWidget(self.allowMultiple2)

		alowMulLayout = QVBoxLayout()
		alowMulLayout.setSpacing(0)
		alowMulLayout.addWidget(self.allowMultiple)
		alowMulLayout.addLayout(allowMultiple)

		aliLayout = QHBoxLayout()
		aliLayout.addWidget(self.enableAlias)
		aliLayout.addWidget(self.enableBuiltin)

		aLayout = QVBoxLayout()
		aLayout.setSpacing(0)
		aLayout.addLayout(aliLayout)
		aLayout.addWidget(self.interpolateAlias)

		self.showLusers = HTMLCheckBox(self)
		self.showLusers.setHtml(f"Show <b><code>{config.ISSUE_COMMAND_SYMBOL}lusers</code></b> responses in the current subwindow")
		if config.SHOW_LUSER_INFO_IN_CURRENT_WINDOW: self.showLusers.setChecked(True)
		self.showLusers.stateChanged.connect(self.changedSetting)

		self.showIson = HTMLCheckBox(self)
		self.showIson.setHtml(f"Show <b><code>{config.ISSUE_COMMAND_SYMBOL}ison</code></b> responses in the current subwindow")
		if config.SHOW_ISON_INFO_IN_CURRENT_WINDOW: self.showIson.setChecked(True)
		self.showIson.stateChanged.connect(self.changedSetting)

		self.exeChannel = HTMLCheckBox(self)
		self.exeChannel.setHtml(f"Execute <b>channel scripts</b>")
		if config.EXECUTE_CHANNEL_SCRIPTS: self.exeChannel.setChecked(True)
		self.exeChannel.stateChanged.connect(self.changedSetting)

		aLayout2 = QVBoxLayout()
		aLayout2.setSpacing(2)
		aLayout2.addWidget(self.executeGlobal)
		aLayout2.addWidget(self.exeChannel)
		aLayout2.addWidget(self.showErrors)
		aLayout2.addWidget(self.haltError)
		aLayout2.addWidget(self.restrictError)
		aLayout2.addWidget(self.requireArgs)
		aLayout2.addWidget(self.promptScript)
		aLayout2.addWidget(self.showLusers)
		aLayout2.addWidget(self.showIson)
		aLayout2.addWidget(self.escapeHTML)
		aLayout2.addLayout(alowMulLayout)
		aLayout2.addLayout(queryLayout)

		self.aliasDescription = QLabel(f"""
			<small>
			<b>Aliases</b> are like variables that can be <b><a href=\"https://en.wikipedia.org/wiki/String_interpolation\">interpolated</a></b> into input and scripts.
			For more information, see the <b><a href="{LINK_TO_GUIDE}">{APPLICATION_NAME} User Guide</a></b>
			</small>
			""")
		self.aliasDescription.setWordWrap(True)
		self.aliasDescription.setAlignment(Qt.AlignJustify)
		self.aliasDescription.setOpenExternalLinks(True)

		cmdListLayout = QVBoxLayout()
		cmdListLayout.setSpacing(2)
		cmdListLayout.addLayout(cmdLayout)
		cmdListLayout.addLayout(cmdLayout2)

		scriptingLayout = QVBoxLayout()
		scriptingLayout.setSpacing(0)
		scriptingLayout.addWidget(textSeparatorLabel(self,f"<b>{APPLICATION_NAME} scripting</b>"))
		scriptingLayout.addWidget(self.scriptingDescription)
		scriptingLayout.addWidget(QLabel(' '))
		scriptingLayout.addLayout(seLayout)
		scriptingLayout.addWidget(QLabel(' '))
		scriptingLayout.addWidget(textSeparatorLabel(self,"<b>alias settings</b>"))
		scriptingLayout.addWidget(self.aliasDescription)
		scriptingLayout.addStretch()
		scriptingLayout.addLayout(aLayout)
		scriptingLayout.addStretch()
		scriptingLayout.addWidget(textSeparatorLabel(self,"<b>enable/disable commands</b>"))
		scriptingLayout.addLayout(cmdListLayout)
		scriptingLayout.addWidget(QLabel(' '))
		scriptingLayout.addWidget(textSeparatorLabel(self,"<b>scripting and command settings</b>"))
		scriptingLayout.addLayout(aLayout2)
		scriptingLayout.addStretch()

		self.scriptingPage.setLayout(scriptingLayout)

		# Plugins page

		self.pluginPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Plugins")
		entry.widget = self.pluginPage
		entry.setIcon(QIcon(PLUGIN_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.pluginPage)

		self.enablePlugins = HTMLCheckBox(self)
		self.enablePlugins.setHtml(f"<b>Enable plugins</b>")
		if config.ENABLE_PLUGINS: self.enablePlugins.setChecked(True)
		self.enablePlugins.stateChanged.connect(self.changedSettingPlugin)

		self.plugInit = HTMLCheckBox(self)
		self.plugInit.setHtml(f"<code><b>init</b></code>")
		if config.PLUGIN_INIT: self.plugInit.setChecked(True)
		self.plugInit.stateChanged.connect(self.changedSettingPlugin)

		self.plugMessage = HTMLCheckBox(self)
		self.plugMessage.setHtml(f"<code>message</code>")
		if config.PLUGIN_MESSAGE: self.plugMessage.setChecked(True)
		self.plugMessage.stateChanged.connect(self.changedSetting)

		self.plugNotice = HTMLCheckBox(self)
		self.plugNotice.setHtml(f"<code>notice</code>")
		if config.PLUGIN_NOTICE: self.plugNotice.setChecked(True)
		self.plugNotice.stateChanged.connect(self.changedSetting)

		self.plugAction = HTMLCheckBox(self)
		self.plugAction.setHtml(f"<code>action</code>")
		if config.PLUGIN_ACTION: self.plugAction.setChecked(True)
		self.plugAction.stateChanged.connect(self.changedSetting)

		self.plugLeft = HTMLCheckBox(self)
		self.plugLeft.setHtml(f"<code>left</code>")
		if config.PLUGIN_LEFT: self.plugLeft.setChecked(True)
		self.plugLeft.stateChanged.connect(self.changedSetting)

		self.plugJoined = HTMLCheckBox(self)
		self.plugJoined.setHtml(f"<code>joined</code>")
		if config.PLUGIN_JOINED: self.plugJoined.setChecked(True)
		self.plugJoined.stateChanged.connect(self.changedSetting)

		self.plugPart = HTMLCheckBox(self)
		self.plugPart.setHtml(f"<code>part</code>")
		if config.PLUGIN_PART: self.plugPart.setChecked(True)
		self.plugPart.stateChanged.connect(self.changedSetting)

		self.plugJoin = HTMLCheckBox(self)
		self.plugJoin.setHtml(f"<code>join</code>")
		if config.PLUGIN_JOIN: self.plugJoin.setChecked(True)
		self.plugJoin.stateChanged.connect(self.changedSetting)

		self.plugKick = HTMLCheckBox(self)
		self.plugKick.setHtml(f"<code>kick</code>")
		if config.PLUGIN_KICK: self.plugKick.setChecked(True)
		self.plugKick.stateChanged.connect(self.changedSetting)

		self.plugKicked = HTMLCheckBox(self)
		self.plugKicked.setHtml(f"<code>kicked</code>")
		if config.PLUGIN_KICKED: self.plugKicked.setChecked(True)
		self.plugKicked.stateChanged.connect(self.changedSetting)

		self.plugTick = HTMLCheckBox(self)
		self.plugTick.setHtml(f"<code><b>tick</b></code>")
		if config.PLUGIN_TICK: self.plugTick.setChecked(True)
		self.plugTick.stateChanged.connect(self.changedSetting)

		self.plugMode = HTMLCheckBox(self)
		self.plugMode.setHtml(f"<code>mode</code>")
		if config.PLUGIN_MODE: self.plugMode.setChecked(True)
		self.plugMode.stateChanged.connect(self.changedSetting)

		self.plugUnmode = HTMLCheckBox(self)
		self.plugUnmode.setHtml(f"<code>unmode</code>")
		if config.PLUGIN_UNMODE: self.plugUnmode.setChecked(True)
		self.plugUnmode.stateChanged.connect(self.changedSetting)

		self.plugQuit = HTMLCheckBox(self)
		self.plugQuit.setHtml(f"<code>quit</code>")
		if config.PLUGIN_QUIT: self.plugQuit.setChecked(True)
		self.plugQuit.stateChanged.connect(self.changedSetting)

		self.plugIn = HTMLCheckBox(self)
		self.plugIn.setHtml(f"<code><b>line_in</b></code>")
		if config.PLUGIN_IN: self.plugIn.setChecked(True)
		self.plugIn.stateChanged.connect(self.changedSetting)

		self.plugOut = HTMLCheckBox(self)
		self.plugOut.setHtml(f"<code><b>line_out</b></code>")
		if config.PLUGIN_OUT: self.plugOut.setChecked(True)
		self.plugOut.stateChanged.connect(self.changedSetting)

		self.plugAway = HTMLCheckBox(self)
		self.plugAway.setHtml(f"<code>away</code>")
		if config.PLUGIN_AWAY: self.plugAway.setChecked(True)
		self.plugAway.stateChanged.connect(self.changedSetting)

		self.plugBack = HTMLCheckBox(self)
		self.plugBack.setHtml(f"<code>back</code>")
		if config.PLUGIN_BACK: self.plugBack.setChecked(True)
		self.plugBack.stateChanged.connect(self.changedSetting)

		self.plugActivate = HTMLCheckBox(self)
		self.plugActivate.setHtml(f"<code><b>activate</b></code>")
		if config.PLUGIN_ACTIVATE: self.plugActivate.setChecked(True)
		self.plugActivate.stateChanged.connect(self.changedSetting)

		self.plugInvite = HTMLCheckBox(self)
		self.plugInvite.setHtml(f"<code>invite</code>")
		if config.PLUGIN_INVITE: self.plugInvite.setChecked(True)
		self.plugInvite.stateChanged.connect(self.changedSetting)

		self.plugRename = HTMLCheckBox(self)
		self.plugRename.setHtml(f"<code>rename</code>")
		if config.PLUGIN_RENAME: self.plugRename.setChecked(True)
		self.plugRename.stateChanged.connect(self.changedSetting)

		self.plugTopic = HTMLCheckBox(self)
		self.plugTopic.setHtml(f"<code>topic</code>")
		if config.PLUGIN_TOPIC: self.plugTopic.setChecked(True)
		self.plugTopic.stateChanged.connect(self.changedSetting)

		self.plugConnected = HTMLCheckBox(self)
		self.plugConnected.setHtml(f"<code>connected</code>")
		if config.PLUGIN_CONNECTED: self.plugConnected.setChecked(True)
		self.plugConnected.stateChanged.connect(self.changedSetting)

		self.plugConnecting = HTMLCheckBox(self)
		self.plugConnecting.setHtml(f"<code>connecting</code>")
		if config.PLUGIN_CONNECTING: self.plugConnecting.setChecked(True)
		self.plugConnecting.stateChanged.connect(self.changedSetting)

		self.plugLost = HTMLCheckBox(self)
		self.plugLost.setHtml(f"<code>lost</code>")
		if config.PLUGIN_LOST: self.plugLost.setChecked(True)
		self.plugLost.stateChanged.connect(self.changedSetting)

		self.plugCtick = HTMLCheckBox(self)
		self.plugCtick.setHtml(f"<code><b>ctick</b></code>")
		if config.PLUGIN_CTICK: self.plugCtick.setChecked(True)
		self.plugCtick.stateChanged.connect(self.changedSetting)

		self.plugNick = HTMLCheckBox(self)
		self.plugNick.setHtml(f"<code>nick</code>")
		if config.PLUGIN_NICK: self.plugNick.setChecked(True)
		self.plugNick.stateChanged.connect(self.changedSetting)

		self.plugDisconnect = HTMLCheckBox(self)
		self.plugDisconnect.setHtml(f"<code>disconnect</code>")
		if config.PLUGIN_DISCONNECT: self.plugDisconnect.setChecked(True)
		self.plugDisconnect.stateChanged.connect(self.changedSetting)

		self.plugMotd = HTMLCheckBox(self)
		self.plugMotd.setHtml(f"<code>motd</code>")
		if config.PLUGIN_MOTD: self.plugMotd.setChecked(True)
		self.plugMotd.stateChanged.connect(self.changedSetting)

		self.plugServer = HTMLCheckBox(self)
		self.plugServer.setHtml(f"<code>server</code>")
		if config.PLUGIN_SERVER: self.plugServer.setChecked(True)
		self.plugServer.stateChanged.connect(self.changedSetting)

		self.plugSubwindow = HTMLCheckBox(self)
		self.plugSubwindow.setHtml(f"<code><b>subwindow</b></code>")
		if config.PLUGIN_SUBWINDOW: self.plugSubwindow.setChecked(True)
		self.plugSubwindow.stateChanged.connect(self.changedSetting)

		self.plugClose = HTMLCheckBox(self)
		self.plugClose.setHtml(f"<code><b>close</b></code>")
		if config.PLUGIN_CLOSE: self.plugClose.setChecked(True)
		self.plugClose.stateChanged.connect(self.changedSetting)

		self.plugMe = HTMLCheckBox(self)
		self.plugMe.setHtml(f"<code><b>me</b></code>")
		if config.PLUGIN_ME: self.plugMe.setChecked(True)
		self.plugMe.stateChanged.connect(self.changedSetting)

		self.plugError = HTMLCheckBox(self)
		self.plugError.setHtml(f"<code>error</code>")
		if config.PLUGIN_ERROR: self.plugError.setChecked(True)
		self.plugError.stateChanged.connect(self.changedSetting)

		self.plugSupport = HTMLCheckBox(self)
		self.plugSupport.setHtml(f"<code>isupport</code>")
		if config.PLUGIN_ISUPPORT: self.plugSupport.setChecked(True)
		self.plugSupport.stateChanged.connect(self.changedSetting)

		self.pluginIson = HTMLCheckBox(self)
		self.pluginIson.setHtml(f"<code>ison</code>")
		if config.PLUGIN_ISON: self.pluginIson.setChecked(True)
		self.pluginIson.stateChanged.connect(self.changedSetting)

		self.pluginUninstall = HTMLCheckBox(self)
		self.pluginUninstall.setHtml(f"<code><b>uninstall</b></code>")
		if config.PLUGIN_UNINSTALL: self.pluginUninstall.setChecked(True)
		self.pluginUninstall.stateChanged.connect(self.changedSetting)

		self.plugUnload = HTMLCheckBox(self)
		self.plugUnload.setHtml(f"<code><b>unload</b></code>")
		if config.PLUGIN_UNLOAD: self.plugUnload.setChecked(True)
		self.plugUnload.stateChanged.connect(self.changedSetting)

		self.plugUptime = HTMLCheckBox(self)
		self.plugUptime.setHtml(f"<code><b>uptime</b></code>")
		if config.PLUGIN_UPTIME: self.plugUptime.setChecked(True)
		self.plugUptime.stateChanged.connect(self.changedSetting)

		self.plugPause = HTMLCheckBox(self)
		self.plugPause.setHtml(f"<code><b>pause</b></code>")
		if config.PLUGIN_PAUSE: self.plugPause.setChecked(True)
		self.plugPause.stateChanged.connect(self.changedSetting)

		self.plugUnpause = HTMLCheckBox(self)
		self.plugUnpause.setHtml(f"<code><b>unpause</b></code>")
		if config.PLUGIN_UNPAUSE: self.plugUnpause.setChecked(True)
		self.plugUnpause.stateChanged.connect(self.changedSetting)

		self.plugNak = HTMLCheckBox(self)
		self.plugNak.setHtml(f"<code>nak</code>")
		if config.PLUGIN_NAK: self.plugNak.setChecked(True)
		self.plugNak.stateChanged.connect(self.changedSetting)

		self.plugAck = HTMLCheckBox(self)
		self.plugAck.setHtml(f"<code>ack</code>")
		if config.PLUGIN_ACK: self.plugAck.setChecked(True)
		self.plugAck.stateChanged.connect(self.changedSetting)

		self.plugCtcp = HTMLCheckBox(self)
		self.plugCtcp.setHtml(f"<code>ctcp</code>")
		if config.PLUGIN_CTCP: self.plugCtcp.setChecked(True)
		self.plugCtcp.stateChanged.connect(self.changedSetting)

		self.plugInput = HTMLCheckBox(self)
		self.plugInput.setHtml(f"<code><b>input</b></code>")
		if config.PLUGIN_INPUT: self.plugInput.setChecked(True)
		self.plugInput.stateChanged.connect(self.changedSetting)

		self.plugEditor = HTMLCheckBox(self)
		self.plugEditor.setHtml(f"Enable Python code editor")
		if config.ENABLE_PLUGIN_EDITOR: self.plugEditor.setChecked(True)
		self.plugEditor.stateChanged.connect(self.changedSetting)

		self.pluginOverwrite = HTMLCheckBox(self)
		self.pluginOverwrite.setHtml(f"Overwrite files when installing plugins")
		if config.OVERWRITE_PLUGINS_ON_IMPORT: self.pluginOverwrite.setChecked(True)
		self.pluginOverwrite.stateChanged.connect(self.changedSetting)

		self.pluginScripts = HTMLCheckBox(self)
		self.pluginScripts.setHtml(f"Import scripts in plugin packages")
		if config.IMPORT_SCRIPTS_IN_PLUGINS: self.pluginScripts.setChecked(True)
		self.pluginScripts.stateChanged.connect(self.changedSetting)

		self.pluginMsg = HTMLCheckBox(self)
		self.pluginMsg.setHtml(f"Display plugin runtime errors")
		if config.DISPLAY_MESSAGEBOX_ON_PLUGIN_RUNTIME_ERRORS: self.pluginMsg.setChecked(True)
		self.pluginMsg.stateChanged.connect(self.changedSetting)

		self.reloadInit = HTMLCheckBox(self)
		self.reloadInit.setHtml(f"Re-execute <b><code>init()</code></b> on plugin reload")
		if config.EXECUTE_INIT_ON_PLUGIN_RELOAD: self.reloadInit.setChecked(True)
		self.reloadInit.stateChanged.connect(self.changedSetting)

		if not config.PLUGIN_INIT: self.reloadInit.setEnabled(False)

		self.pluginClear = HTMLCheckBox(self)
		self.pluginClear.setHtml(f"Completely clear plugins from memory on reload")
		if config.CLEAR_PLUGINS_FROM_MEMORY_ON_RELOAD: self.pluginClear.setChecked(True)
		self.pluginClear.stateChanged.connect(self.changedClear)

		self.uninstallReload = HTMLCheckBox(self)
		self.uninstallReload.setHtml(f"Reload all plugins after plugin uninstall")
		if config.RELOAD_PLUGINS_AFTER_UNINSTALL: self.uninstallReload.setChecked(True)
		self.uninstallReload.stateChanged.connect(self.changedSetting)

		self.showConsole = HTMLCheckBox(self)
		self.showConsole.setHtml(f"Show plugin consoles on creation")
		if config.SHOW_PLUGIN_CONSOLE_ON_CREATION: self.showConsole.setChecked(True)
		self.showConsole.stateChanged.connect(self.changedSetting)

		self.sortPlugins = HTMLCheckBox(self)
		self.sortPlugins.setHtml(f"Sort plugins by <b>name</b> and <b>version</b> on load")
		if config.SORT_PLUGINS: self.sortPlugins.setChecked(True)
		self.sortPlugins.stateChanged.connect(self.changedSetting)

		self.eventDescription = QLabel(f"""
			<small>
			<b>Events</b> in <b>bold</b> are <b>{APPLICATION_NAME}</b> specific, all others are <b>IRC</b> <b>events</b>.
			Uncheck an <b>event</b> to disable it; disabled <b>events</b> will not trigger in <i>any</i> plugin.
			</small>
			""")
		self.eventDescription.setWordWrap(True)
		self.eventDescription.setAlignment(Qt.AlignJustify)
		self.eventDescription.setOpenExternalLinks(True)

		self.pluginCall = HTMLCheckBox(self)
		self.pluginCall.setHtml(f"Enable executing plugin methods with <b><code>{config.ISSUE_COMMAND_SYMBOL}call</code></b>")
		if config.ENABLE_CALL_COMMAND: self.pluginCall.setChecked(True)
		self.pluginCall.stateChanged.connect(self.changedSettingEditor)

		self.pleTitle = textSeparatorLabel(self,"<b>plugin events</b>")

		if not config.CLEAR_PLUGINS_FROM_MEMORY_ON_RELOAD:
			self.reloadInit.setEnabled(False)

		if not config.ENABLE_PLUGINS:
			self.plugInput.setEnabled(False)
			self.plugUnpause.setEnabled(False)
			self.plugPause.setEnabled(False)
			self.plugUptime.setEnabled(False)
			self.showConsole.setEnabled(False)
			self.plugUnload.setEnabled(False)
			self.pluginUninstall.setEnabled(False)
			self.uninstallReload.setEnabled(False)
			self.pluginClear.setEnabled(False)
			self.reloadInit.setEnabled(False)
			self.pluginMsg.setEnabled(False)
			self.pluginIson.setEnabled(False)
			self.plugInit.setEnabled(False)
			self.plugMessage.setEnabled(False)
			self.plugNotice.setEnabled(False)
			self.plugAction.setEnabled(False)
			self.plugLeft.setEnabled(False)
			self.plugJoined.setEnabled(False)
			self.plugPart.setEnabled(False)
			self.plugJoin.setEnabled(False)
			self.plugKick.setEnabled(False)
			self.plugKicked.setEnabled(False)
			self.plugMode.setEnabled(False)
			self.plugUnmode.setEnabled(False)
			self.plugTick.setEnabled(False)
			self.plugQuit.setEnabled(False)
			self.plugIn.setEnabled(False)
			self.plugOut.setEnabled(False)
			self.plugAway.setEnabled(False)
			self.plugBack.setEnabled(False)
			self.plugActivate.setEnabled(False)
			self.plugInvite.setEnabled(False)
			self.plugRename.setEnabled(False)
			self.plugTopic.setEnabled(False)
			self.plugConnected.setEnabled(False)
			self.plugConnecting.setEnabled(False)
			self.plugLost.setEnabled(False)
			self.plugCtick.setEnabled(False)
			self.plugNick.setEnabled(False)
			self.plugDisconnect.setEnabled(False)
			self.plugMotd.setEnabled(False)
			self.plugEditor.setEnabled(False)
			self.plugServer.setEnabled(False)
			self.plugSubwindow.setEnabled(False)
			self.plugClose.setEnabled(False)
			self.plugMe.setEnabled(False)
			self.plugError.setEnabled(False)
			self.pluginOverwrite.setEnabled(False)
			self.pluginCall.setEnabled(False)
			self.pluginScripts.setEnabled(False)
			self.plugSupport.setEnabled(False)
			self.plugNak.setEnabled(False)
			self.plugAck.setEnabled(False)
			self.plugCtcp.setEnabled(False)
			self.eventDescription.setEnabled(False)
			self.pleTitle.setEnabled(False)
			self.sortPlugins.setEnabled(False)

		row1Layout = QHBoxLayout()
		row1Layout.addWidget(self.plugAck)
		row1Layout.addWidget(self.plugAction)
		row1Layout.addWidget(self.plugActivate)

		row2Layout = QHBoxLayout()
		row2Layout.addWidget(self.plugAway)
		row2Layout.addWidget(self.plugBack)
		row2Layout.addWidget(self.plugClose)
		
		row3Layout = QHBoxLayout()
		row3Layout.addWidget(self.plugConnected)
		row3Layout.addWidget(self.plugConnecting)
		row3Layout.addWidget(self.plugCtcp)

		row4Layout = QHBoxLayout()
		row4Layout.addWidget(self.plugCtick)
		row4Layout.addWidget(self.plugDisconnect)
		row4Layout.addWidget(self.plugError)

		row5Layout = QHBoxLayout()
		row5Layout.addWidget(self.plugInput)
		row5Layout.addWidget(self.plugInit)
		row5Layout.addWidget(self.plugInvite)

		row6Layout = QHBoxLayout()
		row6Layout.addWidget(self.pluginIson)
		row6Layout.addWidget(self.plugSupport)
		row6Layout.addWidget(self.plugJoin)

		row7Layout = QHBoxLayout()
		row7Layout.addWidget(self.plugJoined)
		row7Layout.addWidget(self.plugKick)
		row7Layout.addWidget(self.plugKicked)

		row8Layout = QHBoxLayout()
		row8Layout.addWidget(self.plugLeft)
		row8Layout.addWidget(self.plugIn)
		row8Layout.addWidget(self.plugOut)

		row9Layout = QHBoxLayout()
		row9Layout.addWidget(self.plugLost)
		row9Layout.addWidget(self.plugMe)
		row9Layout.addWidget(self.plugMessage)

		row10Layout = QHBoxLayout()
		row10Layout.addWidget(self.plugMode)
		row10Layout.addWidget(self.plugMotd)
		row10Layout.addWidget(self.plugNak)

		row11Layout = QHBoxLayout()
		row11Layout.addWidget(self.plugNick)
		row11Layout.addWidget(self.plugNotice)
		row11Layout.addWidget(self.plugPart)

		row12Layout = QHBoxLayout()
		row12Layout.addWidget(self.plugPause)
		row12Layout.addWidget(self.plugQuit)
		row12Layout.addWidget(self.plugRename)

		row13Layout = QHBoxLayout()
		row13Layout.addWidget(self.plugServer)
		row13Layout.addWidget(self.plugSubwindow)
		row13Layout.addWidget(self.plugTick)

		row14Layout = QHBoxLayout()
		row14Layout.addWidget(self.plugTopic)
		row14Layout.addWidget(self.pluginUninstall)
		row14Layout.addWidget(self.plugUnload)

		row15Layout = QHBoxLayout()
		row15Layout.addWidget(self.plugUnmode)
		row15Layout.addWidget(self.plugUnpause)
		row15Layout.addWidget(self.plugUptime)

		self.plugDescription = QLabel(f"""
			<small>
			For more information on <b>plugins</b>, how to install <b>plugins</b>, or how to write and use <b>plugins</b>, see the <b><a href="{LINK_TO_GUIDE}">{APPLICATION_NAME} User Guide</a></b>.
			</small>
			""")
		self.plugDescription.setWordWrap(True)
		self.plugDescription.setAlignment(Qt.AlignJustify)
		self.plugDescription.setOpenExternalLinks(True)

		allEvents = QVBoxLayout()
		allEvents.setSpacing(0)
		allEvents.addLayout(row1Layout)
		allEvents.addLayout(row2Layout)
		allEvents.addLayout(row3Layout)
		allEvents.addLayout(row4Layout)
		allEvents.addLayout(row5Layout)
		allEvents.addLayout(row6Layout)
		allEvents.addLayout(row7Layout)
		allEvents.addLayout(row8Layout)
		allEvents.addLayout(row9Layout)
		allEvents.addLayout(row10Layout)
		allEvents.addLayout(row11Layout)
		allEvents.addLayout(row12Layout)
		allEvents.addLayout(row13Layout)
		allEvents.addLayout(row14Layout)
		allEvents.addLayout(row15Layout)

		pTop = QVBoxLayout()
		pTop.setSpacing(0)
		pTop.addWidget(textSeparatorLabel(self,"<b>plugin settings</b>"))

		pBottom = QVBoxLayout()
		pBottom.setSpacing(0)
		pBottom.addWidget(self.pleTitle)
		pBottom.addWidget(self.eventDescription)

		plugHeadLayout = QHBoxLayout()
		plugHeadLayout.addStretch()
		plugHeadLayout.addWidget(self.enablePlugins)
		plugHeadLayout.addStretch()

		plugLayout = QVBoxLayout()
		plugLayout.setSpacing(2)
		plugLayout.addLayout(plugHeadLayout)
		plugLayout.addStretch()
		plugLayout.addWidget(self.plugEditor)
		plugLayout.addWidget(self.pluginScripts)
		plugLayout.addWidget(self.pluginOverwrite)
		plugLayout.addWidget(self.uninstallReload)
		plugLayout.addWidget(self.pluginMsg)
		plugLayout.addWidget(self.pluginClear)
		plugLayout.addWidget(self.reloadInit)
		plugLayout.addWidget(self.showConsole)
		plugLayout.addWidget(self.sortPlugins)
		plugLayout.addWidget(self.pluginCall)

		pluginsLayout = QVBoxLayout()
		pluginsLayout.setSpacing(0)
		pluginsLayout.addLayout(pTop)
		pluginsLayout.addWidget(self.plugDescription)
		pluginsLayout.addStretch()
		pluginsLayout.addLayout(plugLayout)
		pluginsLayout.addStretch()
		pluginsLayout.addLayout(pBottom)
		pluginsLayout.addStretch()
		pluginsLayout.addLayout(allEvents)
		pluginsLayout.addStretch()

		self.pluginPage.setLayout(pluginsLayout)

		# Highlighting

		self.syntaxPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Highlighting")
		entry.widget = self.syntaxPage
		entry.setIcon(QIcon(COLOR_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.syntaxPage)

		self.syntaxcomment = SyntaxColor('comment', "<small><b>Comments</b></small>",self.SYNTAX_COMMENT_COLOR,self.SYNTAX_COMMENT_STYLE,self)
		self.syntaxcommand = SyntaxColor('command', "<small><b>Commands/Keywords</b></small>",self.SYNTAX_COMMAND_COLOR,self.SYNTAX_COMMAND_STYLE,self)
		self.syntaxchannel = SyntaxColor('channel', "<small><b>Channels/Hosts</b></small>",self.SYNTAX_CHANNEL_COLOR,self.SYNTAX_CHANNEL_STYLE,self)
		self.syntaxalias = SyntaxColor('alias', "<small><b>Aliases/Strings</b></small>",self.SYNTAX_ALIAS_COLOR,self.SYNTAX_ALIAS_STYLE,self)
		self.syntaxscript = SyntaxColor('script', "<small><b>Script-Only Commands</b></small>",self.SYNTAX_SCRIPT_COLOR,self.SYNTAX_SCRIPT_STYLE,self)
		self.syntaxop = SyntaxColor('operator', "<small><b>\"if\" Operators</b></small>",self.SYNTAX_OPERATOR_COLOR,self.SYNTAX_OPERATOR_STYLE,self)
		self.syntaxfore = SyntaxTextColor('fore', "<b>Text Color</b>",self.SYNTAX_FOREGROUND,self)
		self.syntaxback = SyntaxTextColor('back', "<b>Background</b>",self.SYNTAX_BACKGROUND,self)
		self.syntaxnick = SyntaxColor('nick', "<small><b>Nicknames</b></small>",self.SYNTAX_NICKNAME_COLOR,self.SYNTAX_NICKNAME_STYLE,self)
		self.syntaxemoji = SyntaxColor('emoji', "<small><b>Shortcodes</b></small>",self.SYNTAX_EMOJI_COLOR,self.SYNTAX_EMOJI_STYLE,self)

		self.syntaxcomment.syntaxChanged.connect(self.syntaxChanged)
		self.syntaxcommand.syntaxChanged.connect(self.syntaxChanged)
		self.syntaxchannel.syntaxChanged.connect(self.syntaxChanged)
		self.syntaxalias.syntaxChanged.connect(self.syntaxChanged)
		self.syntaxscript.syntaxChanged.connect(self.syntaxChanged)
		self.syntaxop.syntaxChanged.connect(self.syntaxChanged)
		self.syntaxnick.syntaxChanged.connect(self.syntaxChanged)
		self.syntaxemoji.syntaxChanged.connect(self.syntaxChanged)
		self.syntaxfore.syntaxChanged.connect(self.syntaxChanged)
		self.syntaxback.syntaxChanged.connect(self.syntaxChanged)

		if not config.ENABLE_EMOJI_SHORTCODES:
			self.syntaxemoji.setEnabled(False)

		self.syntaxInput = QLabel("""
			<small>
			<b>Nicknames</b> from the
			current chat and <b>emoji</b> and <b>ASCIImoji shortcodes</b> will be highlighted using the
			colors and format settings below.
			</small>
			""")
		self.syntaxInput.setWordWrap(True)
		self.syntaxInput.setAlignment(Qt.AlignJustify)

		self.toggleSyntaxInput = QCheckBox("Apply syntax highlighting to input",self)
		if config.APPLY_SYNTAX_STYLES_TO_INPUT_WIDGET: self.toggleSyntaxInput.setChecked(True)
		self.toggleSyntaxInput.stateChanged.connect(self.changedSetting)

		tbLay2 = QFormLayout()
		tbLay2.setSpacing(0)
		tbLay2.setHorizontalSpacing(15)
		tbLay2.addRow(self.syntaxfore, self.syntaxback)
		tbLay2.addRow(self.syntaxcomment, self.syntaxcommand)
		tbLay2.addRow(self.syntaxchannel, self.syntaxalias)
		tbLay2.addRow(self.syntaxscript,self.syntaxop)

		tbLay = QHBoxLayout()
		tbLay.addStretch()
		tbLay.addLayout(tbLay2)
		tbLay.addStretch()

		sbLay2 = QFormLayout()
		sbLay2.setSpacing(0)
		sbLay2.setHorizontalSpacing(15)
		sbLay2.addRow(self.syntaxnick, self.syntaxemoji)

		sbLay = QHBoxLayout()
		sbLay.addStretch()
		sbLay.addLayout(sbLay2)
		sbLay.addStretch()

		if not config.ENABLE_ALIASES:
			self.syntaxalias.setEnabled(False)

		if not config.ENABLE_SCRIPTING_ENGINE:
			self.syntaxop.setEnabled(False)
			self.syntaxscript.setEnabled(False)

		inputHigh = QHBoxLayout()
		inputHigh.addStretch()
		inputHigh.addWidget(self.toggleSyntaxInput)
		inputHigh.addStretch()

		self.highlightNick = QCheckBox("Highlight nicknames longer than",self)
		if config.HIGHLIGHT_NICKS_IN_CHAT: self.highlightNick.setChecked(True)
		self.highlightNick.stateChanged.connect(self.changedSettingRerenderHighlight)

		self.nickLengthSpec = QLabel(" letter(s)")
		self.nickLengthHighlight = QSpinBox()
		self.nickLengthHighlight.setRange(MINIMUM_NICK_HIGHLIGHT,MAXIMUM_NICK_HIGHLIGHT)
		self.nickLengthHighlight.setValue(self.MINIMUM_NICK_LENGTH_FOR_HIGHLIGHTING)
		self.nickLengthHighlight.valueChanged.connect(self.updateNickHighlightLength)

		if not config.HIGHLIGHT_NICKS_IN_CHAT:
			self.nickLengthHighlight.setEnabled(False)

		nickHighlightLayout = QHBoxLayout()
		nickHighlightLayout.addWidget(self.highlightNick)
		nickHighlightLayout.addWidget(self.nickLengthHighlight)
		nickHighlightLayout.addWidget(self.nickLengthSpec)
		nickHighlightLayout.addStretch()

		self.autoRerender = QCheckBox("Auto-rerender channel chat to show highlights",self)
		if config.AUTOMATICALLY_RERENDER_CHAT: self.autoRerender.setChecked(True)
		self.autoRerender.stateChanged.connect(self.changedSetting)

		if not config.HIGHLIGHT_NICKS_IN_CHAT:
			self.autoRerender.setEnabled(False)

		self.highlightWords = HTMLCheckBox(self)
		self.highlightWords.setHtml(f"Enable word highlighting with <b><code>{config.ISSUE_COMMAND_SYMBOL}highlight</code></b>")
		if config.HIGHLIGHT_WORDS_IN_CHAT: self.highlightWords.setChecked(True)
		self.highlightWords.stateChanged.connect(self.changedSettingEditorRerender)

		self.highlightBold = HTMLCheckBox(self)
		self.highlightBold.setHtml(f"<b>Bold</b>")
		if config.BOLD_HIGHLIGHTED_WORDS: self.highlightBold.setChecked(True)
		self.highlightBold.stateChanged.connect(self.changedSettingEditorRerender)

		self.highlightItalic = HTMLCheckBox(self)
		self.highlightItalic.setHtml(f"<i>Italics</i>")
		if config.ITALIC_HIGHLIGHTED_WORDS: self.highlightItalic.setChecked(True)
		self.highlightItalic.stateChanged.connect(self.changedSettingEditorRerender)

		self.highlightUnderline = HTMLCheckBox(self)
		self.highlightUnderline.setHtml(f"<u>Underline</u>")
		if config.UNDERLINE_HIGHLIGHTED_WORDS: self.highlightUnderline.setChecked(True)
		self.highlightUnderline.stateChanged.connect(self.changedSettingEditorRerender)

		if not config.HIGHLIGHT_WORDS_IN_CHAT:
			self.highlightBold.setEnabled(False)
			self.highStyle.setEnabled(False)
			self.highlightItalic.setEnabled(False)
			self.highlightUnderline.setEnabled(False)

		self.highStyle = QLabel("Highlights in: ")

		stHighLayout = QHBoxLayout()
		stHighLayout.addWidget(self.highStyle)
		stHighLayout.addStretch()
		stHighLayout.addWidget(self.highlightBold)
		stHighLayout.addStretch()
		stHighLayout.addWidget(self.highlightItalic)
		stHighLayout.addStretch()
		stHighLayout.addWidget(self.highlightUnderline)
		stHighLayout.addStretch()

		chLayout = QVBoxLayout()
		chLayout.setSpacing(0)
		chLayout.addWidget(self.highlightWords)
		chLayout.addLayout(stHighLayout)

		nickHighlight = QVBoxLayout()
		nickHighlight.setSpacing(0)
		nickHighlight.addLayout(nickHighlightLayout)
		nickHighlight.addWidget(self.autoRerender)

		self.wordHighlightDescription = QLabel(f"""
			<small>
			<b>Words</b> can be highlighted in <b>chat</b> with the <b><code>{config.ISSUE_COMMAND_SYMBOL}highlight</code></b> command.
			</small>
			""")
		self.wordHighlightDescription.setWordWrap(True)
		self.wordHighlightDescription.setAlignment(Qt.AlignJustify)

		self.nickHighlightDescription = QLabel(f"""
			<small>
			<b>Nicknames</b> can be colored in <b>chat</b> with the right-click <b>channel userlist menu</b>
			or the <b><code>{config.ISSUE_COMMAND_SYMBOL}color</code></b> command.
			</small>
			""")
		self.nickHighlightDescription.setWordWrap(True)
		self.nickHighlightDescription.setAlignment(Qt.AlignJustify)

		syntaxLayout = QVBoxLayout()
		syntaxLayout.setSpacing(0)
		syntaxLayout.addWidget(textSeparatorLabel(self,"<b>editor syntax highlighting settings</b>"))
		syntaxLayout.addLayout(tbLay)
		syntaxLayout.addStretch()
		syntaxLayout.addWidget(textSeparatorLabel(self,"<b>input highlighting settings</b>"))
		syntaxLayout.addWidget(self.syntaxInput)
		syntaxLayout.addStretch()
		syntaxLayout.addLayout(inputHigh)
		syntaxLayout.addLayout(sbLay)
		syntaxLayout.addStretch()
		syntaxLayout.addWidget(textSeparatorLabel(self,"<b>nickname highlighting in chat</b>"))
		syntaxLayout.addWidget(self.nickHighlightDescription)
		syntaxLayout.addWidget(QLabel(' '))
		syntaxLayout.addLayout(nickHighlight)
		syntaxLayout.addWidget(QLabel(' '))
		syntaxLayout.addWidget(textSeparatorLabel(self,"<b>word highlighting settings</b>"))
		syntaxLayout.addWidget(self.wordHighlightDescription)
		syntaxLayout.addWidget(QLabel(' '))
		syntaxLayout.addLayout(chLayout)
		syntaxLayout.addStretch()

		self.syntaxPage.setLayout(syntaxLayout)

		# Miscellaneous page

		self.miscPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Miscellaneous")
		entry.widget = self.miscPage
		entry.setIcon(QIcon(MISC_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.miscPage)

		self.enableEmojis = HTMLCheckBox(self)
		self.enableEmojis.setHtml(f"Enable emojis")
		if config.ENABLE_EMOJI_SHORTCODES: self.enableEmojis.setChecked(True)
		self.enableEmojis.stateChanged.connect(self.changedEmoji)

		self.emojiDescription = QLabel(f"""
			<small>
			You can insert <b>emoji</b> and <b>ASCIImoji</b> <a href="https://emojibase.dev/docs/shortcodes/"><b>shortcodes</b></a> into
			your <b>chat</b>, <b>quit</b>, <b>part</b>, and <b>away messages</b>.
			A searchable online list of <b>emoji shortcodes</b> supported is <b><a href="https://carpedm20.github.io/emoji/all.html?enableList=enable_list_alias">here</a></b>.
			You can find a complete list of supported <b>ASCIImoji shortcodes</b> <b><a href="https://asciimoji.com/">here</a></b>.
			</small>
			""")
		self.emojiDescription.setWordWrap(True)
		self.emojiDescription.setAlignment(Qt.AlignJustify)
		self.emojiDescription.setOpenExternalLinks(True)

		self.enableAscii = HTMLCheckBox(self)
		self.enableAscii.setHtml(f"Enable ASCIImojis")
		if config.ENABLE_ASCIIMOJI_SHORTCODES: self.enableAscii.setChecked(True)
		self.enableAscii.stateChanged.connect(self.changedEmoji)

		escLayout1 = QHBoxLayout()
		escLayout1.addStretch()
		escLayout1.addWidget(self.enableEmojis)
		escLayout1.addStretch()
		escLayout1.addWidget(self.enableAscii)
		escLayout1.addStretch()

		escLayout = QVBoxLayout()
		escLayout.setSpacing(0)
		escLayout.addLayout(escLayout1)

		self.searchAllTerms = HTMLCheckBox(self)
		self.searchAllTerms.setHtml(f"Search for all terms in channel list")
		if config.SEARCH_ALL_TERMS_IN_CHANNEL_LIST: self.searchAllTerms.setChecked(True)
		self.searchAllTerms.stateChanged.connect(self.changedSetting)

		self.examineTopic = HTMLCheckBox(self)
		self.examineTopic.setHtml(f"Examine topics in channel list search")
		if config.EXAMINE_TOPIC_IN_CHANNEL_LIST_SEARCH: self.examineTopic.setChecked(True)
		self.examineTopic.stateChanged.connect(self.changedSetting)

		self.ignoreCase = HTMLCheckBox(self)
		self.ignoreCase.setHtml(f"Ignore case in channel list search")
		if config.CASE_INSENSITIVE_LIST_SEARCH: self.ignoreCase.setChecked(True)
		self.ignoreCase.stateChanged.connect(self.changedSetting)

		setLayout = QFormLayout()
		setLayout.setSpacing(2)
		setLayout.addWidget(self.ignoreCase)
		setLayout.addWidget(self.searchAllTerms)
		setLayout.addWidget(self.examineTopic)

		self.mdDescription = QLabel(f"""
			<small>
			Use markdown to format messages in <i>italics</i> (input <b<code>>*</code></b> before and after text), <b>bold</b> (<b><code>**</code></b>), <s>strikethrough</s> (<b><code>~</code></b>),
			or <u>underline</u> (<b><code>__</code></b>).
			Not all clients support the <s>strikethrough</s> display.
			To escape a markdown character so it's not used for formatting, place a <b>forward slash</b> (<b><code>\\</code></b>) before it. Tags can be nested.
			<br><br>

			To use <b><a href="https://www.mirc.com/colors.html">IRC colors</a></b> in messages, open a color block with <b><code>&lt;NUMBER</code></b> to set the foreground color, and
			<b><code>&lt;NUMBER,NUMBER</code></b> to set the foreground and background colors. Close the color block with <b><code>&gt;</code></b>.
			Valid IRC color numbers are <b><code>0</code></b> to <b><code>15</code></b>. A more detailed guide to <b>{APPLICATION_NAME}</b> "Markdown" can be found in
			the <a href="{LINK_TO_GUIDE}"><b>{APPLICATION_NAME} User Guide</b></a> or the <b>README</b> (both available in the <b>{config.MAIN_MENU_HELP_NAME}</b> menu).<br><br>

			If IRC color display is turned off, neither of these will be displayed in the client, but will be sent to the server.
			</small>
			""")
		self.mdDescription.setWordWrap(True)
		self.mdDescription.setAlignment(Qt.AlignJustify)
		self.mdDescription.setOpenExternalLinks(True)

		self.useMd = HTMLCheckBox(self)
		self.useMd.setHtml(f"Enable markdown")
		if config.ENABLE_MARKDOWN_MARKUP: self.useMd.setChecked(True)
		self.useMd.stateChanged.connect(self.changedSettingInputMenu)

		self.useIRCc = HTMLCheckBox(self)
		self.useIRCc.setHtml(f"Enable IRC color")
		if config.ENABLE_IRC_COLOR_MARKUP: self.useIRCc.setChecked(True)
		self.useIRCc.stateChanged.connect(self.changedSettingInputMenu)

		self.resetColors = SmallButton("User colors")
		self.resetColors.clicked.connect(self.deleteColors)
		self.resetColors.setAutoDefault(False)

		self.resetFilters = SmallButton("Channel message filters")
		self.resetFilters.clicked.connect(self.deleteFilters)
		self.resetFilters.setAutoDefault(False)

		self.resetWidths = SmallButton("Channel userlist widths")
		self.resetWidths.clicked.connect(self.deleteWidths)
		self.resetWidths.setAutoDefault(False)

		inoptLayout = QHBoxLayout()
		inoptLayout.addStretch()
		inoptLayout.addWidget(self.useMd)
		inoptLayout.addStretch()
		inoptLayout.addWidget(self.useIRCc)
		inoptLayout.addStretch()

		inputOptionsLayout = QVBoxLayout()
		inputOptionsLayout.setSpacing(0)
		inputOptionsLayout.addWidget(self.mdDescription)
		inputOptionsLayout.addWidget(QLabel(' '))
		inputOptionsLayout.addLayout(inoptLayout)

		resButtons1 = QHBoxLayout()
		resButtons1.setSpacing(0)
		resButtons1.addWidget(self.resetColors)
		resButtons1.addWidget(self.resetFilters)

		resButtons = QVBoxLayout()
		resButtons.setSpacing(0)
		resButtons.addLayout(resButtons1)
		resButtons.addWidget(self.resetWidths)

		miscLayout = QVBoxLayout()
		miscLayout.setSpacing(0)
		miscLayout.addWidget(textSeparatorLabel(self,"<b>asciimoji and emoji shortcodes</b>"))
		miscLayout.addWidget(self.emojiDescription)
		miscLayout.addWidget(QLabel(' '))
		miscLayout.addLayout(escLayout)
		miscLayout.addStretch()
		miscLayout.addWidget(textSeparatorLabel(self,"<b>markdown and IRC color \"markup\" input</b>"))
		miscLayout.addLayout(inputOptionsLayout)
		miscLayout.addStretch()
		miscLayout.addWidget(textSeparatorLabel(self,"<b>channel list search</b>"))
		miscLayout.addLayout(setLayout)
		miscLayout.addStretch()
		miscLayout.addWidget(textSeparatorLabel(self,"<b>delete stored configuration settings</b>"))
		miscLayout.addLayout(resButtons)
		miscLayout.addStretch()
		self.miscPage.setLayout(miscLayout)

		# Advanced

		self.advancedPage = QWidget()

		entry = QListWidgetItem()
		entry.setTextAlignment(Qt.AlignHCenter|Qt.AlignVCenter)
		entry.setText("Advanced")
		entry.widget = self.advancedPage
		entry.setIcon(QIcon(ADVANCED_ICON))
		self.selector.addItem(entry)

		self.stack.addWidget(self.advancedPage)

		if config.DARK_MODE:
			tcolor = HTML_RED_COLOR_DARK_MODE
		else:
			tcolor = HTML_RED_COLOR

		self.advancedEnable = HTMLCheckBox(self)
		self.advancedEnable.setHtml(f"<b>Enable advanced settings</b>")
		self.advancedEnable.stateChanged.connect(self.clickedAdvanced)

		self.logEverything = HTMLCheckBox(self)
		self.logEverything.setHtml(f"Save all system messages to logs")
		if config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE: self.logEverything.setChecked(True)
		self.logEverything.stateChanged.connect(self.changedSettingAdvanced)
		self.logEverything.setEnabled(False)

		self.advancedDescription = QLabel(f"""
			<b><span style='color: {tcolor};'>WARNING!</b></span> <b>Changing these settings may break your installation,
			prevent connection to servers, or fill up your hard drive! Edit these settings with caution!</b><br><br>
			<small>If changing these settings causes the application to no longer function, please run
			<b>{APPLICATION_NAME}</b> with the <b><code>--reset</code></b> command-line flag, which will reset all
			settings to the default. If you delete your <b><code>settings.json</code></b> file, <b>{APPLICATION_NAME}</b>
			will recreate this file with all default settings the next time it launches. For more information,
			please see the <b><a href="{LINK_TO_GUIDE}">{APPLICATION_NAME} User Guide</a></b>.
			</small>
			""")
		self.advancedDescription.setWordWrap(True)
		self.advancedDescription.setAlignment(Qt.AlignJustify)
		self.advancedDescription.setOpenExternalLinks(True)

		LINK_TO_CONFIG_DIR = QUrl.fromLocalFile(config.CONFIG_DIRECTORY).toString()

		self.configFile = QLabel(f"""
			<center><small><b>{APPLICATION_NAME} Configuration Directory</b></small></center>
			<center><big><b><code><a href=\"{LINK_TO_CONFIG_DIR}\">{config.CONFIG_DIRECTORY}</a></code></b></big></center>
		""")
		self.configFile.setWordWrap(True)
		self.configFile.setAlignment(Qt.AlignJustify)
		self.configFile.setOpenExternalLinks(True)

		self.writeConsole = HTMLCheckBox(self)
		self.writeConsole.setHtml(f"Write all network input and output to <b><code>STDOUT</code></b>")
		if config.WRITE_INPUT_AND_OUTPUT_TO_CONSOLE: self.writeConsole.setChecked(True)
		self.writeConsole.stateChanged.connect(self.changedSettingAdvanced)
		self.writeConsole.setEnabled(False)
		
		self.writeFile = HTMLCheckBox(self)
		self.writeFile.setHtml(f"Write all network input and output as text to")
		if config.WRITE_INPUT_AND_OUTPUT_TO_FILE: self.writeFile.setChecked(True)
		self.writeFile.stateChanged.connect(self.changedSettingAdvanced)
		self.writeFile.setEnabled(False)

		ospacer = QLabel()
		ospacer.setFixedWidth(self.writeFile.style().pixelMetric(QStyle.PM_IndicatorWidth) * 2)
		self.writeFile2 = QLabel(f"a file in the user's settings directory")
		self.writeFile2.setEnabled(False)

		wfText = QHBoxLayout()
		wfText.addWidget(ospacer)
		wfText.addWidget(self.writeFile2)

		wfileLayout = QVBoxLayout()
		wfileLayout.addWidget(self.writeFile)
		wfileLayout.addLayout(wfText)

		aoLayout = QHBoxLayout()
		aoLayout.addStretch()
		aoLayout.addWidget(self.advancedEnable)
		aoLayout.addStretch()

		self.errorConsole = HTMLCheckBox(self)
		self.errorConsole.setHtml(f"Write all script errors to <b><code>STDOUT</code></b>")
		if config.PRINT_SCRIPT_ERRORS_TO_STDOUT: self.errorConsole.setChecked(True)
		self.errorConsole.stateChanged.connect(self.changedSettingAdvanced)
		self.errorConsole.setEnabled(False)

		self.prevIllegal = HTMLCheckBox(self)
		self.prevIllegal.setHtml(f"Prevent illegal nickname input")
		if config.PREVENT_ILLEGAL_NICKNAMES: self.prevIllegal.setChecked(True)
		self.prevIllegal.stateChanged.connect(self.changedSettingAdvanced)
		self.prevIllegal.setEnabled(False)

		self.prevChannel = HTMLCheckBox(self)
		self.prevChannel.setHtml(f"Prevent illegal channel name input")
		if config.PREVENT_ILLEGAL_CHANNELS: self.prevChannel.setChecked(True)
		self.prevChannel.stateChanged.connect(self.changedSettingAdvanced)
		self.prevChannel.setEnabled(False)

		self.presSpaces = HTMLCheckBox(self)
		self.presSpaces.setHtml(f"Preserve spaces in displayed text")
		if config.PRESERVE_SPACING_FOR_DISPLAY: self.presSpaces.setChecked(True)
		self.presSpaces.stateChanged.connect(self.changedSettingAdvancedRerender)
		self.presSpaces.setEnabled(False)

		self.decodingTypeLabel = QLabel("Incoming decoding codec: ")
		self.decType = QComboBox(self)
		self.decType.addItem(config.DECODING_TYPE)
		# Build the contents of the encoding list from the
		# list of encodings set in the resource module
		for e in STRING_ENCODING_LIST:
			if e==config.DECODING_TYPE: continue
			self.decType.addItem(e)
		self.decType.currentIndexChanged.connect(self.encodeChanged)

		decLayout = QHBoxLayout()
		decLayout.addWidget(self.decodingTypeLabel)
		decLayout.addWidget(self.decType)
		decLayout.addStretch()

		self.decodingTypeLabel.setEnabled(False)
		self.decType.setEnabled(False)

		self.fallbackTypeLabel = QLabel("Fallback decoding codec: ")
		self.fallType = QComboBox(self)
		self.fallType.addItem(config.FALLBACK_DECODING_TYPE)
		# Build the contents of the encoding list from the
		# list of encodings set in the resource module
		for e in encodings_list:
			if e==config.FALLBACK_DECODING_TYPE: continue
			self.fallType.addItem(e)
		self.fallType.currentIndexChanged.connect(self.fallbackChanged)

		dec2Layout = QHBoxLayout()
		dec2Layout.addWidget(self.fallbackTypeLabel)
		dec2Layout.addWidget(self.fallType)
		dec2Layout.addStretch()

		self.fallbackTypeLabel.setEnabled(False)
		self.fallType.setEnabled(False)

		self.codecDescription = QLabel(f"""
			<small>The default incoming decoding codec is <b><code>{DEFAULT_PRIMARY_ENCODING}</code></b>, and the default fallback decoding codec is <b><code>{DEFAULT_SECONDARY_ENCODING}</code></b>.
			<u><b><i>Changing either of these settings may make connecting to a server impossible.</i></b></u>
			</small>
			
			""")
		self.codecDescription.setWordWrap(True)
		self.codecDescription.setAlignment(Qt.AlignJustify)
		self.codecDescription.setEnabled(False)

		asetLayout = QVBoxLayout()
		asetLayout.setSpacing(2)
		asetLayout.addWidget(self.prevIllegal)
		asetLayout.addWidget(self.prevChannel)
		asetLayout.addWidget(self.presSpaces)
		asetLayout.addWidget(self.writeConsole)
		asetLayout.addWidget(self.errorConsole)

		decFinal = QVBoxLayout()
		decFinal.setSpacing(0)
		decFinal.addLayout(decLayout)
		decFinal.addLayout(dec2Layout)

		self.ioDescription = QLabel(f"""
			<small>
			<b>Save all system messages to logs</b> will greatly increase the size of all logs;
			system messages are viewable in the <b>Log Manager</b>.
			<b>Write all network input and output as text</b> will write a <b><i>large</i></b> amount of data to the hard drive in
			a relativeley short amount of time.
			</small>
			
			""")
		self.ioDescription.setWordWrap(True)
		self.ioDescription.setAlignment(Qt.AlignJustify)
		self.ioDescription.setEnabled(False)

		asetLayout2 = QVBoxLayout()
		asetLayout2.setSpacing(2)
		asetLayout2.addWidget(self.logEverything)
		asetLayout2.addLayout(wfileLayout)

		advancedLayout = QVBoxLayout()
		advancedLayout.setSpacing(0)
		advancedLayout.addWidget(self.advancedDescription)
		advancedLayout.addStretch()
		advancedLayout.addWidget(self.configFile)
		advancedLayout.addStretch()
		advancedLayout.addLayout(aoLayout)
		advancedLayout.addStretch()
		advancedLayout.addLayout(asetLayout)
		advancedLayout.addStretch()
		advancedLayout.addWidget(self.ioDescription)
		advancedLayout.addStretch()
		advancedLayout.addLayout(asetLayout2)
		advancedLayout.addStretch()
		advancedLayout.addWidget(self.codecDescription)
		advancedLayout.addStretch()
		advancedLayout.addLayout(decFinal)
		advancedLayout.addStretch()

		self.advancedPage.setLayout(advancedLayout)

		# End settings pages

		self.changed.hide()

		# Buttons

		self.restart = QPushButton(" Apply && Restart ")
		self.restart.clicked.connect(self.do_restart)
		self.restart.setAutoDefault(False)
		font = self.restart.font()
		font.setBold(True)
		self.restart.setFont(font)
		self.restart.setIcon(QIcon(RELOAD_ICON))

		self.saveButton = QPushButton(" Apply ")
		self.saveButton.clicked.connect(self.save)
		self.saveButton.setAutoDefault(False)

		self.cancelButton = QPushButton(" Cancel ")
		self.cancelButton.clicked.connect(self.close)

		self.restart.hide()

		# Set the max width of the "page" selector
		font_metrics = QFontMetrics(self.selector.font())
		max_text_width = 0
		for i in range(self.selector.count()):
			item = self.selector.item(i)
			text_width = font_metrics.width(item.text())
			if text_width > max_text_width:
				max_text_width = text_width
		icon_size = self.selector.iconSize()
		padding = 15
		total_width = max_text_width + icon_size.width() + padding
		self.selector.setFixedWidth(total_width)

		# Finalize layout

		dialogButtonsLayout = QHBoxLayout()
		dialogButtonsLayout.setSpacing(0)
		dialogButtonsLayout.addStretch()
		dialogButtonsLayout.addWidget(self.changed)
		dialogButtonsLayout.addStretch()
		dialogButtonsLayout.addWidget(self.restart)
		dialogButtonsLayout.addWidget(self.saveButton)
		dialogButtonsLayout.addWidget(self.cancelButton)

		leftLayout = QVBoxLayout()
		leftLayout.addWidget(self.selector)

		mainLayout = QHBoxLayout()
		mainLayout.setSpacing(0)
		mainLayout.addLayout(leftLayout)
		mainLayout.addWidget(self.stack)
		mainLayout.setContentsMargins(1,1,1,1)

		self.finalLayout = QVBoxLayout()
		self.finalLayout.setSpacing(0)
		self.finalLayout.addLayout(mainLayout)
		self.finalLayout.addLayout(dialogButtonsLayout)
		self.finalLayout.setContentsMargins(3,3,3,3)

		self.setWindowFlags(self.windowFlags()
					^ QtCore.Qt.WindowContextHelpButtonHint)

		self.setLayout(self.finalLayout)

		self.setFixedSize(self.finalLayout.sizeHint())

	@staticmethod
	def get_settings_information(app=None,parent=None):
		dialog = Dialog(app,parent)
		r = dialog.exec_()
		if r:
			return None
		return None

		self.close()

	def save(self,restarting=False):

		got_errors = False
		errors = []

		# Check to make sure the user doesn't try
		# to save blank user information
		if self.nick.text()=='':
			got_errors = True
			errors.append("Nickname is blank")
		if self.username.text()=='':
			got_errors = True
			errors.append("Username is blank")
		if self.realname.text().strip()=='':
			got_errors = True
			errors.append("Realname is blank")

		# Check to make sure the user isn't trying to
		# save blank menu names
		if self.default_main_menu.strip()=='':
			got_errors = True
			errors.append("Main menu name is blank or only contains whitespace")
		if self.default_settings_menu.strip()=='':
			got_errors = True
			errors.append("Settings menu name is blank or only contains whitespace")
		if self.default_tools_menu.strip()=='':
			got_errors = True
			errors.append("Tools menu name is blank or only contains whitespace")
		if self.default_windows_menu.strip()=='':
			got_errors = True
			errors.append("Windows menu name is blank or only contains whitespace")
		if self.default_help_menu.strip()=='':
			got_errors = True
			errors.append("Help menu name is blank or only contains whitespace")

		if got_errors:

			detailed = ''
			for e in errors:
				detailed = detailed + "* "+e+"\n"

			msg = QMessageBox()
			msg.setIcon(QMessageBox.Critical)
			msg.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
			msg.setText("<big><b>Bad or Missing Settings</b></big>")
			msg.setInformativeText("Please correct these settings and try again.")
			msg.setDetailedText(detailed)
			msg.setWindowTitle("Error")
			msg.setStandardButtons(QMessageBox.Ok)
			msg.exec_()
			return

		# Now that we know the settings are "sane", let's
		# apply the settings
		QApplication.setOverrideCursor(Qt.WaitCursor)

		# Hide the window while we apply settings
		self.hide()

		# Save the current focused window
		current_open_window = self.parent.MDI.activeSubWindow()

		reset_built_in = False
		if config.ENABLE_BUILT_IN_ALIASES:
			if not self.enableBuiltin.isChecked():
				reset_built_in = True

		config.DISPLAY_ACTIVE_SUBWINDOW_IN_TITLE = self.showChatInTitle.isChecked()
		config.PROMPT_ON_FAILED_CONNECTION = self.promptFail.isChecked()
		config.ALWAYS_SCROLL_TO_BOTTOM = self.writeScroll.isChecked()
		config.NOTIFY_ON_LOST_OR_FAILED_CONNECTION = self.notifyOnLostConnection.isChecked()
		config.ASK_BEFORE_RECONNECT = self.askBeforeReconnect.isChecked()
		config.ENABLE_SPELLCHECK = self.enableSpellcheck.isChecked()
		config.ENABLE_EMOJI_SHORTCODES = self.enableEmojis.isChecked()
		config.DEFAULT_SPELLCHECK_LANGUAGE = self.spellLang
		config.WRITE_PRIVATE_MESSAGES_TO_SERVER_WINDOW = self.writePrivate.isChecked()
		config.CREATE_WINDOW_FOR_INCOMING_PRIVATE_MESSAGES = self.createWindow.isChecked()
		config.SHOW_CONNECTION_UPTIME = self.showUptime.isChecked()
		config.SHOW_CHANNEL_UPTIME = self.showChanUptime.isChecked()
		config.DISPLAY_TIMESTAMP = self.showTimestamps.isChecked()
		config.DISPLAY_IRC_COLORS = self.showColors.isChecked()
		config.CONVERT_URLS_TO_LINKS = self.showLinks.isChecked()
		config.COMMAND_HISTORY_LENGTH = self.historysize
		config.MAXIMUM_LOADED_LOG_SIZE = self.logsize
		config.SAVE_CHANNEL_LOGS = self.saveChanLogs.isChecked()
		config.LOAD_CHANNEL_LOGS = self.loadChanLogs.isChecked()
		config.SAVE_PRIVATE_LOGS = self.savePrivLogs.isChecked()
		config.LOAD_PRIVATE_LOGS = self.loadPrivLogs.isChecked()
		config.AUTOCOMPLETE_COMMANDS = self.autocompleteCommands.isChecked()
		config.AUTOCOMPLETE_NICKS = self.autocompleteNicks.isChecked()
		config.AUTOCOMPLETE_SHORTCODES = self.autocompleteEmojis.isChecked()
		config.ASK_BEFORE_DISCONNECT = self.askBeforeDisconnect.isChecked()
		config.DEFAULT_SUBWINDOW_WIDTH = self.subWidth
		config.DEFAULT_SUBWINDOW_HEIGHT = self.subHeight
		config.DEFAULT_QUIT_MESSAGE = self.default_quit_part
		config.TIMESTAMP_24_HOUR = self.timestamp24hour.isChecked()
		config.TIMESTAMP_SHOW_SECONDS = self.timestampSeconds.isChecked()
		config.PLAIN_USER_LISTS = self.plainUserLists.isChecked()
		config.SHOW_USER_INFO_ON_CHAT_WINDOWS = self.showInfo.isChecked()
		config.AUTOCOMPLETE_CHANNELS = self.autocompleteChans.isChecked()
		config.SYNTAX_COMMENT_COLOR = self.SYNTAX_COMMENT_COLOR
		config.SYNTAX_COMMENT_STYLE = self.SYNTAX_COMMENT_STYLE
		config.SYNTAX_COMMAND_COLOR = self.SYNTAX_COMMAND_COLOR
		config.SYNTAX_COMMAND_STYLE = self.SYNTAX_COMMAND_STYLE
		config.SYNTAX_CHANNEL_COLOR = self.SYNTAX_CHANNEL_COLOR
		config.SYNTAX_CHANNEL_STYLE = self.SYNTAX_CHANNEL_STYLE
		config.SYNTAX_BACKGROUND = self.SYNTAX_BACKGROUND
		config.SYNTAX_FOREGROUND = self.SYNTAX_FOREGROUND
		config.SHOW_SYSTRAY_ICON = self.showSystray.isChecked()
		config.SHOW_USERLIST_ON_LEFT = self.showUserlistLeft.isChecked()
		config.FLASH_SYSTRAY_NOTIFICATION = self.systrayNotify.isChecked()
		config.FLASH_SYSTRAY_NICKNAME = self.systrayNickname.isChecked()
		config.FLASH_SYSTRAY_DISCONNECT = self.systrayDisconnect.isChecked()
		config.FLASH_SYSTRAY_PRIVATE = self.systrayPrivate.isChecked()
		config.FLASH_SYSTRAY_KICK = self.systrayKick.isChecked()
		config.FLASH_SYSTRAY_INVITE = self.systrayInvite.isChecked()
		config.FLASH_SYSTRAY_NOTICE = self.systrayNotice.isChecked()
		config.FLASH_SYSTRAY_MODE = self.systrayMode.isChecked()
		config.FLASH_SYSTRAY_LIST = self.listSystray.isChecked()
		config.SYSTRAY_MENU = self.showSystrayMenu.isChecked()
		config.SYNTAX_ALIAS_COLOR = self.SYNTAX_ALIAS_COLOR
		config.SYNTAX_ALIAS_STYLE = self.SYNTAX_ALIAS_STYLE
		config.MENUBAR_CAN_FLOAT = self.menubarFloat.isChecked()
		config.USE_MENUBAR = self.menubar.isChecked()
		config.QT_WINDOW_STYLE = self.qt_style
		config.SHOW_CHANNEL_TOPIC = self.topicDisplay.isChecked()
		config.SHOW_CHANNEL_TOPIC_IN_WINDOW_TITLE = self.topicTitleDisplay.isChecked()
		config.SHOW_CHANNEL_NAME = self.channelName.isChecked()
		config.SHOW_USERLIST = self.showUserlists.isChecked()
		config.SHOW_INPUT_MENU = self.showInputMenu.isChecked()
		config.SHOW_WINDOWBAR = self.windowBar.isChecked()
		config.WINDOWBAR_TOP_OF_SCREEN = self.windowBarTop.isChecked()
		config.WINDOWBAR_INCLUDE_SERVERS = self.windowBarServers.isChecked()
		config.WINDOWBAR_CAN_FLOAT = self.windowBarFloat.isChecked()
		config.WINDOWBAR_JUSTIFY = self.windowbar_justify
		config.WINDOWBAR_SHOW_ICONS = self.windowBarIcons.isChecked()
		config.WINDOWBAR_DOUBLECLICK_TO_SHOW_MAXIMIZED = self.windowbarClick.isChecked()
		config.WINDOWBAR_INCLUDE_EDITORS = self.windowBarEditor.isChecked()
		config.SHOW_CHAT_CONTEXT_MENUS = self.showContext.isChecked()
		config.ALWAYS_SHOW_CURRENT_WINDOW_FIRST = self.windowBarFirst.isChecked()
		config.MENUBAR_JUSTIFY = self.menubar_justify
		config.MENUBAR_MENU = self.menubarMenu.isChecked()
		config.WINDOWBAR_MENU = self.windowbarMenu.isChecked()
		config.MAIN_MENU_IRC_NAME = self.default_main_menu
		config.MAIN_MENU_TOOLS_NAME = self.default_tools_menu
		config.MAIN_MENU_WINDOWS_NAME = self.default_windows_menu
		config.MAIN_MENU_HELP_NAME = self.default_help_menu
		config.DARK_MODE = self.darkMode.isChecked()
		config.SIMPLIFIED_DIALOGS = self.simpleConnect.isChecked()
		config.SYSTEM_MESSAGE_PREFIX = self.system_prepend
		config.WINDOWBAR_INCLUDE_CHANNELS = self.windowbarChannels.isChecked()
		config.WINDOWBAR_INCLUDE_PRIVATE = self.windowbarPrivate.isChecked()
		config.JOIN_ON_INVITE = self.autoJoin.isChecked()
		config.GET_HOSTMASKS_ON_CHANNEL_JOIN = self.autoHostmasks.isChecked()
		config.MAIN_MENU_SETTINGS_NAME = self.default_settings_menu
		config.DO_INTERMITTENT_LOG_SAVES = self.intermittentLog.isChecked()
		config.SHOW_STATUS_BAR_ON_SERVER_WINDOWS = self.showStatusServer.isChecked()
		config.SHOW_STATUS_BAR_ON_CHAT_WINDOWS = self.showStatusChat.isChecked()
		config.MAXIMIZE_ON_STARTUP = self.maxOnStart.isChecked()
		config.SHOW_LINKS_TO_NETWORK_WEBPAGES = self.showNetLinks.isChecked()
		config.DISPLAY_NICK_ON_SERVER_WINDOWS = self.displayServNicks.isChecked()
		config.SOUND_NOTIFICATIONS = self.audioNotifications.isChecked()
		config.SOUND_NOTIFICATION_DISCONNECT = self.notifyDisco.isChecked()
		config.SOUND_NOTIFICATION_NICKNAME = self.notifyNickname.isChecked()
		config.SOUND_NOTIFICATION_PRIVATE = self.notifyPrivate.isChecked()
		config.SOUND_NOTIFICATION_NOTICE = self.notifyNotice.isChecked()
		config.SOUND_NOTIFICATION_KICK = self.notifyKick.isChecked()
		config.SOUND_NOTIFICATION_INVITE = self.notifyInvite.isChecked()
		config.SOUND_NOTIFICATION_MODE = self.notifyMode.isChecked()
		config.SOUND_NOTIFICATION_FILE = self.sound
		config.FORCE_MONOSPACE_RENDERING = self.forceMono.isChecked()
		config.FORCE_DEFAULT_STYLE = self.forceDefault.isChecked()
		config.ASK_BEFORE_CLOSE = self.askBeforeExit.isChecked()
		config.AUTOCOMPLETE_ALIAS = self.autocompleteAlias.isChecked()
		config.INTERPOLATE_ALIASES_INTO_INPUT = self.interpolateAlias.isChecked()
		config.REQUEST_CHANNEL_LIST_ON_CONNECTION = self.requestList.isChecked()
		config.EXAMINE_TOPIC_IN_CHANNEL_LIST_SEARCH = self.examineTopic.isChecked()
		config.WINDOWBAR_INCLUDE_LIST = self.windowbarLists.isChecked()
		config.SHOW_CHANNEL_LIST_IN_WINDOWS_MENU = self.showChannelList.isChecked()
		config.SEARCH_ALL_TERMS_IN_CHANNEL_LIST = self.searchAllTerms.isChecked()
		config.SHOW_SERVER_INFO_IN_WINDOWS_MENU = self.showServerInfo.isChecked()
		config.SHOW_LIST_REFRESH_BUTTON_ON_SERVER_WINDOWS = self.showServRefresh.isChecked()
		config.SHOW_SERVER_WINDOW_TOOLBAR = self.showServToolbar.isChecked()
		config.SHOW_CHANNEL_LIST_BUTTON_ON_SERVER_WINDOWS = self.showServList.isChecked()
		config.SHOW_STATUS_BAR_ON_LIST_WINDOWS = self.showStatusList.isChecked()
		config.WINDOWBAR_UNDERLINE_ACTIVE_WINDOW = self.windowBarUnderline.isChecked()
		config.WINDOWBAR_HOVER_EFFECT = self.windowBarHover.isChecked()
		config.SHOW_CHANNEL_TOPIC_IN_APPLICATION_TITLE = self.showTopicInTitle.isChecked()
		config.DO_NOT_APPLY_STYLE_TO_INPUT_WIDGET = self.notInputWidget.isChecked()
		config.DO_NOT_APPLY_STYLE_TO_USERLIST = self.notUserlist.isChecked()
		config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE = self.noAppNameTitle.isChecked()
		config.APPLY_SYNTAX_STYLES_TO_INPUT_WIDGET = self.toggleSyntaxInput.isChecked()
		config.SYNTAX_NICKNAME_COLOR = self.SYNTAX_NICKNAME_COLOR
		config.SYNTAX_NICKNAME_STYLE = self.SYNTAX_NICKNAME_STYLE
		config.SYNTAX_EMOJI_COLOR = self.SYNTAX_EMOJI_COLOR
		config.SYNTAX_EMOJI_STYLE = self.SYNTAX_EMOJI_STYLE
		config.HIDE_USERLIST_HORIZONTAL_SCROLLBAR = self.hideScroll.isChecked()
		config.SHOW_AWAY_AND_BACK_MESSAGES = self.showAwayBack.isChecked()
		config.SHOW_AWAY_STATUS_IN_USERLISTS = self.showAwayStatus.isChecked()
		config.SHOW_AWAY_STATUS_IN_NICK_DISPLAY = self.showAwayNick.isChecked()
		config.PROMPT_FOR_AWAY_MESSAGE = self.promptAway.isChecked()
		config.CREATE_WINDOW_FOR_OUTGOING_PRIVATE_MESSAGES = self.createWindowOut.isChecked()
		config.DO_NOT_APPLY_STYLES_TO_TEXT = self.noStyles.isChecked()
		config.TYPING_INPUT_CANCELS_AUTOAWAY = self.typeCancelInput.isChecked()
		config.WINDOW_INTERACTION_CANCELS_AUTOAWAY = self.windowCancelAway.isChecked()
		config.APP_INTERACTION_CANCELS_AUTOAWAY = self.appCancelAway.isChecked()
		config.DEFAULT_AWAY_MESSAGE = self.default_away
		config.AUTOCOMPLETE_SHORTCODES_IN_AWAY_MESSAGE_WIDGET = self.autocompleteEmojisInAway
		config.CLICK_SYSTRAY_ICON_TO_TOGGLE_VISIBILITY = self.doubleclickRestore.isChecked()
		config.LOG_CHANNEL_TOPICS = self.topicLog.isChecked()
		config.LOG_CHANNEL_JOIN = self.joinLog.isChecked()
		config.LOG_CHANNEL_PART = self.partLog.isChecked()
		config.LOG_CHANNEL_QUIT = self.quitLog.isChecked()
		config.LOG_CHANNEL_NICKNAME_CHANGE = self.nickLog.isChecked()
		config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE = self.logEverything.isChecked()
		config.SPELLCHECKER_DISTANCE = self.spellcheck_distance
		config.WRITE_INPUT_AND_OUTPUT_TO_CONSOLE = self.writeConsole.isChecked()
		config.WRITE_INPUT_AND_OUTPUT_TO_FILE = self.writeFile.isChecked()
		config.AUTOCOMPLETE_SHORTCODES_IN_QUIT_MESSAGE_WIDGET = self.autoEmojiQuit.isChecked()
		config.SHOW_STATUS_BAR_ON_EDITOR_WINDOWS = self.showStatusEditor.isChecked()
		config.ENABLE_ALIASES = self.enableAlias.isChecked()
		config.ENABLE_AUTOCOMPLETE = self.enableAutocomplete.isChecked()
		config.ENABLE_STYLE_EDITOR = self.enableStyle.isChecked()
		config.DISPLAY_SCRIPT_ERRORS = self.showErrors.isChecked()
		config.STRIP_NICKNAME_PADDING_FROM_DISPLAY = self.noPadding.isChecked()
		config.WINDOWBAR_INCLUDE_MANAGER = self.windowbarManager.isChecked()
		config.USERLIST_ITEMS_NON_SELECTABLE = self.noSelectUserlists.isChecked()
		config.SHOW_USER_COUNT_DISPLAY = self.channelCount.isChecked()
		config.ALLOW_MENUS_TO_CHANGE_SPELLCHECK_SETTINGS = self.allowSpellcheck.isChecked()
		config.SPELLCHECK_UNDERLINE_COLOR = self.SPELLCHECK_UNDERLINE_COLOR
		config.SHOW_MISSPELLED_WORDS_IN_BOLD = self.spellcheckBold.isChecked()
		config.SHOW_MISSPELLED_WORDS_IN_ITALICS = self.spellcheckItalics.isChecked()
		config.SHOW_MISSPELLED_WORDS_IN_STRIKEOUT = self.spellcheckStrikout.isChecked()
		config.ENABLE_SCRIPTING_ENGINE = self.enableScripts.isChecked()
		config.CLOSING_SERVER_WINDOW_DISCONNECTS = self.enableDisconnect.isChecked()
		config.SHOW_IGNORE_STATUS_IN_USERLISTS = self.ignoreUserlist.isChecked()
		config.WINDOWBAR_SHOW_UNREAD_MESSAGES = self.windowbarUnread.isChecked()
		config.WINDOWBAR_ENTRY_MENU = self.windowbarEntryMenu.isChecked()
		config.DO_NOT_CREATE_PRIVATE_CHAT_WINDOWS_FOR_IGNORED_USERS = self.ignoreCreateWindow.isChecked()
		config.CREATE_WINDOW_FOR_INCOMING_PRIVATE_NOTICES = self.createNotice.isChecked()
		config.HALT_SCRIPT_EXECUTION_ON_ERROR = self.haltError.isChecked()
		config.REQUIRE_EXACT_ARGCOUNT_FOR_SCRIPTS = self.requireArgs.isChecked()
		config.ENABLE_INSERT_COMMAND = self.enableInsert.isChecked()
		config.LOG_CHANNEL_NOTICE = self.noticeLog.isChecked()
		config.SHOW_DATES_IN_LOGS = self.showDates.isChecked()
		config.INTERPOLATE_ALIASES_INTO_AWAY_MESSAGE = self.autoAliasAway.isChecked()
		config.INTERPOLATE_ALIASES_INTO_QUIT_MESSAGE = self.autoAliasQuit.isChecked()
		config.ASK_FOR_SERVER_ON_STARTUP = self.showConnect.isChecked()
		config.PROMPT_FOR_SCRIPT_FILE = self.promptScript.isChecked()
		config.SHOW_HIDDEN_SERVER_WINDOWS_IN_WINDOWBAR = self.serverHidden.isChecked()
		config.HIDE_SERVER_WINDOWS_ON_SIGNON = self.hideServer.isChecked()
		config.ENABLE_DELAY_COMMAND = self.enableDelay.isChecked()
		config.DOUBLECLICK_TO_OPEN_PRIVATE_CHAT = self.dcPrivate.isChecked()
		config.AUTOCOMPLETE_FILENAMES = self.autocompleteScripts.isChecked()
		config.MAXIMIZE_SUBWINDOWS_ON_CREATION = self.autoMaxSubwindow.isChecked()
		config.SHOW_CHANNEL_NAME_IN_SUBWINDOW_TITLE = self.nameTitleDisplay.isChecked()
		config.SHOW_HIDDEN_CHANNEL_WINDOWS_IN_WINDOWBAR = self.channelHidden.isChecked()
		config.SHOW_HIDDEN_PRIVATE_WINDOWS_IN_WINDOWBAR = self.privateHidden.isChecked()
		config.SYNTAX_SCRIPT_COLOR = self.SYNTAX_SCRIPT_COLOR
		config.SYNTAX_SCRIPT_STYLE = self.SYNTAX_SCRIPT_STYLE
		config.AUTOCOMPLETE_SETTINGS = self.autocompleteSettings.isChecked()
		config.ENABLE_CONFIG_COMMAND = self.enableConfig.isChecked()
		config.DISPLAY_ERROR_FOR_RESTRICT_AND_ONLY_VIOLATION = self.restrictError.isChecked()
		config.MENUBAR_DOCKED_AT_TOP = self.menubarTop.isChecked()
		config.NICKNAME_PAD_LENGTH = self.nicknamePadLength
		config.TWISTED_CLIENT_HEARTBEAT = self.heartbeat
		config.ESCAPE_HTML_FROM_RAW_SYSTEM_MESSAGE = self.escapeHTML.isChecked()
		config.HIDE_WINDOWBAR_IF_EMPTY = self.autoHide.isChecked()
		config.WINDOWBAR_INCLUDE_README = self.windowbarReadme.isChecked()
		config.WINDOWBAR_BOLD_ACTIVE_WINDOW = self.windowBarBold.isChecked()
		config.MENUBAR_HOVER_EFFECT = self.menubarBold.isChecked()
		config.ENABLE_BUILT_IN_ALIASES = self.enableBuiltin.isChecked()
		config.SYNTAX_OPERATOR_COLOR = self.SYNTAX_OPERATOR_COLOR
		config.SYNTAX_OPERATOR_STYLE = self.SYNTAX_OPERATOR_STYLE
		config.ENABLE_GOTO_COMMAND = self.enableGoto.isChecked()
		config.ENABLE_IF_COMMAND = self.enableIf.isChecked()
		config.WRITE_OUTGOING_PRIVATE_MESSAGES_TO_CURRENT_WINDOW = self.writeMessageOut.isChecked()
		config.RUBBER_BAND_RESIZE = self.windowRubberSize.isChecked()
		config.RUBBER_BAND_MOVE = self.windowRubberMove.isChecked()
		config.ENABLE_WAIT_COMMAND = self.enableWait.isChecked()
		config.ELIDE_AWAY_MSG_IN_USERLIST_CONTEXT = self.elideAway.isChecked()
		config.ELIDE_HOSTMASK_IN_USERLIST_CONTEXT = self.elideHostmask.isChecked()
		config.USERLIST_CONTEXT_MENU = self.ulistContext.isChecked()
		config.USER_DATA_FETCH_FREQUENCY = self.USER_DATA_FETCH_FREQUENCY
		config.DO_NOT_SHOW_SERVER_IN_TITLE = self.noShowServerTitle.isChecked()
		config.SHOW_CONNECTIONS_IN_SYSTRAY_MENU = self.stmConnections.isChecked()
		config.SHOW_LOGS_IN_WINDOWS_MENU = self.showLogsInWindows.isChecked()
		config.DELAY_AUTO_RECONNECTION = self.delayReconnect.isChecked()
		config.RECONNECTION_DELAY = self.RECONNECTION_DELAY
		config.AUTOCOMPLETE_USER = self.autocompleteUser.isChecked()
		config.ENABLE_USER_COMMAND = self.enableUser.isChecked()
		config.IRC_MAX_PAYLOAD_LENGTH = self.IRC_MAX_PAYLOAD_LENGTH
		config.FLOOD_PROTECTION_FOR_LONG_MESSAGES = self.floodProtection.isChecked()
		config.AUTOCOMPLETE_MACROS = self.autocompleteMacro.isChecked()
		config.ELIDE_LONG_NICKNAMES_IN_CHAT_DISPLAY = self.elideNick.isChecked()
		config.DISPLAY_FULL_USER_INFO_IN_MODE_MESSAGES = self.showFullMode.isChecked()
		config.DISPLAY_LONG_MESSAGE_INDICATOR = self.showLongMessage.isChecked()
		config.CURSOR_BLINK = self.cursorBlink.isChecked()
		config.REJECT_ALL_CHANNEL_NOTICES = self.ignoreChannelNotice.isChecked()
		config.ENABLE_HOTKEYS = self.enableHotkeys.isChecked()
		config.ENABLE_IGNORE = self.enableIgnore.isChecked()
		config.ENABLE_PLUGINS = self.enablePlugins.isChecked()
		config.PLUGIN_INIT = self.plugInit.isChecked()
		config.PLUGIN_MESSAGE = self.plugMessage.isChecked()
		config.PLUGIN_NOTICE = self.plugNotice.isChecked()
		config.PLUGIN_ACTION = self.plugAction.isChecked()
		config.PLUGIN_LEFT = self.plugLeft.isChecked()
		config.PLUGIN_JOINED = self.plugJoined.isChecked()
		config.PLUGIN_PART = self.plugPart.isChecked()
		config.PLUGIN_JOIN = self.plugJoin.isChecked()
		config.PLUGIN_KICK = self.plugKick.isChecked()
		config.PLUGIN_KICKED = self.plugKicked.isChecked()
		config.PLUGIN_TICK = self.plugTick.isChecked()
		config.PLUGIN_MODE = self.plugMode.isChecked()
		config.PLUGIN_UNMODE = self.plugUnmode.isChecked()
		config.PLUGIN_QUIT = self.plugQuit.isChecked()
		config.PLUGIN_IN = self.plugIn.isChecked()
		config.PLUGIN_OUT = self.plugOut.isChecked()
		config.PLUGIN_AWAY = self.plugAway.isChecked()
		config.PLUGIN_BACK = self.plugBack.isChecked()
		config.PLUGIN_ACTIVATE = self.plugActivate.isChecked()
		config.PLUGIN_INVITE = self.plugInvite.isChecked()
		config.PLUGIN_RENAME = self.plugRename.isChecked()
		config.PLUGIN_TOPIC = self.plugTopic.isChecked()
		config.PLUGIN_CONNECTED = self.plugConnected.isChecked()
		config.PLUGIN_CONNECTING = self.plugConnecting.isChecked()
		config.PLUGIN_LOST = self.plugLost.isChecked()
		config.PLUGIN_CTICK = self.plugCtick.isChecked()
		config.PLUGIN_NICK = self.plugNick.isChecked()
		config.PLUGIN_DISCONNECT = self.plugDisconnect.isChecked()
		config.PLUGIN_MOTD = self.plugMotd.isChecked()
		config.ENABLE_PLUGIN_EDITOR = self.plugEditor.isChecked()
		config.PLUGIN_SERVER = self.plugServer.isChecked()
		config.PLUGIN_SUBWINDOW = self.plugSubwindow.isChecked()
		config.PLUGIN_CLOSE = self.plugClose.isChecked()
		config.PLUGIN_ME = self.plugMe.isChecked()
		config.PLUGIN_ERROR = self.plugError.isChecked()
		config.OVERWRITE_PLUGINS_ON_IMPORT = self.pluginOverwrite.isChecked()
		config.AUTOCOMPLETE_METHODS = self.autocompleteMethods.isChecked()
		config.ENABLE_CALL_COMMAND = self.pluginCall.isChecked()
		config.IMPORT_SCRIPTS_IN_PLUGINS = self.pluginScripts.isChecked()
		config.NO_ENVIRONMENT_IN_CTCP_REPLIES = self.noEnviron.isChecked()
		config.DO_NOT_REPLY_TO_CTCP_VERSION = self.noVersion.isChecked()
		config.DO_NOT_REPLY_TO_CTCP_SOURCE = self.noSource.isChecked()
		config.PLUGIN_ISUPPORT = self.plugSupport.isChecked()
		config.DOUBLECLICK_NICK_DISPLAY = self.enableNickClick.isChecked()
		config.SHOW_LUSER_INFO_IN_CURRENT_WINDOW = self.showLusers.isChecked()
		config.SHOW_ISON_INFO_IN_CURRENT_WINDOW = self.showIson.isChecked()
		config.PLUGIN_ISON = self.pluginIson.isChecked()
		config.WINDOWBAR_SHOW_UNREAD_MENTIONS = self.windowbarMention.isChecked()
		config.DISPLAY_MESSAGEBOX_ON_PLUGIN_RUNTIME_ERRORS = self.pluginMsg.isChecked()
		config.DRAG_AND_DROP_MAIN_APPLICATION = self.enableDnD.isChecked()
		config.MANAGERS_ALWAYS_ON_TOP = self.managerTop.isChecked()
		config.PRINT_SCRIPT_ERRORS_TO_STDOUT = self.errorConsole.isChecked()
		config.SAVE_CONNECTION_HISTORY = self.saveHistory.isChecked()
		config.WINDOWBAR_TOPIC_IN_TOOLTIP = self.windowbarChannelTopic.isChecked()
		config.EXECUTE_INIT_ON_PLUGIN_RELOAD = self.reloadInit.isChecked()
		config.CLEAR_PLUGINS_FROM_MEMORY_ON_RELOAD = self.pluginClear.isChecked()
		config.RELOAD_PLUGINS_AFTER_UNINSTALL = self.uninstallReload.isChecked()
		config.PLUGIN_UNINSTALL = self.pluginUninstall.isChecked()
		config.PLUGIN_UNLOAD = self.plugUnload.isChecked()
		config.SHOW_PLUGIN_CONSOLE_ON_CREATION = self.showConsole.isChecked()
		config.ENABLE_MARKDOWN_MARKUP = self.useMd.isChecked()
		config.ENABLE_ASCIIMOJI_SHORTCODES = self.enableAscii.isChecked()
		config.ENABLE_IRC_COLOR_MARKUP = self.useIRCc.isChecked()
		config.PLUGIN_UPTIME = self.plugUptime.isChecked()
		config.ENABLE_BROWSER_COMMAND = self.enableBrowser.isChecked()
		config.SHOW_TOPIC_IN_EDITOR_TOOLTIP = self.channelTooltip.isChecked()
		config.NOTIFY_ON_REPEATED_FAILED_RECONNECTIONS = self.notifyRepeated.isChecked()
		config.IRC_COLOR_IN_TOPICS = self.channelColors.isChecked()
		config.PLUGIN_PAUSE = self.plugPause.isChecked()
		config.PLUGIN_UNPAUSE = self.plugUnpause.isChecked()
		config.SHOW_TIPS_AT_START = self.showTips.isChecked()
		config.FLASH_SYSTRAY_CHANNEL = self.systrayChannel.isChecked()
		config.DISPLAY_IRC_ERRORS_IN_CURRENT_WINDOW = self.ircErrors.isChecked()
		config.ALLOW_TOPIC_EDIT = self.topicEditor.isChecked()
		config.SHOW_SCRIPTING_IN_WINDOWS_MENU = self.showConnScript.isChecked()
		config.SHOW_ALL_SERVER_ERRORS = self.ircAllErrors.isChecked()
		config.HIGHLIGHT_NICKS_IN_CHAT = self.highlightNick.isChecked()
		config.AUTOCOMPLETE_SERVERS = self.autocompleteServers.isChecked()
		config.AUTOMATICALLY_REFRESH_CHANNEL_LIST = self.automaticList.isChecked()
		config.PREVENT_ILLEGAL_NICKNAMES = self.prevIllegal.isChecked()
		config.PREVENT_ILLEGAL_CHANNELS = self.prevChannel.isChecked()
		config.CHANNEL_MODE_CONTEXT_MENU = self.chanMode.isChecked()
		config.ENABLE_READ_WRITE_AND_APPEND_COMMANDS = self.enableReadWrite.isChecked()
		config.DISCONNECT_ON_SASL_FAIL = self.failSasl.isChecked()
		config.EXECUTE_GLOBAL_SCRIPT = self.executeGlobal.isChecked()
		config.SAVE_MAIN_WINDOW_LOCATION = self.saveLocation.isChecked()
		config.SHOW_CHANNEL_JOIN_MESSAGES = self.showJoin.isChecked()
		config.SHOW_CHANNEL_PART_MESSAGES = self.showPart.isChecked()
		config.SHOW_CHANNEL_QUIT_MESSAGES = self.showQuit.isChecked()
		config.SHOW_CHANNEL_MODE_CHANGE_MESSAGES = self.showModes.isChecked()
		config.SHOW_CHANNEL_NICK_MESSAGES = self.showNicks.isChecked()
		config.SHOW_CHANNEL_TOPIC_MESSAGES = self.showTopic.isChecked()
		config.EXECUTE_CHANNEL_SCRIPTS = self.exeChannel.isChecked()
		config.SUBWINDOW_SNAP_DISTANCE = self.SUBWINDOW_SNAP_DISTANCE
		config.SUBWINDOW_SNAPPING = self.snapWindows.isChecked()
		config.COMMAND_ERROR_PROTECTION = self.badCommands.isChecked()
		config.SUBWINDOW_BACKGROUND = self.SUBWINDOW_BACKGROUND
		config.SHOW_COLORS_IN_USERLISTS = self.colorUserlists.isChecked()
		config.AUTOMATICALLY_RERENDER_CHAT = self.autoRerender.isChecked()
		config.WINDOWBAR_SORT = self.WINDOWBAR_SORT
		config.USE_STYLE_COLOR_FOR_SELF_IN_USERLISTS = self.styleSelf.isChecked()
		config.UNDERLINE_SELF_IN_USERLISTS = self.underlineSelf.isChecked()
		config.MINIMUM_NICK_LENGTH_FOR_HIGHLIGHTING = self.MINIMUM_NICK_LENGTH_FOR_HIGHLIGHTING
		config.PLUGIN_NAK = self.plugNak.isChecked()
		config.PLUGIN_ACK = self.plugAck.isChecked()
		config.NOTIFY_ON_CTCP_REQUESTS = self.notifyCTCP.isChecked()
		config.SHOW_CHANNEL_LIST_ON_CONNECT = self.showList.isChecked()
		config.ALWAYS_USE_SERVER_PROFILES = self.useProfiles.isChecked()
		config.HIGHLIGHT_WORDS_IN_CHAT = self.highlightWords.isChecked()
		config.BOLD_HIGHLIGHTED_WORDS = self.highlightBold.isChecked()
		config.ITALIC_HIGHLIGHTED_WORDS = self.highlightItalic.isChecked()
		config.UNDERLINE_HIGHLIGHTED_WORDS = self.highlightUnderline.isChecked()
		config.ALLOW_PRINT_TO_ALL_WINDOWS = self.allowMultiple.isChecked()
		config.TIMEOUT_CONNECTIONS = self.doConnectionTimeout.isChecked()
		config.CONNECTION_TIMEOUT = self.CONNECTION_TIMEOUT
		config.PRESERVE_SPACING_FOR_DISPLAY = self.presSpaces.isChecked()
		config.LOG_IGNORED_USERS = self.ignoreLog.isChecked()
		config.ALWAYS_USE_SASL_LOGINS = self.useSasl.isChecked()
		config.GET_BOTS_ON_CHANNEL_JOIN = self.autoBots.isChecked()
		config.SHOW_BOTS_IN_USERLISTS = self.styleBots.isChecked()
		config.CLICK_NICK_IN_CHAT_FOR_PRIVATE = self.dblNick.isChecked()
		config.UNDERLINE_MENTION = self.undMention.isChecked()
		config.SHOW_AWAY_NICKNAME_IN_ITALICS = self.showNickItalics.isChecked()
		config.SHOW_AWAY_MESSAGE_IN_NICK_DISPLAY_TOOLTIP = self.showAwayTooltip.isChecked()
		config.SHOW_TIMESTAMPS_IN_UTC = self.timestampUTC.isChecked()
		config.LIMIT_LOG_VIEW = self.logViewSize.isChecked()
		config.MAX_LOG_DISPLAY_SIZE = self.MAX_LOG_DISPLAY_SIZE
		config.SCAN_FOR_LARGE_LOGS = self.scanLogs.isChecked()
		config.SHOW_CHANNEL_MODES = self.channelModes.isChecked()
		config.WINDOWS_MENU_WINDOW_SHORTCUTS = self.showWinShortcuts.isChecked()
		config.WINDOWS_MENU_MANAGEMENT_SHORTCUTS = self.showWinManShort.isChecked()
		config.DISPLAY_WINDOW_INFORMATION_IN_STATUSBAR = self.statusInfo.isChecked()
		config.SHOW_STATUS_IN_USERLIST_MENU = self.statusMenus.isChecked()
		config.SHOW_FILE_EDITING_IN_TOOLS = self.showFileEdit.isChecked()
		config.SHOW_RESTART_IN_SETTINGS_MENU = self.showRestart.isChecked()
		config.SHOW_AWAY_IN_WINDOWS_MENU = self.showAwayControls.isChecked()
		config.SHOW_JOIN_AND_NICK_IN_WINDOWS_MENU = self.showJoinNick.isChecked()
		config.SHOW_FULL_USER_IN_CTCP_REPLY = self.showFullUser.isChecked()
		config.APPLICATION_SHORTCUTS = self.appShortcuts.isChecked()
		config.ASK_BEFORE_MULTIPLE_CONNECTIONS = self.connectMultiple.isChecked()
		config.SHOW_NICK_IN_SYSTRAY_MENU = self.stmNick.isChecked()
		config.SHOW_JOIN_IN_SYSTRAY_MENU = self.stmJoin.isChecked()
		config.SHOW_AWAY_IN_SYSTRAY_MENU = self.stmAway.isChecked()
		config.SHOW_AWAY_MESSAGE_IN_NICK_TOOLTIP = self.showAwayUserlistTooltip.isChecked()
		config.CHANGE_CHANNEL_MODE_FROM_MODE_MENU = self.changeChanMode.isChecked()
		config.SHOW_USERMODE_DISPLAY = self.showUsermodes.isChecked()
		config.USE_KEEPALIVE_HEARTBEAT = self.useHeartbeat.isChecked()
		config.DO_NOT_RESPOND_TO_CTCP = self.noCTCP.isChecked()
		config.PLUGIN_CTCP = self.plugCtcp.isChecked()
		config.PLUGIN_INPUT = self.plugInput.isChecked()
		config.CASE_INSENSITIVE_LIST_SEARCH = self.ignoreCase.isChecked()
		config.MARK_END_OF_LOADED_LOG = self.markLog.isChecked()
		config.AUTOCOMPLETE_ALL_NICKNAMES = self.autocompleteAllVis.isChecked()
		config.INCLUDE_SELF_IN_AUTOCOMPLETE = self.autocompleteMe.isChecked()
		config.ONLY_SET_KERNING_TO_CHAT = self.kernChat.isChecked()
		config.PLAINTEXT_COLOR_STATUS_SYMBOL = self.showPlaintextColors.isChecked()
		config.SPACE_USERLIST_NICKS = self.alignUnprivileged.isChecked()
		config.WINDOWBAR_ITALICS_ACTIVE_WINDOW = self.windowBarItalix.isChecked()
		config.QUERY_CHECKS_FOR_ONLINE_STATUS = self.queryCheck.isChecked()
		config.ACCELERATE_SERVER_FETCH = self.accelFetch.isChecked()
		config.ACCELERATE_SERVER_FETCH_TRIGGER = self.ACCELERATE_SERVER_FETCH_TRIGGER
		config.SORT_PLUGINS = self.sortPlugins.isChecked()

		if self.ULIST_OP_COLOR != config.ULIST_OP_COLOR: config.ULIST_OP_COLOR = self.ULIST_OP_COLOR
		if self.ULIST_VOICE_COLOR != config.ULIST_VOICE_COLOR: config.ULIST_VOICE_COLOR = self.ULIST_VOICE_COLOR
		if self.ULIST_OWNER_COLOR != config.ULIST_OWNER_COLOR: config.ULIST_OWNER_COLOR = self.ULIST_OWNER_COLOR
		if self.ULIST_ADMIN_COLOR != config.ULIST_ADMIN_COLOR: config.ULIST_ADMIN_COLOR = self.ULIST_ADMIN_COLOR
		if self.ULIST_HALFOP_COLOR != config.ULIST_HALFOP_COLOR: config.ULIST_HALFOP_COLOR = self.ULIST_HALFOP_COLOR
		if self.ULIST_PROTECTED_COLOR != config.ULIST_PROTECTED_COLOR: config.ULIST_PROTECTED_COLOR = self.ULIST_PROTECTED_COLOR
		
		if config.DECODING_TYPE!=self.DECODING_TYPE:
			changed_main_codec = True
		else:
			changed_main_codec = False

		if config.FALLBACK_DECODING_TYPE!=self.FALLBACK_DECODING_TYPE:
			changed_fallback_codec = True
		else:
			changed_fallback_codec = False

		if changed_main_codec or changed_fallback_codec:
			disconnect_all_servers = True
		else:
			disconnect_all_servers = False

		config.DECODING_TYPE = self.DECODING_TYPE
		config.FALLBACK_DECODING_TYPE = self.FALLBACK_DECODING_TYPE

		if self.rerender_subwindows:
			self.parent.toggleBackground()

		if self.BAD_NICKNAME_FALLBACK!=config.BAD_NICKNAME_FALLBACK:
			config.BAD_NICKNAME_FALLBACK = self.BAD_NICKNAME_FALLBACK

		if self.REFRESH_CHANNEL_LIST!=config.REFRESH_CHANNEL_LIST:
			config.REFRESH_CHANNEL_LIST = self.REFRESH_CHANNEL_LIST

		if self.MDI_BACKGROUND_IMAGE_STYLE!=config.MDI_BACKGROUND_IMAGE_STYLE:
			config.MDI_BACKGROUND_IMAGE_STYLE = self.MDI_BACKGROUND_IMAGE_STYLE

		if self.CUSTOM_MDI_BACKGROUND!=config.CUSTOM_MDI_BACKGROUND:
			config.CUSTOM_MDI_BACKGROUND = self.CUSTOM_MDI_BACKGROUND

		if self.rerender_mdi: self.parent.MDI.viewport().update()

		if self.USERLIST_WIDTH_IN_CHARACTERS!=config.USERLIST_WIDTH_IN_CHARACTERS:
			config.USERLIST_WIDTH_IN_CHARACTERS = self.USERLIST_WIDTH_IN_CHARACTERS

		save_userlists = False
		if self.saveWidth.isChecked() and config.LOAD_AND_SAVE_USERLIST_WIDTH==False:
			save_userlists = True

		config.LOAD_AND_SAVE_USERLIST_WIDTH = self.saveWidth.isChecked()

		if config.LOAD_AND_SAVE_USERLIST_WIDTH: self.saveWidth.setChecked(True)

		if self.SET_SUBWINDOW_ORDER.casefold()=='creation':
			self.parent.MDI.setActivationOrder(QMdiArea.CreationOrder)
		elif self.SET_SUBWINDOW_ORDER.casefold()=='stacking':
			self.parent.MDI.setActivationOrder(QMdiArea.StackingOrder)
		elif self.SET_SUBWINDOW_ORDER.casefold()=='activation':
			self.parent.MDI.setActivationOrder(QMdiArea.ActivationHistoryOrder)
		else:
			self.parent.MDI.setActivationOrder(QMdiArea.CreationOrder)
		config.SET_SUBWINDOW_ORDER = self.SET_SUBWINDOW_ORDER

		if self.fullScreen.isChecked():
			if not config.SHOW_FULL_SCREEN:
				config.SHOW_FULL_SCREEN = True
				if not self.parent.fullscreen:
					self.parent.showFullScreen()
		else:
			if config.SHOW_FULL_SCREEN:
				config.SHOW_FULL_SCREEN = False
				if not self.parent.fullscreen:
					self.parent.showNormal()
		
		if config.MINIMIZE_TO_SYSTRAY==True:
			if not self.minSystray.isChecked():
				if self.parent.is_hidden:
					self.parent.toggleHide()
					self.parent.showNormal()
		config.MINIMIZE_TO_SYSTRAY = self.minSystray.isChecked()

		if not self.enableHistory.isChecked():
			if config.ENABLE_COMMAND_INPUT_HISTORY:
				self.parent.clearCommandHistory()

		config.ENABLE_COMMAND_INPUT_HISTORY = self.enableHistory.isChecked()

		if config.FLASH_SYSTRAY_SPEED!=self.flash:
			config.FLASH_SYSTRAY_SPEED = self.flash

		if self.autoAway.isChecked()!= config.USE_AUTOAWAY:
			self.parent.resetAllAutoawayTimers()

		config.USE_AUTOAWAY = self.autoAway.isChecked()

		if self.awayInterval!=config.AUTOAWAY_TIME:
			config.AUTOAWAY_TIME = self.awayInterval
			self.parent.resetAllAutoawayTimers()

		if config.DO_NOT_SHOW_APPLICATION_NAME_IN_TITLE:
			self.parent.setWindowTitle(' ')
		else:
			self.parent.setWindowTitle(APPLICATION_NAME)

		if self.alwaysOnTop.isChecked():
			if not config.ALWAYS_ON_TOP:
				config.ALWAYS_ON_TOP = True
				if not self.parent.ontop:
					self.parent.setWindowFlags(self.parent.windowFlags() | Qt.WindowStaysOnTopHint)
					if not self.parent.is_hidden:
						self.parent.show()
					if self.parent.hotkey_manager!=None: self.parent.hotkey_manager.toggleTop()
					if self.parent.ignore_manager!=None: self.parent.ignore_manager.toggleTop()
					if self.parent.plugin_manager!=None: self.parent.plugin_manager.toggleTop()
		else:
			if config.ALWAYS_ON_TOP:
				config.ALWAYS_ON_TOP = False
				if not self.parent.ontop:
					self.parent.setWindowFlags(self.parent.windowFlags() & ~Qt.WindowStaysOnTopHint)
					if not self.parent.is_hidden:
						self.parent.show()
					if self.parent.hotkey_manager!=None: self.parent.hotkey_manager.toggleTop()
					if self.parent.ignore_manager!=None: self.parent.ignore_manager.toggleTop()
					if self.parent.plugin_manager!=None: self.parent.plugin_manager.toggleTop()

		if self.interval!=config.LOG_SAVE_INTERVAL:
			config.LOG_SAVE_INTERVAL = self.interval
			self.parent.updateInterval()

		if self.do_history_delete:
			user.HISTORY = []

		if self.do_sasl_delete:
			user.SASL = {}

		if self.do_script_delete:
			user.COMMANDS = {} 

		if self.do_color_delete:
			config.USER_COLORS = {}

		if self.do_filter_delete:
			config.CHANNEL_FILTERS = {}

		if self.do_profile_delete:
			user.PROFILES = {}

		if self.do_width_delete:
			config.LOAD_AND_SAVE_USERLIST_WIDTH = {}
			save_userlists = False

		if self.do_last_delete:
			user.LAST_HOST = ''
			user.LAST_PORT = '6667'
			user.LAST_SSL = False
			user.LAST_RECONNECT = True
			user.LAST_PASSWORD = ''

		if self.user_changed:
			user.NICKNAME = self.nick.text()
			user.ALTERNATE = self.alternative.text()
			user.USERNAME = self.username.text()
			user.REALNAME = self.realname.text()
			user.USERINFO = self.userinfo.text().strip()
			user.FINGER = self.finger.text().strip()

		if self.save_user: user.save_user(user.USER_FILE)

		if hasattr(self,"resetTime"):
			if self.resetTime.isChecked():
				self.rerender = True
				self.do_timestamp = True
				config.TIMESTAMP_24_HOUR = True
				config.TIMESTAMP_SHOW_SECONDS = True

		if self.do_timestamp:
			if config.TIMESTAMP_24_HOUR:
				ts = '%H:%M'
			else:
				ts = '%I:%M'
			if config.TIMESTAMP_SHOW_SECONDS: ts = ts + ':%S'

			config.TIMESTAMP_FORMAT = ts

		if self.newfont!=None:
			config.APPLICATION_FONT = self.newfont.toString()
			if not config.ONLY_SET_KERNING_TO_CHAT:
				self.newfont.setLetterSpacing(QFont.AbsoluteSpacing, convert_percent_to_font_kern_setting(config.FONT_KERNING))
			else:
				self.newfont.setLetterSpacing(QFont.AbsoluteSpacing, convert_percent_to_font_kern_setting(100))
			self.setFont(self.newfont)
			self.parent.app.setFont(self.newfont)
			self.parent.setFont(self.newfont)
			self.parent.setAllFont(self.newfont)
		else:
			if self.default_font:
				config.APPLICATION_FONT = None
				fid = QFontDatabase.addApplicationFont(BUNDLED_FONT)
				for f in OTHER_BUNDLED_FONTS:
					QFontDatabase.addApplicationFont(f)
				_fontstr = QFontDatabase.applicationFontFamilies(fid)[0]
				font = QFont(_fontstr,BUNDLED_FONT_SIZE)
				if not config.ONLY_SET_KERNING_TO_CHAT:
					font.setLetterSpacing(QFont.AbsoluteSpacing, convert_percent_to_font_kern_setting(config.FONT_KERNING))
				else:
					font.setLetterSpacing(QFont.AbsoluteSpacing, convert_percent_to_font_kern_setting(100))
				self.setFont(font)
				self.parent.app.setFont(font)
				self.parent.setAllFont(font)

		if self.FONT_KERNING!=config.FONT_KERNING:
			config.FONT_KERNING = self.FONT_KERNING
			font = self.parent.app.font()
			if not config.ONLY_SET_KERNING_TO_CHAT:
				font.setLetterSpacing(QFont.AbsoluteSpacing, convert_percent_to_font_kern_setting(config.FONT_KERNING))
			else:
				font.setLetterSpacing(QFont.AbsoluteSpacing, convert_percent_to_font_kern_setting(100))
			self.setFont(font)
			self.parent.app.setFont(font)
			self.parent.setAllFont(font)

		# Set the font height for rendering
		f = self.parent.app.font()
		fm = QFontMetrics(f)
		config.FONT_HEIGHT = fm.height()

		update_cursors = False
		if self.INPUT_CURSOR_WIDTH!=config.INPUT_CURSOR_WIDTH:
			config.INPUT_CURSOR_WIDTH = self.INPUT_CURSOR_WIDTH
			update_cursors = True

		update_blink = False
		if self.CURSOR_BLINK_RATE!=config.CURSOR_BLINK_RATE:
			config.CURSOR_BLINK_RATE = self.CURSOR_BLINK_RATE
			update_blink = True

		# Save new settings to the config file
		config.save_settings(config.CONFIG_FILE)

		# Only do the app update if we're not restarting
		if restarting==False:

			# Refresh the erroneous nickname
			irc.new_error_nickname()

			# Refresh incoming decoding codecs
			if self.encoding_changed: irc.refresh_encoding()

			self.parent.buildSettingsMenu()
			self.parent.buildWindowsMenu()

			if self.do_style: self.parent.app.setStyle(self.qt_style)

			if self.do_spellcheck: self.parent.setAllLanguage(config.DEFAULT_SPELLCHECK_LANGUAGE)

			if self.do_systray:
				if config.SHOW_SYSTRAY_ICON:
					self.parent.tray.setVisible(True)
					self.parent.tray.show()
					self.parent.buildSystrayMenu()
				else:
					self.parent.tray.setVisible(False)
					self.parent.tray.hide()

			if self.windowbar_change:
				self.parent.buildMenu()
				self.parent.initWindowbar()

			if self.swapUserlists: self.parent.swapAllUserlists()
			if self.toggleUserlist: self.parent.toggleAllUserlists()
			if self.do_spellcheck: self.parent.toggleSpellcheck()
			if self.do_input_menu:
				self.parent.toggleInputMenu()
				self.parent.rebuildAllInputMenus()
			if self.do_rubberband: self.parent.toggleRubberbanding()
			if self.do_scrollbar: self.parent.toggleScrollbar()
			if update_cursors: self.parent.toggleCursorWidth()
			if self.userinfo_changed: self.parent.toggleUserinfo()
			if update_blink: self.parent.setCursorBlink()
			if self.do_server_nicks: self.parent.toggleServNickDisplay()
			if self.do_status_bars: self.parent.updateStatusBar()
			if self.do_list_refresh: self.parent.toggleRefreshButton()
			if self.do_serv_toolbar: self.parent.toggleServerToolbar()
			if self.refreshTopics or self.refreshTitles: self.parent.refreshAllTopic()
			if self.rerender: self.parent.reRenderAll()
			if self.rerenderUsers:
				self.parent.rerenderUserlists()
				self.parent.refreshAllNicknameDisplays()
			if self.rerenderStyle: self.parent.reApplyStyle()
			if save_userlists: self.parent.saveAllUserlistWidths()
			if self.do_timestamp:
				self.parent.refreshAllInfoMenus()
				self.parent.buildWindowsMenu()

			if self.do_topic:
				if config.SHOW_CHANNEL_TOPIC:
					self.parent.showAllTopic()
				else:
					self.parent.hideAllTopic()
				
			if self.rerenderNick:
				self.parent.rerenderAllNickDisplays()
				self.parent.toggleNickDisplay()
				if not self.rerenderUsers: self.parent.rerenderUserlists()

			if self.do_scripting:
				if not config.ENABLE_SCRIPTING_ENGINE:
					for window in self.parent.getAllEditorWindows():
						if hasattr(window,"widget"):
							c = window.widget()
							if not c.python:
								c.force_close = True
								c.close()

					for w in self.parent.getAllServerWindows():
						c = w.widget()
						c.script_button.hide()
				else:
					for w in self.parent.getAllServerWindows():
						c = w.widget()
						c.script_button.show()

			if not config.ENABLE_HOTKEYS:
				if self.parent.hotkey_manager!=None:
					self.parent.hotkey_manager.close()

			if not config.ENABLE_IGNORE:
				if self.parent.ignore_manager!=None:
					self.parent.ignore_manager.close()

			if not config.ENABLE_PLUGINS:
				if self.parent.plugin_manager!=None:
					self.parent.plugin_manager.close()

				for window in self.parent.getAllEditorWindows():
					if hasattr(window,"widget"):
						c = window.widget()
						if c.python:
							c.force_close=True
							c.close()

			if not config.ENABLE_PLUGIN_EDITOR:
				for window in self.parent.getAllEditorWindows():
					if hasattr(window,"widget"):
						c = window.widget()
						if c.python:
							c.force_close=True
							c.close()
				if self.parent.plugin_manager!=None:
					self.parent.plugin_manager.menuNew.setVisible(False)
			else:
				if self.parent.plugin_manager!=None:
					self.parent.plugin_manager.menuNew.setVisible(True)

			if reset_built_in: commands.clearTemporaryAliases()
			
			commands.build_help_and_autocomplete()

			# Refresh editor windows with any changes to syntax highlighting
			if self.syntax_did_change:
				for window in self.parent.getAllEditorWindows():
					if hasattr(window,"widget"):
						c = window.widget()
						if hasattr(c,"refreshHighlighter"):
							c.refreshHighlighter()

			irc.reset_environment()
			irc.toggleHeartbeat()

			if not config.APPLICATION_SHORTCUTS:
				self.parent.style_shortcut.setEnabled(False)
				self.parent.hotkey_shortcut.setEnabled(False)
				self.parent.ignore_shortcut.setEnabled(False)
				self.parent.new_connection_shortcut.setEnabled(False)
				self.parent.log_manager_shortcut.setEnabled(False)
			else:
				self.parent.new_connection_shortcut.setEnabled(True)
				self.parent.log_manager_shortcut.setEnabled(True)
				if config.ENABLE_STYLE_EDITOR:
					self.parent.style_shortcut.setEnabled(True)
				else:
					self.parent.style_shortcut.setEnabled(False)

				if config.ENABLE_HOTKEYS:
					self.parent.hotkey_shortcut.setEnabled(True)
				else:
					self.parent.hotkey_shortcut.setEnabled(False)

				if config.ENABLE_IGNORE:
					self.parent.ignore_shortcut.setEnabled(True)
				else:
					self.parent.ignore_shortcut.setEnabled(False)

			w = self.parent.MDI.activeSubWindow()
			self.parent.merk_subWindowActivated(w)

			self.parent.MDI.setActiveSubWindow(current_open_window)
			self.parent.merk_subWindowActivated(current_open_window)

			QApplication.restoreOverrideCursor()

			if disconnect_all_servers and len(self.parent.getAllServerWindows())>0:
				if changed_main_codec:
					msg = QMessageBox()
					msg.setIconPixmap(QPixmap(SERVER_ICON))
					msg.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
					msg.setText("You have changed the main decoding codec, and need to disconnect from all servers.")
					msg.setWindowTitle("Disconnect")
					msg.setStandardButtons(QMessageBox.Ok)
					msg.exec_()
					self.parent.disconnectAll()
				else:
					msgBox = QMessageBox()
					msgBox.setIconPixmap(QPixmap(SERVER_ICON))
					msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
					msgBox.setText("You have changed the fallback decoding codec, and should disconnect from all servers. Disconnect from all servers?")
					msgBox.setWindowTitle("Disconnect")

					default_button = msgBox.addButton(f" Disconnect from all servers ", QMessageBox.AcceptRole)
					msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
					msgBox.setDefaultButton(default_button)

					f = default_button.font()
					f.setBold(True)
					default_button.setFont(f)

					rval = msgBox.exec()
					if rval == QMessageBox.RejectRole:
						disconnect_all_servers = False

					if disconnect_all_servers: self.parent.disconnectAll()

		QApplication.restoreOverrideCursor()

		# Close the dialog
		self.close()
