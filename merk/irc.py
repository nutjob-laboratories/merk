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

SSL_AVAILABLE = True

import sys
import random
import time
import uuid
from collections import defaultdict
from datetime import datetime, timezone, timedelta
import textwrap
import platform
import base64
import copy

from twisted.internet import reactor, protocol
from twisted.python.failure import Failure

try:
	from twisted.internet import ssl
except ImportError as error:
	SSL_AVAILABLE = False
except Exception as exception:
	pass

from twisted.words.protocols import irc
from twisted.words.protocols.irc import ctcpStringify

from .resources import *
from . import config
from . import user
from . import plugins

CONNECTIONS = {}

PYTHON_VERSION = f"{platform.python_version().strip()}"
OS_VERSION = f"{platform.system().strip()} {platform.release().strip()}"
if is_running_from_pyinstaller():
	PLATFORM = f"{OS_VERSION} + Python {PYTHON_VERSION} via PyInstaller {get_pyinstaller_version()}"
else:
	PLATFORM = f"{OS_VERSION} + Python {PYTHON_VERSION}"

class IRC_Connection(irc.IRCClient):
	nickname = 'merk'
	realname = 'merk'
	username = 'merk'

	versionName = APPLICATION_NAME
	versionNum = APPLICATION_VERSION
	versionEnv = PLATFORM
	sourceURL = APPLICATION_SOURCE

	heartbeatInterval = config.TWISTED_CLIENT_HEARTBEAT

	fingerReply = None
	userinfo = None

	sasl_username = None
	sasl_password = None

	def reset_environment(self):

		if config.DO_NOT_REPLY_TO_CTCP_SOURCE:
			self.sourceURL = None
		else:
			self.sourceURL = APPLICATION_SOURCE

		if config.DO_NOT_REPLY_TO_CTCP_VERSION:
			self.versionName = None
			self.versionNum = None
		else:
			self.versionName = APPLICATION_NAME
			self.versionNum = APPLICATION_VERSION

		if config.NO_ENVIRONMENT_IN_CTCP_REPLIES:
			self.versionEnv = None
		else:
			regenerate_environment_variables()
			self.versionEnv = PLATFORM

	def __init__(self,**kwargs):

		self.kwargs = kwargs
		self.reconnected = 0

		objectconfig(self,**kwargs)

		user.load_user(user.USER_FILE)
		config.load_settings(config.CONFIG_FILE)

		self.reset_environment()
		self.erroneousNickFallback = config.BAD_NICKNAME_FALLBACK
		self.heartbeatInterval = config.TWISTED_CLIENT_HEARTBEAT

		if len(self.erroneousNickFallback)>=MAXIMUM_ERRONEOUS_NICKNAME_LENGTH:
			self.erroneousNickFallback = "Guest"
			config.BAD_NICKNAME_FALLBACK = "Guest"
			config.save_settings(config.CONFIG_FILE)

		self.oldnick = self.nickname
		self.uptime = 0
		self.registered = False
		self.last_tried_nickname = ''
		self.original_nickname = self.nickname
		self.nick_attempts = 0
		self.names = {}
		self.usermodes = ''
		self.channelmodes = {}
		self.channelkeys = {}
		self.whoisdata = {}
		self.who = {}
		self.whowas = {}
		self.all_nicks = {}
		self.maxchannels = 0
		self.channellen = 0
		self.topiclen = 0
		self.kicklen = 0
		self.awaylen = 0
		self.maxtargets = 0
		self.casemapping = ""
		self.cmds = []
		self.prefix = []
		self.chanmodes = []
		self.supports = []
		self.modes = 0
		self.maxmodes = []
		self.is_away = False
		self.away_msg = ''
		self.request_whois = []
		self.do_whois = []
		self.long_messages = []
		self.long_notices = []
		self.channels = []
		self.all_visible_nicknames = []
		self.connection_timer = 0
		self.server_channel_list = []
		self.channel_list_window = None
		self.did_first_delayed_channel_list_retrieval = False
		self.did_second_delayed_channel_list_retrieval = False
		self.need_to_get_list = False
		self.list_search_terms = None
		self.server_user_count = 0
		self.max_user_count = 0
		self.server_channel_count = 0
		self.last_list_fetch = ''
		self.last_list_timestamp = 0
		self.is_listing_channels = False
		self.support_hostmasks_in_names = False
		self.ircv3 = []
		self.server_op_count = 0
		self.actual_server_channel_count = 0
		self.server_software = "Unknown"
		self.last_interaction = 0
		self.autoaway = False
		self.bots = []
		self.info_data = []
		self.links_info = []
		self.banlists = defaultdict(list)
		self.batch = []
		self.logged_in_via_sasl = False
		self.pings = {}
		self.received_pings = {}
		self.sent_end = False
		self.my_hostname = None
		self.server_created = None
		self.acknowledged_cap = []
		self.requested_cap = [
				"cap-notify",
				"userhost-in-names",
				"multi-prefix",
				"away-notify",
			]
		self.encoding = config.DECODING_TYPE
		self.fallback = config.FALLBACK_DECODING_TYPE
		self.last_list_request = 0
		self.nicklen = 0
		self.op_symbol = '@'
		self.voice_symbol = '+'
		self.admin_symbol = '&'
		self.owner_symbol = '~'
		self.halfop_symbol = '%'
		self.protected_symbol = '!'
		self.ison_checks = {}
		self.ison_request = []
		self.supports_bot_detection = False
		self.joined_channels = []

		if user.USERINFO=='':
			self.userinfo = None
		else:
			self.userinfo = user.USERINFO

		if user.FINGER=='':
			self.fingerReply = None
		else:
			self.fingerReply = user.FINGER

	def refreshEncoding(self):
		self.encoding = config.DECODING_TYPE
		self.fallback = config.FALLBACK_DECODING_TYPE

	def irc_RPL_TRACELINK(self, prefix, params):
		self.gui.serverMessage(self,f"200 LINK: {' '.join(params[1:])}")

	def irc_RPL_TRACECONNECTING(self, prefix, params):
		self.gui.serverMessage(self,f"201 CONNECTING: {' '.join(params[1:])}")

	def irc_RPL_TRACEHANDSHAKE(self, prefix, params):
		self.gui.serverMessage(self,f"202 HANDSHAKE: {' '.join(params[1:])}")

	def irc_RPL_TRACEUNKNOWN(self, prefix, params):
		self.gui.serverMessage(self,f"203 UNKNOWN: {' '.join(params[1:])}")

	def irc_RPL_TRACEOPERATOR(self, prefix, params):
		self.gui.serverMessage(self,f"204 OPERATOR: {' '.join(params[1:])}")

	def irc_RPL_TRACESERVER(self, prefix, params):
		self.gui.serverMessage(self,f"205 SERVER: {' '.join(params[1:])}")

	def irc_RPL_TRACESERVICE(self, prefix, params):
		self.gui.serverMessage(self,f"206 SERVICE: {' '.join(params[1:])}")

	def irc_RPL_TRACENEWTYPE(self, prefix, params):
		self.gui.serverMessage(self,f"207 NEWTYPE: {' '.join(params[1:])}")

	def irc_RPL_TRACECLASS(self, prefix, params):
		self.gui.serverMessage(self,f"209 CLASS: {' '.join(params[1:])}")

	def irc_RPL_TRACEEND(self, prefix, params):
		self.gui.serverMessage(self,f"262 END: {params[-1]}")

	def irc_RPL_USERHOST(self,prefix,params):
		data = []
		if len(params)>0:
			data = params[1].split(' ')

		self.gui.userhostInfo(self,data)

	def irc_RPL_LUSERCHANNELS(self,prefix,params):

		try:
			ccount = int({params[1]})
			self.actual_server_channel_count = ccount
		except:
			pass
		
		data = f"{prefix}: {params[1]} {params[2]}"
		self.gui.luserInfo(self,data)

	def irc_RPL_LUSERCLIENT(self,prefix,params):
		data = f"{prefix}: {params[1]}"
		self.gui.luserInfo(self,data)

	def irc_RPL_LUSERME(self,prefix,params):
		data = f"{prefix}: {params[1]}"
		self.gui.luserInfo(self,data)

	def irc_RPL_LUSEROP(self,prefix,params):

		try:
			opcount = int({params[1]})
			self.server_op_count = opcount
		except:
			pass

		data = f"{prefix}: {params[1]} {params[2]}"
		self.gui.luserInfo(self,data)

	def irc_RPL_LUSERUNKNOWN(self,prefix,params):
		if len(params)>1:
			params.pop(0)
			if len(params)>1:
				d = " ".join(params)
			else:
				d = f"{params}"
			self.gui.luserInfo(self,f"{prefix}: {d}")

	def irc_RPL_LINKS(self,prefix,params):
		ltype = params[1]
		host = params[2]
		desc = params [3]

		e = [ltype,host,desc]
		self.links_info.append(e)

	def irc_RPL_ENDOFLINKS(self,prefix,params):
		self.gui.linksInfo(self,self.links_info)
		self.links_info = []

	def irc_RPL_ISON(self,prefix,params):
		online = params[-1].split() if params else []

		if len(online)==0:
			if len(self.ison_request)>0:
				nick = self.ison_request.pop(0)
				self.gui.isNoton(self,nick)
				return

		for n in online:
			if n.casefold() in self.ison_request:
				self.ison_request.remove(n.casefold())

		cleaned = {}
		for n in self.ison_checks:
			if n in online:
				online.remove(n)
				w = self.gui.openPrivate(self,n)
				w.show()
				continue
			cleaned[n] = self.ison_checks[n]
		self.ison_checks = cleaned

		if len(online)>0:
			self.gui.isonInfo(self,online)

	def irc_RPL_ENDOFINFO(self,prefix,params):
		self.gui.infoInfo(self,self.info_data)
		self.info_data = []

	def irc_RPL_INFO(self,prefix,params):
		data = params[1]
		self.info_data.append(data)

	def irc_RPL_ADMINME(self,prefix,params):
		hostname = prefix
		admin = params[0]
		hostname = params[1]
		details = params[2]

		self.gui.adminInfo(self,admin,details)

	def irc_RPL_ADMINEMAIL(self,prefix,params):
		hostname = prefix
		admin = params[0]
		email = params[1]

		self.gui.adminInfo(self,admin,f"Email: {email}")

	def irc_RPL_ADMINLOC1(self,prefix,params):
		hostname = prefix
		admin = params[0]
		name = params[1]

		self.gui.adminInfo(self,admin,f"Name: {name}")

	def irc_RPL_ADMINLOC2(self,prefix,params):
		hostname = prefix
		admin = params[0]
		location = params[1]

		self.gui.adminInfo(self,admin,f"Location: {location}")

	def yourHost(self,info):
		i = info.split()
		try:
			self.server_software = i[6]
		except:
			self.server_software = "Unknown"

	def ctcpReply(self, user, channel, messages):
		for e in messages:
			ctype = e[0]
			data = e[1]

			if data==None: return

			if ctype!="PING":
				plugins.call(self,"ctcp",client=self,user=user,request=False,ctype=ctype,data=data)

			if ctype=="VERSION":
				self.gui.receivedClientVersion(self,user,data)

			if ctype=="TIME":
				self.gui.receivedClientTime(self,user,data)

			if ctype=="USERINFO":
				self.gui.receivedClientUserinfo(self,user,data)

			if ctype=="FINGER":
				self.gui.receivedClientFinger(self,user,data)

			if ctype=="SOURCE":
				self.gui.receivedClientSource(self,user,data)

			if ctype=="PING":
				self.gui.receivedClientPing(self,user,data)
				return

		return irc.IRCClient.ctcpReply(self, user, channel, messages)

	def ctcpQuery(self, user, channel, messages):

		try:
			message_type = messages[0][0]
		except:
			message_type = 'UNKNOWN'

		if config.DO_NOT_RESPOND_TO_CTCP:
			if config.NOTIFY_ON_CTCP_REQUESTS:
				self.gui.systemMessage(self,f"Received CTCP {message_type} query from {user}, not responding")

				if self.gui.current_window!=None:
					if hasattr(self.gui.current_window,"client"):
						if self.gui.current_window.client == self:
							if self.gui.current_window.window_type==CHANNEL_WINDOW or self.gui.current_window.window_type==PRIVATE_WINDOW:
								t = Message(SYSTEM_MESSAGE,"",f"Received CTCP {message_type} query from {user}, not responding")
								self.gui.current_window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

			plugins.call(self,"ctcp",client=self,user=user,request=True,ctype=message_type,data='')
			return

		plugins.call(self,"ctcp",client=self,user=user,request=True,ctype=message_type,data='')

		if config.NOTIFY_ON_CTCP_REQUESTS:
			self.gui.systemMessage(self,f"Received CTCP {message_type} query from {user}")

			if self.gui.current_window!=None:
				if hasattr(self.gui.current_window,"client"):
					if self.gui.current_window.client == self:
						if self.gui.current_window.window_type==CHANNEL_WINDOW or self.gui.current_window.window_type==PRIVATE_WINDOW:
							t = Message(SYSTEM_MESSAGE,"",f"Received CTCP {message_type} query from {user}")
							self.gui.current_window.writeText(t,config.LOG_ABSOLUTELY_ALL_MESSAGES_OF_ANY_TYPE)

		return irc.IRCClient.ctcpQuery(self, user, channel, messages)

	def server_has_channel(self,channel):
		if len(self.server_channel_list)>0:
			for c in self.server_channel_list:
				if c[0]==channel: return True
		return False

	def irc_RPL_LIST(self,prefix,params):
		server = prefix
		channel_name = params[1]
		channel_count = params[2]
		channel_topic = params[3].strip()
		self.server_channel_count = self.server_channel_count + 1
		self.server_channel_list.append( [channel_name,channel_count,channel_topic] )

	def irc_RPL_LISTEND(self,prefix,params):
		self.is_listing_channels = False
		self.last_list_timestamp = datetime.now().timestamp()
		if config.TIMESTAMP_24_HOUR:
			if config.SHOW_TIMESTAMPS_IN_UTC:
				self.last_list_fetch = datetime.fromtimestamp(self.last_list_timestamp,tz=timezone.utc).strftime(config.TIMESTAMP_FORMAT+' UTC %m/%d/%Y')
			else:
				self.last_list_fetch = datetime.fromtimestamp(self.last_list_timestamp).strftime(config.TIMESTAMP_FORMAT+' %m/%d/%Y')
		else:
			if config.SHOW_TIMESTAMPS_IN_UTC:
				self.last_list_fetch = datetime.fromtimestamp(self.last_list_timestamp,tz=timezone.utc).strftime(config.TIMESTAMP_FORMAT+' %p UTC %m/%d/%Y')
			else:
				self.last_list_fetch = datetime.fromtimestamp(self.last_list_timestamp).strftime(config.TIMESTAMP_FORMAT+' %p %m/%d/%Y')
		self.gui.gotRefreshEnd(self)

	def irc_RPL_LISTSTART(self,prefix,params):
		self.server_channel_count = 0
		self.server_channel_list = []
		self.last_list_fetch = ''
		self.is_listing_channels = True

	def uptime_beat(self):

		# Increment the uptime
		self.uptime = self.uptime + 1

		# Update the autoaway timer
		if config.USE_AUTOAWAY:
			if self.last_interaction!=-1:
				self.last_interaction = self.last_interaction + 1

		# Send commands from the batch queue
		if len(self.batch)>0:
			e = self.batch.pop(0)
			self.sendLine(e)

		# Send messages from the long message queue
		if len(self.long_messages)>0:
			e = self.long_messages.pop(0)
			self.msg(e[0],e[1])

		# Send messages from the long notices queue
		if len(self.long_notices)>0:
			e = self.long_notices.pop(0)
			self.notice(e[0],e[1])

		# Continue checking for /query requests every
		# few seconds, until the timeout happens
		if self.uptime % REPEAT_QUERY_FREQUENCY == 0:
			if config.QUERY_CHECKS_FOR_ONLINE_STATUS:
				for p in self.ison_checks:
					# If we're still waiting for the /query request to time out...
					if ((time.time() - self.ison_checks[p]) * 1000)<config.QUERY_COMMAND_TIMEOUT:
						# Wait to send another ISON until at LEAST the
						# frequency time has passed
						if ((time.time() - self.ison_checks[p]) * 1000)>(REPEAT_QUERY_FREQUENCY*1000):
							# Send another ISON query
							self.sendLine(f"ISON {p}")

		# Automatically refresh channel lists
		if config.AUTOMATICALLY_REFRESH_CHANNEL_LIST:
			if config.REQUEST_CHANNEL_LIST_ON_CONNECTION:
				if (
					(
						not self.did_first_delayed_channel_list_retrieval
						and not self.did_second_delayed_channel_list_retrieval
					)
					and len(self.server_channel_list) >= 1
				) or len(self.server_channel_list) >= 1:
					interval_seconds = config.REFRESH_CHANNEL_LIST * 60

					if time.time() - self.last_list_request >= interval_seconds:
						self.sendLine("LIST")
						self.last_list_request = time.time()
			else:
				if self.uptime % (config.REFRESH_CHANNEL_LIST*60) == 0:
					self.sendLine("LIST")
					self.last_list_request = time.time()

		# Request the channel list on connection
		if config.REQUEST_CHANNEL_LIST_ON_CONNECTION:
			if self.uptime>=PAUSE_FOR_DELAYED_CHANNEL_LIST:
				if len(self.server_channel_list)==0 and not self.did_first_delayed_channel_list_retrieval:
					self.did_first_delayed_channel_list_retrieval = True
					self.sendLine(f"LIST")
					self.last_list_request = time.time()

			if self.uptime>=DELAYED_CHANNEL_LIST_PAUSE:
				if len(self.server_channel_list)==0 and not self.did_second_delayed_channel_list_retrieval:
					self.did_second_delayed_channel_list_retrieval = True
					self.sendLine(f"LIST")
					self.last_list_request = time.time()

		# Send WHOIS requests for hostmask retrieval or bot identification
		if config.GET_HOSTMASKS_ON_CHANNEL_JOIN or config.GET_BOTS_ON_CHANNEL_JOIN:
			# Do a whois request every X seconds, as set in
			# the config file, so we don't flood the server
			if self.uptime % config.USER_DATA_FETCH_FREQUENCY==0:
				if len(self.do_whois)>0:

					# Fetch user data for hostmasks/bot status
					self.do_user_info_fetch()

					if config.ACCELERATE_SERVER_FETCH:
						# If the request list is large, add another WHOIS
						# request to the batch list
						if len(self.do_whois)>=config.ACCELERATE_SERVER_FETCH_TRIGGER: self.do_user_info_batch()

		# Trigger the uptime event
		self.gui.uptime(self,self.uptime)

		# Remove ping requests that are 2 minutes or older
		# Sometimes the self.ping dictionary will change,
		# and since it might change while we are "cleaning"
		# the ping list, we wrap this in a try so it doesn't
		# crash the client.
		try:
			for p in self.pings:
				if ((time.time() - self.pings[p]) * 1000)>=PING_REMOVAL_TIME_IN_MILLISECONDS:
					self.pings.pop(p,'')
			for p in self.received_pings:
				if ((time.time() - self.received_pings[p]) * 1000)>=PING_REMOVAL_TIME_IN_MILLISECONDS:
					self.received_pings.pop(p,'')
			for p in self.ison_checks:
				if ((time.time() - self.ison_checks[p]) * 1000)>=config.QUERY_COMMAND_TIMEOUT:
					self.gui.isNotonInfo(self,p)
					self.ison_checks.pop(p,'')
		except:
			pass

	def do_user_info_fetch(self):
		# Wrap this in a try because the WHOIS
		# request list might change while we
		# are doing this
		try:
			# Select a random nick from the WHOIS
			# request list
			nick = self.do_whois.pop(random.randrange(len(self.do_whois)))

			# Before we send the WHOIS request,
			# make sure that we can still "see"
			# them. This prevents sending a WHOIS
			# request for someone who just joins
			# and parts/quits quickly
			if len(nick.strip())>0 and nick in self.all_visible_nicknames:
				self.request_whois.append(nick)
				self.sendLine(f"WHOIS {nick}")
		except:
			pass

	def do_user_info_batch(self):
		try:
			nick = self.do_whois.pop(random.randrange(len(self.do_whois)))
			if len(nick.strip())>0 and nick in self.all_visible_nicknames:
				self.request_whois.append(nick)
				self.batch.append(f"WHOIS {nick}")
		except:
			pass

	def connectionMade(self):

		if config.WRITE_INPUT_AND_OUTPUT_TO_FILE:
			dump_filename = os.path.join(config.CONFIG_DIRECTORY, f"{self.kwargs['server']}-{self.kwargs['port']}.txt")
			self.dump_file = open(dump_filename,"a")
			try:
				self.dump_file.write(f"{int(time.time())}\t+\tConnected to {self.kwargs['server']}:{self.kwargs['port']}\n")
			except:
				pass

		# Negotiate IRCv3 capabilities
		self.sendLine("CAP LS")

		CONNECTIONS[self.client_id] = self

		self.gui.connectionMade(self)

		# Timeout the connection, if that option is
		# turned on
		if config.TIMEOUT_CONNECTIONS:
			self.connectTimer = UptimeHeartbeat()
			self.connectTimer.beat.connect(self.connect_beat)
			self.connectTimer.start()

		irc.IRCClient.connectionMade(self)

	def connect_beat(self):

		# Don't timeout the connection if we're already
		# connected to the server
		if self.registered:
			if hasattr(self,"connectTimer"):
				self.connectTimer.stop()
				self.connection_timer = 0
				del self.connectTimer
			return

		# Increment the timeout timer
		self.connection_timer = self.connection_timer + 1

		# Display any upcoming timeout disconnection
		ct = config.CONNECTION_TIMEOUT - self.connection_timer
		if ct<=5 and self.connection_timer!=config.CONNECTION_TIMEOUT and ct!=0:
			self.gui.systemMessage(self,f'Disconnection timeout in {ct} seconds...')
		elif ct==0:
			self.gui.systemMessage(self,f'Disconnecting...')

		# If we're past the connection timeout limit,
		# then disconnect and show the connection dialog
		if self.connection_timer>config.CONNECTION_TIMEOUT:
			self.lose_connection("Connection failed","Connection timed out")

	def irc_329(self, prefix, params):
		channel = params[1]
		try:
			timestamp = int(params[2])
			if config.SHOW_TIMESTAMPS_IN_UTC:
				pretty_timestamp = datetime.fromtimestamp(timestamp,tz=timezone.utc).strftime(config.TIMESTAMP_FORMAT+' %p UTC %m/%d/%Y')
			else:
				pretty_timestamp = datetime.fromtimestamp(timestamp).strftime(config.TIMESTAMP_FORMAT+' %p %m/%d/%Y')

			self.gui.systemMessage(self,f"Channel {channel} was created at {pretty_timestamp}")
		except:
			pass

	def irc_266(self, prefix, params):
		numbers = []
		if isinstance(params, (list, tuple)):
			for item in params:
				found = re.findall(r'\d+', str(item))
				numbers.extend(found)
		else:
			numbers = re.findall(r'\d+', str(params))
		numbers = [int(n) for n in numbers]
		if len(numbers) >= 2:
			users = numbers[0]
			max_users = numbers[1]
			try:
				self.server_user_count = int(users)
				self.max_user_count = int(max_users)
			except:
				pass
		else:
			self.server_user_count = 0
			self.max_user_count = 0

	def irc_CAP(self, prefix, params):
		subcommand = params[1]
		capabilities = params[2] if len(params) > 2 else ""

		# Send the server our extension requests
		if subcommand == "LS":

			# Store the list of supported extensions
			self.ircv3 = list(params[2].split())

			# If we have an SASL username and password, request SASL login from the server
			if self.sasl_username!=None and self.sasl_password!=None:
				self.sendLine("CAP REQ :sasl")

			# Request IRCv3 capabilities
			for c in self.requested_cap:
				self.sendLine(f"CAP REQ :{c}")

			if self.sasl_username!=None and self.sasl_password!=None:
				self.requested_cap.append(f"sasl")

			# Request extensions that plugins desire
			if len(plugins.CAPABILITIES)>0:
				for c in plugins.CAPABILITIES:
					self.sendLine(f"CAP REQ :{c}")
					self.requested_cap.append(f"{c}")

		if subcommand == "ACK":
			if not capabilities in self.acknowledged_cap:
				self.acknowledged_cap.append(capabilities)

		# If the server supports SASL, and we have an
		# SASL username and password, start SASL login process
		if subcommand == "ACK" and "sasl" in capabilities:
			if self.sasl_username!=None and self.sasl_password!=None: self.sendLine("AUTHENTICATE PLAIN")

		# If hostmasks are sent with names, then we
		# don't need to whois everyone, if that
		# option is turned on
		if subcommand == "ACK" and "userhost-in-names" in capabilities:
			self.support_hostmasks_in_names = True

		# Server has a capability we're looking for
		if subcommand == "ACK":
			# Notify plugins if there's an extension that
			# plugins are requesting
			if len(plugins.CAPABILITIES)>0:
				for c in plugins.CAPABILITIES:
					if c in capabilities:
						plugins.call(self.gui,"ack",client=self,extension=f"{c}")

			# Server supports something we are looking for,
			# so tell the server we're done with negotiation
			# if we're not logging in via SASL
			if not self.sent_end:
				if self.sasl_username==None and self.sasl_password==None:
					self.sendLine("CAP END")
					self.sent_end = True

		# Server doesn't have a capability we're looking for
		if subcommand == "NAK":
			# Notify plugins if the server doesn't have an
			# extension that plugins are requesting
			if len(plugins.CAPABILITIES)>0:
				for c in plugins.CAPABILITIES:
					if c in capabilities:
						plugins.call(self.gui,"nak",client=self,extension=f"{c}")

			# Server doesn't support things that we are looking
			# for, so tell the server we're done with negotiation
			# if we're not logging in via SASL
			if not self.sent_end:
				if self.sasl_username==None and self.sasl_password==None:
					self.sendLine("CAP END")
					self.sent_end = True

		# If the server doesn't support SASL, end negotiation
		# immediately, as we don't need to continue any further
		if subcommand == "NAK" and "sasl" in capabilities:
			if not self.sent_end:
				self.sendLine("CAP END")
				self.sent_end = True

	def irc_AUTHENTICATE(self, prefix, params):
		# Send the SASL username and password to the server
		if params[0] == "+" and (self.sasl_username!=None and self.sasl_password!=None):
			payload = f"\0{self.sasl_username}\0{self.sasl_password}"
			encoded = base64.b64encode(payload.encode("utf-8")).decode("utf-8")
			self.sendLine(f"AUTHENTICATE {encoded}")
			
	def irc_903(self, prefix, params):
		# SASL authentication was successful!
		self.sendLine("CAP END")
		self.sent_end = True
		self.logged_in_via_sasl = True
		self.gui.systemMessage(self,'SASL authentication successful!')

	def lose_connection(self,message,dialog=''):
		w = self.gui.getServerWindow(self)
		if w:
			self.gui.quitting[self.client_id] = 0
			w.force_close = True
			w.close()

		failure = Failure(Exception(message))
		self.factory.clientConnectionFailed(self.transport.connector, failure)
		self.transport.loseConnection()

		irc.IRCClient.connectionLost(self, message)

		if hasattr(self,"uptimeTimer"):
			self.uptimeTimer.stop()
			self.uptime = 0

		if hasattr(self,"connectTimer"):
			self.connectTimer.stop()
			self.connection_timer = 0

		if config.PROMPT_ON_FAILED_CONNECTION:
			self.gui.connectToIrcFail(message,dialog)
		else:
			msgBox = QMessageBox()
			msgBox.setIconPixmap(QPixmap(SERVER_ICON))
			msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
			msgBox.setText(message)
			if len(dialog.strip())>0:
				msgBox.setInformativeText(f"Disconnected from {self.server}! {dialog}")
			else:
				msgBox.setInformativeText(f"Disconnected from {self.server}!")
			msgBox.setWindowTitle("Disconnected")
			msgBox.setStandardButtons(QMessageBox.Ok)
			msgBox.exec()

		d = CONNECTIONS.pop(self.client_id,None)
		if d!=None: del d

	def irc_904(self, prefix, params):
		# SASL authentication failed, due to a "bad"
		# username and/or password
		self.sendLine("CAP END")
		self.sent_end = True

		self.logged_in_via_sasl = False

		server = f"{self.server}:{self.port}"

		plugins.call(self.gui,"error",client=self,message=f"SASL login failed")

		if config.DISCONNECT_ON_SASL_FAIL:
			self.lose_connection("SASL login failed","Check your username and password")
		else:
			self.gui.systemMessage(self,'SASL login failed! Check your username and password')

		if config.WRITE_INPUT_AND_OUTPUT_TO_FILE:
			try:
				self.dump_file.write(f"{int(time.time())}\t-\tSASL login failed, check your username and password\n")
			except:
				pass

	def irc_905(self, prefix, params):
		# SASL authentication failed because the SASL authentication
		# method was "too long"
		self.sendLine("CAP END")
		self.sent_end = True

		self.logged_in_via_sasl = False

		plugins.call(self.gui,"error",client=self,message=f"SASL login failed (message too long)")

		if config.DISCONNECT_ON_SASL_FAIL:
			self.lose_connection("SASL login failed","SASL message was too long")
		else:
			self.gui.systemMessage(self,'SASL login failed! SASL message was too long')

		if config.WRITE_INPUT_AND_OUTPUT_TO_FILE:
			try:
				self.dump_file.write(f"{int(time.time())}\t-\tSASL login failed, message was too long\n")
			except:
				pass

	def connectionLost(self, reason):
		if config.WRITE_INPUT_AND_OUTPUT_TO_FILE:
			try:
				self.dump_file.write(f"{int(time.time())}\t-\tDisconnected from {self.kwargs['server']}:{self.kwargs['port']}\n")
				self.dump_file.close()
			except:
				pass

		if hasattr(self,"uptimeTimer"):
			self.uptimeTimer.stop()
			self.uptime = 0

		if hasattr(self,"connectTimer"):
			self.connectTimer.stop()
			self.connection_timer = 0

		self.registered = False
		self.logged_in_via_sasl = False

		self.gui.connectionLost(self)

		irc.IRCClient.connectionLost(self, reason)

	def toggleHeartbeat(self):

		self.stopHeartbeat()

		if config.USE_KEEPALIVE_HEARTBEAT:
			self.startHeartbeat()
		else:
			self.stopHeartbeat()

	def signedOn(self):

		if config.USE_KEEPALIVE_HEARTBEAT:
			self.startHeartbeat()

		self.uptimeTimer = UptimeHeartbeat()
		self.uptimeTimer.beat.connect(self.uptime_beat)
		self.uptimeTimer.start()

		if hasattr(self,"connectTimer"):
			self.connectTimer.stop()
			self.connection_timer = 0

		self.registered = True
		self.reconnected = 0

		self.gui.signedOn(self)

		if self.hostname:
			if self.hostname.casefold()!=f"{self.server}".casefold():
				sid = f"Connected to {self.hostname} ({self.server}:{self.port})!"
			else:
				sid = f"Connected to {self.hostname}!"
		else:
			sid = f"Connected to {self.server}:{self.port}!"
		self.gui.systemMessage(self,f'{sid}')

	def joined(self, channel):
		# Request channel modes and banlist from the server
		self.batch.append(f"MODE {channel}")
		self.batch.append(f"MODE {channel} +b")

		# Request a channel userlist from the server
		# This has a "side-effect" of building the
		# "visible nickname" list, as well as the
		# internal channel name and nicklist
		self.sendLine(f"NAMES {channel}")

		self.channels.append(channel)
		self.gui.joined(self,channel)

		self.joined_channels.append(channel.casefold())

	def left(self, channel):
		self.channelmodes.pop(channel,None)
		self.gui.left(self,channel)
		if channel in self.channels: self.channels.remove(channel)

	def privmsg(self, user, target, msg):
		pnick = user.split('!')[0]
		phostmask = user.split('!')[1]

		self.gui.updateHostmask(self,pnick,phostmask)

		self.gui.privmsg(self,user,target,msg)

	def quit(self, message=''):

		plugins.call(self.gui,"disconnect",client=self,message=message)

		super().quit(message)

	def describe(self, channel, action):

		# Write the description to a window if it's open
		w = self.gui.getWindow(channel,self)
		if w:
			t = Message(ACTION_MESSAGE,self.nickname,action)
			w.writeText(t)

		# Write private ACTIONs to the server window if that
		# setting is turned on
		if config.WRITE_PRIVATE_MESSAGES_TO_SERVER_WINDOW:
			if channel[:1]!='#' and channel[:1]!='&' and channel[:1]!='!' and channel[:1]!='+':
				w = self.gui.getServerWindow(self)
				if w:
					t = Message(ACTION_MESSAGE,self.nickname,action)
					w.writeText(t)

		super().describe(channel,action)

	def msg(self, user, message, length=None):

		# Split the outgoing message into chunks, so that
		# messages aren't truncated by the server
		message_chunks = textwrap.wrap(message, width=config.IRC_MAX_PAYLOAD_LENGTH, break_long_words=True)

		for i, chunk in enumerate(message_chunks):
			# Send the first chunk immediately
			if i==0:
				# We ignore CTCP messages here, that's handled elsewhere
				if not message.startswith("\001"):
					self.gui.privmsg(self,self.nickname,user,chunk,True)

					# Write to window, if we can
					w = self.gui.getWindow(user,self)
					if w:
						if w.window_type==PRIVATE_WINDOW:
							t = Message(SELF_MESSAGE,self.nickname,chunk)
							w.writeText(t)
					else:
						if config.CREATE_WINDOW_FOR_OUTGOING_PRIVATE_MESSAGES:
							if user[:1]!='#' and user[:1]!='&' and user[:1]!='!' and user[:1]!='+':
								w = self.gui.newPrivateWindow(user,self)
								if w:
									c = w.widget()
									t = Message(SELF_MESSAGE,self.nickname,chunk)
									c.writeText(t)
				window = self.gui.getWindow(user,self)
				if window:
					plugins.call(self.gui,"me",target=user,message=chunk,window=window,client=self)
				else:
					plugins.call(self.gui,"me",target=user,message=chunk,window=None,client=self)
				super().msg(user, chunk, length)
			else:
				# If flood protection is turned on, add the message
				# chunk to the queue, to send over time
				if config.FLOOD_PROTECTION_FOR_LONG_MESSAGES:
					m = [user,chunk]
					self.long_messages.append(m)
				else:
					# We ignore CTCP messages here, that's handled elsewhere
					if not message.startswith("\001"):
						self.gui.privmsg(self,self.nickname,user,chunk,True)

						# Write to window, if we can
						w = self.gui.getWindow(user,self)
						if w:
							if w.window_type==PRIVATE_WINDOW:
								t = Message(SELF_MESSAGE,self.nickname,chunk)
								w.writeText(t)
						else:
							if config.CREATE_WINDOW_FOR_OUTGOING_PRIVATE_MESSAGES:
								if user[:1]!='#' and user[:1]!='&' and user[:1]!='!' and user[:1]!='+':
									w = self.gui.newPrivateWindow(user,self)
									if w:
										c = w.widget()
										t = Message(SELF_MESSAGE,self.nickname,chunk)
										c.writeText(t)
					window = self.gui.getWindow(user,self)
					if window:
						plugins.call(self.gui,"me",target=user,message=chunk,window=window,client=self)
					else:
						plugins.call(self.gui,"me",target=user,message=chunk,window=None,client=self)
					super().msg(user, chunk, length)

	def notice(self, user, message, length=None):

		message_chunks = textwrap.wrap(message, width=config.IRC_MAX_PAYLOAD_LENGTH, break_long_words=True)

		for i, chunk in enumerate(message_chunks):
			if i==0:
				if not message.startswith("\001"):
					w = self.gui.getWindow(user,self)
					if w:
						t = Message(NOTICE_MESSAGE,self.nickname,message)
						w.writeText(t)

					w = self.gui.getServerWindow(self)
					if w:
						t = Message(NOTICE_MESSAGE,self.nickname,message)
						w.writeText(t)
				super().notice(user, chunk, length)
			else:
				if config.FLOOD_PROTECTION_FOR_LONG_MESSAGES:
					m = [user,chunk]
					self.long_notices.append(m)
				else:
					if not message.startswith("\001"):
						w = self.gui.getWindow(user,self)
						if w:
							t = Message(NOTICE_MESSAGE,self.nickname,message)
							w.writeText(t)

						w = self.gui.getServerWindow(self)
						if w:
							t = Message(NOTICE_MESSAGE,self.nickname,message)
							w.writeText(t)
					super().notice(user, chunk, length)

	def noticed(self, user, channel, msg):

		tok = user.split('!')
		if len(tok) >= 2:
			pnick = tok[0]
			phostmask = tok[1]

			self.gui.updateHostmask(self,pnick,phostmask)

		else:
			pnick = user
			phostmask = user

		self.gui.noticed(self,user,channel,msg)

	def receivedMOTD(self, motd):
		
		self.gui.receivedMOTD(self,motd)

	def irc_RPL_TIME(self,prefix,params):

		server = params[1]
		time = params[2]

		self.gui.gotTime(self,server,time)

	def irc_RPL_BANLIST(self,prefix,params):

		channel = params[1]
		mask = params[2]
		banner = params[3]
		timestamp = params[4]

		e = [mask,banner,timestamp]

		self.banlists[channel].append(e)

	def irc_RPL_ENDOFBANLIST(self,prefix,params):

		channel = params[1]

		banlist = []
		if channel in self.banlists:
			banlist = self.banlists[channel]
			self.banlists[channel] = []

		self.gui.gotBanlist(self,channel,banlist)

	def modeChanged(self, user, channel, mset, modes, args):
		if channel!=self.nickname:
			if "b" in modes: self.batch.append(f"MODE {channel} +b")
			if "o" in modes or "v" in modes or "a" in modes or "q" in modes or "h" in modes or "Y" in modes: self.batch.append(f"NAMES {channel}")

		largs = list(args)
		cleaned = []
		for e in largs:
			if e!=None: cleaned.append(e)
		largs = cleaned

		for m in modes:
			if mset:
				
				if channel==self.nickname: 
					self.usermodes = self.usermodes + m

				if channel in self.channelmodes:
					if not m in self.channelmodes[channel]:
						self.channelmodes[channel] = self.channelmodes[channel] + m
					else:
						continue
				else:
					self.channelmodes[channel] = m

				# Remove 'o' from channel modes
				self.channelmodes[channel] = self.channelmodes[channel].replace('o','')

				# Remove 'k' from channel modes
				self.channelmodes[channel] = self.channelmodes[channel].replace('k','')

				try:
					marg = largs.pop(0)
				except:
					marg = ''

				if m=='k':
					self.channelkeys[channel] = marg

				self.gui.setMode(self,user,channel,m,[marg])
			else:
				if channel==self.nickname: self.usermodes = self.usermodes.replace(m,'')

				if channel in self.channelmodes:
					self.channelmodes[channel] = self.channelmodes[channel].replace(m,'')

				if m=="k":
					if channel in self.channelkeys: del self.channelkeys[channel]

				try:
					marg = largs.pop(0)
				except:
					marg = ''
				
				self.gui.unsetMode(self,user,channel,m,[marg])

	def irc_RPL_CHANNELMODEIS(self, prefix, params):
		params.pop(0)
		target = params.pop(0)

		for m in params:
			if len(m)>0:
				if m[0] == "+":
					m = m[1:]

					if m=="k":
						params.pop(0)
						chankey = params.pop(0)
						self.channelkeys[target] = chankey
						self.gui.serverSetMode(self,target,m,[chankey])
						continue

					if target==self.nickname:
						self.usermodes = self.usermodes+m

					if target[:1]=='#' or target[:1]=='&' or target[:1]=='!' or target[:1]=='+':
						if target in self.channelmodes:
							if not m in self.channelmodes[target]:
								self.channelmodes[target] = self.channelmodes[target] + m
							else:
								continue
						else:
							self.channelmodes[target] = m

					self.gui.serverSetMode(self,target,m,[])

				else:
					m = m[1:]

					if m=="k":
						if target in self.channelkeys: del self.channelkeys[target]
					
					if target==self.nickname:
						self.usermodes = self.usermodes.replace(m,'')

					if target[:1]=='#' or target[:1]=='&' or target[:1]=='!' or target[:1]=='+':
						if target in self.channelmodes:
							self.channelmodes[target] = self.channelmodes[target].replace(m,'')


					# mode removed
					self.gui.serverUnsetMode(self,target,m)

	def userJoined(self, user, channel):
		if user.split('!')[0] == self.nickname:
			return

		p = user.split('!')
		if len(p)==2:
			self.gui.updateHostmask(self,p[0],p[1])
			if config.GET_BOTS_ON_CHANNEL_JOIN:
				if self.supports_bot_detection: self.do_whois.append(p[0])
		else:
			if user == self.nickname: return
			if config.GET_HOSTMASKS_ON_CHANNEL_JOIN or config.GET_BOTS_ON_CHANNEL_JOIN:
				self.do_whois.append(user)

		# Clear out duplicates
		self.do_whois = list(set(self.do_whois))

		# Request a channel userlist from the server
		self.sendLine(f"NAMES {channel}")

		self.gui.userJoined(self,user,channel)

	def userLeft(self, user, channel):

		p = user.split('!')
		if len(p)==2:
			if p[0] == self.nickname: return
			self.gui.updateHostmask(self,p[0],None)

			if p[0] in self.request_whois:
				self.request_whois.remove(p[0])

			if p[0] in self.do_whois:
				self.do_whois.remove(p[0])

		# Request a channel userlist from the server
		self.sendLine(f"NAMES {channel}")

		self.gui.userLeft(self,user,channel)

	def nickChanged(self,nick):
		old_nickname = self.nickname
		self.nickname = nick

		self.gui.nickChanged(self,False,old_nickname)

	def irc_ERR_ERRONEUSNICKNAME(self, prefix, params):
		if self.registered==False:
			# Pad out the erroneous nickname in config, and use that
			padnick = generate_randomized_nickname(self.erroneousNickFallback)
			self.setNick(padnick)
			self.gui.receivedUsingErroneous(self,padnick)

	def irc_ERR_NICKNAMEINUSE(self, prefix, params):

		if self.registered: return

		oldnick = params[1]

		if self.alternate!='':
			if self.last_tried_nickname=='':
				self.last_tried_nickname = self.alternate
				self.setNick(self.alternate)
				return
		else:
			# Alternate nicknames are optional, so if
			# our primary choice is taken, attach a random
			# number to our primary choice and try again
			if self.last_tried_nickname=='':
				self.last_tried_nickname = self.nickname+str(random.randrange(1,999))
				self.setNick(self.last_tried_nickname)
				return

		self.nick_attempts = self.nick_attempts + 1

		# Some servers don't throw the erroneous nickname
		# error, apparently (EFnet, I'm looking at you),
		# so we're going to pad out the erroneous nickname
		# fallback to a maximum of 9 characters and try that
		if self.nick_attempts>=config.REGISTRATION_NICK_ERROR_LIMIT:
			padnick = generate_randomized_nickname(self.erroneousNickFallback)
			self.setNick(padnick)
			self.gui.receivedUsingErroneous(self,padnick)
			return

		rannum = random.randrange(1,999)
		self.last_tried_nickname = self.original_nickname + str(rannum)
		self.setNick(self.last_tried_nickname)

	def userRenamed(self, oldname, newname):

		if oldname in self.request_whois:
			self.request_whois.remove(oldname)
			self.request_whois.append(newname)

		if oldname in self.do_whois:
			self.do_whois.remove(oldname)
			self.do_whois.append(newname)

		if oldname in self.bots:
			self.bots.remove(oldname)
			self.bots.append(newname)

		# Clear out duplicates
		self.do_whois = list(set(self.do_whois))

		self.gui.userRenamed(self,oldname,newname)

	def action(self, user, channel, data):
		pnick = user.split('!')[0]
		phostmask = user.split('!')[1]

		self.gui.updateHostmask(self,pnick,phostmask)

		self.gui.action(self,user,channel,data)

	def userKicked(self, kickee, channel, kicker, message):
		if kickee!=self.nickname:
			# Request a channel userlist from the server
			self.sendLine(f"NAMES {channel}")

		self.gui.userKicked(self,kickee,channel,kicker,message)

	def kickedFrom(self, channel, kicker, message):
		
		self.gui.kickedFrom(self,channel,kicker,message)

	def irc_RPL_VERSION(self, prefix, params):
		sversion = params[1]
		server = params[2]

		self.gui.gotServerVersion(self,server,sversion)

	def irc_QUIT(self,prefix,params):

		x = prefix.split('!')
		if len(x) >= 2:
			nick = x[0]
		else:
			nick = prefix
		if len(params) >=1:
			m = params[0].split(':')
			if len(m)>=2:
				msg = m[1].strip()
			else:
				msg = ""
		else:
			msg = ""

		if nick in self.bots: self.bots.remove(nick)
		if nick in self.do_whois: self.do_whois.remove(nick)
		if nick in self.request_whois: self.request_whois.remove(nick)

		self.gui.irc_QUIT(self,nick,msg)

	def irc_RPL_NAMREPLY(self, prefix, params):
		channel = params[2].casefold()
		nicklist = params[3].split(' ')
		 
		if channel in self.names:
			for nick in nicklist:
				self.names[channel].append(nick)
		else:
			self.names[channel] = nicklist

	def irc_RPL_ENDOFNAMES(self, prefix, params):

		channel = params[1].casefold()

		if channel in self.names:
			self.all_nicks[channel] = list(self.names[channel])
			self.gui.names(self,channel,self.names[channel])
			del self.names[channel]

		# Build and sort the channel and "all
		# visibile nickname" lists
		all_visible_nicknames = []
		if channel in self.all_nicks:
			cleaned = []
			for n in self.all_nicks[channel]:

				# See if the nick in the list
				# contains a hostmask, and if
				# if does, ignore it; we only
				# want the nicknames
				p = n.split('!')
				if len(p)==2:
					nick = p[0]
				else:
					nick = n

				# Strip status symbols
				nick = self.clean_nick(nick)

				# If the nickname is "us" or blank,
				# don't add it to the list
				if nick==self.nickname: continue
				if len(nick)==0: continue

				# Add to both the channel list and
				# the "all visible" nick list
				cleaned.append(nick)
				all_visible_nicknames.append(nick)

			# Sort the now "cleaned" per-channel nicklist
			self.all_nicks[channel] = sorted(cleaned,key=str.lower)

		if channel.casefold() in self.joined_channels:
			self.joined_channels.remove(channel.casefold())
			plugins.call(self,"joined",client=self,channel=channel,users=self.all_nicks[channel])

		# Add in all private chat nicks, if we're not in a channel with them
		for window in self.gui.getAllSubChatWindows(self):
				if hasattr(window,"widget"):
					c = window.widget()
					if c.window_type==PRIVATE_WINDOW:
						if not c.name in all_visible_nicknames: all_visible_nicknames.append(c.name)

		# Sort the list of all visible nicknames
		self.all_visible_nicknames = sorted(list(set(all_visible_nicknames)),key=str.lower)

		if config.GET_HOSTMASKS_ON_CHANNEL_JOIN:
			for channel in self.all_nicks:
				for u in self.all_nicks[channel]:
					if not self.gui.doesChannelHaveHostmask(self,channel,u):
						if u!=self.nickname:
							self.do_whois.append(u)

			for u in self.all_visible_nicknames:
				if u!=self.nickname:
					self.do_whois.append(u)

		if config.GET_BOTS_ON_CHANNEL_JOIN and self.supports_bot_detection:
			for u in self.all_visible_nicknames:
				if u!=self.nickname:
					self.do_whois.append(u)

		if config.GET_HOSTMASKS_ON_CHANNEL_JOIN or config.GET_BOTS_ON_CHANNEL_JOIN:
			 # Clear out duplicates
			self.do_whois = list(set(self.do_whois))

		# Remove nicks from the WHOIS requst list that have left
		for n in self.do_whois:
			if not n in self.all_visible_nicknames: self.do_whois.remove(n)

	def irc_RPL_TOPIC(self, prefix, params):
		if not params[2].isspace():
			TOPIC = params[2]
		else:
			TOPIC = ""

		channel = params[1]

		self.gui.topicChanged(self,'',channel,TOPIC)

		return irc.IRCClient.irc_RPL_TOPIC(self, prefix, params)

	def topicUpdated(self, user, channel, newTopic):

		self.gui.topicChanged(self,user,channel,newTopic)

		return irc.IRCClient.topicUpdated(self, user, channel, newTopic)

	def irc_RPL_WHOISCHANNELS(self, prefix, params):
		params.pop(0)
		nick = params.pop(0)
		channels = join_with_and(params)

		if nick in self.request_whois: return

		if nick in self.whoisdata:
			self.whoisdata[nick].channels = channels
		else:
			self.whoisdata[nick] = WhoisData()
			self.whoisdata[nick].nickname = nick
			self.whoisdata[nick].channels = channels

	def irc_RPL_WHOISUSER(self, prefix, params):
		nick = params[1]
		username = params[2]
		host = params[3]
		realname = params[5]

		if nick in self.request_whois:
			self.gui.updateHostmask(self,nick,f"{username}@{host}")
			return

		if nick in self.whoisdata:
			self.whoisdata[nick].username = username
			self.whoisdata[nick].host = host
			self.whoisdata[nick].realname = realname
		else:
			self.whoisdata[nick] = WhoisData()
			self.whoisdata[nick].nickname = nick
			self.whoisdata[nick].username = username
			self.whoisdata[nick].host = host
			self.whoisdata[nick].realname = realname

	def irc_RPL_WHOISIDLE(self, prefix, params):
		params.pop(0)
		nick = params.pop(0)
		idle_time = params.pop(0)
		signed_on = params.pop(0)

		if nick in self.request_whois: return

		if nick in self.whoisdata:
			self.whoisdata[nick].idle = idle_time
			self.whoisdata[nick].signon = signed_on
		else:
			self.whoisdata[nick] = WhoisData()
			self.whoisdata[nick].nickname = nick
			self.whoisdata[nick].idle = idle_time
			self.whoisdata[nick].signon = signed_on

	def irc_RPL_WHOISSERVER(self, prefix, params):
		nick = params[1]
		server = params[2]

		if nick in self.request_whois: return

		if nick in self.whoisdata:
			self.whoisdata[nick].server = server
		else:
			self.whoisdata[nick] = WhoisData()
			self.whoisdata[nick].nickname = nick
			self.whoisdata[nick].server = server

	def irc_RPL_WHOISOPERATOR(self,prefix,params):
		nick = params[1]
		privs = params[2]

		if nick in self.request_whois: return

		if nick in self.whoisdata:
			self.whoisdata[nick].privs = privs
		else:
			self.whoisdata[nick] = WhoisData()
			self.whoisdata[nick].nickname = nick
			self.whoisdata[nick].privs = privs

	def irc_335(self, prefix, params):
		nick = params[1]

		self.bots.append(nick)
		self.bots = list(dict.fromkeys(self.bots))
		self.gui.rerenderUserlistsNetwork(self)

		if nick in self.request_whois: return

		if nick in self.whoisdata:
			self.whoisdata[nick].bot = True
		else:
			self.whoisdata[nick] = WhoisData()
			self.whoisdata[nick].nickname = nick
			self.whoisdata[nick].bot = True

	def irc_RPL_ENDOFWHOIS(self, prefix, params):
		nick = params[1]

		if nick in self.request_whois:
			self.request_whois.remove(nick)
			return

		if nick in self.whoisdata:
			self.gui.whois(self,self.whoisdata[nick])
			del self.whoisdata[nick]

	def irc_RPL_WHOREPLY(self, prefix, params):
		channel = params[1]
		username = params[2]
		host = params[3]
		server = params[4]
		nick = params[5]
		hr = params[7].split(' ')

		if nick in self.who:
			entry = WhoData()
			entry.channel = channel
			entry.username = username
			entry.host = host
			entry.server = server
			self.who[nick].append(entry)
		else:
			self.who[nick] = []
			entry = WhoData()
			entry.channel = channel
			entry.username = username
			entry.host = host
			entry.server = server
			self.who[nick].append(entry)

	def irc_RPL_ENDOFWHO(self, prefix, params):
		nick = params[1]

		if nick in self.who:
			replies = self.who[nick]
			del self.who[nick]
			self.gui.who(self,nick,replies)

	def irc_RPL_WHOWASUSER(self, prefix, params):
		nick = params[1]
		username = params[2]
		host = params[3]
		realname = params[5]

		if nick in self.whowas:
			entry = WhoWasData()
			entry.username = username
			entry.host = host
			entry.realname = realname
			self.whowas[nick].append(entry)
		else:
			self.whowas[nick] = []
			entry = WhoWasData()
			entry.username = username
			entry.host = host
			entry.realname = realname
			self.whowas[nick].append(entry)

	def irc_RPL_ENDOFWHOWAS(self, prefix, params):
		nick = params[1]

		if nick in self.whowas:
			replies = self.whowas[nick]
			del self.whowas[nick]
			self.gui.whowas(self,nick,replies)

	def irc_INVITE(self,prefix,params):
		p = prefix.split("!")
		if len(p)==2:
			nick = p[0]
			hostmask = p[1]
		else:
			nick = prefix
			hostmask = None

		target = params[0]
		channel = params[1]

		self.gui.invited(self,prefix,channel)
		
	def irc_RPL_INVITING(self,prefix,params):
		user = params[1]
		channel = params[2]

		self.gui.inviting(self,user,channel)

	def sendLine(self,line):

		plugins.call(self.gui,"line_out",client=self,line=str(line))

		if config.WRITE_INPUT_AND_OUTPUT_TO_CONSOLE:
			serv = terminal_outgoing_data(f"{self.kwargs['server']}:{self.kwargs['port']}")
			sys.stdout.write(f"{terminal_outgoing()} {serv} {line}\n")

		if config.WRITE_INPUT_AND_OUTPUT_TO_FILE:
			try:
				self.dump_file.write(f"{int(time.time())}\t>\t{line}\n")
			except:
				pass

		return irc.IRCClient.sendLine(self, line)

	def irc_RPL_AWAY(self,user,message):
		if message:
			self.gui.gotAway(self,user,message)
		else:
			self.gui.gotBack(self,user)

	def irc_RPL_UNAWAY(self,prefix,params):
		msg = params[1]

		if self.is_away:
			self.is_away = False
			self.away_msg = ''
			self.autoaway = False
			self.gui.rerenderUserlists()
			self.gui.rerenderNickDisplay(self)
			self.gui.back(self)

		self.last_interaction = 0

	def irc_RPL_NOWAWAY(self,prefix,params):

		msg = params[1]

		if not self.is_away:
			self.is_away = True
			self.gui.rerenderUserlists()
			self.gui.rerenderNickDisplay(self)
			self.gui.away(self,msg)

		self.last_interaction = -1

	def lineReceived(self, line):
		# Decode incoming text. Servers may use different encodings.
		try:
			line2 = line.decode(self.encoding)
		except Exception:
			try:
				line2 = line.decode(self.fallback)
			except Exception:
				line2 = line.decode("CP1252", "replace")

		# Keep the original tagged line for plugins and logging.
		original_line2 = line2
		original_line = original_line2.encode("utf-8")

		# Pass the original line to plugins.
		plugins.call(self.gui, "line_in", client=self, line=original_line)

		if config.WRITE_INPUT_AND_OUTPUT_TO_CONSOLE:
			serv = terminal_incoming_data(
				f"{self.kwargs['server']}:{self.kwargs['port']}"
			)
			sys.stdout.write(
				f"{terminal_incoming()} {serv} {original_line2}\n"
			)

		if config.WRITE_INPUT_AND_OUTPUT_TO_FILE:
			try:
				self.dump_file.write(
					f"{int(time.time())}\t<\t{original_line}\n"
				)
			except Exception:
				pass

		# Parse and remove IRCv3 message tags before passing the line to Twisted.
		tags = {}
		if line2.startswith("@"):
			tag_section, separator, untagged_line = line2.partition(" ")
			if not separator:
				return  # Malformed tagged line.

			tags = self._parse_ircv3_tags(tag_section[1:])
			line2 = untagged_line

		# Twisted and the existing handlers receive the tag-free line.
		line = line2.encode("utf-8")

		# Existing away-notification handling.
		s = line2.split(" ")
		if len(s) >= 3:
			if s[1].casefold() == "away":
				nick = s[0][1:]
				s.pop(0)
				s.pop(0)
				msg = " ".join(s)[1:]
				self.irc_RPL_AWAY(nick, msg)
		elif len(s) == 2:
			if s[1].casefold() == "away":
				nick = s[0][1:]
				self.irc_RPL_AWAY(nick, None)

		# Pass named commands to Twisted.
		d = line2.split(" ")
		if len(d) >= 2:
			if d[1].isalpha():
				return irc.IRCClient.lineReceived(self, line)

		# Existing error handling for numeric replies.
		if len(d) > 1:
			command = d[1] if d[0].startswith(":") else d[0]
			if command.isdigit() and 400 <= int(command) <= 599:
				error_msg = " ".join(d[3:])

				if "must be connected" in error_msg:
					if "LIST" in error_msg:
						self.got_delayed_error = True

				if command == "569":
					self.gui.serverMessage(self, f"{error_msg}")
				else:
					self.gui.receivedError(self, command, f"{error_msg}")

		return irc.IRCClient.lineReceived(self, line)


	def _parse_ircv3_tags(self, tag_text):
		"""Parse IRCv3 tags, including their defined escape sequences."""
		tags = {}

		for item in tag_text.split(";"):
			key, has_value, value = item.partition("=")

			if not has_value:
				tags[key] = None
				continue

			decoded = []
			i = 0
			while i < len(value):
				if value[i] == "\\" and i + 1 < len(value):
					i += 1
					decoded.append({
						":": ";",
						"s": " ",
						"\\": "\\",
						"r": "\r",
						"n": "\n",
					}.get(value[i], value[i]))
				else:
					decoded.append(value[i])
				i += 1

			tags[key] = "".join(decoded)

		return tags


	# def lineReceived(self, line):

	# 	# Decode the incoming text line
	# 	# Servers may use multiple encoding types
	# 	# for lines, and this could cause problems.
	# 	# So, we try various methods to decode
	# 	try:
	# 		line2 = line.decode(self.encoding)
	# 	except:
	# 		try:
	# 			line2 = line.decode(self.fallback)
	# 		except:
	# 			line2 = line.decode("CP1252", 'replace')

	# 	# Re-encode the text line to utf-8 for all other
	# 	# IRC events (this fixes an error raised when attempting
	# 	# to get a channel list from a server)
	# 	line = line2.encode('utf-8')

	# 	# Pass the line to plugins
	# 	plugins.call(self.gui,"line_in",client=self,line=line)

	# 	if config.WRITE_INPUT_AND_OUTPUT_TO_CONSOLE:
	# 		serv = terminal_incoming_data(f"{self.kwargs['server']}:{self.kwargs['port']}")
	# 		sys.stdout.write(f"{terminal_incoming()} {serv} {line2}\n")

	# 	if config.WRITE_INPUT_AND_OUTPUT_TO_FILE:
	# 		try:
	# 			self.dump_file.write(f"{int(time.time())}\t<\t{line}\n")
	# 		except:
	# 			pass

	# 	# Hack to get away notifications
	# 	s = line.decode().split(' ')
	# 	if len(s)>=3:
	# 		if s[1].casefold()=='away':
	# 			nick = s[0][1:]
	# 			s.pop(0)
	# 			s.pop(0)
	# 			msg = ' '.join(s)[1:]
	# 			self.irc_RPL_AWAY(nick,msg)
	# 	elif len(s)==2:
	# 		if s[1].casefold()=='away':
	# 			nick = s[0][1:]
	# 			self.irc_RPL_AWAY(nick,None)

	# 	# This makes sure that "named" message type are
	# 	# passed on. Messages with numerics as a type are
	# 	# handled next
	# 	d = line2.split(" ")
	# 	if len(d) >= 2:
	# 		if d[1].isalpha(): return irc.IRCClient.lineReceived(self, line)

	# 	# Catch errors and display error messages
	# 	# This catches errors that Twisted doesn't
	# 	# "handle" normally
	# 	if len(d) > 1:
	# 		command = d[1] if d[0].startswith(':') else d[0]
	# 		if command.isdigit() and 400 <= int(command) <= 599:
	# 			error_msg = " ".join(d[3:])
	# 			if "must be connected" in error_msg:
	# 				if "LIST" in error_msg:
	# 					self.got_delayed_error = True
	# 			if command=="569":
	# 				self.gui.serverMessage(self,f"{error_msg}")
	# 			else:
	# 				self.gui.receivedError(self,command,f"{error_msg}")

	# 	return irc.IRCClient.lineReceived(self, line)

	def created(self,when):
		self.server_created = when
		self.gui.serverMessage(self,when)

	def isupport(self,options):
		self.options = options

		plugins.call(self.gui,"isupport",client=self,options=options)

		for o in options:
			p = o.split('=')
			if len(p)==2:
				if p[0].casefold()=='network':
					self.network = p[1]

		for option in options:
			if option == "BOT=B":
				self.supports_bot_detection = True
				break

		self.server_options(options)

	def irc_RPL_WELCOME(self, prefix, params):
		# Parse out our hostname from the server welcome message
		welcome_msg = params[1] if len(params) > 1 else ""
		match = re.search(r"[^\s!]+![^\s@]+@([^\s]+)", welcome_msg)
		if match:
		  self.my_hostname = match.group(1)

		super().irc_RPL_WELCOME(prefix, params)

	def clean_nick(self,nick):
		nick = nick.replace(self.admin_symbol,'')
		nick = nick.replace(self.owner_symbol,'')
		nick = nick.replace(self.op_symbol,'')
		nick = nick.replace(self.halfop_symbol,'')
		nick = nick.replace(self.protected_symbol,'')
		nick = nick.replace(self.voice_symbol,'')
		return nick

	def server_options(self,options):

		self.gui.serverMessage(self,' '.join(options))

		# Options are sent in chunks: not every option
		# will be set in each chunk

		supports = []
		maxchannels = 0
		channellen = 0
		topiclen = 0
		kicklen = 0
		awaylen = 0
		maxtargets = 0
		modes = 0
		maxmodes = []
		chanmodes = []
		prefix = []
		cmds = []
		casemapping = "none"
		nicklen = 0

		for o in options:
			if "=" in o:
				p = o.split("=")
				if len(p)>1:
					if p[0].casefold() == "maxchannels": maxchannels = int(p[1])
					if p[0].casefold() == "channellen": channellen = int(p[1])
					if p[0].casefold() == "topiclen": topiclen = int(p[1])
					if p[0].casefold() == "kicklen": kicklen = int(p[1])
					if p[0].casefold() == "awaylen": awaylen = int(p[1])
					if p[0].casefold() == "maxtargets": maxtargets = int(p[1])
					if p[0].casefold() == "modes": modes = int(p[1])
					if p[0].casefold() == "casemapping": casemapping = p[1]
					if p[0].casefold() == "nicklen": nicklen = int(p[1])

					if p[0].casefold() == "cmds":
						for c in p[1].split(","):
							cmds.append(c)

					if p[0].casefold() == "prefix":
						pl = p[1].split(")")
						if len(pl)>=2:
							pl[0] = pl[0][1:]	# get rid of prefixed (

							for i in range(len(pl[0])):
								entry = [ pl[0][i], pl[1][i] ]
								prefix.append(entry)

					if p[0].casefold() == "chanmodes":
						for e in p[1].split(","):
							chanmodes.append(e)

					if p[0].casefold() == "maxlist":
						for e in p[1].split(","):
							ml = e.split(':')
							if len(ml)==2:
								entry = [ml[0],int(ml[1])]
								maxmodes.append(entry)
			else:
				supports.append(o)

		if len(maxmodes)>0: self.maxmodes = maxmodes
		if maxchannels > 0: self.maxchannels = maxchannels
		if channellen > 0: self.channellen = channellen
		if topiclen > 0: self.topiclen = topiclen
		if kicklen > 0: self.kicklen = kicklen
		if awaylen > 0: self.awaylen = awaylen
		if maxtargets > 0: self.maxtargets = maxtargets
		if modes > 0: self.modes = modes
		if casemapping != "": self.casemapping = casemapping
		if nicklen>0: self.nicklen = nicklen

		if len(cmds)>0:
			for c in cmds:
				self.cmds.append(c)

		if len(prefix)>0:
			self.prefix = prefix
			for s in prefix:
				if s[0]=="a": self.admin_symbol = s[1]
				if s[0]=="q": self.owner_symbol = s[1]
				if s[0]=="o": self.op_symbol = s[1]
				if s[0]=="h": self.halfop_symbol = s[1]
				if s[0]=="Y": self.protected_symbol = s[1]
				if s[0]=="v": self.voice_symbol = s[1]

		if len(chanmodes)>0: self.chanmodes = chanmodes
		if len(supports)>0:
			for s in supports:
				self.supports.append(s)

		if config.SAVE_CONNECTION_HISTORY:
			# Now, since we have a successful connection, we
			# write the connection to the history in the user
			# config file

			DO_NOT_SAVE = False
			if self.gui.donotsave: DO_NOT_SAVE = True
			if config.DO_NOT_SAVE: DO_NOT_SAVE = True

			if hasattr(self,'network'):
				if self.network:
					if not DO_NOT_SAVE:
						user_history = list(user.HISTORY)

						already_in_history = False
						update_network = False
						for s in user_history:
							if s[0]==self.server:
								if s[1]==str(self.port):
									already_in_history = True
								if s[2]!=self.network:
									update_network = True

						if not already_in_history:
							if self.usessl:
								sval = 'ssl'
							else:
								sval = 'normal'
							if self.password==None:
								p = ""
							else:
								p = self.password
							entry = [ self.server,str(self.port),self.network,sval,p ]
							user_history.append(entry)
							user.HISTORY = list(user_history)
							user.save_user(user.USER_FILE)

						if update_network:
							user.HISTORY = list(user_history)
							uh = []
							for s in user_history:
								if s[0]==self.server:
									if s[1]==str(self.port):
										s[2] = self.network
								uh.append(s)
							user.HISTORY = list(uh)
							user.save_user(user.USER_FILE)

			else:
				if not DO_NOT_SAVE:
					user_history = list(user.HISTORY)

					already_in_history = False
					for s in user_history:
						if s[0]==self.server:
							if s[1]==str(self.port):
								already_in_history = True

					if not already_in_history:
						if self.usessl:
							sval = 'ssl'
						else:
							sval = 'normal'
						if self.password==None:
							p = ""
						else:
							p = self.password
						entry = [ self.server,str(self.port),config.UNKNOWN_NETWORK_NAME,sval,p ]
						user_history.append(entry)
						user.HISTORY = list(user_history)
						user.save_user(user.USER_FILE)

