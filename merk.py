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

import argparse
import os
import random
import shutil
import sys
import datetime
import zipfile
import platform

from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *
from PyQt5 import QtCore

# This makes sure that the libraries for Wayland support
# are loaded for the Linux binary
if "Linux" in platform.system():
	if getattr(sys, 'frozen', False):
		os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = sys._MEIPASS
		QCoreApplication.addLibraryPath(sys._MEIPASS)
		QCoreApplication.addLibraryPath(os.path.join(sys._MEIPASS, 'qt5_plugins'))
		os.environ["QT_QPA_PLATFORM"] = "wayland;xcb"

app = QApplication([])

import qt5reactor
qt5reactor.install()

from twisted.internet import reactor

SSL_AVAILABLE = True
try:
	from twisted.internet import ssl
except ImportError as error:
	SSL_AVAILABLE = False
except Exception as exception:
	pass

from merk.main import Merk
from merk.resources import *
from merk.dialog import *
import merk.config as config
import merk.styles as styles
import merk.logs as logs
import merk.user as user
import merk.commands as commands
import merk.connection_script as connection_script
import merk.plugins as plugins

if not is_running_from_pyinstaller():
	myprog = f"python {os.path.basename(__file__)}"
else:
	if "Windows" in platform.system():
		myprog = "merk.exe"
	else:
		myprog = "merk"

if is_running_from_pyinstaller():
	desc = None
else:
	desc = f'''
███╗   ███╗███████╗██████╗ ██╗  ██╗    ██╗██████╗  ██████╗
████╗ ████║██╔════╝██╔══██╗██║ ██╔╝    ██║██╔══██╗██╔════╝
██╔████╔██║█████╗  ██████╔╝█████╔╝     ██║██████╔╝██║     
██║╚██╔╝██║██╔══╝  ██╔══██╗██╔═██╗     ██║██╔══██╗██║     
██║ ╚═╝ ██║███████╗██║  ██║██║  ██╗    ██║██║  ██║╚██████╗
╚═╝     ╚═╝╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝    ╚═╝╚═╝  ╚═╝ ╚═════╝
      ██████╗██╗     ██╗███████╗███╗   ██╗████████╗
     ██╔════╝██║     ██║██╔════╝████╗  ██║╚══██╔══╝
     ██║     ██║     ██║█████╗  ██╔██╗ ██║   ██║   
     ██║     ██║     ██║██╔══╝  ██║╚██╗██║   ██║   
     ╚██████╗███████╗██║███████╗██║ ╚████║   ██║   
      ╚═════╝╚══════╝╚═╝╚══════╝╚═╝  ╚═══╝   ╚═╝   

Version {APPLICATION_VERSION}

Graphical IRC client for Windows, Linux, and macOS

Website:        {APPLICATION_WEB}
Donate to {APPLICATION_NAME}: {DONATION_LINK}
Source code:    {APPLICATION_SOURCE}
Mirrors:        {MANSION_SOURCE}
                {CODEBERG_SOURCE}
'''

if is_running_from_pyinstaller():
	epi = None
else:
	epi = f'''
© {datetime.now().year} Daniel Hetrick
https://www.gnu.org/licenses/gpl-3.0.en.html'''

parser = argparse.ArgumentParser(
	prog=myprog,
	formatter_class=argparse.RawDescriptionHelpFormatter,
	add_help=False,
	description=desc,
	epilog=epi,
)

# Format the available Qt widget styles, and
# make sure that the currently selected style
# is marked as such
DISPLAY_QT_STYLES = []
for entry in QT_STYLES:
	if entry.casefold()==config.QT_WINDOW_STYLE.casefold():
		DISPLAY_QT_STYLES.append(f"{entry} (current)")
	else:
		DISPLAY_QT_STYLES.append(entry)

congroup = parser.add_argument_group('Connection')
congroup.add_argument("server",type=str,help="Server to connect to",metavar="SERVER",nargs='?')
congroup.add_argument("port",type=int,help="Server port to connect to (6667)",default=6667,nargs='?',metavar="PORT")
if SSL_AVAILABLE:
	congroup.add_argument("--ssl","--tls",help=f"Use SSL/TLS to connect to IRC",action="store_true")
congroup.add_argument("-p","--password",type=str,help="Use server password to connect",metavar="PASSWORD",default='')
congroup.add_argument("-c","--channel",type=str,help="Join channel on connection",metavar="CHANNEL[:KEY]",action='append')
congroup.add_argument('-C','--connect',metavar="SERVER:PORT[:PASSWORD]",action='append',help='Connect to server via TCP/IP')
if SSL_AVAILABLE:
	congroup.add_argument('-S','--connectssl',metavar="SERVER:PORT[:PASSWORD]",action='append',help='Connect to server via SSL/TLS')

