<script lang="ts">
  import {
    Copy,
    ExternalLink,
    LoaderCircle,
    ArrowRight,
    Upload,
    Link2,
  } from "@lucide/svelte";
  import Button from "$lib/Button.svelte";
  import { post } from "$lib/media";

  let { notify }: { notify: (message: string) => void } = $props();

  let inputLinks = $state("");
  let converting = $state(false);
  let convertError = $state("");
  let directUrls = $state<string[]>([]);

  let uploadLinks = $state("");
  let apiKey = $state(localStorage.getItem("gallerydl_imx_key") || "");
  let hasServerKey = $state(false);
  let createGallery = $state(true);
  let galleryName = $state("");
  let uploading = $state(false);
  let uploadError = $state("");
  let uploadedDirectUrls = $state<string[]>([]);
  let uploadedGalleryUrl = $state("");

  fetch("/api/imx/config")
    .then((r) => r.json())
    .then((d) => {
      hasServerKey = !!d?.has_server_key;
    })
    .catch(() => {});

  async function copy(text: string) {
    try {
      await navigator.clipboard.writeText(text);
      notify("Copied to clipboard");
    } catch {
      notify("Allow clipboard access to copy links.");
    }
  }

  async function convert() {
    const urls = inputLinks
      .split("\n")
      .map((l) => l.trim())
      .filter(Boolean);
    if (!urls.length) {
      convertError = "Enter at least one IMX.to URL.";
      return;
    }
    converting = true;
    convertError = "";
    directUrls = [];
    try {
      const data = await post<{ direct_urls: string[]; errors?: string[] }>(
        "imx/convert",
        { urls },
      );
      directUrls = data.direct_urls;
      if (data.errors?.length) convertError = data.errors.join("\n");
    } catch (e) {
      convertError = e instanceof Error ? e.message : "Conversion failed.";
    } finally {
      converting = false;
    }
  }

  async function upload() {
    const urls = uploadLinks
      .split("\n")
      .map((l) => l.trim())
      .filter(Boolean);
    if (!urls.length) {
      uploadError = "Enter at least one image URL to upload.";
      return;
    }
    if (apiKey.trim()) {
      try {
        localStorage.setItem("gallerydl_imx_key", apiKey.trim());
      } catch {}
    }
    uploading = true;
    uploadError = "";
    uploadedDirectUrls = [];
    uploadedGalleryUrl = "";
    try {
      const data = await post<{
        direct_urls: string[];
        gallery_url?: string;
        errors?: string[];
      }>("imx/upload", {
        urls,
        api_key: apiKey.trim() || undefined,
        create_gallery: createGallery,
        gallery_name: galleryName.trim() || undefined,
      });
      uploadedDirectUrls = data.direct_urls;
      uploadedGalleryUrl = data.gallery_url || "";
      if (data.errors?.length) uploadError = data.errors.join("\n");
    } catch (e) {
      uploadError = e instanceof Error ? e.message : "Upload failed.";
    } finally {
      uploading = false;
    }
  }
</script>