def objectconfig(obj,**kwargs):

	for key, value in kwargs.items():

		if key=="sasl_username":
			obj.sasl_username = value

		if key=="sasl_password":
			obj.sasl_password = value

		if key=="reconnected":
			obj.reconnected = value

		if key=="client_id":
			obj.client_id = value

		if key=="nickname":
			obj.nickname = value
		
		if key=="alternate":
			obj.alternate = value

		if key=="username":
			obj.username = value

		if key=="realname":
			obj.realname = value

		if key=="server":
			obj.server = value

		if key=="port":
			obj.port = value

		if key=="ssl":
			obj.usessl = value

		if key=="password":
			if value!=None:
				if len(value.strip())==0:
					obj.password = None
				else:
					obj.password = value
			else:
				obj.password = None

		if key=="gui":
			obj.gui = value

		if key=="reconnect":
			obj.reconnect = value

		if key=="failreconnect":
			obj.failreconnect = value

		if key=="execute_script":
			obj.execute_script = value

def connect(**kwargs):
	kwargs["client_id"] = str(uuid.uuid4())
	bot = IRC_Connection_Factory(**kwargs)
	reactor.connectTCP(kwargs["server"],kwargs["port"],bot)

def connectSSL(**kwargs):
	kwargs["client_id"] = str(uuid.uuid4())
	bot = IRC_Connection_Factory(**kwargs)
	reactor.connectSSL(kwargs["server"],kwargs["port"],bot,ssl.ClientContextFactory())

