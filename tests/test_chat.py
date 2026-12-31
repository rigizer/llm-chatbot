import os
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from langchain_core.runnables import RunnableLambda

from backend.chat import ChatRequest, build_graph
from backend.main import app

PAYLOAD = {
    "config": dict(lore=True, my_name="민준", partner_name="서연", my_gender="남성",
                   partner_gender="여성", my_personality="조용함",
                   partner_personality="다정함", relationship_desc="친구"),
    "user_input": "내가 준 키링 아직 가지고 있어?",
}


class ChatTest(unittest.TestCase):
    def test_chat(self):
        with TemporaryDirectory() as db, patch.dict(os.environ, {
            "OPENAI_API_KEY": "", "CHROMA_DIR": db, "RAG_TOP_K": "3",
        }), TestClient(app) as client:
            self.assertEqual(client.get("/").status_code, 200)
            self.assertGreater(client.get("/health").json()["chunks"], 0)
            data = client.post("/chat", json=PAYLOAD).json()
            self.assertEqual(data["mode"], "demo")
            self.assertIn("파란 고래", data["reply"])
            self.assertIn("키링", data["sources"][0]["excerpt"])
            custom = dict(PAYLOAD, config=dict(PAYLOAD["config"], lore=False))
            self.assertEqual(client.post("/chat", json=custom).json()["sources"], [])
            custom.update(history=[{"role": "user", "content": "나는 복숭아를 좋아해"}],
                          user_input="내가 복숭아 좋아하는 거 기억나?")
            self.assertIn("복숭아", client.post("/chat", json=custom).json()["reply"])
            for question in ["", "   ", "a" * 2001]:
                result = client.post("/chat", json=dict(PAYLOAD, user_input=question))
                self.assertEqual(result.status_code, 422)

            def fake_model(prompt):
                self.assertIn("서연", prompt.messages[0].content)
                self.assertIn("키링", prompt.messages[0].content)
                self.assertEqual(prompt.messages[1].content, "안녕")
                self.assertEqual(prompt.messages[-1].content, PAYLOAD["user_input"])
                return "항상 가지고 다녀."

            graph = build_graph(app.state.index, 3, RunnableLambda(fake_model))
            request = ChatRequest(**PAYLOAD, history=[{"role": "assistant", "content": "안녕"}])
            self.assertEqual(graph.invoke({"request": request})["reply"], "항상 가지고 다녀.")
