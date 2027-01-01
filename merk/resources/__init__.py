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

from datetime import datetime
import sys
import os
import math
from importlib import metadata
import ast
import string
import re
import random
import time
import keyword
import pkgutil
import encodings
import base64
import shlex

import emoji

from .version import *
from .servers import *
from .emoji1 import *
from .emoji2 import *
from .style import *
from .release import *
from .example_plugin import *
from .asciimoji import *

# |====================|
# | RESOURCE FILE DATA |
# |====================|

# |--------------------------------|
# | Load in compiled resource file |
# |--------------------------------|

globals()["merk.resources.resources"] = __import__("merk.resources.resources")

# |------------------------------|
# | BEGIN RESOURCE FILE CONTENTS |
# |------------------------------|

# |------------------------|
# | Light mode 96x96 icons |
# |------------------------|

ROUND_UNCHECKED_ICON                = ":/icon-runchecked.png"
ROUND_CHECKED_ICON                  = ":/icon-rchecked.png"
CHECKED_ICON                        = ":/icon-checked.png"
UNCHECKED_ICON                      = ":/icon-unchecked.png"
OPTIONS_ICON                        = ":/icon-options.png"
MDI_BACKGROUND                      = ":/gui-background.png"

# |-----------------------|
# | Dark mode 96x96 icons |
# |-----------------------|

DARK_ROUND_UNCHECKED_ICON           = ":/icon-dark_runchecked.png"
DARK_ROUND_CHECKED_ICON             = ":/icon-dark_rchecked.png"
DARK_CHECKED_ICON                   = ":/icon-dark_checked.png"
DARK_UNCHECKED_ICON                 = ":/icon-dark_unchecked.png"
DARK_OPTIONS_ICON                   = ":/icon-dark_options.png"
DARK_MDI_BACKGROUND                 = ":/gui-dark_background.png"

# |-------------|
# | 48x48 icons |
# |-------------|

BOLD_ICON                           = ":/icon-bold.png"
ITALIC_ICON                         = ":/icon-italic.png"
LENGTH_ICON                         = ":/icon-length.png"
KICK_ICON                           = ":/icon-kick.png"
BAN_ICON                            = ":/icon-ban.png"
CLIPBOARD_ICON                      = ":/icon-clipboard.png"
FONT_ICON                           = ":/icon-font.png"
MESSAGE_ICON                        = ":/icon-message.png"
FOLDER_ICON                         = ":/icon-folder.png"
DICTIONARY_ICON                     = ":/icon-dictionary.png"
NEWFILE_ICON                        = ":/icon-new_file.png"
OPENFILE_ICON                       = ":/icon-file_open.png"
SAVEFILE_ICON                       = ":/icon-save_file.png"
SAVEASFILE_ICON                     = ":/icon-save_as.png"
UNDO_ICON                           = ":/icon-undo.png"
REDO_ICON                           = ":/icon-redo.png"
CUT_ICON                            = ":/icon-cut.png"
COPY_ICON                           = ":/icon-copy.png"
SELECTALL_ICON                      = ":/icon-select_all.png"
CLEAR_ICON                          = ":/icon-clear.png"
NOTIFICATION_ICON                   = ":/icon-notifications.png"
DISCONNECT_WINDOW_ICON              = ":/icon-disconnect_window.png"
SUBWINDOW_ICON                      = ":/icon-subwindow.png"
REFRESH_ICON                        = ":/icon-refresh.png"
TILE_ICON                           = ":/icon-tile.png"
CASCADE_ICON                        = ":/icon-cascade.png"
GO_AWAY_ICON                        = ":/icon-go_away.png"
GO_BACK_ICON                        = ":/icon-go_back.png"
SHOW_ICON                           = ":/icon-show.png"
EXE_ICON                            = ":/icon-exe.png"
SPELLCHECK_ICON                     = ":/icon-spellcheck.png"
MENU_ICON                           = ":/icon-menu.png"
WINDOW_ICON                         = ":/icon-window.png"
SYSTRAY_ICON                        = ":/icon-tray.png"
MISC_ICON                           = ":/icon-misc.png"
HIDE_WINDOW_ICON                    = ":/icon-hide_window.png"
TOOLS_ICON                          = ":/icon-tools.png"
IMPORT_ICON                         = ":/icon-import.png"
EXPORT_ICON                         = ":/icon-export.png"
PLAY_ICON                           = ":/icon-play.png"
PAUSE_ICON                          = ":/icon-pause.png"
CURSOR_ICON                         = ":/icon-cursor.png"
IMAGE_ICON                          = ":/icon-image.png"
RELOAD_ICON                         = ":/icon-reload.png"
COLOR_ICON                          = ":/icon-color.png"
LIGHTBULB_ICON                      = ":/icon-lightbulb.png"
DOWN_ICON                           = ":/icon-down.png"
UP_ICON                             = ":/icon-up.png"
APPLICATION_ICON                    = ":/icon-app.png"
ADVANCED_ICON                       = ":/icon-warn.png"
PLUGIN_ICON                         = ":/icon-plugin.png"
SERVER_ICON                         = ":/icon-server.png"
QT_ICON                             = ":/icon-qt.png"
PYTHON_ICON                         = ":/icon-python.png"
TWISTED_BUTTON_ICON                 = ":/icon-twisted_button.png"
PYINSTALLER_ICON                    = ":/icon-pyinstaller.png"
PYQT_ICON                           = ":/icon-pyqt.png"
PLUS_ICON                           = ":/icon-plus.png"
MINUS_ICON                          = ":/icon-minus.png"
SORT_ICON                           = ":/icon-sort.png"
USERLIST_ICON						= ":/icon-userlist.png"

# |-------------|
# | 32x32 icons |
# |-------------|

PREVIOUS_ICON                       = ":/icon-previous.png"
CLOSE_ICON                          = ":/icon-close.png"
VISITED_BOOKMARK_ICON               = ":/icon-visited_bookmark.png"
VISITED_SECURE_ICON                 = ":/icon-visited_secure.png"
BOOKMARK_ICON                       = ":/icon-bookmark.png"
SECURE_ICON                         = ":/icon-secure.png"
SEARCH_ICON                         = ":/icon-search.png"
QUIT_ICON                           = ":/icon-quit.png"
EDIT_ICON                           = ":/icon-edit.png"
NEXT_ICON                           = ":/icon-next.png"
TIMESTAMP_ICON                      = ":/icon-timestamp.png"
NETWORK_MENU_ICON                   = ":/icon-network_menu.png"

# |-------------|
# | 24x24 icons |
# |-------------|

SCRIPT_MENU_ICON                    = ":/icon-script_menu.png"
SETTINGS_MENU_ICON                  = ":/icon-settings_menu.png"
STYLE_MENU_ICON                     = ":/icon-style_menu.png"
LOG_MENU_ICON                       = ":/icon-log_menu.png"
APPLICATION_MENU_ICON               = ":/icon-app_menu.png"
PRIVATE_MENU_ICON                   = ":/icon-private_menu.png"
CONNECT_MENU_ICON                   = ":/icon-connect_menu.png"
DISCONNECT_MENU_ICON                = ":/icon-disconnect_menu.png"
CHANNEL_MENU_ICON                   = ":/icon-channel_menu.png"
README_MENU_ICON                    = ":/icon-readme_menu.png"
INFO_MENU_ICON                      = ":/icon-info_menu.png"
HOTKEY_MENU_ICON                    = ":/icon-hotkey_menu.png"
HIDE_MENU_ICON                      = ":/icon-hide_menu.png"
PLUGIN_MENU_ICON                    = ":/icon-plugin_menu.png"
LINK_MENU_ICON                      = ":/icon-link_menu.png"
PDF_MENU_ICON                       = ":/icon-pdf_menu.png"
USER_MENU_ICON                      = ":/icon-user_menu.png"
CONSOLE_WINDOW_ICON                 = ":/icon-console_menu.png"
PRIVATE_WINDOW_ICON                 = ":/icon-private_menu.png"
CHANNEL_WINDOW_ICON                 = ":/icon-channel_menu.png"

# |--------------|
# | GUI elements |
# |--------------|

SPLASH_LOGO                         = ":/gui-splash.png"
DISCONNECT_DIALOG_IMAGE             = ":/gui-disconnect_dialog.png"
COFFEE_LOGO                         = ":/gui-coffee.png"
SPLASH_FULL_LOGO                    = ":/gui-splash_full.png"

# |----------------------------|
# | Default notification sound |
# |----------------------------|

BELL_NOTIFICATION                   = ":/sound-notification.wav"

# |----------------------------|
# | END RESOURCE FILE CONTENTS |
# |----------------------------|

# |===========|
# | CONSTANTS |
# |===========|

# |---------------------------------|
# | Important application constants |
# |---------------------------------|

INSTALL_DIRECTORY                   = sys.path[0]
MERK_MODULE_DIRECTORY               = os.path.join(INSTALL_DIRECTORY, "merk")

APPLICATION_NAME                    = "MERK"
APPLICATION_WEB                     = "https://merk.chat"
APPLICATION_DEVELOPMENT             = "https://latest.merk.chat"
SCRIPT_FILE_EXTENSION               = "merk"
STYLE_FILE_EXTENSION                = "style"
APPLICATION_SOURCE                  = "https://github.com/nutjob-laboratories/merk"
CODEBERG_SOURCE                     = "https://codeberg.org/wraithnix/merk"
MANSION_SOURCE                      = "https://git.inthemansion.com/wraithnix/merk"
DEFAULT_CONFIGURATION_DIRECTORY     = ".merk"
DONATION_LINK                       = "https://buymeacoffee.com/danhetrick"
GPL_LINK                            = "https://www.gnu.org/licenses/gpl-3.0.en.html"
NUTJOB_LINK                         = "https://github.com/nutjob-laboratories"
FOUNDER_LINK                        = "https://github.com/danhetrick"

EMOJI_AUTOCOMPLETE                  = EMOJI_AUTOCOMPLETE_DATA.split("\n")
EMOJI_AUTOCOMPLETE                  = EMOJI_AUTOCOMPLETE + EMOJI_AUTOCOMPLETE_ALIAS_DATA.split("\n")
EMOJI_AUTOCOMPLETE.sort(key=len)

LIST_OF_NETWORK_LINKS = []
for line in NETWORK_LINKS.split("\n"):
		line = line.strip()
		p = line.split(":",1)
		LIST_OF_NETWORK_LINKS.append(p)

BUNDLED_FONT = ":/font-FiraMono-Regular.ttf"
OTHER_BUNDLED_FONTS = [
	":/font-FiraMono-Medium.ttf",
	":/font-FiraMono-Bold.ttf",
]
BUNDLED_FONT_SIZE                   = 10

QT_STYLES = QStyleFactory.keys()
if "gtk2" in QT_STYLES: QT_STYLES.remove("gtk2")

encodings_list                      = sorted({
		name.replace('_', '-') for _, name, ispkg in pkgutil.iter_modules(encodings.__path__)
		if not ispkg
	})
extra_encodings                     = {"utf-8", "utf-16", "utf-16le", "utf-16be", "ascii", "latin-1", "iso-8859-1"}
STRING_ENCODING_LIST                = sorted(set(encodings_list) | extra_encodings)

DEFAULT_PRIMARY_ENCODING			= 'utf-8'
DEFAULT_SECONDARY_ENCODING			= 'iso-8859-1'

LOG_AND_STYLE_FILENAME_DELIMITER    = "-"

PRIVATE_MESSAGE_INDICATOR           = "&rarr; "
PRIVATE_MESSAGE_INDIC_LOG			= "-> "
BLANK_OR_SERVER_WINDOW_SYMBOL       = '*'

HOSTMASK_DETECTION_REGEX = re.compile(r"^[^!\s,@]+![^@\s,]+@[^,\s]+$")

PING_RESULT_PRECISION               = ".2f"

DEFAULT_FONT_KERNING                = 100

DEFAULT_NO_AWAY_MESSAGE				= "Away"

# |---------------------------|
# | Message display templates |
# |---------------------------|

TIMESTAMP_TEMPLATE_TAG              = "%_TIMESTAMP_%"
MESSAGE_INSERT_TEMPLATE_TAG         = "%_INSERT_MESSAGE_%"
TIMESTAMP_STYLE_TEMPLATE_TAG        = "%_TIMESTAMP_STYLE_%"
MESSAGE_TEMPLATE_TAG                = "%_MESSAGE_%"
NICK_TEMPLATE_TAG                   = "%_NICKNAME_%"
NICK_STYLE_TEMPLATE_TAG             = "%_NICKNAME_STYLE_%"
TIMESTAMP_TIME_TEMPLATE_TAG         = "%_TIME_%"
MESSAGE_STYLE_TEMPLATE_TAG          = "%_MESSAGE_STYLE_%"

TIMESTAMP_TEMPLATE                  = f"""<td style="vertical-align:top; font-size:small; text-align:left;"><div style="{TIMESTAMP_STYLE_TEMPLATE_TAG}">[{TIMESTAMP_TIME_TEMPLATE_TAG}]</div></td><td style="font-size:small;">&nbsp;</td>"""

MESSAGE_TEMPLATE                    = f"""
<table style="width: 100%;" border="0">
	<tbody>
	<tr>{TIMESTAMP_TEMPLATE_TAG}
		<td style="text-align: right; vertical-align: top;"><div style="{NICK_STYLE_TEMPLATE_TAG}">{NICK_TEMPLATE_TAG}</div></td>
		<td style="text-align: left; vertical-align: top;">&nbsp;</td>
		{MESSAGE_INSERT_TEMPLATE_TAG}
	</tr>
	</tbody>
</table>
"""

SYSTEM_TEMPLATE                     = f"""
<table style="width: 100%;" border="0">
	<tbody>
	<tr>{TIMESTAMP_TEMPLATE_TAG}
		{MESSAGE_INSERT_TEMPLATE_TAG}
	</tr>
	</tbody>
</table>
"""

MESSAGE_STYLE_TEMPLATE              = f"""<td style="text-align: left; vertical-align: top;"><div style="{MESSAGE_STYLE_TEMPLATE_TAG}">{MESSAGE_TEMPLATE_TAG}</div></td>"""
MESSAGE_NO_STYLE_TEMPLATE           = f"""<td style="text-align: left; vertical-align: top;">{MESSAGE_TEMPLATE_TAG}</td>"""

