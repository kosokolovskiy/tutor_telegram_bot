import requests
from telegram.ext import ApplicationBuilder, CommandHandler
from telegram.helpers import escape_markdown
import configparser
import os
import logging
import sys
from typing import Optional


class IniDirectory:
    """Who is who: student username <-> Telegram chat_id, plus the admin's chat_id.

    Default source — creds.ini ([USERS] name = chat_id, [ID_USERS] chat_id = name).
    The bot can replace it with its own source (e.g. a database table with this file
    as a fallback): ``MyBot.directory = MyDirectory()`` — any object with the same
    three methods.
    """

    CREDS_PATH = "/home/ubuntu/tutor_bot/creds.ini"

    def _config(self) -> configparser.ConfigParser:
        config = configparser.ConfigParser()
        config.read(self.CREDS_PATH)
        return config

    def admin_id(self) -> int:
        return int(self._config()["USERS"]["admin"])

    def name_by_chat(self, chat_id: int) -> Optional[str]:
        config = self._config()
        if config.has_section("ID_USERS") and str(chat_id) in config["ID_USERS"]:
            return config["ID_USERS"][str(chat_id)]
        if config.has_section("USERS"):
            for name, value in config["USERS"].items():
                if value.strip() == str(chat_id):
                    return name
        return None

    def chat_by_name(self, name: str) -> Optional[int]:
        config = self._config()
        if config.has_section("USERS") and name.lower() in config["USERS"]:
            return int(config["USERS"][name.lower()])
        return None


class MyBot:

    directory = IniDirectory()

    @staticmethod
    def send_notification(username, chat_id, api_url=None):
        if api_url:
            message = f'Homework is added successfully for {username}'
            requests.post(api_url, data={'chat_id': chat_id, 'text': message})
        else:
            print("Chat ID is not found!")

    @staticmethod
    def send_notification_free(chat_id, api_url, message):
        if api_url:
            requests.post(api_url, data={'chat_id': chat_id,
                                         'text': message,
                                         'parse_mode': 'MarkdownV2'
                                         })
        else:
            print("Chat ID is not found!")


    @staticmethod
    async def get_id(update, context):
        chat_id = update.effective_chat.id
        await context.bot.send_message(chat_id=chat_id, text=f'Your chat_id: {chat_id}')

    @staticmethod
    def get_admin_id() -> int:
        return int(MyBot.directory.admin_id())


    @staticmethod
    def get_name_by_id(id: str) -> str:
        name = MyBot.directory.name_by_chat(int(id))
        if name is None:
            raise KeyError(id)
        return name

    @staticmethod
    def get_id_by_name(name: str) -> int:
        chat_id = MyBot.directory.chat_by_name(name)
        if chat_id is None:
            raise KeyError(name)
        return int(chat_id)


    @staticmethod
    async def check(update, context):
        chat_id = update.effective_chat.id
        if chat_id != MyBot.get_admin_id():
            message = context.bot_data.get(f"custom_message_{chat_id}", "✅ Everything is done, take your time")
            logging.info(f"Chat ID: {chat_id}")
            logging.info(f"Message: {message}")
            try:
                message_admin = f'Tasks for {MyBot.get_name_by_id(str(chat_id))}\n{message}'
            except Exception as e:
                logging.warning(e)
                message_admin = 'TEST\n' + message
            await context.bot.send_message(chat_id=chat_id, text=message, parse_mode='MarkdownV2')
        elif chat_id == MyBot.get_admin_id() and context.args:
            student_name = context.args[0].strip().lower()
            try:
                message_admin = context.bot_data.get(f"custom_message_{MyBot.get_id_by_name(student_name)}", "✅ Everything is done, take your time")
            except KeyError:
                message_admin = None
        else:
            message_admin = context.bot_data.get(f"custom_message_{chat_id}", "✅ Everything is done, take your time")

        if not message_admin:
            message_admin = 'User not Found'

        await context.bot.send_message(chat_id=MyBot.get_admin_id(), text=message_admin, parse_mode='MarkdownV2')

    @staticmethod
    def send_formatted_message(app, chat_id, message):
        key = f"custom_message_{chat_id}"
        app.bot_data[key] = message



    @staticmethod
    def run_bot(token):
        print("Starting Telegram bot...")
        app = ApplicationBuilder().token(token).build()
        app.add_handler(CommandHandler('get_id', MyBot.get_id))
        app.add_handler(CommandHandler('check', MyBot.check))
        return app
