import unittest
from unittest.mock import patch

import Huntorr


def _plex_double(seen):
    class Section:
        def update(self):
            seen["updated"] = True

    class Library:
        def section(self, name):
            seen["library"] = name
            return Section()

    class FakePlex:
        def __init__(self, address, token):
            seen["plex"] = (address, token)
            self.library = Library()

    return FakePlex


class Response:
    status_code = 204
    text = ""


class MediaSyncTests(unittest.TestCase):
    def setUp(self):
        Huntorr.media_server_addresses = (
            "Plex: http://env-plex:32400, Jellyfin: http://env-jelly:8096"
        )
        Huntorr.media_server_tokens = "Plex: env-plex-token, Jellyfin: env-jelly-token"
        Huntorr.media_server_library_name = "Movies"

    def test_refresh_uses_settings_saved_in_the_ui(self):
        handler = Huntorr.DataHandler(
            Huntorr.media_server_addresses,
            Huntorr.media_server_tokens,
            Huntorr.media_server_library_name,
        )
        handler.save_settings(
            {
                "media_server_addresses": (
                    "Plex: http://saved-plex:32400, Jellyfin: http://saved-jelly:8096"
                ),
                "media_server_tokens": "Plex: saved-plex-token, Jellyfin: saved-jelly-token",
                "media_server_library_name": "Shows",
            }
        )

        seen = {}
        posts = []

        def fake_post(url, *args, **kwargs):
            posts.append(url)
            return Response()

        with (
            patch.object(Huntorr, "PlexServer", _plex_double(seen)),
            patch.object(Huntorr.requests, "post", fake_post),
        ):
            status = handler.sync_media_servers()

        self.assertEqual(seen["plex"], ("http://saved-plex:32400", "saved-plex-token"))
        self.assertEqual(seen["library"], "Shows")
        self.assertEqual(
            posts,
            ["http://saved-jelly:8096/Library/Refresh?api_key=saved-jelly-token"],
        )
        self.assertIn("Plex status: Success", status)
        self.assertIn("Jellyfin status: Success", status)

    def test_jellyfin_without_an_address_is_not_called(self):
        handler = Huntorr.DataHandler(
            "Plex: http://plex:32400",
            "Plex: plex-token, Jellyfin: jelly-token",
            "Movies",
        )
        seen = {}
        posts = []

        def fake_post(url, *args, **kwargs):
            posts.append(url)
            return Response()

        with (
            patch.object(Huntorr, "PlexServer", _plex_double(seen)),
            patch.object(Huntorr.requests, "post", fake_post),
        ):
            status = handler.sync_media_servers()

        self.assertEqual(posts, [])
        self.assertEqual(seen["plex"], ("http://plex:32400", "plex-token"))
        self.assertIn("Jellyfin status: Not required", status)


if __name__ == "__main__":
    unittest.main()