TEXT_HORIZONTAL_CHAT_TEMPLATE       = f'''
<table width="100%" border="0">
	<tbody>
		<tr>
			<td>&nbsp;</td>
			<td><small><i><center>{MESSAGE_TEMPLATE_TAG}</center></i></small></td>
			<td>&nbsp;</td>
		</tr>
	</tbody>
</table>'''

DATE_MESSAGE_TEMPLATE               = f'''
<table width="100%" border="0">
	<tbody>
		<tr>
			<td>&nbsp;</td>
			<td><center><small><b>{MESSAGE_TEMPLATE_TAG}</b></small></center></td>
			<td>&nbsp;</td>
		</tr>
	</tbody>
</table>'''

# |------------------------|
# | Help display templates |
# |------------------------|

USAGE_TEMPLATE_TAG                  = '%_USAGE_%'
DESCRIPTION_TEMPLATE_TAG            = '%_DESCRIPTION_%'
PREFIX_TEMPLATE_TAG                 = "%_PREFIX_%"
POSTFIX_TEMPLATE_TAG                = "%_POSTFIX_%"
AUTOCOMPLETE_TEMPLATE_TAG           = "%_AUTOCOMPLETE_%"
COMMAND_LIST_TEMPLATE_TAG           = "%_LIST_%"
ENDING_TEMPLATE_TAG                 = "%_ENDING_%"

HELP_ENTRY_TEMPLATE                 = f'''<tr><td>{USAGE_TEMPLATE_TAG}&nbsp;</td><td>{DESCRIPTION_TEMPLATE_TAG}</td></tr>'''
HELP_ENTRY_COMMAND_TEMPLATE         = f'''{USAGE_TEMPLATE_TAG}&nbsp;&nbsp;-&nbsp;&nbsp;{DESCRIPTION_TEMPLATE_TAG}'''

HELP_DISPLAY_TEMPLATE               = f'''<table style="width: 100%" border="0">
	<tbody>
				<tr>
					<td><center><b>{APPLICATION_NAME} Commands</b></center></td>
				</tr>
				{PREFIX_TEMPLATE_TAG}
				<tr>
					<td><small>
					Arguments inside brackets are optional. If called from a channel window,
					channel windows can be omitted to apply the command to the current channel.
					Commands that take the optional <b>SERVER</b> argument accept either the
					name of the host connected to, or the hostname and port of the connection
					in the format <b>HOST:PORT</b>. Commands that take the optional <b>WINDOW</b>
					argument can reference the server window by setting <b>WINDOW</b> to <b>&</b>.
					{AUTOCOMPLETE_TEMPLATE_TAG}
					</small></td>
				</tr>
				{POSTFIX_TEMPLATE_TAG}
				<tr><td>&nbsp;</center></td></tr>
				<tr>
					<td>
						<table style="width: 100%" border="0">
							<tbody>
								{COMMAND_LIST_TEMPLATE_TAG}
							</tbody>
						</table>
					</td>
				</tr>
				{ENDING_TEMPLATE_TAG}
			</tbody>
		</table>'''

AUTOCOMPLETE_ON_MESSAGE             = "Command autocomplete is turned on; to use autocomplete, type the first few characters of a command and press the \"tab\" key to complete the command."
AUTOCOMPLETE_OFF_MESSAGE            = "Command autocomplete is turned off."

# |-----------------------------|
# | Plugin generation templates |
# |-----------------------------|

PLUGIN_VERSION_TEMPLATE_TAG         = "%_VERSION_%"
PLUGIN_DATE_TEMPLATE_TAG            = "%_DATE_%"
PLUGIN_NAME_TEMPLATE_TAG            = "%_NAME_%"
PLUGIN_AUTHOR_TEMPLATE_TAG          = "%_AUTHOR_%"
PLUGIN_URL_TEMPLATE_TAG             = "%_URL_%"

EXAMPLE_PLUGIN                      = EXAMPLE_PLUGIN.replace(PLUGIN_VERSION_TEMPLATE_TAG, f"{APPLICATION_NAME} {APPLICATION_VERSION}")
EXAMPLE_PLUGIN                      = EXAMPLE_PLUGIN.replace(PLUGIN_DATE_TEMPLATE_TAG, f"{datetime.fromtimestamp(datetime.timestamp(datetime.now())).strftime('%m/%d/%Y')}")

DEFAULT_PLUGIN_README               = f"""%_NAME_% {PLUGIN_VERSION_TEMPLATE_TAG}
By {PLUGIN_AUTHOR_TEMPLATE_TAG}
{PLUGIN_URL_TEMPLATE_TAG}
Generated by {APPLICATION_NAME} {APPLICATION_VERSION}
Exported on {PLUGIN_DATE_TEMPLATE_TAG}

This contains a plugin for the {APPLICATION_NAME} Internet Relay Chat client.

Install this plugin with {APPLICATION_NAME}'s Plugin Manager, or extract this ZIP into {APPLICATION_NAME}'s plugin directory.
"""

# |-------------------------|
# | Custom widget templates |
# |-------------------------|

USER_AND_LIMIT_DISPLAY_TEMPLATE     = f'''
<table width="100%" border="0" cellspacing="1" cellpadding="1">
	<tbody>
		<tr>
			<td>&nbsp;%_ENTRY1_%&nbsp;</td>
			<td><p align="left">&nbsp;%_ENTRY2_%&nbsp;</p></td>
		</tr>

		<tr>
			<td>&nbsp;%_ENTRY3_%&nbsp;</td>
			<td><p align="left">&nbsp;%_ENTRY4_%&nbsp;</p></td>
		</tr>

		<tr>
			<td>&nbsp;%_ENTRY5_%&nbsp;</td>
			<td><p align="left">&nbsp;%_ENTRY6_%&nbsp;</p></td>
		</tr>

		<tr>
			<td>&nbsp;%_ENTRY7_%&nbsp;</td>
			<td><p align="left">&nbsp;%_ENTRY8_%&nbsp;</p></td>
		</tr>

		<tr>
			<td>&nbsp;%_ENTRY9_%&nbsp;</td>
			<td><p align="left">&nbsp;%_ENTRY10_%&nbsp;</p></td>
		</tr>

		<tr>
			<td>&nbsp;%_ENTRY11_%&nbsp;</td>
			<td><p align="left">&nbsp;%_ENTRY12_%&nbsp;</p></td>
		</tr>

		<tr>
			<td>&nbsp;%_ENTRY13_%&nbsp;</td>
			<td><p align="left">&nbsp;%_ENTRY14_%&nbsp;</p></td>
		</tr>

		<tr>
			<td>&nbsp;%_ENTRY15_%&nbsp;</td>
			<td><p align="left">&nbsp;%_ENTRY16_%&nbsp;</p></td>
		</tr>

		<tr>
			<td>&nbsp;%_ENTRY17_%&nbsp;</td>
			<td><p align="left">&nbsp;%_ENTRY18_%&nbsp;</p></td>
		</tr>

		<tr>
			<td>&nbsp;%_ENTRY19_%&nbsp;</td>
			<td><p align="left">&nbsp;%_ENTRY20_%&nbsp;</p></td>
		</tr>

		<tr>
			<td>&nbsp;%_ENTRY21_%&nbsp;</td>
			<td><p align="left">&nbsp;%_ENTRY22_%&nbsp;</p></td>
		</tr>

	</tbody>
</table>'''

WIDGET_TEXT_TEMPLATE_TAG            = "%_TEXT_%"

PLAIN_TEXT_ACTION                   = f'''
<table width="100%" border="0" cellspacing="1" cellpadding="1">
	<tbody>
		<tr>
			<td>&nbsp;{WIDGET_TEXT_TEMPLATE_TAG}&nbsp;</td>
		</tr>
	</tbody>
</table>'''

NO_SPACE_PLAIN_TEXT_ACTION          = f'''
<table width="100%" border="0" cellspacing="1" cellpadding="1">
	<tbody>
		<tr>
			<td>{WIDGET_TEXT_TEMPLATE_TAG}</td>
		</tr>
	</tbody>
</table>'''

TEXT_SEPARATOR                      = f'''
<table width="100%" border="0" cellspacing="2" cellpadding="0">
	<tbody>
		<tr>
			<td><hr></td>
			<td><center><small>{WIDGET_TEXT_TEMPLATE_TAG}</small></center></td>
			<td><hr></td>
		</tr>
	</tbody>
</table>'''

# |---------------------|
# | Dialog descriptions |
# |---------------------|

# Connect dialog descriptions

CONNECT_SCRIPT_SERVER_TEMPLATE_TAG  = "%_SERVER_%"

CONNECT_SCRIPT_SHORT_DESCRIPTION    = f"""
		<center><b>{CONNECT_SCRIPT_SERVER_TEMPLATE_TAG}</b></center>
		"""

CONNECT_SCRIPT_LONG_DESCRIPTION     = f"""
		<center><b>Connection Script</b></center><small><br></small>
		<small>
		Execute these commands upon connection to <b>{CONNECT_SCRIPT_SERVER_TEMPLATE_TAG}</b>.
		To insert a pause in between commands, use the <b>wait</b> command, passing the number
		of seconds to pause as an argument.
		</small>
		"""

CONNECT_SCRIPT_NOWAIT_DESCRIPTION   = f"""
		<center><b>Connection Script</b></center><small><br></small>
		<small>
		Execute these commands upon connection to <b>{CONNECT_SCRIPT_SERVER_TEMPLATE_TAG}</b>.
		Each command will be executed, one after the other, immediately after connection
		completes.
		</small>
		"""

CONNECT_SCRIPT_OFF_DESCRIPTION  = f"""
		<center><b>Connection Script</b></center><small><br></small>
		<small>
		<center>Connection script has been disabled.</center>
		</small>
		"""

CONNECT_USER_DESCRIPTION            = """
		<center><b>User Information</b></center><small><br></small>
		<small>
		<b>Nickname</b> is the nickname you want to use, and <b>Alternate</b> is used
		if your primary choice is taken. If both <b>Nickname</b> and <b>Alternate</b> are taken,
		a random number will be attached to <b>Nickname</b>, and that will be used as the nickname.
		All settings are saved when you click <b>Connect</b>, unless you uncheck <b>Save
		settings</b> below. Click <b>Save as server profile</b> if you'd like to use this user
		information every time you connect to this specific server.
		</small>
		"""

CONNECT_SERVER_DESCRIPTION          = """
		<center><b>IRC Server</b></center><small><br></small>
		<small>
		Select a server below, or enter connection information by hand. To automatically
		reconnect on disconnection, check the <b>Reconnect</b> checkbox. To login
		with SASL, check the <b>Login with SASL</b> checkbox. If <b>Execute connection
		script</b> is enabled, commands entered in the <b>Script</b> tab will be executed
		when connection to the server is complete.
		</small>
		"""

# Log manager description

LOG_LENGTH_TEMPLATE_TAG             = "%_LENGTH_%"

LOG_MANAGER_DESCRIPTION             = f"""
		<small>
		Here, you can view, search, and export log files. The panel on the left contains a list of all
		<b>logs</b> saved to {APPLICATION_NAME}; select a <b>log</b> to view and search that <b>log</b>.
		Loading a log for viewing will take a few moments to render the log in the viewer.
		If a <b>log</b> is longer than <b>{LOG_LENGTH_TEMPLATE_TAG} lines</b>, only the last <b>{LOG_LENGTH_TEMPLATE_TAG}
		lines</b> will be displayed. Selecting text in the viewer and copying it with <b>Control+C</b> will copy <i>all</i>
		the text in the selection, including any IRC color or formatting codes. To strip IRC color and formatting
		codes from the selection, use <b>Control+X</b> to copy the "clean" text. Use <b>Control+A</b> to select
		the entire displayed log. Right click on an individual <b>log</b> in the panel for to open the
		native JSON <b>log</b>, the <b>log</b> directory, copy the <b>log</b>'s filename or chat name to the clipboard, export
		the <b>log</b>, backup the <b>log</b>, or delete the <b>log</b>.
		</small>
		"""

# Text style editor description

TEXT_STYLER_INTRO_TEMPLATE_TAG      = "%_INTRO_%"

TEXT_STYLER_INTRO                   = """Select what text style you'd like to edit with the <b>Currently editing text style</b> control, which lists
				all chat and server windows that are currently open."""

TEXT_STYLER_DESCRIPTION             = f"""
		<small>%_INTRO_%
		Click <b>Text Color</b> to set the color of text, and <b>Background Color</b>
		to set the color of the chat and userlist background. Clicking <b>Set colors
		to app default</b> will set all colors to the default text style built into
		<b>{APPLICATION_NAME}</b>. Clicking <b>Load style</b> will allow you to load a previously
		saved style file, and clicking <b>Load default</b> will load in the default style into
		the current style. <b>Save style as...</b> will save the current style to a
		file. Click <b>Apply</b> to apply and save the current text style.
		Click <b>Cancel</b> to exit.
		</small>
		"""

# |-----------------|
# | Other constants |
# |-----------------|

# Subwindow types

CHANNEL_WINDOW                      = 0
SERVER_WINDOW                       = 1
PRIVATE_WINDOW                      = 2
EDITOR_WINDOW                       = 3
LIST_WINDOW                         = 4
README_WINDOW                       = 5
LOG_MANAGER_WINDOW                  = 6
HTML_WINDOW                         = 7
HOTKEY_WINDOW                       = 8
IGNORE_WINDOW                       = 9
PLUGIN_WINDOW                       = 10
PLUGIN_CONSOLE                      = 11
TIPS_WINDOW                         = 12
LOGDUMP_WINDOW                      = 13

# Message types

SYSTEM_MESSAGE                      = 0
ERROR_MESSAGE                       = 1
ACTION_MESSAGE                      = 2
CHAT_MESSAGE                        = 3
SELF_MESSAGE                        = 4
NOTICE_MESSAGE                      = 5
SERVER_MESSAGE                      = 6
PRIVATE_MESSAGE                     = 7
RAW_SYSTEM_MESSAGE                  = 8
TEXT_HORIZONTAL_MESSAGE             = 11
WHOIS_MESSAGE                       = 12
DATE_MESSAGE                        = 13

# Shortcut error codes

GOOD_SHORTCUT                       = 0
BAD_SHORTCUT                        = 1
SHORTCUT_IN_USE                     = 2