def reconnect(**kwargs):
	kwargs["client_id"] = str(uuid.uuid4())
	kwargs["reconnected"] = 0
	bot = IRC_ReConnection_Factory(**kwargs)
	reactor.connectTCP(kwargs["server"],kwargs["port"],bot)

def reconnectSSL(**kwargs):
	kwargs["client_id"] = str(uuid.uuid4())
	kwargs["reconnected"] = 0
	bot = IRC_ReConnection_Factory(**kwargs)
	reactor.connectSSL(kwargs["server"],kwargs["port"],bot,ssl.ClientContextFactory())

def regenerate_environment_variables():
	global PYTHON_VERSION
	global OS_VERSION
	global PLATFORM

	PYTHON_VERSION = f"{platform.python_version().strip()}"
	OS_VERSION = f"{platform.system().strip()} {platform.release().strip()}"
	if is_running_from_pyinstaller():
		PLATFORM = f"{OS_VERSION} + Python {PYTHON_VERSION} via PyInstaller {get_pyinstaller_version()}"
	else:
		PLATFORM = f"{OS_VERSION} + Python {PYTHON_VERSION}"

def reset_environment():
	for c in CONNECTIONS:
		CONNECTIONS[c].reset_environment()

def refresh_encoding():
	for c in CONNECTIONS:
		CONNECTIONS[c].refreshEncoding()

