import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from orbit_pet.core import Config, Memory, OllamaClient, OllamaError, build_messages, validate_endpoint


class FakeOllama(BaseHTTPRequestHandler):
    requests = []
    redirect_target = None

    def log_message(self, *_):
        pass

    def respond(self, payload, status=200):
        raw = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path == "/api/tags":
            self.respond({"models":[{"name":"llama3.1:8b"},{"name":"qwen2.5:14b"},{"name":"gemma:cloud"}]})
        elif self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", self.redirect_target)
            self.end_headers()
        else:
            self.respond({"error":"Not found"},404)

    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.requests.append(body)
        if body["model"] == "missing":
            self.respond({"error":"model not found"},404)
        elif body["model"] == "empty":
            self.respond({"message":{"content":""}})
        else:
            self.respond({"message":{"role":"assistant","content":"Hello from the test model!"}})


class CoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0), FakeOllama)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.url=f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def test_endpoint(self):
        self.assertEqual(validate_endpoint("http://localhost:11434/"),"http://127.0.0.1:11434")
        for url in ["https://localhost:11434","http://example.com","http://127.0.0.1@evil.test","http://localhost/api","http://localhost?x=y"]:
            with self.subTest(url=url),self.assertRaises(ValueError):
                validate_endpoint(url)

    def test_config(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"settings.json"
            config=Config(name="Nova",model="qwen2.5:14b",context_messages=200)
            config.save(path)
            self.assertEqual(Config.load(path).name,"Nova")
            self.assertEqual(Config.load(path).context_messages,40)
            path.write_text("[]")
            with self.assertRaises(ValueError):
                Config.load(path)
        with self.assertRaises(ValueError):
            Config(model="test:120b-cloud").validate()

    def test_memory_roundtrip_clear(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"memory.db"
            mem=Memory(path)
            mem.add("user","Hello")
            mem.add("assistant","Hi")
            mem.remember("Likes robots")
            mem.remember("Likes robots")
            mem.close()
            mem=Memory(path)
            self.assertEqual(mem.history(1),[{"role":"assistant","content":"Hi"}])
            self.assertEqual(mem.notes(),["Likes robots"])
            mem.clear()
            self.assertEqual(mem.history(),[])
            self.assertEqual(mem.notes(),[])
            mem.close()

    def test_prompt(self):
        messages=build_messages(Config(),[{"role":"user","content":"hey"}],["likes robots"],"CPU 12%")
        self.assertIn("CPU 12%",messages[0]["content"])
        self.assertIn("likes robots",messages[0]["content"])
        self.assertEqual(messages[-1]["content"],"hey")

    def test_ollama_chat_and_list(self):
        client=OllamaClient(self.url)
        self.assertEqual(client.models(),["llama3.1:8b","qwen2.5:14b"])
        self.assertEqual(client.chat("llama3.1:8b",[{"role":"user","content":"hello"}]),"Hello from the test model!")
        self.assertIs(FakeOllama.requests[-1]["stream"],False)

    def test_ollama_errors(self):
        client=OllamaClient(self.url)
        for model in ["missing","empty","test:cloud"]:
            with self.subTest(model=model),self.assertRaises(OllamaError):
                client.chat(model,[])
        FakeOllama.redirect_target=self.url+"/api/tags"
        with self.assertRaises(OllamaError):
            client._request("/redirect")

    def test_proxy_ignored(self):
        with patch.dict("os.environ",{"HTTP_PROXY":"http://127.0.0.1:1","NO_PROXY":""}):
            self.assertEqual(OllamaClient(self.url).models()[0],"llama3.1:8b")


if __name__=="__main__":
    unittest.main()