# Settings error codes

INVALID_STYLE                       = 1
INVALID_JUSTIFY                     = 2
INVALID_COLOR                       = 3
INVALID_LANGUAGE                    = 4
INVALID_TEXT_STYLE                  = 5
INVALID_ORDER                       = 6
INVALID_SOUND                       = 7
INVALID_TIME                        = 8
INVALID_IMAGE                       = 9
INVALID_VALUE                       = 10
INVALID_MDI_STYLE                   = 11
INVALID_NICK_LENGTH                 = 12
INVALID_NICK                        = 13
INVALID_NICK_NUMBER                 = 14
INVALID_SORTING                     = 15
INVALID_CODEC                       = 16
INVALID_ZERO                        = 17
INVALID_TOO_SMALL                   = 18
INVALID_TOO_BIG                     = 19
INVALID_NEGATIVE                    = 20
INVALID_BLANK	                    = 21
ALL_VALID_SETTINGS                  = 0

# Plugin method error codes

EVENT_METHOD                        = 0
BUILT_IN_METHOD                     = 1
NO_METHOD                           = 2
VALID_METHOD                        = 3
INVALID_METHOD                      = 4

# Connection dialog error codes

CONNECTION_MISSING_INFO_ERROR       = 1
CONNECTION_DIALOG_CANCELED          = 2

# Scripting constants - File I/O

READ_OPERATION                      = 0
WRITE_OPERATION                     = 1
APPEND_OPERATION                    = 2

# Scripting constants - Dialogs

INPUT_DIALOG                        = 0
NUMBER_DIALOG                       = 1
MESSAGE_DIALOG                      = 2
HALT_DIALOG                         = 3
FILE_DIALOG                         = 4
DECIMAL_DIALOG                      = 5

# Settings constants

SYSTEM_PREPEND_OPTIONS = [
									"Nothing",
									"&diams;",
									"&loz;",
									"&rarr;",
									"&dagger;",
									"&Dagger;",
									"&lambda;",
									"&Delta;",
									"&there4;",
									"&infin;",
									"&sect;",
									"&lt;",
									"&gt;",
									"&sum;",
									"&le;",
									"&ge;",
									"&oplus;",
									"&harr;",
									"&spades;",
									"&clubs;",
									"&hearts;",
									"&bull;",
									"&mdash;",
									"*",
									"#",
									"@",
									"&",
									"$",
									">",
									"!",
]

MINIMUM_CHAT_LENGTH_TRIGGER         = 50
MAXIMUM_CHAT_LENGTH_TRIGGER         = 450
MINIMUM_FONT_POINT_SIZE             = 8
MINIMUM_USERLIST_WIDTH              = 9
MAXIMUM_USERLIST_WIDTH				= 100
MINIMUM_FONT_KERNING                = 1
MINIMUM_CURSOR_WIDTH				= 1
MAXIMUM_CURSOR_WIDTH				= 50
MINIMUM_NICK_PADDING				= 0
MAXIMUM_NICK_PADDING				= 50
MINIMUM_LOG_LOAD_LINES				= 0
MAXIMUM_LOG_LOAD_LINES				= 5000
MINIMUM_HEARTBEAT					= 30
MAXIMUM_HEARTBEAT					= 9999
MINIMUM_NICK_HIGHLIGHT				= 0
MAXIMUM_NICK_HIGHLIGHT				= 50
MINIMUM_COMMAND_HISTORY				= 1
MAXIMUM_COMMAND_HISTORY				= 500
MINIMUM_WINDOW_SNAP					= 1
MAXIMUM_WINDOW_SNAP					= 9999
MAXIMUM_QUERY_TIMEOUT				= 120000
MINIMUM_QUERY_TIMEOUT				= 5000
REPEAT_QUERY_FREQUENCY				= 5

DEFAULT_LEVENSHTEIN					= 2
MAXIMUM_LEVENSHTEIN                 = 5
MAXIMUM_NICK_ATTEMPTS               = 10
MAXIMUM_LOG_VIEW_SIZE               = 10000
MAXIMUM_FONT_KERNING                = 500

# GUI constants

KICK_DIALOG_TYPE                    = 0
KICKBAN_DIALOG_TYPE                 = 1

# Sizes and layout stuff

CHAT_WINDOW_WIDGET_SPACING          = 5
CUSTOM_MENU_ICON_SIZE               = 24
NETWORK_MENU_ICON_SIZE              = 32
MAXIMUM_ERRONEOUS_NICKNAME_LENGTH   = 9
USERLIST_ICON_SIZE_ADDON            = 5
STYLE_COLOR_BUTTON_ADDON_SIZE       = 0
SETTINGS_BUTTON_ADDON_SIZE          = 6
OPTION_BUTTON_DIFFERENCE            = 5
CHANNEL_STATUS_ICON_SIZE_PERCENT    = 0.95
CHANNEL_ID_ITEM_ADDON_HEIGHT        = 4
MAXIMUM_USERLIST_PERCENTAGE         = 0.95
USER_MENU_AWAY_ELIDE                = 29
USER_MENU_HOSTMASK_ELIDE            = 25
MENUBAR_ENTRY_SPACING               = 8
MENUBAR_ADDON_HEIGHT                = 15
WINDOWBAR_ENTRY_SPACING             = 8
WINDOWBAR_ADDON_HEIGHT              = 12
WINDOWBAR_SPILLOVER_TRIGGER_SIZE    = 0.75

# Times

MIN_RERENDER_FETCH_HOSTMASK         = 120
MAX_RERENDER_FETCH_HOSTMASK         = 180
MIN_RERENDER_NOFETCH_HOSTMASK       = 20
MAX_RERENDER_NOFETCH_HOSTMASK       = 30
MIN_RERENDER_TIME_COLORCHANGE       = 3
MAX_RERENDER_TIME_COLORCHANGE       = 10
PAUSE_TO_PREVENT_APP_FREEZE         = 10
PAUSE_FOR_DELAYED_CHANNEL_LIST      = 60
DELAYED_CHANNEL_LIST_PAUSE          = 120
PAUSE_FOR_SCROLL_ON_RESIZE_EVENT    = 100
WBAR_REBUILD_RESIZE_TIME            = 200
PING_REMOVAL_TIME_IN_MILLISECONDS   = 120000
USERLIST_SAVE_PAUSE                 = 1000
DEFAULT_QUERY_TIMEOUT				= 10000

# Colors

IRC_COLORS = {
									'00': '#FFFFFF',    # White
									'01': '#000000',    # Black
									'02': '#00007F',    # Blue
									'03': '#009300',    # Green
									'04': '#FF0000',    # Light red
									'05': '#7F0000',    # Brown
									'06': '#9C009C',    # Purple
									'07': '#FC7F00',    # Orange
									'08': '#FFFF00',    # Yellow
									'09': '#00FC00',    # Light green
									'10': '#009393',    # Cyan
									'11': '#00FFFF',    # Light cyan
									'12': '#0000FC',    # Light blue
									'13': '#FF00FF',    # Pink
									'14': '#7F7F7F',    # Grey
									'15': '#D2D2D2',    # Light grey
}

MODE_AND_USER_DISPLAY_BORDER        = "1px solid"
MODE_AND_USER_DISPLAY_PADDING       = "0px"
HTML_RED_COLOR                      = "red"
HTML_RED_COLOR_DARK_MODE            = "lightcoral"
LOG_VIEWER_TEXT_COLOR               = "black"
LOG_VIEWER_TEXT_BACKGROUND          = "white"
LOG_VIEWER_NICK_COLOR               = "02"      # Blue
LOG_VIEWER_SYSTEM_COLOR             = "04"      # Red
HTML_BLACK_COLOR                    = "#000000"
HTML_WHITE_COLOR                    = "#FFFFFF"

QT5_COLOR_NAMES = [str(COLOR_NAME) for COLOR_NAME in QColor.colorNames()]
QT5_COLOR_NAMES.append("transparent")

ALL_AVAILABLE_COLOR_NAMES = "|".join(
	re.escape(COLOR_NAME)
	for COLOR_NAME in sorted(set(QT5_COLOR_NAMES), key=len, reverse=True)
)

COLOR_REPLACE_REGEX = re.compile(
	rf"(?<![A-Za-z0-9_])"
	rf"(?:\#(?:[0-9a-fA-F]{{12}}|[0-9a-fA-F]{{9}}|"
	rf"[0-9a-fA-F]{{8}}|[0-9a-fA-F]{{6}}|[0-9a-fA-F]{{3}})"
	rf"|(?:{ALL_AVAILABLE_COLOR_NAMES}))"
	rf"(?![A-Za-z0-9_])",
	re.IGNORECASE,
)

# Channel status

DEFAULT_OPERATOR_COLOR				= "#00b200"
DEFAULT_VOICED_COLOR				= "#007acc"
DEFAULT_OWNER_COLOR					= "#e62e00"
DEFAULT_ADMIN_COLOR					= "#936fdd"
DEFAULT_HALFOP_COLOR				= "#cccc00"
DEFAULT_PROTECTED_COLOR				= "#ed5fed"

BOT_ID_COLOR_DARK                   = "black"
BOT_ID_COLOR_LIGHT                  = "white"

CHANNEL_ADMIN_TITLE                 = "Channel Administrator"
CHANNEL_OWNER_TITLE                 = "Channel Owner"
CHANNEL_OP_TITLE                    = "Channel Operator"
CHANNEL_HALFOP_TITLE                = "Channel Half-Operator"
CHANNEL_VOICE_TITLE                 = "Voiced User"
CHANNEL_NORMAL_TITLE                = "Normal User"
CHANNEL_PROTECTED_TITLE             = "Protected User"

# |=========|
# | CLASSES |
# |=========|

# |------------------------|
# | Internal class objects |
# |------------------------|

class Message:
	def __init__(self,mtype,sender,contents,timestamp=None):
		if timestamp!=None:
			self.timestamp = timestamp
		else:
			self.timestamp = datetime.timestamp(datetime.now())
		self.type = mtype
		self.sender = sender
		self.contents = contents
		self.system = True

class ConnectInfo:
	def __init__(self,nick,alt,username,realname,host,port,password,reconnect,ssl,execute_script,sasl_username=None,sasl_password=None):
		self.nickname = nick
		self.alternate = alt
		self.username = username
		self.realname = realname
		self.host = host
		self.port = port
		self.password = password
		self.reconnect = reconnect
		self.ssl = ssl
		self.execute_script = execute_script
		self.sasl_username = sasl_username
		self.sasl_password = sasl_password

class WhoisData:
	def __init__(self):
		self.nickname = 'Unknown'
		self.username = 'Unknown'
		self.realname = 'Unknown'
		self.host = 'Unknown'
		self.signon = '0'
		self.idle = '0'
		self.server = 'Unknown'
		self.channels = 'Unknown'
		self.privs = 'is a normal user'
		self.bot = False

class WhoData:
	def __init__(self):
		self.username = 'Unknown'
		self.host = 'Unknown'
		self.server = 'Unknown'
		self.channel = 'Unknown'

class WhoWasData:
	def __init__(self):
		self.username = 'Unknown'
		self.host = 'Unknown'
		self.realname = 'Unknown'

class UserMacro:
	def __init__(self,name,script):
		self.name = name
		self.script = script

# |----------------------|
# | Math evaluator class |
# |----------------------|

class MathEvaluator(ast.NodeVisitor):
	def visit_Expression(self, node):
		return self.visit(node.body)

	def visit_BinOp(self, node):
		left_val = self.visit(node.left)
		right_val = self.visit(node.right)

		if isinstance(node.op, ast.Add):
			return left_val + right_val
		elif isinstance(node.op, ast.Sub):
			return left_val - right_val
		elif isinstance(node.op, ast.Mult):
			return left_val * right_val
		elif isinstance(node.op, ast.Div):
			if right_val == 0:
				raise ValueError("Division by zero is not allowed")
			return left_val / right_val
		elif isinstance(node.op, ast.Mod):
			if right_val == 0:
				raise ValueError("Modulus by zero is not allowed")
			return left_val % right_val
		elif isinstance(node.op, ast.Pow):
			return left_val ** right_val
		else:
			raise TypeError(f"Unsupported binary operator: {type(node.op)}")

	def visit_UnaryOp(self, node):
		operand = self.visit(node.operand)
		if isinstance(node.op, ast.UAdd):
			return +operand
		elif isinstance(node.op, ast.USub):
			return -operand
		else:
			raise TypeError(f"Unsupported unary operator: {type(node.op)}")

	def visit_Constant(self, node):
		return node.value

# |------------|
# | Qt Widgets |
# |------------|

class NoScrollListWidget(QListWidget):
	def __init__(self, parent=None):
		super().__init__(parent)
		self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
		self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

	def scrollTo(self, index, hint=QListWidget.EnsureVisible):
		pass

	def wheelEvent(self, event):
		event.accept()

	def scrollContentsBy(self, dx, dy):
		pass

