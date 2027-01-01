<script lang="ts">
  import { tick } from "svelte";
  import { fly, fade } from "svelte/transition";
  import {
    History,
    Link2,
    Layers,
    ClipboardPaste,
    X,
    ArrowRight,
    LoaderCircle,
    ChevronRight,
    Trash2,
    Image,
    AlertCircle,
    SearchX,
  } from "@lucide/svelte";
  import Button from "$lib/Button.svelte";
  import {
    historyLimit,
    readHistory,
    post,
    duration,
    type Entry,
    type Media,
  } from "$lib/media";
  import Workspace from "./Workspace.svelte";
  import Results from "./Results.svelte";
  import ImxTools from "./ImxTools.svelte";
  let light = $state(document.documentElement.classList.contains("light"));
  let entries = $state(readHistory());
  let page = $state<"single" | "batch" | "history" | "imx">("single");
  let query = $state("");
  const multiple = $derived(page === "batch");
  const filtered = $derived(
    entries.filter((entry) => {
      const term = query.trim().toLowerCase();
      return (
        !term ||
        entry.sourceUrl.toLowerCase().includes(term) ||
        entry.urls?.some((url) => url.toLowerCase().includes(term)) ||
        entry.items.some((item) => item.filename.toLowerCase().includes(term))
      );
    }),
  );
  function navigate(next: typeof page) {
    if (next !== page) {
      error = "";
      query = "";
      page = next;
    }
    window.scrollTo(0, 0);
  }
  let results = $state<HTMLElement>();
  let current = $state<Entry>();
  let single = $state(""),
    batch = $state("");
  let loading = $state(false),
    error = $state(""),
    toast = $state(""),
    elapsed = $state(0);
  let timeout: ReturnType<typeof setTimeout>;
  function notify(message: string) {
    toast = message;
    clearTimeout(timeout);
    timeout = setTimeout(() => (toast = ""), 3000);
  }
  function save(key: string, value: string) {
    try {
      localStorage.setItem(key, value);
    } catch {
      notify("Could not save changes on this device.");
    }
  }
  function toggleTheme() {
    light = !light;
    document.documentElement.classList.toggle("light", light);
    save("gallerydl_theme", light ? "light" : "dark");
  }
  async function paste() {
    try {
      const value = (await navigator.clipboard.readText()).trim();
      if (multiple) batch = [batch.trim(), value].filter(Boolean).join("\n");
      else single = value;
    } catch {
      notify("Clipboard unavailable. Paste into the field manually.");
    }
  }
  function store(next: Entry[]) {
    entries = next;
    save("gallerydl_history", JSON.stringify(next));
  }
  async function show(entry: Entry) {
    current = entry;
    await tick();
    results?.scrollIntoView({ behavior: duration ? "smooth" : "instant" });
  }
  function isBatch(entry: Entry) {
    // Earlier versions stored just the batch label.
    return !!entry.urls || /^\d+ Batch URLs$/.test(entry.sourceUrl);
  }
  function restore(entry: Entry) {
    error = "";
    navigate(isBatch(entry) ? "batch" : "single");
    if (multiple) batch = entry.urls?.join("\n") ?? "";
    else single = entry.sourceUrl;
    show(entry);
  }
  async function extract(sample?: string) {
    if (loading) return;
    if (sample) {
      single = sample;
      navigate("single");
    }
    const urls = multiple
      ? batch
          .split("\n")
          .map((line) => line.trim())
          .filter(Boolean)
      : undefined;
    if (!(urls ? urls.length : single.trim())) {
      error = "Enter a URL first.";
      return;
    }
    const sourceUrl = urls ? urls.length + " Batch URLs" : single.trim();
    error = "";
    loading = true;
    elapsed = 0;
    const timer = setInterval(() => elapsed++, 1000);
    try {
      const data = await post<{ items: Media[]; errors?: string[] }>(
        "extract",
        urls ? { urls } : { url: sourceUrl },
      );
      if (!data.items.length)
        throw new Error("No media found at this address.");
      const now = new Date();
      const entry = {
        sourceUrl,
        urls,
        items: data.items,
        id: Date.now(),
        date: now.toLocaleDateString(),
        timestamp: now.toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
      };
      store(
        [
          entry,
          ...entries.filter((e) =>
            urls
              ? JSON.stringify(e.urls) !== JSON.stringify(urls)
              : e.sourceUrl !== sourceUrl,
          ),
        ].slice(0, historyLimit),
      );
      error = data.errors?.join("\n") || "";
      await show(entry);
    } catch (e) {
      error = e instanceof Error ? e.message : "Extraction failed.";
    } finally {
      clearInterval(timer);
      loading = false;
    }
  }

  const showCurrent = $derived(current && isBatch(current) === multiple);
</script>

<Workspace
  {page}
  {navigate}
  count={entries.length}
  {loading}
  {light}
  {toggleTheme}
  bind:query
