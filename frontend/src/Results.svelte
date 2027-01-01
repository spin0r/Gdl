<script lang="ts">
  import { fly } from "svelte/transition";
  import {
    Copy,
    Download,
    ExternalLink,
    Globe,
    Grid2x2,
    List,
    Search,
    Image,
    Play,
    Music,
    File,
    X,
    ChevronLeft,
    ChevronRight,
    Upload,
    LoaderCircle,
  } from "@lucide/svelte";
  import Button from "$lib/Button.svelte";
  import { duration, download, post, type Entry, type Media } from "$lib/media";
  let { entry, notify }: { entry: Entry; notify: (message: string) => void } =
    $props();
  const categories = ["All", "Images", "Videos", "Audio"];
  let filter = $state("All"),
    query = $state(""),
    grid = $state(true);
  function matches(item: Media, category: string) {
    return (
      category === "All" ||
      category.toLowerCase() === item.type + "s" ||
      item.type === category.toLowerCase()
    );
  }
  let visible = $derived(
    entry.items.filter(
      (item) =>
        matches(item, filter) &&
        (item.filename + " " + item.url)
          .toLowerCase()
          .includes(query.trim().toLowerCase()),
    ),
  );
  let urls = $derived(visible.map((item) => item.url));
  let dialog: HTMLDialogElement;
  let active = $state(-1);
  let selected = $derived(visible[active]);
  let publishing = $state(false),
    published = $state("");
  let imxOpen = $state(false),
    imxUploading = $state(false),
    imxKey = $state(localStorage.getItem("gallerydl_imx_key") || ""),
    imxServerKey = $state(false),
    imxCreateGallery = $state(true),
    imxGalleryName = $state(""),
    imxThumbSize = $state(2),
    imxStripExif = $state(false),
    imxDirectUrls = $state<string[]>([]),
    imxGalleryUrl = $state(""),
    imxError = $state("");

  fetch("/api/imx/config")
    .then((r) => r.json())
    .then((d) => {
      imxServerKey = !!d?.has_server_key;
    })
    .catch(() => {});

  async function uploadToImx() {
    if (!urls.length || imxUploading) return;
    if (imxKey.trim()) {
      try {
        localStorage.setItem("gallerydl_imx_key", imxKey.trim());
      } catch {}
    }
    imxUploading = true;
    imxError = "";
    imxDirectUrls = [];
    imxGalleryUrl = "";
    try {
      const data = await post<{
        direct_urls: string[];
        gallery_url?: string;
        errors?: string[];
      }>("imx/upload", {
        urls,
        api_key: imxKey.trim() || undefined,
        thumbnail_size: imxThumbSize,
        strip_exif: imxStripExif,
        create_gallery: imxCreateGallery,
        gallery_name: imxGalleryName.trim() || undefined,
      });
      imxDirectUrls = data.direct_urls;
      imxGalleryUrl = data.gallery_url || "";
      if (data.errors?.length) imxError = data.errors.join("\n");
      notify(`Uploaded ${data.direct_urls.length} image(s) to IMX.to`);
    } catch (e) {
      imxError = e instanceof Error ? e.message : "IMX.to upload failed.";
    } finally {
      imxUploading = false;
    }
  }
  async function copy(text: string) {
    try {
      await navigator.clipboard.writeText(text);
      notify("Copied to clipboard");
    } catch {
      notify("Allow clipboard access to copy links.");
    }
  }
  async function publish() {
    publishing = true;
    published = "";
    try {
      const data = await post<{ telegraph_url: string }>("telegraph", {
        title: "Gallery-DL Extracted (" + urls.length + " Links)",
        urls,
        source_url: entry.sourceUrl,
      });
      published = data.telegraph_url;
    } catch (e) {
      notify(e instanceof Error ? e.message : "Publishing failed.");
    } finally {
      publishing = false;
    }
  }
  function openAll() {
    if (urls.length > 20 && !confirm("Open " + urls.length + " tabs?")) return;
    urls.forEach((url) => window.open(url, "_blank", "noopener,noreferrer"));
  }
  function move(step: number) {
    active = (active + step + visible.length) % visible.length;
  }