class HTMLCheckBox(QCheckBox):
	def __init__(self, html="", parent=None):
		super().__init__(parent)
		self._html = html
		super().setText("")

	def setHtml(self, html):
		self._html = html
		self.updateGeometry()
		self.update()

	def html(self):
		return self._html

	def _make_document(self, text_width=None):
		doc = QTextDocument()
		doc.setDefaultFont(self.font())
		doc.setDocumentMargin(0)

		# Make sure the HTML display never breaks
		# up over multiple lines
		option = QTextOption()
		option.setWrapMode(QTextOption.NoWrap)
		doc.setDefaultTextOption(option)

		doc.setHtml(self._html)

		if text_width is None:
			doc.setTextWidth(doc.idealWidth())
		else:
			doc.setTextWidth(max(0, text_width))

		return doc

	def sizeHint(self):
		doc = self._make_document()
		text_size = doc.size().toSize()

		indicator_width = self.style().pixelMetric(
			QStyle.PM_IndicatorWidth, None, self
		)
		spacing = self.style().pixelMetric(
			QStyle.PM_CheckBoxLabelSpacing, None, self
		)

		return QSize(
			indicator_width + spacing + text_size.width(),
			max(indicator_width, text_size.height()),
		)

	def paintEvent(self, event):
		painter = QPainter(self)

		option = QStyleOptionButton()
		self.initStyleOption(option)

		option.text = ""
		self.style().drawControl(
			QStyle.CE_CheckBox, option, painter, self
		)

		indicator = self.style().subElementRect(
			QStyle.SE_CheckBoxIndicator, option, self
		)
		spacing = self.style().pixelMetric(
			QStyle.PM_CheckBoxLabelSpacing, option, self
		)

		label_x = indicator.right() + 1 + spacing
		label_width = max(0, self.width() - label_x)
		doc = self._make_document(label_width)

		label_y = (self.height() - doc.size().height()) / 2
		painter.save()
		painter.translate(label_x, label_y)

		context = QAbstractTextDocumentLayout.PaintContext()
		context.palette.setColor(
			QPalette.Text,
			self.palette().color(self.foregroundRole()),
		)
		doc.documentLayout().draw(painter, context)

		if option.state & QStyle.State_HasFocus:
			focus_option = QStyleOptionFocusRect()
			focus_option.initFrom(self)
			focus_option.rect = self.rect().adjusted(
				indicator.x(), 1, -1, -1
			)
			focus_option.backgroundColor = self.palette().color(QPalette.Window)

			self.style().drawPrimitive(
				QStyle.PE_FrameFocusRect, focus_option, painter, self
			)

		painter.restore()
		painter.end()

	def mousePressEvent(self, event):
		if event.button() == Qt.LeftButton:
			option = QStyleOptionButton()
			self.initStyleOption(option)
			indicator = self.style().subElementRect(
				QStyle.SE_CheckBoxIndicator, option, self
			)
			spacing = self.style().pixelMetric(
				QStyle.PM_CheckBoxLabelSpacing, option, self
			)
			label_start = indicator.right() + 1 + spacing

			if event.pos().x() >= label_start:
				self.click()
				event.accept()
				return

		super().mousePressEvent(event)

class SyntaxColor(QWidget):

	syntaxChanged = pyqtSignal(list)

	def exportSettings(self):

		style = []
		if self.bold: style.append("bold")
		if self.italic: style.append("italic")
		flatstyle = ' '.join(style)

		gcode = [ f"{self.color}",flatstyle]

		return gcode

	def checkBold(self,state):
		if state==Qt.Checked:
			self.bold = True
			self.setBold.setCheckState(Qt.Checked)
		else:
			self.bold = False
			self.setBold.setCheckState(Qt.Unchecked)

		self.syntaxChanged.emit([self.name,self.exportSettings()])

	def checkItalic(self,state):
		if state==Qt.Checked:
			self.italic = True
			self.setItalic.setCheckState(Qt.Checked)
		else:
			self.italic = False
			self.setItalic.setCheckState(Qt.Unchecked)

		self.syntaxChanged.emit([self.name,self.exportSettings()])

	def buttonColor(self):

		self.newcolor = QColorDialog.getColor(QColor(self.color))

		if self.newcolor.isValid():
			self.ncolor = self.newcolor.name()
			self.color = self.ncolor

			self.setColor.setStyleSheet(f'background-color: {self.color};')

			self.syntaxChanged.emit([self.name,self.exportSettings()])


	def __init__(self,name,description,color,style,parent=None):
		super(SyntaxColor,self).__init__(parent)

		self.name = name
		self.description = description
		self.color = color
		self.style = style
		self.parent = parent

		self.bold = False
		self.italic = False

		if "bold" in self.style: self.bold = True
		if "italic" in self.style: self.italic = True

		self.descriptionLabel = QLabel(self.description)

		self.setColor = QPushButton("")
		self.setColor.clicked.connect(self.buttonColor)
		self.setColor.setToolTip("Set color")
		if self.parent.parent.dark_mode:
			buttonStyleSheet = f"""
				QPushButton {{ 
					background-color: {self.color};
				}}
				QToolTip {{
					background-color: black;
					color: white;
				}}
			"""
		else:
			buttonStyleSheet = f"""
				QPushButton {{ 
					background-color: {self.color};
				}}
				QToolTip {{
					background-color: white;
					color: black;
				}}
			"""
		self.setColor.setStyleSheet(buttonStyleSheet)
		fm = QFontMetrics(self.font())
		fheight = fm.height()
		self.setColor.setFixedSize(fheight+STYLE_COLOR_BUTTON_ADDON_SIZE,fheight+STYLE_COLOR_BUTTON_ADDON_SIZE)

		self.setBold = QCheckBox("",self)
		self.setBold.setIcon(QIcon(BOLD_ICON))
		self.setBold.setToolTip("Bold")
		self.setBold.stateChanged.connect(self.checkBold)
		if self.bold:
			self.setBold.setCheckState(Qt.Checked)
		else:
			self.setBold.setCheckState(Qt.Unchecked)

		self.setItalic = QCheckBox("",self)
		self.setItalic.setIcon(QIcon(ITALIC_ICON))
		self.setItalic.setToolTip("Italic")
		self.setItalic.stateChanged.connect(self.checkItalic)
		if self.italic:
			self.setItalic.setCheckState(Qt.Checked)
		else:
			self.setItalic.setCheckState(Qt.Unchecked)

		controlsLayout = QHBoxLayout()
		controlsLayout.setSpacing(0)
		controlsLayout.addWidget(self.setColor)
		controlsLayout.addWidget(QLabel(' '))
		controlsLayout.addWidget(self.setBold)
		controlsLayout.addWidget(self.setItalic)
		controlsLayout.setAlignment(Qt.AlignLeft)

		mainLayout = QVBoxLayout()
		mainLayout.addWidget(self.descriptionLabel)
		mainLayout.addLayout(controlsLayout)

		self.setLayout(mainLayout)

class SyntaxTextColor(QWidget):

	syntaxChanged = pyqtSignal(list)

	def exportSettings(self):

		return self.color

	def buttonColor(self):

		self.newcolor = QColorDialog.getColor(QColor(self.color))

		if self.newcolor.isValid():
			self.ncolor = self.newcolor.name()
			self.color = self.ncolor

			self.setColor.setStyleSheet(f'background-color: {self.color};')

			self.syntaxChanged.emit([self.name,self.exportSettings()])

	def applyColor(self,color):

		self.color = color

		self.setColor.setStyleSheet(f'background-color: {self.color};')


	def __init__(self,name,description,color,parent=None):
		super(SyntaxTextColor,self).__init__(parent)

		self.name = name
		self.description = description
		self.color = color
		self.parent = parent

		self.descriptionLabel = QLabel(self.description)

		self.setColor = QPushButton("")
		self.setColor.clicked.connect(self.buttonColor)
		self.setColor.setToolTip("Set color")
		if self.parent.parent.dark_mode:
			buttonStyleSheet = f"""
				QPushButton {{ 
					background-color: {self.color};
				}}
				QToolTip {{
					background-color: black;
					color: white;
				}}
			"""
		else:
			buttonStyleSheet = f"""
				QPushButton {{ 
					background-color: {self.color};
				}}
				QToolTip {{
					background-color: white;
					color: black;
				}}
			"""
		self.setColor.setStyleSheet(buttonStyleSheet)
		fm = QFontMetrics(self.font())
		fheight = fm.height()
		self.setColor.setFixedSize(fheight+STYLE_COLOR_BUTTON_ADDON_SIZE,fheight+STYLE_COLOR_BUTTON_ADDON_SIZE)

		controlsLayout = QHBoxLayout()
		controlsLayout.addWidget(self.descriptionLabel)
		controlsLayout.addWidget(self.setColor)
		controlsLayout.setAlignment(Qt.AlignLeft)

		self.setLayout(controlsLayout)

class MiniStyler(QWidget):

	qssChanged = pyqtSignal(list)

	def exportQss(self):
		gcode = f'color: {self.color};'
		if self.bold: gcode = gcode + ' font-weight: bold;'
		if self.italic: gcode = gcode + ' font-style: italic;'
		if self.underline: gcode = gcode + ' text-decoration: underline;'

		return gcode

	def parseQss(self):
		for line in self.qss.split(";"):
			e = line.split(':')
			if len(e)==2:
				key = e[0].strip()
				value = e[1].strip()

				if key.casefold()=='color':
					self.color = value

				if key.casefold()=='font-style':
					if value.casefold()=='italic':
						self.italic = True

				if key.casefold()=='font-weight':
					if value.casefold()=='bold':
						self.bold = True

	def checkBold(self,state):
		if state==Qt.Checked:
			self.bold = True
			self.setBold.setCheckState(Qt.Checked)
		else:
			self.bold = False
			self.setBold.setCheckState(Qt.Unchecked)

		self.qssChanged.emit([self.name,self.exportQss()])

	def checkItalic(self,state):
		if state==Qt.Checked:
			self.italic = True
			self.setItalic.setCheckState(Qt.Checked)
		else:
			self.italic = False
			self.setItalic.setCheckState(Qt.Unchecked)

		self.qssChanged.emit([self.name,self.exportQss()])

	def buttonColor(self):

		self.newcolor = QColorDialog.getColor(QColor(self.color))

		if self.newcolor.isValid():
			self.ncolor = self.newcolor.name()
			self.color = self.ncolor

			self.setColor.setStyleSheet(f'background-color: {self.color};')

			self.qssChanged.emit([self.name,self.exportQss()])

	def setQss(self,newstyle):
		self.qss = newstyle
		self.italic = False
		self.bold = False

		self.parseQss()

		self.setColor.setStyleSheet(f'background-color: {self.color};')

		if self.bold:
			self.setBold.setCheckState(Qt.Checked)
		else:
			self.setBold.setCheckState(Qt.Unchecked)

		if self.italic:
			self.setItalic.setCheckState(Qt.Checked)
		else:
			self.setItalic.setCheckState(Qt.Unchecked)


	def __init__(self,name,description,qss,underline=False,parent=None):
		super(MiniStyler,self).__init__(parent)

		self.name = name
		self.description = description
		self.qss = qss
		self.default = qss
		self.underline = underline
		self.parent = parent

		self.color = None
		self.bold = False
		self.italic = False

		self.parseQss()

		self.descriptionLabel = QLabel(self.description)

		self.setColor = QPushButton("")
		self.setColor.clicked.connect(self.buttonColor)
		self.setColor.setToolTip("Set color")
		if self.parent.parent.dark_mode:
			buttonStyleSheet = f"""
				QPushButton {{ 
					background-color: {self.color};
				}}
				QToolTip {{
					background-color: black;
					color: white;
				}}
			"""
		else:
			buttonStyleSheet = f"""
				QPushButton {{ 
					background-color: {self.color};
				}}
				QToolTip {{
					background-color: white;
					color: black;
				}}
			"""
		self.setColor.setStyleSheet(buttonStyleSheet)
		fm = QFontMetrics(self.font())
		fheight = fm.height()
		self.setColor.setFixedSize(fheight+STYLE_COLOR_BUTTON_ADDON_SIZE,fheight+STYLE_COLOR_BUTTON_ADDON_SIZE)

		self.setBold = QCheckBox("",self)
		self.setBold.setIcon(QIcon(BOLD_ICON))
		self.setBold.setToolTip("Bold")
		self.setBold.stateChanged.connect(self.checkBold)
		if self.bold:
			self.setBold.setCheckState(Qt.Checked)
		else:
			self.setBold.setCheckState(Qt.Unchecked)

		self.setItalic = QCheckBox("",self)
		self.setItalic.setIcon(QIcon(ITALIC_ICON))
		self.setItalic.setToolTip("Italic")
		self.setItalic.stateChanged.connect(self.checkItalic)
		if self.italic:
			self.setItalic.setCheckState(Qt.Checked)
		else:
			self.setItalic.setCheckState(Qt.Unchecked)

		controlsLayout = QHBoxLayout()
		controlsLayout.addWidget(self.descriptionLabel)
		controlsLayout.addWidget(QLabel(' '))
		controlsLayout.addWidget(self.setColor)
		controlsLayout.addWidget(self.setBold)
		controlsLayout.addWidget(self.setItalic)
		controlsLayout.setAlignment(Qt.AlignLeft)
		controlsLayout.setContentsMargins(0,0,0,0)


		self.setLayout(controlsLayout)

class PlainIconTextAction(QWidgetAction):
	def __init__(self, icon, text, parent=None):
		super().__init__(parent)
		
		widget = QWidget()
		layout = QHBoxLayout()
		layout.setContentsMargins(2, 2, 2, 2)

		font_metrics = QFontMetrics(self.font())
		icon_size = font_metrics.height()
		
		icon_label = QLabel()
		icon_label.setPixmap(icon.pixmap(icon_size, icon_size))
		layout.addWidget(icon_label)
		
		data_label = QLabel()
		data_label.setText("<small>&nbsp;</small>"+text+"&nbsp;")
		layout.addWidget(data_label)

		layout.addStretch()
		
		widget.setLayout(layout)
		self.setDefaultWidget(widget)

class MenuLabel(QLabel):
	clicked=pyqtSignal()

	def __init__(self, parent=None):
		QLabel.__init__(self, parent)
		self.installEventFilter(self)

	def mousePressEvent(self, ev):
		self.clicked.emit()

	def eventFilter(self, object, event):
		if event.type() == QEvent.Enter:
			col = self.palette().highlight().color().name()
			highlight = QColor(col).name()

			col = self.palette().highlightedText().color().name()
			highlight_text = QColor(col).name()
			
			self.setStyleSheet(f"background-color: {highlight}; color: {highlight_text};")
			return True
		elif event.type() == QEvent.Leave:
			self.setStyleSheet('')
			return True
		return False

class StrictViewportFilter(QObject):
	def __init__(self, editor_widget, parent=None):
		super().__init__(parent)
		self.editor = editor_widget
		self._mouse_press_pos = QPoint()
		self._tracking_interaction = False

	def eventFilter(self, watched: QObject, event: QEvent) -> bool:
		if event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
			self._mouse_press_pos = event.pos()
			self._tracking_interaction = True
			return False
		
		elif event.type() == QEvent.MouseButtonRelease:
			self._tracking_interaction = False
			return False

		elif event.type() == QEvent.MouseMove and self._tracking_interaction:
			mouse_event = event
			delta = mouse_event.pos() - self._mouse_press_pos
			distance = delta.manhattanLength()
			
			if distance >= QApplication.startDragDistance():
				if abs(delta.y()) > abs(delta.x()):
					self._tracking_interaction = False 
					return True
		return False

