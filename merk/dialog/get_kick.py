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

from ..resources import *
from .. import config

import emoji
import fnmatch

class EmojiAutocomplete(QPlainTextEdit):

	enter=pyqtSignal()

	def __init__(self, *args):
		QPlainTextEdit.__init__(self, *args)

		self.parent = args[0]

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

	def keyPressEvent(self,event):

		# BUGFIX: the user can "drag" the view "down"
		# with the mouse; this resets the widget to
		# "normal" every time the user presses a key
		# Man, I wish Qt had a rich-text-enabled QLineEdit :-(
		sb = self.verticalScrollBar()
		sb.setValue(sb.minimum())
		self.ensureCursorVisible()

		if event.key() == Qt.Key_Tab:

			if not config.ENABLE_EMOJI_SHORTCODES and not config.ENABLE_ASCIIMOJI_SHORTCODES:
				pass
			elif not self.parent.autocomplete.isChecked():
				pass
			else:

				cursor = self.textCursor()

				if self.toPlainText().strip()=='': return

				if config.ENABLE_EMOJI_SHORTCODES:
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
								return

				if config.ENABLE_ASCIIMOJI_SHORTCODES:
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

	@staticmethod
	def get_kick_information(parent=None,user=None,ktype=None):
		dialog = Dialog(parent,user,ktype)
		r = dialog.exec_()

		if r == QDialog.Rejected:
			return False
		elif r == QDialog.Accepted:
			return dialog.return_info()
		return False

		self.close()

	def return_info(self):

		retval = self.kick.text()
		if len(retval.strip())==0: retval = True

		return retval

	def __init__(self,parent=None,user=None,ktype=None):
		super(Dialog,self).__init__(parent)

		self.parent = parent
		self.user = user
		self.ktype = ktype

		if ktype==KICK_DIALOG_TYPE:
			self.setWindowTitle(f"Kick {user} from {self.parent.name}")
		elif ktype==KICKBAN_DIALOG_TYPE:
			self.setWindowTitle(f"Kick and Ban {user} from {self.parent.name}")
		self.setWindowIcon(QIcon(GO_AWAY_ICON))

		kickLayout = QHBoxLayout()
		self.kickLabel = QLabel("<b>Message:</b>")

		self.kick = EmojiAutocomplete(self)

		fm = self.kick.fontMetrics()
		self.kick.setFixedHeight(fm.height()+10)
		self.kick.setWordWrapMode(QTextOption.NoWrap)
		self.kick.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
		self.kick.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

		if hasattr(self.parent,"client"):
			if self.parent.client.kicklen>0:
				self.kick.setLimit(self.parent.client.kicklen)

		kickLayout.addWidget(self.kickLabel)
		kickLayout.addStretch()
		kickLayout.addWidget(self.kick)

		self.autocomplete = QCheckBox("Autocomplete shortcodes",self)
		self.autocomplete.setChecked(True)

		if not config.ENABLE_EMOJI_SHORTCODES and not config.ENABLE_ASCIIMOJI_SHORTCODES:
			self.autocomplete.setEnabled(False)

		if not config.ENABLE_EMOJI_SHORTCODES:
			self.autocomplete.setChecked(False)
			self.autocomplete.setVisible(False)

		# Buttons
		buttons = QDialogButtonBox(self)
		buttons.setStandardButtons(QDialogButtonBox.Cancel|QDialogButtonBox.Ok)

		ok_button = buttons.button(QDialogButtonBox.Ok)

		if ktype==KICK_DIALOG_TYPE:
			ok_button.setText(f" Kick {user} from {self.parent.name} ")
		elif ktype==KICKBAN_DIALOG_TYPE:
			ok_button.setText(f" Kick and ban {user} from {self.parent.name} ")

		font = ok_button.font()
		font.setBold(True)
		ok_button.setFont(font)

		cancel_button = buttons.button(QDialogButtonBox.Cancel)

		cancel_button.setText(f" Cancel ")

		buttons.accepted.connect(self.accept)
		buttons.rejected.connect(self.reject)

		self.kick.enter.connect(self.accept)

		kickInfoBox = QGroupBox("",self)
		kickInfoBox.setLayout(kickLayout)

		finalLayout = QVBoxLayout()
		finalLayout.addWidget(kickInfoBox)
		finalLayout.addWidget(self.autocomplete)
		finalLayout.addWidget(buttons)

		self.setWindowFlags(self.windowFlags()
					^ QtCore.Qt.WindowContextHelpButtonHint)

		self.setLayout(finalLayout)

		self.setFixedSize(finalLayout.sizeHint())

		self.kick.setFocus()