</script>

<section class="panel grid grid-cols-1 gap-5" in:fly={{ y: 10, duration }}>
  <div>
    <h2 class="text-xl font-bold">{entry.items.length} media links</h2>
    <p class="text-sm text-muted truncate" title={entry.sourceUrl}>
      {entry.sourceUrl}
    </p>
  </div>
  <div class="flex flex-wrap gap-2 items-center">
    <Button
      size="sm"
      disabled={!urls.length}
      onclick={() => copy(urls.join("\n"))}
    >
      <Copy />Copy all
    </Button>
    <label
      class="relative inline-flex items-center gap-2 px-3 h-9 text-xs font-semibold border border-line rounded-xl hover:bg-hover focus-within:ring-2"
    >
      <Download />Export
      <select
        aria-label="Export links"
        class="absolute inset-0 opacity-0 cursor-pointer"
        disabled={!urls.length}
        onchange={(e) => {
          download(visible, e.currentTarget.value);
          e.currentTarget.value = "";
        }}
      >
        <option value="" disabled selected>Export links</option>
        <option value="txt">Plain text</option><option value="json">
          JSON
        </option><option value="m3u">M3U playlist</option>
      </select>
    </label>
    <Button
      size="sm"
      variant="outline"
      disabled={!urls.length || publishing}
      onclick={publish}
    >
      <Globe />{publishing ? "Publishing…" : "Telegra.ph"}
    </Button>
    <Button
      size="sm"
      variant={imxOpen ? "secondary" : "outline"}
      disabled={!urls.length}
      onclick={() => (imxOpen = !imxOpen)}
    >
      <Upload />Upload to IMX.to
    </Button>
    <Button size="sm" variant="ghost" disabled={!urls.length} onclick={openAll}>
      <ExternalLink />Open all
    </Button>
  </div>
  {#if imxOpen}
    <div class="grid gap-3 p-4 rounded-xl border border-line bg-canvas">
      <div class="grid sm:grid-cols-2 gap-3">
        <label class="grid gap-1 text-xs">
          <span class="font-medium">
            IMX API Key {imxServerKey ? "(optional, server key set)" : ""}
          </span>
          <input
            type="password"
            class="field h-9 px-3 text-sm"
            placeholder={imxServerKey
              ? "Using server IMX_API_KEY"
              : "Paste your X-API-Key"}
            bind:value={imxKey}
            disabled={imxUploading}
          />
        </label>
        <label class="grid gap-1 text-xs">
          <span class="font-medium">Gallery name (optional)</span>
          <input
            type="text"
            class="field h-9 px-3 text-sm"
            placeholder="Untitled gallery"
            bind:value={imxGalleryName}
            disabled={imxUploading || !imxCreateGallery}
          />
        </label>
      </div>
      <div class="flex flex-wrap items-center gap-4 text-xs">
        <label class="flex items-center gap-1.5">
          <input
            type="checkbox"
            bind:checked={imxCreateGallery}
            disabled={imxUploading}
          />
          Create gallery
        </label>
        <label class="flex items-center gap-1.5">
          <input
            type="checkbox"
            bind:checked={imxStripExif}
            disabled={imxUploading}
          />
          Strip EXIF
        </label>
        <label class="flex items-center gap-1.5">
          <span>Thumb:</span>
          <select
            class="field h-8 px-2 text-xs"
            bind:value={imxThumbSize}
            disabled={imxUploading}
          >
            <option value={1}>Small (100px)</option>
            <option value={6}>Normal (150px)</option>
            <option value={2}>Medium (180px)</option>
            <option value={3}>Large (250px)</option>
            <option value={4}>Larger (300px)</option>
            <option value={5}>Cover (600px)</option>
          </select>
        </label>
        <Button
          size="sm"
          class="ml-auto"
          disabled={imxUploading || !urls.length}
          onclick={uploadToImx}
        >
          {#if imxUploading}
            <LoaderCircle class="motion-safe:animate-spin" />Uploading…
          {:else}
            <Upload />Upload {urls.length} link{urls.length === 1 ? "" : "s"}
          {/if}
        </Button>
      </div>
      {#if imxError}
        <p class="text-xs text-danger whitespace-pre-line">{imxError}</p>
      {/if}
      {#if imxDirectUrls.length}
        <div class="grid gap-2 pt-2 border-t border-line">
          {#if imxGalleryUrl}
            <div class="field py-1.5">
              <span class="text-xs text-muted mr-2">Gallery:</span>
              <a
                class="truncate flex-1 text-accent underline text-xs"
                href={imxGalleryUrl}
                target="_blank"
                rel="noreferrer"
              >
                {imxGalleryUrl}
              </a>
              <Button
                variant="ghost"
                size="icon"
                title="Copy gallery link"
                onclick={() => copy(imxGalleryUrl)}
              >
                <Copy />
              </Button>
            </div>
          {/if}
          <div class="flex items-center justify-between gap-2">
            <span class="text-xs font-medium">
              {imxDirectUrls.length} Direct IMX.to link{imxDirectUrls.length === 1
                ? ""
                : "s"}
            </span>
            <div class="flex gap-2">
              <Button
                size="sm"
                variant="outline"
                onclick={() => copy(imxDirectUrls.join("\n"))}
              >
                <Copy />Copy direct links
              </Button>
              <Button
                size="sm"
                variant="ghost"
                onclick={() =>
                  imxDirectUrls.forEach((u) =>
                    window.open(u, "_blank", "noopener,noreferrer"),
                  )}
              >
                <ExternalLink />Open all
              </Button>
            </div>
          </div>
          <div class="field">
            <textarea rows="4" class="py-2 text-xs font-mono" readonly
              >{imxDirectUrls.join("\n")}</textarea
            >
          </div>
        </div>
      {/if}
    </div>
  {/if}
  {#if published}
    <div class="field py-2">
      <a
        class="truncate flex-1 text-accent underline"
        href={published}
        target="_blank"
        rel="noreferrer"
      >
        {published}
      </a><Button
        variant="ghost"
        title="Copy page link"
        onclick={() => copy(published)}
      >
        <Copy />
      </Button>
    </div>
  {/if}
  <div
    class="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-4"
  >
    <div class="flex flex-wrap">
      {#each categories as category}
        <Button
          variant={filter === category ? "secondary" : "ghost"}
          size="sm"
          class="px-2"
          aria-pressed={filter === category}
          onclick={() => (filter = category)}
        >
          {category}
          {entry.items.filter((item) => matches(item, category)).length}
        </Button>
      {/each}
    </div>
    <div class="flex gap-1 min-w-0">
      <label class="field">
        <Search /><input
          type="search"
          aria-label="Filter links"
          class="outline-none text-sm"
          placeholder="Filter links…"
          bind:value={query}
        />
      </label>
      <Button
        title="Grid view"
        aria-pressed={grid}
        size="icon"
        variant={grid ? "secondary" : "ghost"}
        onclick={() => (grid = true)}
      >
        <Grid2x2 />
      </Button>
      <Button
        title="List view"
        aria-pressed={!grid}
        size="icon"
        variant={grid ? "ghost" : "secondary"}
        onclick={() => (grid = false)}
      >
        <List />
      </Button>
    </div>
  </div>
  <div
    class={grid
      ? "grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4"
      : "grid grid-cols-1 gap-2"}
  >
    {#each visible as item, i (item.index)}
      <article
        class="border border-line rounded-xl bg-canvas overflow-hidden min-w-0"
      >
        {#if grid}
          <div class="relative aspect-video bg-hover grid place-items-center">
            {#if item.type === "video"}
              <!-- svelte-ignore a11y_media_has_caption (user-supplied media has no caption track) -->
              <video
                class="absolute size-full"
                controls
                preload="metadata"
                playsinline
                src={item.url}
              ></video>
            {:else if item.type === "audio"}
              <audio class="w-full" controls preload="none" src={item.url}
              ></audio>
            {:else}
              <button
                class="absolute size-full grid place-items-center"
                title="Preview"
                onclick={() => {
                  active = i;
                  dialog.showModal();
                }}
              >
                {#if item.type === "image"}
                  <Image class="size-9 text-muted" />
                  <img
                    class="absolute size-full object-cover"
                    loading="lazy"
                    src={item.thumbnail_url || item.url}
                    alt={item.filename}
                    onerror={(e) => e.currentTarget.setAttribute("hidden", "")}
                  />
                {:else}<File />{/if}
              </button>
            {/if}
            <span
              class="absolute top-2 left-2 text-xs rounded-md px-2 py-1 bg-black/70 text-white pointer-events-none"
            >
              #{item.index} · {item.type}
            </span>
          </div>
        {/if}
        <div class="flex items-center gap-1 p-2">
          <button
            class="flex items-center gap-2 text-left px-1 grow min-w-0 text-sm hover:text-accent"
            title={item.filename}
            onclick={() => {
              active = i;
              dialog.showModal();
            }}
          >
            {#if !grid}
              {#if item.type === "image"}<Image
                />{:else if item.type === "video"}<Play
                />{:else if item.type === "audio"}<Music />{:else}<File />{/if}
            {/if}
            <span class="truncate">{item.filename}</span>
          </button>
          <Button
            variant="ghost"
            size="icon"
            title="Copy URL"
            onclick={() => copy(item.url)}
          >
            <Copy />
          </Button>
          <Button
            variant="ghost"
            size="icon"
            title="Direct link"
            href={item.url}
            target="_blank"
            rel="noreferrer"
          >
            <ExternalLink />
          </Button>
        </div>
      </article>
    {:else}<p class="col-span-full py-8 text-center text-muted">
        No links match this filter.
      </p>
    {/each}
  </div>
</section>
<dialog
  bind:this={dialog}
  aria-label="Media preview"
  onclose={() => (active = -1)}
  onkeydown={(e) => {
    if (e.target instanceof HTMLMediaElement) return;
    if (e.key === "ArrowRight") move(1);
    if (e.key === "ArrowLeft") move(-1);
  }}
>
  {#if selected}
    <div class="flex items-center gap-2 mb-3">
      <strong class="truncate grow">{selected.filename}</strong><Button
        size="icon"
        title="Close preview"
        variant="outline"
        onclick={() => dialog.close()}
      >
        <X />
      </Button>
    </div>
    {#key selected}
      {#if selected.type === "image"}<img
          src={selected.url}
          alt={selected.filename}
          class="max-h-[65vh] mx-auto object-contain"
        />
      {:else if selected.type === "video"}
        <!-- svelte-ignore a11y_media_has_caption (user-supplied media has no caption track) -->
        <video
          controls
          playsinline
          class="max-h-[65vh] mx-auto"
          src={selected.url}
        ></video>
      {:else if selected.type === "audio"}<audio
          controls
          class="w-full"
          src={selected.url}
        ></audio>{/if}
    {/key}
    <div class="flex gap-2 items-center mt-4 flex-wrap">
      <Button
        title="Previous"
        variant="outline"
        size="icon"
        onclick={() => move(-1)}
      >
        <ChevronLeft />
      </Button>
      <span class="text-xs">{active + 1} / {visible.length}</span>
      <Button
        title="Next"
        variant="outline"
        size="icon"
        onclick={() => move(1)}
      >
        <ChevronRight />
      </Button>
      <Button
        size="icon"
        class="ml-auto"
        variant="outline"
        title="Direct link"
        href={selected.url}
        target="_blank"
        rel="noreferrer"
      >
        <ExternalLink />
      </Button>
      <Button size="icon" title="Copy URL" onclick={() => copy(selected.url)}>
        <Copy />
      </Button>
    </div>
  {/if}
</dialog>
