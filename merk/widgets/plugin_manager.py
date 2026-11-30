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
from .. import commands
from .. import config
from .. import plugins

import emoji

import uuid
import operator
import shutil
from pathlib import Path
import zipfile
from datetime import datetime,timezone

class Window(QMainWindow):

	def do_export(self,item):
		if hasattr(item,"dummy"):
			if item.dummy: return
		else:
			return

		added_icon = None

		options = QFileDialog.Options()
		options |= QFileDialog.DontUseNativeDialog
		fileName, _ = QFileDialog.getSaveFileName(self,f"Export {item.NAME} {item.VERSION}",str(Path.home()),f"ZIP Files (*.zip);;All Files (*)", options=options)
		if fileName:

			if item.icon==None:
				msgBox = QMessageBox()
				msgBox.setIconPixmap(QPixmap(PLUGIN_ICON))
				msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
				msgBox.setText("Plugin does not have an icon. Do you want to add one?")
				msgBox.setWindowTitle("Add icon")

				default_button = msgBox.addButton(f" Add icon to plugin ", QMessageBox.AcceptRole)
				cancel_button = msgBox.addButton(" No icon ", QMessageBox.RejectRole)
				msgBox.setDefaultButton(cancel_button)

				f = cancel_button.font()
				f.setBold(True)
				default_button.setFont(f)

				rval = msgBox.exec()
				if rval == QMessageBox.RejectRole:
					pass
				else:
					options = QFileDialog.Options()
					options |= QFileDialog.DontUseNativeDialog
					ifileName, _ = QFileDialog.getOpenFileName(self,"Plugin Icon", str(Path.home()), f"48x48 PNG (*.png);;All Files (*)", options=options)
					if ifileName:
						efl = len("png")+1
						if ifileName[-efl:].lower()!=f".png": ifileName = ifileName+f".png"
						
						name_without_extension, extension = os.path.splitext(item.filename)
						imported_file = name_without_extension+".png"
						imported_file = os.path.join(plugins.PLUGIN_DIRECTORY, imported_file)
						added_icon = imported_file

						shutil.copy(ifileName, imported_file)

			README = DEFAULT_PLUGIN_README
			README = README.replace(PLUGIN_NAME_TEMPLATE_TAG,item.NAME)
			README = README.replace(PLUGIN_VERSION_TEMPLATE_TAG,item.VERSION)
			README = README.replace(PLUGIN_AUTHOR_TEMPLATE_TAG,item.AUTHOR)
			README = README.replace(PLUGIN_URL_TEMPLATE_TAG,item.SOURCE)
			if config.SHOW_TIMESTAMPS_IN_UTC:
				pretty_timestamp = datetime.fromtimestamp(datetime.timestamp(datetime.now()),tz=timezone.utc).strftime('%m/%d/%Y')
			else:
				pretty_timestamp = datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime('%m/%d/%Y')
			README = README.replace(PLUGIN_DATE_TEMPLATE_TAG, f"{pretty_timestamp}")

			_, file_extension = os.path.splitext(fileName)
			if file_extension=='':
				efl = len("zip")+1
				if fileName[-efl:].lower()!=f".zip": fileName = fileName+f".zip"

				with zipfile.ZipFile(fileName, "w") as zipf:
					zipf.write(item.filename, arcname=os.path.basename(item.filename))
					if item.icon!=None: zipf.write(item.icon, arcname=os.path.basename(item.icon))
					if added_icon!=None: zipf.write(added_icon, arcname=os.path.basename(added_icon))

					zipf.writestr("README", README)

				QMessageBox.information(self, 'Success', f'Plugin archive "{os.path.basename(fileName)}" exported.')

		if added_icon!=None:
			self.reload_plugins()
			self.refresh()

	def export_plugin(self):
		item = self.plugin_list.currentItem()
		self.do_export(item)

	def import_zip(self,filename):

		if not config.OVERWRITE_PLUGINS_ON_IMPORT:
			overwrite = False
			ofiles = []
			try:
				with zipfile.ZipFile(filename, 'r') as zf:
					for member in zf.infolist():
						file_path = os.path.join(plugins.PLUGIN_DIRECTORY, member.filename)

						extract_file = False
						name_without_extension, extension = os.path.splitext(file_path)
						if extension.lower()=='.py' or extension.lower()=='.png': extract_file = True

						if config.IMPORT_SCRIPTS_IN_PLUGINS:
							sfile_path = os.path.join(commands.SCRIPTS_DIRECTORY, member.filename)
							name_without_extension, extension = os.path.splitext(sfile_path)
							if extension.lower()=='.'+SCRIPT_FILE_EXTENSION: extract_file = True


						if extract_file:
							if os.path.exists(file_path):
								overwrite = True
								ofiles.append(file_path)
							if os.path.exists(sfile_path):
								overwrite = True
								ofiles.append(sfile_path)
			except zipfile.BadZipFile:
				QMessageBox.critical(self, 'Error', f"\"{filename}\" is not a valid zip file")
				return
			except FileNotFoundError:
				QMessageBox.critical(self, 'Error', f"Plugin archive \"{filename}\" not found.")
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
			msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
			msgBox.setText("The following files already exist. Overwrite?")
			msgBox.setInformativeText("\n".join(ofiles))
			msgBox.setWindowTitle("Overwrite")

			default_button = msgBox.addButton(f" Overwrite ", QMessageBox.AcceptRole)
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
				with zipfile.ZipFile(filename, 'r') as zf:
					for member in zf.infolist():
						file_path = os.path.join(plugins.PLUGIN_DIRECTORY, member.filename)

						extract_file = False
						name_without_extension, extension = os.path.splitext(file_path)
						if extension.lower()=='.py' or extension.lower()=='.png': extract_file = True

						if extract_file: zf.extract(member, plugins.PLUGIN_DIRECTORY)

						if config.IMPORT_SCRIPTS_IN_PLUGINS:
							file_path = os.path.join(commands.SCRIPTS_DIRECTORY, member.filename)

							extract_file = False
							name_without_extension, extension = os.path.splitext(file_path)
							if extension.lower()=='.'+SCRIPT_FILE_EXTENSION: extract_file = True

							if extract_file: zf.extract(member, commands.SCRIPTS_DIRECTORY)

			except zipfile.BadZipFile:
				QMessageBox.critical(self, 'Error', f"\"{filename}\" is not a valid zip file")
			except FileNotFoundError:
				QMessageBox.critical(self, 'Error', f"Plugin archive \"{filename}\" not found.")
			except Exception as e:
				QMessageBox.critical(self, 'Error', f'Error importing file: {e}')

			plugins.call(self.parent,"unload")
			errors = plugins.load_plugins(self.parent)
			if len(errors)>0:
				msgBox = QMessageBox()
				msgBox.setIconPixmap(QPixmap(PLUGIN_ICON))
				msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
				if len(errors)>1:
					msgBox.setText("There were errors loading plugins!")
				else:
					msgBox.setText("There was an error loading plugins!")
				msgBox.setInformativeText("\n".join(errors))
				msgBox.setWindowTitle("Plugin load error")
				msgBox.setStandardButtons(QMessageBox.Ok)
				msgBox.exec()
			self.refresh()
		else:
			msgBox = QMessageBox()
			msgBox.setIcon(QMessageBox.Critical)
			msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
			msgBox.setText(f"Import failed! The following files in \"{os.path.basename(filename)}\" will overwrite existing files:")
			msgBox.setInformativeText("\n".join(ofiles))
			msgBox.setWindowTitle("Plugin import error")
			msgBox.setStandardButtons(QMessageBox.Ok)
			msgBox.exec()

	def add_plugin(self):
		if not config.ENABLE_PLUGIN_EDITOR: return
		self.parent.newEditorPlugin()

	def delete_plugin(self,item):
		multiple = []
		for obj in plugins.PLUGINS:
			if item.filename==obj._filename:
				multiple.append(f"{obj.NAME} {obj.VERSION}")

		if len(multiple)>1:
			pid = "plugins"
		else:
			pid = "plugin"

		msgBox = QMessageBox()
		msgBox.setIconPixmap(QPixmap(PLUGIN_ICON))
		msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
		msgBox.setText(f"Are you sure you want to delete \"{item.basename}\"?\nThis will remove the following {pid}:")
		if len(multiple)>0:
			msgBox.setInformativeText("\n".join(multiple))
		msgBox.setWindowTitle("Delete plugin")

		default_button = msgBox.addButton(f" Delete {pid} ", QMessageBox.AcceptRole)
		cancel_button = msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
		msgBox.setDefaultButton(cancel_button)

		f = cancel_button.font()
		f.setBold(True)
		default_button.setFont(f)

		rval = msgBox.exec()
		if rval == QMessageBox.RejectRole:
			pass
		else:

			if config.CLOSE_EDITOR_ON_UNINSTALL:
				# Close the editor window for the removed
				# plugin, if it's still open
				for window in self.parent.getAllEditorWindows():
					if hasattr(window,"widget"):
						c = window.widget()
						if c.python:
							if c.filename==item.filename:
								c.force_close = True
								c.close()

			if os.path.exists(item.filename):
				try:
					os.remove(item.filename)
					self.parent.closeConsole(item.plugin)
				except OSError as e:
					QMessageBox.critical(self, 'Error', f'Error deleting file: {e}')
			else:
				QMessageBox.warning(self, 'Warning', f'File "{item.basename}" not found.')

			if item.icon!=None:
				try:
					os.remove(item.icon)
				except OSError as e:
					QMessageBox.critical(self, 'Error', f'Error deleting file: {e}')

			if config.RELOAD_PLUGINS_AFTER_UNINSTALL:
				plugins.call(self.parent,"unload")
				plugins.uninstall(item.plugin)
				errors = plugins.load_plugins(self.parent)
				if len(errors)>0:
					msgBox = QMessageBox()
					msgBox.setIconPixmap(QPixmap(PLUGIN_ICON))
					msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
					if len(errors)>1:
						msgBox.setText("There were errors loading plugins!")
					else:
						msgBox.setText("There was an error loading plugins!")
					msgBox.setInformativeText("\n".join(errors))
					msgBox.setWindowTitle("Plugin load error")
					msgBox.setStandardButtons(QMessageBox.Ok)
					msgBox.exec()
			else:
				plugins.remove_plugin(item.plugin)

			self.refresh()

	def remove_plugin(self):

		item = self.plugin_list.currentItem()
		if hasattr(item,"dummy"):
			if item.dummy: return
		else:
			return

		self.delete_plugin(item)

	def reload_plugins(self):
		plugins.call(self.parent,"unload")
		errors = plugins.load_plugins(self.parent)
		if len(errors)>0:
			msgBox = QMessageBox()
			msgBox.setIconPixmap(QPixmap(PLUGIN_ICON))
			msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
			if len(errors)>1:
				msgBox.setText("There were errors loading plugins!")
			else:
				msgBox.setText("There was an error loading plugins!")
			msgBox.setInformativeText("\n".join(errors))
			msgBox.setWindowTitle("Plugin load error")
			msgBox.setStandardButtons(QMessageBox.Ok)
			msgBox.exec()

	def update_console(self,plugin):
		for i in range(self.plugin_list.count()):
			item = self.plugin_list.item(i)

			if hasattr(item,"dummy"):
				if item.dummy: continue

			if item.plugin==plugin:

				subwindow,widget = self.parent.getConsole(plugin)
				if subwindow==None:
					console_tag = ''
				else:
					console_tag = f" {self.HAS_CONSOLE}"

				if is_url(item.SOURCE):
					author_tag = f"<b><a href=\"{item.SOURCE}\">{item.AUTHOR}</a></b>{console_tag}"
				else:
					author_tag = f"<b>{item.AUTHOR}</b>{console_tag}"

				name_tag = f"{item.NAME} {item.VERSION}"
				class_tag = f"<b>{item.classname}</b> in {item.basename}"

				if plugins.paused(item.plugin):
					name_tag = f"<i>{name_tag}</i>"
					class_tag = f"<i>{class_tag}</i>"
					author_tag = f"<i>{author_tag}</i>&nbsp;&nbsp;Paused"
				else:
					icon = item.icon

				widget = pluginItem(
					name_tag,
					class_tag,
					author_tag,
					icon,48
				)
				self.plugin_list.setItemWidget(item, widget)

	def refresh(self):
		self.plugin_list.clear()
		for obj in plugins.PLUGINS:
			filename = obj._filename
			basename = obj._basename
			events = obj._events
			methods = obj._methods
			NAME = obj.NAME
			VERSION = obj.VERSION
			AUTHOR = obj.AUTHOR
			SOURCE = obj.SOURCE
			classname = obj._class
			icon = obj._icon
			uuid = obj._id
			calls = obj._calls

			# If this call fails, the plugin has probably
			# already been deleted. This may occur if a
			# plugin that contains multiple plugins has
			# been deleted. So: we just skip over displaying
			# that entry, as it doesn't exist anymore
			try:
				size = convert_size(os.path.getsize(filename))
			except:
				continue

			item = QListWidgetItem()
			item.setToolTip(f"Filename: {basename} ({size})\nEvents: {events}\nMethods: {methods}\nCallable methods: {calls}")
			item.filename = obj._filename
			item.basename = obj._basename
			item.events = obj._events
			item.NAME = obj.NAME
			item.VERSION = obj.VERSION
			item.AUTHOR = obj.AUTHOR
			item.SOURCE = obj.SOURCE
			item.classname = classname
			item.methods = methods
			item.dummy = False
			item.icon = icon
			item.plugin = obj

			subwindow,widget = self.parent.getConsole(item.plugin)
			if subwindow==None:
				console_tag = ''
			else:
				console_tag = f" {self.HAS_CONSOLE}"

			if is_url(SOURCE):
				author_tag = f"<b><a href=\"{SOURCE}\">{AUTHOR}</a></b>{console_tag}"
			else:
				author_tag = f"<b>{AUTHOR}</b>{console_tag}"

			name_tag = f"{NAME} {VERSION}"
			class_tag = f"<b>{classname}</b> in {basename}"

			if plugins.paused(item.plugin):
				name_tag = f"<i>{name_tag}</i>"
				class_tag = f"<i>{class_tag}</i>"
				author_tag = f"<i>{author_tag}</i>&nbsp;&nbsp;Paused"

			widget = pluginItem(
				name_tag,
				class_tag,
				author_tag,
				icon,48
			)

			item.setSizeHint(widget.sizeHint())

			self.plugin_list.addItem(item)
			self.plugin_list.setItemWidget(item, widget)

		if self.plugin_list.count()==0:
			item = QListWidgetItem()
			item.dummy = True
			item.setFlags(item.flags() & ~Qt.ItemIsSelectable)

			widget = ignoreItem("No plugins installed")
			item.setSizeHint(widget.sizeHint())
			self.plugin_list.addItem(item)
			self.plugin_list.setItemWidget(item, widget)

			self.plugin_list.clearSelection()

	def on_item_double_clicked(self, item):
		if item.dummy: return

		subwindow,widget = self.parent.getConsole(item.plugin)
		if subwindow!=None:
			if subwindow.isVisible():
				subwindow.close()
			else:
				subwindow.show()

	def is_console_visible(self,item):
		if item.dummy: return False
		subwindow,widget = self.parent.getConsole(item.plugin)
		if subwindow!=None:
			if subwindow.isVisible():
				return True
			else:
				return False
		return False

	def import_plugin(self):
		options = QFileDialog.Options()
		options |= QFileDialog.DontUseNativeDialog
		fileName, _ = QFileDialog.getOpenFileName(self,"Import File", str(Path.home()), f"Zip Files (*.zip);;MERK Plugin (*.py);;All Files (*)", options=options)
		if fileName:
			base = os.path.basename(fileName)
			imported_file = os.path.join(plugins.PLUGIN_DIRECTORY,base)

			name_without_extension, extension = os.path.splitext(fileName)
			if extension.lower()=='.zip':
				self.import_zip(fileName)
			else:

				if not config.OVERWRITE_PLUGINS_ON_IMPORT:
					import_file = True
					if os.path.exists(imported_file) or os.path.isfile(imported_file):
						import_file = False

						msgBox = QMessageBox()
						msgBox.setIcon(QMessageBox.Critical)
						msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
						msgBox.setText(f"Import failed! \"{os.path.basename(fileName)}\" already exists in the plugin directory.")
						msgBox.setWindowTitle("Plugin import error")
						msgBox.setStandardButtons(QMessageBox.Ok)
						msgBox.exec()
				else:
					import_file = True

				if import_file:
					try:
						shutil.copy(fileName, imported_file)
						self.reload_plugins()
					except FileNotFoundError:
						QMessageBox.critical(self, 'Error', f"Source file '{fileName}' not found.")
					except Exception as e:
						QMessageBox.critical(self, 'Error', f'Error importing file: {e}')

	def closeEvent(self, event):

		self.parent.plugin_manager = None

		event.accept()
		self.close()

	def show_context_menu(self, position):
		menu = QMenu(self)
		item = self.plugin_list.itemAt(position)

		if item is not None:
				if hasattr(item,"dummy"):
					if item.dummy==False:

						if plugins.paused(item.plugin):
							pause_action = QAction(QIcon(PLAY_ICON),"Unpause plugin", self)
							pause_action.triggered.connect(lambda: self.do_unpause(item.plugin))
						else:
							pause_action = QAction(QIcon(PAUSE_ICON),"Pause plugin", self)
							pause_action.triggered.connect(lambda: self.do_pause(item.plugin))
						menu.addAction(pause_action)

						subwindow,widget = self.parent.getConsole(item.plugin)
						if subwindow!=None:
							if self.is_console_visible(item):
								edit_action = QAction(QIcon(WINDOW_ICON),"Hide console", self)
							else:
								edit_action = QAction(QIcon(WINDOW_ICON),"Show console", self)
							edit_action.triggered.connect(lambda: self.on_item_double_clicked(item))
							menu.addAction(edit_action)

						if config.ENABLE_PLUGIN_EDITOR:
							edit_action = QAction(QIcon(PYTHON_ICON),"Edit plugin", self)
							edit_action.triggered.connect(lambda: self.parent.openPythonEditor(item.filename))
						else:
							edit_action = QAction(QIcon(EXE_ICON),"Edit plugin", self)
							edit_action.triggered.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(item.filename)))
						menu.addAction(edit_action)

						export_action = QAction(QIcon(EXPORT_ICON),"Export plugin", self)
						export_action.triggered.connect(lambda: self.do_export(item))
						menu.addAction(export_action)

						menu.addSeparator()

						delete_action = QAction(QIcon(MINUS_ICON),"Uninstall plugin", self)
						delete_action.triggered.connect(lambda: self.delete_plugin(item))
						menu.addAction(delete_action)

						menu.exec_(self.plugin_list.mapToGlobal(position))

	def do_pause(self,plugin):
		plugins.pause(plugin)
		self.refresh()

	def do_unpause(self,plugin):
		plugins.unpause(plugin)
		self.refresh()

	def toggleTop(self):
		if bool(self.parent.windowFlags() & Qt.WindowStaysOnTopHint):
			self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
			self.show()
		else:
			self.setWindowFlags(self.windowFlags() & ~Qt.WindowStaysOnTopHint)
			self.show()

	def __init__(self,parent=None):
		super(Window,self).__init__(parent)

		self.parent = parent

		config.load_settings(config.CONFIG_FILE)

		self.HAS_CONSOLE = emojize(config.PLUGIN_HAS_CONSOLE_MARKER,"alias")
		self.HAS_CONSOLE = asciimojize(self.HAS_CONSOLE)
		
		self.window_type = PLUGIN_WINDOW
		self.subwindow_id = str(uuid.uuid4())
		self.setWindowIcon(QIcon(PLUGIN_ICON))

		self.name = f"Plugins"
		self.setWindowTitle(f"Plugin Manager")

		self.plugin_list = QListWidget(self)
		self.plugin_list.setTextElideMode(Qt.ElideRight)
		self.plugin_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
		self.plugin_list.setSelectionMode(QListWidget.SingleSelection)
		self.plugin_list.itemDoubleClicked.connect(self.on_item_double_clicked)
		self.plugin_list.setContextMenuPolicy(Qt.CustomContextMenu)
		self.plugin_list.customContextMenuRequested.connect(self.show_context_menu)

		if self.parent.dark_mode:
			self.plugin_list.setStyleSheet(f"""
				QListWidget::item:selected {{
					background: darkGray;
				}}
			""")
		else:
			self.plugin_list.setStyleSheet(f"""
				QListWidget::item:selected {{
					background: lightGray;
				}}
			""")

		self.menubar = self.menuBar()

		self.pluginMenu = self.menubar.addMenu("Plugins")

		self.menuNew = QAction(QIcon(PLUS_ICON),"Create new plugin",self)
		self.menuNew.triggered.connect(self.add_plugin)
		self.pluginMenu.addAction(self.menuNew)

		if not config.ENABLE_PLUGIN_EDITOR: self.menuNew.setVisible(False)

		self.menuImport = QAction(QIcon(IMPORT_ICON),"Install plugin",self)
		self.menuImport.triggered.connect(self.import_plugin)
		self.pluginMenu.addAction(self.menuImport)

		self.pluginMenu.addSeparator()

		entry = QAction(QIcon(FOLDER_ICON),"Plugins directory",self)
		entry.triggered.connect((lambda : QDesktopServices.openUrl(QUrl("file:"+plugins.PLUGIN_DIRECTORY))))
		self.pluginMenu.addAction(entry)

		self.menuRefresh = QAction(QIcon(REFRESH_ICON),"Reload plugins",self)
		self.menuRefresh.triggered.connect(self.reload_plugins)
		self.pluginMenu.addAction(self.menuRefresh)

		self.pluginMenu.addSeparator()

		self.menuClose = QAction(QIcon(CLOSE_ICON),"Close",self)
		self.menuClose.triggered.connect(self.close)
		self.pluginMenu.addAction(self.menuClose)

		self.refresh()

		finalLayout = QVBoxLayout()
		finalLayout.addWidget(self.plugin_list)

		# Set the layout as the central widget
		self.centralWidget = QWidget()
		self.centralWidget.setLayout(finalLayout)
		self.setCentralWidget(self.centralWidget)

		self.resize(350,300)

		if config.MANAGERS_ALWAYS_ON_TOP:
			self.setWindowFlags(self.windowFlags() | Qt.WindowType.Dialog)

		if bool(self.parent.windowFlags() & Qt.WindowStaysOnTopHint):
			self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