usergroup = parser.add_argument_group('User Information')
usergroup.add_argument("-n","--nickname",type=str,help="Use this nickname to connect",metavar="NICKNAME",default='')
usergroup.add_argument("-u","--username",type=str,help="Use this username to connect",metavar="USERNAME",default='')
usergroup.add_argument("-a","--alternate",type=str,help="Use this alternate nickname to connect",metavar="NICKNAME",default='')
usergroup.add_argument("-r","--realname",type=str,help="Use this realname to connect",metavar="REALNAME",default='')

optiongroup = parser.add_argument_group('Options')
optiongroup.add_argument('-h', '--help', action='store_true', help='Show help and usage information')
optiongroup.add_argument("-d","--donotsave",help=f"Do not save new user settings",action="store_true")
optiongroup.add_argument("-x","--donotexecute",help=f"Do not execute connection script",action="store_true")
optiongroup.add_argument("-N","--noprofile",help=f"Do not use server profiles",action="store_true")
optiongroup.add_argument("-A","--nosasl",help=f"Do not use SASL logins",action="store_true")
optiongroup.add_argument("-t","--reconnect",help=f"Reconnect to servers on disconnection",action="store_true")
optiongroup.add_argument("-R","--run",dest="noask",help=f"Don't ask for connection information on start",action="store_true")
optiongroup.add_argument("-o","--on-top",dest="ontop",help=f"Application window always on top",action="store_true")
optiongroup.add_argument("-f","--full-screen",dest="fullscreen",help=f"Application window displays full screen",action="store_true")
optiongroup.add_argument("-s","--script",type=str,help="Use a file as a connection script",metavar="FILE",default='')
optiongroup.add_argument("-P","--disable-plugins",dest="disable",help=f"Disables plugins",action="store_true")
optiongroup.add_argument("-E","--enable-plugins",dest="enable",help=f"Enables plugins",action="store_true")

configuration_group = parser.add_argument_group('Files and Directories')
configuration_group.add_argument("--config-name",dest="configname",type=str,help=f"Name of the configuration file directory (default: {DEFAULT_CONFIGURATION_DIRECTORY})",metavar="NAME",default=DEFAULT_CONFIGURATION_DIRECTORY)
configuration_group.add_argument("--config-directory",dest="configdir",type=str,help="Location to store configuration files",metavar="DIRECTORY",default=None)
configuration_group.add_argument("--config-local",dest="configinstall",help=f"Store configuration files in install directory",action="store_true")
configuration_group.add_argument("--scripts-directory",dest="scriptdir",type=str,help="Location to look for script files",metavar="DIRECTORY",default=None)
configuration_group.add_argument("--user-file",dest="userfile",type=str,help="File to use for user data",metavar="FILE",default=None)
configuration_group.add_argument("--config-file",dest="configfile",type=str,help="File to use for configuration data",metavar="FILE",default=None)
configuration_group.add_argument("--uninstall",nargs='?',type=str,const='',default=None,dest="uninstall",help=f"Deletes an installed plugin",metavar="FILE")
configuration_group.add_argument("--install",dest="install",type=str,help="Install plugin ZIP or Python module",metavar="FILE",default=None)

misc_group = parser.add_argument_group('Appearance')
misc_group.add_argument("-Q","--qtstyle",dest="qtstyle",type=str,help=f"Set Qt widget style ({join_with_and(DISPLAY_QT_STYLES,"or")})",metavar="NAME",default="")
misc_group.add_argument("-D","--dark",dest="darkmode",help=f"Run in dark mode",action="store_true")
misc_group.add_argument("-L","--light",dest="lightmode",help=f"Run in light mode",action="store_true")

reset_group = parser.add_argument_group('Recovery')
reset_group.add_argument("--reset",dest="configdefault",help=f"Reset configuration file to default values",action="store_true")
reset_group.add_argument("--reset-style",dest="styledefault",help=f"Reset style files to default values",action="store_true")
reset_group.add_argument("--reset-user",dest="userdefault",help=f"Reset user file to default values",action="store_true")
reset_group.add_argument("--reset-all",dest="alldefault",help=f"Reset all configuration files to default values",action="store_true")

args = parser.parse_intermixed_args()

