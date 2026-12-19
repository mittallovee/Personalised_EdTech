# Storage dashboard (M13 13a and 13b, G-10)

`GET /api/v1/storage` tells an Owner or admin how much space the coaching's uploads and pictures take.
It is **read-only** and shows only what the database knows (M13-D2). It never asks the cloud store.

## The Storage screen (13b)

**Admin, Storage** (`/admin/storage`) shows the same answer to Owners and admins: four totals (counted in all,
uploaded originals, page pictures, question pictures), a yellow line when some pages are **not counted yet**, the
server's note about what is left out, and a table of the largest uploaded originals with their size, page pictures,
**questions made**, who sent them and when. When the coaching has more originals than the list holds, the screen says
"Showing the 50 largest of N originals". Nothing on it changes anything; deleting an original is 13c, behind a flag.

Faculty do not see the menu link. If they open the address they get "Only the Owner and admins may see storage",
and the API refuses them anyway (`PERMISSION_DENIED`).

| Part | Where the number comes from |
|---|---|
| Originals | `ingest_files.byte_size`: the file exactly as it was sent |
| Page pictures | `ingest_pages.image_bytes` (migration 0067): the page picture, its thumbnail and its figure crops |
| Question pictures | `assets.byte_size` of the coaching's pictures |
| `files` | The originals taking most space (the original plus its counted pages), largest first, with **how many questions were made from each** (accepted candidates). `limit` 1 to 200, default 50 |

**Not counted:** old versions of a file that the cloud store keeps for 30 days, and backups. The answer says so in `note`.

## Pages made before sizes were kept

A page made before migration 0067 has `image_bytes` **NULL**, which means "not counted", never zero. The answer lists
them as `pages_not_counted` and leaves them out of `bytes`, so the total is a floor, not a guess. Count them once
after the deploy that carries 0067:

```bash
docker compose run --rm migrate qbank measure-pages
```

It reads each stored picture once, in batches of 200 pages, one coaching after another. It is safe to repeat (it only
touches pages still not counted) and changes nothing else. A picture missing from storage counts as zero bytes.

## Permissions

`VIEW_STORAGE`: Owner, admins, and a platform admin acting in the coaching. Faculty get `PERMISSION_DENIED`.
One coaching never sees another's numbers (row-level security; tested with two coachings).