def new_error_nickname():
	for c in CONNECTIONS:
		if len(config.BAD_NICKNAME_FALLBACK)>=MAXIMUM_ERRONEOUS_NICKNAME_LENGTH:
			config.BAD_NICKNAME_FALLBACK = "Guest"
			config.save_settings(config.CONFIG_FILE)
		CONNECTIONS[c].erroneousNickFallback = config.BAD_NICKNAME_FALLBACK

def toggleHeartbeat():
	for c in CONNECTIONS:
		CONNECTIONS[c].toggleHeartbeat()

class IRC_Connection_Factory(protocol.ClientFactory):
	def __init__(self,**kwargs):
		self.kwargs = kwargs

	def buildProtocol(self, addr):
		bot = IRC_Connection(**self.kwargs)
		bot.factory = self
		return bot

	def clientConnectionLost(self, connector, reason):

		config.load_settings(config.CONFIG_FILE)

		# Get HTML server log dump
		html_log_dump = self.kwargs["gui"].log_dump.pop(f"{self.kwargs['client_id']}","Server log not found")
		
		if self.kwargs["client_id"] in self.kwargs["gui"].quitting:
			del self.kwargs["gui"].quitting[self.kwargs["client_id"]]
			CONNECTIONS.pop(self.kwargs["client_id"],None)
			return

		CONNECTIONS.pop(self.kwargs["client_id"],None)

		# If we're trying to exit the app without disconnecting
		# to servers, the connection will be "lost" at some point.
		# We need to make sure that all connections are closed
		# cleanly before we exit the app.
		if self.kwargs["gui"].app_exiting==True:
			if self.kwargs["gui"].connected_to_something==False:
				self.kwargs["gui"].app.quit()
			return

		if config.NOTIFY_ON_LOST_OR_FAILED_CONNECTION:
			msg = f"<b>Connection to {self.kwargs['server']}:{self.kwargs['port']} lost.</b>"
			msgBox = QMessageBox()
			msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
			msgBox.setText(msg)
			msgBox.setInformativeText(f"<small><i><code>{reason.getErrorMessage()}</code></i></small>")
			msgBox.setWindowTitle("Connection lost")
			label = msgBox.findChild(QLabel)
			if label:
				label.setWordWrap(True)
			default_button = msgBox.addButton(" Ok ", QMessageBox.AcceptRole)
			msgBox.addButton(" View server log ", QMessageBox.RejectRole)
			msgBox.setDefaultButton(default_button)

			f = default_button.font()
			f.setBold(True)
			default_button.setFont(f)
			
			rval = msgBox.exec()
			if rval == QMessageBox.RejectRole:
				self.kwargs["gui"].newLogdumpWindow(html_log_dump,f"{self.kwargs['server']}:{self.kwargs['port']}")
			else:
				return

	def clientConnectionFailed(self, connector, reason):

		config.load_settings(config.CONFIG_FILE)

		# Delete HTML server log dump
		self.kwargs["gui"].log_dump.pop(f"{self.kwargs["client_id"]}",None)
		
		if self.kwargs["client_id"] in self.kwargs["gui"].quitting:
			del self.kwargs["gui"].quitting[self.kwargs["client_id"]]
			CONNECTIONS.pop(self.kwargs["client_id"],None)
			return

		CONNECTIONS.pop(self.kwargs["client_id"],None)

		if config.PROMPT_ON_FAILED_CONNECTION:
			msg = f"Connection to {self.kwargs['server']}:{self.kwargs['port']} failed."
			self.kwargs["gui"].connectToIrcFail(msg,reason.getErrorMessage())
		else:
			if config.NOTIFY_ON_LOST_OR_FAILED_CONNECTION:
				msg = f"<b>Connection to {self.kwargs['server']}:{self.kwargs['port']} failed.</b>"

				msgBox = QMessageBox()
				msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
				msgBox.setText(msg)
				msgBox.setInformativeText(f"<small><i><code>{reason.getErrorMessage()}</code></i></small>")
				msgBox.setWindowTitle("Connection failed")
				msgBox.setStandardButtons(QMessageBox.Ok)
				label = msgBox.findChild(QLabel)
				if label:
					label.setWordWrap(True)
				msgBox.exec()

