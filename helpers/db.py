from time import time

from pymongo import AsyncMongoClient
from pymongo.errors import PyMongoError
from pymongo.server_api import ServerApi

from core.config_manager import Config
from core import LOGGER, user_data


class DbManager:
    def __init__(self):
        self._return = True
        self._conn = None
        self.db = None

    async def connect(self):
        if not Config.DATABASE_URL:
            LOGGER.warning("DATABASE_URL is empty. Running without a database.")
            self.db = None
            self._conn = None
            self._return = True
            return

        try:
            if self._conn is not None:
                await self._conn.close()

            self._conn = AsyncMongoClient(
                Config.DATABASE_URL,
                server_api=ServerApi("1")
            )
            self.db = self._conn.thezake
            self._return = False

        except PyMongoError as e:
            LOGGER.error(f"Error in DB connection: {e}")
            self.db = None
            self._return = True
            self._conn = None

    async def disconnect(self):
        self._return = True

        if self._conn is not None:
            await self._conn.close()

        self._conn = None

    async def set_pm_users(self, user_id):
        if self._return:
            return

        res = await self.db.pm_users.update_one(
            {"_id": user_id},
            {"$setOnInsert": {"added_at": time()}},
            upsert=True
        )

        if res.upserted_id is not None:
            LOGGER.info(f"New PM User Added : {user_id}")

    async def get_pm_uids(self):
        if self._return:
            return []

        return [doc["_id"] async for doc in self.db.pm_users.find({})]

    async def rm_pm_user(self, user_id):
        if self._return:
            return

        await self.db.pm_users.delete_one({"_id": user_id})

    async def update_user_data(self, user_id):
        if self._return:
            return

        data = user_data.get(user_id, {}).copy()

        if not data:
            return

        await self.db.users.update_one(
            {"_id": user_id},
            {"$set": data},
            upsert=True
        )


database = DbManager()
