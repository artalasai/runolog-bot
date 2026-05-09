import os
from dataclasses import dataclass
from dotenv import load_dotenv
load_dotenv()

@dataclass
class Config:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    database_url: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///data/bot.db")
    admin_ids_raw: str = os.getenv("ADMIN_IDS", "")
    telegram_api_ip: str = os.getenv("TELEGRAM_API_IP", "")
    proxy_url: str = os.getenv("PROXY_URL", "")

    @property
    def admin_ids(self):
        if not self.admin_ids_raw: return []
        return [int(x.strip()) for x in self.admin_ids_raw.split(",") if x.strip()]

config = Config()