class LogViewer(QTextEdit):
	def __init__(self):
		super().__init__()
		self.url_pattern = re.compile(
			r"((?:https?://|www\.)"
			r"(?:[^\s<>'\"&]|&(?!gt;|quot;))+" 
			r"(?=[/]?\s|[/]?>|&gt;|&quot;|[\"']|$))", 
			re.IGNORECASE
		)
		self.trailing_punct = set('.,:;!?\'")}]')
		self.setMouseTracking(True)
		self._hovered_url_range = None

		# Force black text/white background on the log viewer
		palette = QPalette()
		palette.setColor(QPalette.Text, QColor(LOG_VIEWER_TEXT_COLOR))
		palette.setColor(QPalette.Base, QColor(LOG_VIEWER_TEXT_BACKGROUND))
		self.setPalette(palette)
	
	def _clean_url(self, url):
		while url and url[-1] in self.trailing_punct:
			url = url[:-1]
		return url
	
	def mouseMoveEvent(self, event):
		cursor = self.cursorForPosition(event.pos())
		block = cursor.block()
		text = block.text()
		pos_in_block = cursor.positionInBlock()

		hovered = None
		for match in self.url_pattern.finditer(text):
			clean_url = self._clean_url(match.group())
			clean_end = match.start() + len(clean_url)
			if match.start() <= pos_in_block <= clean_end:
				hovered = (block.position() + match.start(), len(clean_url))
				break

		if hovered == self._hovered_url_range:
			if hovered:
				self.viewport().setCursor(QCursor(Qt.PointingHandCursor))
			else:
				self.viewport().setCursor(QCursor(Qt.ArrowCursor))
			super().mouseMoveEvent(event)
			return

		underline_fmt = QTextCharFormat()
		underline_fmt.setFontUnderline(True)
		underline_fmt.setFontWeight(QFont.Bold)
		underline_fmt.setForeground(self.palette().color(self.foregroundRole()))

		clear_fmt = QTextCharFormat()
		clear_fmt.setFontUnderline(False)
		clear_fmt.setForeground(self.palette().color(self.foregroundRole()))

		doc_cursor = self.textCursor()
		doc_cursor.beginEditBlock()
		try:
			if self._hovered_url_range:
				start, length = self._hovered_url_range
				doc_cursor.setPosition(start)
				doc_cursor.setPosition(start + length, QTextCursor.KeepAnchor)
				doc_cursor.setCharFormat(clear_fmt)

			if hovered:
				start, length = hovered
				doc_cursor.setPosition(start)
				doc_cursor.setPosition(start + length, QTextCursor.KeepAnchor)
				doc_cursor.setCharFormat(underline_fmt)
		finally:
			doc_cursor.endEditBlock()

		self._hovered_url_range = hovered

		if hovered:
			self.viewport().setCursor(QCursor(Qt.PointingHandCursor))
		else:
			self.viewport().setCursor(QCursor(Qt.ArrowCursor))

		super().mouseMoveEvent(event)

	def mousePressEvent(self, event):
		cursor = self.cursorForPosition(event.pos())
		text = cursor.block().text()
		pos_in_block = cursor.positionInBlock()
		
		for match in self.url_pattern.finditer(text):
			clean_url = self._clean_url(match.group())
			clean_end = match.start() + len(clean_url)
			if match.start() <= pos_in_block <= clean_end:
				url = clean_url
				if not url.startswith('https'):
					url = 'https://' + url
				QDesktopServices.openUrl(QUrl(url))
				return
		
		super().mousePressEvent(event)

class LineNumberArea(QWidget):
	def __init__(self, editor):
		super().__init__(editor)
		self.editor = editor
	
	def sizeHint(self):
		return QSize(self.editor.lineNumberAreaWidth(), 0)
	
	def paintEvent(self, event):
		self.editor.lineNumberAreaPaintEvent(event)

class CodeEditor(QTextEdit):
	def __init__(self,highlight_line=True):
		super().__init__()
		self.highlight_line = highlight_line
		self.lineNumberArea = LineNumberArea(self)
		self.setAcceptRichText(False)

		self.background = self.palette().color(QPalette.Window).name()
		self.foreground = self.palette().color(QPalette.WindowText).name()

		self.document().blockCountChanged.connect(self.updateLineNumberAreaWidth)
		self.verticalScrollBar().valueChanged.connect(self.updateLineNumberArea)
		self.document().contentsChanged.connect(self.updateLineNumberArea)
		self.cursorPositionChanged.connect(self.highlight_current_line)
		self.updateLineNumberAreaWidth(0)

		self.line_highlight_color = self.get_line_highlight_color()
		if not self.highlight_line: self.line_highlight_color = self.get_background_color()

		self.highlight_current_line()

	def setHighlightLine(self,set_value):
		self.highlight_line = set_value
		self.highlight_current_line(True)
		
	def lineNumberAreaWidth(self):
		digits = len(str(self.document().blockCount()))
		return 3 + self.fontMetrics().horizontalAdvance('9') * digits
	
	def updateLineNumberAreaWidth(self, _):
		self.setViewportMargins(self.lineNumberAreaWidth(), 0, 0, 0)
	
	def updateLineNumberArea(self, _=None):
		self.lineNumberArea.update()
	
	def resizeEvent(self, event):
		super().resizeEvent(event)
		cr = self.contentsRect()
		self.lineNumberArea.setGeometry(QRect(cr.left(), cr.top(), self.lineNumberAreaWidth(), cr.height()))
	
	def lineNumberAreaPaintEvent(self, event):
		painter = QPainter(self.lineNumberArea)
		painter.fillRect(event.rect(), QColor(self.background))
		
		doc = self.document()
		block = doc.firstBlock()
		blockNumber = 0
		
		fontMetrics = self.fontMetrics()
		
		while block.isValid():
			cursor = self.textCursor()
			cursor.setPosition(block.position())
			blockRect = self.cursorRect(cursor)
			
			top = blockRect.top()
			height = blockRect.height()
			
			if top + height > event.rect().top() and top <= event.rect().bottom():
				number = str(blockNumber + 1)
				painter.setPen(QColor(self.foreground))
				painter.drawText(0, top, self.lineNumberAreaWidth() - 3, height,
							   Qt.AlignRight, number)
			
			block = block.next()
			blockNumber += 1

	def get_line_highlight_color(self):
		# Get the background color as set by stylesheet
		stylesheet = self.styleSheet()
		match = re.search(r'background-color\s*:\s*([^;]+);', stylesheet)
		if match:
			fcolor = match.group(1)
		else:
			fcolor = self.palette().color(QPalette.Base).name()

		# Determine if the stylesheet background color is
		# darker or lighter; if lighter, slightly darken the
		# color, and if darker, lighten the color
		if QColor(fcolor).lightness() > 127:
			fcolor = QColor(fcolor).darker(105)
		else:
			if QColor(fcolor).lightness() < 30:
				fcolor = QColor("#404040")
			else:
				fcolor = QColor(fcolor).lighter(125)

		return fcolor

	def get_background_color(self):
		# Get the background color as set by stylesheet
		stylesheet = self.styleSheet()
		match = re.search(r'background-color\s*:\s*([^;]+);', stylesheet)
		if match:
			fcolor = match.group(1)
		else:
			fcolor = self.palette().color(QPalette.Base).name()

		return QColor(fcolor)

	def highlight_current_line(self,refresh=False):

		if refresh: self.line_highlight_color = self.get_line_highlight_color()

		if not self.highlight_line: self.line_highlight_color = self.get_background_color()

		extra_selections = []
		selection = QTextEdit.ExtraSelection()
		selection.format.setBackground(self.line_highlight_color)
		selection.format.setProperty(QTextFormat.FullWidthSelection, True)
		selection.cursor = self.textCursor()
		selection.cursor.clearSelection()
		extra_selections.append(selection)
		self.setExtraSelections(extra_selections)

class QNoSpaceLineEdit(QLineEdit):
	def __init__(self, *args):
		QLineEdit.__init__(self, *args)

	# Prevent spaces from being entered
	def keyPressEvent(self,event):
		if event.key() == Qt.Key_Space:
			return
		else:
			return super().keyPressEvent(event)

class QNickEdit(QLineEdit):
	def __init__(self, parent=None):
		super().__init__(parent)

		# Block forbidden characters from nicknames,
		# including nicknames that start with numbers
		pattern = r"^[a-zA-Z\[\\\]^_\{\|\}][a-zA-Z0-9\[\\\]^_\{\|\}\-]*$"
		
		self.validator = QRegExpValidator(QRegExp(pattern), self)
		self.setValidator(self.validator)

class QChannelEdit(QLineEdit):
	def __init__(self, parent=None):
		super().__init__(parent)

		# Block forbidden characters and control codes
		# from being entered as channel names
		regex = QRegularExpression(r"^[&#+!][^\p{Cc}\x2c\s]*$")
		regex.setPatternOptions(QRegularExpression.UseUnicodePropertiesOption)
		
		self.validator = QRegularExpressionValidator(regex)
		self.setValidator(self.validator)

class QRealnameEdit(QLineEdit):
	def __init__(self, parent=None):
		super().__init__(parent)

		# Block control codes from being entered
		regex = QRegularExpression(r"^[\P{Cc}]*$")
		regex.setPatternOptions(QRegularExpression.UseUnicodePropertiesOption)
		
		self.validator = QRegularExpressionValidator(regex)
		self.setValidator(self.validator)

class QErrNickEdit(QLineEdit):
	def __init__(self, parent=None):
		super().__init__(parent)

		# Set maximum length to the max errorneous nickname length minus 1
		self.setMaxLength(MAXIMUM_ERRONEOUS_NICKNAME_LENGTH-1)

		# Block forbidden characters from nicknames,
		# including nicknames that start with numbers
		pattern = r"^[a-zA-Z\[\\\]^_\{\|\}][a-zA-Z0-9\[\\\]^_\{\|\}\-]*$"
		
		self.validator = QRegExpValidator(QRegExp(pattern), self)
		self.setValidator(self.validator)

class QNumberEdit(QLineEdit):
	def __init__(self, parent=None):
		super().__init__(parent)

		# Block anything that isn't a number from being entered
		pattern = r"^[0-9]+$"
		self.validator = QRegExpValidator(QRegExp(pattern), self)
		self.setValidator(self.validator)

class QVersionEdit(QLineEdit):
	def __init__(self, parent=None):
		super().__init__(parent)

		# Allow only digits, hyphens, and periods
		pattern = r"^[0-9.-]*$"
		self.validator = QRegExpValidator(QRegExp(pattern), self)
		self.setValidator(self.validator)

class ClassNameValidator(QValidator):
	def validate(self, text, position):
		if not text:
			return (QValidator.Intermediate, text, position)

		if text.isidentifier() and not keyword.iskeyword(text):
			return (QValidator.Acceptable, text, position)

		return (QValidator.Invalid, text, position)

class QClassnameEdit(QLineEdit):
	def __init__(self, parent=None):
		super().__init__(parent)

		# Only allow input that would be a valid Python class name
		self.setValidator(ClassNameValidator(self))

class ScrollableMenuStyle(QProxyStyle):
	def styleHint(self, hint, option=None, widget=None, returnData=None):
		if hint == QStyle.SH_Menu_Scrollable:
			return True
		return super().styleHint(hint, option, widget, returnData)

class SmallButton(QPushButton):
	def sizeHint(self):
		size = super().sizeHint()
		size.setHeight(size.height() - 5)
		return size

class StylerButton(QPushButton):
	def sizeHint(self):
		size = super().sizeHint()
		size.setHeight(size.height() - 2)
		return size

class NoScrollTextBrowser(QTextBrowser):
	def wheelEvent(self, event):
		event.ignore()
	
	def keyPressEvent(self, event):
		if event.key() in (Qt.Key_Up, Qt.Key_Down, Qt.Key_PageUp, Qt.Key_PageDown):
			event.ignore()
		else:
			super().keyPressEvent(event)

class UptimeHeartbeat(QThread):
	beat = pyqtSignal()

	def __init__(self,parent=None):
		super(UptimeHeartbeat, self).__init__(parent)
		self.threadactive = True

	def run(self):
		while self.threadactive:
			time.sleep(1)
			self.beat.emit()
			
	def stop(self):
		self.threadactive = False
		self.wait()

class MenuLabel(QLabel):
	clicked=pyqtSignal()

	def __init__(self, parent=None):
		QLabel.__init__(self, parent)
		self.installEventFilter(self)

	def mousePressEvent(self, ev):
		self.clicked.emit()

	def eventFilter(self, object, event):
		if event.type() == QEvent.Enter:
			col = self.palette().highlight().color().name()
			highlight = QColor(col).name()

			col = self.palette().highlightedText().color().name()
			highlight_text = QColor(col).name()
			
			self.setStyleSheet(f"background-color: {highlight}; color: {highlight_text};")
			return True
		elif event.type() == QEvent.Leave:
			self.setStyleSheet('')
			return True
		return False

class DisabledMenuLabel(QLabel):
	clicked=pyqtSignal()

	def __init__(self, parent=None):
		QLabel.__init__(self, parent)
		self.installEventFilter(self)

	def mousePressEvent(self, ev):
		self.clicked.emit()

	def eventFilter(self, object, event):
		
		return False

# |===========|     
# | FUNCTIONS |
# |===========|

# |--------------------------------|
# | Custom widget helper functions |
# |--------------------------------|

# |~~~~~~~~~~~~~~~~~~~~~~|
# | Channel status icons |
# |~~~~~~~~~~~~~~~~~~~~~~|

def pixmapToImg(pixmap):
	buffer = QBuffer()
	buffer.open(QIODevice.WriteOnly)
	pixmap.save(buffer, "PNG")
	return "data:image/png;base64," + base64.b64encode(buffer.data()).decode("ascii")

def white_text_is_readable(color):
	def linearize(channel):
		channel /= 255.0
		if channel <= 0.04045:
			return channel / 12.92
		return ((channel + 0.055) / 1.055) ** 2.4

	r, g, b, _ = color.getRgb()

	luminance = (
		0.2126 * linearize(r)
		+ 0.7152 * linearize(g)
		+ 0.0722 * linearize(b)
	)

	contrast_ratio = 1.05 / (luminance + 0.05)
	return contrast_ratio >= 3.0

