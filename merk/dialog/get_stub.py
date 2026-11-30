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

class Dialog(QDialog):

	@staticmethod
	def get_stub_information(parent=None):
		dialog = Dialog(parent)
		r = dialog.exec_()
		if r:
			return dialog.return_info()
		return None

		self.close()

	def return_info(self):

		plugin_name = self.plug.text()
		author = self.author.text()
		version = self.version.text()
		website = self.website.text()

		if '"' in plugin_name: plugin_name = plugin_name.replace('"','\\"')
		if '"' in author: author = author.replace('"','\\"')
		if '"' in version: version = version.replace('"','\\"')
		if '"' in website: website = website.replace('"','\\"')

		retval = [self.name.text(),plugin_name,author,version,website]

		return retval

	def __init__(self,parent=None):
		super(Dialog,self).__init__(parent)

		self.parent = parent

		config.load_settings(config.CONFIG_FILE)

		self.setWindowTitle("Insert Plugin Stub")
		self.setWindowIcon(QIcon(PYTHON_ICON))

		self.nameLabel = QLabel("<b>Class Name:</b>")
		self.name = QClassnameEdit()

		fm = QFontMetrics(self.font())
		wwidth = fm.horizontalAdvance("AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA")
		self.name.setMinimumWidth(wwidth)
	
		self.plugName = QLabel("<b>Plugin Name:</b>")
		self.plug = QLineEdit()

		self.authName = QLabel("<b>Author:</b>")
		self.author = QLineEdit()

		self.verName = QLabel("<b>Version:</b>")
		self.version = QVersionEdit()

		self.webName = QLabel("<b>Website:</b>")
		self.website = QLineEdit()


		inputLayout = QFormLayout()
		inputLayout.addRow(self.nameLabel,self.name)
		inputLayout.addRow(self.plugName,self.plug)
		inputLayout.addRow(self.authName,self.author)
		inputLayout.addRow(self.verName,self.version)
		inputLayout.addRow(self.webName,self.website)

		# Buttons
		buttons = QDialogButtonBox(self)
		buttons.setStandardButtons(QDialogButtonBox.Cancel|QDialogButtonBox.Ok)
		buttons.accepted.connect(self.accept)
		buttons.rejected.connect(self.reject)

		chanInfoBox = QGroupBox("",self)
		chanInfoBox.setLayout(inputLayout)

		finalLayout = QVBoxLayout()
		finalLayout.addWidget(chanInfoBox)
		finalLayout.addWidget(buttons)

		self.setWindowFlags(self.windowFlags()
                    ^ QtCore.Qt.WindowContextHelpButtonHint)

		self.setLayout(finalLayout)

		self.setFixedSize(finalLayout.sizeHint())

		self.name.setFocus()
