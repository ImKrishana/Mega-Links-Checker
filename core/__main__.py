import os
from asyncio import to_thread
from signal import SIGINT, SIGTERM

from pyrogram.types import BotCommand

from core import LOGGER, Zake, bot_loop
from core.config_manager import Config
from core.handlers import add_handlers
from core.startup import load_user_data
from helpers.db import database
from modules.cmds import close_session
from web import start_web


def _read_restart_msg():
    with open(".restartmsg") as f:
        return tuple(map(int, f))


async def restart():
    if os.path.exists(".restartmsg"):
        chat_id, msg_id = await to_thread(_read_restart_msg)

        try:
            await Zake.edit_message_text(
                chat_id=chat_id, message_id=msg_id, text="<b><i>Restarted !</i></b>"
            )
        except Exception as e:  # noqa: BLE001
            LOGGER.error(f"Restarting ERROR - {e}")

        try:
            os.remove(".restartmsg")
        except OSError:
            pass


async def shutdown():
    for name, step in (
        ("HTTP session", close_session),
        ("web server", web_runner.cleanup if web_runner else None),
        ("database", database.disconnect),
        ("client", Zake.stop if Zake.is_connected else None),
    ):
        if step is None:
            continue

        try:
            await step()
        except Exception as e:  # noqa: BLE001
            LOGGER.error(f"Error while closing {name}: {e}")


web_runner = None

try:
    for sig in (SIGINT, SIGTERM):
        try:
            bot_loop.add_signal_handler(sig, bot_loop.stop)
        except NotImplementedError:
            pass

    bot_loop.run_until_complete(database.connect())
    bot_loop.run_until_complete(load_user_data())
    bot_loop.run_until_complete(add_handlers())
    web_runner = bot_loop.run_until_complete(start_web(Config.PORT))
    LOGGER.info(f"Wserver started - {Config.PORT}")
    bot_loop.run_until_complete(Zake.start())
    LOGGER.info(f"TheZake Client Started - @{Zake.me.username}")
    bot_loop.run_until_complete(
        Zake.set_bot_commands(
            [
                BotCommand("start", "Start the bot"),
                BotCommand("ping", "Check bot ping"),
                BotCommand("broadcast", "Broadcast message"),
                BotCommand("authorize", "Authorize chat"),
                BotCommand("unauthorize", "Unauthorize chat"),
                BotCommand("blacklist", "Blacklist user"),
                BotCommand("unblacklist", "Remove blacklist"),
                BotCommand("log", "Get bot logs"),
                BotCommand("restart", "Restart bot"),
            ]
        )
    )
    bot_loop.run_until_complete(restart())
    bot_loop.run_forever()

except KeyboardInterrupt:
    LOGGER.info("Interrupted by user")

except Exception as e:  # noqa: BLE001
    LOGGER.error(e, exc_info=True)

finally:
    bot_loop.run_until_complete(shutdown())
    LOGGER.info("Bot Stopped !")