def colorBotPixmapMenu(color, size=CUSTOM_MENU_ICON_SIZE):
	pixmap = QPixmap(size, size)
	pixmap.fill(Qt.transparent)

	painter = QPainter(pixmap)
	painter.setRenderHint(QPainter.Antialiasing)

	margin = size // 16

	base_color = QColor(color)
	highlight_color = base_color.lighter(140)
	shadow_color = base_color.darker(140)

	gradient = QLinearGradient(0, 0, 32, 32)
	gradient.setColorAt(0.0, highlight_color)
	gradient.setColorAt(0.5, base_color)
	gradient.setColorAt(1.0, shadow_color)

	painter.setBrush(QBrush(gradient))
	painter.setPen(Qt.NoPen)
	painter.drawEllipse(margin, margin, size - 2 * margin, size - 2 * margin)

	font = QFont()
	font.setBold(True)
	font.setPixelSize(max(1, int(size * 0.625)))
	painter.setFont(font)

	if white_text_is_readable(base_color):
		letter_color = BOT_ID_COLOR_LIGHT
	else:
		letter_color = BOT_ID_COLOR_DARK

	painter.setPen(QColor(letter_color))

	metrics = QFontMetricsF(font)
	ink_bounds = metrics.tightBoundingRect("B")

	x = (size - ink_bounds.width()) / 2 - ink_bounds.x()
	baseline_y = size / 2 - ink_bounds.center().y() - size * 0.04

	painter.drawText(QPointF(x, baseline_y), "B")

	painter.end()
	return pixmap

def colorPixmapMenu(color,size=CUSTOM_MENU_ICON_SIZE):
	pixmap = QPixmap(size, size)
	pixmap.fill(Qt.transparent)

	painter = QPainter(pixmap)
	painter.setRenderHint(QPainter.Antialiasing)

	base_color = QColor(color)
	highlight_color = base_color.lighter(140) 
	shadow_color = base_color.darker(140)

	gradient = QLinearGradient(0, 0, 32, 32)
	gradient.setColorAt(0.0, highlight_color) # Top-left
	gradient.setColorAt(0.5, base_color)      # Middle
	gradient.setColorAt(1.0, shadow_color)    # Bottom-right

	painter.setBrush(QBrush(gradient))
	painter.setPen(Qt.NoPen)

	margin = size // 16
	painter.drawEllipse(margin, margin, size - 2 * margin, size - 2 * margin)
	painter.end()

	return pixmap

def nocolorIcon():
	pixmap = QPixmap(32, 32)
	pixmap.fill(Qt.transparent)

	return QIcon(pixmap)

def nocolorPixmap():
	pixmap = QPixmap(32, 32)
	pixmap.fill(Qt.transparent)

	return pixmap

def nocolorLightBotIcon():

	size = 32
	pixmap = QPixmap(size, size)
	pixmap.fill(Qt.transparent)

	painter = QPainter(pixmap)
	painter.setRenderHint(QPainter.Antialiasing)

	# Centered white B
	painter.setPen(QColor(BOT_ID_COLOR_LIGHT))
	font = QFont()
	font.setBold(True)
	font.setPixelSize(20)
	painter.setFont(font)
	painter.drawText(pixmap.rect(), Qt.AlignCenter, "B")

	painter.end()

	return QIcon(pixmap)

def nocolorDarkBotIcon():

	size = 32
	pixmap = QPixmap(size, size)
	pixmap.fill(Qt.transparent)

	painter = QPainter(pixmap)
	painter.setRenderHint(QPainter.Antialiasing)

	# Centered black B
	painter.setPen(QColor(BOT_ID_COLOR_DARK))
	font = QFont()
	font.setBold(True)
	font.setPixelSize(20)
	painter.setFont(font)
	painter.drawText(pixmap.rect(), Qt.AlignCenter, "B")

	painter.end()

	return QIcon(pixmap)

def colorBotPixmap(color):

	pixmap = QPixmap(32, 32)
	pixmap.fill(Qt.transparent)

	painter = QPainter(pixmap)
	painter.setRenderHint(QPainter.Antialiasing)

	base_color = QColor(color)
	highlight_color = base_color.lighter(140) 
	shadow_color = base_color.darker(140)

	gradient = QLinearGradient(0, 0, 32, 32)
	gradient.setColorAt(0.0, highlight_color) # Top-left
	gradient.setColorAt(0.5, base_color)      # Middle
	gradient.setColorAt(1.0, shadow_color)    # Bottom-right

	painter.setBrush(QBrush(gradient))
	painter.setPen(Qt.NoPen)
	
	painter.drawEllipse(2, 2, 28, 28)

	if white_text_is_readable(base_color):
		letter_color = BOT_ID_COLOR_LIGHT
	else:
		letter_color = BOT_ID_COLOR_DARK

	painter.setPen(QColor(letter_color))
	font = QFont()
	font.setBold(True)
	font.setPixelSize(20)
	painter.setFont(font)
	painter.drawText(pixmap.rect(), Qt.AlignCenter, "B")

	painter.end()

	return pixmap

def colorBotIcon(color):

	pixmap = QPixmap(32, 32)
	pixmap.fill(Qt.transparent)

	painter = QPainter(pixmap)
	painter.setRenderHint(QPainter.Antialiasing)

	base_color = QColor(color)
	
	highlight_color = base_color.lighter(140) 
	shadow_color = base_color.darker(140)

	gradient = QLinearGradient(0, 0, 32, 32)
	gradient.setColorAt(0.0, highlight_color) # Top-left
	gradient.setColorAt(0.5, base_color)      # Middle
	gradient.setColorAt(1.0, shadow_color)    # Bottom-right

	painter.setBrush(QBrush(gradient))
	painter.setPen(Qt.NoPen)
	
	painter.drawEllipse(2, 2, 28, 28)

	if white_text_is_readable(base_color):
		letter_color = BOT_ID_COLOR_LIGHT
	else:
		letter_color = BOT_ID_COLOR_DARK

	painter.setPen(QColor(letter_color))
	font = QFont()
	font.setBold(True)
	font.setPixelSize(20)
	painter.setFont(font)
	painter.drawText(pixmap.rect(), Qt.AlignCenter, "B")

	painter.end()

	return QIcon(pixmap)

def colorIcon(color):
	pixmap = QPixmap(32, 32)
	pixmap.fill(Qt.transparent)

	painter = QPainter(pixmap)
	painter.setRenderHint(QPainter.Antialiasing)

	base_color = QColor(color)
	
	highlight_color = base_color.lighter(140) 
	shadow_color = base_color.darker(140)

	gradient = QLinearGradient(0, 0, 32, 32)
	gradient.setColorAt(0.0, highlight_color) # Top-left
	gradient.setColorAt(0.5, base_color)      # Middle
	gradient.setColorAt(1.0, shadow_color)    # Bottom-right

	painter.setBrush(QBrush(gradient))
	painter.setPen(Qt.NoPen)
	
	painter.drawEllipse(2, 2, 28, 28)
	painter.end()

	return QIcon(pixmap)

def colorSquareIcon(color):
	pixmap = QPixmap(32, 32)
	pixmap.fill(Qt.transparent)

	painter = QPainter(pixmap)
	painter.setRenderHint(QPainter.Antialiasing)
	painter.setBrush(QColor(color))
	painter.setPen(Qt.NoPen)
	painter.drawRect(2, 2, 28, 28)
	painter.end()

	return QIcon(pixmap)

def colorPixmap(color):
	pixmap = QPixmap(32, 32)
	pixmap.fill(Qt.transparent)

	painter = QPainter(pixmap)
	painter.setRenderHint(QPainter.Antialiasing)

	base_color = QColor(color)
	
	highlight_color = base_color.lighter(140) 
	shadow_color = base_color.darker(140)

	gradient = QLinearGradient(0, 0, 32, 32)
	gradient.setColorAt(0.0, highlight_color) # Top-left
	gradient.setColorAt(0.5, base_color)      # Middle
	gradient.setColorAt(1.0, shadow_color)    # Bottom-right

	painter.setBrush(QBrush(gradient))
	painter.setPen(Qt.NoPen)
	
	painter.drawEllipse(2, 2, 28, 28)
	painter.end()

	return pixmap

class UserlistStatusSymbolDelegate(QStyledItemDelegate):
	def __init__(self, colors, parent=None):
		super().__init__(parent)
		self.colors = colors

	def paint(self, painter, option, index):
		text = str(index.data(Qt.DisplayRole) or "")
		symbol = next(
			(candidate for candidate in self.colors if text.startswith(candidate)),
			None,
		)

		widget = option.widget
		style = widget.style() if widget is not None else QApplication.style()

		bg_option = QStyleOptionViewItem(option)
		bg_option.text = ""
		style.drawControl(
			QStyle.CE_ItemViewItem,
			bg_option,
			painter,
			widget,
		)

		text_rect = style.subElementRect(
			QStyle.SE_ItemViewItemText,
			option,
			widget,
		)

		if option.state & QStyle.State_Selected:
			normal_color = option.palette.color(QPalette.HighlightedText)
		else:
			foreground = index.data(Qt.ForegroundRole)
			if foreground is not None and foreground.style() != Qt.NoBrush:
				normal_color = foreground.color()
			else:
				normal_color = option.palette.color(QPalette.Text)

		painter.save()
		try:
			painter.setFont(option.font)

			if symbol:
				painter.setPen(self.colors[symbol])
				painter.drawText(
					text_rect,
					Qt.AlignVCenter | Qt.AlignLeft,
					symbol,
				)

				symbol_width = QFontMetrics(option.font).horizontalAdvance(symbol)
				rest_rect = text_rect.adjusted(symbol_width, 0, 0, 0)
				painter.setPen(normal_color)
				painter.drawText(
					rest_rect,
					Qt.AlignVCenter | Qt.AlignLeft,
					text[len(symbol):],
				)
			else:
				painter.setPen(normal_color)
				painter.drawText(
					text_rect,
					Qt.AlignVCenter | Qt.AlignLeft,
					text,
				)
		finally:
			painter.restore()

# |~~~~~~~~~~~~~~~~~~~|
# | All other widgets |
# |~~~~~~~~~~~~~~~~~~~|

def textSeparatorLabel(obj,text):

	return QLabel( TEXT_SEPARATOR.replace(WIDGET_TEXT_TEMPLATE_TAG,text.upper()) )

def textSeparator(obj,text):

	text = text.upper()
		
	tsLabel = QLabel( TEXT_SEPARATOR.replace(WIDGET_TEXT_TEMPLATE_TAG,text) )
	tsAction = QWidgetAction(obj)
	tsAction.setDefaultWidget(tsLabel)

	return tsAction

def pluginItem(name,d1,d2,icon=None,icon_size=None):
	if icon!=None:
		pi = QLabel(pluginItemHtmlIcon(name,d1,d2,icon,icon_size))
	else:
		pi = QLabel(pluginItemHtml(name,d1,d2))
	pi.setOpenExternalLinks(True)
	l = QHBoxLayout()
	l.addWidget(pi)
	l.setContentsMargins(0,0,0,0)
	l.setSizeConstraint(QLayout.SetFixedSize)

	w = QWidget()
	w.setLayout(l)

	return w

def hotkeyItem(name,d1):
	pi = QLabel(hotkeyItemHtml(name,d1))
	pi.setOpenExternalLinks(True)
	l = QHBoxLayout()
	l.addWidget(pi)
	l.setContentsMargins(0,0,0,0)
	l.setSizeConstraint(QLayout.SetFixedSize)

	w = QWidget()
	w.setLayout(l)

	return w

def ignoreItem(name):
	pi = QLabel(ignoreItemHtml(name))
	l = QHBoxLayout()
	l.addWidget(pi)
	l.setContentsMargins(0,0,0,0)
	l.setSizeConstraint(QLayout.SetFixedSize)

	w = QWidget()
	w.setLayout(l)

	return w

def plainTextAction(self,text):
		
	tsLabel = QLabel( PLAIN_TEXT_ACTION.replace(WIDGET_TEXT_TEMPLATE_TAG,text) )
	tsLabel.setOpenExternalLinks(True)
	tsAction = QWidgetAction(self)
	tsAction.setDefaultWidget(tsLabel)

	return tsAction

def plainTextClickable(self,text,func):
	tsLabel = MenuLabel( PLAIN_TEXT_ACTION.replace(WIDGET_TEXT_TEMPLATE_TAG,text) )
	tsAction = QWidgetAction(self)
	tsAction.setDefaultWidget(tsLabel)
	tsLabel.clicked.connect(func)

	return tsAction

def noSpacePlainTextAction(self,text):
		
	tsLabel = QLabel( NO_SPACE_PLAIN_TEXT_ACTION.replace(WIDGET_TEXT_TEMPLATE_TAG,text) )
	tsAction = QWidgetAction(self)
	tsAction.setDefaultWidget(tsLabel)

	return tsAction

def BoxPlainTextAction(self,title,text):
		
	tsLabel = QLabel( NO_SPACE_PLAIN_TEXT_ACTION.replace(WIDGET_TEXT_TEMPLATE_TAG,text) )

	alayout = QHBoxLayout()
	alayout.addWidget(tsLabel)
	alayout.setContentsMargins(3,3,3,3)

	aBox = QGroupBox(title)
	aBox.setLayout(alayout)
	aBox.setAlignment(Qt.AlignCenter)

	tsAction = QWidgetAction(self)
	tsAction.setDefaultWidget(aBox)

	return tsAction

def userAndLimitDisplay(self,sets):
	settings = USER_AND_LIMIT_DISPLAY_TEMPLATE
	counter = 1
	for e in sets:
		settings=settings.replace(f"%_ENTRY{counter}_%",e)
		counter = counter + 1
	
	tsLabel = QLabel( settings )
	tsLabel.setOpenExternalLinks(True)
	tsAction = QWidgetAction(self)
	tsAction.setDefaultWidget(tsLabel)
	return tsAction

def ExtendedMenuItemShortcut(self,icon,title,description,shortcut,icon_size,func):

	erkmenuLabel = MenuLabel( menuHtmlShortcut(icon,title,description,shortcut,icon_size) )
	erkmenuAction = QWidgetAction(self)
	erkmenuAction.setDefaultWidget(erkmenuLabel)
	erkmenuLabel.clicked.connect(func)

	return erkmenuAction

