from copy import deepcopy
from types import SimpleNamespace

from bson import ObjectId
from pymongo.errors import DuplicateKeyError


class FakeCursor:
    def __init__(self, documents):
        self.documents = list(documents)

    def sort(self, key, direction):
        self.documents.sort(key=lambda item: item.get(key), reverse=direction < 0)
        return self

    def skip(self, count):
        self.documents = self.documents[count:]
        return self

    def limit(self, count):
        self.documents = self.documents[:count]
        return self

    async def to_list(self, length=None):
        return deepcopy(self.documents if length is None else self.documents[:length])


class FakeCollection:
    def __init__(self):
        self.documents = []

    async def create_index(self, *args, **kwargs):
        return "fake-index"

    async def insert_one(self, document):
        if "email" in document and any(
            stored.get("email") == document["email"] for stored in self.documents
        ):
            raise DuplicateKeyError("duplicate key")
        document = deepcopy(document)
        document.setdefault("_id", ObjectId())
        if any(stored["_id"] == document["_id"] for stored in self.documents):
            raise DuplicateKeyError("duplicate key")
        self.documents.append(document)
        return SimpleNamespace(inserted_id=document["_id"])

    def find(self, query=None):
        return FakeCursor(
            [
                stored
                for stored in self.documents
                if _matches(stored, query or {})
            ]
        )

    async def find_one(self, query):
        for stored in self.documents:
            if _matches(stored, query):
                return deepcopy(stored)
        return None

    async def count_documents(self, query):
        return sum(_matches(stored, query) for stored in self.documents)

    async def update_one(self, query, update):
        for stored in self.documents:
            if _matches(stored, query):
                stored.update(deepcopy(update.get("$set", {})))
                return SimpleNamespace(matched_count=1, modified_count=1)
        return SimpleNamespace(matched_count=0, modified_count=0)

    async def delete_one(self, query):
        for index, stored in enumerate(self.documents):
            if _matches(stored, query):
                del self.documents[index]
                return SimpleNamespace(deleted_count=1)
        return SimpleNamespace(deleted_count=0)

    async def delete_many(self, query):
        retained = [
            stored for stored in self.documents if not _matches(stored, query)
        ]
        deleted = len(self.documents) - len(retained)
        self.documents = retained
        return SimpleNamespace(deleted_count=deleted)


class FakeDatabase:
    def __init__(self):
        self.collections = {}

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        if name not in self.collections:
            self.collections[name] = FakeCollection()
        return self.collections[name]


def _matches(document, query):
    for key, expected in query.items():
        actual = document.get(key)
        if isinstance(expected, dict) and "$in" in expected:
            if actual not in expected["$in"]:
                return False
        elif actual != expected:
            return False
    return True
