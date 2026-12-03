"""discord.py refuses to start with more than 5 member-menu or 5 message-menu apps (2026-12-03: a 6th member-menu app
took the bot down for a minute). Importing bot.py here fails the same way, so this catches it before a restart."""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("INSPECT_BOT_TOKEN", "test")


class Limits(unittest.TestCase):
    def test_bot_imports_and_menus_fit(self):
        import discord
        import bot
        menus = bot.bot.tree.get_commands(type=discord.AppCommandType.user)
        msgs = bot.bot.tree.get_commands(type=discord.AppCommandType.message)
        self.assertLessEqual(len(menus), 5, [c.name for c in menus])
        self.assertLessEqual(len(msgs), 5, [c.name for c in msgs])
        self.assertLessEqual(len(bot.bot.tree.get_commands()), 100)


if __name__ == "__main__":
    unittest.main()