def ExtendedMenuItemShortcutNoAction(self,icon,title,description,shortcut,icon_size):

	erkmenuLabel = QLabel( menuHtmlShortcut(icon,title,description,shortcut,icon_size) )
	erkmenuAction = QWidgetAction(self)
	erkmenuAction.setDefaultWidget(erkmenuLabel)

	return erkmenuAction

def ExtendedMenuItem(self,icon,title,description,icon_size,func):

	erkmenuLabel = MenuLabel( menuHtml2(icon,title,description,icon_size) )
	erkmenuAction = QWidgetAction(self)
	erkmenuAction.setDefaultWidget(erkmenuLabel)
	erkmenuLabel.clicked.connect(func)

	return erkmenuAction

def DisabledExtendedMenuItem(self,icon,title,description,icon_size,func):

	erkmenuLabel = DisabledMenuLabel( menuHtml(icon,title,description,icon_size) )
	erkmenuAction = QWidgetAction(self)
	erkmenuAction.setDefaultWidget(erkmenuLabel)
	erkmenuLabel.clicked.connect(func)

	return erkmenuAction

def ExtendedMenuItemNoAction(self,icon,title,description,icon_size):

	erkmenuLabel = QLabel( menuHtmlSpaced(icon,title,description,icon_size) )
	erkmenuLabel.setOpenExternalLinks(True)
	erkmenuAction = QWidgetAction(self)
	erkmenuAction.setDefaultWidget(erkmenuLabel)

	return erkmenuAction

def RunMenuItem(self,icon,title,description,icon_size,func):

	erkmenuLabel = MenuLabel( menuHtml(icon,title,description,icon_size) )
	erkmenuAction = QWidgetAction(self)
	erkmenuAction.setDefaultWidget(erkmenuLabel)
	erkmenuLabel.clicked.connect(func)

	return erkmenuAction

def menuHtml2(icon,text,description,icon_size):
	return f'''
<table style="width: 100%" border="0" cellspacing="2" cellpadding="0">
	  <tbody>
		<tr>
		  <td style="text-align: center; vertical-align: middle;">&nbsp;<img src="{icon}" width="{icon_size}" height="{icon_size}">&nbsp;</td>
		  <td>
			<table style="width: 100%" border="0">
			  <tbody>
				<tr>
				  <td style="font-weight: bold;"><big>{text}</big></td>
				</tr>
				<tr>
				  <td style="font-style: normal; font-weight: normal;">{description}</td>
				</tr>
			  </tbody>
			</table>
		  </td>
		</tr>
	  </tbody>
	</table>
	'''

def menuHtmlShortcut(icon,text,description,shortcut,icon_size):
	return f'''
<table style="width: 100%" border="0" cellspacing="2" cellpadding="0">
	  <tbody>
		<tr>
		  <td style="text-align: center; vertical-align: middle;">&nbsp;<img src="{icon}" width="{icon_size}" height="{icon_size}">&nbsp;</td>
		  <td>
			<table style="width: 100%" border="0">
			  <tbody>
				<tr>
				  <td style="font-weight: bold;"><big>{text}</big></td>
				</tr>
				<tr>
				  <td style="font-style: normal; font-weight: normal;">{description}</td>
				</tr>
				<tr>
				  <td style="font-style: normal; font-weight: normal;"><small><i>{shortcut}</i></small></td>
				</tr>
			  </tbody>
			</table>
		  </td>
		</tr>
	  </tbody>
	</table>
	'''

def menuHtml(icon,text,description,icon_size):
	return f'''
<table style="width: 100%" border="0" cellspacing="2" cellpadding="0">
	  <tbody>
		<tr>
		  <td style="text-align: center; vertical-align: middle;">&nbsp;<img src="{icon}" width="{icon_size}" height="{icon_size}">&nbsp;</td>
		  <td>
			<table style="width: 100%" border="0">
			  <tbody>
				<tr>
				  <td style="font-weight: bold;"><big>{text}</big></td>
				</tr>
				<tr>
				  <td style="font-style: normal; font-weight: normal;"><small>{description}</small></td>
				</tr>
			  </tbody>
			</table>
		  </td>
		</tr>
	  </tbody>
	</table>
	'''

def menuHtmlSpaced(icon,text,description,icon_size):
	return f'''
<table style="width: 100%" border="0" cellspacing="2" cellpadding="2">
	  <tbody>
		<tr>
		  <td style="text-align: center; vertical-align: middle;">&nbsp;<img src="{icon}" width="{icon_size}" height="{icon_size}"></td>
		  <td>
			<table style="width: 100%" border="0">
			  <tbody>
				<tr>
				  <td style="font-weight: bold;"><big>{text}</big></td>
				</tr>
				<tr>
				  <td style="font-style: normal; font-weight: normal;"><small>{description}&nbsp;&nbsp;</small></td>
				</tr>
			  </tbody>
			</table>
		  </td>
		</tr>
	  </tbody>
	</table>
	'''

def pluginItemHtml(text,description1,description2):
	return f'''
<table style="width: 100%" border="0" cellspacing="2" cellpadding="2">
	  <tbody>
		<tr>
		  <td>
			<table style="width: 100%" border="0">
			  <tbody>
				<tr>
				  <td style="font-weight: bold;"><big>{text}</big></td>
				</tr>
				<tr>
				  <td style="font-style: normal; font-weight: normal;"><small>{description1}</small></td>
				</tr>
				<tr>
				  <td style="font-style: normal; font-weight: normal;">{description2}</td>
				</tr>
			  </tbody>
			</table>
		  </td>
		</tr>
	  </tbody>
	</table>
	'''

def pluginItemHtmlIcon(text,description1,description2,icon,icon_size):
	return f'''
<table style="width: 100%" border="0" cellspacing="2" cellpadding="2">
	  <tbody>
		<tr>
		  <td style="text-align: center; vertical-align: middle;">&nbsp;<img src="{icon}" width="{icon_size}" height="{icon_size}"></td>
		  <td>
			<table style="width: 100%" border="0">
			  <tbody>
				<tr>
				  <td style="font-weight: bold;"><big>{text}</big></td>
				</tr>
				<tr>
				  <td style="font-style: normal; font-weight: normal;"><small>{description1}</small></td>
				</tr>
				<tr>
				  <td style="font-style: normal; font-weight: normal;">{description2}</td>
				</tr>
			  </tbody>
			</table>
		  </td>
		</tr>
	  </tbody>
	</table>
	'''

def hotkeyItemHtml(text,description1):
	return f'''
<table style="width: 100%" border="0" cellspacing="2" cellpadding="2">
	  <tbody>
		<tr>
		  <td>
			<table style="width: 100%" border="0">
			  <tbody>
				<tr>
				  <td style="font-weight: bold;"><big>{text}</big></td>
				</tr>
				<tr>
				  <td style="font-style: normal; font-weight: normal;"><small>{description1}</small></td>
				</tr>
			  </tbody>
			</table>
		  </td>
		</tr>
	  </tbody>
	</table>
	'''

def ignoreItemHtml(text):
	return f'''
<table style="width: 100%" border="0" cellspacing="2" cellpadding="2">
	  <tbody>
		<tr>
		  <td>
			<table style="width: 100%" border="0">
			  <tbody>
				<tr>
				  <td style="font-weight: bold;">{text}</td>
				</tr>
			  </tbody>
			</table>
		  </td>
		</tr>
	  </tbody>
	</table>
	'''

# |---------------------|
# | All other functions |
# |---------------------|

def tokenize_arguments(data):
	try:
		lexer = shlex.shlex(data, posix=True)
		lexer.whitespace_split = True
		lexer.quotes = '"'
		lexer.commenters = ""
		return list(lexer)
	except:
		return [data]

