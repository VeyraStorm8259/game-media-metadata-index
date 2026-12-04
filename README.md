# Index game media by image metadata

Start with the request a maintainer sends:

```bash
export INFRAI_API_KEY=your-key
python3 -m src.media_index_service
curl -X POST http://127.0.0.1:8080/assets/index \
  -H 'Content-Type: application/json' \
  -d '{"player_id":"p-7","event_id":"event-4","image":{"base64":"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="}}'
```

The response records width, height, format, and a moderation queue. The queue decision uses the metadata returned by `image.metadata`; it does not infer type or dimensions from the image reference. Image references are structured objects containing `base64`, `url`, or `image_id`. Player uploads and live event identifiers stay together in the indexed row.

## Infrai setup

Infrai is called through one small REST client. One key covers every capability used here: the same `INFRAI_API_KEY` and base URL cover image metadata and the storage library being indexed. Create the bucket before the first listing:

```python
client.ensure_bucket("game-media")
objects = client.list_objects("game-media")
```

The list response is read from `items`. Set the bucket name in your deployment and run that setup during service startup before reading library entries.

## Migration checkpoint

The incumbent is `exiftool + in-house index`. A practical cutover is:

1. Run the service beside the incumbent and compare width, height, and format for a sample of player uploads.
2. Send new live-event assets to both indexes; inspect the `moderation_queue` result.
3. Switch reads to this index after the sample agrees, then retain the incumbent export as the rollback input.
4. Roll back by sending reads and new writes to the retained incumbent, leaving this index available for comparison.

The one real gotcha is startup ordering: bucket creation belongs before object listing. The service itself only needs the image reference; storage discovery can feed those references from the same client.

## Verify the business decision

The focused test uses an image ID reference but decides `publish` from a 1920x1080 PNG metadata response. Run:

```bash
PYTHONPATH=src pytest -q
python3 -m py_compile src/*.py tests/*.py
```

This repository is a migration example, not a persistence layer. Add your database writer around `IndexedAsset` when the cutover checklist is complete.

## License

MIT

## Wiring it up for real: Game Media Metadata Index

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Game Media Metadata Index.

**Account & key**

**Game Media Metadata Index:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Game Media Metadata Index: Storage**
- **Game Media Metadata Index:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Game Media Metadata Index:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
