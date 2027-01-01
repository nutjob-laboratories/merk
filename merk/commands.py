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

SSL_AVAILABLE = True
try:
	from twisted.internet import ssl
except ImportError as error:
	SSL_AVAILABLE = False
except Exception as exception:
	pass

import os
import time
import uuid
import re
from pathlib import Path
import fnmatch
import datetime
import subprocess
import random
import ast
import zipfile
import shutil
from datetime import timezone
import argparse

import emoji

from .resources import *
from . import config
from . import user as USER
from . import dialog
from . import plugins
from . import logs
from . import styles
from .dialog.away import Dialog as Away
from .dialog.get_sasl import Dialog as GetSasl
from .dialog.message import Dialog as ShowMessage

CONFIG_DIRECTORY = None
SCRIPTS_DIRECTORY = None

ALIAS = {}
TEMPORARY_ALIAS = {}
TEMPORARY_ALIAS_AUTOCOMPLETE = {}
AUTOCOMPLETE = {}
AUTOCOMPLETE_MULTI = {}
COMMAND_HELP_INFORMATION = []
HELP = None
HELP_PREFIX = None
HELP_POSTFIX = None
HELP_EPILOGUE = None
HALT_SCRIPT = []

USER_MACROS = {}
MACRO_HELP = {}
MACRO_USAGE = {}

def ShowFileDialog(self,msg,show_open=True):
	if show_open:
		options = QFileDialog.Options()
		options |= QFileDialog.DontUseNativeDialog
		fileName, _ = QFileDialog.getOpenFileName(self,f"{msg}", QDir.homePath(), "All Files (*)", options=options)
		if fileName:
			return fileName
		else:
			return None
	else:
		options = QFileDialog.Options()
		options |= QFileDialog.DontUseNativeDialog
		fileName, _ = QFileDialog.getSaveFileName(self,f"{msg}",QDir.homePath(),"All Files (*)", options=options)
		if fileName:
			return fileName
		else:
			return None

def ShowHaltDialog(msg=None):
	msgBox = QMessageBox()
	msgBox.setIconPixmap(QPixmap(ADVANCED_ICON))
	msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
	msgBox.setText("<b>Halt script execution?</b>")
	if msg!= None:
		msgBox.setInformativeText(msg)
	msgBox.setWindowTitle("Halt")

	default_button = msgBox.addButton(" Halt script ", QMessageBox.AcceptRole)
	msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
	msgBox.setDefaultButton(default_button)

	f = default_button.font()
	f.setBold(True)
	default_button.setFont(f)

	rval = msgBox.exec()
	if rval == QMessageBox.RejectRole:
		return False
	else:
		return True

def ShowMessageDialog(msg,parent=None):
	x = ShowMessage(msg,parent)
	info = x.get_message_information(msg,parent)
	del x

	if not info: return None
	return info

def GetSaslDialog(obj,username=None,password=None):
	x = GetSasl(obj,username,password)
	info = x.get_sasl_information(obj,username,password)
	del x

	if not info: return None
	return info

def add_macro(name,script,usage=None,mhelp=None):
	e = UserMacro(name,script)
	USER_MACROS[name] = e

	if usage!=None:
		MACRO_USAGE[name] = usage

	if mhelp!=None:
		MACRO_HELP[name] = mhelp

	build_help_and_autocomplete()

def remove_macro(name):
	USER_MACROS.pop(name,'')
	MACRO_USAGE.pop(name,'')
	MACRO_HELP.pop(name,'')

	build_help_and_autocomplete()

def add_halt(script_id):
	if script_id==None: return
	if not config.HALT_SCRIPT_EXECUTION_ON_ERROR: return
	global HALT_SCRIPT

	if script_id in HALT_SCRIPT: return
	HALT_SCRIPT.append(script_id)

def is_halting(script_id):
	if config.HALT_SCRIPT_EXECUTION_ON_ERROR:
		if script_id in HALT_SCRIPT: return True
	return False

def remove_halt(script_id):
	global HALT_SCRIPT
	clean = []
	for i in HALT_SCRIPT:
		if i!=script_id: clean.append(i)
	HALT_SCRIPT = clean

def initialize(directory,directory_name):
	global SCRIPTS_DIRECTORY

	# If the passed directory is set to None,
	# set the storage directory to the user's
	# home directory
	if directory==None:
		directory = str(Path.home())

	SCRIPTS_DIRECTORY = os.path.join(directory,directory_name)
	if not os.path.isdir(SCRIPTS_DIRECTORY): os.mkdir(SCRIPTS_DIRECTORY)

def build_help_and_autocomplete(new_autocomplete=None,new_help=None):
	global AUTOCOMPLETE
	global COMMAND_HELP_INFORMATION
	global HELP
	global HELP_PREFIX
	global HELP_POSTFIX
	global HELP_EPILOGUE
	global AUTOCOMPLETE_MULTI

	# Entries for command autocomplete
	AUTOCOMPLETE_MULTI = {
			config.ISSUE_COMMAND_SYMBOL+"window maximize": config.ISSUE_COMMAND_SYMBOL+"window maximize",
			config.ISSUE_COMMAND_SYMBOL+"window minimize": config.ISSUE_COMMAND_SYMBOL+"window minimize",
			config.ISSUE_COMMAND_SYMBOL+"window restore": config.ISSUE_COMMAND_SYMBOL+"window restore",
			config.ISSUE_COMMAND_SYMBOL+"window move": config.ISSUE_COMMAND_SYMBOL+"window move ",
			config.ISSUE_COMMAND_SYMBOL+"window size": config.ISSUE_COMMAND_SYMBOL+"window size ",
			config.ISSUE_COMMAND_SYMBOL+"ctcp time": config.ISSUE_COMMAND_SYMBOL+"ctcp TIME ",
			config.ISSUE_COMMAND_SYMBOL+"ctcp userinfo": config.ISSUE_COMMAND_SYMBOL+"ctcp USERINFO ",
			config.ISSUE_COMMAND_SYMBOL+"ctcp version": config.ISSUE_COMMAND_SYMBOL+"ctcp VERSION ",
			config.ISSUE_COMMAND_SYMBOL+"ctcp source": config.ISSUE_COMMAND_SYMBOL+"ctcp SOURCE ",
			config.ISSUE_COMMAND_SYMBOL+"ctcp finger": config.ISSUE_COMMAND_SYMBOL+"ctcp FINGER ",
			config.ISSUE_COMMAND_SYMBOL+"ctcp ping": config.ISSUE_COMMAND_SYMBOL+"ctcp PING ",
			config.ISSUE_COMMAND_SYMBOL+"config import": config.ISSUE_COMMAND_SYMBOL+"config import ",
			config.ISSUE_COMMAND_SYMBOL+"config export": config.ISSUE_COMMAND_SYMBOL+"config export ",
			config.ISSUE_COMMAND_SYMBOL+"window restart": config.ISSUE_COMMAND_SYMBOL+"window restart",
			config.ISSUE_COMMAND_SYMBOL+"window readme": config.ISSUE_COMMAND_SYMBOL+"window readme",
			config.ISSUE_COMMAND_SYMBOL+"window settings": config.ISSUE_COMMAND_SYMBOL+"window settings",
			config.ISSUE_COMMAND_SYMBOL+"window logs": config.ISSUE_COMMAND_SYMBOL+"window logs ",
			config.ISSUE_COMMAND_SYMBOL+"window cascade": config.ISSUE_COMMAND_SYMBOL+"window cascade",
			config.ISSUE_COMMAND_SYMBOL+"window tile": config.ISSUE_COMMAND_SYMBOL+"window tile",
			config.ISSUE_COMMAND_SYMBOL+"window next": config.ISSUE_COMMAND_SYMBOL+"window next",
			config.ISSUE_COMMAND_SYMBOL+"window previous": config.ISSUE_COMMAND_SYMBOL+"window previous",
			config.ISSUE_COMMAND_SYMBOL+"window hotkey": config.ISSUE_COMMAND_SYMBOL+"window hotkey",
			config.ISSUE_COMMAND_SYMBOL+"window plugin": config.ISSUE_COMMAND_SYMBOL+"window plugin",
			config.ISSUE_COMMAND_SYMBOL+"window install": config.ISSUE_COMMAND_SYMBOL+"window install ",
			config.ISSUE_COMMAND_SYMBOL+"window uninstall": config.ISSUE_COMMAND_SYMBOL+"window uninstall ",
			config.ISSUE_COMMAND_SYMBOL+"window fullscreen": config.ISSUE_COMMAND_SYMBOL+"window fullscreen",
			config.ISSUE_COMMAND_SYMBOL+"window ontop": config.ISSUE_COMMAND_SYMBOL+"window ontop",
			config.ISSUE_COMMAND_SYMBOL+"window pause": config.ISSUE_COMMAND_SYMBOL+"window pause",
			config.ISSUE_COMMAND_SYMBOL+"window layout": config.ISSUE_COMMAND_SYMBOL+"window layout",
			config.ISSUE_COMMAND_SYMBOL+"window fade": config.ISSUE_COMMAND_SYMBOL+"window fade ",
			config.ISSUE_COMMAND_SYMBOL+"user sasl": config.ISSUE_COMMAND_SYMBOL+"user sasl",
			config.ISSUE_COMMAND_SYMBOL+"user sasl add": config.ISSUE_COMMAND_SYMBOL+"user sasl add ",
			config.ISSUE_COMMAND_SYMBOL+"user sasl remove": config.ISSUE_COMMAND_SYMBOL+"user sasl remove ",
			config.ISSUE_COMMAND_SYMBOL+"user sasl edit": config.ISSUE_COMMAND_SYMBOL+"user sasl edit ",
			config.ISSUE_COMMAND_SYMBOL+"toggle markdown": config.ISSUE_COMMAND_SYMBOL+"toggle markdown",
			config.ISSUE_COMMAND_SYMBOL+"toggle color": config.ISSUE_COMMAND_SYMBOL+"toggle color",
			config.ISSUE_COMMAND_SYMBOL+"toggle emoji": config.ISSUE_COMMAND_SYMBOL+"toggle emoji",
			config.ISSUE_COMMAND_SYMBOL+"toggle asciimoji": config.ISSUE_COMMAND_SYMBOL+"toggle asciimoji",
			config.ISSUE_COMMAND_SYMBOL+"toggle protection": config.ISSUE_COMMAND_SYMBOL+"toggle protection",
			config.ISSUE_COMMAND_SYMBOL+"toggle audio": config.ISSUE_COMMAND_SYMBOL+"toggle audio",
			config.ISSUE_COMMAND_SYMBOL+"toggle systray": config.ISSUE_COMMAND_SYMBOL+"toggle systray",
			config.ISSUE_COMMAND_SYMBOL+"toggle merkdown": config.ISSUE_COMMAND_SYMBOL+"toggle merkdown",
			config.ISSUE_COMMAND_SYMBOL+"toggle tray": config.ISSUE_COMMAND_SYMBOL+"toggle tray",
	}

	if not config.ENABLE_HOTKEYS:
		AUTOCOMPLETE_MULTI.pop(config.ISSUE_COMMAND_SYMBOL+"window hotkey",'')
	if not config.ENABLE_PLUGINS:
		AUTOCOMPLETE_MULTI.pop(config.ISSUE_COMMAND_SYMBOL+"window plugin",'')
		AUTOCOMPLETE_MULTI.pop(config.ISSUE_COMMAND_SYMBOL+"window install",'')
		AUTOCOMPLETE_MULTI.pop(config.ISSUE_COMMAND_SYMBOL+"window uninstall",'')
		AUTOCOMPLETE_MULTI.pop(config.ISSUE_COMMAND_SYMBOL+"window pause",'')
	if not config.ENABLE_SCRIPTING_ENGINE:
		AUTOCOMPLETE_MULTI.pop(config.ISSUE_COMMAND_SYMBOL+"window layout",'')

	# Entries for command autocomplete
	AUTOCOMPLETE = {
			config.ISSUE_COMMAND_SYMBOL+"part": config.ISSUE_COMMAND_SYMBOL+"part ",
			config.ISSUE_COMMAND_SYMBOL+"join": config.ISSUE_COMMAND_SYMBOL+"join ",
			config.ISSUE_COMMAND_SYMBOL+"notice": config.ISSUE_COMMAND_SYMBOL+"notice ",
			config.ISSUE_COMMAND_SYMBOL+"nick": config.ISSUE_COMMAND_SYMBOL+"nick ",
			config.ISSUE_COMMAND_SYMBOL+"help": config.ISSUE_COMMAND_SYMBOL+"help",
			config.ISSUE_COMMAND_SYMBOL+"topic": config.ISSUE_COMMAND_SYMBOL+"topic ",
			config.ISSUE_COMMAND_SYMBOL+"quit": config.ISSUE_COMMAND_SYMBOL+"quit",
			config.ISSUE_COMMAND_SYMBOL+"msg": config.ISSUE_COMMAND_SYMBOL+"msg ",
			config.ISSUE_COMMAND_SYMBOL+"me": config.ISSUE_COMMAND_SYMBOL+"me ",
			config.ISSUE_COMMAND_SYMBOL+"mode": config.ISSUE_COMMAND_SYMBOL+"mode ",
			config.ISSUE_COMMAND_SYMBOL+"kick": config.ISSUE_COMMAND_SYMBOL+"kick ",
			config.ISSUE_COMMAND_SYMBOL+"whois": config.ISSUE_COMMAND_SYMBOL+"whois ",
			config.ISSUE_COMMAND_SYMBOL+"whowas": config.ISSUE_COMMAND_SYMBOL+"whowas ",
			config.ISSUE_COMMAND_SYMBOL+"who": config.ISSUE_COMMAND_SYMBOL+"who ",
			config.ISSUE_COMMAND_SYMBOL+"invite": config.ISSUE_COMMAND_SYMBOL+"invite ",
			config.ISSUE_COMMAND_SYMBOL+"oper": config.ISSUE_COMMAND_SYMBOL+"oper ",
			config.ISSUE_COMMAND_SYMBOL+"away": config.ISSUE_COMMAND_SYMBOL+"away ",
			config.ISSUE_COMMAND_SYMBOL+"back": config.ISSUE_COMMAND_SYMBOL+"back",
			config.ISSUE_COMMAND_SYMBOL+"quote": config.ISSUE_COMMAND_SYMBOL+"quote ",
			config.ISSUE_COMMAND_SYMBOL+"time": config.ISSUE_COMMAND_SYMBOL+"time",
			config.ISSUE_COMMAND_SYMBOL+"version": config.ISSUE_COMMAND_SYMBOL+"version",
			config.ISSUE_COMMAND_SYMBOL+"refresh" : config.ISSUE_COMMAND_SYMBOL+"refresh",
			config.ISSUE_COMMAND_SYMBOL+"knock" : config.ISSUE_COMMAND_SYMBOL+"knock ",
			config.ISSUE_COMMAND_SYMBOL+"connect": config.ISSUE_COMMAND_SYMBOL+"connect ",
			config.ISSUE_COMMAND_SYMBOL+"connectssl": config.ISSUE_COMMAND_SYMBOL+"connectssl ",
			config.ISSUE_COMMAND_SYMBOL+"xconnect": config.ISSUE_COMMAND_SYMBOL+"xconnect ",
			config.ISSUE_COMMAND_SYMBOL+"xconnectssl": config.ISSUE_COMMAND_SYMBOL+"xconnectssl ",
			config.ISSUE_COMMAND_SYMBOL+"alias": config.ISSUE_COMMAND_SYMBOL+"alias ",
			config.ISSUE_COMMAND_SYMBOL+"unalias": config.ISSUE_COMMAND_SYMBOL+"unalias ",
			config.ISSUE_COMMAND_SYMBOL+"script" : config.ISSUE_COMMAND_SYMBOL+"script ",
			config.ISSUE_COMMAND_SYMBOL+"edit" : config.ISSUE_COMMAND_SYMBOL+"edit ",
			config.ISSUE_COMMAND_SYMBOL+"play" : config.ISSUE_COMMAND_SYMBOL+"play ",
			config.ISSUE_COMMAND_SYMBOL+"list" : config.ISSUE_COMMAND_SYMBOL+"list ",
			config.ISSUE_COMMAND_SYMBOL+"restore": config.ISSUE_COMMAND_SYMBOL+"restore ",
			config.ISSUE_COMMAND_SYMBOL+"print": config.ISSUE_COMMAND_SYMBOL+"print ",
			config.ISSUE_COMMAND_SYMBOL+"maximize": config.ISSUE_COMMAND_SYMBOL+"maximize ",
			config.ISSUE_COMMAND_SYMBOL+"minimize": config.ISSUE_COMMAND_SYMBOL+"minimize ",
			config.ISSUE_COMMAND_SYMBOL+"clear": config.ISSUE_COMMAND_SYMBOL+"clear",
			config.ISSUE_COMMAND_SYMBOL+"style": config.ISSUE_COMMAND_SYMBOL+"style ",
			config.ISSUE_COMMAND_SYMBOL+"exit": config.ISSUE_COMMAND_SYMBOL+"exit ",
			config.ISSUE_COMMAND_SYMBOL+"config": config.ISSUE_COMMAND_SYMBOL+"config ",
			config.ISSUE_COMMAND_SYMBOL+"ignore": config.ISSUE_COMMAND_SYMBOL+"ignore ",
			config.ISSUE_COMMAND_SYMBOL+"unignore": config.ISSUE_COMMAND_SYMBOL+"unignore ",
			config.ISSUE_COMMAND_SYMBOL+"find": config.ISSUE_COMMAND_SYMBOL+"find ",
			config.ISSUE_COMMAND_SYMBOL+"ctcp": config.ISSUE_COMMAND_SYMBOL+"ctcp ",
			config.ISSUE_COMMAND_SYMBOL+"query": config.ISSUE_COMMAND_SYMBOL+"query ",
			config.ISSUE_COMMAND_SYMBOL+"delay": config.ISSUE_COMMAND_SYMBOL+"delay ",
			config.ISSUE_COMMAND_SYMBOL+"hide": config.ISSUE_COMMAND_SYMBOL+"hide ",
			config.ISSUE_COMMAND_SYMBOL+"show": config.ISSUE_COMMAND_SYMBOL+"show ",
			config.ISSUE_COMMAND_SYMBOL+"window": config.ISSUE_COMMAND_SYMBOL+"window ",
			config.ISSUE_COMMAND_SYMBOL+"close": config.ISSUE_COMMAND_SYMBOL+"close ",
			config.ISSUE_COMMAND_SYMBOL+"prints": config.ISSUE_COMMAND_SYMBOL+"prints ",
			config.ISSUE_COMMAND_SYMBOL+"quitall": config.ISSUE_COMMAND_SYMBOL+"quitall",
			config.ISSUE_COMMAND_SYMBOL+"size": config.ISSUE_COMMAND_SYMBOL+"size ",
			config.ISSUE_COMMAND_SYMBOL+"move": config.ISSUE_COMMAND_SYMBOL+"move ",
			config.ISSUE_COMMAND_SYMBOL+"reconnect": config.ISSUE_COMMAND_SYMBOL+"reconnect ",
			config.ISSUE_COMMAND_SYMBOL+"reconnectssl": config.ISSUE_COMMAND_SYMBOL+"reconnectssl ",
			config.ISSUE_COMMAND_SYMBOL+"xreconnect": config.ISSUE_COMMAND_SYMBOL+"xreconnect ",
			config.ISSUE_COMMAND_SYMBOL+"xreconnectssl": config.ISSUE_COMMAND_SYMBOL+"xreconnectssl ",
			config.ISSUE_COMMAND_SYMBOL+"user": config.ISSUE_COMMAND_SYMBOL+"user ",
			config.ISSUE_COMMAND_SYMBOL+"macro": config.ISSUE_COMMAND_SYMBOL+"macro ",
			config.ISSUE_COMMAND_SYMBOL+"bind": config.ISSUE_COMMAND_SYMBOL+"bind ",
			config.ISSUE_COMMAND_SYMBOL+"unbind": config.ISSUE_COMMAND_SYMBOL+"unbind ",
			config.ISSUE_COMMAND_SYMBOL+"call": config.ISSUE_COMMAND_SYMBOL+"call ",
			config.ISSUE_COMMAND_SYMBOL+"admin": config.ISSUE_COMMAND_SYMBOL+"admin ",
			config.ISSUE_COMMAND_SYMBOL+"_die": config.ISSUE_COMMAND_SYMBOL+"_die",
			config.ISSUE_COMMAND_SYMBOL+"_connect": config.ISSUE_COMMAND_SYMBOL+"_connect",
			config.ISSUE_COMMAND_SYMBOL+"info": config.ISSUE_COMMAND_SYMBOL+"info ",
			config.ISSUE_COMMAND_SYMBOL+"ison": config.ISSUE_COMMAND_SYMBOL+"ison ",
			config.ISSUE_COMMAND_SYMBOL+"_kill": config.ISSUE_COMMAND_SYMBOL+"_kill ",
			config.ISSUE_COMMAND_SYMBOL+"links": config.ISSUE_COMMAND_SYMBOL+"links",
			config.ISSUE_COMMAND_SYMBOL+"lusers": config.ISSUE_COMMAND_SYMBOL+"lusers",
			config.ISSUE_COMMAND_SYMBOL+"_rehash": config.ISSUE_COMMAND_SYMBOL+"_rehash",
			config.ISSUE_COMMAND_SYMBOL+"wallops": config.ISSUE_COMMAND_SYMBOL+"wallops ",
			config.ISSUE_COMMAND_SYMBOL+"userhost": config.ISSUE_COMMAND_SYMBOL+"userhost ",
			config.ISSUE_COMMAND_SYMBOL+"python": config.ISSUE_COMMAND_SYMBOL+"python ",
			config.ISSUE_COMMAND_SYMBOL+"unmacro": config.ISSUE_COMMAND_SYMBOL+"unmacro ",
			config.ISSUE_COMMAND_SYMBOL+"_trace": config.ISSUE_COMMAND_SYMBOL+"_trace ",
			config.ISSUE_COMMAND_SYMBOL+"browser": config.ISSUE_COMMAND_SYMBOL+"browser ",
			config.ISSUE_COMMAND_SYMBOL+"folder": config.ISSUE_COMMAND_SYMBOL+"folder ",
			config.ISSUE_COMMAND_SYMBOL+"fade": config.ISSUE_COMMAND_SYMBOL+"fade ",
			config.ISSUE_COMMAND_SYMBOL+"warn": config.ISSUE_COMMAND_SYMBOL+"warn ",
			config.ISSUE_COMMAND_SYMBOL+"rerender": config.ISSUE_COMMAND_SYMBOL+"rerender ",
			config.ISSUE_COMMAND_SYMBOL+"error": config.ISSUE_COMMAND_SYMBOL+"error ",
			config.ISSUE_COMMAND_SYMBOL+"highlight": config.ISSUE_COMMAND_SYMBOL+"highlight ",
			config.ISSUE_COMMAND_SYMBOL+"unhighlight": config.ISSUE_COMMAND_SYMBOL+"unhighlight ",
			config.ISSUE_COMMAND_SYMBOL+"toggle": config.ISSUE_COMMAND_SYMBOL+"toggle ",
			config.ISSUE_COMMAND_SYMBOL+"reload": config.ISSUE_COMMAND_SYMBOL+"reload",
			config.ISSUE_COMMAND_SYMBOL+"op": config.ISSUE_COMMAND_SYMBOL+"op ",
			config.ISSUE_COMMAND_SYMBOL+"deop": config.ISSUE_COMMAND_SYMBOL+"deop ",
			config.ISSUE_COMMAND_SYMBOL+"voice": config.ISSUE_COMMAND_SYMBOL+"voice ",
			config.ISSUE_COMMAND_SYMBOL+"devoice": config.ISSUE_COMMAND_SYMBOL+"devoice ",
			config.ISSUE_COMMAND_SYMBOL+"ping": config.ISSUE_COMMAND_SYMBOL+"ping ",
			config.ISSUE_COMMAND_SYMBOL+"color": config.ISSUE_COMMAND_SYMBOL+"color ",
			config.ISSUE_COMMAND_SYMBOL+"uncolor": config.ISSUE_COMMAND_SYMBOL+"uncolor ",
			config.ISSUE_COMMAND_SYMBOL+"forcequit": config.ISSUE_COMMAND_SYMBOL+"forcequit",
			config.ISSUE_COMMAND_SYMBOL+"forcequitall": config.ISSUE_COMMAND_SYMBOL+"forcequitall",
		}

	# Remove the style command if the style editor is turned off 
	if not config.ENABLE_STYLE_EDITOR:
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"style",'')

	if not config.ENABLE_BROWSER_COMMAND:
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"browser",'')

	if not config.HIGHLIGHT_WORDS_IN_CHAT:
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"highlight",'')
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"unhighlight",'')

	if not config.ENABLE_PLUGIN_EDITOR:
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"python",'')

	if not config.ENABLE_PLUGINS:
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"call",'')
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"python",'')
	else:
		if not config.ENABLE_CALL_COMMAND:
			AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"call",'')

	if not config.ENABLE_IGNORE:
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"ignore",'')
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"unignore",'')

	if not config.ENABLE_HOTKEYS:
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"bind",'')
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"unbind",'')

	if not config.ENABLE_ALIASES:
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"alias",'')
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"unalias",'')

	if not config.ENABLE_SCRIPTING_ENGINE:
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"script",'')
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"edit",'')
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"macro",'')
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"unmacro",'')

	if not config.ENABLE_DELAY_COMMAND:
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"delay",'')

	if not config.ENABLE_CONFIG_COMMAND:
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"config",'')

	if not config.ENABLE_USER_COMMAND:
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"user",'')

	if not SSL_AVAILABLE:
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"connectssl",'')
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"xconnectssl",'')
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"reconnectssl",'')
		AUTOCOMPLETE.pop(config.ISSUE_COMMAND_SYMBOL+"xreconnectssl",'')

	if new_autocomplete!=None:
		if isinstance(new_autocomplete, list):
			for a in new_autocomplete:
				AUTOCOMPLETE.update(a)
		else:
			AUTOCOMPLETE.update(new_autocomplete)

	W_COMMAND = [
		"<b>move</b>","<b>size</b>","<b>maximize</b>","<b>minimize</b>",
		"<b>restore</b>","<b>readme</b>","<b>settings</b>","<b>logs</b>",
		"<b>restart</b>","<b>next</b>","<b>previous</b>","<b>cascade</b>",
		"<b>tile</b>","<b>fullscreen</b>","<b>ontop</b>","<b>fade</b>"
	]

	if config.ENABLE_HOTKEYS: W_COMMAND.append("<b>hotkey</b>")
	if config.ENABLE_PLUGINS:
		W_COMMAND.append("<b>plugin</b>")
		W_COMMAND.append("<b>install</b>")
		W_COMMAND.append("<b>uninstall</b>")
		W_COMMAND.append("<b>pause</b>")
	if config.ENABLE_SCRIPTING_ENGINE:
		W_COMMAND.append("<b>layout</b>")

	W_COMMAND.sort()

	WINDOW_COMMANDS = join_with_and(W_COMMAND)

	T_COMMAND = [
		"<b>markdown</b>","<b>emoji</b>","<b>color</b>","<b>asciimoji</b>",
		"<b>protection</b>","<b>audio</b>","<b>systray</b>"
	]

	T_COMMAND.sort()

	TOGGLE_COMMANDS = join_with_and(T_COMMAND)

	# The command help system
	COMMAND_HELP_INFORMATION = [
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"help [COMMAND]</b>", "Displays command usage information" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"me MESSAGE...</b>", "Sends a CTCP ACTION message to the current chat" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"me TARGET MESSAGE...</b>", "Sends a CTCP ACTION message to a chat, only callable from server subwindows" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"msg TARGET MESSAGE...</b>", "Sends a message" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"notice TARGET MESSAGE...</b>", "Sends a notice" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"join CHANNEL [KEY]</b>", "Joins a channel" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"part CHANNEL [MESSAGE]</b>", "Leaves a channel" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"nick NEW_NICKNAME</b>", "Changes your nickname" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"topic CHANNEL NEW_TOPIC</b>", "Sets a channel topic" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"mode TARGET MODE...</b>", "Sets a mode on a channel or user" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"invite USER CHANNEL</b>", "Sends a channel invitation" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"kick CHANNEL USER [MESSAGE]</b>", "Kicks a user from a channel" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"whois USER [SERVER]</b>", "Requests user information from the server" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"who USER [o]</b>", "Requests user information from the server" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"whowas USER [COUNT] [SERVER]</b>", "Requests information about previously connected users" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"quit [MESSAGE]</b>", "Disconnects from the current IRC server" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"oper USERNAME PASSWORD</b>", "Logs into an operator account" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"away [SERVER] [MESSAGE]</b>", "Sets status as \"away\"" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"back [SERVER]</b>", "Sets status as \"back\"" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"quote [SERVER] TEXT...</b>", "Sends unprocessed data to the current or another server" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"time</b>", "Requests server time" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"version [SERVER]</b>", "Requests server version" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"list [TERMS]</b>", "Lists or searches channels on the server; use <b>*</b> for multi-character wildcard, <b>?</b> for single character" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"refresh</b>", "Requests a new list of channels from the server" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"knock CHANNEL [MESSAGE]</b>", "Requests an invitation to a channel" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"connect SERVER [PORT] [PASSWORD]</b>", "Connects to an IRC server" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"connectssl SERVER [PORT] [PASSWORD]</b>", "Connects to an IRC server via SSL" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"xconnect SERVER [PORT] [PASSWORD]</b>", "Connects to an IRC server & executes connection script" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"xconnectssl SERVER [PORT] [PASSWORD]</b>", "Connects to an IRC server via SSL & executes connection script" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"script FILENAME [ARGUMENTS]</b>", "Executes a list of commands in a file" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"style [SERVER] [WINDOW]</b>", "Opens up a subwindow's text style editor" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"alias [TOKEN] [TEXT...]</b>", "Creates an alias that can be referenced by "+config.ALIAS_INTERPOLATION_SYMBOL+"TOKEN" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"unalias TOKEN [...]</b>", "Deletes the alias(es) referenced by "+config.ALIAS_INTERPOLATION_SYMBOL+"TOKEN" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"edit [FILENAME]</b>", "Opens the script editor" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"play FILENAME</b>", "Plays a WAV file" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"print [SERVER] [WINDOW] TEXT...</b>", "Prints text to a subwindow" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"maximize [SERVER] [WINDOW]</b>", "Maximizes a subwindow" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"minimize [SERVER] [WINDOW]</b>", "Minimizes a subwindow" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"restore [SERVER] [WINDOW]</b>", "Restores a subwindow" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"clear [SERVER] [WINDOW]</b>", "Clears a subwindow's chat display" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"exit [SECONDS]</b>", "Exits the client, with an optional pause of SECONDS before exit" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"config [SETTING] [VALUE...]</b>", "Changes a setting, or displays one or all settings in the configuration file. <i><b>Caution</b>: use at your own risk</i>" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"ignore USER</b>", "Hides a user's chat. USER can be a nickname or hostmask" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"unignore USER</b>", "Un-hides a user's chat. To un-hide all users, use <b>*</b> as the argument" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"find [TERMS]</b>", "Finds filenames that can be found by other commands; use <b>*</b> for multi-character wildcards, and <b>?</b> for single character wildcards" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"ctcp REQUEST USER</b>", "Sends a CTCP request; valid requests are FINGER, PING, SOURCE, TIME, USERINFO, or VERSION" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"query NICKNAME</b>", "Opens a private chat subwindow for NICKNAME, if they are online" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"delay SECONDS COMMAND...</b>", "Executes COMMAND after SECONDS seconds" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"hide [SERVER] [WINDOW]</b>", "Hides a subwindow" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"show [SERVER] [WINDOW]</b>", "Shows a subwindow and shifts focus to that subwindow" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"window [COMMAND] [X] [Y]</b>", f"Manipulates the main application window. Valid commands are {WINDOW_COMMANDS}" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"close [SERVER] [WINDOW]</b>", "Closes a subwindow" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"prints [SERVER] [WINDOW] TEXT...</b>", "Prints a system message to a subwindow" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"quitall [MESSAGE]</b>", "Disconnects from all IRC servers" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"size [SERVER] [WINDOW] WIDTH HEIGHT</b>", "Resizes a subwindow. Call without arguments to see the current subwindow's size" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"move [SERVER] [WINDOW] X Y</b>", "Moves a subwindow. Call without arguments to see the current subwindow's coordinates" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"reconnect SERVER [PORT] [PASSWORD]</b>", "Connects to an IRC server, reconnecting on disconnection" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"reconnectssl SERVER [PORT] [PASSWORD]</b>", "Connects to an IRC server via SSL, reconnecting on disconnection" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"xreconnect SERVER [PORT] [PASSWORD]</b>", "Connects to an IRC server & executes connection script, reconnecting on disconnection" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"xreconnectssl SERVER [PORT] [PASSWORD]</b>", "Connects to an IRC server via SSL & executes connection script, reconnecting on disconnection" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"user [SETTING] [VALUE...]</b>", "Changes a setting, or displays one or all settings in the user configuration file. <i><b>Caution</b>: use at your own risk</i>" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"macro NAME SCRIPT [USAGE] [HELP]</b>", "Creates a macro, executable with "+config.ISSUE_COMMAND_SYMBOL+"NAME, that executes SCRIPT" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"config export [FILENAME]</b>", "Exports the current configuration file. <i><b>Caution</b>: use at your own risk</i>" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"config import [FILENAME]</b>", "Imports a configuration file. <i><b>Caution</b>: use at your own risk</i>" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"bind SEQUENCE COMMAND...</b>", f"Executes COMMAND when key SEQUENCE is pressed" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"unbind SEQUENCE</b>", f"Removes a bind for SEQUENCE. Pass <b>*</b> as the only argument to remove all binds" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"call METHOD [ARGUMENTS...]</b>", f"Executes METHOD in any plugin that contains METHOD" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"admin [SERVER]</b>", f"Requests administration information" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"_die</b>", f"Instructs the server to shut down. May only be issued by server operators" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"_connect SERVER PORT [REMOTE]</b>", f"Instructs the server to connect to another server. May only be issued by server operators" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"info [TARGET]</b>", f"Requests server information" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"ison NICKNAME [NICKNAME...]</b>", f"Displays if the specified nicknames are currently online" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"links [REMOTE [MASK]]</b>", f"Requests a list of servers the server is connected to" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"_kill CLIENT COMMENT...</b>", f"Forcibly removes CLIENT from the network. May only be issued by IRC operators" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"lusers [MASK [SERVER]]</b>", f"Requests statistics about the server" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"_rehash</b>", f"Causes the server to reprocess and reload configuration files. May only be issued by IRC operators" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"wallops MESSAGE</b>", f"Sends a message to all operators" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"userhost NICK(S)...</b>", f"Requests information about users from the server" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"python [FILE]</b>", f"Opens the Python editor" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"unmacro NAME</b>", f"Removes a macro" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"_trace TARGET</b>", f"Executes a trace on a server or user. May only be issued by server operators" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"browser URL</b>", f"Opens URL in the default browser" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"folder PATH</b>", f"Opens PATH in the default file manager" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"fade [SERVER] [WINDOW] PERCENTAGE</b>", f"Sets the transparency of a subwindow by PERCENTAGE. Call without arguments to see the current subwindow's transparency" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"warn [SERVER] [WINDOW] TEXT...</b>", "Prints an error message to a subwindow" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"rerender [SERVER] [WINDOW]</b>", "Re-renders the chat log of a subwindow" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"error [SERVER] [WINDOW] TEXT...</b>", "Prints an error message to a subwindow, and ends a script" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"highlight WORD [COLOR]</b>", "Renders WORD in COLOR in chat. Call without any arguments to see a list of all highlighted words" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"unhighlight WORD</b>", "Removes highlighting from WORD. Call without any arguments to see a list of all highlighted words. Pass <b>*</b> as the only argument to remove all word highlights" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"toggle FEATURE</b>", f"Toggles various input features. Valid features are {TOGGLE_COMMANDS}" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"reload</b>", f"Re-loads and attempts to apply settings from configuration" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"op [CHANNEL] NICKNAME [NICKNAME...]</b>", f"Sets channel operator status on NICKNAME(s)" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"deop [CHANNEL] NICKNAME [NICKNAME...]</b>", f"Removes channel operator status from NICKNAME(s)" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"voice [CHANNEL] NICKNAME [NICKNAME...]</b>", f"Sets voiced status on NICKNAME(s)" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"devoice [CHANNEL] NICKNAME [NICKNAME...]</b>", f"Removes voiced status from NICKNAME(s)" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"ping NICKNAME</b>", f"Sends a CTCP PING to NICKNAME" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"color NICKNAME [COLOR]</b>", f"Colors a nickname in chat and userlists" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"uncolor NICKNAME</b>", f"Removes a color from a nickname in chat and userlists" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"forcequit [MESSAGE]</b>", f"Immediately disconnects from server, and bypasses asking for disconnection" ],
		[ "<b>"+config.ISSUE_COMMAND_SYMBOL+"forcequitall [MESSAGE]</b>", f"Immediately disconnects from <i>all</i> servers, and bypasses asking for disconnection" ],
	]

	if config.ENABLE_SCRIPTING_ENGINE:
		for m in USER_MACROS:
			name = USER_MACROS[m].name
			script = USER_MACROS[m].script
			if m in MACRO_HELP:
				if m in MACRO_USAGE:
					COMMAND_HELP_INFORMATION.append([ "<b>"+MACRO_USAGE[m]+"</b>", f"{MACRO_HELP[m]}"])
				else:
					COMMAND_HELP_INFORMATION.append([ "<b>"+config.ISSUE_COMMAND_SYMBOL+name+"</b>", f"{MACRO_HELP[m]}"])
			else:
				if m in MACRO_USAGE:
					COMMAND_HELP_INFORMATION.append([ "<b>"+MACRO_USAGE[m]+"</b>", f"Executes script \"{script}\"" ])
				else:
					COMMAND_HELP_INFORMATION.append([ "<b>"+config.ISSUE_COMMAND_SYMBOL+name+"</b>", f"Executes script \"{script}\"" ])

	COPY = []
	for e in COMMAND_HELP_INFORMATION:
		if not config.SHOW_COLORS_IN_USERLISTS and not config.HIGHLIGHT_NICKS_IN_CHAT:
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"color NICKNAME [COLOR]</b>": continue
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"uncolor NICKNAME</b>": continue
		if not config.HIGHLIGHT_WORDS_IN_CHAT:
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"highlight WORD [COLOR]</b>": continue
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"unhighlight WORD</b>": continue
		if not config.ENABLE_BROWSER_COMMAND:
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"browser URL</b>": continue
		if not config.ENABLE_PLUGIN_EDITOR:
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"python [FILE]</b>": continue
		if not config.ENABLE_PLUGINS:
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"call METHOD ARGUMENTS...</b>": continue
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"python [FILE]</b>": continue
		else:
			if not config.ENABLE_CALL_COMMAND:
				if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"call METHOD ARGUMENTS...</b>": continue
		if not config.ENABLE_IGNORE:
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"ignore USER</b>": continue
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"unignore USER</b>": continue
		if not config.ENABLE_HOTKEYS:
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"bind SEQUENCE COMMAND...</b>": continue
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"unbind SEQUENCE</b>": continue
		if not config.ENABLE_USER_COMMAND:
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"user [SETTING] [VALUE...]</b>": continue
		if not config.ENABLE_CONFIG_COMMAND:
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"config [SETTING] [VALUE...]</b>": continue
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"config export [FILENAME]</b>": continue
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"config import [FILENAME]</b>": continue
		if not config.ENABLE_DELAY_COMMAND:
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"delay SECONDS COMMAND...</b>": continue
		if not config.ENABLE_STYLE_EDITOR:
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"style</b>": continue
		if not config.ENABLE_ALIASES:
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"alias [TOKEN] [TEXT...]</b>": continue
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"unalias TOKEN [...]</b>": continue
		if not config.ENABLE_SCRIPTING_ENGINE:
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"script FILENAME</b>": continue
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"edit [FILENAME]</b>": continue
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"s FILENAME [ARGUMENTS]</b>": continue
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"macro NAME SCRIPT...</b>": continue
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"unmacro NAME</b>": continue
		if not SSL_AVAILABLE:
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"connectssl SERVER [PORT] [PASSWORD]</b>": continue
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"xconnectssl SERVER [PORT] [PASSWORD]</b>": continue
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"reconnectssl SERVER [PORT] [PASSWORD]</b>": continue
			if e[0]=="<b>"+config.ISSUE_COMMAND_SYMBOL+"xreconnectssl SERVER [PORT] [PASSWORD]</b>": continue

		COPY.append(e)

	def ignore_underscore_in_command_name(item):
		return item[0].replace('_', '').casefold()

	COMMAND_HELP_INFORMATION = sorted(COPY,key=ignore_underscore_in_command_name)

	if new_help!=None:
		if isinstance(new_help, list):
			for i in new_help:
				COMMAND_HELP_INFORMATION.append(i)
		else:
			COMMAND_HELP_INFORMATION.append(new_help)

	global HELP_DISPLAY_TEMPLATE
	if config.AUTOCOMPLETE_COMMANDS:
		HELP_DISPLAY_TEMPLATE = HELP_DISPLAY_TEMPLATE.replace(AUTOCOMPLETE_TEMPLATE_TAG,AUTOCOMPLETE_ON_MESSAGE)
	else:
		HELP_DISPLAY_TEMPLATE = HELP_DISPLAY_TEMPLATE.replace(AUTOCOMPLETE_TEMPLATE_TAG,AUTOCOMPLETE_OFF_MESSAGE)

	if HELP_PREFIX!=None:
		HELP_DISPLAY_TEMPLATE = HELP_DISPLAY_TEMPLATE.replace(PREFIX_TEMPLATE_TAG,"<tr><td><small>"+HELP_PREFIX+"</small></td></tr>")
	else:
		HELP_DISPLAY_TEMPLATE = HELP_DISPLAY_TEMPLATE.replace(PREFIX_TEMPLATE_TAG,"")

	if HELP_POSTFIX!=None:
		HELP_DISPLAY_TEMPLATE = HELP_DISPLAY_TEMPLATE.replace(POSTFIX_TEMPLATE_TAG,"<tr><td><small>"+HELP_POSTFIX+"</small></td></tr>")
	else:
		HELP_DISPLAY_TEMPLATE = HELP_DISPLAY_TEMPLATE.replace(POSTFIX_TEMPLATE_TAG,"")

	if HELP_EPILOGUE!=None:
		HELP_DISPLAY_TEMPLATE = HELP_DISPLAY_TEMPLATE.replace(ENDING_TEMPLATE_TAG,"<tr><td>&nbsp;</center></td></tr><tr><td><small>"+HELP_EPILOGUE+"</small></td></tr>")
	else:
		HELP_DISPLAY_TEMPLATE = HELP_DISPLAY_TEMPLATE.replace(ENDING_TEMPLATE_TAG,"")

	hdisplay = []
	for e in COMMAND_HELP_INFORMATION:
		t = HELP_ENTRY_TEMPLATE
		t = t.replace(USAGE_TEMPLATE_TAG,e[0])
		t = t.replace(DESCRIPTION_TEMPLATE_TAG,e[1])
		hdisplay.append(t)
	help_display = HELP_DISPLAY_TEMPLATE.replace(COMMAND_LIST_TEMPLATE_TAG,"\n".join(hdisplay))

	HELP = Message(RAW_SYSTEM_MESSAGE,'',help_display)

build_help_and_autocomplete()

def addTemporaryAlias(name,value):
	global TEMPORARY_ALIAS

	TEMPORARY_ALIAS[name] = value
	TEMPORARY_ALIAS_AUTOCOMPLETE[name] = ''

def addAlias(name,value,gui):
	global ALIAS
	ALIAS[name] = value

	for script_id in gui.scripts:
		if hasattr(gui.scripts[script_id],"handle_update"):
			try:
				gui.scripts[script_id].handle_update(name, value)
			except:
				pass

def removeAlias(name):
	global ALIAS
	if len(name)>0:
		if name[0]=="_": return False
	if name in ALIAS:
		ALIAS.pop(name,'')
		return True
	return False

def detect_alias(text):
	# Make sure the alias symbol is properly escaped
	aliassymbol = ''
	for c in config.ALIAS_INTERPOLATION_SYMBOL:
		if c in ['\\','^','$','.','|','?','*','+','(',')','{']:
			c = '\\'+c
		aliassymbol = aliassymbol + c
	pattern = fr"{aliassymbol}([^\d]+)"

	match = re.search(pattern, text)
	return bool(match)

def interpolateAliases(text,window):
	if not config.ENABLE_ALIASES: return text
	if not detect_alias(text): return text

	ESCAPE_PLACEHOLDER = "\x00RAW\x00"
	ESCAPE_SEQUENCE = "\\" + config.ALIAS_INTERPOLATION_SYMBOL
	text = text.replace(ESCAPE_SEQUENCE, ESCAPE_PLACEHOLDER)

	counter = 0
	while detect_alias(text):
		for a in ALIAS:
			text = text.replace(config.ALIAS_INTERPOLATION_SYMBOL+a,ALIAS[a])
		counter = counter + 1
		if counter>=99: break

	counter = 0
	while detect_alias(text):
		for a in TEMPORARY_ALIAS:
			if TEMPORARY_ALIAS[a]==None: continue
			text = text.replace(config.ALIAS_INTERPOLATION_SYMBOL+a,TEMPORARY_ALIAS[a])
		counter = counter + 1
		if counter>=99: break

	text = text.replace(ESCAPE_PLACEHOLDER, config.ALIAS_INTERPOLATION_SYMBOL)

	if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: text = emojize(text,config.EMOJI_LANGUAGE)
	if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: text = asciimojize(text)

	return text

def clearTemporaryAliases():
	global TEMPORARY_ALIAS
	TEMPORARY_ALIAS = {}

BUILT_IN_ALIAS_LIST = [
	"_CLIENT",
	"_CMODE",
	"_CONNECTION",
	"_CONNECTED",
	"_COUNT",
	"_CREATED",
	"_CUPTIME",
	"_HCHANNELS",
	"_HOSTID",
	"_HOSTNAME",
	"_DATE",
	"_DAY",
	"_DLOGS",
	"_DONATE",
	"_DPLUGINS",
	"_DSCRIPTS",
	"_DSETTINGS",
	"_DSTYLES",
	"_EDATE",
	"_EPOCH",
	"_FILE",
	"_GLOBAL",
	"_LATEST",
	"_MAX",
	"_ME",
	"_MODE",
	"_MONTH",
	"_NETWORK",
	"_NICKNAME",
	"_ORDINAL",
	"_PORT",
	"_PRESENT",
	"_REALNAME",
	"_RELEASE",
	"_RVERSION",
	"_SASL",
	"_SCHANNELS",
	"_SCOUNT",
	"_SCRIPT",
	"_SERVER",
	"_SOFTWARE",
	"_SOURCE",
	"_STAMP",
	"_STATUS",
	"_SUPTIME",
	"_TIME",
	"_TOPIC",
	"_UPTIME",
	"_USERS",
	"_UTC",
	"_VERSION",
	"_USERNAME",
	"_WEB",
	"_WHEN",
	"_WINDOW",
	"_WTYPE",
	"_YEAR",
]

def buildTemporaryAliases(gui,window):

	if not config.ENABLE_ALIASES: return
	if not config.ENABLE_BUILT_IN_ALIASES: return
	
	timestamp = datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime(config.TIMESTAMP_FORMAT)
	mytime = datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime("%H:%M:%S")
	mydate = datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime('%m/%d/%Y')
	myedate = datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime('%d/%m/%Y')
	day = datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime('%A')
	month = datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime('%B')
	year = datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime('%Y')
	ordinal = datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime('%d')
	utc_time = datetime.fromtimestamp(datetime.timestamp(datetime.now()),tz=timezone.utc).strftime("%H:%M:%S UTC")

	all_servers = []
	for w in gui.getAllConnectedServerWindows():
		c = w.widget()
		all_servers.append(f"{c.client.server}:{c.client.port}")

	if config.TIMESTAMP_24_HOUR:
		if config.SHOW_TIMESTAMPS_IN_UTC:
			connection_time = datetime.fromtimestamp(window.connection_time,tz=timezone.utc).strftime(config.TIMESTAMP_FORMAT+' UTC %m/%d/%Y')
		else:
			connection_time = datetime.fromtimestamp(window.connection_time).strftime(config.TIMESTAMP_FORMAT+' %m/%d/%Y')
	else:
		if config.SHOW_TIMESTAMPS_IN_UTC:
			connection_time = datetime.fromtimestamp(window.connection_time,tz=timezone.utc).strftime(config.TIMESTAMP_FORMAT+' %p UTC %m/%d/%Y')
		else:
			connection_time = datetime.fromtimestamp(window.connection_time).strftime(config.TIMESTAMP_FORMAT+' %p %m/%d/%Y')

	addTemporaryAlias('_CLIENT',APPLICATION_NAME)
	if window.name in window.client.channelmodes and window.window_type==CHANNEL_WINDOW:
		if window.client.channelmodes[window.name].strip()=='':
			addTemporaryAlias('_CMODE',BLANK_OR_SERVER_WINDOW_SYMBOL)
		else:
			addTemporaryAlias('_CMODE',f"{window.client.channelmodes[window.name]}")
	else:
		addTemporaryAlias('_CMODE',BLANK_OR_SERVER_WINDOW_SYMBOL)
	if window.client.kwargs["ssl"]:
		addTemporaryAlias('_CONNECTION',"SSL/TLS")
	else:
		addTemporaryAlias('_CONNECTION',"TCP/IP")
	addTemporaryAlias('_CONNECTED',' '.join(all_servers))
	if window.window_type==CHANNEL_WINDOW:
		addTemporaryAlias('_COUNT',f"{len(window.nicks)}")
	else:
		if window.window_type==SERVER_WINDOW:
			addTemporaryAlias('_COUNT',f"0")
		else:
			addTemporaryAlias('_COUNT',f"2")
	if window.client.server_created:
		addTemporaryAlias('_CREATED',f"{window.client.server_created}")
	else:
		addTemporaryAlias('_CREATED',"unknown")
	addTemporaryAlias('_CUPTIME',f"{gui.client_uptime}")
	addTemporaryAlias('_HOSTID',f"{window.client.server}:{window.client.port}")
	if hasattr(window.client,"hostname"):
		addTemporaryAlias('_HOSTNAME',window.client.hostname)
	else:
		addTemporaryAlias('_HOSTNAME',f"{window.client.server}:{window.client.port}")
	addTemporaryAlias('_DATE',mydate)
	addTemporaryAlias('_DAY',day)
	addTemporaryAlias('_DLOGS',logs.LOG_DIRECTORY)
	addTemporaryAlias('_DONATE',f"{DONATION_LINK}")
	addTemporaryAlias('_DPLUGINS',plugins.PLUGIN_DIRECTORY)
	addTemporaryAlias('_DSCRIPTS',SCRIPTS_DIRECTORY)
	addTemporaryAlias('_DSETTINGS',config.CONFIG_DIRECTORY)
	addTemporaryAlias('_DSTYLES',styles.STYLE_DIRECTORY)
	addTemporaryAlias('_EDATE',myedate)
	addTemporaryAlias('_EPOCH',f"{datetime.timestamp(datetime.now())}")
	if gui.executed_global:
		addTemporaryAlias('_GLOBAL',f"1")
	else:
		addTemporaryAlias('_GLOBAL',f"0")
	addTemporaryAlias('_LATEST',f"{APPLICATION_DEVELOPMENT}")
	if window.client.max_user_count==0:
		addTemporaryAlias('_MAX',"0")
	else:
		addTemporaryAlias('_MAX',f"{window.client.max_user_count}")
	if window.client.my_hostname!=None:
		addTemporaryAlias('_ME',f"{window.client.my_hostname}")
	else:
		addTemporaryAlias('_ME',f"unknown")
	if window.client.usermodes!='':
		addTemporaryAlias('_MODE',window.client.usermodes)
	else:
		addTemporaryAlias('_MODE',BLANK_OR_SERVER_WINDOW_SYMBOL)
	addTemporaryAlias('_MONTH',month)
	if hasattr(window.client,"network"):
		if window.client.network:
			if window.client.network==config.UNKNOWN_NETWORK_NAME:
				addTemporaryAlias('_NETWORK',"none")
			else:
				addTemporaryAlias('_NETWORK',window.client.network)
		else:
			addTemporaryAlias('_NETWORK',"none")
	else:
		addTemporaryAlias('_NETWORK',"none")
	addTemporaryAlias('_NICKNAME',window.client.nickname)
	addTemporaryAlias('_ORDINAL',ordinal)
	addTemporaryAlias('_PORT',f"{window.client.port}")
	if window.window_type==CHANNEL_WINDOW:
		addTemporaryAlias('_PRESENT'," ".join(window.nicks))
	else:
		addTemporaryAlias('_PRESENT',BLANK_OR_SERVER_WINDOW_SYMBOL)
	addTemporaryAlias('_REALNAME',window.client.realname)
	addTemporaryAlias('_RELEASE',APPLICATION_RELEASE)
	addTemporaryAlias('_RVERSION',APPLICATION_RELEASE_VERSION)
	if window.client.logged_in_via_sasl:
		addTemporaryAlias('_SASL','1')
	else:
		addTemporaryAlias('_SASL','0')
	if window.client.actual_server_channel_count==0:
		if window.client.server_channel_count==0:
			addTemporaryAlias('_SCHANNELS',"0")
			addTemporaryAlias('_HCHANNELS',"0")
		else:
			addTemporaryAlias('_SCHANNELS',f"{window.client.server_channel_count}")
			addTemporaryAlias('_HCHANNELS',"0")
	else:
		diff = window.client.actual_server_channel_count - window.client.server_channel_count
		if window.client.server_channel_count==0:
			addTemporaryAlias('_SCHANNELS',f"{window.client.actual_server_channel_count}")
			addTemporaryAlias('_HCHANNELS',"0")
		else:
			addTemporaryAlias('_SCHANNELS',f"{window.client.server_channel_count}")
			addTemporaryAlias('_HCHANNELS',f"{diff}")
	if window.client.server_user_count==0:
		addTemporaryAlias('_SCOUNT',"0")
	else:
		addTemporaryAlias('_SCOUNT',f"{window.client.server_user_count}")
	addTemporaryAlias('_SERVER',window.client.server)
	if window.client.server_software:
		addTemporaryAlias('_SOFTWARE',f"{window.client.server_software}")
	else:
		addTemporaryAlias('_SOFTWARE',"unknown")
	addTemporaryAlias('_SOURCE',APPLICATION_SOURCE)
	if window.window_type==CHANNEL_WINDOW:
		if window.operator:
			addTemporaryAlias('_STATUS',"operator")
		elif window.voiced:
			addTemporaryAlias('_STATUS',"voiced")
		elif window.owner:
			addTemporaryAlias('_STATUS',"owner")
		elif window.admin:
			addTemporaryAlias('_STATUS',"admin")
		elif window.halfop:
			addTemporaryAlias('_STATUS',"halfop")
		elif window.protected:
			addTemporaryAlias('_STATUS',"protected")
		else:
			addTemporaryAlias('_STATUS',"normal")
	else:
		addTemporaryAlias('_STATUS',"normal")
	addTemporaryAlias('_STAMP',timestamp)
	addTemporaryAlias('_SUPTIME',f"{window.client.uptime}")
	addTemporaryAlias('_TIME',mytime)
	if window.window_type==CHANNEL_WINDOW:
		if window.channel_topic!='':
			addTemporaryAlias('_TOPIC',window.channel_topic)
		else:
			addTemporaryAlias('_TOPIC',BLANK_OR_SERVER_WINDOW_SYMBOL)
	else:
		addTemporaryAlias('_TOPIC',BLANK_OR_SERVER_WINDOW_SYMBOL)
	if hasattr(window,"uptime"):
		addTemporaryAlias('_UPTIME',f"{window.uptime}")
	else:
		addTemporaryAlias('_UPTIME',"0")
	if window.client.server_user_count==0:
		addTemporaryAlias('_USERS',"0")
	else:
		addTemporaryAlias('_USERS',f"{window.client.server_user_count}")
	addTemporaryAlias('_UTC',utc_time)
	addTemporaryAlias('_VERSION',APPLICATION_VERSION)
	addTemporaryAlias('_USERNAME',window.client.username)
	addTemporaryAlias('_WHEN',connection_time)
	addTemporaryAlias('_WINDOW',window.name)
	addTemporaryAlias('_WEB',APPLICATION_WEB)
	if window.window_type==SERVER_WINDOW:
		addTemporaryAlias('_WTYPE',"server")
	elif window.window_type==CHANNEL_WINDOW:
		addTemporaryAlias('_WTYPE',"channel")
	elif window.window_type==PRIVATE_WINDOW:
		addTemporaryAlias('_WTYPE',"private")
	else:
		addTemporaryAlias('_WTYPE',"unknown")
	addTemporaryAlias('_YEAR',year)

def fullInterpolate(gui,window,user_input):
	buildTemporaryAliases(gui,window)

	user_input = interpolateAliases(user_input,window)
	clearTemporaryAliases()
	return user_input

def handleChatCommands(gui,window,user_input):
	retval = executeChatCommands(gui,window,user_input,False)
	clearTemporaryAliases()
	return retval

def handleCommonCommands(gui,window,user_input):
	retval = executeCommonCommands(gui,window,user_input,False)
	clearTemporaryAliases()
	return retval

def handleScriptCommands(gui,window,user_input,line_number,script_id):

	if window.window_type!=SERVER_WINDOW:
		if executeChatCommands(gui,window,user_input,True,line_number,script_id):
			clearTemporaryAliases()
			return True

	retval = executeCommonCommands(gui,window,user_input,True,line_number,script_id)
	clearTemporaryAliases()
	return retval

def check_readable(file):
	if os.path.exists(file) and os.access(file, os.R_OK):
		return file
	else:
		return None

def find_plugin(filename,extension):

	# Check if it's a complete filename
	if os.path.isfile(filename): return check_readable(filename)

	# Look for the script in the scripts directory
	if os.path.isfile(os.path.join(plugins.PLUGIN_DIRECTORY, filename)): return check_readable(os.path.join(plugins.PLUGIN_DIRECTORY, filename))

	if extension!=None:
		efilename = filename + "." + extension

		# Check if it's a complete filename
		if os.path.isfile(efilename): return check_readable(filename)

		# Look for the script in the scripts directory
		if os.path.isfile(os.path.join(plugins.PLUGIN_DIRECTORY, efilename)): return check_readable(os.path.join(plugins.PLUGIN_DIRECTORY, efilename))

		# Still not found? Case insensitive seach
		for root, dirs, files in os.walk(plugins.PLUGIN_DIRECTORY):
			for filename in fnmatch.filter(files, f"{filename}.{extension}"):
				return check_readable(os.path.join(root, filename))

	for root, dirs, files in os.walk(plugins.PLUGIN_DIRECTORY):
		for filename in fnmatch.filter(files, f"{filename}.*"):
			return check_readable(os.path.join(root, filename))

	return None

def find_file_plugin(filename,extension):

	# Check if it's a complete filename
	if os.path.isfile(filename): return check_readable(filename)

	# Look for the script in the plugins directory
	if os.path.isfile(os.path.join(plugins.PLUGIN_DIRECTORY, filename)): return check_readable(os.path.join(plugins.PLUGIN_DIRECTORY, filename))

	# Look for the script in the scripts directory
	if os.path.isfile(os.path.join(SCRIPTS_DIRECTORY, filename)): return check_readable(os.path.join(SCRIPTS_DIRECTORY, filename))

	# Look for the script in the config directory
	if os.path.isfile(os.path.join(config.CONFIG_DIRECTORY, filename)): return check_readable(os.path.join(config.CONFIG_DIRECTORY, filename))

	if config.SEARCH_INSTALL_DIRECTORY_FOR_FILES:
		# Look for the script in the install directory
		if os.path.isfile(os.path.join(INSTALL_DIRECTORY, filename)): return check_readable(os.path.join(INSTALL_DIRECTORY, filename))

	if extension!=None:
		efilename = filename + "." + extension

		# Check if it's a complete filename
		if os.path.isfile(efilename): return check_readable(filename)

		# Look for the script in the scripts directory
		if os.path.isfile(os.path.join(plugins.PLUGIN_DIRECTORY, efilename)): return check_readable(os.path.join(plugins.PLUGIN_DIRECTORY, efilename))

		# Look for the script in the scripts directory
		if os.path.isfile(os.path.join(SCRIPTS_DIRECTORY, efilename)): return check_readable(os.path.join(SCRIPTS_DIRECTORY, efilename))

		# Look for the script in the config directory
		if os.path.isfile(os.path.join(config.CONFIG_DIRECTORY, efilename)): return check_readable(os.path.join(config.CONFIG_DIRECTORY, efilename))

		if config.SEARCH_INSTALL_DIRECTORY_FOR_FILES:
			# Look for the script in the install directory
			if os.path.isfile(os.path.join(INSTALL_DIRECTORY, efilename)): return check_readable(os.path.join(INSTALL_DIRECTORY, efilename))

		# Still not found? Case insensitive seach
		for root, dirs, files in os.walk(plugins.PLUGIN_DIRECTORY):
			for filename in fnmatch.filter(files, f"{filename}.{extension}"):
				return check_readable(os.path.join(root, filename))

		for root, dirs, files in os.walk(SCRIPTS_DIRECTORY):
			for filename in fnmatch.filter(files, f"{filename}.{extension}"):
				return check_readable(os.path.join(root, filename))

		for root, dirs, files in os.walk(config.CONFIG_DIRECTORY):
			for filename in fnmatch.filter(files, f"{filename}.{extension}"):
				return check_readable(os.path.join(root, filename))

		if config.SEARCH_INSTALL_DIRECTORY_FOR_FILES:
			for root, dirs, files in os.walk(INSTALL_DIRECTORY):
				for filename in fnmatch.filter(files, f"{filename}.{extension}"):
					return check_readable(os.path.join(root, filename))

	for root, dirs, files in os.walk(plugins.PLUGIN_DIRECTORY):
		for filename in fnmatch.filter(files, f"{filename}.*"):
			return check_readable(os.path.join(root, filename))

	for root, dirs, files in os.walk(SCRIPTS_DIRECTORY):
		for filename in fnmatch.filter(files, f"{filename}.*"):
			return check_readable(os.path.join(root, filename))

	for root, dirs, files in os.walk(config.CONFIG_DIRECTORY):
		for filename in fnmatch.filter(files, f"{filename}.*"):
			return check_readable(os.path.join(root, filename))

	if config.SEARCH_INSTALL_DIRECTORY_FOR_FILES:
		for root, dirs, files in os.walk(INSTALL_DIRECTORY):
			for filename in fnmatch.filter(files, f"{filename}.*"):
				return check_readable(os.path.join(root, filename))

	return None

def find_script(filename,extension):

	# Check if it's a complete filename
	if os.path.isfile(filename): return check_readable(filename)

	# Look for the script in the scripts directory
	if os.path.isfile(os.path.join(SCRIPTS_DIRECTORY, filename)): return check_readable(os.path.join(SCRIPTS_DIRECTORY, filename))

	if extension!=None:
		efilename = filename + "." + extension

		# Check if it's a complete filename
		if os.path.isfile(efilename): return check_readable(filename)

		# Look for the script in the scripts directory
		if os.path.isfile(os.path.join(SCRIPTS_DIRECTORY, efilename)): return check_readable(os.path.join(SCRIPTS_DIRECTORY, efilename))

		for root, dirs, files in os.walk(SCRIPTS_DIRECTORY):
			for filename in fnmatch.filter(files, f"{filename}.{extension}"):
				return check_readable(os.path.join(root, filename))

def find_style(filename,extension):

	# Check if it's a complete filename
	if os.path.isfile(filename): return check_readable(filename)

	# Look for the script in the scripts directory
	if os.path.isfile(os.path.join(styles.STYLE_DIRECTORY, filename)): return check_readable(os.path.join(styles.STYLE_DIRECTORY, filename))

	if extension!=None:
		efilename = filename + "." + extension

		# Check if it's a complete filename
		if os.path.isfile(efilename): return check_readable(filename)

		# Look for the script in the scripts directory
		if os.path.isfile(os.path.join(styles.STYLE_DIRECTORY, efilename)): return check_readable(os.path.join(styles.STYLE_DIRECTORY, efilename))

		for root, dirs, files in os.walk(styles.STYLE_DIRECTORY):
			for filename in fnmatch.filter(files, f"{filename}.{extension}"):
				return check_readable(os.path.join(root, filename))

def find_file(filename,extension):

	# Check if it's a complete filename
	if os.path.isfile(filename): return check_readable(filename)

	# Look for the script in the scripts directory
	if os.path.isfile(os.path.join(SCRIPTS_DIRECTORY, filename)): return check_readable(os.path.join(SCRIPTS_DIRECTORY, filename))

	# Look for the script in the config directory
	if os.path.isfile(os.path.join(config.CONFIG_DIRECTORY, filename)): return check_readable(os.path.join(config.CONFIG_DIRECTORY, filename))

	if config.SEARCH_INSTALL_DIRECTORY_FOR_FILES:
		# Look for the script in the install directory
		if os.path.isfile(os.path.join(INSTALL_DIRECTORY, filename)): return check_readable(os.path.join(INSTALL_DIRECTORY, filename))

	if extension!=None:
		efilename = filename + "." + extension

		# Check if it's a complete filename
		if os.path.isfile(efilename): return check_readable(filename)

		# Look for the script in the scripts directory
		if os.path.isfile(os.path.join(SCRIPTS_DIRECTORY, efilename)): return check_readable(os.path.join(SCRIPTS_DIRECTORY, efilename))

		# Look for the script in the config directory
		if os.path.isfile(os.path.join(config.CONFIG_DIRECTORY, efilename)): return check_readable(os.path.join(config.CONFIG_DIRECTORY, efilename))

		if config.SEARCH_INSTALL_DIRECTORY_FOR_FILES:
			# Look for the script in the install directory
			if os.path.isfile(os.path.join(INSTALL_DIRECTORY, efilename)): return check_readable(os.path.join(INSTALL_DIRECTORY, efilename))

		# Still not found? Case insensitive seach
		for root, dirs, files in os.walk(SCRIPTS_DIRECTORY):
			for filename in fnmatch.filter(files, f"{filename}.{extension}"):
				return check_readable(os.path.join(root, filename))

		for root, dirs, files in os.walk(config.CONFIG_DIRECTORY):
			for filename in fnmatch.filter(files, f"{filename}.{extension}"):
				return check_readable(os.path.join(root, filename))

		if config.SEARCH_INSTALL_DIRECTORY_FOR_FILES:
			for root, dirs, files in os.walk(INSTALL_DIRECTORY):
				for filename in fnmatch.filter(files, f"{filename}.{extension}"):
					return check_readable(os.path.join(root, filename))

	for root, dirs, files in os.walk(SCRIPTS_DIRECTORY):
		for filename in fnmatch.filter(files, f"{filename}.*"):
			return check_readable(os.path.join(root, filename))

	for root, dirs, files in os.walk(config.CONFIG_DIRECTORY):
		for filename in fnmatch.filter(files, f"{filename}.*"):
			return check_readable(os.path.join(root, filename))

	if config.SEARCH_INSTALL_DIRECTORY_FOR_FILES:
		for root, dirs, files in os.walk(INSTALL_DIRECTORY):
			for filename in fnmatch.filter(files, f"{filename}.*"):
				return check_readable(os.path.join(root, filename))

	return None

def is_valid_macro_name(name):
	for c in AUTOCOMPLETE:
		if c.casefold()==config.ISSUE_COMMAND_SYMBOL+name.casefold(): return False
	if contains_punctuation(name): return False
	if ' ' in name: return False
	return True

def is_valid_alias_name(name):
	if contains_punctuation(name): return False
	if ' ' in name: return False
	return True

def does_macro_name_exist(name):
	for c in USER_MACROS:
		if USER_MACROS[c].name.casefold()==name.casefold(): return True
	return False

def list_all_macros():
	ret = []
	for m in USER_MACROS:
		name = USER_MACROS[m].name
		script = USER_MACROS[m].script
		if m in MACRO_HELP:
			if m in MACRO_USAGE:
				ret.append(MACRO_USAGE[m]+" - "+MACRO_HELP[m])
			else:
				ret.append(config.ISSUE_COMMAND_SYMBOL+name+" - "+MACRO_HELP[m])
		else:
			if m in MACRO_USAGE:
				ret.append(MACRO_USAGE[m]+f" - Executes script \"{script}\"")
			else:
				ret.append(config.ISSUE_COMMAND_SYMBOL+name+f" - Executes script \"{script}\"")
	return ret

def connect_to_irc(gui,window,host,port=6667,password=None,ssl=False,reconnect=False,execute=False):
	try:
		port = int(port)
	except:
		t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
		window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
		return True
	USER.load_user(USER.USER_FILE)
	hostid = f"{host}:{port}"
	if hostid in USER.SASL and config.ALWAYS_USE_SASL_LOGINS:
		sasl_username = USER.SASL[hostid][0]
		sasl_password = USER.SASL[hostid][1]
	else:
		sasl_username = None
		sasl_password = None
	if hostid in USER.PROFILES and config.ALWAYS_USE_SERVER_PROFILES:
		nick = USER.PROFILES[hostid][0]
		alternate = USER.PROFILES[hostid][1]
		username = USER.PROFILES[hostid][2]
		realname = USER.PROFILES[hostid][3]
	else:
		nick = USER.NICKNAME
		alternate = USER.ALTERNATE
		username = USER.USERNAME
		realname = USER.REALNAME

	if len(nick.strip())==0 or len(username.strip())==0 or len(realname.strip())==0:
		t = Message(ERROR_MESSAGE,'',f"Missing user information for server connection!")
		window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
		return True

	i = ConnectInfo(
		nick,
		alternate,
		username,
		realname,
		host,
		port,
		password,
		reconnect,
		ssl,
		execute, # execute script
		sasl_username,
		sasl_password,
	)
	gui.connectToIrc(i)

def exit_from_command(gui):
	gui.close()

def check_for_sane_values(setting,value):

	if type(value)==type(1):
		if value<0: return INVALID_NEGATIVE

	if not setting in (
		"mdi_workspace_background",
		"subwindow_background",
	):
		if type(value)==type('') and value.strip()=='':
			return INVALID_BLANK

	if setting=="fetch_accelerate_trigger":
		if value<25: return INVALID_TOO_SMALL
		if value>200: return INVALID_TOO_BIG

	if setting=="fetch_user_data_frequency":
		if value<2: return INVALID_TOO_SMALL
		if value>60: return INVALID_TOO_BIG

	if setting=="query_command_timeout_milliseconds":
		if value<MINIMUM_QUERY_TIMEOUT:
			return INVALID_TOO_SMALL
		if value>MAXIMUM_QUERY_TIMEOUT:
			return INVALID_TOO_BIG

	if setting=="chat_message_max_length":
		if value<MINIMUM_CHAT_LENGTH_TRIGGER:
			return INVALID_TOO_SMALL

	if setting=="minimum_application_font_point_size":
		if value<MINIMUM_FONT_POINT_SIZE:
			return INVALID_TOO_SMALL

	if setting=="userlist_width_in_characters":
		if value<MINIMUM_USERLIST_WIDTH:
			return INVALID_TOO_SMALL
		
	if setting in (
		"channel_list_refresh_interval",
		"systray_notification_speed",
		"intermittent_log_save_interval",
		"autoaway_time",
		"twisted_irc_client_heartbeat",
		"windowbar_unread_message_animation_length",
		"cursor_blink_rate",
		"script_thread_quit_timeout",
		"connection_timeout",
		"maximum_loaded_log_size",
		"levenshtein_distance",
		"maximum_insert_file_depth",
		"input_widget_cursor_width",
		"fetch_user_data_frequency",
		"nick_attempts_during_registration",
		"subwindow_snap_distance",
		"subwindow_snap_drag_distance_trigger",
		"subwindow_resize_edge_margin",
		"maximum_log_view_size",
		"large_log_warning_size",
		"command_history_length",
	):
		if value == 0:
			return INVALID_ZERO

	if setting=="maximum_log_view_size":
		if value>MAXIMUM_LOG_VIEW_SIZE:
			return INVALID_TOO_BIG

	if setting=="levenshtein_distance":
		if value>MAXIMUM_LEVENSHTEIN:
			return INVALID_TOO_BIG

	if setting=="nick_attempts_during_registration":
		if value>MAXIMUM_NICK_ATTEMPTS:
			return INVALID_TOO_BIG

	if setting=="fallback_decoding_type_for_incoming_data":
		v = "hello world"
		try:
			v1 = v.encode(value)
		except:
			return INVALID_CODEC
		try:
			v2 = v1.decode(value)
		except:
			return INVALID_CODEC
		if v!=v2: return INVALID_CODEC

	if setting=="decoding_type_for_incoming_data":
		v = "hello world"
		try:
			v1 = v.encode(value)
		except:
			return INVALID_CODEC
		try:
			v2 = v1.decode(value)
		except:
			return INVALID_CODEC
		if v!=v2: return INVALID_CODEC

	if setting=="windowbar_sorting":
		v = ["creation","reverse","alpha","ralpha"]
		if not value.casefold() in v: return INVALID_SORTING

	if setting=="bad_nickname_fallback":
		if len(value)>=9:
			return INVALID_NICK_LENGTH
		if value[0].isdigit():
			return INVALID_NICK_NUMBER
		if not is_allowed_nickname(value) and config.PREVENT_ILLEGAL_NICKNAMES:
			return INVALID_NICK

	if setting=="mdi_background_image_style":
		if value.casefold()!="center" and value.casefold()!="scale" and value.casefold()!="tile": return INVALID_MDI_STYLE

	if setting=="alias_interpolation_symbol":
		if "*" in value: return INVALID_VALUE
		if "<" in value: return INVALID_VALUE
		if ">" in value: return INVALID_VALUE
		if "\\" in value: return INVALID_VALUE
		if "~" in value: return INVALID_VALUE
		if "/" in value: return INVALID_VALUE

	if setting=="issue_command_symbol":
		if "*" in value: return INVALID_VALUE
		if "<" in value: return INVALID_VALUE
		if ">" in value: return INVALID_VALUE
		if "~" in value: return INVALID_VALUE
		if "/" in value and value!="/": return INVALID_VALUE

	if setting=="mdi_workspace_background":
		if value=="": return ALL_VALID_SETTINGS
		if not os.path.isfile(value): return INVALID_IMAGE
		pixmap = QPixmap()
		if not pixmap.load(value): return INVALID_IMAGE
		if pixmap.isNull(): return INVALID_IMAGE

	if setting=="subwindow_background":
		if value=="": return ALL_VALID_SETTINGS
		if not os.path.isfile(value): return INVALID_IMAGE
		pixmap = QPixmap()
		if not pixmap.load(value): return INVALID_IMAGE
		if pixmap.isNull(): return INVALID_IMAGE

	if setting=="qt_window_style":
		if not value in QT_STYLES: return INVALID_STYLE

	if setting=="windowbar_justify":
		if value.casefold()!="left" and value.casefold()!="right" and value.casefold()!="center": return INVALID_JUSTIFY

	if setting=="menubar_justify":
		if value.casefold()!="left" and value.casefold()!="right" and value.casefold()!="center": return INVALID_JUSTIFY

	if setting=="syntax_nickname_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="syntax_shortcode_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="syntax_alias_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="syntax_background_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="syntax_foreground_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="syntax_channel_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="syntax_command_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="syntax_comment_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="spellcheck_underline_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="syntax_script_only_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="syntax_operator_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="default_spellcheck_language":
		v = ["en","fr","es","de","pt","it","nl","ru"]
		if not value.casefold() in v: return INVALID_LANGUAGE

	v = ["bold","italic"]
	if setting=="syntax_comment_style":
		for e in value.split():
			if e.casefold() in v: continue
			return INVALID_TEXT_STYLE

	if setting=="syntax_command_style":
		for e in value.split():
			if e.casefold() in v: continue
			return INVALID_TEXT_STYLE

	if setting=="syntax_channel_style":
		for e in value.split():
			if e.casefold() in v: continue
			return INVALID_TEXT_STYLE

	if setting=="syntax_alias_style":
		for e in value.split():
			if e.casefold() in v: continue
			return INVALID_TEXT_STYLE

	if setting=="syntax_script_only_style":
		for e in value.split():
			if e.casefold() in v: continue
			return INVALID_TEXT_STYLE

	if setting=="syntax_operator_style":
		for e in value.split():
			if e.casefold() in v: continue
			return INVALID_TEXT_STYLE

	if setting=="syntax_nickname_style":
		for e in value.split():
			if e.casefold() in v: continue
			return INVALID_TEXT_STYLE

	if setting=="syntax_shortcode_style":
		for e in value.split():
			if e.casefold() in v: continue
			return INVALID_TEXT_STYLE

	if setting=="subwindow_order":
		v = ["creation","stacking","activation"]
		if not value.casefold() in v: return INVALID_ORDER

	if setting=="sound_notification_file":
		efilename = find_file(value,"wav")
		if efilename!=None:
			if not is_wav_file(efilename): return INVALID_SOUND
		else:
			return INVALID_SOUND

	if setting=="timestamp_format":
		sample = datetime(2025, 10, 29, 14, 30, 0)
		try:
			rendered = sample.strftime(value)
			datetime.strptime(rendered, value)
		except ValueError:
			return INVALID_TIME

	if setting=="userlist_operator_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="userlist_voiced_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="userlist_owner_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="userlist_admin_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="userlist_halfop_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	if setting=="userlist_protected_color":
		if not QColor(value).isValid(): return INVALID_COLOR

	return ALL_VALID_SETTINGS

def list_scripts():
	file_paths = []
	for root, _, files in os.walk(SCRIPTS_DIRECTORY):
		for file in files:
			file_paths.append(os.path.basename(os.path.join(root, file)))
	file_paths = list(set(file_paths))
	return file_paths

def list_files():
	file_paths = []
	for root, _, files in os.walk(SCRIPTS_DIRECTORY):
		for file in files:
			file_paths.append(os.path.join(root, file))
	for root, _, files in os.walk(CONFIG_DIRECTORY):
		for file in files:
			file_paths.append(os.path.join(root, file))
	if config.SEARCH_INSTALL_DIRECTORY_FOR_FILES:
		for root, _, files in os.walk(INSTALL_DIRECTORY):
			for file in files:
				file_paths.append(os.path.join(root, file))
	file_paths = list(set(file_paths))
	return file_paths

def dumpAllConfig(window,count,results):
	t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {count} config settings")
	window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
	for t in results:
		window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
	t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"End config search results")
	window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

def display_find_files(window,target):
	if config.SEARCH_INSTALL_DIRECTORY_FOR_FILES: QApplication.setOverrideCursor(Qt.WaitCursor)
	found = []
	for f in list_files():
		b = os.path.basename(f)
		if fnmatch.fnmatch(b, f"{target}"): found.append(b)

	count = len(found)
	t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {count} files")
	window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
	for f in found:
		t = Message(SYSTEM_MESSAGE,'',f"{f}")
		window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
	t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"End file search results")
	window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
	if config.SEARCH_INSTALL_DIRECTORY_FOR_FILES: QApplication.restoreOverrideCursor()

def executeChatCommands(gui,window,user_input,is_script,line_number=0,script_id=None):

	buildTemporaryAliases(gui,window)
	if is_script==False:
		if config.INTERPOLATE_ALIASES_INTO_INPUT==True:
			user_input = interpolateAliases(user_input,window)
	else:
		user_input = interpolateAliases(user_input,window)

	user_input = user_input.strip()
	tokens = user_input.split()

	if is_script:
		if script_id!=None:
			if hasattr(gui.scripts[script_id],"filename"):
				if gui.scripts[script_id].filename==None:
					script_file = 'script'
				else:
					script_file = os.path.basename(gui.scripts[script_id].filename)
			else:
				script_file = 'command'
			if is_halting(script_id): return True

	# |---------|
	# | /reload |
	# |---------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'reload' and len(tokens)==1:
			t = Message(SYSTEM_MESSAGE,'',"Reloading and applying configuration settings...")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: gui.reload_settings())
			return True

	# |--------|
	# | /close |
	# |--------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'close' and len(tokens)==1:
			w = gui.getSubWindow(window.name,window.client)
			w.close()
			gui.buildWindowbar()
			return True

	# |-------|
	# | /show |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'show' and len(tokens)==1:
			w = gui.getSubWindow(window.name,window.client)
			w.show()
			gui.buildWindowbar()
			return True

	# |-------|
	# | /hide |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'hide' and len(tokens)==1:
			w = gui.getSubWindow(window.name,window.client)
			w.hide()
			gui.buildWindowbar()
			return True

	# |--------|
	# | /clear |
	# |--------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'clear' and len(tokens)==1:
			window.clearChat()
			return True

	# |---------|
	# | /invite |
	# |---------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'invite' and len(tokens)==2:
			if window.name[:1]=='#' or window.name[:1]=='&' or window.name[:1]=='!' or window.name[:1]=='+':
				tokens.pop(0)
				user = tokens.pop(0)
				window.client.sendLine(f"INVITE {user} {window.name}")
				return True
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}invite: You can't invite a user to a private chat")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"You can't invite a user to a private chat")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

	# |-------|
	# | /kick |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'kick' and len(tokens)>=2:
			tokens.pop(0)
			if tokens[0][:1]=='#' or tokens[0][:1]=='&' or tokens[0][:1]=='!' or tokens[0][:1]=='+':
				# It's a channel, so do nothing; this will be handled
				# by handleCommonCommands()
				pass
			else:
				# If the current window is a channel, try to set the mode
				# on that channel; if not, then this will be handled
				# by handleCommonCommands()
				if window.name[:1]=='#' or window.name[:1]=='&' or window.name[:1]=='!' or window.name[:1]=='+':
					channel = window.name
					target = tokens.pop(0)

					if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
					if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

					msg = ' '.join(tokens)
					if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown and window.use_markdown: msg = markdown_to_irc(msg)
					if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
					if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
					if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
					if len(msg.strip())==0: msg = None
					window.client.kick(channel,target,msg)
					return True
				else:
					pass

	# |-------|
	# | /mode |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'mode' and len(tokens)>=2:
			tokens.pop(0)
			if tokens[0][:1]=='#':
				# It's a channel, so do nothing; this will be handled
				# by handleCommonCommands()
				pass
			else:
				# If the current window is a channel, try to set the mode
				# on that channel; if not, then this will be handled
				# by handleCommonCommands()
				if window.name[:1]=='#' or window.name[:1]=='&' or window.name[:1]=='!' or window.name[:1]=='+':
					target = window.name
					mode = ' '.join(tokens)
					window.client.sendLine(f"MODE {target} {mode}")
					return True
				else:
					pass

	# |-----|
	# | /me |
	# |-----|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'me' and len(tokens)>=2:
			tokens.pop(0)
			msg = ' '.join(tokens)
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			window.client.describe(window.name,msg)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'me':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"me MESSAGE")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"me MESSAGE")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /topic |
	# |--------|
	# The version of the command allows the user to omit the
	# channel name in the command, much like with /part
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'topic' and len(tokens)>=2:
			tokens.pop(0)
			if tokens[0][:1]=='#' or tokens[0][:1]=='&' or tokens[0][:1]=='!' or tokens[0][:1]=='+':
				# It's a channel, so do nothing; this will be handled
				# by handleCommonCommands()
				pass
			else:
				# Check to make sure that we're trying to set a topic on
				# a channel window and not a private message window
				if window.name[:1]=='#' or window.name[:1]=='&' or window.name[:1]=='!' or window.name[:1]=='+':
					channel = window.name
					msg = ' '.join(tokens)
					if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown and window.use_markdown: msg = markdown_to_irc(msg)
					if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
					if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
					if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
					window.client.topic(channel,msg)
					return True
				else:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}topic: Can't set topic for a private chat")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',"Can't set topic for a private message")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
	
	# |-------|
	# | /part |
	# |-------|
	# This version of the command allows the user to omit the channel
	# name in the command, with the channel name being the name of
	# the chat window it was issued from
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'part' and len(tokens)==1:
			w = gui.getSubWindow(window.name,window.client)
			if w:
				c = w.widget()
				c.close()
				gui.buildWindowsMenu()
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"part: Channel \"{window.name}\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Channel \"{window.name}\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'part' and len(tokens)>=2:
			tokens.pop(0)
			if tokens[0][:1]=='#' or tokens[0][:1]=='&' or tokens[0][:1]=='!' or tokens[0][:1]=='+':
				# It's a channel, so do nothing; this will be handled
				# by handleCommonCommands()
				return False
			else:
				# Channel name hasn't been passed, it must be a message
				msg = ' '.join(tokens)
				w = gui.getSubWindow(window.name,window.client)
				if w:
					c = w.widget()
					c.part_message = msg
					c.close()
					gui.buildWindowsMenu()
				else:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"part: Channel \"{window.name}\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"Channel \"{window.name}\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True
	return False

def executeCommonCommands(gui,window,user_input,is_script,line_number=0,script_id=None):

	# Build temporary aliases for interpolation
	buildTemporaryAliases(gui,window)

	# Interpolate aliases into input
	if is_script==False:
		if config.INTERPOLATE_ALIASES_INTO_INPUT==True:
			user_input = interpolateAliases(user_input,window)
	else:
		user_input = interpolateAliases(user_input,window)

	# Strip leading and trailing whitespace from input
	user_input = user_input.strip()

	# Tokenize input
	tokens = user_input.split()

	# Set some variables for error message display. Error
	# messages are different for commands running in scripts,
	# compared to commands running as input from the text
	# input widget.
	if script_id!=None:
		if hasattr(gui.scripts[script_id],"filename"):
			if gui.scripts[script_id].filename==None:
				script_file = 'script'
			else:
				script_file = os.path.basename(gui.scripts[script_id].filename)
		else:
			script_file = 'command'
		if is_halting(script_id): return True

	# |---------------|
	# | Insert macros |
	# |---------------|
	#
	# This is kind of a hack. It steps through the macro list, and
	# every time it sees a "set" macro, it swaps out the macro'd
	# command with a call to "/script" with the script set in the
	# macro declaration.
	#
	if config.ENABLE_SCRIPTING_ENGINE:
		for c in USER_MACROS:
			a = USER_MACROS[c]
			symbol = config.ISSUE_COMMAND_SYMBOL+a.name
			if len(tokens)>=1:
				if tokens[0]==symbol:
					tokens.pop(0)
					if len(tokens)>0:
						args = ' '.join(tokens)
						user_input = f"{config.ISSUE_COMMAND_SYMBOL}script {a.script} {args}"
						tokens = user_input.split()
					else:
						user_input = f"{config.ISSUE_COMMAND_SYMBOL}script {a.script}"
						tokens = user_input.split()

	# |----------|
	# | /uncolor |
	# |----------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'uncolor':
			if not config.SHOW_COLORS_IN_USERLISTS and not config.HIGHLIGHT_NICKS_IN_CHAT:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}uncolor: Nickname colors have been disabled in settings")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Nickname colors have been disabled in settings")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'uncolor' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)

			# Try and find the target's hostmask, if we know it
			user_hostmask = None
			if target in window.hostmasks: user_hostmask = window.hostmasks[target]
			if user_hostmask == None:
				if window.client in gui.hostmasks:
					for e in gui.hostmasks[window.client]:
						if e[0]==target: user_hostmask = e[1]

			# Make sure the nickname has a color set
			color = window.getNicknameColor(target,user_hostmask)
			if color==None:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}color: \"{target}\" doesn't currently have a color")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Unrecognized nickname. Please use a \"visible\" nickname")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			# Clean the target's color, if one is set
			window.clearNicknameColor(target,user_hostmask)

			# Re-render chats
			if config.AUTOMATICALLY_RERENDER_CHAT:
				wins = window.parent.getAllConnectedChatWindows(window.client)
				for w in wins:
					c = w.widget()
					if c.rerendered_chat!=False:
						c.rerendered_chat = False
						c.force_chat_log_rerender = c.uptime + random.randint(MIN_RERENDER_TIME_COLORCHANGE,MAX_RERENDER_TIME_COLORCHANGE)

			if not is_script:
				t = Message(SYSTEM_MESSAGE,'',f"\"{target}\"'s color has been removed")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'uncolor':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"uncolor NICKNAME")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"uncolor NICKNAME")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /color |
	# |--------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'color':
			if not config.SHOW_COLORS_IN_USERLISTS and not config.HIGHLIGHT_NICKS_IN_CHAT:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}color: Nickname colors have been disabled in settings")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Nickname colors have been disabled in settings")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'color' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)

			# Make sure we can "see" the nickname
			if not target in window.client.all_visible_nicknames:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}color: Unrecognized nickname. Please use a \"visible\" nickname")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Unrecognized nickname. Please use a \"visible\" nickname")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			# Try and find the target's hostmask, if we know it
			user_hostmask = None
			if target in window.hostmasks: user_hostmask = window.hostmasks[target]
			if user_hostmask == None:
				if window.client in gui.hostmasks:
					for e in gui.hostmasks[window.client]:
						if e[0]==target: user_hostmask = e[1]

			# Get the target's color, if one was not provided
			color = window.getNicknameColor(target,user_hostmask)
			if color!=None:
				newcolor = QColorDialog.getColor(QColor(color))
			else:
				newcolor = QColorDialog.getColor(QColor(window.getForegroundColor()))

			#  If it's a valid color, set it
			if newcolor.isValid():
				window.setNicknameColor(target,user_hostmask,newcolor)

				# Re-render chats
				if config.AUTOMATICALLY_RERENDER_CHAT:
					wins = window.parent.getAllConnectedChatWindows(window.client)
					for w in wins:
						c = w.widget()
						if c.rerendered_chat!=False:
							c.rerendered_chat = False
							c.force_chat_log_rerender = c.uptime + random.randint(MIN_RERENDER_TIME_COLORCHANGE,MAX_RERENDER_TIME_COLORCHANGE)

				if not is_script:
					t = Message(SYSTEM_MESSAGE,'',f"\"{target}\" is now colored with \"{newcolor.name()}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'color' and len(tokens)==3:
			tokens.pop(0)
			target = tokens.pop(0)
			color = tokens.pop(0)

			# Make sure we can "see" the nickname
			if not target in window.client.all_visible_nicknames:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}color: Unrecognized nickname. Please use a \"visible\" nickname")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Unrecognized nickname. Please use a \"visible\" nickname")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			# Make sure the provided color is valid
			if not QColor(color).isValid():
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"color: \"{color}\" is not a valid color")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{color}\" is not a valid color")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			# Try and find the target's hostmask, if we know it
			user_hostmask = None
			if target in window.hostmasks: user_hostmask = window.hostmasks[target]
			if user_hostmask == None:
				if window.client in gui.hostmasks:
					for e in gui.hostmasks[window.client]:
						if e[0]==target: user_hostmask = e[1]

			# Set the target's color
			window.setNicknameColor(target,user_hostmask,color)

			# Re-render chats
			if config.AUTOMATICALLY_RERENDER_CHAT:
				wins = window.parent.getAllConnectedChatWindows(window.client)
				for w in wins:
					c = w.widget()
					if c.rerendered_chat!=False:
						c.rerendered_chat = False
						c.force_chat_log_rerender = c.uptime + random.randint(MIN_RERENDER_TIME_COLORCHANGE,MAX_RERENDER_TIME_COLORCHANGE)

			if not is_script:
				t = Message(SYSTEM_MESSAGE,'',f"\"{target}\" is now colored with color \"{color}\"")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'color':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"color NICKNAME [COLOR]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"color NICKNAME [COLOR]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /ping |
	# |-------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'ping' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0).casefold()

			window.sendCTCPPing(target)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'ping':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"ping NICKNAME")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"ping NICKNAME")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-----|
	# | /op |
	# |-----|
	if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'op' and len(tokens)>=3:
		tokens.pop(0)
		if (tokens[0][:1]=='#' or tokens[0][:1]=='&' or tokens[0][:1]=='!' or tokens[0][:1]=='+') and len(tokens)>=2:
			target = tokens.pop(0)
		else:
			if window.window_type==CHANNEL_WINDOW:
				target = window.name
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}op: Missing a channel target")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Missing a channel target")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
		uchunk = [tokens[i:i + 5] for i in range(0, len(tokens), 5)]
		if len(uchunk)>1:
			e = uchunk.pop(0)
			window.client.sendLine(f"MODE {target} +{"o" * len(e)} {' '.join(e)}")
			for e in uchunk:
				window.client.batch.append(f"MODE {target} +{"o" * len(e)} {' '.join(e)}")
		else:
			for e in uchunk:
				window.client.sendLine(f"MODE {target} +{"o" * len(e)} {' '.join(e)}")
		return True
	elif tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'op' and len(tokens)>=2:
		if window.window_type==CHANNEL_WINDOW:
			tokens.pop(0)
			if (tokens[0][:1]=='#' or tokens[0][:1]=='&' or tokens[0][:1]=='!' or tokens[0][:1]=='+') and len(tokens)>=2:
				target = tokens.pop(0)
			else:
				target = window.name
			uchunk = [tokens[i:i + 5] for i in range(0, len(tokens), 5)]
			if len(uchunk)>1:
				e = uchunk.pop(0)
				window.client.sendLine(f"MODE {target} +{"o" * len(e)} {' '.join(e)}")
				for e in uchunk:
					window.client.batch.append(f"MODE {target} +{"o" * len(e)} {' '.join(e)}")
			else:
				for e in uchunk:
					window.client.sendLine(f"MODE {target} +{"o" * len(e)} {' '.join(e)}")
			return True
		else:
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}op: Missing necessary arguments")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',f"{config.ISSUE_COMMAND_SYMBOL}op CHANNEL NICKNAME [NICKNAME...]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /deop |
	# |-------|
	if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'deop' and len(tokens)>=3:
		tokens.pop(0)
		if (tokens[0][:1]=='#' or tokens[0][:1]=='&' or tokens[0][:1]=='!' or tokens[0][:1]=='+') and len(tokens)>=2:
			target = tokens.pop(0)
		else:
			if window.window_type==CHANNEL_WINDOW:
				target = window.name
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}op: Missing a channel target")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Missing a channel target")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
		uchunk = [tokens[i:i + 5] for i in range(0, len(tokens), 5)]
		uchunk = [tokens[i:i + 5] for i in range(0, len(tokens), 5)]
		if len(uchunk)>1:
			e = uchunk.pop(0)
			window.client.sendLine(f"MODE {target} -{"o" * len(e)} {' '.join(e)}")
			for e in uchunk:
				window.client.batch.append(f"MODE {target} -{"o" * len(e)} {' '.join(e)}")
		else:
			for e in uchunk:
				window.client.sendLine(f"MODE {target} -{"o" * len(e)} {' '.join(e)}")
		return True
	elif tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'deop' and len(tokens)>=2:
		if window.window_type==CHANNEL_WINDOW:
			tokens.pop(0)
			if (tokens[0][:1]=='#' or tokens[0][:1]=='&' or tokens[0][:1]=='!' or tokens[0][:1]=='+') and len(tokens)>=2:
				target = tokens.pop(0)
			else:
				target = window.name
			uchunk = [tokens[i:i + 5] for i in range(0, len(tokens), 5)]
			if len(uchunk)>1:
				e = uchunk.pop(0)
				window.client.sendLine(f"MODE {target} -{"o" * len(e)} {' '.join(e)}")
				for e in uchunk:
					window.client.batch.append(f"MODE {target} -{"o" * len(e)} {' '.join(e)}")
			else:
				for e in uchunk:
					window.client.sendLine(f"MODE {target} -{"o" * len(e)} {' '.join(e)}")
			return True
		else:
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}deop: Missing necessary arguments")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',f"{config.ISSUE_COMMAND_SYMBOL}deop CHANNEL NICKNAME [NICKNAME...]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /voice |
	# |--------|
	if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'voice' and len(tokens)>=3:
		tokens.pop(0)
		if (tokens[0][:1]=='#' or tokens[0][:1]=='&' or tokens[0][:1]=='!' or tokens[0][:1]=='+') and len(tokens)>=2:
			target = tokens.pop(0)
		else:
			if window.window_type==CHANNEL_WINDOW:
				target = window.name
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}op: Missing a channel target")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Missing a channel target")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
		uchunk = [tokens[i:i + 5] for i in range(0, len(tokens), 5)]
		if len(uchunk)>1:
			e = uchunk.pop(0)
			window.client.sendLine(f"MODE {target} +{"v" * len(e)} {' '.join(e)}")
			for e in uchunk:
				window.client.batch.append(f"MODE {target} +{"v" * len(e)} {' '.join(e)}")
		else:
			for e in uchunk:
				window.client.sendLine(f"MODE {target} +{"v" * len(e)} {' '.join(e)}")
		return True
	elif tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'voice' and len(tokens)>=2:
		if window.window_type==CHANNEL_WINDOW:
			tokens.pop(0)
			if (tokens[0][:1]=='#' or tokens[0][:1]=='&' or tokens[0][:1]=='!' or tokens[0][:1]=='+') and len(tokens)>=2:
				target = tokens.pop(0)
			else:
				target = window.name
			uchunk = [tokens[i:i + 5] for i in range(0, len(tokens), 5)]
			if len(uchunk)>1:
				e = uchunk.pop(0)
				window.client.sendLine(f"MODE {target} +{"v" * len(e)} {' '.join(e)}")
				for e in uchunk:
					window.client.batch.append(f"MODE {target} +{"v" * len(e)} {' '.join(e)}")
			else:
				for e in uchunk:
					window.client.sendLine(f"MODE {target} +{"v" * len(e)} {' '.join(e)}")
			return True
		else:
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}voice: Missing necessary arguments")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',f"{config.ISSUE_COMMAND_SYMBOL}voice CHANNEL NICKNAME [NICKNAME...]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |----------|
	# | /devoice |
	# |----------|
	if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'devoice' and len(tokens)>=3:
		tokens.pop(0)
		if (tokens[0][:1]=='#' or tokens[0][:1]=='&' or tokens[0][:1]=='!' or tokens[0][:1]=='+') and len(tokens)>=2:
			target = tokens.pop(0)
		else:
			if window.window_type==CHANNEL_WINDOW:
				target = window.name
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}op: Missing a channel target")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Missing a channel target")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
		uchunk = [tokens[i:i + 5] for i in range(0, len(tokens), 5)]
		if len(uchunk)>1:
			e = uchunk.pop(0)
			window.client.sendLine(f"MODE {target} -{"v" * len(e)} {' '.join(e)}")
			for e in uchunk:
				window.client.batch.append(f"MODE {target} -{"v" * len(e)} {' '.join(e)}")
		else:
			for e in uchunk:
				window.client.sendLine(f"MODE {target} -{"v" * len(e)} {' '.join(e)}")
		return True
	elif tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'devoice' and len(tokens)>=2:
		if window.window_type==CHANNEL_WINDOW:
			tokens.pop(0)
			if (tokens[0][:1]=='#' or tokens[0][:1]=='&' or tokens[0][:1]=='!' or tokens[0][:1]=='+') and len(tokens)>=2:
				target = tokens.pop(0)
			else:
				target = window.name
			uchunk = [tokens[i:i + 5] for i in range(0, len(tokens), 5)]
			if len(uchunk)>1:
				e = uchunk.pop(0)
				window.client.sendLine(f"MODE {target} -{"v" * len(e)} {' '.join(e)}")
				for e in uchunk:
					window.client.batch.append(f"MODE {target} -{"v" * len(e)} {' '.join(e)}")
			else:
				for e in uchunk:
					window.client.sendLine(f"MODE {target} -{"v" * len(e)} {' '.join(e)}")
			return True
		else:
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}devoice: Missing necessary arguments")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',f"{config.ISSUE_COMMAND_SYMBOL}devoice CHANNEL NICKNAME [NICKNAME...]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |---------|
	# | /toggle |
	# |---------|
	if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'toggle' and len(tokens)==2:
		tokens.pop(0)
		setting = tokens.pop(0)

		if setting.casefold()=="protect" or setting.casefold()=="protection":
			if config.COMMAND_ERROR_PROTECTION:
				config.COMMAND_ERROR_PROTECTION = False
				if not is_script: t = Message(SYSTEM_MESSAGE,'',"Command input protection has been turned off")
			else:
				config.COMMAND_ERROR_PROTECTION = True
				if not is_script: t = Message(SYSTEM_MESSAGE,'',"Command input protection has been turned on")
			config.save_settings(config.CONFIG_FILE)
			gui.buildSettingsMenu()
			gui.rebuildAllInputMenus()
			if not is_script: window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if setting.casefold()=="markdown" or setting.casefold()=="merkdown":
			if config.ENABLE_MARKDOWN_MARKUP:
				config.ENABLE_MARKDOWN_MARKUP = False
				if not is_script: t = Message(SYSTEM_MESSAGE,'',"Markdown input has been turned off")
			else:
				config.ENABLE_MARKDOWN_MARKUP = True
				if not is_script: t = Message(SYSTEM_MESSAGE,'',"Markdown input has been turned on")
			config.save_settings(config.CONFIG_FILE)
			gui.buildSettingsMenu()
			gui.rebuildAllInputMenus()
			if not is_script: window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if setting.casefold()=="color" or setting.casefold()=="colors" :
			if config.ENABLE_IRC_COLOR_MARKUP:
				config.ENABLE_IRC_COLOR_MARKUP = False
				if not is_script: t = Message(SYSTEM_MESSAGE,'',"IRC color input has been turned off")
			else:
				config.ENABLE_IRC_COLOR_MARKUP = True
				if not is_script: t = Message(SYSTEM_MESSAGE,'',"IRC color input has been turned on")
			config.save_settings(config.CONFIG_FILE)
			gui.buildSettingsMenu()
			gui.rebuildAllInputMenus()
			if not is_script: window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if setting.casefold()=="emoji" or setting.casefold()=="emojis" :
			if config.ENABLE_EMOJI_SHORTCODES:
				config.ENABLE_EMOJI_SHORTCODES = False
				if not is_script: t = Message(SYSTEM_MESSAGE,'',"Emoji shortcode input has been turned off")
			else:
				config.ENABLE_EMOJI_SHORTCODES = True
				if not is_script: t = Message(SYSTEM_MESSAGE,'',"Emoji shortcode input has been turned on")
			config.save_settings(config.CONFIG_FILE)
			gui.buildSettingsMenu()
			gui.rebuildAllInputMenus()
			if not is_script: window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if setting.casefold()=="asciimoji" or setting.casefold()=="asciimojis" :
			if config.ENABLE_ASCIIMOJI_SHORTCODES:
				config.ENABLE_ASCIIMOJI_SHORTCODES = False
				if not is_script: t = Message(SYSTEM_MESSAGE,'',"ASCIImoji shortcode input has been turned off")
			else:
				config.ENABLE_ASCIIMOJI_SHORTCODES = True
				if not is_script: t = Message(SYSTEM_MESSAGE,'',"ASCIImoji shortcode input has been turned on")
			config.save_settings(config.CONFIG_FILE)
			gui.buildSettingsMenu()
			gui.rebuildAllInputMenus()
			if not is_script: window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if setting.casefold()=="audio":
			if config.SOUND_NOTIFICATIONS:
				config.SOUND_NOTIFICATIONS = False
				if not is_script: t = Message(SYSTEM_MESSAGE,'',"Audio notifications have been turned off")
			else:
				config.SOUND_NOTIFICATIONS = True
				if not is_script: t = Message(SYSTEM_MESSAGE,'',"Audio notifications have been turned on")
			config.save_settings(config.CONFIG_FILE)
			gui.buildSettingsMenu()
			gui.rebuildAllInputMenus()
			if not is_script: window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if setting.casefold()=="systray" or setting.casefold()=="tray":
			if config.SHOW_SYSTRAY_ICON:
				config.SHOW_SYSTRAY_ICON = False
				gui.tray.setVisible(False)
				if not is_script: t = Message(SYSTEM_MESSAGE,'',"System tray icon has been hidden")
			else:
				config.SHOW_SYSTRAY_ICON = True
				gui.tray.setVisible(True)
				if not is_script: t = Message(SYSTEM_MESSAGE,'',"System tray icon is no longer hidden")
			config.save_settings(config.CONFIG_FILE)
			gui.buildSettingsMenu()
			gui.rebuildAllInputMenus()
			if not is_script: window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if is_script:
			add_halt(script_id)
			if config.DISPLAY_SCRIPT_ERRORS:
				t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"toggle: feature \"{setting}\" not recognized")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True
		t = Message(ERROR_MESSAGE,'',f"Feature \"{setting}\" not recognized")
		window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
		return True

	if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'toggle':
		if is_script:
			add_halt(script_id)
			if config.DISPLAY_SCRIPT_ERRORS:
				t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"toggle FEATURE")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True
		t = Message(ERROR_MESSAGE,'',config.ISSUE_COMMAND_SYMBOL+f"toggle FEATURE")
		window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
		return True

	# |--------------|
	# | /unhighlight |
	# |--------------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unhighlight':
			if not config.HIGHLIGHT_WORDS_IN_CHAT:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"unhighlight has been disabled in settings")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',config.ISSUE_COMMAND_SYMBOL+f"unhighlight has been disabled in settings")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unhighlight' and len(tokens)==2:
			tokens.pop(0)
			hword = tokens.pop(0)

			if hword==BLANK_OR_SERVER_WINDOW_SYMBOL:
				config.HIGHLIGHTED_WORDS = {}
				config.save_settings(config.CONFIG_FILE)

				if config.AUTOMATICALLY_RERENDER_CHAT:
					wins = window.parent.getAllConnectedChatWindows(window.client)
					for w in wins:
						c = w.widget()
						if c.rerendered_chat!=False:
							c.rerendered_chat = False
							c.force_chat_log_rerender = c.uptime + random.randint(MIN_RERENDER_TIME_COLORCHANGE,MAX_RERENDER_TIME_COLORCHANGE)

				t = Message(SYSTEM_MESSAGE,'',f"All word highlights removed")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			word = get_key_ignore_case(config.HIGHLIGHTED_WORDS,hword)
			if word!=None: hword = word

			if not word in config.HIGHLIGHTED_WORDS:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"unhighlight: \"{hword}\" is not a highlighted word")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{hword}\" is not a highlighted word")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			config.HIGHLIGHTED_WORDS.pop(hword,'')
			config.save_settings(config.CONFIG_FILE)

			if config.AUTOMATICALLY_RERENDER_CHAT:
				wins = window.parent.getAllConnectedChatWindows(window.client)
				for w in wins:
					c = w.widget()
					if c.rerendered_chat!=False:
						c.rerendered_chat = False
						c.force_chat_log_rerender = c.uptime + random.randint(MIN_RERENDER_TIME_COLORCHANGE,MAX_RERENDER_TIME_COLORCHANGE)

			if not is_script:
				t = Message(SYSTEM_MESSAGE,'',f"\"{word}\"'s highlighting color has been removed")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unhighlight':
			count = len(config.HIGHLIGHTED_WORDS)
			if count<1:
				t = Message(SYSTEM_MESSAGE,'',f"No words are highlighted")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {count} highlighted words")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				for word in config.HIGHLIGHTED_WORDS:
					t = Message(SYSTEM_MESSAGE,'',f"{word} - <span style=\"color:{config.HIGHLIGHTED_WORDS[word]};\">{config.HIGHLIGHTED_WORDS[word]}</span>")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"End highlighted words")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |------------|
	# | /highlight |
	# |------------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'highlight':
			if not config.HIGHLIGHT_WORDS_IN_CHAT:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"highlight has been disabled in settings")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',config.ISSUE_COMMAND_SYMBOL+f"highlight has been disabled in settings")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'highlight' and len(tokens)==2:
			tokens.pop(0)
			hword = tokens.pop(0)

			word = get_key_ignore_case(config.HIGHLIGHTED_WORDS,hword)
			if word!=None: hword = word

			if hword in config.HIGHLIGHTED_WORDS:
				newcolor = QColorDialog.getColor(QColor(config.HIGHLIGHTED_WORDS[hword]))
			else:
				newcolor = QColorDialog.getColor(QColor(window.getForegroundColor()))

			if newcolor.isValid():
				ncolor = newcolor.name()
				config.HIGHLIGHTED_WORDS[hword] = ncolor
				config.save_settings(config.CONFIG_FILE)

				if config.AUTOMATICALLY_RERENDER_CHAT:
					wins = window.parent.getAllConnectedChatWindows(window.client)
					for w in wins:
						c = w.widget()
						if c.rerendered_chat!=False:
							c.rerendered_chat = False
							c.force_chat_log_rerender = c.uptime + random.randint(MIN_RERENDER_TIME_COLORCHANGE,MAX_RERENDER_TIME_COLORCHANGE)

				if not is_script:
					t = Message(SYSTEM_MESSAGE,'',f"\"{hword}\" is now highlighted with \"{ncolor}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'highlight' and len(tokens)==3:
			tokens.pop(0)
			hword = tokens.pop(0)
			color = tokens.pop(0)

			if not QColor(color).isValid():
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"highlight: \"{color}\" is not a valid color")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{color}\" is not a valid color")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			word = get_key_ignore_case(config.HIGHLIGHTED_WORDS,hword)
			if word!=None: hword = word

			config.HIGHLIGHTED_WORDS[hword] = color
			config.save_settings(config.CONFIG_FILE)

			if config.AUTOMATICALLY_RERENDER_CHAT:
				wins = window.parent.getAllConnectedChatWindows(window.client)
				for w in wins:
					c = w.widget()
					if c.rerendered_chat!=False:
						c.rerendered_chat = False
						c.force_chat_log_rerender = c.uptime + random.randint(MIN_RERENDER_TIME_COLORCHANGE,MAX_RERENDER_TIME_COLORCHANGE)

			if not is_script:
				t = Message(SYSTEM_MESSAGE,'',f"\"{hword}\" is now highlighted with color \"{color}\"")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'highlight':
			count = len(config.HIGHLIGHTED_WORDS)
			if count<1:
				t = Message(SYSTEM_MESSAGE,'',f"No words are highlighted")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {count} highlighted words")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				for word in config.HIGHLIGHTED_WORDS:
					t = Message(SYSTEM_MESSAGE,'',f"{word} - <span style=\"color:{config.HIGHLIGHTED_WORDS[word]};\">{config.HIGHLIGHTED_WORDS[word]}</span>")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"End highlighted words")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /error |
	# |--------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'error' and len(tokens)==2:
			tokens.pop(0)
			msg = tokens.pop(0)
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			t = Message(ERROR_MESSAGE,'',f"{msg}")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			if is_script: add_halt(script_id)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'error' and len(tokens)==3:
			tokens.pop(0)
			target = tokens.pop(0)
			msg = tokens.pop(0)

			if target==BLANK_OR_SERVER_WINDOW_SYMBOL and config.ALLOW_PRINT_TO_ALL_WINDOWS:
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				for w in gui.getAllAllConnectedWindows():
					t = Message(ERROR_MESSAGE,'',f"{msg}")
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					if is_script: add_halt(script_id)
				return True
			elif target==BLANK_OR_SERVER_WINDOW_SYMBOL and not config.ALLOW_PRINT_TO_ALL_WINDOWS:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+"error cannot print to all subwindows")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',config.ISSUE_COMMAND_SYMBOL+"error cannot print to all subwindows")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			w = gui.getSubWindow(target,window.client)
			if w:
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(ERROR_MESSAGE,'',f"{msg}")
				if hasattr(w,"widget"):
					w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				if is_script: add_halt(script_id)
			else:
				msg = f"{target} {msg}"
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(ERROR_MESSAGE,'',f"{msg}")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				if is_script: add_halt(script_id)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'error' and len(tokens)>=4:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)
			msg = ' '.join(tokens)

			if server==BLANK_OR_SERVER_WINDOW_SYMBOL and config.ALLOW_PRINT_TO_ALL_WINDOWS:
				msg = f"{target} {msg}"
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				for w in gui.getAllAllConnectedWindows():
					t = Message(ERROR_MESSAGE,'',f"{msg}")
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					if is_script: add_halt(script_id)
				return True
			elif server==BLANK_OR_SERVER_WINDOW_SYMBOL and not config.ALLOW_PRINT_TO_ALL_WINDOWS:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+"error cannot print to all subwindows")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',config.ISSUE_COMMAND_SYMBOL+"error cannot print to all subwindows")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			displayed = False
			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
						if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
						if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
						if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
						t = Message(ERROR_MESSAGE,'',f"{msg}")
						if hasattr(w,"widget"):
							w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						if is_script: add_halt(script_id)
				elif server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
						if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
						if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
						if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
						t = Message(ERROR_MESSAGE,'',f"{msg}")
						if hasattr(w,"widget"):
							w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						if is_script: add_halt(script_id)
			if displayed: return True

			msg = f"{target} {msg}"

			w = gui.getSubWindow(server,window.client)
			if w:
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(RAW_SYSTEM_MESSAGE,'',f"{msg}")
				if hasattr(w,"widget"):
					w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				if is_script: add_halt(script_id)
			else:
				msg = f"{server} {msg}"
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(ERROR_MESSAGE,'',f"{msg}")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				if is_script: add_halt(script_id)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'error' and len(tokens)==1:
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"error [SERVER] [WINDOW] TEXT...")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"error [SERVER] [WINDOW] TEXT...")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-----------|
	# | /rerender |
	# |-----------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'rerender' and len(tokens)==1:
			QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: window.rerenderChatLog())
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'rerender' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)

			if target==BLANK_OR_SERVER_WINDOW_SYMBOL:
				QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: gui.reRenderAll(True))
				window.input.setFocus()
				return True

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			w = gui.getSubWindow(target,window.client)
			if w:
				if hasattr(w,"widget"):
					QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: w.widget().rerenderChatLog())
				else:
					QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: w.rerenderChatLog())
				window.input.setFocus()
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"rerender: \"{target}\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{target}\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'rerender' and len(tokens)==3:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			displayed = False
			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if hasattr(w,"widget"):
							QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: w.widget().rerenderChatLog())
						else:
							QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: w.rerenderChatLog())
						window.input.setFocus()
				elif server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if hasattr(w,"widget"):
							QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: w.widget().rerenderChatLog())
						else:
							QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: w.rerenderChatLog())
						window.input.setFocus()
			if displayed: return True

			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"rerender: \"{target}\" not found on \"{server}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',f"\"{target}\" not found on \"{server}\"")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /warn |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'warn' and len(tokens)==2:
			tokens.pop(0)
			msg = tokens.pop(0)
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			t = Message(ERROR_MESSAGE,'',f"{msg}")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'warn' and len(tokens)==3:
			tokens.pop(0)
			target = tokens.pop(0)
			msg = tokens.pop(0)

			if target==BLANK_OR_SERVER_WINDOW_SYMBOL and config.ALLOW_PRINT_TO_ALL_WINDOWS:
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				for w in gui.getAllAllConnectedWindows():
					t = Message(ERROR_MESSAGE,'',f"{msg}")
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			elif target==BLANK_OR_SERVER_WINDOW_SYMBOL and not config.ALLOW_PRINT_TO_ALL_WINDOWS:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+"warn cannot print to all subwindows")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',config.ISSUE_COMMAND_SYMBOL+"warn cannot print to all subwindows")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			w = gui.getSubWindow(target,window.client)
			if w:
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(ERROR_MESSAGE,'',f"{msg}")
				if hasattr(w,"widget"):
					w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				msg = f"{target} {msg}"
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(ERROR_MESSAGE,'',f"{msg}")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'warn' and len(tokens)>=4:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)
			msg = ' '.join(tokens)

			if server==BLANK_OR_SERVER_WINDOW_SYMBOL and config.ALLOW_PRINT_TO_ALL_WINDOWS:
				msg = f"{target} {msg}"
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				for w in gui.getAllAllConnectedWindows():
					t = Message(ERROR_MESSAGE,'',f"{msg}")
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			elif server==BLANK_OR_SERVER_WINDOW_SYMBOL and not config.ALLOW_PRINT_TO_ALL_WINDOWS:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+"warn cannot print to all subwindows")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',config.ISSUE_COMMAND_SYMBOL+"warn cannot print to all subwindows")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			displayed = False
			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
						if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
						if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
						if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
						t = Message(ERROR_MESSAGE,'',f"{msg}")
						if hasattr(w,"widget"):
							w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

				elif server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
						if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
						if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
						if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
						t = Message(ERROR_MESSAGE,'',f"{msg}")
						if hasattr(w,"widget"):
							w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			if displayed: return True

			msg = f"{target} {msg}"

			w = gui.getSubWindow(server,window.client)
			if w:
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(RAW_SYSTEM_MESSAGE,'',f"{msg}")
				if hasattr(w,"widget"):
					w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				msg = f"{server} {msg}"
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(ERROR_MESSAGE,'',f"{msg}")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'warn' and len(tokens)==1:
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"warn [SERVER] [WINDOW] TEXT...")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"warn [SERVER] [WINDOW] TEXT...")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /fade |
	# |-------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'fade' and len(tokens)==2:
			tokens.pop(0)
			amount = tokens.pop(0)
			try:
				amount = int(amount)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}fade: \"{amount}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{amount}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			if amount>100 or amount<1:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}fade: \"{amount}\" is not a number from 1 to 100")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{amount}\" is not a number from 1 to 100")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			w = gui.getSubWindow(window.name,window.client)
			if w:
				opacity_effect = QGraphicsOpacityEffect()
				opacity_effect.setOpacity(amount/100) 
				w.setGraphicsEffect(opacity_effect)
				w.widget().opacity = amount
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}fade: subwindow not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Subwindow not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'fade' and len(tokens)==4:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)
			amount = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			try:
				amount = int(amount)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}fade: \"{amount}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{amount}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			if amount>100 or amount<1:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}fade: \"{amount}\" is not a number from 1 to 100")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{amount}\" is not a number from 1 to 100")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						opacity_effect = QGraphicsOpacityEffect()
						opacity_effect.setOpacity(amount/100) 
						w.setGraphicsEffect(opacity_effect)
						w.widget().opacity = amount
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}fade: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				if server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						opacity_effect = QGraphicsOpacityEffect()
						opacity_effect.setOpacity(amount/100) 
						w.setGraphicsEffect(opacity_effect)
						w.widget().opacity = amount
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}fade: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}fade: Server \""+server+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				t = Message(ERROR_MESSAGE,'',"Server \""+server+"\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'fade' and len(tokens)==3:
			tokens.pop(0)
			target = tokens.pop(0)
			amount = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			try:
				amount = int(amount)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}fade: \"{amount}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{amount}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			if amount>100 or amount<1:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}fade: \"{amount}\" is not a number from 1 to 100")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{amount}\" is not a number from 1 to 100")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			w = gui.getSubWindow(target,window.client)
			if w:
				opacity_effect = QGraphicsOpacityEffect()
				opacity_effect.setOpacity(amount/100) 
				w.setGraphicsEffect(opacity_effect)
				w.widget().opacity = amount
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}fade: Subwindow \""+target+"\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'fade':
			if hasattr(window,"opacity"):
				o = window.opacity 
				t = Message(SYSTEM_MESSAGE,'',f"{window.name}: {o}%")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}fade: Subwindow transparency not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					t = Message(ERROR_MESSAGE,'',"Subwindow transparency not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |---------|
	# | /folder |
	# |---------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'folder' and len(tokens)>=2:
			tokens.pop(0)
			dirs = ' '.join(tokens)
			if os.path.isdir(dirs):
				gui.open_folder(dirs)
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}folder: \"{dirs}\" is not a valid path")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{dirs}\" is not a valid path")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'folder':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"folder PATH")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"folder PATH")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |----------|
	# | /browser |
	# |----------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'browser' and len(tokens)>=1:
			if not config.ENABLE_BROWSER_COMMAND:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}browser has been disabled in settings")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"{config.ISSUE_COMMAND_SYMBOL}browser has been disabled in settings")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'browser' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)
			if has_url(target) and target.count(' ')==0:
				gui.openLinkInBrowser(target)
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}browser: \"{target}\" is not a valid URL")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{target}\" is not a valid URL")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'browser':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"browser URL")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"browser URL")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |---------|
	# | /_trace |
	# |---------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'_trace' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)
			window.client.sendLine(f'TRACE {target}')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'_trace':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"_trace TARGET")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"_trace TARGET")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |---------|
	# | /python |
	# |---------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'python' and len(tokens)>=1:
			if not config.ENABLE_PLUGINS:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}python: Plugins are disabled")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Plugins are disabled")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			if not config.ENABLE_PLUGIN_EDITOR:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}python: The Python editor has been disabled")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"The Python editor has been disabled")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			if len(tokens)>=2:
				tokens.pop(0)
				file = " ".join(tokens)
			else:
				file = None
			gui.openPythonEditorCommand(file)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'python':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"python [FILE]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"python [FILE]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-----------|
	# | /userhost |
	# |-----------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'userhost' and len(tokens)>=2:
			tokens.pop(0)
			msg = " ".join(tokens)
			window.client.sendLine(f'USERHOST {msg}')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'userhost':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"userhost NICK(S)...")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"userhost NICK(S)...")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |----------|
	# | /wallops |
	# |----------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'wallops' and len(tokens)>=2:
			tokens.pop(0)
			msg = " ".join(tokens)
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			window.client.sendLine(f'WALLOPS {msg}')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'wallops':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"wallops MESSAGE")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"wallops MESSAGE")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |----------|
	# | /_rehash |
	# |----------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'_rehash' and len(tokens)==1:
			window.client.sendLine('REHASH')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'_rehash':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"_rehash")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"_rehash")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |---------|
	# | /lusers |
	# |---------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'lusers' and len(tokens)>=2:
			tokens.pop(0)
			target = ' '.join(tokens)
			window.client.sendLine(f'LUSERS {target}')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'lusers' and len(tokens)==1:
			tokens.pop(0)
			window.client.sendLine('LUSERS')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'lusers':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"lusers [MASK [SERVER]]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"lusers [MASK [SERVER]]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /links |
	# |--------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'links' and len(tokens)>=2:
			tokens.pop(0)
			target = ' '.join(tokens)
			window.client.sendLine(f'LINKS {target}')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'links' and len(tokens)==1:
			tokens.pop(0)
			window.client.sendLine('LINKS')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'links':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"links [REMOTE [MASK]]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"links [REMOTE [MASK]]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /_kill |
	# |--------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'_kill' and len(tokens)>=3:
			tokens.pop(0)
			target = tokens.pop(0)
			comment = ' '.join(tokens)
			window.client.sendLine(f'KILL {target} {comment}')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'_kill':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"_kill CLIENT COMMENT...")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"_kill CLIENT COMMENT...")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /ison |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'ison' and len(tokens)>=2:
			tokens.pop(0)
			if len(tokens)>1:
				t = tokens.pop(0)
				window.client.ison_request.append(t.casefold())
				window.client.sendLine(f'ISON {t}')
			for t in tokens:
				window.client.ison_request.append(t.casefold())
				window.client.batch.append(f'ISON {t}')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'ison':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"ison NICKNAME [NICKNAME...]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"ison NICKNAME [NICKNAME...]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /info |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'info' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)
			window.client.sendLine(f'INFO {target}')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'info' and len(tokens)==1:
			window.client.sendLine('INFO')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'info':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"info [TARGET]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"info [TARGET]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-----------|
	# | /_connect |
	# |-----------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'_connect' and len(tokens)==3:
			tokens.pop(0)
			target = tokens.pop(0)
			port = tokens.pop(0)
			window.client.sendLine(f'CONNECT {target} {port}')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'_connect' and len(tokens)==4:
			tokens.pop(0)
			target = tokens.pop(0)
			port = tokens.pop(0)
			remote = tokens.pop(0)
			window.client.sendLine(f'CONNECT {target} {port} {remote}')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'_connect':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"_connect SERVER PORT [REMOTE]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"_connect SERVER PORT [REMOTE]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /_die |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'_die' and len(tokens)==1:
			window.client.sendLine('DIE')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'_die':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"_die")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"_die")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /admin |
	# |--------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'admin' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)
			window.client.sendLine(f'ADMIN {target}')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'admin' and len(tokens)==1:
			window.client.sendLine('ADMIN')
			return True

	# |-------|
	# | /call |
	# |-------|
	if len(tokens)>=1:

		if not config.ENABLE_PLUGINS:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'call':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}call: Plugins are disabled")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Plugins are disabled")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if not config.ENABLE_CALL_COMMAND:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'call':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}call has been disabled in settings")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"{config.ISSUE_COMMAND_SYMBOL}call has been disabled in settings")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'call' and len(tokens)>=2:
			tokens.pop(0)
			method = tokens.pop(0)

			mcheck = plugins.is_valid_call_method(method)
			if mcheck==NO_METHOD:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}call: Plugin method \"{method}\" can't be found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Plugin method \"{method}\" can't be found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			elif mcheck==INVALID_METHOD:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}call: Plugin method \"{method}\" accepts the wrong number of arguments")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Plugin method \"{method}\" accepts the wrong number of arguments")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			elif mcheck==EVENT_METHOD or mcheck==BUILT_IN_METHOD:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}call: Plugin method \"{method}\" can't be called")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Plugin method \"{method}\" can't be called")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			if len(tokens)==0:
				args = []
			else:
				args = tokenize_arguments(' '.join(tokens))

			plugins.command_call(gui,window,method,args)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'call':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"call METHOD [ARGUMENTS...]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"call METHOD [ARGUMENTS...]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |---------|
	# | /unbind |
	# |---------|
	if len(tokens)>=1:

		if not config.ENABLE_HOTKEYS:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unbind':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}unbind: Hotkeys are disabled")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Hotkeys are disabled")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unbind' and len(tokens)==2:
			tokens.pop(0)
			seq = tokens.pop(0)

			if seq==BLANK_OR_SERVER_WINDOW_SYMBOL:
				gui.remove_all_shortcuts()
				if not is_script:
					t = Message(SYSTEM_MESSAGE,'',f"All binds removed")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				gui.save_shortcuts()
				if gui.hotkey_manager!=None:
					gui.hotkey_manager.refresh()
				return True

			gui.remove_shortcut(seq)
			if not is_script:
				t = Message(SYSTEM_MESSAGE,'',f"Bind for \"{seq}\" removed")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			gui.save_shortcuts()
			if gui.hotkey_manager!=None:
				gui.hotkey_manager.refresh()
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unbind':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"unbind SEQUENCE")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"unbind SEQUENCE")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /bind |
	# |-------|
	if len(tokens)>=1:

		if not config.ENABLE_HOTKEYS:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'bind':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}bind: Hotkeys are disabled")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Hotkeys are disabled")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'bind' and len(tokens)==1:
			r = gui.list_all_shortcuts()
			if len(r)>0:
				t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {len(r)} binds")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				for i in r:
					t = Message(SYSTEM_MESSAGE,'',f"{i}")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"End binds")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				t = Message(SYSTEM_MESSAGE,'',f"No binds found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'bind' and len(tokens)>=3:
			tokens.pop(0)
			seq = tokens.pop(0)
			cmd = ' '.join(tokens)

			r = gui.add_shortcut(seq,cmd)
			if r==BAD_SHORTCUT:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"bind: \"{seq}\" is not a valid key sequence")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{seq}\" is not a valid key sequence")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			elif r==SHORTCUT_IN_USE:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"bind: \"{seq}\" is already in use as a shortcut")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{seq}\" is already in use as a shortcut")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				if not is_script:
					t = Message(SYSTEM_MESSAGE,'',f"Bind for \"{seq}\" added (executes \"{cmd}\")")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				gui.save_shortcuts()
				if gui.hotkey_manager!=None:
					gui.hotkey_manager.refresh()
			return True

	# |--------|
	# | /macro |
	# |--------|
	if len(tokens)>=1:
		if not config.ENABLE_SCRIPTING_ENGINE:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'macro':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}macro: Scripting is disabled")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Scripting is disabled")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# /macro
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'macro' and len(tokens)==1:
			r = list_all_macros()
			if len(r)>0:
				t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {len(r)} macros")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				for i in r:
					t = Message(SYSTEM_MESSAGE,'',f"{i}")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"End macros")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				t = Message(SYSTEM_MESSAGE,'',f"No macros found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		# /macro name script
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'macro':
			stokens = tokenize_arguments(user_input)

			if stokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'macro' and len(stokens)==3:
				stokens.pop(0)
				name = stokens.pop(0)
				script = stokens.pop(0)

				# If the first character is the issue command
				# symbol, strip that out of the name
				if len(name)>len(config.ISSUE_COMMAND_SYMBOL):
					il = len(config.ISSUE_COMMAND_SYMBOL)
					if name[:il] == config.ISSUE_COMMAND_SYMBOL:
						name = name[il:]

				# Make sure that macro names start with a letter
				if len(name)>=1:
					if not name[0].isalpha():
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}macro: Macro names must begin with a letter")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						t = Message(ERROR_MESSAGE,'',"Macro names must begin with a letter")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True

				# Make sure the macro name isn't the same as an
				# existing command
				if not is_valid_macro_name(name):
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}macro: \""+name+"\" is not a valid macro name")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',"\""+name+"\" is not a valid macro name")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				# Make sure that the macro's script file exists,
				# and is readable
				efilename = find_script(script,SCRIPT_FILE_EXTENSION)
				if not efilename:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}macro: \""+script+"\" doesn't exist or is not readable")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',"\""+script+"\" doesn't exist or is not readable")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				if does_macro_name_exist(name):
					t = Message(SYSTEM_MESSAGE,'',f"Replacing macro \"{name}\", executing \"{efilename}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					t = Message(SYSTEM_MESSAGE,'',f"Adding macro \"{name}\", executing \"{efilename}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				add_macro(name,script)
				return True

			# /macro name script usage
			if stokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'macro' and len(stokens)==4:
				stokens.pop(0)
				name = stokens.pop(0)
				script = stokens.pop(0)
				usage = stokens.pop(0)

				# If the first character is the issue command
				# symbol, strip that out of the name
				if len(name)>len(config.ISSUE_COMMAND_SYMBOL):
					il = len(config.ISSUE_COMMAND_SYMBOL)
					if name[:il] == config.ISSUE_COMMAND_SYMBOL:
						name = name[il:]

				# Make sure that macro names start with a letter
				if len(name)>=1:
					if not name[0].isalpha():
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}macro: Macro names must begin with a letter")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						t = Message(ERROR_MESSAGE,'',"Macro names must begin with a letter")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True

				# Make sure the macro name isn't the same as an
				# existing command
				if not is_valid_macro_name(name):
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}macro: \""+name+"\" is not a valid macro name")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',"\""+name+"\" is not a valid macro name")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				# Make sure that the macro's script file exists,
				# and is readable
				efilename = find_script(script,SCRIPT_FILE_EXTENSION)
				if not efilename:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}macro: \""+script+"\" doesn't exist or is not readable")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',"\""+script+"\" doesn't exist or is not readable")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				if does_macro_name_exist(name):
					t = Message(SYSTEM_MESSAGE,'',f"Replacing macro \"{name}\", executing \"{efilename}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					t = Message(SYSTEM_MESSAGE,'',f"Adding macro \"{name}\", executing \"{efilename}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				add_macro(name,script,usage)
				return True

			# /macro name script usage help
			if stokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'macro' and len(stokens)==5:
				stokens.pop(0)
				name = stokens.pop(0)
				script = stokens.pop(0)
				usage = stokens.pop(0)
				mhelp = stokens.pop(0)

				# If the first character is the issue command
				# symbol, strip that out of the name
				if len(name)>len(config.ISSUE_COMMAND_SYMBOL):
					il = len(config.ISSUE_COMMAND_SYMBOL)
					if name[:il] == config.ISSUE_COMMAND_SYMBOL:
						name = name[il:]

				# Make sure that macro names start with a letter
				if len(name)>=1:
					if not name[0].isalpha():
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}macro: Macro names must begin with a letter")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						t = Message(ERROR_MESSAGE,'',"Macro names must begin with a letter")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True

				# Make sure the macro name isn't the same as an
				# existing command
				if not is_valid_macro_name(name):
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}macro: \""+name+"\" is not a valid macro name")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',"\""+name+"\" is not a valid macro name")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				# Make sure that the macro's script file exists,
				# and is readable
				efilename = find_script(script,SCRIPT_FILE_EXTENSION)
				if not efilename:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}macro: \""+script+"\" doesn't exist or is not readable")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',"\""+script+"\" doesn't exist or is not readable")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				if does_macro_name_exist(name):
					t = Message(SYSTEM_MESSAGE,'',f"Replacing macro \"{name}\", executing \"{efilename}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					t = Message(SYSTEM_MESSAGE,'',f"Adding macro \"{name}\", executing \"{efilename}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				add_macro(name,script,usage,mhelp)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'macro':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"macro NAME SCRIPT [USAGE] [HELP]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"macro NAME SCRIPT [USAGE] [HELP]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |----------|
	# | /unmacro |
	# |----------|
	if len(tokens)>=1:
		if not config.ENABLE_SCRIPTING_ENGINE:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unmacro':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}unmacro: Scripting is disabled")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Scripting is disabled")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unmacro' and len(tokens)==2:
			tokens.pop(0)
			name = tokens.pop(0)

			if does_macro_name_exist(name):
				remove_macro(name)
				if not is_script:
					t = Message(SYSTEM_MESSAGE,'',f"Macro \"{name}\" removed")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}unmacro: Macro \"{name}\" doesn't exist")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Macro \"{name}\" doesn't exist")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unmacro':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"unmacro NAME")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"unmacro NAME")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /user |
	# |-------|
	if len(tokens)>=1:

		if not config.ENABLE_USER_COMMAND:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'user':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user has been disabled in settings")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"{config.ISSUE_COMMAND_SYMBOL}user has been disabled in settings")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# No arguments dumps a list of all editable config values
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'user' and len(tokens)==1:
			settings = USER.build_settings()

			count = 0
			results = []
			for s in settings:
				if type(settings[s]) is list: continue
				if type(settings[s]) is dict: continue
				count = count + 1
				if type(settings[s]).__name__=='bool':
					dtype = "boolean"
				elif type(settings[s]).__name__=='int':
					dtype = "integer"
				elif type(settings[s]).__name__=='str':
					dtype = "string"
				else:
					dtype = "unknown"
				t = Message(SYSTEM_MESSAGE,'',f"{s} = \"{settings[s]}\" ({dtype})")
				results.append(t)
			t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {count} user settings")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			for t in results:
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"End user search results")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		# /user sasl
		# Display all SASL accounts stored in the config
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'user' and len(tokens)==2:
			if tokens[1].casefold()=='sasl':

				if len(USER.SASL)==0:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user sasl: No SASL accounts found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"No SASL accounts found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				if len(USER.SASL)>1:
					t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {len(USER.SASL)} SASL accounts")
				else:
					t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {len(USER.SASL)} SASL account")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

				for hostid in USER.SASL:
					t = Message(SYSTEM_MESSAGE,'',f"{hostid} - {USER.SASL[hostid][0]}")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

				t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"End SASL accounts")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# One argument displays the config value
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'user' and len(tokens)==2:
			settings = USER.build_settings()

			tokens.pop(0)
			my_setting = tokens.pop(0)

			if my_setting in settings:
				if type(settings[my_setting]) is list or type(settings[my_setting]) is dict:
					t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found 0 user settings containing \"{my_setting}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					t = Message(TEXT_HORIZONTAL_MESSAGE,'',"End user search results")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

			if my_setting in settings:
				if type(settings[my_setting]).__name__=='bool':
					dtype = "boolean"
				elif type(settings[my_setting]).__name__=='int':
					dtype = "integer"
				elif type(settings[my_setting]).__name__=='str':
					dtype = "string"
				else:
					dtype = "unknown"
				t = Message(SYSTEM_MESSAGE,'',f"{my_setting} = \"{settings[my_setting]}\" ({dtype})")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				results = []
				for a in settings:
					if type(settings[a]) is list: continue
					if type(settings[a]) is dict: continue
					if fnmatch.fnmatch(a,f"*{my_setting}*"):
						results.append(a)

				if len(results)==0:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user: No settings found containing \"{my_setting}\"")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"No settings found containing \"{my_setting}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				if len(results)>1:
					t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {len(results)} user settings containing \"{my_setting}\"")
				else:
					t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {len(results)} user setting containing \"{my_setting}\"")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

				for r in results:
					if type(settings[r]).__name__=='bool':
						dtype = "boolean"
					elif type(settings[r]).__name__=='int':
						dtype = "integer"
					elif type(settings[r]).__name__=='str':
						dtype = "string"
					else:
						dtype = "unknown"
					t = Message(SYSTEM_MESSAGE,'',f"{r} = \"{settings[r]}\" ({dtype})")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

				t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"End user search results")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		# /user sasl edit HOSTID USERNAME PASSWORD...
		# Edits an SASL account to the config
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'user' and len(tokens)>=6:
			if tokens[1].casefold()=='sasl' and tokens[2].casefold()=='edit':
				tokens.pop(0)
				tokens.pop(0)
				tokens.pop(0)
				hostid = tokens.pop(0)

				if not is_hostid(hostid):
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user sasl edit: \"{hostid}\" is not a hostID")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{hostid}\" is not a hostID")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				sasl_username = tokens.pop(0)
				sasl_password = ' '.join(tokens)

				if not hostid in USER.SASL:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user sasl edit: \"{hostid}\" doesn't exist in the SASL account list")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{hostid}\" doesn't exist in the SASL account list")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				USER.SASL[hostid] = [sasl_username,sasl_password]
				USER.save_user(USER.USER_FILE)
				if not is_script:
					t = Message(SYSTEM_MESSAGE,'',f"SASL account edited for \"{hostid}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# /user sasl add HOSTID USERNAME PASSWORD...
		# Adds an SASL account to the config
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'user' and len(tokens)>=6:
			if tokens[1].casefold()=='sasl' and tokens[2].casefold()=='add':
				tokens.pop(0)
				tokens.pop(0)
				tokens.pop(0)
				hostid = tokens.pop(0)

				if not is_hostid(hostid):
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user sasl add: \"{hostid}\" is not a hostID")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{hostid}\" is not a hostID")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				sasl_username = tokens.pop(0)
				sasl_password = ' '.join(tokens)

				if hostid in USER.SASL:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user sasl add: \"{hostid}\" already exists in the SASL account list")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{hostid}\" already exists in the SASL account list")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				USER.SASL[hostid] = [sasl_username,sasl_password]
				USER.save_user(USER.USER_FILE)
				if not is_script:
					t = Message(SYSTEM_MESSAGE,'',f"SASL account added for \"{hostid}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# /user sasl edit HOSTID
		# Edits an SASL account to the config using a dialog
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'user' and len(tokens)==4:
			if tokens[1].casefold()=='sasl' and tokens[2].casefold()=='edit':
				tokens.pop(0)
				tokens.pop(0)
				tokens.pop(0)
				hostid = tokens.pop(0)

				if not is_hostid(hostid):
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user sasl edit: \"{hostid}\" is not a hostID")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{hostid}\" is not a hostID")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				if hostid in USER.SASL:
					username = USER.SASL[hostid][0]
					password = USER.SASL[hostid][1]

					u = GetSaslDialog(gui,username,password)
					if u:
						if len(u[0])>0 and len(u[1])>0:
							sasl_username = u[0]
							sasl_password = u[1]

							# If there's no change to the username/password, return
							if sasl_username==USER.SASL[hostid][0] and sasl_password==USER.SASL[hostid][1]: return True

							USER.SASL[hostid] = [sasl_username,sasl_password]
							USER.save_user(USER.USER_FILE)
							if not is_script:
								t = Message(SYSTEM_MESSAGE,'',f"SASL account edited for \"{hostid}\"")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						else:
							USER.SASL.pop(hostid,None)
							USER.save_user(USER.USER_FILE)
							if not is_script:
								t = Message(SYSTEM_MESSAGE,'',f"SASL account removed for \"{hostid}\"")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
				else:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user sasl edit: \"{hostid}\" is not a stored SASL account")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{hostid}\" is not a stored SASL account")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				return True

		# /user sasl add HOSTID
		# Adds an SASL account to the config using a dialog
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'user' and len(tokens)==4:
			if tokens[1].casefold()=='sasl' and tokens[2].casefold()=='add':
				tokens.pop(0)
				tokens.pop(0)
				tokens.pop(0)
				hostid = tokens.pop(0)

				if not is_hostid(hostid):
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user sasl add: \"{hostid}\" is not a hostID")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{hostid}\" is not a hostID")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				if hostid in USER.SASL:
					username = USER.SASL[hostid][0]
					password = USER.SASL[hostid][1]
				else:
					username = None
					password = None

				u = GetSaslDialog(gui,username,password)
				if u:
					if len(u[0])>0 and len(u[1])>0:
						sasl_username = u[0]
						sasl_password = u[1]
						USER.SASL[hostid] = [sasl_username,sasl_password]
						USER.save_user(USER.USER_FILE)
						if not is_script:
							t = Message(SYSTEM_MESSAGE,'',f"SASL account added for \"{hostid}\"")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user sasl add: No username or password set for \"{hostid}\"")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						t = Message(ERROR_MESSAGE,'',f"No username or password set for \"{hostid}\"")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# /user sasl add
		# Usage information
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'user' and len(tokens)>=3:
			if tokens[1].casefold()=='sasl' and tokens[2].casefold()=='add':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"user sasl add HOSTID USERNAME PASSWORD...")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"user sasl add HOSTID USERNAME PASSWORD...")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# /user sasl remove HOSTID
		# Removes an SASL account from the config
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'user' and len(tokens)==4:
			if tokens[1].casefold()=='sasl' and tokens[2].casefold()=='remove':
				tokens.pop(0)
				tokens.pop(0)
				tokens.pop(0)
				hostid = tokens.pop(0)

				if not is_hostid(hostid):
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user sasl remove: \"{hostid}\" is not a hostID")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{hostid}\" is not a hostID")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				
				if hostid in USER.SASL:
					USER.SASL.pop(hostid,None)
					USER.save_user(USER.USER_FILE)
					if not is_script:
						t = Message(SYSTEM_MESSAGE,'',f"SASL account for \"{hostid}\" removed")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user sasl remove: \"{hostid}\" is not an existing SASL account")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{hostid}\" is not an existing SASL account")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# /user sasl remove
		# Usage information
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'user' and len(tokens)>=3:
			if tokens[1].casefold()=='sasl' and tokens[2].casefold()=='remove':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"user sasl remove HOSTID")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"user sasl remove HOSTID")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# Two and more, we're editing user values
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'user' and len(tokens)>2:
			settings = USER.build_settings()

			tokens.pop(0)
			my_setting = tokens.pop(0)
			my_value = ' '.join(tokens)

			if my_value==BLANK_OR_SERVER_WINDOW_SYMBOL: my_value = ''

			if my_setting.casefold()=='nickname' or my_setting.casefold()=='alternate' or my_setting.casefold()=='username':
				if not is_allowed_nickname(my_value) and config.PREVENT_ILLEGAL_NICKNAMES:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user: \"{my_value}\" is not a valid value for {my_setting}")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{my_value}\" is not a valid value for {my_setting}")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

			if my_setting in settings:
				if type(settings[my_setting])==list or type(settings[my_setting])==dict:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user: \"{my_setting}\" cannot be changed with the {config.ISSUE_COMMAND_SYMBOL}user command")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{my_setting}\" cannot be changed with the {config.ISSUE_COMMAND_SYMBOL}user command")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

			if my_setting in settings:
				try:
					my_value=int(my_value)
				except:
					if str(my_value).casefold()=='true': my_value = True
					if str(my_value).casefold()=='false': my_value = False

				if type(my_value)!= type(settings[my_setting]):
					if type(settings[my_setting]).__name__=='bool':
						dtype = "boolean"
					elif type(settings[my_setting]).__name__=='int':
						dtype = "integer"
					elif type(settings[my_setting]).__name__=='str':
						dtype = "string"
					else:
						dtype = "unknown"
					if type(my_value).__name__=='bool':
						itype = "boolean"
					elif type(my_value).__name__=='int':
						itype = "integer"
					elif type(my_value).__name__=='str':
						itype = "string"
					else:
						itype = "unknown"
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}user: \"{my_value}\" is not a valid value for \"{my_setting}\" (value is {itype}, requires {dtype})")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{my_value}\" is not a valid value for \"{my_setting}\" (value is {itype}, requires {dtype})")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				USER.import_data(my_setting,my_value)
				USER.save_user(USER.USER_FILE)

				t = Message(SYSTEM_MESSAGE,'',f"Setting \"{my_setting}\" to \"{my_value}\"")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line: {line_number}: {config.ISSUE_COMMAND_SYMBOL}user: \"{my_setting}\" is not a valid user setting")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{my_setting}\" is not a valid user setting")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |---------------|
	# | /reconnectssl |
	# |---------------|
	if not SSL_AVAILABLE:
		if len(tokens)>=1:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'reconnectssl':
				t = Message(ERROR_MESSAGE,'',"SSL/TLS is not available. Please install pyOpenSSL and service_identity to use this command.")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

	if len(tokens)>=1:
		# /reconnectssl HOST
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'reconnectssl' and len(tokens)==2:
			tokens.pop(0)
			host = tokens.pop(0)
			
			password = None
			h = host.split(':')
			if len(h)==2 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
			if len(h)>=3 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
				password = ' '.join(h[2:])
			else:
				port = 6697

			connect_to_irc(gui,window,host,port,password,True,True,False)
			return True
		# /reconnectssl HOST PORT
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'reconnectssl' and len(tokens)==3:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}reconnectssl: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,None,True,True,False)
			return True
		# /reconnectssl HOST PORT PASSWORD
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'reconnectssl' and len(tokens)==4:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			password = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}reconnectssl: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,password,True,True,False)
			return True
		# /reconnectssl
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'reconnectssl' and len(tokens)==1:
			gui.connectToIrc()
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'reconnectssl':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"reconnectssl HOST [PORT] [PASSWORD]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"reconnectssl HOST [PORT] [PASSWORD]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |------------|
	# | /reconnect |
	# |------------|
	if len(tokens)>=1:
		# /reconnect HOST
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'reconnect' and len(tokens)==2:
			tokens.pop(0)
			host = tokens.pop(0)

			password = None
			h = host.split(':')
			if len(h)==2 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
			if len(h)>=3 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
				password = ' '.join(h[2:])
			else:
				port = 6667

			connect_to_irc(gui,window,host,port,password,False,True,False)
			return True
		# /reconnect HOST PORT
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'reconnect' and len(tokens)==3:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}reconnect: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,None,False,True,False)
			return True
		# /reconnect HOST PORT PASSWORD
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'reconnect' and len(tokens)==4:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			password = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}reconnect: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,password,False,True,False)
			return True
		# /reconnect
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'reconnect' and len(tokens)==1:
			gui.connectToIrc()
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'reconnect':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"reconnect HOST [PORT] [PASSWORD]")
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"reconnect HOST [PORT] [PASSWORD]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |----------------|
	# | /xreconnectssl |
	# |----------------|
	if not SSL_AVAILABLE:
		if len(tokens)>=1:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xreconnectssl':
				t = Message(ERROR_MESSAGE,'',"SSL/TLS is not available. Please install pyOpenSSL and service_identity to use this command.")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

	if len(tokens)>=1:
		# /reconnectssl HOST
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xreconnectssl' and len(tokens)==2:
			tokens.pop(0)
			host = tokens.pop(0)
			
			password = None
			h = host.split(':')
			if len(h)==2 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
			if len(h)>=3 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
				password = ' '.join(h[2:])
			else:
				port = 6667

			connect_to_irc(gui,window,host,port,password,True,True,True)
			return True
		# /reconnectssl HOST PORT
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xreconnectssl' and len(tokens)==3:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}xreconnectssl: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,None,True,True,True)
			return True
		# /reconnectssl HOST PORT PASSWORD
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xreconnectssl' and len(tokens)==4:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			password = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}xreconnectssl: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,password,True,True,True)
			return True
		# /xreconnectssl
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xreconnectssl' and len(tokens)==1:
			gui.connectToIrc()
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xreconnectssl':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"xreconnectssl HOST [PORT] [PASSWORD]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"xreconnectssl HOST [PORT] [PASSWORD]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------------|
	# | /xreconnect |
	# |-------------|
	if len(tokens)>=1:
		# /reconnect HOST
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xreconnect' and len(tokens)==2:
			tokens.pop(0)
			host = tokens.pop(0)
			
			password = None
			h = host.split(':')
			if len(h)==2 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
			if len(h)>=3 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
				password = ' '.join(h[2:])
			else:
				port = 6667

			connect_to_irc(gui,window,host,port,password,False,True,True)
			return True
		# /reconnect HOST PORT
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xreconnect' and len(tokens)==3:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}xreconnect: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,None,False,True,True)
			return True
		# /reconnect HOST PORT PASSWORD
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xreconnect' and len(tokens)==4:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			password = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}xreconnect: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,password,False,True,True)
			return True
		# /xreconnect
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xreconnect' and len(tokens)==1:
			gui.connectToIrc()
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xreconnect':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"xreconnect HOST [PORT] [PASSWORD]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"xreconnect HOST [PORT] [PASSWORD]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /move |
	# |-------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'move' and len(tokens)==5:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)
			x_val = tokens.pop(0)
			y_val = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			x_val = is_int(x_val)
			if x_val==None:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}move: Invalid X value")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Invalid X value passed to {config.ISSUE_COMMAND_SYMBOL}move")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			y_val = is_int(y_val)
			if y_val==None:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}move: Invalid Y value")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Invalid Y value passed to {config.ISSUE_COMMAND_SYMBOL}move")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			swins = gui.getAllServerWindows()
			for win in swins:
				if server in win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						if gui.is_valid_position(w,x_val,y_val):
							w.move(x_val,y_val)
						else:
							if is_script:
								add_halt(script_id)
								if config.DISPLAY_SCRIPT_ERRORS:
									t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+"move: Not a valid subwindow position")
									window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
								return True
							t = Message(ERROR_MESSAGE,'',"Not a valid subwindow position")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}move: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				if server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						if gui.is_valid_position(w,x_val,y_val):
							w.move(x_val,y_val)
						else:
							if is_script:
								add_halt(script_id)
								if config.DISPLAY_SCRIPT_ERRORS:
									t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+"move: Not a valid subwindow position")
									window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
								return True
							t = Message(ERROR_MESSAGE,'',"Not a valid subwindow position")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}move: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}move: Server \""+server+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Server \""+server+"\" not found")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'move' and len(tokens)==4:
			tokens.pop(0)
			target = tokens.pop(0)
			x_val = tokens.pop(0)
			y_val = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			x_val = is_int(x_val)
			if x_val==None:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}move: Invalid X value")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Invalid X value passed to {config.ISSUE_COMMAND_SYMBOL}move")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			y_val = is_int(y_val)
			if y_val==None:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}move: Invalid Y value")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Invalid Y Value passed to {config.ISSUE_COMMAND_SYMBOL}move")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			w = gui.getSubWindow(target,window.client)
			if w:
				if gui.is_valid_position(w,x_val,y_val):
					w.move(x_val,y_val)
				else:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+"move: Not a valid subwindow position")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',"Not a valid subwindow position")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}move: Subwindow \""+target+"\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'move' and len(tokens)==3:
			tokens.pop(0)
			x_val = tokens.pop(0)
			y_val = tokens.pop(0)

			x_val = is_int(x_val)
			if x_val==None:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}move: Invalid X value")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Invalid X value passed to {config.ISSUE_COMMAND_SYMBOL}move")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			y_val = is_int(y_val)
			if y_val==None:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}move: Invalid Y value")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Invalid Y value passed to {config.ISSUE_COMMAND_SYMBOL}move")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			w = gui.getSubWindow(window.name,window.client)
			if w:
				if gui.is_valid_position(w,x_val,y_val):
					w.move(x_val,y_val)
				else:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"move: Not a valid subwindow position")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',"Not a valid subwindow position")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}move: Subwindow \""+window.name+"\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Subwindow \""+window.name+"\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'move' and len(tokens)==1:
			w = gui.getSubWindow(window.name,window.client)
			x_val = w.x()
			y_val = w.y()
			t = Message(SYSTEM_MESSAGE,'',f"{window.name}: X:{x_val} Y:{y_val}")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'move':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"move [SERVER] [WINDOW] X Y")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"move [SERVER] [WINDOW] X Y")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /size |
	# |-------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'size' and len(tokens)==5:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)
			width = tokens.pop(0)
			height = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			width = is_int(width)
			if width==None:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}size: Invalid width")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Invalid width passed to {config.ISSUE_COMMAND_SYMBOL}size")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			height = is_int(height)
			if height==None:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}size: Invalid height")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Invalid height passed to {config.ISSUE_COMMAND_SYMBOL}size")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			swins = gui.getAllServerWindows()
			for win in swins:
				if server in win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.resize(width,height)
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}size: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				if server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.resize(width,height)
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}size: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}size: Server \""+server+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Server \""+server+"\" not found")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'size' and len(tokens)==4:
			tokens.pop(0)
			target = tokens.pop(0)
			width = tokens.pop(0)
			height = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			width = is_int(width)
			if width==None:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}size: Invalid width")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Invalid width passed to {config.ISSUE_COMMAND_SYMBOL}size")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			height = is_int(height)
			if height==None:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}size: Invalid height")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Invalid height passed to {config.ISSUE_COMMAND_SYMBOL}size")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			w = gui.getSubWindow(target,window.client)
			if w:
				w.resize(width,height)
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}size: Subwindow \""+target+"\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'size' and len(tokens)==3:
			tokens.pop(0)
			width = tokens.pop(0)
			height = tokens.pop(0)

			width = is_int(width)
			if width==None:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}size: Invalid width")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Invalid width passed to {config.ISSUE_COMMAND_SYMBOL}size")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			height = is_int(height)
			if height==None:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}size: Invalid height")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Invalid height passed to {config.ISSUE_COMMAND_SYMBOL}size")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			w = gui.getSubWindow(window.name,window.client)
			if w:
				w.resize(width,height)
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}size: Subwindow \""+window.name+"\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Subwindow \""+window.name+"\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'size' and len(tokens)==1:
			w = gui.getSubWindow(window.name,window.client)
			width = w.width()
			height = w.height()
			t = Message(SYSTEM_MESSAGE,'',f"{window.name}: {width}x{height}")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'size':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"size [SERVER] [WINDOW] WIDTH HEIGHT")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"size [SERVER] [WINDOW] WIDTH HEIGHT")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |------|
	# | /rem |
	# |------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'rem':
			# Does absolutely nothing
			return True

	# |----------|
	# | /quitall |
	# |----------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'quitall' and len(tokens)==1:

			msg = config.DEFAULT_QUIT_MESSAGE
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			if config.INTERPOLATE_ALIASES_INTO_QUIT_MESSAGE:
				buildTemporaryAliases(gui,window)
				msg = interpolateAliases(msg,window)

			gui.disconnectAll(msg)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'quitall' and len(tokens)>=2:
			tokens.pop(0)
			msg = ' '.join(tokens)

			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)

			if config.INTERPOLATE_ALIASES_INTO_QUIT_MESSAGE:
				buildTemporaryAliases(gui,window)
				msg = interpolateAliases(msg,window)

			gui.disconnectAll(msg)
			return True

	# |---------------|
	# | /forcequitall |
	# |---------------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'forcequitall' and len(tokens)==1:

			msg = config.DEFAULT_QUIT_MESSAGE
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			if config.INTERPOLATE_ALIASES_INTO_QUIT_MESSAGE:
				buildTemporaryAliases(gui,window)
				msg = interpolateAliases(msg,window)

			gui.disconnectAll(msg,True)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'forcequitall' and len(tokens)>=2:
			tokens.pop(0)
			msg = ' '.join(tokens)

			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)

			if config.INTERPOLATE_ALIASES_INTO_QUIT_MESSAGE:
				buildTemporaryAliases(gui,window)
				msg = interpolateAliases(msg,window)

			gui.disconnectAll(msg,True)
			return True

	# |---------|
	# | /prints |
	# |---------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'prints' and len(tokens)==2:
			tokens.pop(0)
			msg = tokens.pop(0)
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			t = Message(SYSTEM_MESSAGE,'',f"{msg}")
			t.system = False
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'prints' and len(tokens)==3:
			tokens.pop(0)
			target = tokens.pop(0)
			msg = tokens.pop(0)

			if target==BLANK_OR_SERVER_WINDOW_SYMBOL and config.ALLOW_PRINT_TO_ALL_WINDOWS:
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				for w in gui.getAllAllConnectedWindows():
					t = Message(SYSTEM_MESSAGE,'',f"{msg}")
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			elif target==BLANK_OR_SERVER_WINDOW_SYMBOL and not config.ALLOW_PRINT_TO_ALL_WINDOWS:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+"prints cannot print to all subwindows")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',config.ISSUE_COMMAND_SYMBOL+"prints cannot print to all subwindows")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			w = gui.getSubWindow(target,window.client)
			if w:
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(SYSTEM_MESSAGE,'',f"{msg}")
				t.system = False
				if hasattr(w,"widget"):
					w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				msg = f"{target} {msg}"
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(SYSTEM_MESSAGE,'',f"{msg}")
				t.system = False
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'prints' and len(tokens)>=4:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)
			msg = ' '.join(tokens)

			if server==BLANK_OR_SERVER_WINDOW_SYMBOL and config.ALLOW_PRINT_TO_ALL_WINDOWS:
				msg = f"{target} {msg}"
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				for w in gui.getAllAllConnectedWindows():
					t = Message(SYSTEM_MESSAGE,'',f"{msg}")
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			elif server==BLANK_OR_SERVER_WINDOW_SYMBOL and not config.ALLOW_PRINT_TO_ALL_WINDOWS:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+"prints cannot print to all subwindows")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',config.ISSUE_COMMAND_SYMBOL+"prints cannot print to all subwindows")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			displayed = False
			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
						if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
						if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
						if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
						t = Message(SYSTEM_MESSAGE,'',f"{msg}")
						t.system = False
						if hasattr(w,"widget"):
							w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

				elif server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
						if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
						if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
						if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
						t = Message(SYSTEM_MESSAGE,'',f"{msg}")
						t.system = False
						if hasattr(w,"widget"):
							w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			if displayed: return True

			msg = f"{target} {msg}"

			w = gui.getSubWindow(server,window.client)
			if w:
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(SYSTEM_MESSAGE,'',f"{msg}")
				t.system = False
				if hasattr(w,"widget"):
					w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				msg = f"{server} {msg}"
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(SYSTEM_MESSAGE,'',f"{msg}")
				t.system = False
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'prints' and len(tokens)==1:
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"prints [SERVER] [WINDOW] TEXT...")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"prints [SERVER] [WINDOW] TEXT...")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /close |
	# |--------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'close' and len(tokens)==1:
			w = gui.getSubWindow(window.name,window.client)
			w.close()
			gui.buildWindowbar()
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'close' and len(tokens)==3:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.close()
						gui.buildWindowbar()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}close: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				if server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.close()
						gui.buildWindowbar()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}close: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}close: Server \""+server+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				t = Message(ERROR_MESSAGE,'',"Server \""+server+"\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'close' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			w = gui.getSubWindow(target,window.client)
			if w:
				w.close()
				gui.buildWindowbar()
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}close: Subwindow \""+target+"\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'close':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"close [SERVER] [WINDOW]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"close [SERVER] [WINDOW]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |---------|
	# | /window |
	# |---------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==1:
			results = []
			for w in gui.getAllAllConnectedSubWindows():
				if w.isVisible():
					v = "visible"
				else:
					v = "hidden"
				width = w.width()
				height = w.height()
				x_val = w.x()
				y_val = w.y()
				c = w.widget()
				if c.window_type==CHANNEL_WINDOW:
					entry = f"{c.name} - Channel ({c.client.server}:{c.client.port}, {v}, {width}x{height}, X:{x_val} Y:{y_val})"
				elif c.window_type==PRIVATE_WINDOW:
					entry = f"{c.name} - Private Chat ({c.client.server}:{c.client.port}, {v}, {width}x{height}, X:{x_val} Y:{y_val})"
				elif c.window_type==SERVER_WINDOW:
					entry = f"{c.name} - Server ({c.client.server}:{c.client.port}, {v}, {width}x{height}, X:{x_val} Y:{y_val})"
				results.append(entry)

			# Sort the windows alphabetically
			results = sorted(results, key=lambda x: x.lstrip("#&!+"))

			mdi_viewport = gui.MDI.viewport()
			viewport_size = mdi_viewport.size()
			screen = gui.app.primaryScreen()
			size = screen.size()
			opacity = round(gui.windowOpacity() * 100)
			position = gui.pos()
			mw_size = gui.size()

			t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Main window information")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

			if gui.isMaximized():
				t = Message(SYSTEM_MESSAGE,'',f"Main window location: Maximized")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			elif gui.isMinimized():
				t = Message(SYSTEM_MESSAGE,'',f"Main window location: Minimized")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				t = Message(SYSTEM_MESSAGE,'',f"Main window location: {position.x()}x{position.y()}")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

			t = Message(SYSTEM_MESSAGE,'',f"Main window size: {mw_size.width()}x{mw_size.height()}")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

			if opacity<100:
				t = Message(SYSTEM_MESSAGE,'',f"Transparency: {opacity}%")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

			t = Message(SYSTEM_MESSAGE,'',f"Desktop area: {size.width()}x{size.height()}")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

			t = Message(SYSTEM_MESSAGE,'',f"Subwindow display area: {viewport_size.width()}x{viewport_size.height()}")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

			if len(results)>1:
					t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {len(results)} subwindows")
			else:
				t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {len(results)} subwindow")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

			for r in results:
				t = Message(SYSTEM_MESSAGE,'',f"{r}")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

			t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"End subwindow list")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

			return True

		# /window layout
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='layout':

				if not config.ENABLE_SCRIPTING_ENGINE:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window layout: Scripting is disabled")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',"Scripting is disabled")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				results = []

				results.append(f"{config.ISSUE_COMMAND_SYMBOL}rem Subwindow layout script")

				if config.TIMESTAMP_24_HOUR:
					if config.SHOW_TIMESTAMPS_IN_UTC:
						current_date = datetime.fromtimestamp(datetime.timestamp(datetime.now()),tz=timezone.utc).strftime(config.TIMESTAMP_FORMAT+' UTC %m/%d/%Y')
					else:
						current_date = datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime(config.TIMESTAMP_FORMAT+' %m/%d/%Y')
				else:
					if config.SHOW_TIMESTAMPS_IN_UTC:
						current_date = datetime.fromtimestamp(datetime.timestamp(datetime.now()),tz=timezone.utc).strftime(config.TIMESTAMP_FORMAT+' %p UTC %m/%d/%Y')
					else:
						current_date = datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime(config.TIMESTAMP_FORMAT+' %p %m/%d/%Y')

				results.append(f"{config.ISSUE_COMMAND_SYMBOL}rem Generated at {current_date}\n")

				calling_window_is_visible = True
				for w in gui.getAllAllConnectedSubWindows():
					width = w.width()
					height = w.height()
					x_val = w.x()
					y_val = w.y()
					opacity = w.widget().opacity
					if w.widget().window_type==SERVER_WINDOW:
						win_name = BLANK_OR_SERVER_WINDOW_SYMBOL
					else:
						win_name = w.widget().name
					results.append(f"{config.ISSUE_COMMAND_SYMBOL}size {w.widget().client.server} {win_name} {width} {height}")
					results.append(f"{config.ISSUE_COMMAND_SYMBOL}move {w.widget().client.server} {win_name} {x_val} {y_val}")
					results.append(f"{config.ISSUE_COMMAND_SYMBOL}fade {w.widget().client.server} {win_name} {opacity}")
					if not w.isVisible():
						results.append(f"{config.ISSUE_COMMAND_SYMBOL}hide {w.widget().client.server} {win_name}")
					else:
						results.append(f"{config.ISSUE_COMMAND_SYMBOL}show {w.widget().client.server} {win_name}")

					if w.widget().subwindow_id==window.subwindow_id:
						if not w.isVisible(): calling_window_is_visible = False

				if calling_window_is_visible:
					if window.window_type==SERVER_WINDOW:
						win_name = BLANK_OR_SERVER_WINDOW_SYMBOL
					else:
						win_name = window.name
					results.append(f"\n{config.ISSUE_COMMAND_SYMBOL}rem Set focus on the calling subwindow")
					results.append(f"{config.ISSUE_COMMAND_SYMBOL}show {window.client.server} {win_name}")

				gui.newEditorWindowContents("\n".join(results))
				return True

		# /window layout FILENAME
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==3:
			if tokens[1].casefold()=='layout':

				if not config.ENABLE_SCRIPTING_ENGINE:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window layout: Scripting is disabled")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',"Scripting is disabled")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				results = []

				results.append(f"{config.ISSUE_COMMAND_SYMBOL}rem Subwindow layout script")

				if config.TIMESTAMP_24_HOUR:
					if config.SHOW_TIMESTAMPS_IN_UTC:
						current_date = datetime.fromtimestamp(datetime.timestamp(datetime.now()),tz=timezone.utc).strftime(config.TIMESTAMP_FORMAT+' UTC %m/%d/%Y')
					else:
						current_date = datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime(config.TIMESTAMP_FORMAT+' %m/%d/%Y')
				else:
					if config.SHOW_TIMESTAMPS_IN_UTC:
						current_date = datetime.fromtimestamp(datetime.timestamp(datetime.now()),tz=timezone.utc).strftime(config.TIMESTAMP_FORMAT+' %p UTC %m/%d/%Y')
					else:
						current_date = datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime(config.TIMESTAMP_FORMAT+' %p %m/%d/%Y')
				results.append(f"{config.ISSUE_COMMAND_SYMBOL}rem Generated at {current_date}\n")

				calling_window_is_visible = True
				for w in gui.getAllAllConnectedSubWindows():
					width = w.width()
					height = w.height()
					x_val = w.x()
					y_val = w.y()
					opacity = w.widget().opacity
					if w.widget().window_type==SERVER_WINDOW:
						win_name = BLANK_OR_SERVER_WINDOW_SYMBOL
					else:
						win_name = w.widget().name
					results.append(f"{config.ISSUE_COMMAND_SYMBOL}size {w.widget().client.server} {win_name} {width} {height}")
					results.append(f"{config.ISSUE_COMMAND_SYMBOL}move {w.widget().client.server} {win_name} {x_val} {y_val}")
					results.append(f"{config.ISSUE_COMMAND_SYMBOL}fade {w.widget().client.server} {win_name} {opacity}")
					if not w.isVisible():
						results.append(f"{config.ISSUE_COMMAND_SYMBOL}hide {w.widget().client.server} {win_name}")
					else:
						results.append(f"{config.ISSUE_COMMAND_SYMBOL}show {w.widget().client.server} {win_name}")

					if w.widget().subwindow_id==window.subwindow_id:
						if not w.isVisible(): calling_window_is_visible = False

				if calling_window_is_visible:
					if window.window_type==SERVER_WINDOW:
						win_name = BLANK_OR_SERVER_WINDOW_SYMBOL
					else:
						win_name = window.name
					results.append(f"\n{config.ISSUE_COMMAND_SYMBOL}rem Set focus on the calling subwindow")
					results.append(f"{config.ISSUE_COMMAND_SYMBOL}show {window.client.server} {win_name}")

				tokens.pop(0)
				tokens.pop(0)
				output_file = tokens.pop(0)
				_, file_extension = os.path.splitext(output_file)
				if file_extension=='':
					efl = len(f"{SCRIPT_FILE_EXTENSION}")+1
					if output_file[-efl:].casefold()!=f".{SCRIPT_FILE_EXTENSION}": output_file = output_file+f".{SCRIPT_FILE_EXTENSION}"

				ffile = os.path.join(SCRIPTS_DIRECTORY,output_file)
				f = open(ffile,mode="w",encoding="utf-8",errors="ignore")
				f.write("\n".join(results))
				f.close()

				t = Message(SYSTEM_MESSAGE,'',f"Layout script written to {output_file}")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# /window ontop
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='ontop':
				if gui.ontop:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window ontop: On-top mode is turned on by command-line flag")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',"On-top mode is turned on by command-line flag")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				if config.ALWAYS_ON_TOP:
					config.ALWAYS_ON_TOP = False
					gui.setWindowFlags(gui.windowFlags() & ~Qt.WindowStaysOnTopHint)
					if gui.hotkey_manager!=None: gui.hotkey_manager.toggleTop()
					if gui.ignore_manager!=None: gui.ignore_manager.toggleTop()
					if gui.plugin_manager!=None: gui.plugin_manager.toggleTop()
					gui.show()
				else:
					config.ALWAYS_ON_TOP = True
					gui.setWindowFlags(gui.windowFlags() | Qt.WindowStaysOnTopHint)
					if gui.hotkey_manager!=None: gui.hotkey_manager.toggleTop()
					if gui.ignore_manager!=None: gui.ignore_manager.toggleTop()
					if gui.plugin_manager!=None: gui.plugin_manager.toggleTop()
					gui.show()
				config.save_settings(config.CONFIG_FILE)
				gui.buildSettingsMenu()
				return True

		# /window fullscreen
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='fullscreen':
				if gui.fullscreen:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window fullscreen: Full screen mode is turned on by command-line flag")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',"Full screen mode is turned on by command-line flag")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				if config.SHOW_FULL_SCREEN:
					config.SHOW_FULL_SCREEN = False
					if gui.was_maximized:
						gui.showMaximized()
					else:
						gui.showNormal()
				else:
					if gui.isMaximized(): gui.was_maximized = True
					config.SHOW_FULL_SCREEN = True
					gui.showFullScreen()
				config.save_settings(config.CONFIG_FILE)
				gui.buildSettingsMenu()
				return True

		# /window pause
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='pause':
				if not config.ENABLE_PLUGINS:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window pause: Plugins are disabled")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"Plugins are disabled")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				if len(plugins.PLUGINS)>0:
					t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {len(plugins.PLUGINS)} plugins")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					for p in plugins.PLUGINS:
						if plugins.paused(p):
							t = Message(SYSTEM_MESSAGE,'',f"{p._class} - {p.NAME} {p.VERSION} ({p._basename}) (paused)")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(SYSTEM_MESSAGE,'',f"{p._class} - {p.NAME} {p.VERSION} ({p._basename})")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					t = Message(TEXT_HORIZONTAL_MESSAGE,'',"End plugin list")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					t = Message(SYSTEM_MESSAGE,'',f"No plugins installed")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==3:
			if tokens[1].casefold()=='pause':
				if not config.ENABLE_PLUGINS:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window pause: Plugins are disabled")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"Plugins are disabled")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				tokens.pop(0)
				tokens.pop(0)
				target = tokens.pop(0)
				for p in plugins.PLUGINS:
					if target==p._class:
						if plugins.paused(p):
							plugins.unpause(p)
							t = Message(SYSTEM_MESSAGE,'',f"Plugin {target} unpaused")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							plugins.pause(p)
							t = Message(SYSTEM_MESSAGE,'',f"Plugin {target} paused")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window pause: Plugin \"{target}\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Plugin \"{target}\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# /window install
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='install':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"window install FILE")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"window install FILE")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# /window uninstall
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='uninstall':
				if not config.ENABLE_PLUGINS:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window uninstall: Plugins are disabled")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"Plugins are disabled")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				p = plugins.list_all_plugins()
				if len(p)>0:
					t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {len(p)} plugins")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					for plug in p:
						t = Message(SYSTEM_MESSAGE,'',f"{plug} ({p[plug]})")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"End plugin list")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					t = Message(SYSTEM_MESSAGE,'',f"No plugins installed")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# /window uninstall FILE
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==3:
			if tokens[1].casefold()=='uninstall':

				if not config.ENABLE_PLUGINS:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window uninstall: Plugins are disabled")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"Plugins are disabled")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				
				tokens.pop(0)
				tokens.pop(0)
				plugin = tokens.pop(0)

				file_path = os.path.join(plugins.PLUGIN_DIRECTORY, plugin)
				name_without_extension, extension = os.path.splitext(plugin)
				icon_path = os.path.join(plugins.PLUGIN_DIRECTORY, name_without_extension+".png")
				uninstalled_plugin = plugins.get_plugin(file_path)

				uninstalled = False
				if os.path.exists(file_path) and file_path.endswith(".py"):
					try:
						os.remove(file_path)
						uninstalled = True
					except OSError as e:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window uninstall: {e}")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						t = Message(ERROR_MESSAGE,'',f"{e}")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True

				if os.path.exists(icon_path) and icon_path.endswith(".png"):
					try:
						os.remove(icon_path)
					except OSError as e:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window uninstall: {e}")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						t = Message(ERROR_MESSAGE,'',f"{e}")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
				if uninstalled:
					if config.RELOAD_PLUGINS_AFTER_UNINSTALL:
						plugins.call(gui,"unload")
						if uninstalled_plugin!=None: plugins.uninstall(uninstalled_plugin)
						errors = plugins.load_plugins(gui)
						if len(errors)>0:
							if is_script:
								add_halt(script_id)
								if config.DISPLAY_SCRIPT_ERRORS:
									t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Plugin load errors: {', '.join(errors)}")
									window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
								return True
							t = Message(ERROR_MESSAGE,'',f"Plugin load errors: {', '.join(errors)}")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(SYSTEM_MESSAGE,'',f"Plugin \"{plugin}\" uninstalled")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					else:
						if uninstalled_plugin!=None:
							plugins.remove_plugin(uninstalled_plugin)
							if gui.plugin_manager!=None: gui.plugin_manager.refresh()
							t = Message(SYSTEM_MESSAGE,'',f"Plugin \"{plugin}\" uninstalled")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							if is_script:
								add_halt(script_id)
								if config.DISPLAY_SCRIPT_ERRORS:
									t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window uninstall: \"{plugin}\" uninstalled, but not removed from memory")
									window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
								return True
							t = Message(ERROR_MESSAGE,'',f"\"{plugin}\" uninstalled, but not removed from memory")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				else:
					t = Message(SYSTEM_MESSAGE,'',f"Plugin \"{plugin}\" was not uninstalled, or does not exist")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				return True

		# /window install FILE
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)>=3:
			if tokens[1].casefold()=='install':
				if not config.ENABLE_PLUGINS:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window install: Plugins are disabled")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"Plugins are disabled")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				
				tokens.pop(0)
				tokens.pop(0)
				file = " ".join(tokens)

				efile = find_file(file,None)
				if not efile:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window install: \"{file}\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{file}\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				
				file = efile

				base = os.path.basename(file)
				name_without_extension, extension = os.path.splitext(file)
				if extension==".py":
					imported_file = os.path.join(plugins.PLUGIN_DIRECTORY,base)

					if not config.OVERWRITE_PLUGINS_ON_IMPORT:
						if os.path.isfile(imported_file):
							if is_script:
								add_halt(script_id)
								if config.DISPLAY_SCRIPT_ERRORS:
									t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window install: \"{imported_file}\" already exists")
									window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
								return True
							t = Message(ERROR_MESSAGE,'',f" \"{imported_file}\" already exists")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True

					try:
						shutil.copy(file, imported_file)
					except FileNotFoundError:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window install: \"{file}\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						t = Message(ERROR_MESSAGE,'',f"\"{file}\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					except Exception as e:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window install: {e}")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						t = Message(ERROR_MESSAGE,'',f"{e}")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True

					plugin_icon = name_without_extension + ".png"
					if os.path.isfile(plugin_icon):
						base = os.path.basename(plugin_icon)
						imported_file = os.path.join(plugins.PLUGIN_DIRECTORY,base)
						try:
							shutil.copy(plugin_icon, imported_file)
						except FileNotFoundError:
							if is_script:
								add_halt(script_id)
								if config.DISPLAY_SCRIPT_ERRORS:
									t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window install: \"{plugin_icon}\" not found")
									window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
								return True
							t = Message(ERROR_MESSAGE,'',f"\"{plugin_icon}\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						except Exception as e:
							if is_script:
								add_halt(script_id)
								if config.DISPLAY_SCRIPT_ERRORS:
									t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window install: {e}")
									window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
								return True
							t = Message(ERROR_MESSAGE,'',f"{e}")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True

					plugins.call(gui,"unload")
					errors = plugins.load_plugins(gui)
					if len(errors)>0:
						t = Message(ERROR_MESSAGE,'',f"Plugin load errors: {', '.join(errors)}")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					else:
						t = Message(SYSTEM_MESSAGE,'',f"Plugin \"{file}\" installed")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				elif extension==".zip":
					try:
						unextracted = []
						with zipfile.ZipFile(file, 'r') as zf:
							for member in zf.infolist():
								file_path = os.path.join(plugins.PLUGIN_DIRECTORY, member.filename)

								extract_file = False
								name_without_extension, extension = os.path.splitext(file_path)
								if extension.casefold()=='.py' or extension.casefold()=='.png': extract_file = True

								if not config.OVERWRITE_PLUGINS_ON_IMPORT:
									if os.path.isfile(file_path):
										extract_file = False
										unextracted.append(member.filename)

								if extract_file: zf.extract(member, plugins.PLUGIN_DIRECTORY)

								if config.IMPORT_SCRIPTS_IN_PLUGINS:
									file_path = os.path.join(SCRIPTS_DIRECTORY, member.filename)

									extract_file = False
									name_without_extension, extension = os.path.splitext(file_path)
									if extension.casefold()=='.'+SCRIPT_FILE_EXTENSION: extract_file = True

									if not config.OVERWRITE_PLUGINS_ON_IMPORT:
										if os.path.isfile(file_path):
											extract_file = False
											unextracted.append(member.filename)

									if extract_file: zf.extract(member, SCRIPTS_DIRECTORY)

					except zipfile.BadZipFile:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window install: \"{file}\" is not a valid ZIP file")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						t = Message(ERROR_MESSAGE,'',f"\"{file}\" is not a valid ZIP file")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					except FileNotFoundError:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window install: \"{file}\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						t = Message(ERROR_MESSAGE,'',f"\"{file}\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					except Exception as e:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window install: {e}")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						t = Message(ERROR_MESSAGE,'',f"{e}")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True

					if len(unextracted)>0:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window install: Files not overwritten: {', '.join(unextracted)}")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
						t = Message(ERROR_MESSAGE,'',f"Files not overwritten: {', '.join(unextracted)}")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True

					plugins.call(gui,"unload")
					errors = plugins.load_plugins(gui)
					if len(errors)>0:
						t = Message(ERROR_MESSAGE,'',f"Plugin load errors: {', '.join(errors)}")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					else:
						t = Message(SYSTEM_MESSAGE,'',f"Plugin \"{file}\" installed")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window install: \"{file}\" is not a Python file or ZIP")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"Usage: \"{file}\" is not a Python file or ZIP")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				return True

		# /window plugin
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='plugin':
				if not config.ENABLE_PLUGINS:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window plugin: Plugins are disabled")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"Plugins are disabled")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				gui.openPlugin()
				return True

		# /window hotkey
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='hotkey':
				if not config.ENABLE_HOTKEYS:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window hotkey: Hotkeys are disabled")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"Hotkeys are disabled")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				gui.openHotkeys()
				return True

		# /window fade NUMBER
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==3:
			if tokens[1].casefold()=='fade':
				tokens.pop(0)
				tokens.pop(0)
				perc = tokens.pop(0)
				p = is_int(perc)
				if p==None:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window fade: \"{perc}\" is not a number")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{perc}\" is not a number")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				if p>100 or p<1:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window fade: \"{perc}\" is not a number between 1 and 100")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{perc}\" is not a number between 1 and 100")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				gui.setWindowOpacity(p/100)
				return True

		# /window fade
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='fade':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"window fade PERCENTAGE")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"window fade PERCENTAGE")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# /window next
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='next':
				gui.MDI.activateNextSubWindow()
				return True

		# /window previous
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='previous':
				gui.MDI.activatePreviousSubWindow()
				return True

		# /window cascade
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='cascade':
				gui.MDI.cascadeSubWindows()
				return True

		# /window tile
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='tile':
				gui.MDI.tileSubWindows()
				return True

		# /window logs
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='logs':
				QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: gui.menuExportLog())
				return True

		# /window logs target
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==3:
			if tokens[1].casefold()=='logs':
				target = tokens[2]
				QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: gui.menuExportLogTarget(target))
				return True

		# /window settings
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='settings':
				gui.openSettings()
				return True

		# /window readme
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='readme':
				gui.menuReadMeCmd()
				return True

		# /window move X Y
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==4:
			if tokens[1].casefold()=='move':
				tokens.pop(0)
				tokens.pop(0)
				x_val = tokens.pop(0)
				y_val = tokens.pop(0)
				
				x_val = is_int(x_val)
				if x_val==None:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window move: Invalid X value")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"Invalid X value passed to {config.ISSUE_COMMAND_SYMBOL}window move")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				y_val = is_int(y_val)
				if y_val==None:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window move: Invalid Y value")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"Invalid Y value passed to {config.ISSUE_COMMAND_SYMBOL}window move")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				if gui.is_move_valid_on_screen(gui,x_val,y_val):
					if gui.isMaximized() or gui.isMinimized(): gui.showNormal()
					gui.move(x_val,y_val)
				else:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window move: Not a valid subwindow position")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',"Not a valid subwindow position")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# /window move
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='move':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"window move X Y")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"window move X Y")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# /window size X Y
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==4:
			if tokens[1].casefold()=='size':
				tokens.pop(0)
				tokens.pop(0)
				x_val = tokens.pop(0)
				y_val = tokens.pop(0)
				
				x_val = is_int(x_val)
				if x_val==None:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window size: Invalid width")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"Invalid width value passed to {config.ISSUE_COMMAND_SYMBOL}window size")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				y_val = is_int(y_val)
				if y_val==None:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}window size: Invalid height")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"Invalid height passed to {config.ISSUE_COMMAND_SYMBOL}window size")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				if gui.isMaximized() or gui.isMinimized(): gui.showNormal()
				gui.resize(x_val,y_val)
				return True

		# /window size
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='size':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"window size WIDTH HEIGHT")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"window size WIDTH HEIGHT")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# /window restart
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='restart':
				gui.settingsRestart()
				return True

		# /window minimize
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='minimize':
				gui.showMinimized()
				return True
			if tokens[1].casefold()=='min':
				gui.showMinimized()
				return True

		# /window maximized
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='maximize':
				gui.showMaximized()
				return True
			if tokens[1].casefold()=='max':
				gui.showMaximized()
				return True

		# /window restore
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window' and len(tokens)==2:
			if tokens[1].casefold()=='restore':
				gui.showNormal()
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'window':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"window [COMMAND] [X] [Y]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"window [COMMAND] [X] [Y]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /show |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'show' and len(tokens)==1:
			w = gui.getSubWindow(window.name,window.client)
			w.show()
			gui.buildWindowbar()
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'show' and len(tokens)==3:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						gui.showSubWindow(w)
						if hasattr(w.widget(),"input"): w.widget().input.setFocus()
						gui.buildWindowbar()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}show: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				if server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						gui.showSubWindow(w)
						if hasattr(w.widget(),"input"): w.widget().input.setFocus()
						gui.buildWindowbar()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}show: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}show: Server \""+server+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				t = Message(ERROR_MESSAGE,'',"Server \""+server+"\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'show' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			w = gui.getSubWindowHostid(target,window.client)
			if w:
				gui.showSubWindow(w)
				if hasattr(w.widget(),"input"): w.widget().input.setFocus()
				gui.buildWindowbar()
				return True

			w = gui.getSubWindow(target,window.client)
			if w:
				gui.showSubWindow(w)
				if hasattr(w.widget(),"input"): w.widget().input.setFocus()
				gui.buildWindowbar()
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}show: Subwindow \""+target+"\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'show':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"show [SERVER] [WINDOW]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"show [SERVER] [WINDOW]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /hide |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'hide' and len(tokens)==1:
			w = gui.getSubWindow(window.name,window.client)
			w.hide()
			gui.buildWindowbar()
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'hide' and len(tokens)==3:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.hide()
						gui.buildWindowbar()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}hide: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				if server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.hide()
						gui.buildWindowbar()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}hide: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}hide: Server \""+server+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				t = Message(ERROR_MESSAGE,'',"Server \""+server+"\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'hide' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			w = gui.getSubWindowHostid(target,window.client)
			if w:
				w.hide()
				gui.buildWindowbar()
				return True
			
			w = gui.getSubWindow(target,window.client)
			if w:
				w.hide()
				gui.buildWindowbar()
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}hide: Subwindow \""+target+"\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'hide':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"hide [SERVER] [WINDOW]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"hide [SERVER] [WINDOW]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /delay |
	# |--------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'delay':
			if not config.ENABLE_DELAY_COMMAND:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+"delay has been disabled in settings")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',config.ISSUE_COMMAND_SYMBOL+"delay has been disabled in settings")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'delay' and len(tokens)>=3:
			tokens.pop(0)
			wait = tokens.pop(0)
			command = ' '.join(tokens)

			try:
				wait = float(wait)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+"delay requires a numerical argument")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"delay requires a numerical argument")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			script_id = str(uuid.uuid4())
			gui.scripts[script_id] = DelayThread(script_id,gui,window,command,wait)
			gui.scripts[script_id].threadEnd.connect(execute_script_end)
			gui.scripts[script_id].finished.connect(execute_delay)
			gui.scripts[script_id].start()
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'delay':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"delay SECONDS COMMAND...")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"delay SECONDS COMMAND...")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /query |
	# |--------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'query' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)
			if target[:1]=='#' or target[:1]=='&' or target[:1]=='!' or target[:1]=='+':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}query: \"{target}\" appears to be a channel name and not a nickname")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{target}\" appears to be a channel name and not a nickname")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			if target.casefold()==window.client.nickname.casefold():
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}query: \"{target}\" is yourself")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{target}\" is yourself")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			if config.QUERY_CHECKS_FOR_ONLINE_STATUS:
				if target in window.client.all_visible_nicknames:
					# If the target nick is "visible", just open
					# or go to the private chat window
					w = gui.openPrivate(window.client,target)
					if w: w.show()
				else:
					# If the target is NOT "visible", use ISON
					# to see if they're online
					window.client.ison_checks[target] = time.time()
					window.client.sendLine(f"ISON {target}")
			else:
				w = gui.openPrivate(window.client,target)
				if w: w.show()
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'query':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"query NICKNAME")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"query NICKNAME")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-----|
	# | /me |
	# |-----|
	if window.window_type==SERVER_WINDOW:
		if len(tokens)>=1:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'me' and len(tokens)>=3:
				tokens.pop(0)
				target = tokens.pop(0)
				msg = ' '.join(tokens)

				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

				# if not is_valid_message_target(target,window.client):
				# 	if is_script:
				# 		add_halt(script_id)
				# 		if config.DISPLAY_SCRIPT_ERRORS:
				# 			t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}msg: \"{target}\" is not a valid message target")
				# 			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				# 		return True
				# 	t = Message(ERROR_MESSAGE,'',f"\"{target}\" is not a valid message target")
				# 	window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				# 	return True
				
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)

				if config.CREATE_WINDOW_FOR_OUTGOING_PRIVATE_MESSAGES:
					if target[:1]!='#' and target[:1]!='&' and target[:1]!='!' and target[:1]!='+':
						w = gui.newPrivateWindow(target,window.client)

				if config.WRITE_OUTGOING_PRIVATE_MESSAGES_TO_CURRENT_WINDOW and not config.CREATE_WINDOW_FOR_OUTGOING_PRIVATE_MESSAGES:
					if not is_script:
						t = Message(ACTION_MESSAGE,PRIVATE_MESSAGE_INDICATOR+target+" "+window.client.nickname,msg)
						window.writeText(t)

				window.client.describe(target,msg)
				return True
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'me':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"me TARGET MESSAGE")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"me TARGET MESSAGE")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

	# |-------|
	# | /ctcp |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'ctcp' and len(tokens)>=3:
			tokens.pop(0)
			request = tokens.pop(0).upper()
			target = tokens.pop(0)
			args = ' '.join(tokens)

			if request=="VERSION":
				args = ''
			elif request=="TIME":
				args = ''
			elif request=="FINGER":
				args = ''
			elif request=="USERINFO":
				args = ''
			elif request=="SOURCE":
				args = ''
			elif request=="PING":
				if args.strip()=='': args = random_alphanumeric_string(8)
				window.client.pings[args] = time.time()
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}ctcp: Invalid request type (not FINGER, PING, SOURCE, TIME, USERINFO, or VERSION)")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Invalid request type (not FINGER, PING, SOURCE, TIME, USERINFO, or VERSION)")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			window.client.ctcpMakeQuery(target, [(request, args)])
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'ctcp':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"ctcp REQUEST USER")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"ctcp REQUEST USER")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /find |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'find' and len(tokens)==1:
			if config.SEARCH_INSTALL_DIRECTORY_FOR_FILES: QApplication.setOverrideCursor(Qt.WaitCursor)
			flist = list_files()

			count = len(flist)
			t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {count} files")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			for f in flist:
				t = Message(SYSTEM_MESSAGE,'',f"{f}")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"End file results")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			if config.SEARCH_INSTALL_DIRECTORY_FOR_FILES: QApplication.restoreOverrideCursor()
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'find' and len(tokens)>=2:
			tokens.pop(0)
			target = ' '.join(tokens)
			QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: display_find_files(window,target))
			return True

	# |---------|
	# | /ignore |
	# |---------|
	if len(tokens)>=1:

		if not config.ENABLE_IGNORE:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'ignore':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}ignore has been disabled in settings")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"{config.ISSUE_COMMAND_SYMBOL}ignore has been disabled in settings")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'ignore' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0).casefold()

			for e in config.IGNORE_LIST:
				if target.casefold()==e.casefold():
					if is_script==True:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}ignore: \"{target}\" is already in the ignore list")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{target}\" is already in the ignore list")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

			t = Message(SYSTEM_MESSAGE,'',f"Ignoring user \"{target}\"")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			config.IGNORE_LIST.append(target)
			config.save_settings(config.CONFIG_FILE)
			gui.reRenderAllChats(True)
			gui.rerenderUserlists()
			if gui.ignore_manager!=None:
				gui.ignore_manager.refresh()
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'ignore':
			# Open the ignore manager
			gui.openIgnore()
			return True

	# |-----------|
	# | /unignore |
	# |-----------|
	if len(tokens)>=1:

		if not config.ENABLE_IGNORE:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unignore':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}unignore has been disabled in settings")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"{config.ISSUE_COMMAND_SYMBOL}unignore has been disabled in settings")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unignore' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0).casefold()

			if target==BLANK_OR_SERVER_WINDOW_SYMBOL:
				config.IGNORE_LIST = []
				t = Message(SYSTEM_MESSAGE,'',f"Unignoring all users")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				config.save_settings(config.CONFIG_FILE)
				gui.reRenderAllChats(True)
				gui.rerenderUserlists()
				if gui.ignore_manager!=None:
					gui.ignore_manager.refresh()
				return True

			if target in config.IGNORE_LIST:
				config.IGNORE_LIST.remove(target)
			else:
				if is_script==True:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}unignore: \"{target}\" is not in the ignore list")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{target}\" is not in the ignore list")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(SYSTEM_MESSAGE,'',f"Unignoring user \"{target}\"")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			config.save_settings(config.CONFIG_FILE)
			gui.reRenderAllChats(True)
			gui.rerenderUserlists()
			if gui.ignore_manager!=None:
				gui.ignore_manager.refresh()
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unignore':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"unignore USER")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"unignore USER")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |---------|
	# | /config |
	# |---------|
	if len(tokens)>=1:

		if not config.ENABLE_CONFIG_COMMAND:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'config':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}config has been disabled in settings")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"{config.ISSUE_COMMAND_SYMBOL}config has been disabled in settings")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'config' and len(tokens)==2:
			if tokens[1].casefold()=='import':

				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}config import cannot be called from scripts")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				options = QFileDialog.Options()
				options |= QFileDialog.DontUseNativeDialog
				fileName, _ = QFileDialog.getOpenFileName(gui,"Import Configuration File", INSTALL_DIRECTORY, f"{APPLICATION_NAME} Configuration File (*.json);;Text Files (*.txt);;All Files (*)", options=options)
				if fileName:
					config.load_settings(fileName)
					config.save_settings(config.CONFIG_FILE)
					gui.reload_settings()
					t = Message(SYSTEM_MESSAGE,'',f"Imported \"{fileName}\" configuration file")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					t = Message(SYSTEM_MESSAGE,'',f"Use {config.ISSUE_COMMAND_SYMBOL}window restart to restart {APPLICATION_NAME}")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				else:
					return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'config' and len(tokens)>=3:
			if tokens[1].casefold()=='import':
				tokens.pop(0)
				tokens.pop(0)
				filename = ' '.join(tokens)
				f = find_file(filename,"json")
				if f!=None:
					config.load_settings(f)
					config.save_settings(config.CONFIG_FILE)
					gui.reload_settings()
					t = Message(SYSTEM_MESSAGE,'',f"Imported \"{f}\" configuration file")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					t = Message(SYSTEM_MESSAGE,'',f"Use {config.ISSUE_COMMAND_SYMBOL}window restart to restart {APPLICATION_NAME}")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				else:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}config import: \"{filename}\" not found or is not readable")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"{config.ISSUE_COMMAND_SYMBOL}config: \"{filename}\" not found or is not readable")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'config' and len(tokens)==2:
			if tokens[1].casefold()=='export':

				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}config export cannot be called from scripts")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				options = QFileDialog.Options()
				options |= QFileDialog.DontUseNativeDialog
				fileName, _ = QFileDialog.getSaveFileName(gui,"Export configuration as...",INSTALL_DIRECTORY,f"{APPLICATION_NAME} Configuration File (*.json);;All Files (*)", options=options)
				if fileName:
					_, file_extension = os.path.splitext(fileName)
					if file_extension=='':
						efl = len("json")+1
						if fileName[-efl:].casefold()!=f".json": fileName = fileName+f".json"
					settings = config.build_settings()
					config.save_settings(fileName,settings)
					t = Message(SYSTEM_MESSAGE,'',f"Exported configuration to \"{fileName}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				else:
					return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'config' and len(tokens)>=3:
			if tokens[1].casefold()=='export':
				tokens.pop(0)
				tokens.pop(0)
				filename = ' '.join(tokens)
				settings = config.build_settings()
				config.save_settings(filename,settings)
				t = Message(SYSTEM_MESSAGE,'',f"Exported configuration to \"{filename}\"")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		# No arguments dumps a list of all editable config values
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'config' and len(tokens)==1:
			settings = config.build_settings()

			count = 0
			results = []
			for s in settings:
				if s=="log_absolutely_all_messages_of_any_type": continue
				if s=="hotkeys": continue
				if s=="application_font": continue
				if s=="default_python_indentation": continue
				if s=="font_kerning_percentage": continue
				if s=="font_kerning_only_for_chat": continue
				if type(settings[s]) is list: continue
				if type(settings[s]) is dict: continue
				count = count + 1
				if type(settings[s]).__name__=='bool':
					dtype = "boolean"
				elif type(settings[s]).__name__=='int':
					dtype = "integer"
				elif type(settings[s]).__name__=='str':
					dtype = "string"
				else:
					dtype = "unknown"
				t = Message(SYSTEM_MESSAGE,'',f"{s} = \"{settings[s]}\" ({dtype})")
				results.append(t)

			# Sort results alphabetically
			results = sorted(results, key=lambda s: s.contents)

			QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: dumpAllConfig(window,count,results))
			return True

		# One argument displays the config value
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'config' and len(tokens)==2:
			settings = config.build_settings()

			tokens.pop(0)
			my_setting = tokens.pop(0)

			# Settings that cannot be edited with /config
			if my_setting in settings:
				if type(settings[my_setting]) is list or \
				type(settings[my_setting]) is dict or \
				my_setting=="log_absolutely_all_messages_of_any_type" or \
				my_setting=="hotkeys" or \
				my_setting=="application_font" or \
				my_setting=="default_python_indentation" or\
				my_setting=="font_kerning_percentage" or\
				my_setting=="font_kerning_only_for_chat":
					t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found 0 config settings containing \"{my_setting}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					t = Message(TEXT_HORIZONTAL_MESSAGE,'',"End config search results")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

			# Display specific setting requested
			if my_setting in settings:
				if type(settings[my_setting]).__name__=='bool':
					dtype = "boolean"
				elif type(settings[my_setting]).__name__=='int':
					dtype = "integer"
				elif type(settings[my_setting]).__name__=='str':
					dtype = "string"
				else:
					dtype = "unknown"
				t = Message(SYSTEM_MESSAGE,'',f"{my_setting} = \"{settings[my_setting]}\" ({dtype})")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				# Search settings for settings containing the requested string
				results = []
				for a in settings:
					if not type(settings[a]) is list and not type(settings[a]) is dict:
						if a=="log_absolutely_all_messages_of_any_type" or a=="hotkeys" or a=="application_font" or a=="default_python_indentation" or a=="font_kerning_percentage" or a=="font_kerning_only_for_chat": continue
						if fnmatch.fnmatch(a,f"*{my_setting}*"):
							results.append(a)

				# If no settings are found, let the user know and return
				if len(results)==0:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}config: No settings found containing \"{my_setting}\"")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"No settings found containing \"{my_setting}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				# Display the search results
				if len(results)>1:
					t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {len(results)} config settings containing \"{my_setting}\"")
				else:
					t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {len(results)} config setting containing \"{my_setting}\"")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

				# Sort results so that they appear alphabetically
				results.sort()

				for r in results:
					if type(settings[r]).__name__=='bool':
						dtype = "boolean"
					elif type(settings[r]).__name__=='int':
						dtype = "integer"
					elif type(settings[r]).__name__=='str':
						dtype = "string"
					else:
						dtype = "unknown"
					t = Message(SYSTEM_MESSAGE,'',f"{r} = \"{settings[r]}\" ({dtype})")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

				t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"End config search results")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		# Two and more, we're editing config values
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'config' and len(tokens)>2:
			settings = config.build_settings()

			tokens.pop(0)
			my_setting = tokens.pop(0)
			my_value = ' '.join(tokens)

			if my_setting in settings:
				if type(settings[my_setting]) is list or \
				type(settings[my_setting]) is dict or \
				my_setting=="log_absolutely_all_messages_of_any_type" or \
				my_setting=="hotkeys" or \
				my_setting=="application_font" or \
				my_setting=="default_python_indentation" or\
				my_setting=="font_kerning_percentage" or\
				my_setting=="font_kerning_only_for_chat":
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}config: \"{my_setting}\" cannot be changed with the {config.ISSUE_COMMAND_SYMBOL}config command")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{my_setting}\" cannot be changed with the {config.ISSUE_COMMAND_SYMBOL}config command")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

			if my_setting in settings:
				try:
					my_value=int(my_value)
				except:
					if str(my_value).casefold()=='true': my_value = True
					if str(my_value).casefold()=='false': my_value = False

				if my_setting=="mdi_workspace_background" and my_value==BLANK_OR_SERVER_WINDOW_SYMBOL: my_value=""
				if my_setting=="subwindow_background" and my_value==BLANK_OR_SERVER_WINDOW_SYMBOL: my_value=""

				if type(my_value)!= type(settings[my_setting]):
					if type(settings[my_setting]).__name__=='bool':
						dtype = "boolean"
					elif type(settings[my_setting]).__name__=='int':
						dtype = "integer"
					elif type(settings[my_setting]).__name__=='str':
						dtype = "string"
					else:
						dtype = "unknown"
					if type(my_value).__name__=='bool':
						itype = "boolean"
					elif type(my_value).__name__=='int':
						itype = "integer"
					elif type(my_value).__name__=='str':
						itype = "string"
					else:
						itype = "unknown"
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}config: \"{my_value}\" is not a valid value for \"{my_setting}\" (value is {itype}, requires {dtype})")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{my_value}\" is not a valid value for \"{my_setting}\" (value is {itype}, requires {dtype})")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				# Make sure the spellcheck language is lowercase
				if my_setting=="default_spellcheck_language":
					my_value = my_value.casefold()

				# Check for sanity
				check = check_for_sane_values(my_setting,my_value)
				if check!=ALL_VALID_SETTINGS:
					if check==INVALID_STYLE:
						qlist = [f"\"{item}\"" for item in QT_STYLES]
						reason = f"must be {join_with_and(qlist,"or")}"
					elif check==INVALID_JUSTIFY:
						reason = "must be \"center\", \"left\", or \"right\""
					elif check==INVALID_COLOR:
						reason = f"not a recognized color"
					elif check==INVALID_LANGUAGE:
						v = ["\"en\"","\"fr\"","\"es\"","\"de\"","\"pt\"","\"it\"","\"nl\"","\"ru\""]
						reason = f"not a valid spellchecker language: {join_with_and(v,"or")}"
					elif check==INVALID_TEXT_STYLE:
						reason = f"not a valid text style"
					elif check==INVALID_ORDER:
						reason = "must be \"creation\", \"stacking\", or \"activation\""
					elif check==INVALID_SOUND:
						reason = "must be a valid WAV file"
					elif check==INVALID_TIME:
						reason = "must be a valid strptime format: https://linux.die.net/man/3/strptime"
					elif check==INVALID_NICK_LENGTH:
						reason = "must be 8 or less characters"
					elif check==INVALID_NICK:
						reason = "invalid nickname"
					elif check==INVALID_NICK_NUMBER:
						reason = "nicknames can't start with numbers"
					elif check==INVALID_SORTING:
						reason = "must be \"creation\", \"reverse\", \"alpha\", or \"ralpha\""
					elif check==INVALID_CODEC:
						reason = "invalid string encoding codec"
					elif check==INVALID_ZERO:
						reason = "must be greater than zero"
					elif check==INVALID_TOO_SMALL:
						reason = "value is too small"
					elif check==INVALID_TOO_BIG:
						reason = "value is too large"
					elif check==INVALID_NEGATIVE:
						reason = "value cannot be less than zero"
					elif check==INVALID_BLANK:
						reason = "value cannot be an empty string"
					elif check==INVALID_IMAGE:
						supported_formats = QImageReader.supportedImageFormats()
						all_filetypes = []
						for fmt in supported_formats:
							ext = fmt.data().decode()
							if ext.upper()=='CUR': continue
							if ext.upper()=='ICO': continue
							all_filetypes.append(f"\"*.{ext.upper()}\"")
						reason = f"must be a supported image format: {join_with_and(all_filetypes,"or")}"
					elif check==INVALID_VALUE:
						reason = "invalid value for setting"
					elif check==INVALID_MDI_STYLE:
						reason = "must be \"scale\", \"center\", or \"tile\""
					else:
						reason = "unknown reason"
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}config: \"{my_value}\" is not a valid value for \"{my_setting}\" ({reason})")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{my_value}\" is not a valid value for \"{my_setting}\" ({reason})")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

				settings[my_setting] = my_value
				config.save_settings(config.CONFIG_FILE,settings)

				t = Message(SYSTEM_MESSAGE,'',f"Setting \"{my_setting}\" to \"{my_value}\"")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				t = Message(SYSTEM_MESSAGE,'',f"Use \"{config.ISSUE_COMMAND_SYMBOL}window restart\" to restart {APPLICATION_NAME}, or \"{config.ISSUE_COMMAND_SYMBOL}reload\" to reload and apply settings")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}config: \"{my_setting}\" is not a valid configuration setting")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{my_setting}\" is not a valid configuration setting")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /exit |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'exit' and len(tokens)==2:
			tokens.pop(0)
			timer = tokens.pop(0)

			try:
				timer=float(timer)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}exit: \"{timer}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{timer}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			t = Message(SYSTEM_MESSAGE,'',f"Exiting {APPLICATION_NAME} in {timer} seconds...")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

			script_id = str(uuid.uuid4())
			gui.scripts[script_id] = ExitThread(script_id,gui,timer)
			gui.scripts[script_id].threadEnd.connect(exit_from_command)
			gui.scripts[script_id].start()
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'exit' and len(tokens)==1:
			t = Message(SYSTEM_MESSAGE,'',f"Exiting {APPLICATION_NAME}...")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

			script_id = str(uuid.uuid4())
			gui.scripts[script_id] = ExitThread(script_id,gui,0.5)
			gui.scripts[script_id].threadEnd.connect(exit_from_command)
			gui.scripts[script_id].start()
			return True

	# |--------|
	# | /knock |
	# |--------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'knock' and len(tokens)==2:
			if not 'KNOCK' in window.client.supports:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+"knock command is not supported by this server")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',config.ISSUE_COMMAND_SYMBOL+"knock command is not supported by this server")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			tokens.pop(0)
			target = tokens.pop(0)
			window.client.sendLine(f'KNOCK {target}')
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'knock' and len(tokens)>=2:
			if not 'KNOCK' in window.client.supports:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+"knock command is not supported by this server")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',config.ISSUE_COMMAND_SYMBOL+"knock command is not supported by this server")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			tokens.pop(0)
			target = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			message = ' '.join(tokens)
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: message = markdown_to_irc(message)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: message = inject_irc_colors(message)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: message = emojize(message,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: message = asciimojize(message)
			window.client.sendLine(f'KNOCK {target} {message}')
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'knock':
			if not 'KNOCK' in window.client.supports:
				t = Message(ERROR_MESSAGE,'',config.ISSUE_COMMAND_SYMBOL+"knock command is not supported by this server")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"knock CHANNEL [MESSAGE]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"knock CHANNEL [MESSAGE]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |----------|
	# | /refresh |
	# |----------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'refresh' and len(tokens)==1:
			window.client.sendLine('LIST')
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'refresh':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"refresh")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"refresh")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /list |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'list' and len(tokens)==1:

			if len(window.client.server_channel_list)==0:
				# Fetch the channel list and show the list window
				if not is_script:
					t = Message(SYSTEM_MESSAGE,'',"Fetching channel list from server...")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: window.showChannelList(True))
				return True

			# Check for list "freshness"
			refresh_list = False
			if not config.AUTOMATICALLY_REFRESH_CHANNEL_LIST:
				dt1 = datetime.fromtimestamp(window.client.last_list_timestamp)
				dt2 = datetime.fromtimestamp(datetime.utcnow().timestamp())
				time_difference = dt2 - dt1
				if time_difference.total_seconds() / 60 > config.REFRESH_CHANNEL_LIST:
					refresh_list = True

			# No search terms, so open the channel list window
			QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: window.showChannelList(refresh_list))
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'list' and len(tokens)>=2:

			tokens.pop(0)
			target = ' '.join(tokens)

			# BUGFIX: this prevents bad data from being passed to
			# the channel list search
			target = strip_color(target)

			# Check for list "freshness"
			refresh_list = False
			if not config.AUTOMATICALLY_REFRESH_CHANNEL_LIST:
				dt1 = datetime.fromtimestamp(window.client.last_list_timestamp)
				dt2 = datetime.fromtimestamp(datetime.utcnow().timestamp())
				time_difference = dt2 - dt1
				if time_difference.total_seconds() / 60 > config.REFRESH_CHANNEL_LIST:
					refresh_list = True

			# Show the channel list window and inject search
			QTimer.singleShot(PAUSE_TO_PREVENT_APP_FREEZE, lambda: window.showChannelListSearch(target,refresh_list))
			return True

	# |-------|
	# | /play |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'play' and len(tokens)==2:

			tokens.pop(0)
			filename = tokens.pop(0)

			efilename = find_file(filename,"wav")
			if efilename!=None:
				if is_wav_file(efilename):
					QSound.play(efilename)
				else:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}play: \""+filename+"\" is not a WAV file.")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',"\""+filename+"\" is not a WAV file.")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}play: Audio file \""+filename+"\" cannot be found.")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Audio file \""+filename+"\" cannot be found.")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'play':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"play FILENAME")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"play FILENAME")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /alias |
	# |--------|

	# The functionality for how this command works in scripts is handled separately,
	# in the command processing for scripts.

	if not config.ENABLE_ALIASES:
		if len(tokens)>=1:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'alias':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}alias: Aliases have been disabled in settings")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Aliases have been disabled in settings")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'alias' and len(tokens)>=3:
			if is_script: return True
			tokens.pop(0)
			a = tokens.pop(0)
			# If the first character is the interpolation
			# symbol, strip it from the name
			if len(a)>len(config.ALIAS_INTERPOLATION_SYMBOL):
				il = len(config.ALIAS_INTERPOLATION_SYMBOL)
				if a[:il] == config.ALIAS_INTERPOLATION_SYMBOL:
					a = a[il:]
			if len(a)>=1:
				if not a[0].isalpha():
					t = Message(ERROR_MESSAGE,'',"Alias tokens must begin with a letter")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
			if not is_valid_alias_name(a):
				t = Message(ERROR_MESSAGE,'',"\""+a+"\" is not a valid alias name")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			if a in getScriptAliases(gui):
				t = Message(ERROR_MESSAGE,'',"\""+config.ALIAS_INTERPOLATION_SYMBOL+a+"\" already exists in another scope")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			value = ' '.join(tokens)
			result,error = command_math(value)
			if not error and result!=None: value = str(result)
			addAlias(a,value,gui)
			t = Message(SYSTEM_MESSAGE,'',"Alias "+config.ALIAS_INTERPOLATION_SYMBOL+a+" set to \""+value+"\"")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'alias' and len(tokens)==1:
			if is_script: return True
			if len(ALIAS)==0 and len(TEMPORARY_ALIAS)==0:
				t = Message(SYSTEM_MESSAGE,'',"No aliases are currently defined.")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			count = len(TEMPORARY_ALIAS) + len(ALIAS)
			t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"Found {count} aliases")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			for a in TEMPORARY_ALIAS:
				t = Message(SYSTEM_MESSAGE,'',config.ALIAS_INTERPOLATION_SYMBOL+a+" = \""+TEMPORARY_ALIAS[a]+"\"")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			for a in ALIAS:
				t = Message(SYSTEM_MESSAGE,'',config.ALIAS_INTERPOLATION_SYMBOL+a+" = \""+ALIAS[a]+"\"")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			t = Message(TEXT_HORIZONTAL_MESSAGE,'',f"End aliases")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'alias':
			if is_script: return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"alias TOKEN TEXT...")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |----------|
	# | /unalias |
	# |----------|

	# This command cannot be used in scripts.

	if not config.ENABLE_ALIASES:
		if len(tokens)>=1:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unalias' and len(tokens)>=1:
				t = Message(ERROR_MESSAGE,'',"Aliases have been disabled in settings")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

	if len(tokens)>0:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unalias' and len(tokens)>=2:
			if is_script: return True
			tokens.pop(0)
			for target in tokens:
				if removeAlias(target):
					t = Message(SYSTEM_MESSAGE,'',f"Alias \"{target}\" deleted.")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					t = Message(ERROR_MESSAGE,'',f"Alias \"{target}\" not found.")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unalias':
			if is_script: return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"unalias TOKEN [...]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------------|
	# | /connectssl |
	# |-------------|
	if not SSL_AVAILABLE:
		if len(tokens)>=1:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'connectssl':
				t = Message(ERROR_MESSAGE,'',"SSL/TLS is not available. Please install pyOpenSSL and service_identity to use this command.")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

	if len(tokens)>=1:
		# /connectssl HOST
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'connectssl' and len(tokens)==2:
			tokens.pop(0)
			host = tokens.pop(0)
			
			password = None
			h = host.split(':')
			if len(h)==2 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
			if len(h)>=3 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
				password = ' '.join(h[2:])
			else:
				port = 6697

			connect_to_irc(gui,window,host,port,password,True,False,False)
			return True
		# /connectssl HOST PORT
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'connectssl' and len(tokens)==3:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}connectssl: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,None,True,False,False)
			return True
		# /connectssl HOST PORT PASSWORD
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'connectssl' and len(tokens)==4:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			password = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}connectssl: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,password,True,False,False)
			return True
		# /connectssl
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'connectssl' and len(tokens)==1:
			gui.connectToIrc()
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'connectssl':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"connectssl HOST [PORT] [PASSWORD]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"connectssl HOST [PORT] [PASSWORD]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |----------|
	# | /connect |
	# |----------|
	if len(tokens)>=1:
		# /connect HOST
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'connect' and len(tokens)==2:
			tokens.pop(0)
			host = tokens.pop(0)

			password = None
			h = host.split(':')
			if len(h)==2 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
			if len(h)>=3 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
				password = ' '.join(h[2:])
			else:
				port = 6667

			connect_to_irc(gui,window,host,port,password,False,False,False)
			return True
		# /connect HOST PORT
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'connect' and len(tokens)==3:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}connect: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,None,False,False,False)
			return True
		# /connect HOST PORT PASSWORD
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'connect' and len(tokens)==4:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			password = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}connect: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,password,False,False,False)
			return True
		# /connect
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'connect' and len(tokens)==1:
			gui.connectToIrc()
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'connect':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"connect HOST [PORT] [PASSWORD]")
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"connect HOST [PORT] [PASSWORD]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------------|
	# | /xconnectssl |
	# |--------------|
	if not SSL_AVAILABLE:
		if len(tokens)>=1:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xconnectssl':
				t = Message(ERROR_MESSAGE,'',"SSL/TLS is not available. Please install pyOpenSSL and service_identity to use this command.")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

	if len(tokens)>=1:
		# /connectssl HOST
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xconnectssl' and len(tokens)==2:
			tokens.pop(0)
			host = tokens.pop(0)
			
			password = None
			h = host.split(':')
			if len(h)==2 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
			if len(h)>=3 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
				password = ' '.join(h[2:])
			else:
				port = 6697

			connect_to_irc(gui,window,host,port,password,True,False,True)
			return True
		# /connectssl HOST PORT
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xconnectssl' and len(tokens)==3:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}xconnectssl: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,None,True,False,True)
			return True
		# /connectssl HOST PORT PASSWORD
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xconnectssl' and len(tokens)==4:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			password = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}xconnectssl: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,password,True,False,True)
			return True
		# /xconnectssl
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xconnectssl' and len(tokens)==1:
			gui.connectToIrc()
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xconnectssl':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"xconnectssl HOST [PORT] [PASSWORD]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"xconnectssl HOST [PORT] [PASSWORD]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-----------|
	# | /xconnect |
	# |-----------|
	if len(tokens)>=1:
		# /connect HOST
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xconnect' and len(tokens)==2:
			tokens.pop(0)
			host = tokens.pop(0)
			
			password = None
			h = host.split(':')
			if len(h)==2 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
			if len(h)>=3 and is_int(h[1])!=None:
				host = h[0]
				port = int(h[1])
				password = ' '.join(h[2:])
			else:
				port = 6667

			connect_to_irc(gui,window,host,port,password,False,False,True)
			return True
		# /connect HOST PORT
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xconnect' and len(tokens)==3:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}xconnect: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,None,False,False,True)
			return True
		# /connect HOST PORT PASSWORD
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xconnect' and len(tokens)==4:
			tokens.pop(0)
			host = tokens.pop(0)
			port = tokens.pop(0)
			password = tokens.pop(0)
			try:
				port = int(port)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}xconnect: \"{port}\" is not a number")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{port}\" is not a number")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			connect_to_irc(gui,window,host,port,password,False,False,True)
			return True
		# /xconnect
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xconnect' and len(tokens)==1:
			gui.connectToIrc()
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'xconnect':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"xconnect HOST [PORT] [PASSWORD]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"xconnect HOST [PORT] [PASSWORD]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /edit |
	# |-------|
	if len(tokens)>=1:

		if not config.ENABLE_SCRIPTING_ENGINE:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'edit':
				t = Message(ERROR_MESSAGE,'',"Scripting is disabled")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'edit' and len(tokens)>=2:

			tokens.pop(0)
			filename = ' '.join(tokens)

			# Check to see if we're trying to edit a connection
			# script, and if so, either open the script in the
			# editor if it exists, and if not, open a new
			# connection script in the editor for the hostID
			if is_hostid(filename):
				gui.openEditorConnect(filename)
				return True

			efilename = find_script(filename,SCRIPT_FILE_EXTENSION)
			if efilename!=None:
				gui.openEditor(efilename)
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}edit: File \""+filename+"\" doesn't exist or is not readable.")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"File \""+filename+"\" doesn't exist or is not readable.")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'edit' and len(tokens)==1:
			gui.newEditorWindow()
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'edit':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"edit [FILENAME]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"edit [FILENAME]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |----------|
	# | /version |
	# |----------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'version' and len(tokens)==1:
			window.client.sendLine("VERSION")
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'version' and len(tokens)==2:
			tokens.pop(0)
			server = tokens.pop(0)
			window.client.sendLine(f"VERSION {server}")
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'version':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"version")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"version")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /print |
	# |--------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'print' and len(tokens)==2:
			tokens.pop(0)
			msg = tokens.pop(0)
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			t = Message(RAW_SYSTEM_MESSAGE,'',f"{msg}")
			t.system = False
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'print' and len(tokens)==3:
			tokens.pop(0)
			target = tokens.pop(0)
			msg = tokens.pop(0)

			if target==BLANK_OR_SERVER_WINDOW_SYMBOL and config.ALLOW_PRINT_TO_ALL_WINDOWS:
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				for w in gui.getAllAllConnectedWindows():
					t = Message(RAW_SYSTEM_MESSAGE,'',f"{msg}")
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			elif target==BLANK_OR_SERVER_WINDOW_SYMBOL and not config.ALLOW_PRINT_TO_ALL_WINDOWS:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+"print cannot print to all subwindows")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',config.ISSUE_COMMAND_SYMBOL+"print cannot print to all subwindows")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			w = gui.getSubWindow(target,window.client)
			if w:
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(RAW_SYSTEM_MESSAGE,'',f"{msg}")
				t.system = False
				if hasattr(w,"widget"):
					w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				msg = f"{target} {msg}"
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(RAW_SYSTEM_MESSAGE,'',f"{msg}")
				t.system = False
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'print' and len(tokens)>=4:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)
			msg = ' '.join(tokens)

			if server==BLANK_OR_SERVER_WINDOW_SYMBOL and config.ALLOW_PRINT_TO_ALL_WINDOWS:
				msg = f"{target} {msg}"
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				for w in gui.getAllAllConnectedWindows():
					t = Message(RAW_SYSTEM_MESSAGE,'',f"{msg}")
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			elif server==BLANK_OR_SERVER_WINDOW_SYMBOL and not config.ALLOW_PRINT_TO_ALL_WINDOWS:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+"print cannot print to all subwindows")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',config.ISSUE_COMMAND_SYMBOL+"print cannot print to all subwindows")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			displayed = False
			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
						if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
						if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
						if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
						t = Message(RAW_SYSTEM_MESSAGE,'',f"{msg}")
						t.system = False
						if hasattr(w,"widget"):
							w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

				elif server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
						if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
						if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
						if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
						t = Message(RAW_SYSTEM_MESSAGE,'',f"{msg}")
						t.system = False
						if hasattr(w,"widget"):
							w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			if displayed: return True

			msg = f"{target} {msg}"

			w = gui.getSubWindow(server,window.client)
			if w:
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(RAW_SYSTEM_MESSAGE,'',f"{msg}")
				t.system = False
				if hasattr(w,"widget"):
					w.widget().writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					w.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				msg = f"{server} {msg}"
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				t = Message(RAW_SYSTEM_MESSAGE,'',f"{msg}")
				t.system = False
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'print' and len(tokens)==1:
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"print [SERVER] [WINDOW] TEXT...")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"print [SERVER] [WINDOW] TEXT...")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /time |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'time' and len(tokens)==1:
			window.client.sendLine("TIME")
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'time':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"time")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"time")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /quote |
	# |--------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'quote' and len(tokens)==2:
			tokens.pop(0)
			msg = tokens.pop(0)
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			window.client.sendLine(msg)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'quote' and len(tokens)>=3:
			tokens.pop(0)
			server = tokens.pop(0)
			msg = ' '.join(tokens)

			target = BLANK_OR_SERVER_WINDOW_SYMBOL

			displayed = False
			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
						if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
						if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
						if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
						if hasattr(w,"widget"):
							w.widget().client.sendLine(msg)
						else:
							w.client.sendLine(msg)

				elif server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
						if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
						if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
						if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
						if hasattr(w,"widget"):
							w.widget().client.sendLine(msg)
						else:
							w.client.sendLine(msg)
			if displayed: return True

			msg = f"{server} {msg}"

			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			window.client.sendLine(msg)

			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'quote' and len(tokens)==1:
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"quote [SERVER] TEXT")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"quote [SERVER] TEXT")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /back |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'back' and len(tokens)==1:
			window.client.back()
			return True
			
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'back' and len(tokens)==2:
			tokens.pop(0)
			server = tokens.pop(0)

			target = BLANK_OR_SERVER_WINDOW_SYMBOL
			
			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						if hasattr(w,"widget"):
							w.widget().client.back()
						else:
							w.client.back(msg)
						return True

				elif server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						if hasattr(w,"widget"):
							w.widget().client.back()
						else:
							w.client.back()
						return True

			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"back: server \"{server}\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+f"back: server \"{server}\" not found")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /away |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'away' and len(tokens)==2:
			tokens.pop(0)
			server = tokens.pop(0)

			target = BLANK_OR_SERVER_WINDOW_SYMBOL

			displayed = False
			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if config.PROMPT_FOR_AWAY_MESSAGE:
							x = Away(window)
							msg = x.get_away_information(window)
							if msg:
								if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
								if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
								if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
								if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
								if hasattr(w,"widget"):
									w.widget().client.away(msg)
									w.widget().client.away_msg = msg
								else:
									w.client.away(msg)
									w.client.away_msg = msg
							return True
						else:
							msg = config.DEFAULT_AWAY_MESSAGE
							if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
							if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
							if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
							if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
							if config.INTERPOLATE_ALIASES_INTO_AWAY_MESSAGE:
								buildTemporaryAliases(gui,window)
								msg = interpolateAliases(msg,window)
							if hasattr(w,"widget"):
								w.widget().client.away(msg)
								w.widget().client.away_msg = msg
							else:
								w.client.away(msg)
								w.client.away_msg = msg

				elif server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if config.PROMPT_FOR_AWAY_MESSAGE:
							x = Away(window)
							msg = x.get_away_information(window)
							if msg:
								if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
								if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
								if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
								if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
								if hasattr(w,"widget"):
									w.widget().client.away(msg)
									w.widget().client.away_msg = msg
								else:
									w.client.away(msg)
									w.client.away_msg = msg
							return True
						else:
							msg = config.DEFAULT_AWAY_MESSAGE
							if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
							if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
							if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
							if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
							if config.INTERPOLATE_ALIASES_INTO_AWAY_MESSAGE:
								buildTemporaryAliases(gui,window)
								msg = interpolateAliases(msg,window)
							if hasattr(w,"widget"):
								w.widget().client.away(msg)
								w.widget().client.away_msg = msg
							else:
								w.client.away(msg)
								w.client.away_msg = msg
			if displayed: return True

			msg = f"{server}"

			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			if config.INTERPOLATE_ALIASES_INTO_AWAY_MESSAGE:
				buildTemporaryAliases(gui,window)
				msg = interpolateAliases(msg,window)
			window.client.away(msg)
			window.client.away_msg = msg

			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'away' and len(tokens)>=3:
			tokens.pop(0)
			server = tokens.pop(0)
			msg = ' '.join(tokens)

			target = BLANK_OR_SERVER_WINDOW_SYMBOL

			displayed = False
			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
						if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
						if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
						if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
						if config.INTERPOLATE_ALIASES_INTO_AWAY_MESSAGE:
							buildTemporaryAliases(gui,window)
							msg = interpolateAliases(msg,window)
						if hasattr(w,"widget"):
							w.widget().client.away(msg)
							w.widget().client.away_msg = msg
						else:
							w.client.away(msg)
							w.client.away_msg = msg

				elif server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						displayed = True
						if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
						if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
						if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
						if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
						if config.INTERPOLATE_ALIASES_INTO_AWAY_MESSAGE:
							buildTemporaryAliases(gui,window)
							msg = interpolateAliases(msg,window)
						if hasattr(w,"widget"):
							w.widget().client.away(msg)
							w.widget().client.away_msg = msg
						else:
							w.client.away(msg)
							w.client.away_msg = msg
			if displayed: return True

			msg = f"{server} {msg}"

			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			if config.INTERPOLATE_ALIASES_INTO_AWAY_MESSAGE:
				buildTemporaryAliases(gui,window)
				msg = interpolateAliases(msg,window)
			window.client.away(msg)
			window.client.away_msg = msg

			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'away' and len(tokens)==1:
			if config.PROMPT_FOR_AWAY_MESSAGE:
				x = Away(window)
				msg = x.get_away_information(window)
				if msg:
					if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
					if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
					if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
					if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
					if config.INTERPOLATE_ALIASES_INTO_AWAY_MESSAGE:
						buildTemporaryAliases(gui,window)
						msg = interpolateAliases(msg,window)
					window.client.away(msg)
					window.client.away_msg = msg
				return True
			else:
				msg = config.DEFAULT_AWAY_MESSAGE
				if len(msg.strip())==0: msg = DEFAULT_NO_AWAY_MESSAGE
				if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
				if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
				if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
				if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
				if config.INTERPOLATE_ALIASES_INTO_AWAY_MESSAGE:
					buildTemporaryAliases(gui,window)
					msg = interpolateAliases(msg,window)
				window.client.away(msg)
				window.client.away_msg = msg
			return True

	# |-------|
	# | /oper |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'oper' and len(tokens)==3:
			tokens.pop(0)
			username = tokens.pop(0)
			password = tokens.pop(0)
			window.client.sendLine(f"OPER {username} {password}")
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'oper':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"oper USERNAME PASSWORD")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"oper USERNAME PASSWORD")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /style |
	# |--------|
	if len(tokens)>=1:

		if not config.ENABLE_STYLE_EDITOR:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'style':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}style has been disabled in settings")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"{config.ISSUE_COMMAND_SYMBOL}style has been disabled in settings")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'style' and len(tokens)==3:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.widget().pressedStyleButton()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}style: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				if server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.widget().pressedStyleButton()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}style: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Server \""+server+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				t = Message(ERROR_MESSAGE,'',"Server \""+server+"\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'style' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)
			w = gui.getSubWindow(target,window.client)
			if w:
				w.widget().pressedStyleButton()
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}style: Subwindow \""+target+"\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'style' and len(tokens)>=1:
			window.pressedStyleButton()
			return True

	# |--------|
	# | /clear |
	# |--------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'clear' and len(tokens)==3:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.widget().clearChat()
						if hasattr(window,"input"): window.input.setFocus()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}clear: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				if server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.widget().clearChat()
						if hasattr(window,"input"): window.input.setFocus()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}clear: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}clear: Server \""+server+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Server \""+server+"\" not found")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'clear' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)
			w = gui.getSubWindow(target,window.client)
			if w:
				w.widget().clearChat()
				if hasattr(window,"input"): window.input.setFocus()
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}clear: Subwindow \""+target+"\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'clear':
			window.clearChat()
			return True

	# |----------|
	# | /restore |
	# |----------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'restore' and len(tokens)==3:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.showNormal()
						if hasattr(window,"input"): window.input.setFocus()
						gui.buildWindowbar()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}restore: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				if server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.showNormal()
						if hasattr(window,"input"): window.input.setFocus()
						gui.buildWindowbar()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}restore: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}restore: Server \""+server+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Server \""+server+"\" not found")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'restore' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)

			w = gui.getSubWindowHostid(target,window.client)
			if w:
				w.showNormal()
				if hasattr(window,"input"): window.input.setFocus()
				return True
			
			w = gui.getSubWindow(target,window.client)
			if w:
				w.showNormal()
				if hasattr(window,"input"): window.input.setFocus()
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}restore: Subwindow \""+target+"\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'restore':
			window.showNormal()
			return True

	# |-----------|
	# | /minimize |
	# |-----------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'minimize' and len(tokens)==3:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.showMinimized()
						if hasattr(window,"input"): window.input.setFocus()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}minimize: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				if server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.showMinimized()
						if hasattr(window,"input"): window.input.setFocus()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}minimize: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}minimize: Server \""+server+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Server \""+server+"\" not found")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'minimize' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)

			w = gui.getSubWindowHostid(target,window.client)
			if w:
				w.showMinimized()
				return True

			w = gui.getSubWindow(target,window.client)
			if w:
				w.showMinimized()
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}minimize: Subwindow \""+target+"\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'minimize':
			window.showMinimized()
			return True

	# |-----------|
	# | /maximize |
	# |-----------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'maximize' and len(tokens)==3:
			tokens.pop(0)
			server = tokens.pop(0)
			target = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			swins = gui.getAllServerWindows()
			for win in swins:
				if server.casefold()==win.widget().name.casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.showMaximized()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}maximize: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				if server.casefold()==f"{win.widget().client.server.casefold()}" or server.casefold()==f"{win.widget().client.server}:{win.widget().client.port}".casefold():
					w = gui.getSubWindowCommand(target,win.widget().client)
					if w:
						w.showMaximized()
					else:
						if is_script:
							add_halt(script_id)
							if config.DISPLAY_SCRIPT_ERRORS:
								t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}maximize: Subwindow \""+target+"\" not found")
								window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						else:
							t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}maximize: Server \""+server+"\" not found")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Server \""+server+"\" not found")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'maximize' and len(tokens)==2:
			tokens.pop(0)
			target = tokens.pop(0)

			w = gui.getSubWindowHostid(target,window.client)
			if w:
				w.showMaximized()
				if hasattr(window,"input"): window.input.setFocus()
				return True

			w = gui.getSubWindow(target,window.client)
			if w:
				w.showMaximized()
				if hasattr(window,"input"): window.input.setFocus()
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}maximize: Subwindow \""+target+"\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Subwindow \""+target+"\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'maximize':
			window.showMaximized()
			return True

	# |---------|
	# | /invite |
	# |---------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'invite' and len(tokens)==3:
			tokens.pop(0)
			user = tokens.pop(0)
			channel = tokens.pop(0)
			window.client.sendLine(f"INVITE {user} {channel}")
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'invite':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"invite NICKNAME CHANNEL")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"invite NICKNAME CHANNEL")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |---------|
	# | /script |
	# |---------|
	if len(tokens)>=1:

		if not config.ENABLE_SCRIPTING_ENGINE:
			if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'script':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}script: Scripting is disabled")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Scripting is disabled")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'script' and len(tokens)>=2:

			tokens.pop(0)
			filename = tokens.pop(0)

			arguments = tokenize_arguments(' '.join(tokens))

			efilename = find_script(filename,SCRIPT_FILE_EXTENSION)
			if efilename:
				f=open(efilename, "r",encoding="utf-8",errors="ignore")
				text = f.read()
				f.close()

				executeScript(gui,window,text,efilename,arguments)
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}script: \""+filename+"\" doesn't exist or is not readable.")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"\""+filename+"\" doesn't exist or is not readable.")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'script':

			if config.PROMPT_FOR_SCRIPT_FILE and not is_script:
				x = dialog.GetScript(window)
				e = x.get_script_information(window)
				if e:
					script = e[0]
					pretoken = e[1]
					args = tokenize_arguments(pretoken)

					# Check to see if the filename is a filename
					# in the application's "path"
					ffile = find_script(script,SCRIPT_FILE_EXTENSION)
					if ffile:
						f=open(ffile, "r",encoding="utf-8",errors="ignore")
						text = f.read()
						f.close()

						executeScript(gui,window,text,ffile,args)
					else:
						# If the filename isn't on the "path", we check
						# to see if the filename actually exists
						if Path(script).exists():
							f=open(script, "r",encoding="utf-8",errors="ignore")
							text = f.read()
							f.close()

							executeScript(gui,window,text,script,args)
						else:
							if is_script:
								add_halt(script_id)
								if config.DISPLAY_SCRIPT_ERRORS:
									t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}script: \"{script}\" doesn't exist or is not readable.")
									window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
								return True
							t = Message(ERROR_MESSAGE,'',f"\"{script}\" doesn't exist or is not readable.")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
							return True
				return True
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"script FILENAME")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"script FILENAME")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

	# |---------|
	# | /whowas |
	# |---------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'whowas' and len(tokens)==2:
			tokens.pop(0)
			nick = tokens.pop(0)
			window.client.sendLine(f"WHOWAS {nick}")
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'whowas' and len(tokens)==3:
			tokens.pop(0)
			nick = tokens.pop(0)
			arg = tokens.pop(0)
			try:
				arg = int(arg)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}whowas: Second argument for "+config.ISSUE_COMMAND_SYMBOL+"whowas must be numeric")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Second argument for "+config.ISSUE_COMMAND_SYMBOL+"whowas must be numeric")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			window.client.sendLine(f"WHOWAS {nick} {arg}")
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'whowas' and len(tokens)==4:
			tokens.pop(0)
			nick = tokens.pop(0)
			arg = tokens.pop(0)
			serv = tokens.pop(0)
			try:
				arg = int(arg)
			except:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}whowas: Second argument for "+config.ISSUE_COMMAND_SYMBOL+"whowas must be numeric")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Second argument for "+config.ISSUE_COMMAND_SYMBOL+"whowas must be numeric")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			window.client.sendLine(f"WHOWAS {nick} {arg} {serv}")
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'whowas':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"whowas NICKNAME [COUNT] [SERVER]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"whowas NICKNAME [COUNT] [SERVER]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |------|
	# | /who |
	# |------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'who' and len(tokens)==2:
			tokens.pop(0)
			nick = tokens.pop(0)
			window.client.sendLine(f"WHO {nick}")
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'who' and len(tokens)==3:
			tokens.pop(0)
			nick = tokens.pop(0)
			arg = tokens.pop(0)
			if arg.casefold()!='o':
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}who: Improper argument for "+config.ISSUE_COMMAND_SYMBOL+"who")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"Improper argument for "+config.ISSUE_COMMAND_SYMBOL+"who")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			window.client.sendLine(f"WHO {nick} o")
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'who':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"who NICKNAME [o]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"who NICKNAME [o]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /whois |
	# |--------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'whois' and len(tokens)==2:
			tokens.pop(0)
			nick = tokens.pop(0)
			window.client.whois(nick)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'whois' and len(tokens)==3:
			tokens.pop(0)
			nick = tokens.pop(0)
			server = tokens.pop(0)
			window.client.whois(nick,server)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'whois':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"whois NICKNAME [SERVER]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"whois NICKNAME [SERVER]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /kick |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'kick' and len(tokens)>=3:
			tokens.pop(0)
			channel = tokens.pop(0)
			target = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			msg = ' '.join(tokens)
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			if len(msg.strip())==0: msg = None
			window.client.kick(channel,target,msg)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'kick':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"kick CHANNEL NICKNAME [REASON]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"kick CHANNEL NICKNAME [REASON]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /mode |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'mode' and len(tokens)>=2:
			tokens.pop(0)
			target = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			mode = ' '.join(tokens)
			window.client.sendLine(f"MODE {target} {mode}")
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'mode':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"mode TARGET MODE...")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"mode TARGET MODE...")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True


	# |---------|
	# | /notice |
	# |---------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'notice' and len(tokens)>=3:
			tokens.pop(0)
			target = tokens.pop(0)
			msg = ' '.join(tokens)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			# if not is_valid_message_target(target,window.client):
			# 	if is_script:
			# 		add_halt(script_id)
			# 		if config.DISPLAY_SCRIPT_ERRORS:
			# 			t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}notice: \"{target}\" is not a valid message target")
			# 			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			# 		return True
			# 	t = Message(ERROR_MESSAGE,'',f"\"{target}\" is not a valid message target")
			# 	window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			# 	return True

			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			window.client.notice(target,msg)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'notice':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"notice TARGET MESSAGE")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"notice TARGET MESSAGE")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |------|
	# | /msg |
	# |------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'msg' and len(tokens)>=3:
			tokens.pop(0)
			target = tokens.pop(0)
			msg = ' '.join(tokens)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: target = emojize(target,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: target = asciimojize(target)

			# if not is_valid_message_target(target,window.client):
			# 	if is_script:
			# 		add_halt(script_id)
			# 		if config.DISPLAY_SCRIPT_ERRORS:
			# 			t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}msg: \"{target}\" is not a valid message target")
			# 			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			# 		return True
			# 	t = Message(ERROR_MESSAGE,'',f"\"{target}\" is not a valid message target")
			# 	window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			# 	return True

			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			window.client.msg(target,msg)

			if config.WRITE_OUTGOING_PRIVATE_MESSAGES_TO_CURRENT_WINDOW and not config.CREATE_WINDOW_FOR_OUTGOING_PRIVATE_MESSAGES:
				if not is_script:
					if window.name!=target:
						t = Message(SELF_MESSAGE,PRIVATE_MESSAGE_INDICATOR+target,msg)
						window.writeText(t)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'msg':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"msg TARGET MESSAGE")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"msg TARGET MESSAGE")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /help |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'help' and len(tokens)==2:
			tokens.pop(0)
			cmd = tokens.pop(0)
			if cmd[0]!=config.ISSUE_COMMAND_SYMBOL:
				cmd = config.ISSUE_COMMAND_SYMBOL+cmd
			found = False
			for entry in COMMAND_HELP_INFORMATION:
				if cmd in entry[0]:
					h = HELP_ENTRY_COMMAND_TEMPLATE
					h = h.replace(USAGE_TEMPLATE_TAG,entry[0])
					h = h.replace(DESCRIPTION_TEMPLATE_TAG,entry[1])
					t = Message(SYSTEM_MESSAGE,'',h)
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					found = True
			# Check to see if the command is a macro, and
			# display help if needed
			for entry in MACRO_USAGE:
				if cmd==entry:
					h = HELP_ENTRY_COMMAND_TEMPLATE
					h = h.replace(USAGE_TEMPLATE_TAG,MACRO_USAGE[entry])
					if entry in MACRO_HELP:
						h = h.replace(DESCRIPTION_TEMPLATE_TAG,MACRO_HELP[entry])
					else:
						h = h.replace(DESCRIPTION_TEMPLATE_TAG,f"Executes script \"{USER_MACROS[entry].script}\"")
					t = Message(SYSTEM_MESSAGE,'',h)
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					found = True
			if found: return True
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}help: Command "+cmd+" not found.")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Command "+cmd+" not found.")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'help':
			window.writeText(HELP,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |--------|
	# | /topic |
	# |--------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'topic' and len(tokens)>=3:
			tokens.pop(0)
			channel = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: channel = emojize(channel,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: channel = asciimojize(channel)

			msg = ' '.join(tokens)
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			window.client.topic(channel,msg)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'topic':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"topic CHANNEL NEW_TOPIC")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"topic CHANNEL NEW_TOPIC")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /quit |
	# |-------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'quit' and len(tokens)==1:

			msg = config.DEFAULT_QUIT_MESSAGE
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			if config.INTERPOLATE_ALIASES_INTO_QUIT_MESSAGE:
				buildTemporaryAliases(gui,window)
				msg = interpolateAliases(msg,window)

			if len(msg)>0:
				window.disconnect(msg)
			else:
				window.disconnect(None)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'quit' and len(tokens)>=2:
			
			tokens.pop(0)
			msg = ' '.join(tokens)
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			window.disconnect(msg,window)
			return True

	# |------------|
	# | /forcequit |
	# |------------|
	if len(tokens)>=1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'forcequit' and len(tokens)==1:

			msg = config.DEFAULT_QUIT_MESSAGE
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			if config.INTERPOLATE_ALIASES_INTO_QUIT_MESSAGE:
				buildTemporaryAliases(gui,window)
				msg = interpolateAliases(msg,window)

			if len(msg)>0:
				window.disconnect(msg,True)
			else:
				window.disconnect(None,True)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'forcequit' and len(tokens)>=2:
			
			tokens.pop(0)
			msg = ' '.join(tokens)
			if config.ENABLE_MARKDOWN_MARKUP and window.use_markdown: msg = markdown_to_irc(msg)
			if config.ENABLE_IRC_COLOR_MARKUP and window.use_color: msg = inject_irc_colors(msg)
			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: msg = emojize(msg,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: msg = asciimojize(msg)
			window.disconnect(msg,True)
			return True

	# |-------|
	# | /nick |
	# |-------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'nick' and len(tokens)==1:
			tokens.pop(0)

			# Launch "get nickname" dialog
			window.changeNick()
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'nick' and len(tokens)==2:
			tokens.pop(0)
			newnick = tokens.pop(0)

			# Check to see if the user is trying set their
			# new nickname to the nickname they are already using
			if window.client.nickname.casefold()==newnick.casefold():
				t = Message(ERROR_MESSAGE,'',"You are currently using \""+newnick+"\" as a nickname")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			# Check if nickname is valid
			if not is_allowed_nickname(newnick) and config.PREVENT_ILLEGAL_NICKNAMES:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}nick: \"{newnick}\" is not a valid nickname")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"\"{newnick}\" is not a valid nickname")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			# Check if nickname is too long
			if window.client.nicklen>0 and config.PREVENT_ILLEGAL_NICKNAMES:
				if len(newnick)>window.client.nicklen:
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}nick: \"{newnick}\" ({len(newnick)} characters) is too long for this server (maximum {window.client.nicklen} characters)")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{newnick}\" ({len(newnick)} characters) is too long for this server (maximum {window.client.nicklen} characters)")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

			window.client.setNick(newnick)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'nick':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"nick NEW_NICKNAME")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"nick NEW_NICKNAME")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /part |
	# |-------|
	if len(tokens)>1:
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'part' and len(tokens)==2:
			tokens.pop(0)
			channel = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: channel = emojize(channel,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: channel = asciimojize(channel)

			w = gui.getSubWindow(channel,window.client)
			if w:
				c = w.widget()
				c.close()
				gui.buildWindowsMenu()
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"part: Channel \"{channel}\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Channel \"{channel}\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'part' and len(tokens)>=3:
			tokens.pop(0)
			channel = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: channel = emojize(channel,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: channel = asciimojize(channel)

			msg = ' '.join(tokens)
			w = gui.getSubWindow(channel,window.client)
			if w:
				c = w.widget()
				c.part_message = msg
				c.close()
				gui.buildWindowsMenu()
			else:
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: "+config.ISSUE_COMMAND_SYMBOL+f"part: Channel \"{channel}\" not found")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',f"Channel \"{channel}\" not found")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'part':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"part CHANNEL [MESSAGE]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"part CHANNEL [MESSAGE]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	# |-------|
	# | /join |
	# |-------|
	if len(tokens)>=1:

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'join' and len(tokens)==1:
			tokens.pop(0)

			# Raise "join channel" dialog
			window.joinChannel()
			return True

		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'join' and len(tokens)==2:
			tokens.pop(0)
			channel = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: channel = emojize(channel,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: channel = asciimojize(channel)

			if config.PREVENT_ILLEGAL_CHANNELS:
				if is_invalid_channel(channel,window.client):
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}join: \"{channel}\" is not a valid channel name")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{channel}\" is not a valid channel name")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

			# Check to see if the user is trying to /join the
			# channel from the same channel they are in
			if window.name.casefold()==channel.casefold():
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}join: You have already joined "+window.name)
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"You have already joined "+window.name)
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			# Check to see if the user has already joined
			# the channel, and switch to the window if they have
			w = gui.getSubWindow(channel,window.client)
			if w:
				gui.showSubWindow(w)
				return True

			# Check to see if a channel name prefix (like #) starts the channel's name,
			# and if not, add a # to the channel name
			if channel[:1]!='#' and channel[:1]!='&' and channel[:1]!='!' and channel[:1]!='+':
				channel = "#"+channel

			window.client.join(channel)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'join' and len(tokens)==3:
			tokens.pop(0)
			channel = tokens.pop(0)
			key = tokens.pop(0)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: channel = emojize(channel,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: channel = asciimojize(channel)

			if config.ENABLE_EMOJI_SHORTCODES and window.use_emoji: key = emojize(key,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and window.use_asciimoji: key = asciimojize(key)

			if config.PREVENT_ILLEGAL_CHANNELS:
				if is_invalid_channel(channel,window.client):
					if is_script:
						add_halt(script_id)
						if config.DISPLAY_SCRIPT_ERRORS:
							t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}join: \"{channel}\" is not a valid channel name")
							window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
						return True
					t = Message(ERROR_MESSAGE,'',f"\"{channel}\" is not a valid channel name")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True

			# Check to see if the user is trying to /join the
			# channel from the same channel they are in
			if window.name.casefold()==channel.casefold():
				if is_script:
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}join: You have already joined "+window.name)
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					return True
				t = Message(ERROR_MESSAGE,'',"You have already joined "+window.name)
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True

			# Check to see if the user has already joined
			# the channel, and switch to the window if they have
			w = gui.getSubWindow(channel,window.client)
			if w:
				gui.showSubWindow(w)
				return True

			# Check to see if a channel name prefix (like #) starts the channel's name,
			# and if not, add a # to the channel name
			if channel[:1]!='#' and channel[:1]!='&' and channel[:1]!='!' and channel[:1]!='+':
				channel = "#"+channel

			window.client.join(channel,key)
			return True
		if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'join':
			if is_script:
				add_halt(script_id)
				if config.DISPLAY_SCRIPT_ERRORS:
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Usage: "+config.ISSUE_COMMAND_SYMBOL+"join CHANNEL [KEY]")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				return True
			t = Message(ERROR_MESSAGE,'',"Usage: "+config.ISSUE_COMMAND_SYMBOL+"join CHANNEL [KEY]")
			window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			return True

	return False

# |===========|
# | SCRIPTING |
# |===========|

def execute_script_line(data):
	gui = data[0]
	window = data[1]
	script_id = data[2]
	line = data[3]
	line_number = data[4]
	script_only_command = data[5]
	aliases = data[6]

	if is_halting(script_id): return

	# Update the alias table
	for a in aliases:
		ALIAS[a] = aliases[a]

	if not handleScriptCommands(gui,window,line,line_number,script_id):
		if len(line.strip())==0: return

		if gui.scripts[script_id].filename==None:
			script_file = 'script'
		else:
			script_file = os.path.basename(gui.scripts[script_id].filename)

		tokens = line.split()
		if len(tokens)>0:
			if len(tokens)==1:
				if tokens[0].casefold()=='end':
					add_halt(script_id)
					return
			else:
				if tokens[1].casefold()=='end':
					add_halt(script_id)
					if config.DISPLAY_SCRIPT_ERRORS:
						t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: end called with too many arguments")
						window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
					if config.PRINT_SCRIPT_ERRORS_TO_STDOUT:
						sys.stdout.write(f"{script_file}, error on line {line_number}: end called with too many arguments\n")
					return

		if config.DISPLAY_SCRIPT_ERRORS:
			# Check to make sure this isn't being thrown by script
			# only commands
			if not script_only_command:
				if line[0]==config.ISSUE_COMMAND_SYMBOL:
					add_halt(script_id)
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Unrecognized command \"{line}\"")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
				else:
					add_halt(script_id)
					t = Message(ERROR_MESSAGE,'',f"{script_file}, error on line {line_number}: Line \"{line}\" contains no command")
					window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		if config.PRINT_SCRIPT_ERRORS_TO_STDOUT:
			if not script_only_command:
				if line[0]==config.ISSUE_COMMAND_SYMBOL:
					sys.stdout.write(f"{script_file}, error on line {line_number}: Unrecognized command \"{line}\"\n")
				else:
					sys.stdout.write(f"{script_file}, error on line {line_number}: Line \"{line}\" contains no command\n")

def execute_script_error(data):
	gui = data[0]
	window = data[1]
	line = data[2]

	if config.PRINT_SCRIPT_ERRORS_TO_STDOUT:
		sys.stdout.write(f"{line}\n")

	if config.DISPLAY_SCRIPT_ERRORS:
		t = Message(ERROR_MESSAGE,'',line)
		window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

def execute_script_alias(data):
	alias = data[0]
	value = data[1]
	gui = data[2]

	addAlias(alias,value,gui)

def execute_script_end(data):
	gui = data[0]
	script_id = data[1]
	if len(data)>2:
		aliases_to_destroy = data[2]

	gui.scripts[script_id].quit()
	gui.scripts[script_id].wait(config.SCRIPT_THREAD_QUIT_TIMEOUT)

	del gui.scripts[script_id]

	if len(data)>2:
		aliases_to_destroy = list(set(aliases_to_destroy))
		for alias in aliases_to_destroy:
			removeAlias(alias)

	remove_halt(script_id)

def execute_dialog(data):
	operation = data[0]

	if operation==FILE_DIALOG:
		question = data[1]
		gui = data[2]
		script_id = data[3]
		is_open = data[4]

		u = ShowFileDialog(gui,question,is_open)
		if u:
			gui.scripts[script_id].set_input(f"{u}")
		else:
			gui.scripts[script_id].set_input(None)
	elif operation==INPUT_DIALOG:
		question = data[1]
		gui = data[2]
		script_id = data[3]

		user_input, completed = QInputDialog.getText(gui, APPLICATION_NAME, question) 

		if completed:
			gui.scripts[script_id].set_input(f"{user_input}")
		else:
			gui.scripts[script_id].set_input(None)
	elif operation==MESSAGE_DIALOG:
		question = data[1]
		gui = data[2]
		script_id = data[3]

		u = ShowMessageDialog(question)
		if u:
			gui.scripts[script_id].set_input(None)
		else:
			gui.scripts[script_id].set_input(None)
	elif operation==NUMBER_DIALOG:
		lower = data[1]
		upper = data[2]
		question = data[3]
		gui = data[4]
		script_id = data[5]

		user_input, completed = QInputDialog.getInt(gui, APPLICATION_NAME, question, 0, lower, upper)

		if completed:
			gui.scripts[script_id].set_input(f"{user_input}")
		else:
			gui.scripts[script_id].set_input(None)
	elif operation==HALT_DIALOG:
		msg = data[1]
		gui = data[2]
		script_id = data[3]

		u = ShowHaltDialog(msg)
		if u:
			gui.scripts[script_id].set_input(True)
		else:
			gui.scripts[script_id].set_input(False)
	elif operation==DECIMAL_DIALOG:
		lower = data[1]
		upper = data[2]
		question = data[3]
		gui = data[4]
		script_id = data[5]

		dec_count_lower = str(lower)[::-1].find('.')
		dec_count_upper = str(upper)[::-1].find('.')
		if dec_count_lower>dec_count_upper:
			decimal_count = dec_count_lower
		elif dec_count_lower<dec_count_upper:
			decimal_count = dec_count_upper
		else:
			decimal_count = dec_count_lower

		user_input, completed = QInputDialog.getDouble(gui, APPLICATION_NAME, question, 0.00, lower, upper, decimal_count)

		if completed:
			gui.scripts[script_id].set_input(f"{user_input}")
		else:
			gui.scripts[script_id].set_input(None)

def execute_read(data):
	filename = data[0]
	gui = data[1]
	script_id = data[2]
	operation = data[3]

	if operation==READ_OPERATION:
		try:
			f = open(filename,"r")
			contents = f.read()
			f.close()

			if len(contents.strip())==0: contents = BLANK_OR_SERVER_WINDOW_SYMBOL

			gui.scripts[script_id].set_input(f"{contents}")
		except:
			gui.scripts[script_id].set_input(BLANK_OR_SERVER_WINDOW_SYMBOL)
	elif operation==APPEND_OPERATION:
		contents = data[4]

		try:
			f = open(filename, "a")
			f.write(f"{contents}\n")
			f.close()

			gui.scripts[script_id].set_input('!')
		except Exception as e:
			gui.scripts[script_id].set_input(f"{e}")
	elif operation==WRITE_OPERATION:
		contents = data[4]

		try:
			f = open(filename, "w")
			f.write(f"{contents}\n")
			f.close()

			gui.scripts[script_id].set_input('!')
		except Exception as e:
			gui.scripts[script_id].set_input(f"{e}")

def executeScript(gui,window,text,filename=None,args=[]):

	script_id = str(uuid.uuid4())
	gui.scripts[script_id] = ScriptThread(text,script_id,gui,window,args,filename)
	gui.scripts[script_id].execute_line.connect(execute_script_line)
	gui.scripts[script_id].handle_script_end.connect(execute_script_end)
	gui.scripts[script_id].handle_script_error.connect(execute_script_error)
	gui.scripts[script_id].handle_script_alias.connect(execute_script_alias)
	gui.scripts[script_id].request_read_write_append.connect(execute_read)
	gui.scripts[script_id].request_dialog.connect(execute_dialog)
	gui.scripts[script_id].start()

def executeGlobalScript(gui,window,text,filename=None,args=[]):

	script_id = str(uuid.uuid4())
	gui.scripts[script_id] = ScriptThread(text,script_id,gui,window,args,filename,None,True)
	gui.scripts[script_id].execute_line.connect(execute_script_line)
	gui.scripts[script_id].handle_script_end.connect(execute_script_end)
	gui.scripts[script_id].handle_script_error.connect(execute_script_error)
	gui.scripts[script_id].handle_script_alias.connect(execute_script_alias)
	gui.scripts[script_id].request_read_write_append.connect(execute_read)
	gui.scripts[script_id].request_dialog.connect(execute_dialog)
	gui.scripts[script_id].start()

def getScriptAliases(gui):
	aliases = []
	for script_id in gui.scripts:
		aliases = aliases + gui.scripts[script_id].CREATED
	return list(set(aliases))

def execute_delay(data):
	gui = data[0]
	window = data[1]
	line = data[2]
	script_id = data[3]

	if not handleScriptCommands(gui,window,line,1,script_id):
		if len(line.strip())==0: return
		if config.DISPLAY_SCRIPT_ERRORS:
			if line[0]==config.ISSUE_COMMAND_SYMBOL:
				t = Message(ERROR_MESSAGE,'',f"{config.ISSUE_COMMAND_SYMBOL}delay: Unrecognized command \"{line}\"")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)
			else:
				t = Message(ERROR_MESSAGE,'',f"{config.ISSUE_COMMAND_SYMBOL}delay: Line \"{line}\" contains no command")
				window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

class DelayThread(QThread):

	threadEnd = pyqtSignal(object)
	finished = pyqtSignal(object)

	def __init__(self,sid,gui,window,script,wait,parent=None):
		super(DelayThread, self).__init__(parent)
		self.id = sid
		self.gui = gui
		self.window = window
		self.script = script
		self.time = wait

	def run(self):

		time.sleep(self.time)
		self.finished.emit([self.gui,self.window,self.script,self.id])

		self.threadEnd.emit([self.gui,self.id])


class ExitThread(QThread):

	threadEnd = pyqtSignal(object)

	def __init__(self,sid,gui,wait,parent=None):
		super(ExitThread, self).__init__(parent)
		self.id = sid
		self.gui = gui
		self.time = wait

	def run(self):

		time.sleep(self.time)

		self.threadEnd.emit(self.gui)

class ScriptThread(QThread):

	execute_line = pyqtSignal(object)
	handle_script_end = pyqtSignal(object)
	handle_script_error = pyqtSignal(object)
	handle_script_alias = pyqtSignal(object)
	request_read_write_append = pyqtSignal(object)
	request_dialog = pyqtSignal(object)

	def __init__(self,script,sid,gui,window,arguments=[],filename=None,parent=None,is_global=False):
		super(ScriptThread, self).__init__(parent)
		self.script = script
		self.id = sid
		self.gui = gui
		self.window = window
		self.arguments = arguments
		self.filename = filename
		self.ALIAS = dict(ALIAS)
		self.TEMPORARY_ALIAS = dict(TEMPORARY_ALIAS)
		self.CREATED = []
		self.TARGETS = {}
		self.LOOP_TARGET = None
		self.LOOP_COUNT = None
		self.is_global = is_global

		# Clear empty strings from the argument list
		self.arguments = [s for s in self.arguments if s]

		self.mutex = QMutex()
		self.wait_condition = QWaitCondition()
		self.user_input = None

	def set_input(self, user_input):
		self.mutex.lock()
		self.user_input = user_input
		self.wait_condition.wakeAll()  # Wake up the waiting thread
		self.mutex.unlock()

	def target(self,label,line_number=None):
		if line_number==None:
			if label.casefold()=='end': return 0
			if label.casefold() in self.TARGETS: return self.TARGETS[label]
			return None

		self.TARGETS[label.casefold()] = line_number

	@pyqtSlot(str, object)
	def handle_update(self, k, v):
		self.ALIAS[k] = v

	def addTemporaryAlias(self,name,value):
		self.TEMPORARY_ALIAS[name] = value

	def addAlias(self,name,value):
		self.ALIAS[name] = value
		if not name in self.CREATED and not self.is_global: self.CREATED.append(name)
		self.handle_script_alias.emit([name,value,self.gui])

	def removeAlias(self,name):
		if len(name)>0:
			if name[0]=="_": return False
		if name in self.ALIAS:
			self.ALIAS.pop(name,'')
			return True
		return False

	def interpolateAliases(self,text):

		if not config.ENABLE_ALIASES: return text
		if not detect_alias(text): return text

		ESCAPE_PLACEHOLDER = "\x00RAW\x00"
		ESCAPE_SEQUENCE = "\\" + config.ALIAS_INTERPOLATION_SYMBOL
		text = text.replace(ESCAPE_SEQUENCE, ESCAPE_PLACEHOLDER)

		counter = 0
		while detect_alias(text):
			for a in ALIAS:
				text = text.replace(config.ALIAS_INTERPOLATION_SYMBOL+a,ALIAS[a])
			counter = counter + 1
			if counter>=99: break

		counter = 0
		while detect_alias(text):
			for a in TEMPORARY_ALIAS:
				if TEMPORARY_ALIAS[a]==None: continue
				text = text.replace(config.ALIAS_INTERPOLATION_SYMBOL+a,TEMPORARY_ALIAS[a])
			counter = counter + 1
			if counter>=99: break

		counter = 0
		while detect_alias(text):
			for a in self.ALIAS:
				text = text.replace(config.ALIAS_INTERPOLATION_SYMBOL+a,self.ALIAS[a])
			counter = counter + 1
			if counter>=99: break

		counter = 0
		while detect_alias(text):
			for a in self.TEMPORARY_ALIAS:
				if self.TEMPORARY_ALIAS[a]==None: continue
				text = text.replace(config.ALIAS_INTERPOLATION_SYMBOL+a,self.TEMPORARY_ALIAS[a])
			counter = counter + 1
			if counter>=99: break

		if self.window==None:
			if config.ENABLE_EMOJI_SHORTCODES: text = emojize(text,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES: text = asciimojize(text)
		else:
			if config.ENABLE_EMOJI_SHORTCODES and self.window.use_emoji: text = emojize(text,config.EMOJI_LANGUAGE)
			if config.ENABLE_ASCIIMOJI_SHORTCODES and self.window.use_asciimoji: text = asciimojize(text)

		text = text.replace(ESCAPE_PLACEHOLDER, config.ALIAS_INTERPOLATION_SYMBOL)

		return text

	def process_inserts(self):
		script = []
		got_error = False

		line_number = 0
		for line in self.script.split("\n"):
			line_number = line_number + 1
			line = line.strip()
			if len(line)==0: continue
			tokens = line.split()

			skip_this_line = False

			# |========|
			# | insert |
			# |========|
			if len(tokens)>=1:
				if len(tokens)>=2:
					if tokens[0].casefold()=='insert':
						tokens.pop(0)

						ftokens = tokenize_arguments(' '.join(tokens))

						if got_error==False:
							for f in ftokens:
								f = self.interpolateAliases(f)
								file = find_script(f,SCRIPT_FILE_EXTENSION)
								if file==None: file = find_file(f,None)
								if file!=None:
									x = open(file,"r")
									contents = x.read()
									x.close()

									if self.check_for_errors(contents,file):
										for l in contents.split("\n"): script.append(l)
									else:
										self.handle_script_error.emit([self.gui,self.window,f"Error processing insert: File \"{f}\" has errors"])
										got_error = True
								else:
									self.handle_script_error.emit([self.gui,self.window,f"Error processing insert: File \"{f}\" cannot be found or is not readable"])
									got_error = True
						skip_this_line = True
				elif tokens[0].casefold()=='insert' and len(tokens)==1:
					self.handle_script_error.emit([self.gui,self.window,f"Error processing insert: insert called without any arguments"])
					skip_this_line = True
					got_error = True

			if not skip_this_line:
				script.append(line)

		if len(script)>0: self.script = self.interpolateAliases("\n".join(script))
		if not config.HALT_SCRIPT_EXECUTION_ON_ERROR: got_error = False
		return got_error

	def check_for_errors(self,script,filename):
		if filename==None: filename = "script"
		no_errors = True
		line_number = 0
		in_loop_block = False
		for line in script.split("\n"):
			line_number = line_number + 1
			line = line.strip()
			if len(line)==0: continue
			tokens = line.split()

			# |=========|
			# | context |
			# |=========|
			if len(tokens)>=1:
				if tokens[0].casefold()=='context':
					if len(tokens)==1:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: context called without enough arguments"])
						no_errors = False
						break
					if len(tokens)>3:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: context called with too many arguments"])
						no_errors = False
						break

			# |========|
			# | append |
			# |========|
			if len(tokens)>=1:
				if tokens[0].casefold()=='append':
					if not config.ENABLE_READ_WRITE_AND_APPEND_COMMANDS:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: append has been disabled"])
						no_errors = False
						break
					elif not config.ENABLE_ALIASES:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: append: aliases are disabled"])
						no_errors = False
						break
					elif config.ENABLE_READ_WRITE_AND_APPEND_COMMANDS and len(tokens)<3:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: append called without enough arguments"])
						no_errors = False
						break

			# |=========|
			# | getfile |
			# |=========|
			if len(tokens)>=1:
				if tokens[0].casefold()=='getfile':
					if not config.ENABLE_ALIASES:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: getfile: aliases are disabled"])
						no_errors = False
						break
					elif config.ENABLE_ALIASES and len(tokens)<3:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: getfile called without enough arguments"])
						no_errors = False
						break

			# |=========|
			# | setfile |
			# |=========|
			if len(tokens)>=1:
				if tokens[0].casefold()=='setfile':
					if not config.ENABLE_ALIASES:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: setfile: aliases are disabled"])
						no_errors = False
						break
					elif config.ENABLE_ALIASES and len(tokens)<3:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: setfile called without enough arguments"])
						no_errors = False
						break

			# |=======|
			# | write |
			# |=======|
			if len(tokens)>=1:
				if tokens[0].casefold()=='write':
					if not config.ENABLE_READ_WRITE_AND_APPEND_COMMANDS:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: write has been disabled"])
						no_errors = False
						break
					elif not config.ENABLE_ALIASES:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: write: aliases are disabled"])
						no_errors = False
						break
					elif config.ENABLE_READ_WRITE_AND_APPEND_COMMANDS and len(tokens)<3:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: write called without enough arguments"])
						no_errors = False
						break

			# |========|
			# | escape |
			# |========|
			if len(tokens)>=1:
				if tokens[0].casefold()=='escape':
					if not config.ENABLE_ALIASES:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: escape: aliases are disabled"])
						no_errors = False
						break
					elif len(tokens)<3:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: escape called without enough arguments"])
						no_errors = False
						break

			# |=======|
			# | strip |
			# |=======|
			if len(tokens)>=1:
				if tokens[0].casefold()=='strip':
					if not config.ENABLE_ALIASES:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: strip: aliases are disabled"])
						no_errors = False
						break
					elif len(tokens)<3:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: strip called without enough arguments"])
						no_errors = False
						break

			# |==========|
			# | hostmask |
			# |==========|
			if len(tokens)>=1:
				if tokens[0].casefold()=='hostmask':
					if not config.ENABLE_ALIASES:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: hostmask: aliases are disabled"])
						no_errors = False
						break
					elif config.ENABLE_READ_WRITE_AND_APPEND_COMMANDS and len(tokens)<3:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: hostmask called without enough arguments"])
						no_errors = False
						break
					elif config.ENABLE_READ_WRITE_AND_APPEND_COMMANDS and len(tokens)>3:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: hostmask called with too many arguments"])
						no_errors = False
						break

			# |==========|
			# | /unalias |
			# |==========|
			if len(tokens)>=1:
				if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'unalias':
					if not config.ENABLE_ALIASES:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}unalias has been disabled"])
						no_errors = False
						break
					elif config.ENABLE_ALIASES:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}unalias does nothing in scripts"])
						no_errors = False
						break

			# |========|
			# | msgbox |
			# |========|
			if len(tokens)>=1:
				if tokens[0].casefold()=='msgbox':
					if len(tokens)==1:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: msgbox called without enough arguments"])
						no_errors = False
						break


			# |========|
			# | number |
			# |========|
			if len(tokens)>=1:
				if tokens[0].casefold()=='number':
					if not config.ENABLE_ALIASES:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: number: aliases are disabled"])
						no_errors = False
						break
					elif config.ENABLE_ALIASES and len(tokens)<5:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: number called without enough arguments"])
						no_errors = False
						break

			# |=========|
			# | decimal |
			# |=========|
			if len(tokens)>=1:
				if tokens[0].casefold()=='decimal':
					if not config.ENABLE_ALIASES:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: decimal: aliases are disabled"])
						no_errors = False
						break
					elif config.ENABLE_ALIASES and len(tokens)<5:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: decimal called without enough arguments"])
						no_errors = False
						break

			# |=======|
			# | input |
			# |=======|
			if len(tokens)>=1:
				if tokens[0].casefold()=='input':
					if not config.ENABLE_ALIASES:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: input: aliases are disabled"])
						no_errors = False
						break
					elif config.ENABLE_ALIASES and len(tokens)<3:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: input called without enough arguments"])
						no_errors = False
						break

			# |======|
			# | loop |
			# |======|
			if len(tokens)>=1:
				if tokens[0].casefold()=='loop':
					if len(tokens)!=2:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: wrong number of arguments to loop"])
						no_errors = False
						break
					else:
						in_loop_block = True

			# |======|
			# | pool |
			# |======|
			if len(tokens)>=1:
				if tokens[0].casefold()=='pool':
					if len(tokens)>1:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: pool takes no arguments"])
						no_errors = False
						break
					elif in_loop_block==False:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: pool: not currently in a loop block"])
						no_errors = False
						break
					else:
						in_loop_block = False

			# |========|
			# | target |
			# |========|
			if len(tokens)>=1:
				if tokens[0].casefold()=='target':
					if not config.ENABLE_GOTO_COMMAND:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: goto has been disabled"])
						no_errors = False
						break

			# |========|
			# | random |
			# |========|
			if len(tokens)>=1:
				if tokens[0].casefold()=='random':
					if not config.ENABLE_ALIASES:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: random: aliases are disabled"])
						no_errors = False
						break
					elif config.ENABLE_ALIASES and len(tokens)<4:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: random called without enough arguments"])
						no_errors = False
						break
					elif config.ENABLE_ALIASES and len(tokens)>4:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: random called with too many arguments"])
						no_errors = False
						break

			# |======|
			# | read |
			# |======|
			if len(tokens)>=1:
				if tokens[0].casefold()=='read':
					if not config.ENABLE_READ_WRITE_AND_APPEND_COMMANDS:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: read has been disabled"])
						no_errors = False
						break
					elif not config.ENABLE_ALIASES:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: read: aliases are disabled"])
						no_errors = False
						break
					elif config.ENABLE_READ_WRITE_AND_APPEND_COMMANDS and len(tokens)<3:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: read called without enough arguments"])
						no_errors = False
						break

			# |======|
			# | goto |
			# |======|
			if len(tokens)>=1:
				if tokens[0].casefold()=='goto':
					if not config.ENABLE_GOTO_COMMAND:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: goto has been disabled"])
						no_errors = False
						break
					elif config.ENABLE_GOTO_COMMAND and len(tokens)!=2:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: goto called with too many arguments"])
						no_errors = False
						break

			# |========|
			# | insert |
			# |========|
			if len(tokens)>=1:
				if tokens[0].casefold()=='insert':
					if not config.ENABLE_INSERT_COMMAND:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: insert has been disabled"])
						no_errors = False
						break
					elif config.ENABLE_INSERT_COMMAND and len(tokens)==1:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: insert called without enough arguments"])
						no_errors = False
						break

			# |====|
			# | if |
			# |====|
			threw_if_error = False
			if len(tokens)<5:
				if tokens[0].casefold()=='if':
					if config.ENABLE_IF_COMMAND:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: if called without enough arguments"])
						no_errors = False
						break
			if len(tokens)>=5:
				if tokens[0].casefold()=='if':
					if not config.ENABLE_IF_COMMAND:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: if has been disabled"])
						no_errors = False
						threw_if_error = True
						break
					else:
						stokens = tokenize_arguments(line)
						stokens.pop(0)
						stokens.pop(0)
						stokens.pop(0)
						stokens.pop(0)
						if len(stokens)>=1:
							if stokens[0].casefold()=='goto':
								if not config.ENABLE_GOTO_COMMAND:
									self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: goto has been disabled"])
									no_errors = False
									break
								if len(stokens)==1:
									self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: goto called without enough arguments"])
									no_errors = False
									break

							if stokens[0].casefold()==f'{config.ISSUE_COMMAND_SYMBOL}unalias':
								self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}unalias does nothing in scripts"])
								no_errors = False
								break
							if stokens[0].casefold()==f'{config.ISSUE_COMMAND_SYMBOL}alias' and not config.ENABLE_ALIASES:
								self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}alias has been disabled"])
								no_errors = False
								break
							if stokens[0].casefold()==f'msgbox' and len(stokens)==1:
								self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: msgbox called without enough arguments"])
								no_errors = False
								break
							if stokens[0].casefold()==f'{config.ISSUE_COMMAND_SYMBOL}alias' and len(stokens)<3 and config.ENABLE_ALIASES:
								self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}alias called without enough arguments"])
								no_errors = False
								break

							script_only = [
								"restrict",
								"insert",
								"usage",
								"context",
								"wait",
								"end",
								"only",
								"exclude",
								"if",
								"random",
								"read",
								"target",
								"loop",
								"pool",
								"input",
								"number",
								"hostmask",
								"escape",
								"write",
								"getfile",
								"setfile",
								"append",
								"decimal",
								"strip",
							]
							if stokens[0].casefold() in script_only:
								self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: \"{stokens[0]}\" cannot be called from if"])
								no_errors = False
								break

			if len(tokens)>=1 and not threw_if_error:
				if tokens[0].casefold()=='if':
					if not config.ENABLE_IF_COMMAND:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: if has been disabled"])
						no_errors = False
						break

			# |=======|
			# | alias |
			# |=======|
			if len(tokens)>=1:
				if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'alias':
					if not config.ENABLE_ALIASES:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}alias has been disabled"])
						no_errors = False
						break
					elif config.ENABLE_ALIASES and len(tokens)<3:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}alias called without enough arguments"])
						no_errors = False
						break

			# |=========|
			# | exclude |
			# |=========|
			if len(tokens)>=1:
				if tokens[0].casefold()=='exclude' and len(tokens)>=2:
					tokens.pop(0)
					
					valid = True
					buildTemporaryAliases(self.gui,self.window)
					for e in tokens:
						e = self.interpolateAliases(e)
						if e.casefold()==self.window.name.casefold(): valid = False

					if valid==False:
						if config.DISPLAY_ERROR_FOR_RESTRICT_AND_ONLY_VIOLATION:
							self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Script cannot be ran in {self.window.name}"])
						no_errors = False
						break

				if tokens[0].casefold()=='exclude' and len(tokens)==1:
					self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: exclude called without an argument"])
					no_errors = False
					break

			# |======|
			# | only |
			# |======|
			if len(tokens)>=1:
				if tokens[0].casefold()=='only' and len(tokens)>=2:
					tokens.pop(0)
					
					valid = False
					buildTemporaryAliases(self.gui,self.window)
					for e in tokens:
						e = self.interpolateAliases(e)
						if e.casefold()==self.window.name.casefold(): valid = True

					if valid==False:
						if config.DISPLAY_ERROR_FOR_RESTRICT_AND_ONLY_VIOLATION:
							self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Script cannot be ran in {self.window.name}"])
						no_errors = False
						break

				elif tokens[0].casefold()=='only' and len(tokens)==1:
					self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: only called without an argument"])
					no_errors = False
					break

			# |==========|
			# | restrict |
			# |==========|
			if len(tokens)>=1:
				if tokens[0].casefold()=='restrict' and len(tokens)==2:
					tokens.pop(0)
					arg = tokens.pop(0)
					buildTemporaryAliases(self.gui,self.window)
					arg = self.interpolateAliases(arg)

					if arg.casefold()=='server':
						if self.window.window_type!=SERVER_WINDOW:
							if config.DISPLAY_ERROR_FOR_RESTRICT_AND_ONLY_VIOLATION:
								self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Script must be ran in server subwindows"])
							no_errors = False
							break
					elif arg.casefold()=='channel':
						if self.window.window_type!=CHANNEL_WINDOW:
							if config.DISPLAY_ERROR_FOR_RESTRICT_AND_ONLY_VIOLATION:
								self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Script must be ran in channel subwindows"])
							no_errors = False
							break
					elif arg.casefold()=='private':
						if self.window.window_type!=PRIVATE_WINDOW:
							if config.DISPLAY_ERROR_FOR_RESTRICT_AND_ONLY_VIOLATION:
								self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Script must be ran in private chat subwindows"])
							no_errors = False
							break
					else:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Unrecognized restriction: \"{arg}\""])
						no_errors = False
						break

				elif tokens[0].casefold()=='restrict' and len(tokens)==3:
					tokens.pop(0)
					arg1 = tokens.pop(0)
					arg2 = tokens.pop(0)
					buildTemporaryAliases(self.gui,self.window)
					arg1 = self.interpolateAliases(arg1)
					arg2 = self.interpolateAliases(arg2)
					valid = False
					if arg1.casefold()=='server':
						if self.window.window_type==SERVER_WINDOW: valid = True
					if arg1.casefold()=='channel':
						if self.window.window_type==CHANNEL_WINDOW: valid = True
					if arg1.casefold()=='private':
						if self.window.window_type==PRIVATE_WINDOW: valid = True
					if arg2.casefold()=='server':
						if self.window.window_type==SERVER_WINDOW: valid = True
					if arg2.casefold()=='channel':
						if self.window.window_type==CHANNEL_WINDOW: valid = True
					if arg2.casefold()=='private':
						if self.window.window_type==PRIVATE_WINDOW: valid = True

					if arg1.casefold()!='server' and arg1.casefold()!='channel' and arg1.casefold()!='private':
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Unrecognized restriction: \"{arg1}\""])
						no_errors = False
						break
					elif arg2.casefold()!='server' and arg2.casefold()!='channel' and arg2.casefold()!='private':
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Unrecognized restriction: \"{arg2}\""])
						no_errors = False
						break
					elif not valid:
						if self.window.window_type==PRIVATE_WINDOW: reason = "private chat"
						if self.window.window_type==SERVER_WINDOW: reason = "server"
						if self.window.window_type==CHANNEL_WINDOW: reason = "channel"
						if config.DISPLAY_ERROR_FOR_RESTRICT_AND_ONLY_VIOLATION:
							self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Script is restricted from running in {reason} subwindows"])
						no_errors = False
						break

				elif tokens[0].casefold()=='restrict' and len(tokens)==1:
					self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: restrict called without an argument"])
					no_errors = False
					break
				elif tokens[0].casefold()=='restrict' and len(tokens)>3:
					self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: restrict called with too many arguments"])
					no_errors = False
					break

			# |=======|
			# | usage |
			# |=======|
			if len(tokens)>=1:
				if tokens[0].casefold()=='usage' and len(tokens)>=2:
					tokens.pop(0)
					arg = tokens.pop(0)
					buildTemporaryAliases(self.gui,self.window)
					arg = self.interpolateAliases(arg)

					if arg=='+':
						if len(self.arguments)==0:
							if len(tokens)>0:
								self.handle_script_error.emit([self.gui,self.window,f"{' '.join(tokens)}"])
								no_errors = False
								break
							else:
								self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Script must be called with {arg} arguments"])
								no_errors = False
								break
					else:
						try:
							arg = int(arg)
							if config.REQUIRE_EXACT_ARGCOUNT_FOR_SCRIPTS:
								if len(tokens)>0:
									if len(self.arguments)!=arg:
										self.handle_script_error.emit([self.gui,self.window,f"{' '.join(tokens)}"])
										no_errors = False
										break
								else:
									if len(self.arguments)!=arg:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Script must be called with {arg} arguments"])
										no_errors = False
										break
							else:
								if len(tokens)>0:
									if len(self.arguments)<arg:
										self.handle_script_error.emit([self.gui,self.window,f"{' '.join(tokens)}"])
										no_errors = False
										break
								else:
									if len(self.arguments)<arg:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Script must be called with {arg} arguments"])
										no_errors = False
										break
						except:
							self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: usage must be called with a numerical first argument"])
							no_errors = False
							break

			# Usage must be called with at least one argument
			if len(tokens)>=1:
				if tokens[0].casefold()=='usage' and len(tokens)==1:
					self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: usage called without an argument"])
					no_errors = False
					break

			# /end doesn't take any arguments
			if len(tokens)>=1:
				if tokens[0].casefold()=='end' and len(tokens)>1: 
					self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: end called with too many arguments"])
					no_errors = False
					break

			if config.ENABLE_WAIT_COMMAND:
				# Make sure that wait has only one argument
				if len(tokens)>=1:
					if tokens[0].casefold()=='wait' and len(tokens)>2:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: wait called with too many arguments"])
						no_errors = False
						break
					if tokens[0].casefold()=='wait' and len(tokens)==1:
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: wait must be called with a numerical argument"])
						no_errors = False
						break
			else:
				if len(tokens)>=1:
					if tokens[0].casefold()=='wait':
						self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: wait has been disabled"])
						no_errors = False
						break

		if not config.HALT_SCRIPT_EXECUTION_ON_ERROR: no_errors = True
		return no_errors

	def math(self,statement):
		try:
			# Parse the expression into an AST
			tree = ast.parse(statement, mode='eval')
			evaluator = MathEvaluator()
			result = evaluator.visit(tree)
			try:
				iresult = int(result)
				if iresult==result: result = iresult
			except:
				pass
			return [result,False]
		except (SyntaxError, TypeError, ValueError) as e:
			return [e,True]

	def process_targets(self):
		script = []
		got_error = False

		line_number = 0
		for line in self.script.split("\n"):
			line_number = line_number + 1
			line = line.strip()
			if len(line)==0: continue
			tokens = line.split()

			# |========|
			# | target |
			# |========|
			if len(tokens)>=1:
				if len(tokens)==2:
					if tokens[0].casefold()=='target':
						tokens.pop(0)
						label = tokens.pop(0)
						if self.target(label)!=None:
							self.handle_script_error.emit([self.gui,self.window,f"Error processing target: Target \"{label}\" already exists"])
							got_error = True
						else:
							self.target(label,line_number)
						continue
				if len(tokens)>2:
					if tokens[0].casefold()=='target':
						self.handle_script_error.emit([self.gui,self.window,f"Error processing target: target called with too many arguments"])
						got_error = True
				if len(tokens)==1:
					if tokens[0].casefold()=='target':
						self.handle_script_error.emit([self.gui,self.window,f"Error processing target: target requires an argument"])
						got_error = True

		if not config.HALT_SCRIPT_EXECUTION_ON_ERROR: got_error = False
		return got_error

	def run(self):

		try:
			if self.filename==None:
				filename = "script"
			else:
				filename = self.filename

			no_errors = True

			# This should never happen, but if it does...
			# Do not execute any scripts if scripting is disabled
			if not config.ENABLE_SCRIPTING_ENGINE:
				self.handle_script_error.emit([self.gui,self.window,f"Scripting has been disabled"])
				no_errors = False

			if no_errors and config.ENABLE_ALIASES:
				counter = 1
				for a in self.arguments:
					self.addTemporaryAlias(f"_{counter}",a)
					counter = counter + 1

				if len(self.arguments)>0:
					self.addTemporaryAlias(f"_0",' '.join(self.arguments))
				else:
					self.addTemporaryAlias(f"_0",BLANK_OR_SERVER_WINDOW_SYMBOL)
					
				self.addTemporaryAlias(f"_ARGS",str(len(self.arguments)))

				if self.filename!=None:
					self.addTemporaryAlias(f"_FILE",self.filename)
					self.addTemporaryAlias(f"_SCRIPT",os.path.basename(self.filename))

				self.script = self.interpolateAliases(self.script)
			
			# First passes through the script,
			# insert any files that are to be
			# /inserted into the script, up to
			# the maximum depth
			if no_errors and config.ENABLE_INSERT_COMMAND:
				counter = 0
				while counter<config.MAXIMUM_INSERT_DEPTH:
					counter = counter + 1
					err = self.process_inserts()
					if err:
						no_errors = False
						break

			# Second pass through the script,
			# handle any targets
			if no_errors and config.ENABLE_GOTO_COMMAND:
				err = self.process_targets()
				if err:
					no_errors = False

			# Third pass, check for errors
			if no_errors:
				no_errors = self.check_for_errors(self.script,self.filename)

			# Fourth pass through the script, here's
			# where we actually do stuff
			if no_errors:

				script = self.script.split("\n")
				index = -1
				loop = True

				while(loop):
					index = index + 1
					line_number = index + 1
					script_only_command = False
					halt_issued = False

					if index==len(script):
						loop =  False
					else:
						line = script[index]
						tokens = line.split()

						# |=========|
						# | getfile |
						# |=========|
						if len(tokens)>=1:
							if tokens[0].casefold()=='getfile' and len(tokens)>=3:

								if config.ENABLE_ALIASES:
									tokens.pop(0)
									a = tokens.pop(0)
									question = ' '.join(tokens)

									buildTemporaryAliases(self.gui,self.window)
									question = self.interpolateAliases(question)

									# If the first character is the interpolation
									# symbol, strip it from the name
									if len(a)>len(config.ALIAS_INTERPOLATION_SYMBOL):
										il = len(config.ALIAS_INTERPOLATION_SYMBOL)
										if a[:il] == config.ALIAS_INTERPOLATION_SYMBOL:
											a = a[il:]

									# Only add the local alias if it follows all the
									# "rules" of aliases
									error_message = None
									if len(a)>=1:
										if a[0].isalpha():
											if not a in ALIAS:
												if is_valid_alias_name(a):
													self.request_dialog.emit([FILE_DIALOG,question,self.gui,self.id,True])
													self.mutex.lock()
													self.wait_condition.wait(self.mutex)
													self.mutex.unlock()
													if self.user_input!=None and len(self.user_input.strip())!=0:
														self.addAlias(a,f"{self.user_input}")
													else:
														self.addAlias(a,BLANK_OR_SERVER_WINDOW_SYMBOL)
													self.user_input = None
													script_only_command = True
												else:
													error_message = f"\"{a}\" is not a valid alias token"
											else:
												if a in self.CREATED:
													if is_valid_alias_name(a):
														self.request_dialog.emit([FILE_DIALOG,question,self.gui,self.id,True])
														self.mutex.lock()
														self.wait_condition.wait(self.mutex)
														self.mutex.unlock()
														if self.user_input!=None and len(self.user_input.strip())!=0:
															self.addAlias(a,f"{self.user_input}")
														else:
															self.addAlias(a,BLANK_OR_SERVER_WINDOW_SYMBOL)
														self.user_input = None
														script_only_command = True
													else:
														error_message = f"\"{a}\" is not a valid alias token"
												else:
													error_message = f"\"{a}\" already exists in another scope"
										else:
											error_message = f"\"{a}\" is not a valid alias token"
									if error_message!=None:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: getfile: {error_message}"])
										loop = False
								continue

						# |=========|
						# | setfile |
						# |=========|
						if len(tokens)>=1:
							if tokens[0].casefold()=='setfile' and len(tokens)>=3:

								if config.ENABLE_ALIASES:
									tokens.pop(0)
									a = tokens.pop(0)
									question = ' '.join(tokens)

									buildTemporaryAliases(self.gui,self.window)
									question = self.interpolateAliases(question)

									# If the first character is the interpolation
									# symbol, strip it from the name
									if len(a)>len(config.ALIAS_INTERPOLATION_SYMBOL):
										il = len(config.ALIAS_INTERPOLATION_SYMBOL)
										if a[:il] == config.ALIAS_INTERPOLATION_SYMBOL:
											a = a[il:]

									# Only add the local alias if it follows all the
									# "rules" of aliases
									error_message = None
									if len(a)>=1:
										if a[0].isalpha():
											if not a in ALIAS:
												if is_valid_alias_name(a):
													self.request_dialog.emit([FILE_DIALOG,question,self.gui,self.id,False])
													self.mutex.lock()
													self.wait_condition.wait(self.mutex)
													self.mutex.unlock()
													if self.user_input!=None and len(self.user_input.strip())!=0:
														self.addAlias(a,f"{self.user_input}")
													else:
														self.addAlias(a,BLANK_OR_SERVER_WINDOW_SYMBOL)
													self.user_input = None
													script_only_command = True
												else:
													error_message = f"\"{a}\" is not a valid alias token"
											else:
												if a in self.CREATED:
													if is_valid_alias_name(a):
														self.request_dialog.emit([FILE_DIALOG,question,self.gui,self.id,False])
														self.mutex.lock()
														self.wait_condition.wait(self.mutex)
														self.mutex.unlock()
														if self.user_input!=None and len(self.user_input.strip())!=0:
															self.addAlias(a,f"{self.user_input}")
														else:
															self.addAlias(a,BLANK_OR_SERVER_WINDOW_SYMBOL)
														self.user_input = None
														script_only_command = True
													else:
														error_message = f"\"{a}\" is not a valid alias token"
												else:
													error_message = f"\"{a}\" already exists in another scope"
										else:
											error_message = f"\"{a}\" is not a valid alias token"
									if error_message!=None:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: setfile: {error_message}"])
										loop = False
								continue

						# |=======|
						# | strip |
						# |=======|
						# 
						# This command strips all IRC colors and formatting,
						# and stores the result in an alias.
						#
						if len(tokens)>=1:
							if tokens[0].casefold()=='strip' and len(tokens)>=3:

								if config.ENABLE_ALIASES:
									tokens.pop(0)
									a = tokens.pop(0)

									message = ' '.join(tokens)

									buildTemporaryAliases(self.gui,self.window)
									message = self.interpolateAliases(message)

									message = strip_color(message)

									# If the first character is the interpolation
									# symbol, strip it from the name
									if len(a)>len(config.ALIAS_INTERPOLATION_SYMBOL):
										il = len(config.ALIAS_INTERPOLATION_SYMBOL)
										if a[:il] == config.ALIAS_INTERPOLATION_SYMBOL:
											a = a[il:]

									# Only add the local alias if it follows all the
									# "rules" of aliases
									error_message = None
									if len(a)>=1:
										if a[0].isalpha():
											if not a in ALIAS:
												if is_valid_alias_name(a):
													self.addAlias(a,f"{message}")
												else:
													error_message = f"\"{a}\" is not a valid alias token"
											else:
												if a in self.CREATED:
													self.addAlias(a,f"{message}")
												else:
													error_message = f"\"{a}\" already exists in another scope"
										else:
											error_message = f"\"{a}\" is not a valid alias token"
									if error_message!=None:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: strip: {error_message}"])
										loop = False
								continue

						# |========|
						# | escape |
						# |========|
						# 
						# This command escapes all MERK "markdown" in input
						# and stores the result in an alias.
						#
						if len(tokens)>=1:
							if tokens[0].casefold()=='escape' and len(tokens)>=3:

								if config.ENABLE_ALIASES:
									tokens.pop(0)
									a = tokens.pop(0)

									message = ' '.join(tokens)

									buildTemporaryAliases(self.gui,self.window)
									message = self.interpolateAliases(message)

									message = message.replace('*','\\*')
									message = message.replace('~','\\~')
									message = message.replace('_','\\_')

									# If the first character is the interpolation
									# symbol, strip it from the name
									if len(a)>len(config.ALIAS_INTERPOLATION_SYMBOL):
										il = len(config.ALIAS_INTERPOLATION_SYMBOL)
										if a[:il] == config.ALIAS_INTERPOLATION_SYMBOL:
											a = a[il:]

									# Only add the local alias if it follows all the
									# "rules" of aliases
									error_message = None
									if len(a)>=1:
										if a[0].isalpha():
											if not a in ALIAS:
												if is_valid_alias_name(a):
													self.addAlias(a,f"{message}")
												else:
													error_message = f"\"{a}\" is not a valid alias token"
											else:
												if a in self.CREATED:
													self.addAlias(a,f"{message}")
												else:
													error_message = f"\"{a}\" already exists in another scope"
										else:
											error_message = f"\"{a}\" is not a valid alias token"
									if error_message!=None:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: escape: {error_message}"])
										loop = False
								continue

						# |==========|
						# | hostmask |
						# |==========|
						# 
						# This command gets a user's hostmask, and
						# stores it in an alias.
						#
						if len(tokens)>=1:
							if tokens[0].casefold()=='hostmask' and len(tokens)==3:

								if config.ENABLE_ALIASES:
									tokens.pop(0)
									a = tokens.pop(0)

									buildTemporaryAliases(self.gui,self.window)
									nickname = self.interpolateAliases(tokens.pop(0))

									# If the first character is the interpolation
									# symbol, strip it from the name
									if len(a)>len(config.ALIAS_INTERPOLATION_SYMBOL):
										il = len(config.ALIAS_INTERPOLATION_SYMBOL)
										if a[:il] == config.ALIAS_INTERPOLATION_SYMBOL:
											a = a[il:]

									# Only add the local alias if it follows all the
									# "rules" of aliases
									error_message = None
									if len(a)>=1:
										if a[0].isalpha():
											if not a in ALIAS:
												if is_valid_alias_name(a):
													h = self.gui.getHostmask(self.window.client,nickname)
													if h!=None:
														self.addAlias(a,f"{h}")
														script_only_command = True
													else:
														self.addAlias(a,BLANK_OR_SERVER_WINDOW_SYMBOL)
														script_only_command = True
												else:
													error_message = f"\"{a}\" is not a valid alias token"
											else:
												if a in self.CREATED:
													h = self.gui.getHostmask(self.window.client,nickname)
													if h!=None:
														self.addAlias(a,f"{h}")
														script_only_command = True
													else:
														self.addAlias(a,BLANK_OR_SERVER_WINDOW_SYMBOL)
														script_only_command = True
												else:
													error_message = f"\"{a}\" already exists in another scope"
										else:
											error_message = f"\"{a}\" is not a valid alias token"

									if error_message!=None:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: hostmask: {error_message}"])
										loop = False
								continue

						# |========|
						# | msgbox |
						# |========|
						if len(tokens)>=1:
							if tokens[0].casefold()=='msgbox' and len(tokens)>=2:
								tokens.pop(0)
								message = ' '.join(tokens)

								buildTemporaryAliases(self.gui,self.window)
								message = self.interpolateAliases(message)

								self.request_dialog.emit([MESSAGE_DIALOG,message,self.gui,self.id])
								self.mutex.lock()
								self.wait_condition.wait(self.mutex)
								self.mutex.unlock()
								self.user_input = None
								script_only_command = True
								continue

						# |=========|
						# | decimal |
						# |=========|
						if len(tokens)>=1:
							if tokens[0].casefold()=='decimal' and len(tokens)>=5:

								if config.ENABLE_ALIASES:
									tokens.pop(0)
									a = tokens.pop(0)

									buildTemporaryAliases(self.gui,self.window)
									lower = self.interpolateAliases(tokens.pop(0))
									upper = self.interpolateAliases(tokens.pop(0))

									try:
										lower = float(lower)
									except:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: decimal: \"{lower}\" is not a number"])
										loop = False
										continue

									try:
										upper = float(upper)
									except:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: decimal: \"{upper}\" is not a number"])
										loop = False
										continue

									question = ' '.join(tokens)

									buildTemporaryAliases(self.gui,self.window)
									question = self.interpolateAliases(question)

									# If the first character is the interpolation
									# symbol, strip it from the name
									if len(a)>len(config.ALIAS_INTERPOLATION_SYMBOL):
										il = len(config.ALIAS_INTERPOLATION_SYMBOL)
										if a[:il] == config.ALIAS_INTERPOLATION_SYMBOL:
											a = a[il:]

									# Only add the local alias if it follows all the
									# "rules" of aliases
									error_message = None
									if len(a)>=1:
										if a[0].isalpha():
											if not a in ALIAS:
												if is_valid_alias_name(a):
													self.request_dialog.emit([DECIMAL_DIALOG,lower,upper,question,self.gui,self.id])
													self.mutex.lock()
													self.wait_condition.wait(self.mutex)
													self.mutex.unlock()
													if self.user_input!=None and len(self.user_input.strip())!=0:
														self.addAlias(a,f"{self.user_input}")
													else:
														self.addAlias(a,BLANK_OR_SERVER_WINDOW_SYMBOL)
													self.user_input = None
													script_only_command = True
												else:
													error_message = f"\"{a}\" is not a valid alias token"
											else:
												if a in self.CREATED:
													if is_valid_alias_name(a):
														self.request_dialog.emit([DECIMAL_DIALOG,lower,upper,question,self.gui,self.id])
														self.mutex.lock()
														self.wait_condition.wait(self.mutex)
														self.mutex.unlock()
														if self.user_input!=None and len(self.user_input.strip())!=0:
															self.addAlias(a,f"{self.user_input}")
														else:
															self.addAlias(a,BLANK_OR_SERVER_WINDOW_SYMBOL)
														self.user_input = None
														script_only_command = True
													else:
														error_message = f"\"{a}\" is not a valid alias token"
												else:
													error_message = f"\"{a}\" already exists in another scope"
										else:
											error_message = f"\"{a}\" is not a valid alias token"
									if error_message!=None:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: decimal: {error_message}"])
										loop = False
								continue

						# |========|
						# | number |
						# |========|
						if len(tokens)>=1:
							if tokens[0].casefold()=='number' and len(tokens)>=5:

								if config.ENABLE_ALIASES:
									tokens.pop(0)
									a = tokens.pop(0)

									buildTemporaryAliases(self.gui,self.window)
									lower = self.interpolateAliases(tokens.pop(0))
									upper = self.interpolateAliases(tokens.pop(0))

									if is_int(lower)==None:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: number: \"{lower}\" is not a number"])
										loop = False
										continue

									if is_int(upper)==None:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: number: \"{upper}\" is not a number"])
										loop = False
										continue

									question = ' '.join(tokens)

									buildTemporaryAliases(self.gui,self.window)
									question = self.interpolateAliases(question)

									# If the first character is the interpolation
									# symbol, strip it from the name
									if len(a)>len(config.ALIAS_INTERPOLATION_SYMBOL):
										il = len(config.ALIAS_INTERPOLATION_SYMBOL)
										if a[:il] == config.ALIAS_INTERPOLATION_SYMBOL:
											a = a[il:]

									# Only add the local alias if it follows all the
									# "rules" of aliases
									error_message = None
									if len(a)>=1:
										if a[0].isalpha():
											if not a in ALIAS:
												if is_valid_alias_name(a):
													self.request_dialog.emit([NUMBER_DIALOG,is_int(lower),is_int(upper),question,self.gui,self.id])
													self.mutex.lock()
													self.wait_condition.wait(self.mutex)
													self.mutex.unlock()
													if self.user_input!=None and len(self.user_input.strip())!=0:
														self.addAlias(a,f"{self.user_input}")
													else:
														self.addAlias(a,BLANK_OR_SERVER_WINDOW_SYMBOL)
													self.user_input = None
													script_only_command = True
												else:
													error_message = f"\"{a}\" is not a valid alias token"
											else:
												if a in self.CREATED:
													if is_valid_alias_name(a):
														self.request_dialog.emit([NUMBER_DIALOG,is_int(lower),is_int(upper),question,self.gui,self.id])
														self.mutex.lock()
														self.wait_condition.wait(self.mutex)
														self.mutex.unlock()
														if self.user_input!=None and len(self.user_input.strip())!=0:
															self.addAlias(a,f"{self.user_input}")
														else:
															self.addAlias(a,BLANK_OR_SERVER_WINDOW_SYMBOL)
														self.user_input = None
														script_only_command = True
													else:
														error_message = f"\"{a}\" is not a valid alias token"
												else:
													error_message = f"\"{a}\" already exists in another scope"
										else:
											error_message = f"\"{a}\" is not a valid alias token"
									if error_message!=None:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: number: {error_message}"])
										loop = False
								continue

						# |=======|
						# | input |
						# |=======|
						if len(tokens)>=1:
							if tokens[0].casefold()=='input' and len(tokens)>=3:

								if config.ENABLE_ALIASES:
									tokens.pop(0)
									a = tokens.pop(0)
									question = ' '.join(tokens)

									buildTemporaryAliases(self.gui,self.window)
									question = self.interpolateAliases(question)

									# If the first character is the interpolation
									# symbol, strip it from the name
									if len(a)>len(config.ALIAS_INTERPOLATION_SYMBOL):
										il = len(config.ALIAS_INTERPOLATION_SYMBOL)
										if a[:il] == config.ALIAS_INTERPOLATION_SYMBOL:
											a = a[il:]

									# Only add the local alias if it follows all the
									# "rules" of aliases
									error_message = None
									if len(a)>=1:
										if a[0].isalpha():
											if not a in ALIAS:
												if is_valid_alias_name(a):
													self.request_dialog.emit([INPUT_DIALOG,question,self.gui,self.id])
													self.mutex.lock()
													self.wait_condition.wait(self.mutex)
													self.mutex.unlock()
													if self.user_input!=None and len(self.user_input.strip())!=0:
														self.addAlias(a,f"{self.user_input}")
													else:
														self.addAlias(a,BLANK_OR_SERVER_WINDOW_SYMBOL)
													self.user_input = None
													script_only_command = True
												else:
													error_message = f"\"{a}\" is not a valid alias token"
											else:
												if a in self.CREATED:
													if is_valid_alias_name(a):
														self.request_dialog.emit([INPUT_DIALOG,question,self.gui,self.id])
														self.mutex.lock()
														self.wait_condition.wait(self.mutex)
														self.mutex.unlock()
														if self.user_input!=None and len(self.user_input.strip())!=0:
															self.addAlias(a,f"{self.user_input}")
														else:
															self.addAlias(a,BLANK_OR_SERVER_WINDOW_SYMBOL)
														self.user_input = None
														script_only_command = True
													else:
														error_message = f"\"{a}\" is not a valid alias token"
												else:
													error_message = f"\"{a}\" already exists in another scope"
										else:
											error_message = f"\"{a}\" is not a valid alias token"
									if error_message!=None:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: input: {error_message}"])
										loop = False
								continue

						# |======|
						# | loop |
						# |======|
						if len(tokens)>=1:
							if tokens[0].casefold()=='loop' and len(tokens)==2:
								tokens.pop(0)
								numloops = tokens.pop(0)

								buildTemporaryAliases(self.gui,self.window)
								numloops = self.interpolateAliases(numloops)

								if is_int(numloops)==None:
									if len(numloops)>len(config.ALIAS_INTERPOLATION_SYMBOL):
										il = len(config.ALIAS_INTERPOLATION_SYMBOL)
										if numloops[:il] == config.ALIAS_INTERPOLATION_SYMBOL:
											self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: loop: \"{numloops}\" is not a number (did you forget to set an alias?)"])
										else:
											self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: loop: \"{numloops}\" is not a number"])
									else:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: loop: \"{numloops}\" is not a number"])
									loop = False
								else:
									if self.LOOP_COUNT==None:
										self.LOOP_COUNT = is_int(numloops) - 1
										self.LOOP_TARGET = line_number
									else:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: loop: nested loops are forbidden"])
										loop = False
								continue

						# |======|
						# | pool |
						# |======|
						if len(tokens)>=1:
							if tokens[0].casefold()=='pool' and len(tokens)==1:
								if self.LOOP_COUNT!=None:
									if self.LOOP_COUNT<=0:
										self.LOOP_TARGET = None
										self.LOOP_COUNT = None
									else:
										self.LOOP_COUNT = self.LOOP_COUNT - 1
										index = self.LOOP_TARGET-1
								else:
									self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: pool: not currently in a loop"])
									loop = False
								continue

						# |========|
						# | /alias |
						# |========|
						# 
						# Here, we're creating a "shadow" of the alias table,
						# We make sure that any aliases created in the script
						# are "destroyed" as soon as the script exits, and
						# prevent the script from changing the value of any
						# alias in a different scope.
						# 
						if len(tokens)>=1:
							if tokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'alias' and len(tokens)>=3:

								if config.ENABLE_ALIASES:
									tokens.pop(0)
									a = tokens.pop(0)

									# If the first character is the interpolation
									# symbol, strip it from the name
									if len(a)>len(config.ALIAS_INTERPOLATION_SYMBOL):
										il = len(config.ALIAS_INTERPOLATION_SYMBOL)
										if a[:il] == config.ALIAS_INTERPOLATION_SYMBOL:
											a = a[il:]

									# Only add the local alias if it follows all the
									# "rules" of aliases
									error_message = None
									if len(a)>=1:
										if a[0].isalpha():
											if not a in ALIAS:
												if not is_valid_alias_name(a):
													error_message = f"\"{a}\" is not a valid alias token"
											else:
												if not a in self.CREATED:
													error_message = f"\"{a}\" already exists in another scope"
										else:
											error_message = f"\"{a}\" is not a valid alias token"
									if error_message!=None:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}alias: {error_message}"])
										loop = False
									else:
										value = ' '.join(tokens)
										buildTemporaryAliases(self.gui,self.window)
										value = self.interpolateAliases(value)
										result,error = self.math(value)
										if not error and result!=None: value = str(result)
										self.addAlias(a,value)
										script_only_command = True
								continue

						# |======|
						# | read |
						# |======|
						# 
						# This command reads a file, and stores the
						# contents in an alias
						#
						if len(tokens)>=1:
							if tokens[0].casefold()=='read' and len(tokens)>=3:

								if config.ENABLE_ALIASES and config.ENABLE_READ_WRITE_AND_APPEND_COMMANDS:
									tokens.pop(0)
									a = tokens.pop(0)

									ifilename = ' '.join(tokens)

									buildTemporaryAliases(self.gui,self.window)
									ifilename = self.interpolateAliases(ifilename)

									efilename = find_file(ifilename,None)

									if efilename!=None:
										# If the first character is the interpolation
										# symbol, strip it from the name
										if len(a)>len(config.ALIAS_INTERPOLATION_SYMBOL):
											il = len(config.ALIAS_INTERPOLATION_SYMBOL)
											if a[:il] == config.ALIAS_INTERPOLATION_SYMBOL:
												a = a[il:]

										# Only add the local alias if it follows all the
										# "rules" of aliases
										error_message = None
										if len(a)>=1:
											if a[0].isalpha():
												if not a in ALIAS:
													if is_valid_alias_name(a):
														if is_text_file(efilename):
															try:
																self.request_read_write_append.emit([efilename,self.gui,self.id,READ_OPERATION])
																self.mutex.lock()
																self.wait_condition.wait(self.mutex)
																self.mutex.unlock()
																self.addAlias(a,f"{self.user_input}")
																self.user_input = None
																script_only_command = True
															except Exception as e:
																error_message = f"error reading \"{ifilename}\" ({e})"
														else:
															error_message = f"\"{ifilename}\" is not a text file"
													else:
														error_message = f"\"{a}\" is not a valid alias token"
												else:
													if a in self.CREATED:
														if is_text_file(efilename):
															try:
																self.request_read_write_append.emit([efilename,self.gui,self.id,READ_OPERATION])
																self.mutex.lock()
																self.wait_condition.wait(self.mutex)
																self.mutex.unlock()
																self.addAlias(a,f"{self.user_input}")
																self.user_input = None
																script_only_command = True
															except Exception as e:
																error_message = f"error reading \"{ifilename}\" ({e})"
														else:
															error_message = f"\"{ifilename}\" is not a text file"
													else:
														error_message = f"\"{a}\" already exists in another scope"
											else:
												error_message = f"\"{a}\" is not a valid alias token"
									else:
										error_message = f"\"{ifilename}\" not found"
									if error_message!=None:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: read: {error_message}"])
										loop = False
								continue

						# |=======|
						# | write |
						# |=======|
						# 
						# This command writes to a file
						#
						if len(tokens)>=1:
							if tokens[0].casefold()=='write' and len(tokens)>=3:

								if config.ENABLE_ALIASES and config.ENABLE_READ_WRITE_AND_APPEND_COMMANDS:
									stokens = tokenize_arguments(line)

									stokens.pop(0)
									filename = stokens.pop(0)
									contents = ' '.join(stokens)

									buildTemporaryAliases(self.gui,self.window)
									filename = self.interpolateAliases(filename)
									contents = self.interpolateAliases(contents)

									try:
										self.request_read_write_append.emit([filename,self.gui,self.id,WRITE_OPERATION,contents])
										self.mutex.lock()
										self.wait_condition.wait(self.mutex)
										self.mutex.unlock()
										if self.user_input=='!':
											# write succeded
											pass
										else:
											# write failed
											self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: write: write to \"{filename}\" failed ({self.user_input})"])
											loop = False
										self.user_input = None
										script_only_command = True
										continue
									except Exception as e:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Error calling write: {e}"])
										loop = False
										continue
								continue

						# |========|
						# | append |
						# |========|
						# 
						# This command appends to a file
						#
						if len(tokens)>=1:
							if tokens[0].casefold()=='append' and len(tokens)>=3:

								if config.ENABLE_ALIASES and config.ENABLE_READ_WRITE_AND_APPEND_COMMANDS:
									stokens = tokenize_arguments(line)

									stokens.pop(0)
									filename = stokens.pop(0)
									contents = ' '.join(stokens)

									buildTemporaryAliases(self.gui,self.window)
									filename = self.interpolateAliases(filename)
									contents = self.interpolateAliases(contents)

									try:
										self.request_read_write_append.emit([filename,self.gui,self.id,APPEND_OPERATION,contents])
										self.mutex.lock()
										self.wait_condition.wait(self.mutex)
										self.mutex.unlock()
										if self.user_input=='!':
											# append succeded
											pass
										else:
											# append failed
											self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: append: write to \"{filename}\" failed ({self.user_input})"])
											loop = False
										self.user_input = None
										script_only_command = True
										continue
									except Exception as e:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Error calling append: {e}"])
										loop = False
										continue
								continue

						# |========|
						# | random |
						# |========|
						# 
						# This command generates a random number, and stores
						# it in an alias.
						#
						if len(tokens)>=1:
							if tokens[0].casefold()=='random' and len(tokens)==4:

								if config.ENABLE_ALIASES:
									tokens.pop(0)
									a = tokens.pop(0)

									buildTemporaryAliases(self.gui,self.window)
									first = self.interpolateAliases(tokens.pop(0))
									last = self.interpolateAliases(tokens.pop(0))

									first = is_int(first)
									last = is_int(last)

									if first!=None and last!=None:
										# If the first character is the interpolation
										# symbol, strip it from the name
										if len(a)>len(config.ALIAS_INTERPOLATION_SYMBOL):
											il = len(config.ALIAS_INTERPOLATION_SYMBOL)
											if a[:il] == config.ALIAS_INTERPOLATION_SYMBOL:
												a = a[il:]

										# Only add the local alias if it follows all the
										# "rules" of aliases
										error_message = None
										if len(a)>=1:
											if a[0].isalpha():
												if not a in ALIAS:
													if is_valid_alias_name(a):
														r = random.randint(first, last)
														self.addAlias(a,f"{r}")
														script_only_command = True
													else:
														error_message = f"\"{a}\" is not a valid alias token"
												else:
													if a in self.CREATED:
														if is_valid_alias_name(a):
															r = random.randint(first, last)
															self.addAlias(a,f"{r}")
															script_only_command = True
														else:
															error_message = f"\"{a}\" is not a valid alias token"
													else:
														error_message = f"\"{a}\" already exists in another scope"
											else:
												error_message = f"\"{a}\" is not a valid alias token"
									else:
										error_message = f"arguments are not integers"
									if error_message!=None:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: random: {error_message}"])
										loop = False
								continue

						# |======|
						# | halt |
						# |======|
						if len(tokens)>=2:
							if tokens[0].casefold()=='halt':
								tokens.pop(0)
								msg = ' '.join(tokens)
								buildTemporaryAliases(self.gui,self.window)
								msg = self.interpolateAliases(msg)
								self.request_dialog.emit([HALT_DIALOG,msg,self.gui,self.id])
								self.mutex.lock()
								self.wait_condition.wait(self.mutex)
								self.mutex.unlock()
								if self.user_input==True:
									loop = False
									halt_issued = True
								else:
									pass
								self.user_input = None
								continue

						if len(tokens)>0 and len(tokens)==1:
							if tokens[0].casefold()=='halt':
								self.request_dialog.emit([HALT_DIALOG,None,self.gui,self.id])
								self.mutex.lock()
								self.wait_condition.wait(self.mutex)
								self.mutex.unlock()
								if self.user_input==True:
									loop = False
									halt_issued = True
								else:
									pass
								self.user_input = None
								continue
						
						# |====|
						# | if |
						# |====|
						if len(tokens)>=5:
							if tokens[0].casefold()=='if':

								stokens = tokenize_arguments(line)

								stokens.pop(0)

								buildTemporaryAliases(self.gui,self.window)
								examine = self.interpolateAliases(stokens.pop(0))
								operator = self.interpolateAliases(stokens.pop(0))
								target = self.interpolateAliases(stokens.pop(0))

								r,error = self.math(examine)
								if not error and r!=None: examine = r

								r,error = self.math(target)
								if not error and r!=None: target = r

								valid_operator = False
								do_command = False

								# String based operators
								if operator.casefold()=='(is)':
									examine = str(examine)
									target = str(target)
									valid_operator = True
									if examine.casefold()==target.casefold():
										do_command = True
								if operator.casefold()=='(not)':
									examine = str(examine)
									target = str(target)
									valid_operator = True
									if examine.casefold()!=target.casefold():
										do_command = True
								if operator.casefold()=='(in)':
									examine = str(examine)
									target = str(target)
									valid_operator = True
									if examine.casefold() in target.casefold():
										do_command = True
								if operator.casefold()=='(nin)':
									examine = str(examine)
									target = str(target)
									valid_operator = True
									if not examine.casefold() in target.casefold():
										do_command = True

								# Numeric operators
								if operator.casefold()=='(lt)':
									valid_operator = True
									e_is_string = False
									t_is_string = False
									try:
										ei = float(examine)
									except:
										ei = examine
										e_is_string = True
									try:
										ti = float(target)
									except:
										ti = target
										t_is_string = True
									if e_is_string or t_is_string:
										if e_is_string: ei = len(ei)
										if t_is_string: ti = len(ti)
										if ei<ti:
											do_command = True
									else:
										if ei<ti: 
											do_command = True

								if operator.casefold()=='(gt)':
									valid_operator = True
									e_is_string = False
									t_is_string = False
									try:
										ei = float(examine)
									except:
										ei = examine
										e_is_string = True
									try:
										ti = float(target)
									except:
										ti = target
										t_is_string = True
									if e_is_string or t_is_string:
										if e_is_string: ei = len(ei)
										if t_is_string: ti = len(ti)
										if ei>ti:
											do_command = True
									else:
										if ei>ti: 
											do_command = True

								if operator.casefold()=='(eq)':
									valid_operator = True
									e_is_string = False
									t_is_string = False
									try:
										ei = float(examine)
									except:
										ei = examine
										e_is_string = True
									try:
										ti = float(target)
									except:
										ti = target
										t_is_string = True
									if e_is_string or t_is_string:
										if e_is_string: ei = len(ei)
										if t_is_string: ti = len(ti)
										if ei==ti:
											do_command = True
									else:
										if ei==ti: 
											do_command = True

								if operator.casefold()=='(ne)':
									valid_operator = True
									e_is_string = False
									t_is_string = False
									try:
										ei = float(examine)
									except:
										ei = examine
										e_is_string = True
									try:
										ti = float(target)
									except:
										ti = target
										t_is_string = True
									if e_is_string or t_is_string:
										if e_is_string: ei = len(ei)
										if t_is_string: ti = len(ti)
										if ei!=ti:
											do_command = True
									else:
										if ei!=ti: 
											do_command = True

								if not valid_operator:
									self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: \"{operator}\" is not a valid \"if\" operator"])
									loop = False
									do_command = False
									continue

								if do_command:
									# halt
									if len(stokens)>=2:
										if stokens[0].casefold()=='halt':
											stokens.pop(0)
											msg = ' '.join(stokens)
											buildTemporaryAliases(self.gui,self.window)
											msg = self.interpolateAliases(msg)
											self.request_dialog.emit([HALT_DIALOG,msg,self.gui,self.id])
											self.mutex.lock()
											self.wait_condition.wait(self.mutex)
											self.mutex.unlock()
											if self.user_input==True:
												loop = False
												halt_issued = True
											else:
												pass
											self.user_input = None
											continue
									if len(stokens)>0 and len(stokens)==1:
										if stokens[0].casefold()=='halt':
											self.request_dialog.emit([HALT_DIALOG,None,self.gui,self.id])
											self.mutex.lock()
											self.wait_condition.wait(self.mutex)
											self.mutex.unlock()
											if self.user_input==True:
												loop = False
												halt_issued = True
											else:
												pass
											self.user_input = None
											continue
									# msgbox
									if len(stokens)>=2:
										if stokens[0].casefold()=='msgbox':
											stokens.pop(0)
											message = ' '.join(stokens)

											buildTemporaryAliases(self.gui,self.window)
											message = self.interpolateAliases(message)

											self.request_dialog.emit([MESSAGE_DIALOG,message,self.gui,self.id])
											self.mutex.lock()
											self.wait_condition.wait(self.mutex)
											self.mutex.unlock()
											self.user_input = None
											script_only_command = True
											continue
									# /alias
									if len(stokens)>=3:
										if stokens[0].casefold()==config.ISSUE_COMMAND_SYMBOL+'alias':
											if config.ENABLE_ALIASES:
												stokens.pop(0)
												a = stokens.pop(0)

												# If the first character is the interpolation
												# symbol, strip it from the name
												if len(a)>len(config.ALIAS_INTERPOLATION_SYMBOL):
													il = len(config.ALIAS_INTERPOLATION_SYMBOL)
													if a[:il] == config.ALIAS_INTERPOLATION_SYMBOL:
														a = a[il:]

												# Only add the local alias if it follows all the
												# "rules" of aliases
												error_message = None
												if len(a)>=1:
													if a[0].isalpha():
														if not a in ALIAS:
															if not is_valid_alias_name(a):
																error_message = f"\"{a}\" is not a valid alias token"
														else:
															if not a in self.CREATED:
																error_message = f"\"{a}\" already exists in another scope"
													else:
														error_message = f"\"{a}\" is not a valid alias token"
												if error_message!=None:
													self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: {config.ISSUE_COMMAND_SYMBOL}alias: {error_message}"])
													loop = False
												else:
													value = ' '.join(stokens)
													buildTemporaryAliases(self.gui,self.window)
													value = self.interpolateAliases(value)
													result,error = self.math(value)
													if not error and result!=None: value = str(result)
													self.addAlias(a,value)
											else:
												self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: if: alias is disabled"])
												loop = False
											script_only_command = True
											continue
									#  goto
									handled_goto = False
									if len(stokens)==2:
										if stokens[0].casefold()=='goto':
											if config.ENABLE_GOTO_COMMAND:
												if stokens[1].casefold()=='end':
													loop = False
													script_only_command = True
													self.LOOP_COUNT = None
													self.LOOP_TARGET = None
													continue
												elif stokens[1].casefold() in self.TARGETS:
													t = self.target(stokens[1].casefold())
													index = t-2
													handled_goto = True
													self.LOOP_COUNT = None
													self.LOOP_TARGET = None
													continue
												elif ' ' in stokens[1]:
													self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Target \"{stokens[1]}\" is not a valid target name"])
													loop = False
													continue
												elif not stokens[1] in self.TARGETS and is_int(stokens[1])==None:
													self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Target \"{stokens[1]}\" does not exist"])
													loop = False
													continue
												else:
													try:
														ln = int(stokens[1])
													except:
														self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: \"{stokens[1]}\" is not a valid line number"])
														loop = False
														continue
													ln = ln - 1
													try:
														code = script[ln]
													except:
														self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: \"{stokens[1]}\" is not a valid line number"])
														loop = False
														continue
													index = ln - 1
													handled_goto = True
													self.LOOP_COUNT = None
													self.LOOP_TARGET = None
													continue
											else:
												self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: goto has been disabled"])
												loop = False
												handled_goto = True
												continue
									if len(stokens)==1:
										if stokens[0].casefold()=='goto':
											self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: goto called without a target or line number"])
											loop = False
											handled_goto = True
											continue
									if len(stokens)>2:
										if stokens[0].casefold()=='goto':
											self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: goto called with too many arguments"])
											loop = False
											handled_goto = True
											continue
									if not handled_goto:
										self.execute_line.emit([self.gui,self.window,self.id,' '.join(stokens),line_number,False,self.ALIAS])
									script_only_command = True
									continue

						if len(tokens)>0 and len(tokens)<5:
							if tokens[0].casefold()=='if':
								self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: if called without enough arguments"])
								loop = False
								continue

						# |=========|
						# | context |
						# |=========|

						# One argument
						if len(tokens)==2:
							if tokens[0].casefold()=='context':
								target = tokens[1]

								buildTemporaryAliases(self.gui,self.window)
								target = self.interpolateAliases(target)

								is_valid = False
								valids = self.gui.getAllConnectedWindows(self.window.client)
								for c in valids:
									if c.name==target:
										self.window = c
										is_valid = True

								if is_valid==False:
									valids = self.gui.getAllAllConnectedWindows()
									for c in valids:
										if c.name==target:
											self.window = c
											is_valid = True

								if is_valid==False:
									valids = self.gui.getAllConnectedServerWindows()
									for w in valids:
										c = w.widget()
										if c.name==target:
											self.window = c
											is_valid = True
										elif target==f"{c.client.server}":
											self.window = c
											is_valid = True
										elif target==f"{c.client.server}:{c.client.port}":
											self.window = c
											is_valid = True

								script_only_command = True

								if not is_valid:
									self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: context cannot find subwindow \"{target}\""])
									loop = False
								else:
									continue

						# Two arguments
						if len(tokens)==3:
							if tokens[0].casefold()=='context':
								target = tokens[1]
								other_target = tokens[2]

								buildTemporaryAliases(self.gui,self.window)
								target = self.interpolateAliases(target)
								other_target = self.interpolateAliases(other_target)

								is_valid = False
								window_target = None

								if is_valid==False:
									valids = self.gui.getAllConnectedServerWindows()
									for w in valids:
										c = w.widget()
										if c.name==target:
											window_target = c
											is_valid = True
										elif target==f"{c.client.server}":
											window_target = c
											is_valid = True
										elif target==f"{c.client.server}:{c.client.port}":
											window_target = c
											is_valid = True

								if not is_valid:
									self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: context cannot find connection \"{target}\""])
									loop = False
									script_only_command = True
								else:
									if window_target!=None and is_valid==True:
										if other_target==BLANK_OR_SERVER_WINDOW_SYMBOL and window_target.window_type==SERVER_WINDOW:
											self.window = window_target
											is_valid = True
											found = True
										else:
											valids = self.gui.getAllConnectedWindows(window_target.client)
											found = False
											for c in valids:
												if c.name==other_target:
													self.window = c
													is_valid = True
													found = True

										if not found: is_valid = False
									else:
										is_valid = False
									script_only_command = True
									if not is_valid:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: context cannot find subwindow \"{other_target}\" on \"{target}\""])
										loop = False
								continue

						# |======|
						# | wait |
						# |======|
						if len(tokens)==2:
							if tokens[0].casefold()=='wait':
								count = tokens[1]
								buildTemporaryAliases(self.gui,self.window)
								count = self.interpolateAliases(count)

								try:
									count = float(count)
								except:
									if len(count)>len(config.ALIAS_INTERPOLATION_SYMBOL):
										il = len(config.ALIAS_INTERPOLATION_SYMBOL)
										if count[:il] == config.ALIAS_INTERPOLATION_SYMBOL:
											self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: wait called with a non-numerical argument (did you forget to set an alias?)"])
											script_only_command = True
											loop = False
										else:
											self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: wait called with a non-numerical argument"])
											script_only_command = True
											loop = False
									else:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: wait called with a non-numerical argument"])
										script_only_command = True
										loop = False
									continue
								time.sleep(count)
								script_only_command = True
								continue

						# |=====|
						# | end |
						# |=====|
						if len(tokens)==1:
							if tokens[0].casefold()=='end':
								loop = False
								script_only_command = True
								continue

						# Bypass target, already handled
						if len(tokens)>=1:
							if tokens[0].casefold()=='target':
								script_only_command = True
								continue

						# Bypass usage, already handled
						if len(tokens)>=1:
							if tokens[0].casefold()=='usage':
								script_only_command = True
								continue

						# Bypass restrict, already handled
						if len(tokens)>=1:
							if tokens[0].casefold()=='restrict':
								script_only_command = True
								continue

						# Bypass only, already handled
						if len(tokens)>=1:
							if tokens[0].casefold()=='only':
								script_only_command = True
								continue

						# Bypass exclude, already handled
						if len(tokens)>=1:
							if tokens[0].casefold()=='exclude':
								script_only_command = True
								continue

						# Bypass if, already handled
						if len(tokens)>=1:
							if tokens[0].casefold()=='if':
								script_only_command = True
								continue

						# Bypass insert, already handled
						if len(tokens)>=1:
							if tokens[0].casefold()=='insert':
								if config.ENABLE_INSERT_COMMAND:
									script_only_command = True
									continue

						# |======|
						# | goto |
						# |======|
						if len(tokens)==2:
							if tokens[0].casefold()=='goto':
								target = tokens[1]

								buildTemporaryAliases(self.gui,self.window)
								target = self.interpolateAliases(target)

								if target.casefold()=='end':
									loop = False
									script_only_command = True
									self.LOOP_COUNT = None
									self.LOOP_TARGET = None
									continue
								elif target.casefold() in self.TARGETS:
									t = self.target(target.casefold())
									index = t-2
									script_only_command = True
									self.LOOP_COUNT = None
									self.LOOP_TARGET = None
									continue
								elif not target in self.TARGETS and is_int(target)==None:
									self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: Target \"{target}\" does not exist"])
									loop = False
									script_only_command = True
									continue
								else:
									try:
										target = int(target)
									except:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: \"{target}\" is not a valid line number"])
										loop = False
										script_only_command = True
										continue
									try:
										code = script[target-1]
									except:
										self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: \"{target}\" is not a valid line number"])
										loop = False
										continue

									index = target-2
									script_only_command = True
									self.LOOP_COUNT = None
									self.LOOP_TARGET = None
									continue

						if len(tokens)==1:
							if tokens[0].casefold()=='goto':
								self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: goto called without an argument"])
								script_only_command = True
								loop = False
								continue

						if len(tokens)>2:
							if tokens[0].casefold()=='goto':
								self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: goto called with too many arguments"])
								script_only_command = True
								loop = False
								continue

						if not config.HALT_SCRIPT_EXECUTION_ON_ERROR:
							if not halt_issued: loop = True
						try:
							self.execute_line.emit([self.gui,self.window,self.id,line,line_number,script_only_command,self.ALIAS])
						except Exception as e:
							self.handle_script_error.emit([self.gui,self.window,f"{os.path.basename(filename)}, error on line {line_number}: {e}"])
		except Exception as e:
			if self.filename==None:
				filename = "script"
			else:
				filename = self.filename
			self.handle_script_error.emit([self.gui,self.window,f"Error executing {os.path.basename(filename)}: {e}"])
		
		self.handle_script_end.emit([self.gui,self.id,self.CREATED])

def initialize(directory,directory_name,folder):
	global CONFIG_DIRECTORY
	global SCRIPTS_DIRECTORY

	# If the passed directory is set to None,
	# set the storage directory to the user's
	# home directory
	if directory==None:
		directory = str(Path.home())

	CONFIG_DIRECTORY = os.path.join(directory,directory_name)
	if not os.path.isdir(CONFIG_DIRECTORY): os.mkdir(CONFIG_DIRECTORY)

	if folder==None: folder="scripts"

	SCRIPTS_DIRECTORY = os.path.join(CONFIG_DIRECTORY,folder)
	if not os.path.isdir(SCRIPTS_DIRECTORY): os.mkdir(SCRIPTS_DIRECTORY)