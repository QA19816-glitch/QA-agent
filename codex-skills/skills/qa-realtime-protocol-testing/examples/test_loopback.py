"""Exercise three real transports on 127.0.0.1 with synthetic events."""

import threading
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.request import ProxyHandler, Request, build_opener

import grpc
from websockets.sync.client import connect
from websockets.sync.server import serve


def test_websocket():
    def echo(ws):
        ws.send(ws.recv(timeout=3))

    with serve(echo, "127.0.0.1", 0) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with connect(
                f"ws://127.0.0.1:{server.socket.getsockname()[1]}",
                proxy=None,
                open_timeout=3,
            ) as client:
                client.send("event-1")
                assert client.recv(timeout=3) == "event-1"
        finally:
            server.shutdown()


def test_sse_resume():
    class Events(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            event = int(self.headers.get("Last-Event-ID", "0")) + 1
            self.wfile.write(f"id: {event}\ndata: demo\n\n".encode())

    with HTTPServer(("127.0.0.1", 0), Events) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            opener = build_opener(ProxyHandler({}))
            for i in (0, 1):
                req = Request(
                    f"http://127.0.0.1:{server.server_port}/events",
                    headers={"Last-Event-ID": str(i)},
                )
                with opener.open(req, timeout=3) as response:
                    assert response.headers.get_content_type() == "text/event-stream"
                    assert response.readline().strip() == f"id: {i + 1}".encode()
        finally:
            server.shutdown()


def test_grpc_server_stream():
    with ThreadPoolExecutor(max_workers=2) as pool:
        server = grpc.server(pool)
        method = grpc.unary_stream_rpc_method_handler(
            lambda data, ctx: iter([data, b"done"])
        )
        server.add_generic_rpc_handlers(
            (grpc.method_handlers_generic_handler("demo", {"Events": method}),)
        )
        port = server.add_insecure_port("127.0.0.1:0")
        server.start()
        try:
            with grpc.insecure_channel(f"127.0.0.1:{port}") as channel:
                call = channel.unary_stream("/demo/Events")(b"first", timeout=3)
                assert list(call) == [b"first", b"done"]
                assert call.code() == grpc.StatusCode.OK
        finally:
            server.stop(0).wait()
