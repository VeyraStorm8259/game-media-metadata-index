from media_index_service import MediaAsset, index_asset


class MetadataClient:
    def image_metadata(self, image: dict[str, str]) -> dict[str, object]:
        assert image == {"image_id": "player-upload-17"}
        return {"width": 1920, "height": 1080, "format": "png"}


def test_large_supported_image_is_publishable_from_metadata() -> None:
    result = index_asset(MetadataClient(), MediaAsset("p-7", "event-4", {"image_id": "player-upload-17"}))
    assert result.moderation_queue == "publish"
    assert (result.width, result.height, result.format) == (1920, 1080, "png")
