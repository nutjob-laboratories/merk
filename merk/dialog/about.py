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

import platform
import twisted

from ..resources import *
from .. import widgets
from .. import config

class Dialog(QDialog):

	closed = pyqtSignal()

	def closeEvent(self, event):
		self.closed.emit()

	def doCoffee(self,event):
		try:
			QDesktopServices.openUrl(QUrl(f"{DONATION_LINK}"))
		except:
			pass

	def doGPL(self,event):
		try:
			QDesktopServices.openUrl(QUrl(f"{GPL_LINK}"))
		except:
			pass

	def doHomepage(self,event):
		try:
			QDesktopServices.openUrl(QUrl(f"{APPLICATION_WEB}"))
		except:
			pass

	def __init__(self,parent=None):
		super(Dialog,self).__init__(parent)

		self.parent = parent

		self.setWindowTitle(APPLICATION_NAME)
		self.setWindowIcon(QIcon(APPLICATION_MENU_ICON))

		BOLD_FONT = self.font()
		BOLD_FONT.setBold(True)

		self.tabs = QTabWidget()

		self.tabs.setFont(BOLD_FONT)

		# Set the point size of the tab fonts to
		# be slightly smaller than normal
		smaller_font = self.font()
		smaller_point_size = smaller_font.pointSize() - 2
		if smaller_point_size<config.MINIMUM_FONT_SIZE:
			smaller_point_size = config.MINIMUM_FONT_SIZE
		smaller_font.setPointSize(smaller_point_size)
		metrics = QFontMetrics(smaller_font)
		tab_height = metrics.height() + 4

		# Set the tab bar's style sheet to set the
		# smaller font size and center the tabs
		self.tabs.setStyleSheet(f"""
			QTabWidget::tab-bar {{
				alignment: center;
			}}

			QTabBar::tab {{
				font-size: {smaller_font.pointSize()}pt;
				padding: 0.2em 0.5em;
				min-height: {tab_height}px;
			}}
			""")

		self.about_tab = QWidget()
		self.tabs.addTab(self.about_tab, "About")

		self.patrons_tab = QWidget()
		self.tabs.addTab(self.patrons_tab, "Patrons")

		self.credits_tab = QWidget()
		self.tabs.addTab(self.credits_tab, "Credits")

		self.contributors_tab = QWidget()
		self.tabs.addTab(self.contributors_tab, "Contributors")

		logo = QLabel()
		pixmap = QPixmap(SPLASH_FULL_LOGO)
		logo.setPixmap(pixmap)
		logo.mousePressEvent = lambda event: self.doHomepage(event)
		logo.setMouseTracking(True)
		logo.setCursor(Qt.PointingHandCursor)

		logo_layout = QHBoxLayout()
		logo_layout.addStretch()
		logo_layout.addWidget(logo)
		logo_layout.addStretch()

		qt_logo = QLabel()
		pixmap = QPixmap(QT_ICON)
		qt_logo.setPixmap(pixmap)
		qt_logo.setAlignment(Qt.AlignCenter)

		python_logo = QLabel()
		pixmap = QPixmap(PYTHON_ICON)
		python_logo.setPixmap(pixmap)
		python_logo.setAlignment(Qt.AlignCenter)

		twisted_logo = QLabel()
		pixmap = QPixmap(TWISTED_BUTTON_ICON)
		twisted_logo.setPixmap(pixmap)
		twisted_logo.setAlignment(Qt.AlignCenter)

		coffee = QLabel()
		pixmap = QPixmap(COFFEE_LOGO)
		pixmap = pixmap.scaled(200, 57, Qt.KeepAspectRatio, Qt.SmoothTransformation)
		coffee.setPixmap(pixmap)
		coffee.setAlignment(Qt.AlignCenter)
		coffee.mousePressEvent = lambda event: self.doCoffee(event)
		coffee.setMouseTracking(True)
		coffee.setCursor(Qt.PointingHandCursor)
		coffee.setToolTip("Click to become a patron today!")

		icons_credit = QLabel(f"<small><b>Icons by <a href=\"https://material.io/resources/icons/\">Google</a>, <a href=\"https://github.com/elementary/icons/\">elementaryOS</a>, and <a href=\"https://github.com/madmaxms/iconpack-obsidian\">Obsidian</a></small></b>")
		icons_credit.setAlignment(Qt.AlignCenter)
		icons_credit.setOpenExternalLinks(True)

		font_credit = QLabel(f"<small><b>Default font by <a href=\"http://www.carrois.com/\">Carrois Apostrophe</a> (<a href=\"https://bboxtype.com/typefaces/FiraSans/\">Fira Mono</a>)</small></b>")
		font_credit.setAlignment(Qt.AlignCenter)
		font_credit.setOpenExternalLinks(True)

		spellcheck_credit = QLabel(f"<b><small><a href=\"https://github.com/barrust/pyspellchecker\">pyspellchecker</a> by <a href=\"mailto:barrust@gmail.com\">Tyler Barrus</small></a></b>")
		spellcheck_credit.setAlignment(Qt.AlignCenter)
		spellcheck_credit.setOpenExternalLinks(True)

		emoji_credit = QLabel(f"<b><small><a href=\"https://github.com/carpedm20/emoji\">emoji</a> by <a href=\"http://carpedm20.github.io/about/\">Taehoon Kim</a> and <a href=\"http://twitter.com/geowurster/\">Kevin Wurster</a></small></b>")
		emoji_credit.setAlignment(Qt.AlignCenter)
		emoji_credit.setOpenExternalLinks(True)

		asciimoji_credit = QLabel(f"<b><small><a href=\"https://github.com/jigglycrumb/ASCIImoji\">ASCIImoji</a> by <a href=\"https://jigglycrumb.space/\">jigglycrumb</a></small></b>")
		asciimoji_credit.setAlignment(Qt.AlignCenter)
		asciimoji_credit.setOpenExternalLinks(True)

		pike_credit = QLabel(f"<b><small><a href=\"https://github.com/pyarmory/pike\">pike</a> by <a href=\"https://github.com/jmvrbanac\">John Vrbanac</a> and <a href=\"https://github.com/tomschr\">Tom Schraitle</a></small></b>")
		pike_credit.setAlignment(Qt.AlignCenter)
		pike_credit.setOpenExternalLinks(True)

		qr_credit = QLabel(f"<b><small><a href=\"https://github.com/twisted/qt5reactor\">qt5reactor</a> by <a href=\"https://labs.twistedmatrix.com/\">Twisted Matrix Labs</a></small></b>")
		qr_credit.setAlignment(Qt.AlignCenter)
		qr_credit.setOpenExternalLinks(True)

		irc_credit = QLabel(f"<b><small>IRC was created by <a href=\"http://www.kumpu.org/\">Jarkko Oikarinen</a></small></b>")
		irc_credit.setAlignment(Qt.AlignCenter)
		irc_credit.setOpenExternalLinks(True)

		sound_credit = QLabel(f"<b><small><a href=\"https://maximilianfeix.github.io/plinkfx/\">Notification sound</a> by <a href=\"https://github.com/maximilianfeix\">maximilianfeix</a></small></b>")
		sound_credit.setAlignment(Qt.AlignCenter)
		sound_credit.setOpenExternalLinks(True)

		if is_running_from_pyinstaller():

			if not "Linux" in platform.system():
				upx_credit = QLabel(f"<b><small><a href=\"https://upx.github.io/\">UPX</a> by M. Oberhumer, L. Molnar & J. Reiser</small></b>")
				upx_credit.setAlignment(Qt.AlignCenter)
				upx_credit.setOpenExternalLinks(True)

			pi_credit = QLabel(f"<b><small><a href=\"https://pyinstaller.org/\">PyInstaller</a> by David Cortesi</small></b>")
			pi_credit.setAlignment(Qt.AlignCenter)
			pi_credit.setOpenExternalLinks(True)

		platform_credit = QLabel(f"<small><b>Running on {platform.system().strip()} {platform.release().strip()}</b></small>")
		platform_credit.setAlignment(Qt.AlignCenter)
		platform_credit.setOpenExternalLinks(True)

		# QT_VERSION_STR

		tv = str(twisted.version)
		tv = tv.replace('[','',1)
		tv = tv.replace(']','',1)
		tv = tv.strip()

		tv = tv.split(',')[1].strip()
		tv = tv.replace('version ','',1)

		pyCred = QVBoxLayout()
		pyCred.addWidget(python_logo)
		link = QLabel(f"<small><b><a href=\"https://python.org\">Python</a> {platform.python_version().strip()}</b></small>")
		link.setOpenExternalLinks(True)
		pyCred.addWidget(link)

		twCred = QVBoxLayout()
		twCred.addWidget(twisted_logo)
		link = QLabel("<small><b><a href=\"https://twistedmatrix.com/\">Twisted</a> " + tv +"</b></small>")
		link.setOpenExternalLinks(True)
		twCred.addWidget(link)

		qtCred = QVBoxLayout()
		qtCred.addWidget(qt_logo)
		link = QLabel(f"<center><small><b><a href=\"https://www.qt.io/\">Qt</a> {QT_VERSION_STR}</b></small></center>")
		link.setOpenExternalLinks(True)
		qtCred.addWidget(link)
		link = QLabel(f"<center><small><b><a href=\"https://www.riverbankcomputing.com/software/pyqt/\">PyQt</a> {PYQT_VERSION_STR}</b></small></center>")
		link.setOpenExternalLinks(True)
		qtCred.addWidget(link)

		logoBar = QHBoxLayout()
		logoBar.addStretch()
		logoBar.addLayout(pyCred)
		logoBar.addStretch()
		logoBar.addLayout(qtCred)
		logoBar.addStretch()
		logoBar.addLayout(twCred)
		logoBar.addStretch()

		creditsBox = QGroupBox()
		creditsBox.setAlignment(Qt.AlignHCenter)

		creditsLayout = QVBoxLayout()
		creditsLayout.addWidget(irc_credit)
		creditsLayout.addWidget(icons_credit)
		creditsLayout.addWidget(font_credit)
		creditsLayout.addWidget(sound_credit)
		creditsLayout.addWidget(spellcheck_credit)
		creditsLayout.addWidget(emoji_credit)
		creditsLayout.addWidget(asciimoji_credit)
		creditsLayout.addWidget(pike_credit)
		creditsLayout.addWidget(qr_credit)
		if is_running_from_pyinstaller():
			if not "Linux" in platform.system():
				creditsLayout.addWidget(upx_credit)
			creditsLayout.addWidget(pi_credit)
		creditsBox.setLayout(creditsLayout)

		okButton = QPushButton("Close")
		okButton.clicked.connect(self.close)

		app_version = QLabel(f"<big><b>Version {APPLICATION_VERSION}</b></big>")
		app_version.setAlignment(Qt.AlignCenter)
		app_repository = QLabel(f"<big><b><a href=\"{APPLICATION_SOURCE}\">GitHub</a> <a href=\"{CODEBERG_SOURCE}\">Codeberg</a> <a href=\"{MANSION_SOURCE}\">MansionNET</a></b></big>")
		app_repository.setAlignment(Qt.AlignCenter)
		app_repository.setOpenExternalLinks(True)
		app_repository.setToolTip("Source code repositories")
		app_latest = QLabel(f"<small><b><a href=\"{APPLICATION_DEVELOPMENT}\">Latest development builds</a></b></small>")
		app_latest.setAlignment(Qt.AlignCenter)
		app_latest.setOpenExternalLinks(True)
		app_license = QLabel(f"<b><a href=\"{GPL_LINK}\">GNU General Public License 3.0</a></b>")
		app_license.setAlignment(Qt.AlignCenter)
		app_license.setOpenExternalLinks(True)

		aboutLayout = QVBoxLayout()
		aboutLayout.addStretch()
		aboutLayout.addLayout(logo_layout)
		aboutLayout.addWidget(app_version)
		aboutLayout.addWidget(app_license)
		aboutLayout.addStretch()
		aboutLayout.addWidget(app_repository)
		aboutLayout.addWidget(app_latest)
		aboutLayout.addStretch()
		aboutLayout.addWidget(platform_credit)
		if is_running_from_pyinstaller():
			version = get_pyinstaller_version()
			if version != None:
				pyinstaller_w_version = QLabel(f"<center><small><b>Running with <a href=\"https://pyinstaller.org/\">PyInstaller</a> {version}</b></small></center>")
				pyinstaller_w_version.setOpenExternalLinks(True)
				aboutLayout.addWidget(pyinstaller_w_version)
			else:
				pyinstaller_no_version = QLabel("<center><small><b>Running with <a href=\"https://pyinstaller.org/\">PyInstaller</a></b></small></center>")
				pyinstaller_no_version.setOpenExternalLinks(True)
				aboutLayout.addWidget(pyinstaller_no_version)
		aboutLayout.addStretch()

		self.about_tab.setLayout(aboutLayout)

		credLayout = QVBoxLayout()
		credLayout.addStretch()
		credLayout.addLayout(logoBar)
		credLayout.addStretch()
		credLayout.addWidget(creditsBox)
		credLayout.addStretch()
		
		self.credits_tab.setLayout(credLayout)

		names = [
			"Ilmari Lauhakangas", "Boris", "Michael", "Jim Kost",
			"Terrence de Kat", "Nick Peters", "Ray Hatfield",
			"Brian", "Harry Oxnard", "Nancy Hetrick", "Nancy Golumbia",
			"photoplasia", "Necrosand", "Allison L Perrine", "cipher",
			"robotmachine", "Michael Clemens", "phil", "Harry Oxnard",
			"Tommy Olsen", "Vincent", "Wayne Windsor", "Drew Diller",
			"dustmachine", "Toni Dewees", "fox",
		]

		names.sort(key=str.casefold)

		def names_to_html(names):
			return ", ".join(
				f'<span style="font-weight: bold;"><small>{name}</small></span>'
				for name in names
			)

		patron_list = QLabel()
		patron_list.setTextFormat(Qt.RichText)
		patron_list.setWordWrap(True)
		patron_list.setAlignment(Qt.AlignHCenter)
		patron_list.setText(names_to_html(names))

		pdesc = f"""<small><i>Your donations make <b>{APPLICATION_NAME}</b> possible!</i></small>"""

		patron_desc = QLabel()
		patron_desc.setTextFormat(Qt.RichText)
		patron_desc.setWordWrap(True)
		patron_desc.setAlignment(Qt.AlignHCenter)
		patron_desc.setText(pdesc)

		patListLayout = QHBoxLayout()
		patListLayout.addWidget(patron_list)

		cdesc = f"""<small><i>Click below to donate to <b>{APPLICATION_NAME}</b>!</i></small>"""

		coffee_desc = QLabel()
		coffee_desc.setTextFormat(Qt.RichText)
		coffee_desc.setWordWrap(True)
		coffee_desc.setAlignment(Qt.AlignHCenter)
		coffee_desc.setText(cdesc)

		coffeeLayout = QHBoxLayout()
		coffeeLayout.addStretch()
		coffeeLayout.addWidget(coffee)
		coffeeLayout.addStretch()

		patronLayout = QVBoxLayout()
		patronLayout.addStretch()
		patronLayout.addWidget(coffee_desc)
		patronLayout.addLayout(coffeeLayout)
		patronLayout.addWidget(patron_desc)
		patronLayout.addStretch()
		patronLayout.addLayout(patListLayout)
		patronLayout.addStretch()

		self.patrons_tab.setLayout(patronLayout)

		contributors = QLabel(f"""
			<b>Created and written by<br>
			<big><a href=\"{FOUNDER_LINK}\">Dan Hetrick</a><br>
			<a href=\"{NUTJOB_LINK}\">Nutjob Laboratories</a><br><br>

			</big>Other contributions by<br><big>
			<a href=\"https://github.com/robotmachine\">Brian Carter</a><br>
			<a href=\"https://github.com/BreadcrumbPattie\">Stefan Petrovic</a><br>
			<a href=\"https://github.com/GlobeDotters\">Ivan \"Avatar\" Todorov</a><br>
			<a href=\"https://github.com/CybeardSec\">Brian \"Cybeardsec\" Olliff</a><br><br>

			</big>Other support from<big><br>
			<a href=\"https://inthemansion.com/\">MansionNET IRC Network</a><br>
			<a href=\"https://vulpinelinux.org\">Vulpine Linux</a>
			</big></b>""")
		contributors.setAlignment(Qt.AlignCenter)
		contributors.setOpenExternalLinks(True)

		conLayout = QVBoxLayout()
		conLayout.addStretch()
		conLayout.addWidget(contributors)
		conLayout.addStretch()
		self.contributors_tab.setLayout(conLayout)

		finalLayout = QVBoxLayout()
		finalLayout.addWidget(self.tabs)
		finalLayout.addWidget(okButton)

		self.setWindowFlags(self.windowFlags()
					^ QtCore.Qt.WindowContextHelpButtonHint)

		self.setLayout(finalLayout)

		self.setFixedSize(finalLayout.sizeHint())
