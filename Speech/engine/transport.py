"""A narrow, same-user local pipe for the active desktop player."""
import hmac
import json
import os
import secrets

from PySide6.QtCore import QTimer
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from ..native import require
from .api import METHODS
from .library import dump

LIMIT = 8192


class PlayerPipe:
    def __init__(self, folder, control, validator=None):
        self.file = folder / "live.json"
        self.control = control
        self.validator = validator or METHODS["player"][3].is_valid
        self.server = QLocalServer()
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.setMaxPendingConnections(4)
        self.server.newConnection.connect(self.accept)
        self.token = secrets.token_hex(32)
        name = "SpeechEngine-" + secrets.token_hex(12)
        require(self.server.listen(name), "Could not open the local player pipe")
        tmp = folder / (name + ".tmp")
        with tmp.open("xb") as f:
            f.write(dump(dict(name=name,token=self.token)).encode())
        os.replace(tmp, self.file)
        self.clients = set()

    def accept(self):
        while self.server.hasPendingConnections():
            client = self.server.nextPendingConnection()
            if len(self.clients)>=8:
                client.abort()
                client.deleteLater()
                continue
            self.clients.add(client)
            client.setReadBufferSize(LIMIT+1)
            timer = QTimer(client)
            timer.setSingleShot(True)
            timer.timeout.connect(client.abort)
            timer.start(3000)
            client.disconnected.connect(lambda c=client: self.release(c))
            client.readyRead.connect(lambda c=client: self.read(c))
            self.read(client)

    def release(self, client):
        self.clients.discard(client)
        client.deleteLater()

    def read(self, client):
        if client.bytesAvailable()>LIMIT:
            client.abort()
            return
        if not client.canReadLine():
            return
        try:
            packet = json.loads(bytes(client.readLine()))
            require(hmac.compare_digest(packet["token"], self.token), "Wrong session")
            data = packet["args"]
            require(self.validator(data), "Invalid player operation")
            reply = {"result":self.control(**data)}
        except Exception as exc:
            reply = {"error":str(exc)[:200]}
        client.write((dump(reply)+"\n").encode())
        client.disconnectFromServer()

    def close(self):
        self.server.close()
        for client in tuple(self.clients):
            client.abort()
        try:
            if json.loads(self.file.read_bytes()).get("token")==self.token:
                self.file.unlink()
        except (OSError,ValueError):
            pass


def command(folder, args):
    from .excerpt import ensure_application
    path = folder / "live.json"
    require(path.is_file() and path.stat().st_size<512, "Open the Speech Engine desktop listener first")
    app = ensure_application()
    endpoint = json.loads(path.read_bytes())
    name = endpoint["name"]
    require(name.startswith("SpeechEngine-") and name[len('SpeechEngine-'):].isalnum(), "Invalid player name")
    client = QLocalSocket()
    client.setReadBufferSize(LIMIT+1)
    client.connectToServer(name)
    require(client.waitForConnected(1600), "Speech Engine listener is unavailable")
    client.write((dump(dict(token=endpoint["token"],args=args))+"\n").encode())
    client.flush()
    while not client.canReadLine():
        require(client.bytesAvailable()<=LIMIT and client.waitForReadyRead(3000), "Listener timeout")
    reply = json.loads(bytes(client.readLine()))
    require("result" in reply, reply.get("error","Unexpected listener reply"))
    return reply["result"]
