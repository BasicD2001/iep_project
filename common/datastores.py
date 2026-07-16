import redis as redis_lib
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from waiting import retry_until_ready


def connect_mongo(uri, database_name):
    def factory():
        client = MongoClient(uri, serverSelectionTimeoutMS=2000)
        client.admin.command("ping")
        return client

    client = retry_until_ready(factory, exceptions=(PyMongoError,))
    return client[database_name]


def connect_redis(host, port):
    def factory():
        client = redis_lib.Redis(host=host, port=port, decode_responses=True)
        client.ping()
        return client

    return retry_until_ready(factory, exceptions=(redis_lib.RedisError,))