>
  <div class="page-title">
    <div>
      <h1>
        {page === "history"
          ? "Extraction history"
          : page === "imx"
            ? "IMX.to tools"
            : multiple
              ? "Batch extraction"
              : "Media extractor"}
      </h1>
      <p>
        {page === "history"
          ? "Reopen results saved in this browser."
          : page === "imx"
            ? "Convert IMX.to links to direct URLs or upload images to IMX.to."
            : multiple
              ? "Extract media from multiple posts and galleries at once."
              : "Get direct links to images, videos, and audio from a post or gallery."}
      </p>
    </div>
    {#if page === "history" && entries.length}
      <Button
        variant="outline"
        onclick={() => {
          store([]);
          query = "";
        }}
      >
        <Trash2 />Clear
      </Button>
    {/if}
  </div>
  {#if page === "history"}
    {@render historyRows(filtered)}
  {:else if page === "imx"}
    <ImxTools {notify} />
  {:else}
    <form
      class="panel grid grid-cols-1 gap-3"
      onsubmit={(e) => {
        e.preventDefault();
        extract();
      }}
    >
      <label class="font-medium text-sm" for="source">
        {multiple ? "Source URLs" : "Source URL"}
      </label>
      <div class="grid gap-3 sm:grid-cols-[1fr_auto] items-start">
        <div class="field min-h-12 min-w-0 gap-2">
          {#if multiple}
            <textarea
              id="source"
              rows="4"
              class="py-3"
              aria-label="Source URLs"
              required
              placeholder="One URL per line"
              bind:value={batch}
              disabled={loading}></textarea>
          {:else}
            <Link2 class="text-muted" />
            <input
              id="source"
              class="h-11 text-base sm:text-[15px]"
              aria-label="Source URL"
              type="url"
              placeholder="Paste a post or gallery URL"
              bind:value={single}
              required
              disabled={loading}
            />
          {/if}
          {#if !multiple && single}
            <Button
              title="Clear input"
              variant="ghost"
              size="icon"
              onclick={() => (single = "")}
              disabled={loading}
            >
              <X />
            </Button>
          {:else}
            <Button
              title="Paste"
              variant="ghost"
              size="sm"
              class="bg-hover"
              onclick={paste}
              disabled={loading}
            >
              <ClipboardPaste /><span class="hidden sm:inline">Paste</span>
            </Button>
          {/if}
        </div>
        <Button size="lg" type="submit" disabled={loading}>
          {#if loading}<LoaderCircle
              class="motion-safe:animate-spin"
            />Extracting {elapsed}s{:else}Extract links<ArrowRight />{/if}
        </Button>
      </div>
      {#if !multiple}<div
          class="flex flex-wrap gap-2 items-center text-sm text-muted mt-1"
        >
          <span class="hidden sm:inline mr-1">Try an example</span>
          <Button
            variant="outline"
            size="sm"
            class="h-8 rounded-lg"
            disabled={loading}
            onclick={() => extract("https://danbooru.donmai.us/posts/1")}
          >
            <Image />Single post
          </Button>
          <Button
            variant="outline"
            size="sm"
            class="h-8 rounded-lg"
            disabled={loading}
            onclick={() =>
              extract("https://danbooru.donmai.us/posts?tags=rating%3Ageneral")}
          >
            <Layers />Tag gallery
          </Button>
        </div>
      {:else}<p class="text-sm text-muted">Enter one URL per line.</p>{/if}
    </form>
    <div
      bind:this={results}
      class={[
        "scroll-mt-20 gap-4 min-w-0",
        error || showCurrent ? "grid" : "hidden",
      ]}
    >
      {#if error}
        <div
          role="alert"
          class="panel flex gap-3 items-center text-danger"
          transition:fade={{ duration }}
        >
          <AlertCircle />
          <p class="whitespace-pre-line break-all grow">{error}</p>
          <Button variant="ghost" title="Dismiss" onclick={() => (error = "")}>
            <X />
          </Button>
        </div>
      {/if}
      {#if current && showCurrent}
        {#key current.id}<Results entry={current} {notify} />{/key}
      {/if}
    </div>

    <section>
      <div class="flex items-center justify-between mb-3 gap-2">
        <h2 class="font-medium tracking-tight text-lg">Recent extractions</h2>
        <Button
          class="px-1"
          disabled={loading}
          variant="ghost"
          size="sm"
          onclick={() => navigate("history")}
        >
          View all<ArrowRight />
        </Button>
      </div>
      {@render historyRows(entries.slice(0, 3))}
    </section>
  {/if}
</Workspace>

{#snippet historyRows(rows: Entry[])}
  {#if rows.length}
    <div class="panel divide-y divide-line overflow-hidden p-0 sm:p-0">
      {#each rows as entry}
        <button
          disabled={loading}
          class="flex w-full items-center gap-3 p-4 hover:bg-hover text-sm text-left"
          onclick={() => restore(entry)}
        >
          <span class="tile">
            {#if isBatch(entry)}<Layers />{:else}<Link2 />{/if}
          </span>
          <span class="truncate flex-1 font-medium">{entry.sourceUrl}</span>
          <time class="hidden sm:block text-muted">
            {entry.date}
            {entry.timestamp}
          </time>
          <span class="text-muted">
            {entry.items.length}
            {entry.items.length === 1 ? "link" : "links"}
          </span><ChevronRight />
        </button>
      {/each}
    </div>
  {:else}
    <div class="empty">
      {#if query.trim()}
        <span class="tile"><SearchX /></span>
        <h3>No matches</h3>
        <p>Try a different URL or filename.</p>
      {:else}
        <span class="tile"><History /></span>
        <h3>No extractions yet</h3>
        <p>Your recent extractions will appear here.</p>
      {/if}
    </div>
  {/if}
{/snippet}
{#if toast}<div
    role="status"
    transition:fly={{ y: 12, duration }}
    class="fixed bottom-6 inset-x-3 w-fit mx-auto border border-line rounded-xl shadow-xl p-4 bg-panel text-sm"
  >
    {toast}
  </div>{/if}
