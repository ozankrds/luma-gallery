import json
import sqlite3


class LocalRepository:
    def __init__(self, directory):
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / "gallery.db"
        with self.connect() as connection:
            connection.execute("CREATE TABLE IF NOT EXISTS photos (id TEXT PRIMARY KEY, data TEXT NOT NULL)")

    def connect(self):
        return sqlite3.connect(self.path, timeout=15)

    def create(self, photo):
        with self.connect() as connection:
            connection.execute("INSERT INTO photos VALUES (?, ?)", (photo["id"], json.dumps(photo)))

    def get(self, photo_id):
        with self.connect() as connection:
            row = connection.execute("SELECT data FROM photos WHERE id = ?", (photo_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def list(self, owner):
        with self.connect() as connection:
            rows = connection.execute("SELECT data FROM photos").fetchall()
        return sorted((photo for row in rows if (photo := json.loads(row[0]))["owner"] == owner
                       and photo["status"] != "deleted"), key=lambda photo: photo["created_at"], reverse=True)

    def update(self, photo_id, changes):
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT data FROM photos WHERE id = ?", (photo_id,)).fetchone()
            if not row:
                return False
            photo = json.loads(row[0])
            if photo["status"] == "deleted":
                return False
            photo.update(changes)
            connection.execute("UPDATE photos SET data = ? WHERE id = ?", (json.dumps(photo), photo_id))
        return True


class FirestoreRepository:
    def __init__(self, project):
        from google.cloud import firestore
        self.client = firestore.Client(project=project)
        self.collection = self.client.collection("photos")

    def create(self, photo):
        self.collection.document(photo["id"]).create(photo)

    def get(self, photo_id):
        snapshot = self.collection.document(photo_id).get()
        return snapshot.to_dict() if snapshot.exists else None

    def list(self, owner):
        from google.cloud.firestore_v1.base_query import FieldFilter
        photos = [snapshot.to_dict() for snapshot in self.collection.where(
            filter=FieldFilter("owner", "==", owner)).limit(200).stream()]
        return sorted((photo for photo in photos if photo["status"] != "deleted"),
                      key=lambda photo: photo["created_at"], reverse=True)

    def update(self, photo_id, changes):
        from google.cloud import firestore
        reference = self.collection.document(photo_id)

        @firestore.transactional
        def apply(transaction):
            snapshot = reference.get(transaction=transaction)
            if not snapshot.exists or snapshot.get("status") == "deleted":
                return False
            transaction.update(reference, changes)
            return True

        return apply(self.client.transaction())
