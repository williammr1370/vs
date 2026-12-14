import unittest
from unittest.mock import Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from googleapiclient.errors import HttpError

from app.routers import video_search


class VideoSearchTests(unittest.TestCase):
    def setUp(self):
        video_search._cache.clear()
        video_search._attempts.clear()
        video_search._pending.clear()
        self.addCleanup(video_search._cache.clear)
        self.addCleanup(video_search._attempts.clear)
        self.addCleanup(video_search._pending.clear)
        app = FastAPI()
        app.include_router(video_search.router)
        self.client = TestClient(app)

    def search(self, artist="Artista", song="Canción"):
        return self.client.get("/api/videos/search", params={"artist": artist, "song": song})

    @patch.object(video_search, "get_youtube_client")
    def test_search_preserves_order_and_distinguishes_zero_from_missing(self, connect):
        youtube = connect.return_value
        a, b = "AAAAAAAAAAA", "BBBBBBBBBBB"
        search = youtube.search.return_value.list
        search.return_value.execute.return_value = {
            "items": [{"id": {"videoId": i}} for i in [a, b, a]],
        }
        details = youtube.videos.return_value.list
        details.return_value.execute.return_value = {
            "items": [
                {"id": b, "snippet": {"title": "En vivo"}, "statistics": {"viewCount": "120"}},
                {"id": a, "snippet": {"title": "A &amp; B", "channelTitle": "Canal"},
                 "statistics": {"viewCount": "0", "likeCount": "5", "commentCount": "0"}},
            ],
        }

        response = self.search("  Artista ", "La    Canción")
        self.assertEqual(response.status_code, 200)
        videos = response.json()["videos"]
        self.assertEqual([video["video_id"] for video in videos], [a, b])
        self.assertEqual((videos[0]["title"], videos[0]["views"], videos[0]["likes"], videos[0]["comments"]),
                         ("A & B", 0, 5, 0))
        self.assertIsNone(videos[1]["likes"])
        search.assert_called_once_with(part="snippet", q="Artista La Canción", type="video",
                                       order="relevance", maxResults=15)
        details.assert_called_once_with(part="snippet,statistics", id=f"{a},{b}")
        self.assertEqual(self.search("artista", "la canción").json(), response.json())
        search.assert_called_once()

    @patch.object(video_search, "get_youtube_client")
    def test_empty_result_skips_details(self, connect):
        youtube = connect.return_value
        youtube.search.return_value.list.return_value.execute.return_value = {"items": []}
        self.assertEqual(self.search().json(), {"videos": []})
        youtube.videos.assert_not_called()

    @patch.object(video_search, "_fetch")
    def test_validates_inputs(self, fetch):
        self.assertEqual(self.search("   ").status_code, 422)
        self.assertEqual(self.search(song="x" * 121).status_code, 422)
        fetch.assert_not_called()

    @patch.object(video_search, "_DAILY_SEARCH_LIMIT", 1)
    @patch.object(video_search, "_fetch", return_value=[])
    def test_caps_upstream_calls_but_serves_cached_results(self, fetch):
        self.assertEqual(self.search().status_code, 200)
        self.assertEqual(self.search(song="Otra").status_code, 429)
        self.assertEqual(self.search().status_code, 200)
        fetch.assert_called_once()

    @patch.object(video_search, "_fetch")
    def test_provider_error_is_sanitized_and_can_be_retried(self, fetch):
        fetch.side_effect = [HttpError(Mock(status=403, reason="Denied"), b'{}',
                                       uri="https://example.invalid/?key=not-a-real-secret"), []]
        response = self.search()
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("not-a-real-secret", response.text)
        self.assertEqual(self.search().status_code, 200)
