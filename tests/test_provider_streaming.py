import asyncio
import unittest

try:
    import httpx
    from backend.providers.openai_provider import OpenAICompatibleProvider
except ImportError:
    httpx = None
    OpenAICompatibleProvider = None


@unittest.skipIf(httpx is None, "httpx is not installed")
class ProviderStreamingTests(unittest.TestCase):
    def test_openai_compatible_stream_yields_incremental_deltas(self):
        chunks = [
            'data: {"choices":[{"delta":{"content":"hello"}}]}\n\n',
            'data: {"choices":[{"delta":{"content":" world"}}]}\n\n',
            'data: [DONE]\n\n',
        ]

        def respond(request):
            self.assertEqual(request.url.path, "/v1/chat/completions")
            self.assertTrue(request.read().find(b'"stream":true') >= 0)
            return httpx.Response(200, text="".join(chunks))

        provider = OpenAICompatibleProvider(
            "https://provider.invalid/v1", "test", transport=httpx.MockTransport(respond))

        async def collect():
            return [part async for part in provider.stream([{"role": "user", "content": "hi"}], "test-model")]

        self.assertEqual(asyncio.run(collect()), ["hello", " world"])


if __name__ == "__main__":
    unittest.main()