class IRC_ReConnection_Factory(protocol.ReconnectingClientFactory):
	def __init__(self,**kwargs):
		self.kwargs = kwargs

	def buildProtocol(self, addr):
		bot = IRC_Connection(**self.kwargs)
		bot.factory = self
		return bot

	def clientConnectionLost(self, connector, reason):

		config.load_settings(config.CONFIG_FILE)

		# Get HTML server log dump
		html_log_dump = self.kwargs["gui"].log_dump.pop(f"{self.kwargs['client_id']}","Server log not found")

		if not self.kwargs["client_id"] in CONNECTIONS: return

		self.kwargs["reconnected"] = CONNECTIONS[self.kwargs["client_id"]].reconnected

		if self.kwargs["client_id"] in self.kwargs["gui"].quitting:
			del self.kwargs["gui"].quitting[self.kwargs["client_id"]]
			if self.kwargs["client_id"] in self.kwargs["gui"].reconnecting:
				del self.kwargs["gui"].reconnecting[self.kwargs["client_id"]]
			CONNECTIONS.pop(self.kwargs["client_id"],None)
			return

		self.kwargs["gui"].reconnecting[self.kwargs["client_id"]] = 0

		CONNECTIONS.pop(self.kwargs["client_id"],None)

		RECONNECTION_DELAY = config.RECONNECTION_DELAY

		if config.NOTIFY_ON_REPEATED_FAILED_RECONNECTIONS:
			if self.kwargs["reconnected"]>0:
				msg = f"""
				There seems to be difficulty connecting to <b>{self.kwargs['server']}:{self.kwargs['port']}</b>.
				This may be caused by your Internet connection or your settings. You may wish to check your
				settings before attempting to reconnect."""
				msgBox = QMessageBox()
				msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
				msgBox.setText(msg)
				msgBox.setInformativeText(f"<small><i><code>{reason.getErrorMessage()}</code></i></small>")
				msgBox.setWindowTitle("Connection lost")
				default_button = msgBox.addButton(" Keep trying to reconnect ", QMessageBox.AcceptRole)
				cancel_button = msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
				msgBox.setDefaultButton(cancel_button)

				f = default_button.font()
				f.setBold(True)
				default_button.setFont(f)

				label = msgBox.findChild(QLabel)
				if label:
					label.setWordWrap(True)
				rval = msgBox.exec()
				if rval == QMessageBox.RejectRole:
					return
				else:
					self.kwargs["reconnected"] = 0
					RECONNECTION_DELAY = 0
		else:
			self.kwargs["reconnected"] = 0

		# If we're trying to exit the app without disconnecting
		# to servers, the connection will be "lost" at some point.
		# We need to make sure that all connections are closed
		# cleanly before we exit the app.
		if self.kwargs["gui"].app_exiting==True:
			if self.kwargs["gui"].connected_to_something==False:
				self.kwargs["gui"].app.quit()
			return

		if config.ASK_BEFORE_RECONNECT:
			msg = f"<b>Connection to {self.kwargs['server']}:{self.kwargs['port']} lost.</b><br><br>Try to reconnect?"
			msgBox = QMessageBox()
			msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
			msgBox.setText(msg)
			msgBox.setInformativeText(f"<small><i><code>{reason.getErrorMessage()}</code></i></small>")
			msgBox.setWindowTitle("Connection lost")
			default_button = msgBox.addButton(" Reconnect ", QMessageBox.AcceptRole)
			msgBox.addButton(" Cancel ", QMessageBox.RejectRole)
			dump_button = msgBox.addButton(" View server log ", QMessageBox.ActionRole)
			dump_button.clicked.connect(lambda a,u=html_log_dump,t=f"{self.kwargs["server"]}:{self.kwargs["port"]}": self.kwargs["gui"].newLogdumpWindow(u,t))
			msgBox.setDefaultButton(default_button)

			f = default_button.font()
			f.setBold(True)
			default_button.setFont(f)

			label = msgBox.findChild(QLabel)
			if label:
				label.setWordWrap(True)
			rval = msgBox.exec()
			if rval == QMessageBox.RejectRole:
				pass
			elif rval == QMessageBox.ActionRole:
				pass
			elif rval == QMessageBox.AcceptRole:
				self.kwargs["reconnected"] = self.kwargs["reconnected"] + 1
				if config.DELAY_AUTO_RECONNECTION:
					if self.kwargs["ssl"]:
						self.kwargs["client_id"] = str(uuid.uuid4())
						bot = IRC_ReConnection_Factory(**self.kwargs)
						reactor.callLater(RECONNECTION_DELAY, reactor.connectSSL,self.kwargs["server"],self.kwargs["port"],bot,ssl.ClientContextFactory())
					else:
						self.kwargs["client_id"] = str(uuid.uuid4())
						bot = IRC_ReConnection_Factory(**self.kwargs)
						reactor.callLater(RECONNECTION_DELAY, reactor.connectTCP,self.kwargs["server"],self.kwargs["port"],bot)
				else:
					if self.kwargs["ssl"]:
						self.kwargs["client_id"] = str(uuid.uuid4())
						bot = IRC_ReConnection_Factory(**self.kwargs)
						reactor.connectSSL(self.kwargs["server"],self.kwargs["port"],bot,ssl.ClientContextFactory())
					else:
						self.kwargs["client_id"] = str(uuid.uuid4())
						bot = IRC_ReConnection_Factory(**self.kwargs)
						reactor.connectTCP(self.kwargs["server"],self.kwargs["port"],bot)
		else:
			self.kwargs["reconnected"] = self.kwargs["reconnected"] + 1
			if config.DELAY_AUTO_RECONNECTION:
				if self.kwargs["ssl"]:
					self.kwargs["client_id"] = str(uuid.uuid4())
					bot = IRC_ReConnection_Factory(**self.kwargs)
					reactor.callLater(RECONNECTION_DELAY, reactor.connectSSL,self.kwargs["server"],self.kwargs["port"],bot,ssl.ClientContextFactory())
				else:
					self.kwargs["client_id"] = str(uuid.uuid4())
					bot = IRC_ReConnection_Factory(**self.kwargs)
					reactor.callLater(RECONNECTION_DELAY, reactor.connectTCP,self.kwargs["server"],self.kwargs["port"],bot) 
			else:
				if self.kwargs["ssl"]:
					self.kwargs["client_id"] = str(uuid.uuid4())
					bot = IRC_ReConnection_Factory(**self.kwargs)
					reactor.connectSSL(self.kwargs["server"],self.kwargs["port"],bot,ssl.ClientContextFactory())
				else:
					self.kwargs["client_id"] = str(uuid.uuid4())
					bot = IRC_ReConnection_Factory(**self.kwargs)
					reactor.connectTCP(self.kwargs["server"],self.kwargs["port"],bot)

	def clientConnectionFailed(self, connector, reason):

		if os.path.isfile(self.kwargs["server"]): return

		config.load_settings(config.CONFIG_FILE)

		# Delete HTML server log dump
		self.kwargs["gui"].log_dump.pop(f"{self.kwargs["client_id"]}",None)

		if self.kwargs["client_id"] in self.kwargs["gui"].quitting:
			del self.kwargs["gui"].quitting[self.kwargs["client_id"]]
			if self.kwargs["client_id"] in self.kwargs["gui"].reconnecting:
				del self.kwargs["gui"].reconnecting[self.kwargs["client_id"]]
			CONNECTIONS.pop(self.kwargs["client_id"],None)
			return

		CONNECTIONS.pop(self.kwargs["client_id"],None)

		if self.kwargs["client_id"] in self.kwargs["gui"].reconnecting:
			protocol.ReconnectingClientFactory.clientConnectionFailed(self, connector, reason)
		else:
			if config.PROMPT_ON_FAILED_CONNECTION:
				msg = f"Connection to {self.kwargs['server']}:{self.kwargs['port']} failed."
				self.kwargs["gui"].connectToIrcFail(msg,reason.getErrorMessage())
			else:
				if config.NOTIFY_ON_LOST_OR_FAILED_CONNECTION:
					msg = f"<b>Connection to {self.kwargs['server']}:{self.kwargs['port']} failed.</b>"
					msgBox = QMessageBox()
					msgBox.setWindowIcon(QIcon(APPLICATION_MENU_ICON))
					msgBox.setText(msg)
					msgBox.setInformativeText(f"<small><i><code>{reason.getErrorMessage()}</code></i></small>")
					msgBox.setWindowTitle("Connection failed")
					msgBox.setStandardButtons(QMessageBox.Ok)
					label = msgBox.findChild(QLabel)
					if label:
						label.setWordWrap(True)
					msgBox.exec()