def is_valid_message_target(value, client):
	if not isinstance(value, str) or not value:
		return False

	if value[0] in "&#+!":
		channellen = client.channellen
		if channellen and len(value) > channellen:
			return False

		return all(
			0x21 <= ord(char) <= 0x7E and char != ","
			for char in value
		)

	nicklen = client.nicklen
	first_chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz[]\\`_^{|}"
	other_chars = first_chars + "0123456789-"

	return (
		isinstance(nicklen, int)
		and len(value) <= nicklen
		and value[0] in first_chars
		and all(char in other_chars for char in value[1:])
	)

def terminal_outgoing_data(data):
	return f"\x1b[1;4;92m{data}\x1b[0m"

def terminal_incoming_data(data):
	return f"\x1b[1;4;91m{data}\x1b[0m"

def terminal_incoming():
	return "\x1b[1;37;101m<-\x1b[0m"

def terminal_outgoing():
	return "\x1b[1;30;102m->\x1b[0m"

def convert_percent_to_font_kern_setting(percent):
	return (percent - 100) / 100

def mssleep(milliseconds):
	time.sleep(milliseconds * 0.001)

def command_math(statement):
	try:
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

def is_hostmask(value: str) -> bool:
	return bool(HOSTMASK_DETECTION_REGEX.fullmatch(value))

def replace_first_style_color(style, new_color):
	return COLOR_REPLACE_REGEX.sub(lambda _: new_color, style, count=1)

def get_network_link(network):
	for ent in LIST_OF_NETWORK_LINKS:
		if ent[0].casefold()==network.casefold(): return ent[1]
	return None

def random_alphanumeric_string(length):
	return ''.join(
		random.choices(
			string.ascii_letters + string.digits,
			k=length
		)
	)

def emojize(text,language):
	text = emoji.emojize(text,language=language)
	return text

def detect_word(word, text):
	pattern = r'\b' + re.escape(word) + r'\b'
	return bool(re.search(pattern, text, re.IGNORECASE))

def is_text_too_long_with_command(text,maxlength):
	tl = len(text)
	if text.startswith('/msg') or text.startswith('/notice') or text.startswith('/me'):
		try:
			cmd, target = text.split()[:2]
			tl = tl - len(cmd) - len(target) - 2
			if tl>=maxlength:
				return True
			else:
				return False
		except:
			return None
	return None

def preserve_existing_spacing_for_display(s):
	parts = re.split(r'(<[^>]*>)', s)
	for i in range(len(parts)):
		if not parts[i].startswith('<'):
			parts[i] = parts[i].replace(' ', '&nbsp;&#x200B;')
	return ''.join(parts)

def get_key_ignore_case(d, key):
	for k in d:
		if k.casefold() == key.casefold():
			return k
	return None

def is_hostid(s):
	pattern = r'^[a-zA-Z0-9.-]+:\d+$'
	return re.match(pattern, s) is not None

def is_text_file(filepath, block_size=1024):
	try:
		with open(filepath, 'rb') as f:
			chunk = f.read(block_size)
			return b'\x00' not in chunk
	except Exception:
		return False

def is_allowed_nickname(s):
	pattern = r"^[a-zA-Z\[\\\]^_\{\|\}][a-zA-Z0-9\[\\\]^_\{\|\}\-]*$"
	regex = re.compile(pattern)
	return bool(regex.match(s))

def generate_randomized_nickname(input_str,max_len=MAXIMUM_ERRONEOUS_NICKNAME_LENGTH):
	remaining_length = max_len - len(input_str)
	if remaining_length <= 0:
		return input_str[:max_len]
	random_digits = ''.join(random.choices('0123456789', k=remaining_length))
	return input_str + random_digits

def convert_irc_color_to_html(text):
	pattern = re.compile(r'(\x02|\x03(?:\d{1,2}(?:,\d{1,2})?)?|\x0F|\x1D|\x1F|\x1E)')
	
	state = {'bold': False, 'italic': False, 'underline': False, 'strikethrough': False, 'fg': None, 'bg': None}
	parts = pattern.split(text)
	result = []

	def get_style(s):
		styles = []
		if s['bold']: styles.append("font-weight: bold;")
		if s['italic']: styles.append("font-style: italic;")
		if s['underline']: styles.append("text-decoration: underline;")
		if s['strikethrough']: styles.append("text-decoration: line-through;")

		if s['fg']: 
			fg_color = IRC_COLORS.get(s['fg'].zfill(2))
		else:
			fg_color = None
		if s['bg']:
			bg_color = IRC_COLORS.get(s['bg'].zfill(2))
		else:
			bg_color = None
		
		if fg_color:
			styles.append(f"color: {fg_color};")
		if bg_color:
			styles.append(f"background-color: {bg_color};")
		return " ".join(styles)

	for part in parts:
		if not part:
			continue
		
		# Handle formatting characters
		char = part[0]
		if char == '\x02': 
			state['bold'] = not state['bold']
		elif char == '\x1D': 
			state['italic'] = not state['italic']
		elif char == '\x1F': 
			state['underline'] = not state['underline']
		elif char == '\x1E':  # Strikethrough toggle
			state['strikethrough'] = not state['strikethrough']
		elif char == '\x03':
			if len(part) > 1:
				colors = part[1:].split(',')
				state['fg'] = colors[0]
				if len(colors) > 1:
					state['bg'] = colors[1]
			else:  # Reset color
				state['fg'], state['bg'] = None, None
		elif char == '\x0F':  # Reset all styles
			state = {k: False if isinstance(v, bool) else None for k, v in state.items()}
		else:
			style = get_style(state)
			result.append(f'<span style="{style}">{part}</span>' if style else part)

	return "".join(result)

# def is_invalid_channel(value,client):
# 	if not isinstance(value, str) or not value or value[0] not in "&#+!":
# 		return True

# 	channellen = client.channellen
# 	if channellen and len(value) > channellen:
# 		return True

# 	return not all(
# 		0x21 <= ord(char) <= 0x7E and char != ","
# 		for char in value
# 	)

def is_invalid_channel(value, client):
	if not isinstance(value, str) or not value or value[0] not in "&#+!":
		return True

	channellen = client.channellen
	if channellen and len(value) > channellen:
		return True

	return any(
		ord(char) <= 0x20 or ord(char) == 0x7F or char == ","
		for char in value
	)

def string_has_irc_formatting_codes(data):
	for code in ["\x03","\x02","\x1D","\x1F","\x0F","\x1E"]:
		if code in data: return True
	return False

# def strip_color(text):
# 	text = re.sub(r'\x03(\d{0,2})(?:,(\d{0,2}))?', '', text)
# 	text = re.sub(r'[\x02\x1F\x1D\x1E\x0F]', '', text)
# 	return text

def strip_color(text):
	text = re.sub(r'\x03(\d{0,2})(?:,(\d{0,2}))?', '', text)
	text = re.sub(
		r'%03\d{0,2}(?:(?:,|%2C)\d{0,2})?',
		'',
		text,
		flags=re.IGNORECASE
	)
	text = re.sub(r'[\x02\x1F\x1D\x1E\x0F]', '', text)
	text = re.sub(r'%(?:02|1F|1D|1E|0F)', '', text, flags=re.IGNORECASE)
	return text

def inject_irc_colors(text, default_reset=True):
	tag_pattern = re.compile(r'<(\d+)([^>]*)>')
	result = []
	last_index = 0

	for match in tag_pattern.finditer(text):
		result.append(text[last_index:match.start()])

		digits = match.group(1)
		payload = match.group(2)

		fg = None
		color_digits = 0

		# Prefer a valid two-digit color; otherwise try one digit.
		for width in (2, 1):
			if len(digits) >= width:
				candidate = int(digits[:width])
				if 0 <= candidate <= 15:
					fg = candidate
					color_digits = width
					break

		if fg is None:
			result.append(match.group(0))
		else:
			colored_text = digits[color_digits:] + payload
			result.append(f'\x03{fg:02}')

			if colored_text[:1].isdigit():
				result.append('\u200b')

			result.append(colored_text)
			result.append('\x0F')

		last_index = match.end()

	result.append(text[last_index:])
	return ''.join(result)

# def inject_irc_colors(text, default_reset=True):
# 	set_both_pattern = r'<(\d{1,2})\s*,\s*(\d{1,2})'
# 	set_fg_pattern = r'<(\d{1,2})'
# 	reset_pattern = r'>'
# 	inside_color, color_set, result, last_index = False, False, [], 0
# 	combined = rf'({set_both_pattern})|({set_fg_pattern})|({reset_pattern})'

# 	for match in re.finditer(combined, text):
# 		start, end = match.span()
# 		result.append(text[last_index:start])
# 		token, applied = match.group(), False
# 		if token.startswith('<') and '>' in text[end:]:
# 			m_both = re.fullmatch(set_both_pattern, token)
# 			if m_both:
# 				fg, bg = int(m_both.group(1)), int(m_both.group(2))
# 				if 0 <= fg <= 15 and 0 <= bg <= 15:
# 					result.append(f'\x03{fg:02},{bg:02}')
# 					inside_color = color_set = applied = True
# 			if not applied:
# 				m_fg = re.fullmatch(set_fg_pattern, token)
# 				if m_fg:
# 					fg = int(m_fg.group(1))
# 					if 0 <= fg <= 15:
# 						result.append(f'\x03{fg:02}')
# 						inside_color = color_set = applied = True
# 		elif token == '>' and inside_color:
# 			result.append('\x0F') 
# 			inside_color, applied = False, True
# 		if not applied: result.append(token)
# 		last_index = end

# 	result.append(text[last_index:])
# 	if default_reset and color_set and not (result and result[-1] == '\x0F'):
# 		result.append('\x0F')
# 	return "".join(result)

def markdown_to_irc(text):
	mapping = {"***": "\x02\x1D", "**": "\x02", "*": "\x1D", "__": "\x1F", "~": "\x1E"}
	tags = ["***", "**", "__", "*", "~"]
	output, active_stack, i = [], [], 0
	
	while i < len(text):
		if text[i] == '\\' and i + 1 < len(text) and text[i+1] in '*_~':
			output.append(text[i+1]); i += 2; continue
			
		found_tag = False
		for tag in tags:
			if text.startswith(tag, i):
				code = mapping[tag]
				if tag in active_stack:
					while active_stack:
						popped = active_stack.pop()
						output.append("\x0F" if popped == "***" else mapping[popped])
						if popped == tag: break
				else:
					output.append(code)
					active_stack.append(tag)
				i += len(tag); found_tag = True; break
		
		if not found_tag:
			output.append(text[i]); i += 1
			
	if active_stack: output.append("\x0F")
	return "".join(output)

def decode_irc_formatting(text):
	MARKERS = {"\x02": "**", "\x1D": "*", "\x1E": "~", "\x1F": "__"}
	output, stack, color_active, i = [], [], False, 0
	
	while i < len(text):
		char = text[i]
		if char == "\x03": # Color
			if color_active: output.append(">"); color_active = False
			i += 1
			m = re.match(r'^(\d{1,2})(?:,(\d{1,2}))?', text[i:])
			if m:
				output.append(f"<{int(m.group(1))}" + (f",{int(m.group(2))}" if m.group(2) else ""))
				color_active = True; i += len(m.group(0))
			continue
		elif char == "\x0F": # Reset
			while stack: output.append(stack.pop())
			if color_active: output.append(">"); color_active = False
		elif char in MARKERS:
			tag = MARKERS[char]
			if tag in stack:
				while stack:
					p = stack.pop(); output.append(p)
					if p == tag: break
			else:
				has_content = False
				for j in range(i + 1, len(text)):
					if text[j] == "\x0F": break
					if text[j] not in MARKERS and text[j] != "\x03":
						has_content = True; break
				if has_content:
					output.append(tag); stack.append(tag)
		else:
			if char in '*_~': output.append('\\')
			output.append(char)
		i += 1
	while stack: output.append(stack.pop())
	if color_active: output.append(">")
	return "".join(output)

def decode_irc_colors(text):
	combined_pattern = re.compile(r'\x03(\d{1,2})(?:,(\d{1,2}))?|\x0F')
	
	result = []
	last_index = 0

	for match in combined_pattern.finditer(text):
		start, end = match.span()
		result.append(text[last_index:start])

		if match.group(0).startswith('\x03'):
			fg = match.group(1)
			bg = match.group(2)
			if bg:
				result.append(f'<{int(fg)},{int(bg)}')
			else:
				result.append(f'<{int(fg)}')
		elif match.group(0) == '\x0F':
			if end < len(text):
				result.append('>')

		last_index = end

	result.append(text[last_index:])

	return ''.join(result)

def irc_to_markdown(text):
	BOLD = "\x02"
	ITALIC = "\x1D"
	UNDERLINE = "\x1F"
	STRIKETHROUGH = "\x1E"
	RESET = "\x0F"

	code_to_marker = {
		BOLD: "**",
		ITALIC: "*",
		STRIKETHROUGH: "~",
		UNDERLINE: "__"
	}

	output = []
	active_stack = []
	
	i = 0
	while i < len(text):
		char = text[i]

		if char in code_to_marker:
			marker = code_to_marker[char]
			if marker in active_stack:
				while active_stack:
					popped = active_stack.pop()
					output.append(popped)
					if popped == marker:
						break
			else:
				# Open new format
				output.append(marker)
				active_stack.append(marker)
		
		elif char == RESET:
			while active_stack:
				output.append(active_stack.pop())
		
		else:
			if char in ('*', '_', '~'):
				output.append('\\')
			output.append(char)
		i += 1

	return ''.join(output)

def join_with_and(items,word="and"):
	if not items:
		return ""
	elif len(items) == 1:
		return items[0]
	elif len(items) == 2:
		return f"{items[0]} {word} {items[1]}"
	else:
		return f"{', '.join(items[:-1])}, {word} {items[-1]}"

def has_url(text):
	url_pattern = re.compile(
		r'(https?):\/\/'                  # Scheme
		r'(\S+(:\S*)?@)?'                 # Authentication (optional)
		r'('
		r'([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}' # Domain name
		r'|'                              # or
		r'\d{1,3}(\.\d{1,3}){3}'          # IPv4
		r'|'                              # or
		r'\[?[A-Fa-f0-9:]+\]?'            # IPv6
		r')'
		r'(:\d+)?'                        # Port (optional)
		r'(/[^\s]*)?',                    # Path and arguments (optional)
		re.IGNORECASE
	)
	return bool(url_pattern.search(text))

def is_url(text):
	url_pattern = re.compile(
		r'(https?):\/\/'                  # Scheme
		r'(\S+(:\S*)?@)?'                 # Authentication (optional)
		r'('
		r'([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}' # Domain name
		r'|'                              # or
		r'\d{1,3}(\.\d{1,3}){3}'          # IPv4
		r'|'                              # or
		r'\[?[A-Fa-f0-9:]+\]?'            # IPv6
		r')'
		r'(:\d+)?'                        # Port (?)
		r'(/[^\s]*)?'                     # Path and arguments (optional)
		r'$',
		re.IGNORECASE
	)
	return bool(url_pattern.match(text))

def strip_comments_and_docstrings_ast(code_string):
	tree = ast.parse(code_string)
	for node in ast.walk(tree):
		if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Module)):
			if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Str):
				node.body.pop(0)
	return ast.unparse(tree)

def is_valid_shortcut_sequence(sequence_str):
	if not sequence_str:
		return False
	key_sequence = QKeySequence(sequence_str)
	if key_sequence.count() == 0:
		return False
	key_code = key_sequence[0]
	modifiers = Qt.CTRL | Qt.ALT | Qt.SHIFT | Qt.META
	key = key_code & ~modifiers
	has_modifier = (key_code & modifiers) > 0
	is_function_key = (Qt.Key_F1 <= key <= Qt.Key_F35)
	is_special_key = (Qt.Key_Home <= key <= Qt.Key_Semicolon)
	
	return has_modifier or is_function_key or is_special_key

def contains_punctuation(text):
	# Allow underscore
	allowed = set(string.punctuation.replace('_', ''))
	for char in text:
		if char in allowed:
			return True
	return False

def elide_text(text, max_len, suffix='...'):
	if len(text) <= max_len:
		return text
	return text[:max_len - len(suffix)] + suffix

def is_int(number):
	try:
		number = int(number)
	except:
		return None
	return number

def resource_path(relative_path):
	if hasattr(sys, '_MEIPASS'):
		return os.path.join(sys._MEIPASS, relative_path)
	install = os.path.dirname(os.path.abspath(sys.argv[0]))
	return os.path.join(install, relative_path)

def escape_for_filename(filename):
	filename = filename.replace('<','_lt_')
	filename = filename.replace('>','_gt_')
	filename = filename.replace(':','_cn_')
	filename = filename.replace('"','_qu_')
	filename = filename.replace('/','_fs_')
	filename = filename.replace('\\','_bs_')
	filename = filename.replace('|','_pp_')
	filename = filename.replace('?','_qm_')
	filename = filename.replace('*','_ax_')
	filename = filename.replace(LOG_AND_STYLE_FILENAME_DELIMITER,'_dm_')

	return filename.casefold()

def deescape_for_filename(filename):
	filename = filename.replace('_lt_','<')
	filename = filename.replace('_gt_','>')
	filename = filename.replace('_cn_',':')
	filename = filename.replace('_qu_','"')
	filename = filename.replace('_fs_','/')
	filename = filename.replace('_bs_','\\')
	filename = filename.replace('_pp_','|')
	filename = filename.replace('_qm_','?')
	filename = filename.replace('_ax_','*')
	filename = filename.replace('_dm_',LOG_AND_STYLE_FILENAME_DELIMITER)

	return filename.casefold()

def remove_duplicate_sublists(list_of_lists):
	seen = set()
	new_list = []
	for sublist in list_of_lists:
		tuple_sublist = tuple(sublist)
		if tuple_sublist not in seen:
			new_list.append(sublist)
			seen.add(tuple_sublist)
	return new_list

def is_running_from_pyinstaller():
	return getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS')

def get_pyinstaller_version():
	try:
		return metadata.version('pyinstaller')
	except:
		return None
	return None

def is_deleted(obj):
	if hasattr(obj,"isVisible"):
		if not obj.isVisible():
			if hasattr(obj,"isMinimized"):
				if obj.isMinimized():
					return True
	if hasattr(obj,"isVisible"):
		if not obj.isVisible():
			return True
	return False

def is_wav_file(file_path):
	if not os.path.isfile(file_path):
		return False
	try:
		with open(file_path, 'rb') as f:
			header = f.read(44)  # Read the first 44 bytes (standard WAV header size)
			return header[:4] == b'RIFF' and header[8:12] == b'WAVE' and header[12:16] == b'fmt '
	except Exception:
		return False

def convert_size(size_bytes):
	if size_bytes == 0:
		return "0 B"
	size_name = ("B", "KB", "MB", "GB", "TB", "PB", "EB", "ZB", "YB")
	i = int(math.floor(math.log(size_bytes, 1024)))
	p = math.pow(1024, i)
	s = round(size_bytes / p, 2)
	return "%s %s" % (s, size_name[i])

def prettyUptime(uptime):
	days = uptime // 86400
	rem = uptime % 86400
	hours = rem // 3600
	rem = rem % 3600
	minutes = rem // 60
	seconds = rem % 60

	if days >= 1:
		day_str = f"{days:02d}" if days < 100 else str(days)
		return f"{day_str}:{hours:02d}:{minutes:02d}:{seconds:02d}"
	return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

def test_if_window_background_is_light(obj):
		mbcolor = obj.palette().color(QPalette.Window).name()
		c = tuple(int(mbcolor[i:i + 2], 16) / 255. for i in (1, 3, 5))
		luma = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
		luma = luma*100

		if luma>=40:
			return True
		else:
			return False

def test_if_background_is_light(style):
	bg = None
	style = style.strip()
	for e in style.split(';'):
		y = e.split(':')
		if len(y)==2:
			c = y[0].strip()
			if c.casefold()=='background-color':
				bg = y[1].strip()
	if bg!=None:
		c = tuple(int(bg[i:i + 2], 16) / 255. for i in (1, 3, 5))
		luma = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
		luma = luma*100

		if luma>=40:
			return True
		else:
			return False

def test_if_foreground_is_light(style):
	bg = None
	style = style.strip()
	for e in style.split(';'):
		y = e.split(':')
		if len(y)==2:
			c = y[0].strip()
			if c.casefold()=='color':
				bg = y[1].strip()
	if bg!=None:
		c = tuple(int(bg[i:i + 2], 16) / 255. for i in (1, 3, 5))
		luma = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
		luma = luma*100

		if luma>=40:
			return True
		else:
			return False

def test_if_color_is_light(bg):
	c = tuple(int(bg[i:i + 2], 16) / 255. for i in (1, 3, 5))
	luma = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
	luma = luma*100

	if luma>=40:
		return True
	else:
		return False
