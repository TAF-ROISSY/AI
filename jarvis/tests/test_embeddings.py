import io
import json
import unittest
from unittest.mock import Mock

from jarvis.server.embeddings import LocalEmbeddings, configured_embeddings


class EmbeddingTest(unittest.TestCase):
    def test_only_local_opt_in_and_bounded_batch(self):
        self.assertIsNone(configured_embeddings({}))
        with self.assertRaises(ValueError):
            configured_embeddings({"JARVIS_LOCAL_EMBEDDING_MODEL": "fixture"})
        with self.assertRaises(ValueError):
            LocalEmbeddings("fixture:cloud")
        network = Mock()
        network.open.return_value = io.BytesIO(b'{"embeddings":[[1,0],[0,1]]}')
        self.assertEqual(LocalEmbeddings("fixture", opener=network).batch(["a", "b"]), [[1, 0], [0, 1]])
        request = network.open.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/embed")
        self.assertEqual(json.loads(request.data)["input"], ["a", "b"])
