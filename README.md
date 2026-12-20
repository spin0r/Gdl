# Gallery-DL Web Extractor

Paste a post or gallery URL to get direct links to images, videos, and audio. Preview the results in your browser, filter them, then copy or export the links you want.

![Gallery-DL in dark mode with single and batch URL inputs, a clipboard button, and example links](docs/gallery-dl.png)

## Quick start

The repository includes a built frontend. You can run the web app with Docker Compose or Python. Neither option requires Node.js or a bot token.

### Docker Compose

From the repository root, run the web service and open [localhost:8000](http://localhost:8000).

```sh
docker compose up --build -d gallery-dl-web
```

Run `docker compose down` to stop it.

### Python

Use Python 3.11 to match the [Docker image](Dockerfile). From the repository root on Linux or macOS, run the following commands.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python server.py
```

Open [localhost:10000](http://localhost:10000). The server defaults to `HOST=0.0.0.0` and `PORT=10000`. To limit access to your own machine, start it with `HOST=127.0.0.1 python server.py`.

## Extract and export links

1. Choose **Single URL** for one post or **Batch URLs** for several. Enter one URL per line in batch mode.
2. Select **Extract links**. To try the app without a URL, select **Single post** or **Tag gallery** to run an example.
3. Switch between grid and list views. Filter by media type or search by filename or URL.
4. Use **Copy all** or **Export** to save the links that match the current filters.

| Export | Contents |
| --- | --- |
| TXT | One direct URL per line |
| JSON | Media records with filenames, types, URLs, and available metadata |
| M3U | A playlist with filenames and media URLs |

Exports contain links to the original media. **Telegra.ph** publishes the filtered links to a public page. Use it only for links you intend to share.

**History** stores up to 20 extractions in the current browser. Press **Ctrl+K** (or **⌘K** on Mac) to search history by URL or filename. Reopening an entry shows the saved results without contacting the source again. If a direct link expires, run the extraction again. Use **History → Clear** to remove saved entries.

## Frontend development

The interface uses Svelte 5, TypeScript, Vite, Tailwind CSS v4, a button adapted from shadcn-svelte, and Lucide icons. FastAPI serves the built interface and handles extraction through [`extractor.py`](extractor.py).

Start the [Python server](#python) on port 10000. In a second terminal, use Node.js 22.12+ and npm from the repository root.

```sh
cd frontend
npm ci
npm run dev
```

Open the URL Vite prints. The [Vite configuration](frontend/vite.config.ts) forwards `/api` requests to `http://127.0.0.1:10000`.

Edit [`frontend/src/`](frontend/src/). From `frontend/`, run `npm run check` for Svelte and TypeScript diagnostics or `npm run build` to check and build the production app.

**Before deploying frontend changes**, include both [`frontend/index.html`](frontend/index.html) and [`frontend/dist/`](frontend/dist/) from the same build. FastAPI serves these files directly, and the Docker image copies them without running npm.

## Deploy to Render

Use [`render.yaml`](render.yaml) as a Render Blueprint. It defines a Docker web service on port 10000 with a health check at `/api/health`. After deployment, open the service URL to verify that the interface loads.
