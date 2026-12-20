<script lang="ts">
  import { tick } from "svelte";
  import { fly, fade } from "svelte/transition";
  import {
    GalleryVerticalEnd,
    History,
    Moon,
    Sun,
    Link2,
    Layers,
    ClipboardPaste,
    X,
    Zap,
    LoaderCircle,
    FolderOpen,
    ChevronRight,
    Trash2,
    Image,
    AlertCircle,
  } from "@lucide/svelte";
  import Button from "$lib/Button.svelte";
  import {
    readHistory,
    post,
    duration,
    type Entry,
    type Media,
  } from "$lib/media";
  import Hero from "./Hero.svelte";
  import Results from "./Results.svelte";
  let light = $state(document.documentElement.classList.contains("light"));
  let entries = $state(readHistory());
  let drawer: HTMLDialogElement;
  let results: HTMLElement;
  let current = $state<Entry>();
  let single = $state(""),
    batch = $state(""),
    multiple = $state(false);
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
    results.scrollIntoView({ behavior: duration ? "smooth" : "instant" });
  }
  function restore(entry: Entry) {
    drawer.close();
    error = "";
    multiple = !!entry.urls || /^\d+ Batch URLs$/.test(entry.sourceUrl);
    if (multiple) batch = entry.urls?.join("\n") ?? "";
    else single = entry.sourceUrl;
    show(entry);
  }
  async function extract(sample?: string) {
    if (loading) return;
    if (sample) {
      single = sample;
      multiple = false;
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
        ].slice(0, 20),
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
</script>

<main
  class="mx-auto max-w-[1040px] px-3 sm:px-5 pb-20 grid grid-cols-1 gap-4 sm:gap-6"
>
  <header
    class="flex items-center justify-between border-b border-line py-4 sm:py-6"
  >
    <h1
      class="flex items-center gap-2 font-bold text-lg sm:text-xl tracking-tight"
    >
      <GalleryVerticalEnd class="text-accent size-6" />Gallery-DL
    </h1>
    <div class="flex gap-1 items-center">
      <Button
        variant="ghost"
        size="sm"
        disabled={loading}
        onclick={() => drawer.showModal()}
      >
        <History />History {#if entries.length}<span class="text-accent">
            {entries.length}
          </span>{/if}
      </Button>
      <Button
        variant="outline"
        size="icon"
        title="Toggle theme"
        onclick={toggleTheme}
      >
        {#if light}<Moon />{:else}<Sun />{/if}
      </Button>
    </div>
  </header>
  <Hero />
  <form
    class="panel grid gap-4"
    onsubmit={(e) => {
      e.preventDefault();
      extract();
    }}
  >
    <div class="flex gap-1">
      <Button
        disabled={loading}
        variant={multiple ? "ghost" : "secondary"}
        aria-pressed={!multiple}
        onclick={() => (multiple = false)}
      >
        <Link2 />Single URL
      </Button>
      <Button
        disabled={loading}
        variant={multiple ? "secondary" : "ghost"}
        aria-pressed={multiple}
        onclick={() => (multiple = true)}
      >
        <Layers />Batch URLs
      </Button>
    </div>
    <div class="grid gap-3 sm:grid-cols-[1fr_auto] items-start">
      <div class="field min-h-13 min-w-0 gap-1 sm:gap-3">
        {#if multiple}
          <textarea
            rows="4"
            class="py-3 outline-none"
            aria-label="Source URLs"
            required
            placeholder="One URL per line"
            bind:value={batch}
            disabled={loading}></textarea>
        {:else}
          <Link2 class="text-muted" />
          <input
            class="outline-none text-sm sm:text-base"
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
        {#if loading}<LoaderCircle class="motion-safe:animate-spin" />Extracting {elapsed}s{:else}<Zap
          />Extract links{/if}
      </Button>
    </div>
    <div
      class="flex gap-2 items-center justify-center sm:justify-start text-xs text-muted"
    >
      <span class="hidden sm:inline">Try an example</span>
      <Button
        variant="outline"
        size="sm"
        class="rounded-full h-8"
        disabled={loading}
        onclick={() => extract("https://danbooru.donmai.us/posts/1")}
      >
        <Image />Single post
      </Button>
      <Button
        variant="outline"
        size="sm"
        class="rounded-full h-8"
        disabled={loading}
        onclick={() =>
          extract("https://danbooru.donmai.us/posts?tags=rating%3Ageneral")}
      >
        <Layers />Tag gallery
      </Button>
    </div>
  </form>
  <div
    bind:this={results}
    class={["scroll-mt-4 gap-4 min-w-0", error || current ? "grid" : "hidden"]}
  >
    {#if error}
      <div
        role="alert"
        class="panel flex gap-3 items-center text-red-400"
        transition:fade={{ duration }}
      >
        <AlertCircle />
        <p class="whitespace-pre-line break-all grow">{error}</p>
        <Button variant="ghost" title="Dismiss" onclick={() => (error = "")}>
          <X />
        </Button>
      </div>
    {/if}
    {#if current}
      {#key current.id}<Results entry={current} {notify} />{/key}
    {/if}
  </div>
  <section class="mt-2">
    <h2 class="flex items-center gap-2 font-semibold mb-4">
      <History class="text-muted" />Recent extractions
    </h2>
    {@render historyRows(entries.slice(0, 3))}
  </section>
</main>

{#snippet historyRows(rows: Entry[])}
  <div
    class="rounded-2xl border border-line overflow-hidden divide-y divide-line"
  >
    {#each rows as entry}
      <button
        disabled={loading}
        class="flex w-full items-center gap-3 p-4 text-muted hover:bg-hover text-sm text-left"
        onclick={() => restore(entry)}
      >
        <Link2 /><strong class="truncate flex-1">{entry.sourceUrl}</strong><time
          class="hidden sm:block"
        >
          {entry.date}
          {entry.timestamp}
        </time>{entry.items.length} links<ChevronRight />
      </button>
    {:else}
      <div
        class="grid justify-items-center gap-2 py-8 text-center text-muted text-sm px-4"
      >
        <FolderOpen class="size-8" /><strong class="text-base">
          No extractions yet
        </strong>
        Links you extract will appear here on this device.
      </div>
    {/each}
  </div>
{/snippet}
<dialog bind:this={drawer} aria-label="Extraction history">
  <div class="flex gap-2 items-center mb-4">
    <h2 class="grow font-semibold">History</h2>
    <Button
      size="sm"
      variant="ghost"
      disabled={!entries.length}
      onclick={() => store([])}
    >
      <Trash2 />Clear
    </Button>
    <Button
      size="icon"
      variant="outline"
      title="Close history"
      onclick={() => drawer.close()}
    >
      <X />
    </Button>
  </div>
  {@render historyRows(entries)}
</dialog>
{#if toast}<div
    role="status"
    transition:fly={{ y: 12, duration }}
    class="fixed bottom-6 inset-x-3 w-fit mx-auto border border-line rounded-xl shadow-xl p-4 bg-panel text-sm"
  >
    {toast}
  </div>{/if}