<div class="grid gap-6">
  <form
    class="panel grid gap-3"
    onsubmit={(e) => {
      e.preventDefault();
      convert();
    }}
  >
    <div class="flex items-center gap-2 font-semibold">
      <Link2 class="size-4" />Convert IMX.to links to direct links
    </div>
    <p class="text-sm text-muted">
      Paste <code>imx.to/i/...</code>, <code>imx.to/t/...</code>,
      <code>imx.to/img-...</code>, or <code>imx.to/g/...</code> gallery URLs
      (one per line).
    </p>
    <div class="field min-h-24">
      <textarea
        rows="4"
        class="py-3"
        placeholder="https://imx.to/i/abc123&#10;https://imx.to/t/2027/01/01/abc123.jpg"
        bind:value={inputLinks}
        disabled={converting}
      ></textarea>
    </div>
    <div class="flex items-center gap-2">
      <Button type="submit" disabled={converting}>
        {#if converting}
          <LoaderCircle class="motion-safe:animate-spin" />Converting…
        {:else}
          Convert to direct links<ArrowRight />
        {/if}
      </Button>
    </div>
    {#if convertError}
      <p class="text-sm text-danger whitespace-pre-line">{convertError}</p>
    {/if}
    {#if directUrls.length}
      <div class="grid gap-2 pt-2 border-t border-line">
        <div class="flex items-center justify-between gap-2">
          <span class="text-sm font-medium">
            {directUrls.length} direct link{directUrls.length === 1 ? "" : "s"}
          </span>
          <div class="flex gap-2">
            <Button
              size="sm"
              variant="outline"
              onclick={() => copy(directUrls.join("\n"))}
            >
              <Copy />Copy all
            </Button>
            <Button
              size="sm"
              variant="ghost"
              onclick={() =>
                directUrls.forEach((u) =>
                  window.open(u, "_blank", "noopener,noreferrer"),
                )}
            >
              <ExternalLink />Open all
            </Button>
          </div>
        </div>
        <div class="field">
          <textarea rows="5" class="py-2 text-xs font-mono" readonly
            >{directUrls.join("\n")}</textarea
          >
        </div>
      </div>
    {/if}
  </form>

  <form
    class="panel grid gap-3"
    onsubmit={(e) => {
      e.preventDefault();
      upload();
    }}
  >
    <div class="flex items-center gap-2 font-semibold">
      <Upload class="size-4" />Upload image URLs to IMX.to
    </div>
    <p class="text-sm text-muted">
      Downloads images from the URLs below, uploads them to your IMX.to account,
      and returns direct image links.
    </p>
    <div class="grid sm:grid-cols-2 gap-3">
      <label class="grid gap-1 text-sm">
        <span class="font-medium">
          IMX API Key {hasServerKey ? "(optional, server key configured)" : ""}
        </span>
        <input
          type="password"
          class="field h-10 px-3"
          placeholder={hasServerKey
            ? "Using server IMX_API_KEY"
            : "Paste your X-API-Key"}
          bind:value={apiKey}
          disabled={uploading}
        />
      </label>
      <label class="grid gap-1 text-sm">
        <span class="font-medium">Gallery name (optional)</span>
        <input
          type="text"
          class="field h-10 px-3"
          placeholder="Untitled gallery"
          bind:value={galleryName}
          disabled={uploading || !createGallery}
        />
      </label>
    </div>
    <label class="flex items-center gap-2 text-sm">
      <input type="checkbox" bind:checked={createGallery} disabled={uploading} />
      Create a new IMX.to gallery for these images
    </label>
    <div class="field min-h-24">
      <textarea
        rows="4"
        class="py-3"
        placeholder="Paste direct image URLs (one per line)"
        bind:value={uploadLinks}
        disabled={uploading}
      ></textarea>
    </div>
    <div>
      <Button type="submit" disabled={uploading}>
        {#if uploading}
          <LoaderCircle class="motion-safe:animate-spin" />Uploading…
        {:else}
          <Upload />Upload to IMX.to
        {/if}
      </Button>
    </div>
    {#if uploadError}
      <p class="text-sm text-danger whitespace-pre-line">{uploadError}</p>
    {/if}
    {#if uploadedDirectUrls.length}
      <div class="grid gap-2 pt-2 border-t border-line">
        {#if uploadedGalleryUrl}
          <div class="field py-2">
            <span class="text-xs text-muted mr-2">Gallery:</span>
            <a
              class="truncate flex-1 text-accent underline text-sm"
              href={uploadedGalleryUrl}
              target="_blank"
              rel="noreferrer"
            >
              {uploadedGalleryUrl}
            </a>
            <Button
              variant="ghost"
              size="icon"
              title="Copy gallery link"
              onclick={() => copy(uploadedGalleryUrl)}
            >
              <Copy />
            </Button>
          </div>
        {/if}
        <div class="flex items-center justify-between gap-2">
          <span class="text-sm font-medium">
            {uploadedDirectUrls.length} direct IMX link{uploadedDirectUrls.length ===
            1
              ? ""
              : "s"}
          </span>
          <Button
            size="sm"
            variant="outline"
            onclick={() => copy(uploadedDirectUrls.join("\n"))}
          >
            <Copy />Copy direct links
          </Button>
        </div>
        <div class="field">
          <textarea rows="5" class="py-2 text-xs font-mono" readonly
            >{uploadedDirectUrls.join("\n")}</textarea
          >
        </div>
      </div>
    {/if}
  </form>
</div>