if __name__ == '__main__':

	def display(message):
		try:
			print(message)
		except:
			sys.stdout.write(f"{message}\n")

	def display_messagebox(title,message):
		msgBox = QMessageBox()
		msgBox.setText(message)
		msgBox.setWindowTitle(title)
		msgBox.setStandardButtons(QMessageBox.Ok)
		msgBox.exec()

	def find_file(file):
		if os.path.exists(file) and os.access(file, os.R_OK): return file
		if args.scriptdir!=None:
			file2 = os.path.join(args.scriptdir,file)
			if os.path.exists(file2) and os.access(file2, os.R_OK): return file2
		return commands.find_file(file,SCRIPT_FILE_EXTENSION)

	def create_connection(host,port,password,ssl):
		if password=='':
			pword = None
		else:
			pword = password

		# Load in user settings
		user.load_user(user.USER_FILE)

		hostid = f"{host}:{port}"

		if args.nickname=='':
			if len(user.NICKNAME.strip())==0:
				if hostid in user.PROFILES and not args.noprofile and config.ALWAYS_USE_SERVER_PROFILES:
					n = user.PROFILES[hostid][0]
				else:
					n = ""
				if len(n.strip())==0:
					if not is_running_from_pyinstaller():
						display("No nickname set!")
					else:
						display_messagebox("Error",f"No nickname set!")
					sys.exit(1)
			args.nickname = user.NICKNAME
			if not args.noprofile:
				if config.ALWAYS_USE_SERVER_PROFILES:
					if hostid in user.PROFILES: args.nickname = user.PROFILES[hostid][0]
		else:
			user.NICKNAME = args.nickname

		if args.username=='':
			if len(user.USERNAME.strip())==0:
				args.username = f"{APPLICATION_NAME}"
			else:
				args.username = user.USERNAME
				if not args.noprofile:
					if config.ALWAYS_USE_SERVER_PROFILES:
						if hostid in user.PROFILES: args.alternate = user.PROFILES[hostid][2]
		else:
			user.USERNAME = args.username

		if args.alternate=='':
			if len(user.ALTERNATE.strip())==0:
				args.alternate = args.nickname + str(random.randint(1,99))
			else:
				args.alternate = user.ALTERNATE
				if not args.noprofile:
					if config.ALWAYS_USE_SERVER_PROFILES:
						if hostid in user.PROFILES: args.alternate = user.PROFILES[hostid][1]
		else:
			user.ALTERNATE = args.alternate

		if args.realname=='':
			if len(user.REALNAME.strip())==0:
				args.realname = APPLICATION_NAME +" "+APPLICATION_VERSION
			else:
				args.realname = user.REALNAME
				if not args.noprofile:
					if config.ALWAYS_USE_SERVER_PROFILES:
						if hostid in user.PROFILES: args.alternate = user.PROFILES[hostid][3]
		else:
			user.REALNAME = args.realname

		if args.donotexecute==True:
			EXECUTE_CONNECTION_SCRIPT = False
		else:
			EXECUTE_CONNECTION_SCRIPT = True

			if args.script!='':
				file = find_file(args.script)

				if file!=None:
					f = open(file,"r")
					cscript = f.read()
					f.close()

					connection_script.add_connection_script(f"{host}:{port}",cscript)
				else:
					# throw error
					if not is_running_from_pyinstaller():
						display(f"File \"{args.script}\" does not exist or is not readable")
					else:
						display_messagebox("Error",f"File \"{args.script}\" does not exist or is not readable")
					sys.exit(1)

		if hostid in user.SASL and config.ALWAYS_USE_SASL_LOGINS:
			u = user.SASL[hostid]
			SASL_Username = u[0]
			SASL_Password = u[1]
		else:
			SASL_Username = None
			SASL_Password = None

		if args.nosasl:
			SASL_Username = None
			SASL_Password = None

		if args.donotsave:
			config.DO_NOT_SAVE = True
		else:
			config.DO_NOT_SAVE = False

		i = ConnectInfo(
			args.nickname,
			args.alternate,
			args.username,
			args.realname,
			host,
			port,
			pword,
			args.reconnect,
			ssl,
			EXECUTE_CONNECTION_SCRIPT, # execute script
			SASL_Username,
			SASL_Password,
			)

		return i

	def startMERK(app,gui):
		gui.show()
		reactor.run()
		# Not sure why, but exiting this way prevents
		# a segfault on linux. Ugh.
		os._exit(0)

	def install_python_plugin(filename):
		base = os.path.basename(filename)
		imported_file = os.path.join(plugins.PLUGIN_DIRECTORY,base)
		try:
			shutil.copy(filename, imported_file)
		except FileNotFoundError:
			if not is_running_from_pyinstaller():
				display(f"Source file \"{filename}\" not found")
			else:
				display_messagebox("Error",f"Source file \"{filename}\" not found")
			sys.exit(1)
		except Exception as e:
			if not is_running_from_pyinstaller():
				display(f'Error importing file: {e}')
			else:
				display_messagebox(f'Error importing file: {e}')
			sys.exit(1)

		name_without_extension, extension = os.path.splitext(filename)
		plugin_icon = name_without_extension + ".png"
		if os.path.isfile(plugin_icon):
			base = os.path.basename(plugin_icon)
			imported_file = os.path.join(plugins.PLUGIN_DIRECTORY,base)
			try:
				shutil.copy(plugin_icon, imported_file)
			except FileNotFoundError:
				if not is_running_from_pyinstaller():
					display(f"Source file \"{plugin_icon}\" not found")
				else:
					display_messagebox("Error",f"Source file \"{plugin_icon}\" not found")
				sys.exit(1)
			except Exception as e:
				if not is_running_from_pyinstaller():
					display(f'Error importing file: {e}')
				else:
					display_messagebox(f'Error importing file: {e}')
				sys.exit(1)

	def install_zip_plugin(filename):
		try:
			with zipfile.ZipFile(filename, 'r') as zf:
				for member in zf.infolist():
					extract_file = False
					name_without_extension, extension = os.path.splitext(member.filename)
					if extension.casefold()=='.py' or extension.casefold()=='.png': extract_file = True

					if extract_file: zf.extract(member, plugins.PLUGIN_DIRECTORY)

					if config.IMPORT_SCRIPTS_IN_PLUGINS:
						extract_file = False
						name_without_extension, extension = os.path.splitext(member.filename)
						if extension.casefold()=='.'+SCRIPT_FILE_EXTENSION: extract_file = True

						if extract_file: zf.extract(member, commands.SCRIPTS_DIRECTORY)

		except zipfile.BadZipFile:
			if not is_running_from_pyinstaller():
				display(f"\"{filename}\" is not a valid zip file")
			else:
				display_messagebox("Error",f"\"{filename}\" is not a valid zip file")
			sys.exit(1)
		except FileNotFoundError:
			if not is_running_from_pyinstaller():
				display(f"Plugin archive \"{filename}\" not found")
			else:
				display_messagebox("Error",f"Plugin archive \"{filename}\" not found.")
			sys.exit(1)
		except Exception as e:
			if not is_running_from_pyinstaller():
				display(f'Error importing file: {e}')
			else:
				display_messagebox("Error",f'Error importing file: {e}')
			sys.exit(1)

	def check_for_number(val):
		n = ["0","1","2","3","4","5","6","7","8","9","0"]
		for l in val:
			if not l in n: return False
		return True

	def ask_backup(logfiles):
		cl = ["<ul>"]
		for f in logfiles:
			sz = convert_size(os.path.getsize(f))
			p = os.path.basename(f).split(LOG_AND_STYLE_FILENAME_DELIMITER,1)
			netname = deescape_for_filename(p[0]).upper()
			channel = deescape_for_filename(p[1]).replace('.json','')
			cl.append(f"<li><b>{channel}</b> ({netname}) - <i>{convert_size(os.path.getsize(f))}</i></li>")
		cl.append("</ul>")
		if len(logfiles)==1:
			unit = "moments"
		else:
			unit = "minutes"
		msgBox = QMessageBox()
		msgBox.setWindowTitle("Warning! Large logs detected")
		msgBox.setText(f"""
			<b>Some of your log files are larger than {config.LOG_WARNING_SIZE} MB, and may
			slow down {APPLICATION_NAME} or make some chat windows non-functional.</b><br><br>

			<small>Logs will be saved to a human readable format in ASCII text to a directory
			of your choice. The in-application log will be trimmed down to the last {config.MAXIMUM_LOADED_LOG_SIZE}
			lines, while the complete log will be backed up.
			Backing up the logs will not delete any data, but may take a few {unit}.</small><br><br>

			<b>{APPLICATION_NAME} will start up as soon as the log backup is complete.</b><br><br>

			Would you like to back up the following logs?""")
		default_button = msgBox.addButton(" Backup logs ", QMessageBox.AcceptRole)
		msgBox.addButton(" Do NOT backup logs ", QMessageBox.RejectRole)
		msgBox.setDefaultButton(default_button)
		msgBox.setInformativeText("".join(cl))

		f = default_button.font()
		f.setBold(True)
		default_button.setFont(f)

		label = msgBox.findChild(QLabel)
		if label:
			label.setWordWrap(True)
		rval = msgBox.exec()
		if rval == QMessageBox.RejectRole:
			return False
		else:
			return True

	if args.help:
		if is_running_from_pyinstaller():
			help_text = parser.format_help()
			display_messagebox("Help",f"Please see the {APPLICATION_NAME} User Guide for command-line options.")
		else:
			parser.print_help()
		sys.exit(0)

	# If the user passes us a new Qt window style...
	if args.qtstyle!="":
		# Check to see if it's a valid style
		if args.qtstyle in QT_STYLES:
			# Style is valid
			pass
		else:
			# Tell user the style is invalid and exit
			if not is_running_from_pyinstaller():
				display(f"Invalid Qt window style: {args.qtstyle}")
				display(f"Valid available styles: {', '.join(QT_STYLES)}")
			else:
				display_messagebox("Invalid Qt window style",f"Valid available styles: {', '.join(QT_STYLES)}")
			sys.exit(1)

	# If user wants to store config data in the install
	# directory, then set that up here
	if args.configinstall:
		if not is_running_from_pyinstaller():
			args.configdir = INSTALL_DIRECTORY
		else:
			args.configdir = os.path.dirname(sys.executable)

	# If we're resetting all config files, make
	# sure that happens
	if args.alldefault:
		args.configdefault = True
		args.userdefault = True
		args.styledefault = True

	if args.configfile:
		# Initialize the config system
		config.initialize_file(args.configdir,args.configname,args.configfile)
	else:
		# Initialize the config system
		config.initialize(args.configdir,args.configname)

	# Reset the config files to the default values
	if args.configdefault:
		if not is_running_from_pyinstaller():
			display("Resetting configuration file to defaults")
		else:
			if not args.alldefault:
				display_messagebox("Reset","Configuration file set to defaults")
				sys.exit(0)
		config.save_settings(config.CONFIG_FILE)

	# Initialize the user system
	if args.userfile!=None:
		user.initialize_file(args.configdir,args.configname,args.userfile)
	else:
		user.initialize(args.configdir,args.configname)

	if args.userdefault:
		if not is_running_from_pyinstaller():
			display("Resetting user file to defaults")
		else:
			if not args.alldefault:
				display_messagebox("Reset","User file set to defaults")
				sys.exit(0)
		user.save_user(user.USER_FILE)

	# Initialize the styles system
	styles.initialize(args.configdir,args.configname)

	if args.styledefault:
		styles.refresh_default_styles()

	if args.alldefault:
		if is_running_from_pyinstaller():
			display_messagebox("Reset","Configuration and user files set to defaults")
			sys.exit(0)

	# Initialize the logs system
	logs.initialize(args.configdir,args.configname)

	# Initialize the plugins system
	plugins.initialize(args.configdir,args.configname)

	# Load the config file
	config.load_settings(config.CONFIG_FILE)

	# Initialize the scripts system
	commands.initialize(args.configdir,args.configname,args.scriptdir)

	# Uninstall plugin
	if args.uninstall!=None:
		if args.uninstall=='':
			p = plugins.list_plugins()
			if is_running_from_pyinstaller():
				display_messagebox("Installed Plugins",f"{'\n'.join(p)}")
			else:
				display(f"Installed plugins:")
				for e in p:
					display(f"{e}")
			sys.exit(0)
		if args.uninstall=='all':
			for root, _, files in os.walk(plugins.PLUGIN_DIRECTORY):
				for file in files:
					file_path = os.path.join(root, file)
					if os.path.exists(file_path) and (file.endswith(".py") or file.endswith(".png")):
						try:
							os.remove(file_path)
							if not is_running_from_pyinstaller():
								display(f"Deleted {file_path}")
						except OSError as e:
							if not is_running_from_pyinstaller():
								display(f"Error deleting file: {e}")
							else:
								display_messagebox("Error",f"Error deleting file: {e}")
							sys.exit(1)
			if is_running_from_pyinstaller():
				display_messagebox("Uninstall",f"All plugins uninstalled")
			else:
				display(f"All plugins uninstalled")
			sys.exit(0)
		if args.uninstall!='':
			file_path = os.path.join(plugins.PLUGIN_DIRECTORY, args.uninstall)
			name_without_extension, extension = os.path.splitext(args.uninstall)
			icon_path = os.path.join(plugins.PLUGIN_DIRECTORY, name_without_extension+".png")

			uninstalled = False
			if os.path.exists(file_path) and file_path.endswith(".py"):
				try:
					os.remove(file_path)
					if not is_running_from_pyinstaller():
						display(f"Deleted {file_path}")
					uninstalled = True
				except OSError as e:
					if not is_running_from_pyinstaller():
						display(f"Error deleting file: {e}")
					else:
						display_messagebox("Error",f"Error deleting file: {e}")
					sys.exit(1)

			if os.path.exists(icon_path) and icon_path.endswith(".png"):
				try:
					os.remove(icon_path)
					if not is_running_from_pyinstaller():
						display(f"Deleted {icon_path}")
				except OSError as e:
					if not is_running_from_pyinstaller():
						display(f"Error deleting file: {e}")
					else:
						display_messagebox("Error",f"Error deleting file: {e}")
					sys.exit(1)
			if uninstalled:
				if is_running_from_pyinstaller():
					display_messagebox("Uninstall",f"Plugin uninstalled")
				else:
					display(f"Plugin uninstalled")
			else:
				if is_running_from_pyinstaller():
					display_messagebox("Uninstall",f"Plugin \"{args.uninstall}\" not uninstalled")
				else:
					display(f"Plugin \"{args.uninstall}\" not uninstalled")
			sys.exit(0)

	if args.install:
		base = os.path.basename(args.install)
		name_without_extension, extension = os.path.splitext(args.install)
		if extension.casefold()=='.zip':
			install_zip_plugin(args.install)
		elif extension.casefold()=='.py':
			install_python_plugin(args.install)
		else:
			if not is_running_from_pyinstaller():
				display(f"\"{args.install}\" is not a ZIP or a Python module")
			else:
				display_messagebox("Error",f"\"{args.install}\" is not a ZIP or a Python module")
			sys.exit(1)
		if not is_running_from_pyinstaller():
			display(f"\"{args.install}\" installed")
		else:
			display_messagebox("Success",f"\"{args.install}\" installed")
		sys.exit(0)

	if args.disable and args.enable:
		if not is_running_from_pyinstaller():
			display(f"Plugins cannot be both enabled and disabled")
		else:
			display_messagebox("Error",f"Plugins cannot be both enabled and disabled")
		sys.exit(1)

	# Disabled plugins
	if args.disable:
		config.ENABLE_PLUGINS = False
		config.save_settings(config.CONFIG_FILE)

	# Enables plugins
	if args.enable:
		config.ENABLE_PLUGINS = True
		config.save_settings(config.CONFIG_FILE)

	# Set the application font
	if config.APPLICATION_FONT!=None:
		# Set the font set in the config file
		font = QFont()
		font.fromString(config.APPLICATION_FONT)
		# Enforce minimum font point size
		f = font.pointSize()
		if f<config.MINIMUM_FONT_SIZE:
			font.setPointSize(config.MINIMUM_FONT_SIZE)
		if not config.ONLY_SET_KERNING_TO_CHAT:
			font.setLetterSpacing(QFont.AbsoluteSpacing, convert_percent_to_font_kern_setting(config.FONT_KERNING))
		app.setFont(font)
	else:
		# Load in fonts from the resources 
		from merk.resources import *
		fid = QFontDatabase.addApplicationFont(BUNDLED_FONT)
		for f in OTHER_BUNDLED_FONTS:
			QFontDatabase.addApplicationFont(f)
		_fontstr = QFontDatabase.applicationFontFamilies(fid)[0]
		font = QFont(_fontstr,BUNDLED_FONT_SIZE)
		if not config.ONLY_SET_KERNING_TO_CHAT:
			font.setLetterSpacing(QFont.AbsoluteSpacing, convert_percent_to_font_kern_setting(config.FONT_KERNING))
		app.setFont(font)

	# If a new Qt window style has been passed...
	if args.qtstyle!="":
		# Set new style and save it to the config
		config.QT_WINDOW_STYLE = args.qtstyle
		if not args.donotsave: config.save_settings(config.CONFIG_FILE)

	# Apply new style
	app.setStyle(config.QT_WINDOW_STYLE)

	# Set cursor blink rate
	if config.CURSOR_BLINK:
		QApplication.setCursorFlashTime(config.CURSOR_BLINK_RATE)
	else:
		QApplication.setCursorFlashTime(0)

	# Set dark mode if it's in the config file
	if config.DARK_MODE==True:
		args.darkmode = True

	# Set light mode if it's turned on
	if args.lightmode:
		args.darkmode = False

	# Set dark mode palette if it's turned on
	if args.darkmode:
		application_palette = 'dark'
	else:
		application_palette = 'default'

	# Load in the appropriate application palette
	if application_palette!= 'default':
		style = styles.loadPalette(application_palette)

		# Create a new application palette with the loaded settings
		merk_app_palette = QPalette()
		merk_app_palette.setColor(QPalette.Text, QColor(styles.parseColor(style["text"])))
		merk_app_palette.setColor(QPalette.Base, QColor(styles.parseColor(style["base"])))
		merk_app_palette.setColor(QPalette.Window, QColor(styles.parseColor(style["window"])))
		merk_app_palette.setColor(QPalette.WindowText, QColor(styles.parseColor(style["window_text"])))
		merk_app_palette.setColor(QPalette.AlternateBase, QColor(styles.parseColor(style["alternate_base"])))
		merk_app_palette.setColor(QPalette.ToolTipBase, QColor(styles.parseColor(style["tooltip_base"])))
		merk_app_palette.setColor(QPalette.ToolTipText, QColor(styles.parseColor(style["tooltip_text"])))
		merk_app_palette.setColor(QPalette.Button, QColor(styles.parseColor(style["button"])))
		merk_app_palette.setColor(QPalette.ButtonText, QColor(styles.parseColor(style["button_text"])))
		merk_app_palette.setColor(QPalette.BrightText, QColor(styles.parseColor(style["bright_text"])))
		merk_app_palette.setColor(QPalette.Link, QColor(styles.parseColor(style["link"])))
		merk_app_palette.setColor(QPalette.Highlight, QColor(styles.parseColor(style["highlight"])))
		merk_app_palette.setColor(QPalette.HighlightedText, QColor(styles.parseColor(style["highlighted_text"])))
		merk_app_palette.setColor(QPalette.Active, QPalette.Button, QColor(styles.parseColor(style["active_button"])))
		merk_app_palette.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(styles.parseColor(style["disabled_button_text"])))
		merk_app_palette.setColor(QPalette.Disabled, QPalette.WindowText, QColor(styles.parseColor(style["disabled_window_text"])))
		merk_app_palette.setColor(QPalette.Disabled, QPalette.Text, QColor(styles.parseColor(style["disabled_text"])))
		merk_app_palette.setColor(QPalette.Disabled, QPalette.Light, QColor(styles.parseColor(style["disabled_light"])))

		# Apply palette to the app
		app.setPalette(merk_app_palette)

		# Make sure that menu separators have the palette colors
		# applied to them
		app.setStyleSheet(f"""
			QMenu::separator {{
				background-color: {styles.parseColor(style["separator"])};
				height: 1px;
			}}
			QGroupBox {{
				border: 1px solid {styles.parseColor(style["separator"])};
			}}
			""")

	# Now, we look for very large log files, and offer
	# to back them up for the user
	if config.SCAN_FOR_LARGE_LOGS:
		large_logs = logs.find_large_logs()
		if len(large_logs)>0:
			if ask_backup(large_logs):
				if len(large_logs)==1:
					title = "Save log backup to..."
				else:
					title = "Save log backups to..."
				directory = QFileDialog.getExistingDirectory(
					None,						# No parent, obviously
					title,						# Dialog title
					os.path.expanduser("~"),	# Default directory is the user's "home" directory
					QFileDialog.ShowDirsOnly	# Don't show any files
				)
				if directory:
					for f in large_logs:
						logs.backup_log(f,directory)

	# If there have been channels passed via
	# the command-line, make sure that they 
	# are passed to the main client so that
	# ALL the connecting clients can join them
	channel_arguments_to_join = []
	if args.channel:
		for c in args.channel:
			# Strip all whitespace from argument
			c = "".join(c.split())
			# Split argument, to handle channel keys
			p = c.split(':',1)
			if len(p)==2:
				# Channel key has been provided, so add it to the entry
				channel_arguments_to_join.append(p)
			else:
				# Channel key has NOT been provided, so just add the entry
				channel_arguments_to_join.append( [c,''] )

	# Handle connecting to a server if one has been provided
	if args.server:

		i = create_connection(args.server,args.port,args.password,args.ssl)

		GUI = Merk(
				app,							# Application
				args.configdir,					# Config directory, default None for home directory storage
				args.configname,				# Config directory name, default ".merk"
				i,								# Connection info
				font,							# Application font
				channel_arguments_to_join,		# Channels
				args.donotexecute,				# Do not execute script default
				args.donotsave,					# Do not save default
				args.ontop,						# Always on top
				args.fullscreen,				# Full screen
				None,							# Parent
			)

		startMERK(app,GUI)

	else:

		# Load in user settings
		user.load_user(user.USER_FILE)

		user_info_changed = False
		if args.nickname!='':
			user.NICKNAME = args.nickname
			user_info_changed = True

		if args.username!='':
			user.USERNAME = args.username
			user_info_changed = True

		if args.alternate!='':
			user.ALTERNATE = args.alternate
			user_info_changed = True

		if args.realname!='':
			user.REALNAME = args.realname
			user_info_changed = True

		if user_info_changed: user.save_user(user.USER_FILE)

		if args.noask or not config.ASK_FOR_SERVER_ON_STARTUP:
			# Create the main GUI and show it
			GUI = Merk(
					app,							# Application
					args.configdir,					# Config directory, default None for home directory storage
					args.configname,				# Config directory name, default ".merk"
					None,							# Connection info
					font,							# Application font
					[],								# Channels
					args.donotexecute,				# Do not execute script default
					args.donotsave,					# Do not save default
					args.ontop,						# Always on top
					args.fullscreen,				# Full screen
					None,							# Parent
				)

			startMERK(app,GUI)
		else:

			connections = []
			if args.connect:
				for c in args.connect:
					serv = c.split(':')
					if len(serv)==3:
						server = serv[0]
						port = serv[1]
						password = serv[2]
					elif len(serv)==2:
						server = serv[0]
						port = serv[1]
						password = ''
					else:
						server = c
						port = 6667
						password = ''

					if is_running_from_pyinstaller():
						if not check_for_number(port):
							display_messagebox("Error",f"\"{port}\" is not a valid port number")
							sys.exit(1)
					else:
						try:
							int(port)
						except:
							display(f"\"{port}\" is not a valid port number")
							sys.exit(1)

					port = int(port)

					i = create_connection(server,port,password,False)
					connections.append(i)

			if args.connectssl:
				for c in args.connectssl:
					serv = c.split(':')
					if len(serv)==3:
						server = serv[0]
						port = serv[1]
						password = serv[2]
					elif len(serv)==2:
						server = serv[0]
						port = serv[1]
						password = ''
					else:
						server = c
						port = 6697
						password = ''

					if is_running_from_pyinstaller():
						if not check_for_number(port):
							display_messagebox("Error",f"\"{port}\" is not a valid port number")
							sys.exit(1)
					else:
						try:
							int(port)
						except:
							display(f"\"{port}\" is not a valid port number")
							sys.exit(1)

					port = int(port)

					i = create_connection(server,port,password,True)
					connections.append(i)

			# Bring up the connection dialog
			if len(connections)==0:
				connection_info = ConnectInfo(CONNECTION_MISSING_INFO_ERROR,None,None,None,None,None,None,None,None,None)
				while connection_info.nickname==CONNECTION_MISSING_INFO_ERROR:
					if config.SIMPLIFIED_DIALOGS:
						connection_info = ConnectDialogSimplifiedInitial(app,None,'','',args.donotexecute,args.donotsave)
					else:
						connection_info = ConnectDialogInitial(app,None,'','',args.donotexecute,args.donotsave)
				if connection_info:
					# Create the main GUI and show it
					if connection_info.nickname==CONNECTION_DIALOG_CANCELED:
						app.quit()
					else:
						GUI = Merk(
								app,							# Application
								args.configdir,					# Config directory, default None for home directory storage
								args.configname,				# Config directory name, default ".merk"
								connection_info,				# Connection info
								font,							# Application font
								channel_arguments_to_join,		# Channels
								args.donotexecute,				# Do not execute script default
								args.donotsave,					# Do not save default
								args.ontop,						# Always on top
								args.fullscreen,				# Full screen
								None,							# Parent
							)

						startMERK(app,GUI)
				else:
					app.quit()
			else:

				# Create the main GUI and show it
				GUI = Merk(
						app,							# Application
						args.configdir,					# Config directory, default None for home directory storage
						args.configname,				# Config directory name, default ".merk"
						connections,					# Connection info
						font,							# Application font
						channel_arguments_to_join,		# Channels
						args.donotexecute,				# Do not execute script default
						args.donotsave,					# Do not save default
						args.ontop,						# Always on top
						args.fullscreen,				# Full screen
						None,							# Parent
					)

				startMERK(app,GUI)
